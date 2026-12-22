"""Peripato TTS engine: VoxCPM2 (OpenBMB, Apache-2.0), 2B, 30 languages, 48 kHz.

Voices are voice-design prompts: VoxCPM2 reads a description in parentheses in front of the text,
"(A calm woman in her thirties...)안녕하세요", and needs no reference audio. Each voice has a fixed seed;
the timbre can still drift a little between different texts. `instructions` in the request replaces the
voice's description. `speed` is ignored.
Bank voices (server/tts/voicebank.json, engine "voxcpm2") clone a fixed reference clip instead: the clip is
given both as reference audio and as a continuation prompt with its transcript, so every text gets the
same voice. Instructions do not apply to them.

The checkpoint is bf16; the RTX 2080 Ti has no bf16 kernels, so the runtime dtype is forced to
PERIPATO_VOXCPM_DTYPE (default float16) by replacing voxcpm's dtype picker.

Environment:
  PERIPATO_MODELS_DIR      weights root (default: <repo>/data/models)
  PERIPATO_VOXCPM_DTYPE    float16 (default) | float32 | bfloat16
  PERIPATO_VOXCPM_STEPS    diffusion steps (default 10)   PERIPATO_VOXCPM_CFG  guidance (default 2.0)
Run: server/tts/run.sh start voxcpm2   (port 8722)
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))

import numpy as np  # noqa: E402

import voicebank  # noqa: E402
from ttsbase import Engine, ends_abruptly, join_pieces, make_app, split_text  # noqa: E402

log = logging.getLogger("peripato.tts.voxcpm2")
MODELS = Path(os.environ.get("PERIPATO_MODELS_DIR", HERE.parents[2] / "data" / "models"))
MODEL_DIR = MODELS / "VoxCPM2"
DTYPE = os.environ.get("PERIPATO_VOXCPM_DTYPE", "float16")
STEPS = int(os.environ.get("PERIPATO_VOXCPM_STEPS", "10"))
CFG = float(os.environ.get("PERIPATO_VOXCPM_CFG", "2.0"))
TAKES = 4  # a piece whose audio stops in the middle of a syllable is spoken at most this many times

VOICES = [
    {"id": "peri-calm", "label": "디자인 · 차분한 30대 여성 강의자", "gender": "female", "style": "차분하고 또렷한 설명조",
     "instructions": "A Korean woman in her early thirties, a university lecturer, calm and clear voice, "
                     "steady pace, warm but focused", "seed": 11},
    {"id": "peri-bright", "label": "디자인 · 밝은 20대 후반 여성 해설자", "gender": "female", "style": "밝고 생기 있는 해설",
     "instructions": "A young Korean woman in her late twenties, bright and lively science presenter, "
                     "friendly and curious tone", "seed": 23},
    {"id": "peri-anchor", "label": "디자인 · 안정적인 40대 여성 앵커", "gender": "female", "style": "낮고 신뢰감 있는 낭독",
     "instructions": "A Korean woman in her forties, news anchor voice, low and stable, precise and trustworthy",
     "seed": 37},
    {"id": "pato-playful", "label": "디자인 · 장난기 있는 20대 남성", "gender": "male", "style": "가볍고 재치 있는 맞장구",
     "instructions": "A young Korean man in his mid twenties, playful and witty, light bright voice, "
                     "slightly fast, joking with a friend", "seed": 41},
    {"id": "pato-curious", "label": "디자인 · 호기심 많은 남성 대학원생", "gender": "male", "style": "엉뚱하게 묻는 학생",
     "instructions": "A Korean male graduate student, curious and a bit goofy, surprised questioning tone, "
                     "friendly relaxed voice", "seed": 53},
    {"id": "pato-deadpan", "label": "디자인 · 능청스러운 30대 남성", "gender": "male", "style": "낮고 건조한 농담",
     "instructions": "A Korean man in his thirties, low dry deadpan voice, laid-back, casual humor", "seed": 67},
]


class VoxEngine(Engine):
    name = "voxcpm2"
    model = "openbmb/VoxCPM2"
    sample_rate = 48000
    default_voice = "peri-calm"
    supports_instructions = True

    def __init__(self):
        self._m = None
        self._design = {v["id"]: v for v in VOICES}

    @property
    def voices(self):
        own = [{k: v for k, v in x.items() if k != "seed"} for x in VOICES]
        return [voicebank.public(v) for v in voicebank.voices_for(self.name)] + own

    def _full(self, vid):
        for v in voicebank.voices_for(self.name):
            if v["id"] == vid:
                return v
        return self._design[vid]

    @property
    def loaded(self):
        return self._m is not None

    def load(self):
        import voxcpm.model.voxcpm2 as vm
        from voxcpm import VoxCPM

        vm.pick_runtime_dtype = lambda device, configured: DTYPE
        self._m = VoxCPM(voxcpm_model_path=str(MODEL_DIR), zipenhancer_model_path=None, enable_denoiser=False,
                         optimize=False, device="cuda")
        self.sample_rate = int(self._m.tts_model.sample_rate)

    def unload(self):
        self._m = None

    def synthesize(self, text, voice, instructions, speed, seed):
        import torch

        full = self._full(voice["id"])
        if "ref" in full:
            desc, clone = None, dict(reference_wav_path=full["ref"], prompt_wav_path=full["ref"], prompt_text=full["ref_text"])
        else:
            desc, clone = (instructions if instructions is not None else full["instructions"]), {}
        s = seed if seed is not None else full.get("seed", 0)

        def speak(piece):
            """The model sometimes stops in the middle of the last syllable, and does so again with the same seed:
            such a take is spoken again with the next seeds. The first take is kept when none of them ends well."""
            first = None
            for k in range(TAKES):
                torch.manual_seed(s + k)
                wav = np.asarray(self._m.generate(text=f"({desc}){piece}" if desc else piece, cfg_value=CFG,
                                                  inference_timesteps=STEPS, normalize=False, denoise=False, **clone),
                                 dtype=np.float32)
                if not ends_abruptly(wav, self.sample_rate):
                    return wav
                log.info("voxcpm2: take %d (seed %d) stops abruptly: %r", k + 1, s + k, piece)
                first = wav if first is None else first
            log.warning("voxcpm2: every take stops abruptly: %r", piece)
            return first

        return join_pieces([speak(piece) for piece in split_text(text)], self.sample_rate)


app = make_app(VoxEngine())
