"""Shared FastAPI shell for Peripato's local TTS engines.

Every engine under server/tts/<engine>/ runs in its own venv and imports this file (server.py adds
server/tts/common to sys.path). The engine supplies an `Engine` subclass; `make_app` wraps it in the
OpenAI-compatible contract used by the Murmur voice services:

  GET  /health
  GET  /v1/models          {"data":[...], "voices":[{id,label,gender,style,instructions?}], "default_voice"}
  POST /v1/audio/speech    {input, voice, response_format:"wav", instructions?, speed?, seed?} -> WAV (s16 mono)

The model loads on the first request and unloads after PERIPATO_TTS_IDLE_UNLOAD seconds (default 600) so
its VRAM is given back. One synthesis runs at a time. Response headers carry X-Synth-Seconds,
X-Audio-Seconds and X-Gpu-Mem-MB (peak torch reserved memory during the request, when torch is on CUDA;
the CUDA context adds about 0.3-0.5 GB on top).

Environment:
  PERIPATO_TTS_IDLE_UNLOAD   seconds of idle before unload (default 600)
  PERIPATO_TTS_TARGET_DB     output loudness in dBFS RMS (default -18); peaks are bent under -1 dBFS
  CUDA_VISIBLE_DEVICES       which GPU the engine uses (set by run.sh)
"""
from __future__ import annotations

import asyncio
import gc
import io
import logging
import os
import re
import threading
import time
import wave
from contextlib import asynccontextmanager

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

IDLE_UNLOAD = float(os.environ.get("PERIPATO_TTS_IDLE_UNLOAD", "600"))
TARGET_DB = float(os.environ.get("PERIPATO_TTS_TARGET_DB", "-18"))
PEAK_DB = -1.0
KNEE = 0.6
MAX_CHARS = 4000


class Engine:
    """Subclass and fill in. `voices` items: {id, label, gender: female|male, style, instructions?}."""

    name = "engine"
    model = ""
    sample_rate = 24000
    voices: list[dict] = []
    default_voice = ""
    supports_instructions = False
    supports_speed = False

    def load(self) -> None:  # build the model; called with the lock held
        raise NotImplementedError

    def unload(self) -> None:  # drop references to the model; called with the lock held
        raise NotImplementedError

    @property
    def loaded(self) -> bool:
        raise NotImplementedError

    def synthesize(self, text: str, voice: dict, instructions: str | None, speed: float | None,
                   seed: int | None) -> np.ndarray:
        """Return mono float32 audio at self.sample_rate."""
        raise NotImplementedError


class SpeechRequest(BaseModel):
    input: str
    model: str | None = None
    voice: str | None = None
    response_format: str = "wav"
    instructions: str | None = None
    speed: float | None = None
    seed: int | None = None


def _level(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float32).reshape(-1)
    x = np.nan_to_num(x)
    rms = float(np.sqrt(np.mean(x * x))) if x.size else 0.0
    if rms > 1e-6:
        x = x * (10 ** (TARGET_DB / 20) / rms)
    ceiling = 10 ** (PEAK_DB / 20)
    mag = np.abs(x)
    over = mag > KNEE
    if over.any():
        x[over] = np.sign(x[over]) * (KNEE + (ceiling - KNEE) * np.tanh((mag[over] - KNEE) / (ceiling - KNEE)))
    return x


def wav_bytes(x: np.ndarray, sr: int) -> bytes:
    pcm = np.round(np.clip(x, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)
    return buf.getvalue()


def _free_cuda() -> None:
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def make_app(engine: Engine) -> FastAPI:
    log = logging.getLogger(f"peripato.tts.{engine.name}")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    lock = threading.Lock()
    state = {"used": 0.0}

    def pick(voice_id: str | None) -> dict:
        by_id = {v["id"].lower(): v for v in engine.voices}
        for want in (voice_id, engine.default_voice):
            if want and want.strip().lower() in by_id:
                return by_id[want.strip().lower()]
        if voice_id:
            raise HTTPException(400, f"unknown voice {voice_id!r}; see /v1/models")
        return engine.voices[0]

    def unload_if_idle() -> bool:
        with lock:
            if not engine.loaded or time.time() - state["used"] <= IDLE_UNLOAD:
                return False
            engine.unload()
            _free_cuda()
            return True

    async def reaper():
        while True:
            await asyncio.sleep(min(30.0, max(1.0, IDLE_UNLOAD / 2)))
            if engine.loaded and time.time() - state["used"] > IDLE_UNLOAD:
                if await asyncio.to_thread(unload_if_idle):
                    log.info("unloaded after %.0fs idle", IDLE_UNLOAD)

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(reaper())
        yield
        task.cancel()

    app = FastAPI(title=f"peripato-tts-{engine.name}", lifespan=lifespan)

    @app.get("/health")
    def health():
        return {"ok": True, "engine": engine.name, "model": engine.model, "loaded": engine.loaded}

    @app.get("/v1/models")
    def models():
        return {
            "object": "list",
            "data": [{"id": engine.name, "object": "model", "model": engine.model, "loaded": engine.loaded}],
            "voices": engine.voices,
            "default_voice": engine.default_voice or engine.voices[0]["id"],
            "supports_instructions": engine.supports_instructions,
            "supports_speed": engine.supports_speed,
            "sample_rate": engine.sample_rate,
        }

    def run(req: SpeechRequest):
        voice = pick(req.voice)
        with lock:
            if not engine.loaded:
                t = time.time()
                try:
                    engine.load()
                except Exception:
                    engine.unload()
                    _free_cuda()
                    raise
                log.info("loaded %s in %.1fs", engine.model, time.time() - t)
            state["used"] = time.time()
            torch = None
            try:
                import torch as _t

                if _t.cuda.is_available():
                    torch = _t
                    torch.cuda.reset_peak_memory_stats()
            except Exception:
                torch = None
            t = time.time()
            audio = engine.synthesize(req.input.strip(), voice, req.instructions or None, req.speed, req.seed)
            synth = time.time() - t
            mem = torch.cuda.max_memory_reserved() / 2**20 if torch is not None else None
            state["used"] = time.time()
        return _level(audio), synth, mem, voice

    @app.post("/v1/audio/speech")
    async def speech(req: SpeechRequest):
        if not req.input or not req.input.strip():
            raise HTTPException(400, "empty input")
        if len(req.input) > MAX_CHARS:
            raise HTTPException(413, f"input longer than {MAX_CHARS} characters")
        if req.response_format not in ("wav", None):
            raise HTTPException(400, "only response_format 'wav' is supported")
        try:
            audio, synth, mem, voice = await asyncio.to_thread(run, req)
        except HTTPException:
            raise
        except Exception as e:  # OOM, model errors
            log.exception("synthesis failed")
            raise HTTPException(503, f"{type(e).__name__}: {e}")
        secs = len(audio) / engine.sample_rate
        log.info("voice=%s chars=%d audio=%.1fs synth=%.1fs rtf=%.2f mem=%s", voice["id"], len(req.input), secs,
                 synth, synth / max(secs, 1e-6), f"{mem:.0f}MB" if mem else "-")
        headers = {"X-Synth-Seconds": f"{synth:.3f}", "X-Audio-Seconds": f"{secs:.3f}",
                   "X-Sample-Rate": str(engine.sample_rate)}
        if mem is not None:
            headers["X-Gpu-Mem-MB"] = f"{mem:.0f}"
        return Response(wav_bytes(audio, engine.sample_rate), media_type="audio/wav", headers=headers)

    return app


_SENT_END = re.compile(r"(?<=[.!?。！？…])\s+|\n+")


def split_text(text: str, max_chars: int = 160) -> list[str]:
    """Pieces of up to max_chars, cut at sentence ends (then at spaces); short sentences are kept together."""
    pieces: list[str] = []
    for sent in _SENT_END.split(text):
        sent = sent.strip()
        while len(sent) > max_chars:
            cut = sent.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            pieces.append(sent[:cut].strip())
            sent = sent[cut:].strip()
        if not sent:
            continue
        if pieces and len(pieces[-1]) + len(sent) + 1 <= max_chars:
            pieces[-1] += " " + sent
        else:
            pieces.append(sent)
    return pieces


_CLAUSE_END = re.compile(r"(?<=[,;:，、])\s+")


def halve(text: str) -> list[str]:
    """Two pieces of about equal length, cut at the boundary nearest the middle: a sentence end, else a clause
    end (comma), else a space. One piece back when there is nowhere to cut. Used to retry a piece that a model
    could not finish in one generation."""
    mid = len(text) / 2
    for pat in (_SENT_END, _CLAUSE_END, re.compile(r"\s+")):
        cuts = [m for m in pat.finditer(text) if 0 < m.start() < len(text)]
        if cuts:
            m = min(cuts, key=lambda m: abs(m.start() - mid))
            a, b = text[:m.start()].strip(), text[m.end():].strip()
            if a and b:
                return [a, b]
    return [text]


def ends_abruptly(x: np.ndarray, sr: int) -> bool:
    """Whether the speech is still sounding when the audio stops: its last 20 ms are within 20 dB of the piece's own
    level. A finished sentence fades out first (over 25 dB down in 99 % of 720 VoxCPM2 lines); one the model stopped
    in the middle of its last syllable does not."""
    x = np.asarray(x, dtype=np.float32).reshape(-1)
    tail = x[-max(1, int(0.02 * sr)):]
    whole = float(np.sqrt(np.mean(x * x))) if x.size else 0.0
    return whole > 1e-6 and float(np.sqrt(np.mean(tail * tail))) > 0.1 * whole


def join_pieces(chunks: list[np.ndarray], sr: int, gap: float = 0.2) -> np.ndarray:
    out: list[np.ndarray] = []
    for i, c in enumerate(chunks):
        if i:
            out.append(np.zeros(int(gap * sr), dtype=np.float32))
        out.append(np.asarray(c, dtype=np.float32).reshape(-1))
    return np.concatenate(out) if out else np.zeros(1, dtype=np.float32)
