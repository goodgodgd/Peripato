"""Peripato TTS engine: Fun-CosyVoice3-0.5B-2512 (FunAudioLLM / Alibaba Tongyi, Apache-2.0).

CosyVoice 3 is a zero-shot model: it speaks in the voice of a reference clip. The references here are
synthetic: Supertonic 3 preset voices rendered by Murmur's Supertonic service (data/models/refs/,
PROVENANCE.txt there). No recording of a real person is used.
  - plain voices: zero-shot mode (reference clip + its transcript), speaker cached at load.
  - voices with "instructions", or a request with `instructions`: instruct2 mode. CosyVoice 3 only follows
    the instruction set it was trained on (see cosyvoice/utils/common.py upstream): e.g. "请非常开心地说一句话。"
    (very happy), "请用尽可能慢地语速说一句话。" (slow), "Please say a sentence in a very soft voice."
`speed` is supported (0.5-2.0, CosyVoice's own time scaling).

CosyVoice's text frontend is bypassed (text_frontend=False): it would spell numbers in Chinese/English.
Upstream source (not a pip package): data/models/src/CosyVoice (commit 074ca6d, as used by Murmur before).

Environment:
  PERIPATO_MODELS_DIR     weights root (default: <repo>/data/models)
  PERIPATO_COSYVOICE_SRC  upstream source (default: <models>/src/CosyVoice)
  PERIPATO_COSYVOICE_FP16 1 (default) or 0
Run: server/tts/run.sh start cosyvoice3   (port 8724)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
os.environ.setdefault("TQDM_DISABLE", "1")

import numpy as np  # noqa: E402

from ttsbase import Engine, join_pieces, make_app, split_text  # noqa: E402

MODELS = Path(os.environ.get("PERIPATO_MODELS_DIR", HERE.parents[2] / "data" / "models"))
SRC = Path(os.environ.get("PERIPATO_COSYVOICE_SRC", MODELS / "src" / "CosyVoice"))
MODEL_DIR = MODELS / "Fun-CosyVoice3-0.5B-2512"
REFS = MODELS / "refs"
FP16 = os.environ.get("PERIPATO_COSYVOICE_FP16", "1") != "0"
PREFIX = "You are a helpful assistant.<|endofprompt|>"

VOICES = [
    {"id": "st-f3", "label": "클론 · Supertonic 여성 3 (아나운서)", "gender": "female", "style": "또렷한 아나운서 톤", "ref": "F3"},
    {"id": "st-f1", "label": "클론 · Supertonic 여성 1 (차분한 낮은 톤)", "gender": "female", "style": "차분한 중저음", "ref": "F1"},
    {"id": "st-f4", "label": "클론 · Supertonic 여성 4 (또렷하고 자신감)", "gender": "female", "style": "자신감 있는 설명", "ref": "F4"},
    {"id": "st-f3-slow", "label": "클론 · 여성 3 천천히", "gender": "female", "style": "느리고 차분하게 (instruct)", "ref": "F3",
     "instructions": "请用尽可能慢地语速说一句话。"},
    {"id": "st-m1", "label": "클론 · Supertonic 남성 1 (활기찬)", "gender": "male", "style": "활기찬 젊은 톤", "ref": "M1"},
    {"id": "st-m4", "label": "클론 · Supertonic 남성 4 (부드럽고 친근)", "gender": "male", "style": "부드럽고 친근", "ref": "M4"},
    {"id": "st-m3", "label": "클론 · Supertonic 남성 3 (발표 톤)", "gender": "male", "style": "신뢰감 있는 발표 톤", "ref": "M3"},
    {"id": "st-m1-happy", "label": "클론 · 남성 1 신나게", "gender": "male", "style": "아주 즐겁게 (instruct)", "ref": "M1",
     "instructions": "请非常开心地说一句话。"},
]


class CosyEngine(Engine):
    name = "cosyvoice3"
    model = "FunAudioLLM/Fun-CosyVoice3-0.5B-2512"
    sample_rate = 24000
    voices = [{k: v for k, v in x.items() if k != "ref"} for x in VOICES]
    default_voice = "st-f3"
    supports_instructions = True
    supports_speed = True

    def __init__(self):
        self._m = None
        self._full = {v["id"]: v for v in VOICES}

    @property
    def loaded(self):
        return self._m is not None

    def load(self):
        for p in (str(SRC / "third_party" / "Matcha-TTS"), str(SRC)):
            if p not in sys.path:
                sys.path.insert(0, p)
        from cosyvoice.cli.cosyvoice import AutoModel

        m = AutoModel(model_dir=str(MODEL_DIR), fp16=FP16)
        self.sample_rate = int(m.sample_rate)
        for ref in sorted({v["ref"] for v in VOICES}):
            wav, txt = REFS / f"supertonic-{ref}.wav", (REFS / f"supertonic-{ref}.txt").read_text().strip()
            m.add_zero_shot_spk(PREFIX + txt, str(wav), ref)
        self._m = m

    def unload(self):
        self._m = None

    def synthesize(self, text, voice, instructions, speed, seed):
        import torch

        full = self._full[voice["id"]]
        instr = instructions if instructions is not None else full.get("instructions")
        speed = float(speed) if speed else 1.0
        chunks = []
        for piece in split_text(text, 120):
            torch.manual_seed(seed if seed is not None else 0)
            if instr:
                gen = self._m.inference_instruct2(piece, f"You are a helpful assistant. {instr}<|endofprompt|>",
                                                  str(REFS / f"supertonic-{full['ref']}.wav"), stream=False,
                                                  speed=speed, text_frontend=False)
            else:
                gen = self._m.inference_zero_shot(piece, "", "", zero_shot_spk_id=full["ref"], stream=False,
                                                  speed=speed, text_frontend=False)
            for out in gen:
                chunks.append(out["tts_speech"].reshape(-1).float().cpu().numpy())
        return join_pieces(chunks, self.sample_rate, gap=0.12)


app = make_app(CosyEngine())
