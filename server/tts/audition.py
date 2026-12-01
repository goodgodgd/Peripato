#!/usr/bin/env python3
"""Make audition samples for every voice in server/tts/engines.json and score them with the STT.

  python3 server/tts/audition.py [--engines qwen3,ming] [--voices id1,id2] [--force]

Female voices read line A (페리), male voices line B (파토); voices listed in CROSS also read the other line.
Each engine's "readings" (engines.json) are applied to the text before it is sent: English terms the
engine misreads are replaced by their Hangul reading. Samples go to data/voices/<engine>/<voice>__<line>.wav;
data/voices/catalog.json gets one entry per sample with seconds, rtf (synthesis time / audio length,
measured after a warm-up request), gpu_mem_mb (engines of this repo only), the STT transcript and the
character error rate against the text that was sent (cer; flagged when > 0.15).
Standard library only; the STT is Murmur's faster-whisper service at :8701.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import time
import urllib.request
import uuid
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINES = ROOT / "server" / "tts" / "engines.json"
OUT = ROOT / "data" / "voices"
STT = "http://127.0.0.1:8701/v1/audio/transcriptions"
LINES = {
    "A": "루프 클로저(Loop Closure)는 로봇이 예전에 왔던 곳을 알아보는 순간입니다. 그때 쌓인 오차를 한 번에 "
         "바로잡을 수 있죠. VGGT 같은 피드포워드 모델은 이 과정을 어떻게 바꿀까요?",
    "B": "잠깐만요, 그럼 지도가 1킬로미터쯤 길어지면 메모리가 먼저 터지는 거 아니에요? 저는 노트북 팬 소리부터 "
         "걱정되는데요.",
}
# (engine, voice) pairs that read both lines, at most 2 per gender, for comparison.
CROSS = {("qwen3", "vd-peri-calm"), ("cosyvoice3", "st-f3"), ("qwen3", "vd-pato-playful"), ("cosyvoice3", "st-m1")}
CER_FLAG = 0.15

# Normalisation used only for scoring: both the sent text and the transcript are mapped to Hangul,
# so "VGGT" vs "브이지지티" or "1km" vs "1킬로미터" do not count as errors.
_SCORE_MAP = [
    (r"loop\s*clos(?:ure|er)", "루프클로저"), (r"vggt|bggt|v\s*g\s*g\s*t", "브이지지티"),
    (r"1\s*km(?![a-z])", "일킬로미터"), (r"(?<![a-z])km(?![a-z])", "킬로미터"), (r"1\s*킬로", "일킬로"), (r"펜\s*소리", "팬소리"),
]


def norm(s: str) -> str:
    s = s.lower()
    for pat, rep in _SCORE_MAP:
        s = re.sub(pat, rep, s)
    return re.sub(r"[^0-9a-z가-힣]", "", s)


def cer(ref: str, hyp: str) -> float:
    r, h = norm(ref), norm(hyp)
    prev = list(range(len(h) + 1))
    for i, rc in enumerate(r, 1):
        cur = [i] + [0] * len(h)
        for j, hc in enumerate(h, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (rc != hc))
        prev = cur
    return prev[-1] / max(len(r), 1)


def apply_readings(text: str, readings: dict) -> str:
    for k, v in readings.items():
        text = text.replace(k, v)
    return re.sub(r"\s+", " ", text).strip()


def speak(url: str, voice: str, text: str, timeout=1800):
    body = json.dumps({"input": text, "voice": voice, "response_format": "wav"}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data, headers = r.read(), {k.lower(): v for k, v in r.headers.items()}
    return data, time.time() - t, headers


def transcribe(wav: bytes) -> str:
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\nko\r\n"
            f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.wav\"\r\n"
            f"Content-Type: audio/wav\r\n\r\n").encode() + wav + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(STT, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())["text"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engines", default="")
    ap.add_argument("--voices", default="")
    ap.add_argument("--force", action="store_true", help="re-synthesise samples that exist")
    ap.add_argument("--rescore", action="store_true", help="only recompute cer/flag from stored transcripts")
    a = ap.parse_args()
    engines = json.loads(ENGINES.read_text())
    want_e = set(filter(None, a.engines.split(",")))
    want_v = set(filter(None, a.voices.split(",")))
    cat_path = OUT / "catalog.json"
    catalog = json.loads(cat_path.read_text()) if cat_path.exists() else {"lines": LINES, "samples": []}
    catalog["lines"] = LINES
    samples = {(s["engine"], s["voice"], s["line"]): s for s in catalog["samples"]}
    if a.rescore:
        for s in catalog["samples"]:
            s["cer"] = round(cer(s["text"], s["transcript"]), 3)
            s["flag"] = s["cer"] > CER_FLAG
        cat_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
        return

    for eng in engines:
        if want_e and eng["id"] not in want_e:
            continue
        readings = eng.get("readings", {})
        for v in eng["voices"]:
            if want_v and v["id"] not in want_v:
                continue
            lines = ["A"] if v["gender"] == "female" else ["B"]
            if (eng["id"], v["id"]) in CROSS:
                lines = ["A", "B"]
            todo = [ln for ln in lines if a.force or not (OUT / eng["id"] / f"{v['id']}__{ln}.wav").exists()
                    or (eng["id"], v["id"], ln) not in samples]
            if not todo:
                continue
            try:
                speak(eng["url"], v["id"], "네, 좋아요.")  # warm-up: model load, CUDA graphs, checkpoint switch
            except Exception as e:  # noqa: BLE001
                print(f"!! {eng['id']}/{v['id']} warm-up failed: {e}")
                continue
            for ln in todo:
                text = apply_readings(LINES[ln], readings)
                try:
                    wav, wall, hdr = speak(eng["url"], v["id"], text)
                except Exception as e:  # noqa: BLE001
                    print(f"!! {eng['id']}/{v['id']} line {ln} failed: {e}")
                    continue
                f = OUT / eng["id"] / f"{v['id']}__{ln}.wav"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(wav)
                with wave.open(io.BytesIO(wav)) as w:
                    secs = w.getnframes() / w.getframerate()
                synth = float(hdr.get("x-synth-seconds", wall))
                hyp = transcribe(wav)
                c = cer(text, hyp)
                s = {"engine": eng["id"], "voice": v["id"], "label": v["label"], "gender": v["gender"],
                     "style": v.get("style", ""), "line": ln, "file": f"{eng['id']}/{v['id']}__{ln}.wav",
                     "seconds": round(secs, 2), "rtf": round(synth / secs, 3), "text": text,
                     "readings_applied": text != LINES[ln], "transcript": hyp, "cer": round(c, 3),
                     "flag": c > CER_FLAG}
                if "x-gpu-mem-mb" in hdr:
                    s["gpu_mem_mb"] = int(float(hdr["x-gpu-mem-mb"]))
                samples[(eng["id"], v["id"], ln)] = s
                print(f"{eng['id']:11s} {v['id']:18s} {ln} {secs:5.1f}s rtf={s['rtf']:.2f} cer={c:.3f}"
                      f"{' FLAG' if s['flag'] else ''}  {hyp}", flush=True)
                catalog["samples"] = sorted(samples.values(), key=lambda s: (s["engine"], s["gender"], s["voice"], s["line"]))
                cat_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
