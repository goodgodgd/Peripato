#!/usr/bin/env python3
"""Make and check the voice bank (server/tts/voicebank.json; see common/voicebank.py for the idea).

  python3 server/tts/voicebank.py make  [--ids v03,v04] [--force]   reference clips for voices that have none
  python3 server/tts/voicebank.py warm  [--ids ...]                 pre-make the settings page samples
  python3 server/tts/voicebank.py check [--ids ...]                 STT transcript of each reference clip

`make` asks the voice's `source` (a design voice of some engine, with an optional seed) to read `ref_text`
and keeps the result as data/voices/refs/<id>.wav. An existing clip is never replaced without --force:
the clips are what the owner listened to and chose. Voices whose source is empty keep a hand-placed clip.
`warm` fills the settings page cache (data/voices/cache) for every example sentence, so listening is instant.
Engines must be running (server/tts/run.sh start). Standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "common"))
sys.path.insert(0, str(HERE.parent))

import voicebank as VB  # noqa: E402

PORTS = {"qwen3": 8721, "voxcpm2": 8722, "ming": 8723}


def speech(engine: str, voice: str, text: str, seed: int | None = None) -> bytes:
    body = {"input": text, "voice": voice, "response_format": "wav"}
    if seed is not None:
        body["seed"] = seed
    req = urllib.request.Request(f"http://127.0.0.1:{PORTS[engine]}/v1/audio/speech", data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return r.read()


def pick(ids: str) -> list[dict]:
    want = set(filter(None, ids.split(",")))
    return [v for v in VB.all_voices() if not want or v["id"] in want]


def make(a):
    VB.REFS.mkdir(parents=True, exist_ok=True)
    for v in pick(a.ids):
        f, src = VB.ref_path(v["id"]), v.get("source") or {}
        if f.exists() and not a.force:
            print(f"{v['id']}: clip exists, kept")
            continue
        if not src.get("voice"):
            print(f"{v['id']}: no source; place the clip by hand at {f}")
            continue
        wav = speech(src["engine"], src["voice"], v["ref_text"], src.get("seed"))
        tmp = f.with_suffix(".part")
        tmp.write_bytes(wav)
        tmp.replace(f)
        print(f"{v['id']}: {src['engine']}/{src['voice']} -> {f}", flush=True)


def check(a):
    import audition

    for v in pick(a.ids):
        f = VB.ref_path(v["id"])
        if f.exists():
            hyp = audition.transcribe(f.read_bytes())
            print(f"{v['id']} {VB.label(v)} cer={audition.cer(v['ref_text'], hyp):.2f}  {hyp}", flush=True)


def warm(a):
    from peripato import voices as V

    lines = V.try_lines()
    for v in pick(a.ids):
        if not VB.ref_path(v["id"]).exists():
            continue
        for ln in lines:
            V.synth_cached(v["engine"], v["id"], V.speakable(ln["text"], ln["glossary"]))
        print(f"{v['id']} {VB.label(v)}: {len(lines)} samples ready", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["make", "warm", "check"])
    ap.add_argument("--ids", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    {"make": make, "warm": warm, "check": check}[a.cmd](a)


if __name__ == "__main__":
    main()
