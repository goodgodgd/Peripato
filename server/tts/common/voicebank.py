"""Peripato voice bank: fixed voices made by cloning one reference recording.

Voice design (a text description -> a new voice) draws the voice again for every text, so the same
"voice" sounds like a different person from sentence to sentence. The bank fixes this: a designed voice
is rendered once as a reference clip, the owner keeps the clips they like, and every later sentence is
cloned from that clip (Ming-3.0 TTS task / VoxCPM2 reference audio).

  server/tts/voicebank.json      the voices: {id, num, name, gender, style, engine, ref_text, source}
  data/voices/refs/<id>.wav      their reference clips (made by server/tts/voicebank.py, not in git)

An engine server lists the bank voices whose `engine` is its own and whose clip exists. The file is read
again whenever it changes, so new voices appear without a restart.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BANK = Path(os.environ.get("PERIPATO_VOICEBANK", ROOT / "server" / "tts" / "voicebank.json"))
REFS = Path(os.environ.get("PERIPATO_VOICE_REFS", ROOT / "data" / "voices" / "refs"))

_cache: dict = {"mtime": None, "voices": []}


def ref_path(vid: str) -> Path:
    return REFS / f"{vid}.wav"


def all_voices() -> list[dict]:
    try:
        mtime = BANK.stat().st_mtime
    except OSError:
        return []
    if _cache["mtime"] != mtime:
        try:
            _cache["voices"] = json.loads(BANK.read_text(encoding="utf-8")).get("voices", [])
            _cache["mtime"] = mtime
        except (OSError, ValueError):
            return _cache["voices"]
    return _cache["voices"]


def label(v: dict) -> str:
    return f"{v['num']} {v['name']}"


def voices_for(engine: str) -> list[dict]:
    """Bank voices this engine clones, as full entries plus `ref` (the clip path); clips not made yet are left out."""
    out = []
    for v in all_voices():
        if v.get("engine") == engine and ref_path(v["id"]).is_file():
            out.append(dict(v, ref=str(ref_path(v["id"]))))
    return out


def public(v: dict) -> dict:
    """The /v1/models form of a bank voice."""
    return {"id": v["id"], "label": label(v), "gender": v["gender"], "style": v.get("style", ""), "bank": True}
