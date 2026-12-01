"""Peripato TTS engine: Qwen3-TTS 1.7B (Alibaba Qwen, Apache-2.0).

Two checkpoints behind one service; only one is in VRAM at a time (switching voices across them reloads):
  - VoiceDesign  (voices "vd-*"): the voice is described in natural language (`instruct`), no reference audio.
    Each voice has a fixed seed so the same request gives the same voice; a different text can still
    drift a little in timbre, which is how voice design works.
  - CustomVoice  (voices "cv-*"): nine preset speakers (Sohee is the native Korean one) plus an optional
    style instruction.
`instructions` in the request replaces the voice's own instruction (VoiceDesign: the whole description,
CustomVoice: the style). `speed` is ignored (no speed control). Runs through faster-qwen3-tts (CUDA graphs)
in float16, because the RTX 2080 Ti has no bf16 kernels.

Environment:
  PERIPATO_MODELS_DIR    weights root (default: <repo>/data/models)
  PERIPATO_QWEN3_DTYPE   float16 (default) or float32
Run: server/tts/run.sh start qwen3   (port 8721)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))

import numpy as np  # noqa: E402

from ttsbase import Engine, join_pieces, make_app, split_text  # noqa: E402

MODELS = Path(os.environ.get("PERIPATO_MODELS_DIR", HERE.parents[2] / "data" / "models"))
DTYPE = os.environ.get("PERIPATO_QWEN3_DTYPE", "float16")
CKPT = {
    "vd": MODELS / "Qwen3-TTS-12Hz-1.7B-VoiceDesign",
    "cv": MODELS / "Qwen3-TTS-12Hz-1.7B-CustomVoice",
}

# Voice-design descriptions are in English: the model was trained with Chinese and English instructions.
VOICES = [
    # --- VoiceDesign, female (페리 candidates)
    {"id": "vd-peri-calm", "label": "디자인 · 차분한 30대 여성 강의자", "gender": "female", "style": "차분하고 또렷한 설명조",
     "instructions": "A Korean woman in her early thirties, a university lecturer. Calm, clear, mid-low pitch, "
                     "standard Seoul accent, precise articulation, steady unhurried pace, warm but focused, "
                     "explaining a concept to students.", "seed": 11},
    {"id": "vd-peri-bright", "label": "디자인 · 밝은 20대 후반 여성 해설자", "gender": "female", "style": "밝고 생기 있는 해설",
     "instructions": "A Korean woman in her late twenties, a science communicator. Bright, lively mid-high pitch, "
                     "standard Seoul accent, friendly and curious, stresses key words, moderately brisk pace.",
     "seed": 23},
    {"id": "vd-peri-anchor", "label": "디자인 · 안정적인 40대 여성 앵커", "gender": "female", "style": "낮고 신뢰감 있는 낭독",
     "instructions": "A Korean woman in her forties with a news-anchor voice. Low, stable, resonant timbre, "
                     "very precise pronunciation, trustworthy and composed, even rhythm.", "seed": 37},
    # --- VoiceDesign, male (파토 candidates)
    {"id": "vd-pato-playful", "label": "디자인 · 장난기 있는 20대 남성", "gender": "male", "style": "가볍고 재치 있는 맞장구",
     "instructions": "A Korean man in his mid twenties. Playful, light and witty, bright mid pitch, casual Seoul "
                     "speech, slightly fast, voice rising at the end as if joking with a friend.", "seed": 41},
    {"id": "vd-pato-curious", "label": "디자인 · 호기심 많은 남성 대학원생", "gender": "male", "style": "엉뚱하게 묻는 학생",
     "instructions": "A Korean male graduate student in his twenties. Curious and a bit goofy, asks questions with "
                     "surprised intonation, friendly relaxed voice, natural conversational pace.", "seed": 53},
    {"id": "vd-pato-deadpan", "label": "디자인 · 능청스러운 30대 남성", "gender": "male", "style": "낮고 건조한 농담",
     "instructions": "A Korean man in his thirties. Low, dry, deadpan delivery, tosses jokes casually, "
                     "relaxed and laid-back pace, slight smile in the voice.", "seed": 67},
    # --- CustomVoice presets (+ style instruction)
    {"id": "cv-sohee", "label": "프리셋 · 소희 (한국어 여성)", "gender": "female", "style": "기본 (따뜻함)",
     "speaker": "sohee", "instructions": ""},
    {"id": "cv-sohee-lecture", "label": "프리셋 · 소희 강의조", "gender": "female", "style": "차분한 강의조",
     "speaker": "sohee", "instructions": "Speak calmly and clearly, like a lecturer explaining a concept step by step."},
    {"id": "cv-sohee-bright", "label": "프리셋 · 소희 밝게", "gender": "female", "style": "밝고 경쾌",
     "speaker": "sohee", "instructions": "Speak brightly and cheerfully, with lively energy."},
    {"id": "cv-aiden-witty", "label": "프리셋 · 에이든 (남성, 영어 화자)", "gender": "male", "style": "밝고 장난스러움",
     "speaker": "aiden", "instructions": "Speak in a playful, witty, lighthearted tone."},
    {"id": "cv-ryan-witty", "label": "프리셋 · 라이언 (남성, 영어 화자)", "gender": "male", "style": "활기차고 리듬감",
     "speaker": "ryan", "instructions": "Speak in a playful, witty, lighthearted tone."},
    {"id": "cv-dylan", "label": "프리셋 · 딜런 (남성, 중국어 화자)", "gender": "male", "style": "젊고 맑음",
     "speaker": "dylan", "instructions": "Speak casually and cheerfully, like a friend joking around."},
]


class Qwen3Engine(Engine):
    name = "qwen3"
    model = "Qwen3-TTS-12Hz-1.7B (VoiceDesign + CustomVoice)"
    sample_rate = 24000
    voices = [{k: v for k, v in x.items() if k not in ("seed", "speaker")} for x in VOICES]
    default_voice = "vd-peri-calm"
    supports_instructions = True

    def __init__(self):
        self._m = None
        self._kind = None
        self._full = {v["id"]: v for v in VOICES}

    @property
    def loaded(self):
        return self._m is not None

    def _load_kind(self, kind):
        if self._m is not None and self._kind == kind:
            return
        self.unload()
        import gc

        import torch
        from faster_qwen3_tts import FasterQwen3TTS

        gc.collect()
        torch.cuda.empty_cache()
        m = FasterQwen3TTS.from_pretrained(str(CKPT[kind]), device="cuda", dtype=DTYPE)
        m.warmup(prefill_len=100)
        self._m, self._kind = m, kind

    def load(self):
        pass  # the checkpoint is picked by the voice in synthesize()

    def unload(self):
        self._m = None
        self._kind = None

    def synthesize(self, text, voice, instructions, speed, seed):
        import torch

        full = self._full[voice["id"]]
        kind = "cv" if "speaker" in full else "vd"
        self._load_kind(kind)
        instr = instructions if instructions is not None else full.get("instructions") or None
        chunks = []
        for piece in split_text(text):
            torch.manual_seed(seed if seed is not None else full.get("seed", 0))
            max_tokens = int(12 * (3.0 + 0.5 * len(piece)))
            kw = dict(text=piece, language="Korean", max_new_tokens=max_tokens, temperature=0.9, top_p=0.8)
            if kind == "cv":
                wavs, sr = self._m.generate_custom_voice(speaker=full["speaker"], instruct=instr, **kw)
            else:
                wavs, sr = self._m.generate_voice_design(instruct=instr or full["instructions"], **kw)
            chunks.append(np.asarray(wavs[0], dtype=np.float32))
        return join_pieces(chunks, self.sample_rate)


app = make_app(Qwen3Engine())
