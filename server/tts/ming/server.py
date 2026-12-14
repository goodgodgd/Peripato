"""Peripato TTS engine: Ming-3.0-tts-0.5b (inclusionAI / Ant Group, MIT), released 2026-10.

Three kinds of voices, all spoken with target language Korean (language_id "ko"):
  - bank voices (server/tts/voicebank.json, engine "ming"): zero-shot cloning (task TTS) of a fixed reference
    clip with its transcript. The same voice for every text; this is what lessons use.
  - "vd-*": voice design. The voice is a free-text description (Chinese, as in upstream's examples:
    the model was trained on Chinese/English captions). Fixed seed per voice.
  - "ip-*": built-in premium voices (Chinese and English native speakers reading Korean).
`instructions` in the request replaces a vd voice's description, or turns an ip voice request into a
FREEFORM request (delivery instruction, the voice is then not fixed). `speed` is ignored: Ming's
BASIC (speed/pitch/volume) control cannot be combined with these tasks.

Upstream source (not a pip package): data/models/src/Ming-3.0-tts (commit c88c023). Its loader hardcodes
bf16. On the RTX 2080 Ti (no native bf16) bf16 still runs: RTF about 1.9, 3.2 GB. PERIPATO_MING_DTYPE=float32
casts the model after loading and turns off upstream's bf16 autocast: RTF about 1.4 but 6.5 GB.

Environment:
  PERIPATO_MODELS_DIR   weights root (default: <repo>/data/models)
  PERIPATO_MING_SRC     upstream source (default: <models>/src/Ming-3.0-tts)
  PERIPATO_MING_DTYPE   bfloat16 (default, upstream behaviour) | float32
  PERIPATO_MING_MAXLEN  fragment size for upstream text splitting (default 80; upstream uses 24, which dropped
                        the later Korean fragments in tests here)
Run: server/tts/run.sh start ming   (port 8723)
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))

import voicebank  # noqa: E402
from ttsbase import Engine, halve, join_pieces, make_app, split_text  # noqa: E402

log = logging.getLogger("peripato.tts.ming")
MODELS = Path(os.environ.get("PERIPATO_MODELS_DIR", HERE.parents[2] / "data" / "models"))
SRC = Path(os.environ.get("PERIPATO_MING_SRC", MODELS / "src" / "Ming-3.0-tts"))
MODEL_DIR = MODELS / "Ming-3.0-tts-0.5b"
DTYPE = os.environ.get("PERIPATO_MING_DTYPE", "bfloat16")
MAX_LENGTH = int(os.environ.get("PERIPATO_MING_MAXLEN", "80"))  # upstream splits text into fragments of about this size
RETRY_DEPTH = 3   # a piece the model could not finish is halved and spoken again, at most this many times over

VOICES = [
    {"id": "vd-peri-calm", "label": "디자인 · 차분한 30대 여성 강의자", "gender": "female", "style": "차분하고 또렷한 설명조",
     "instructions": "三十岁出头的女性大学讲师，用标准首尔口音的韩语讲课。声音清晰沉稳，中低音，吐字精准，语速平稳从容，"
                     "温和而专注，像在耐心地向学生解释一个概念。", "seed": 11},
    {"id": "vd-peri-bright", "label": "디자인 · 밝은 20대 후반 여성 해설자", "gender": "female", "style": "밝고 생기 있는 해설",
     "instructions": "二十多岁的年轻女性科普主持人，用标准韩语讲解。声音明亮有活力，中高音，语气亲切好奇，重点词加重，语速稍快。",
     "seed": 23},
    {"id": "vd-peri-anchor", "label": "디자인 · 안정적인 40대 여성 앵커", "gender": "female", "style": "낮고 신뢰감 있는 낭독",
     "instructions": "四十岁左右的女性新闻主播，用标准韩语播报。声音低沉稳定、有共鸣，吐字非常清晰，语气可信而冷静，节奏均匀。",
     "seed": 37},
    {"id": "vd-pato-playful", "label": "디자인 · 장난기 있는 20대 남성", "gender": "male", "style": "가볍고 재치 있는 맞장구",
     "instructions": "二十五岁左右的年轻男性，用随意的首尔韩语说话。声音明亮轻快，调皮幽默，语速稍快，句尾上扬，像在跟朋友开玩笑。",
     "seed": 41},
    {"id": "vd-pato-curious", "label": "디자인 · 호기심 많은 남성 대학원생", "gender": "male", "style": "엉뚱하게 묻는 학생",
     "instructions": "二十多岁的男性研究生，用韩语提问。好奇心强，有点呆萌，带着惊讶的疑问语气，声音友好放松，语速自然。",
     "seed": 53},
    {"id": "vd-pato-deadpan", "label": "디자인 · 능청스러운 30대 남성", "gender": "male", "style": "낮고 건조한 농담",
     "instructions": "三十多岁的男性，用韩语说话。声音低沉干脆，面无表情地随口开玩笑，语气慵懒从容，带一点笑意。",
     "seed": 67},
    {"id": "ip-xurou", "label": "내장 · 灵叙柔 (여성 앵커, 중국어 화자)", "gender": "female", "style": "단정한 앵커·다큐 낭독",
     "ip": "灵叙柔_高兴", "seed": 5},
    {"id": "ip-caiwei", "label": "내장 · 灵采薇 (여성 과학 해설, 중국어 화자)", "gender": "female", "style": "따뜻하고 차분한 해설",
     "ip": "灵采薇_高兴", "seed": 5},
    {"id": "ip-jiayao", "label": "내장 · 灵嘉肴 (남성 과학 블로거, 중국어 화자)", "gender": "male", "style": "밝고 에너지 있는",
     "ip": "灵嘉肴_中性", "seed": 5},
    {"id": "ip-yifeng", "label": "내장 · 灵逸风 (남성 대학생, 중국어 화자)", "gender": "male", "style": "느긋하고 장난스러운",
     "ip": "灵逸风_高兴", "seed": 5},
]


class MingEngine(Engine):
    name = "ming"
    model = "inclusionAI/Ming-3.0-tts-0.5b"
    sample_rate = 44100
    default_voice = "vd-peri-calm"
    supports_instructions = True

    def __init__(self):
        self._m = None
        self._design = {v["id"]: v for v in VOICES}

    @property
    def voices(self):
        own = [{k: v for k, v in x.items() if k not in ("seed", "ip")} for x in VOICES]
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
        if str(SRC) not in sys.path:
            sys.path.insert(0, str(SRC))
        import torch

        if DTYPE != "bfloat16":
            # Upstream wraps generation in torch.autocast(bfloat16); make those blocks no-ops.
            import contextlib

            import modeling_bailingmm as mb

            class _NoAutocast(contextlib.nullcontext):
                def __init__(self, *a, **k):
                    super().__init__()

            mb.torch = type("T", (), {})()
            for k in dir(torch):
                if not k.startswith("__"):
                    try:
                        setattr(mb.torch, k, getattr(torch, k))
                    except Exception:
                        pass
            mb.torch.autocast = _NoAutocast
            mb.torch.bfloat16 = getattr(torch, DTYPE)
        from ming_tts import MingTTS

        # cache_prompts=False: encoding a prompt samples noise, so a cached prompt would make the output depend on
        # which request came first. Encoding again each time (under the voice's seed) keeps it deterministic.
        m = MingTTS(str(MODEL_DIR), device="cuda:0", text_normalization=False, cache_prompts=False)
        if DTYPE != "bfloat16":
            m.model.to(getattr(torch, DTYPE))
            m.model.llm_dytpe = getattr(torch, DTYPE)
        self.sample_rate = int(m.sample_rate)
        self._m = m
        self._watch_stops()

    def _watch_stops(self):
        """Record, for every fragment upstream generates, whether its stop head ended it. Upstream's decode loop
        also ends silently when it runs out of room (MAX_CACHE_LEN 512 positions shared by the voice's reference
        clip and transcript, the text and the generated audio): the audio then stops mid-sentence, about 13-14 s
        into a long line with a bank voice. Such a fragment has no stop."""
        model, orig = self._m.model, self._m.model.sample
        self._stops: list[bool] = []

        def sample(*a, **k):
            self._stops.append(False)
            for latent, stop in orig(*a, **k):
                if stop:
                    self._stops[-1] = True
                yield latent, stop

        model.sample = sample

    def unload(self):
        self._m = None

    def synthesize(self, text, voice, instructions, speed, seed):
        import torch

        full = self._full(voice["id"])
        if "ref" in full:  # bank voice: clone the reference clip; instructions do not apply
            kw = dict(task="TTS", prompt_wav_path=full["ref"], prompt_text=full["ref_text"], use_spk_emb=True)
        elif "ip" in full and instructions:
            kw = dict(task="FREEFORM", instruction=instructions, use_zero_spk_emb=True)
        elif "ip" in full:
            kw = dict(task="IP", controls={"ip": full["ip"]}, use_zero_spk_emb=True)
        else:
            kw = dict(task="VOICE_DESIGN", controls={"style": instructions or full["instructions"]},
                      use_zero_spk_emb=True)
        s = seed if seed is not None else full.get("seed", 0)

        def speak(piece, depth):
            torch.manual_seed(s)
            self._stops = []
            with torch.inference_mode():
                wav = self._m.synthesize(text=piece, language_id="ko", max_length=MAX_LENGTH, **kw)
            if all(self._stops) or depth >= RETRY_DEPTH:
                if not all(self._stops):
                    log.warning("ming: still cut after %d halvings: %r", depth, piece)
                return [wav.reshape(-1).float().cpu().numpy()]
            parts = halve(piece)
            if len(parts) < 2:
                log.warning("ming: cut and cannot be split: %r", piece)
                return [wav.reshape(-1).float().cpu().numpy()]
            log.info("ming: generation ran out of room, speaking in two pieces: %r", piece)
            return [c for p in parts for c in speak(p, depth + 1)]

        chunks = [c for piece in split_text(text) for c in speak(piece, 0)]
        return join_pieces(chunks, self.sample_rate)


app = make_app(MingEngine())
