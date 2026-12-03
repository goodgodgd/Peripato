"""Voice engines and the narrator choice (SPEC 5.3).

  server/tts/engines.json   engines and their fixed voices (written when an engine is installed)
  server/tts/voicebank.json voices cloned from one reference clip each (server/tts/common/voicebank.py);
                            listed under their engine once the clip exists in data/voices/refs/
  data/voices/catalog.json  audition samples per voice (data/voices/<engine>/<voice>__A.wav)
  data/settings.json        {"voices": {"peri": {engine, voice, instructions?}, "pato": {...}},
                             "hidden": ["<engine>/<voice>", ...]}   voices deleted on the settings page

Every engine speaks the same OpenAI-compatible API: POST /v1/audio/speech {input, voice, response_format:"wav",
instructions?} -> WAV. The two Murmur services are always listed, even before engines.json exists.
Voice-design voices (a text description, drawn again for every text) are not offered: they sound like a
different person from sentence to sentence. The engines still have them to make the bank's reference clips.
페리 is the female main lecturer, 파토 the male sidekick (owner's decision, 2026-12-01).
"""
import hashlib, json, os, pathlib, re, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'server' / 'tts' / 'common'))
import voicebank as VB  # noqa: E402
ENGINES = ROOT / 'server' / 'tts' / 'engines.json'
SAMPLES = ROOT / 'data' / 'voices'
SETTINGS = pathlib.Path(os.environ.get('PERIPATO_SETTINGS') or ROOT / 'data' / 'settings.json')
TRY_CACHE = SAMPLES / 'cache'

# Example sentences for the settings page (one is picked at the top, every voice row plays it).
# Like a lesson, the text keeps English terms as written and the glossary gives the reading the TTS gets.
# A and B are the audition lines of server/tts/audition.py (pre-made samples in catalog.json).
TRY_LINES = [
    {'id': 'A', 'title': 'Loop Closure', 'who': 'peri', 'glossary': {'(Loop Closure)': '', 'VGGT': '브이지지티'}},
    {'id': 'B', 'title': '메모리 걱정', 'who': 'pato', 'glossary': {}},
    {'id': 'ppo', 'title': 'PPO', 'who': 'peri',
     'text': 'PPO는 정책 경사(Policy Gradient) 방법인데, KL 페널티나 clipping으로 한 번에 바뀌는 폭을 제한합니다. 그래서 학습이 훨씬 안정적이죠.',
     'glossary': {'PPO': '피피오', '(Policy Gradient)': ' 폴리시 그래디언트', 'KL': '케이엘', 'clipping': '클리핑'}},
    {'id': 'attn', 'title': 'Self-Attention', 'who': 'peri',
     'text': 'Transformer의 Self-Attention은 Query와 Key의 내적으로 가중치를 구하고, 그 가중치로 Value를 섞습니다. 토큰이 N개면 비용은 N 제곱으로 늘어나요.',
     'glossary': {'Transformer': '트랜스포머', 'Self-Attention': '셀프 어텐션', 'Query': '쿼리', 'Key': '키', 'Value': '밸류', 'N': '엔'}},
    {'id': 'torch', 'title': 'PyTorch 학습 루프', 'who': 'peri',
     'text': 'PyTorch 학습 루프의 핵심은 forward, loss.backward(), optimizer.step() 세 줄입니다. DDP로 바꾸면 그 사이에 all-reduce가 끼어들어요.',
     'glossary': {'PyTorch': '파이토치', 'forward': '포워드', 'loss.backward()': '로스 닷 백워드', 'optimizer.step()': '옵티마이저 닷 스텝',
                  'DDP': '디디피', 'all-reduce': '올 리듀스'}},
    {'id': 'diff', 'title': 'Diffusion', 'who': 'peri',
     'text': 'Diffusion 모델은 노이즈를 조금씩 걷어 내는 Denoising을 수백 번 반복합니다. DDIM은 그 step 수를 50번 정도로 줄였어요.',
     'glossary': {'Diffusion': '디퓨전', 'Denoising': '디노이징', 'DDIM': '디디아이엠', 'step': '스텝', '50번': '오십 번'}},
    {'id': 'lora', 'title': 'LoRA', 'who': 'pato',
     'text': '잠깐만요, 그럼 LoRA로 fine-tuning하면 VRAM 24GB짜리 RTX 3090 한 장으로도 된다는 거예요?',
     'glossary': {'LoRA': '로라', 'fine-tuning': '파인튜닝', 'VRAM': '브이램', '24GB': '이십사 기가', 'RTX 3090': '알티엑스 삼공구공'}},
    {'id': 'mamba', 'title': 'Mamba', 'who': 'pato',
     'text': '아니, Transformer에 Mamba에 RWKV까지… 이름만 들어도 헷갈리는데, 결국 다 attention을 어떻게 줄이느냐 얘기 아니에요?',
     'glossary': {'Transformer': '트랜스포머', 'Mamba': '맘바', 'RWKV': '알 더블유 케이 브이', 'attention': '어텐션'}},
]

MURMUR = [
    {'id': 'supertonic', 'name': 'Supertonic 3 (Murmur)', 'model': 'supertonic-3', 'license': 'OpenRAIL-M',
     'url': 'http://127.0.0.1:8713/v1/audio/speech', 'device': 'CPU', 'supports_instructions': False,
     'voices': [{'id': v, 'label': v, 'style': l, 'gender': 'female' if v[0] == 'F' else 'male'} for v, l in [
         ('F1', '차분한 낮은 톤'), ('F2', '밝고 경쾌'), ('F3', '아나운서'),
         ('M1', '활기찬'), ('M2', '낮고 묵직'), ('M3', '신뢰감 있는 발표 톤')]]},
]
DEFAULT = {'peri': {'engine': 'supertonic', 'voice': 'F3'}, 'pato': {'engine': 'supertonic', 'voice': 'M1'}}


def _read(p, default):
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def hidden():
    """Voices the owner deleted on the settings page. Only hidden: bank clips and voicebank.json stay as they are,
    so taking an entry out of this list brings the voice back."""
    return set(_read(SETTINGS, {}).get('hidden') or [])


def engines():
    out = {e['id']: dict(e) for e in MURMUR}
    for e in _read(ENGINES, []):
        out[e['id']] = dict(e)
    for e in out.values():
        bank = [VB.public(v) for v in VB.voices_for(e['id'])]
        e['voices'] = bank + [v for v in e.get('voices', []) if v['id'] not in {b['id'] for b in bank}]
    gone = hidden()
    for e in out.values():
        e['voices'] = [v for v in e['voices'] if '%s/%s' % (e['id'], v['id']) not in gone]
    return list(out.values())


def engine(eid):
    for e in engines():
        if e['id'] == eid:
            return e
    raise KeyError('unknown engine %r' % eid)


def catalog():
    return _read(SAMPLES / 'catalog.json', {'lines': {}, 'samples': []})


def try_lines():
    """TRY_LINES with the text of A and B filled in from the audition catalog."""
    cat = catalog().get('lines', {})
    return [dict(x, text=x.get('text') or cat.get(x['id'], '')) for x in TRY_LINES if x.get('text') or cat.get(x['id'])]


def _known(eid, vid):
    try:
        return any(v['id'] == vid for v in engine(eid).get('voices', []))
    except KeyError:
        return False


def settings():
    """Saved narrator voices; a voice that is no longer offered falls back to the default."""
    s = _read(SETTINGS, {})
    v = dict(DEFAULT)
    v.update({k: x for k, x in (s.get('voices') or {}).items() if k in DEFAULT and _known(x.get('engine'), x.get('voice'))})
    return {'voices': v}


def save_settings(body):
    cur = settings()
    for k, x in (body.get('voices') or {}).items():
        if k in DEFAULT and x.get('engine') and x.get('voice'):
            if not _known(x['engine'], x['voice']):
                raise KeyError('unknown voice %s/%s' % (x['engine'], x['voice']))
            ins = x.get('instructions') if not voice_meta(x['engine'], x['voice']).get('bank') else None
            cur['voices'][k] = {'engine': x['engine'], 'voice': x['voice'], **({'instructions': ins} if ins else {})}
    _write(dict(_read(SETTINGS, {}), voices=cur['voices']))
    return cur


def _write(s):
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS.with_suffix('.part')
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding='utf-8')
    tmp.replace(SETTINGS)


def delete_voice(eid, vid):
    """Hide one voice from the settings page and the narrator choice. A voice in use by 페리 or 파토 is refused."""
    if not _known(eid, vid):
        raise KeyError('unknown voice %s/%s' % (eid, vid))
    used = [k for k, x in settings()['voices'].items() if x['engine'] == eid and x['voice'] == vid]
    if used:
        raise ValueError(used)
    s = _read(SETTINGS, {})
    s['hidden'] = sorted(set(s.get('hidden') or []) | {'%s/%s' % (eid, vid)})
    _write(s)


def voice_meta(eid, vid):
    for v in engine(eid).get('voices', []):
        if v['id'] == vid:
            return v
    return {}


def synth_raw(eid, vid, text, instructions=None, timeout=300):
    """WAV bytes from one engine. Voice-level default instructions apply when none are given."""
    e = engine(eid)
    body = {'input': text, 'voice': vid, 'response_format': 'wav'}
    meta = voice_meta(eid, vid)
    ins = instructions or meta.get('instructions')
    if ins and e.get('supports_instructions') and not meta.get('bank'):  # a cloned voice takes no instructions
        body['instructions'] = ins
    req = urllib.request.Request(e['url'], data=json.dumps(body).encode(), headers={'content-type': 'application/json'})
    return urllib.request.urlopen(req, timeout=timeout).read()


def speakable(text, glossary):
    """Text the TTS gets: tags removed, glossary readings in place of the written terms (longest first)."""
    t = re.sub(r'<[^>]+>', '', text)
    for k in sorted(glossary, key=len, reverse=True):
        if re.match(r'^[\w.+-]+$', k, re.A):
            t = re.sub(r'(?<![A-Za-z0-9])' + re.escape(k) + r'(?![A-Za-z0-9])', glossary[k], t)
        else:
            t = t.replace(k, glossary[k])
    return re.sub(r'\s+', ' ', t).strip()


def synth_cached(eid, vid, text, instructions=None):
    """synth_raw for the settings page, kept in data/voices/cache/ so a second listen is instant."""
    if not _known(eid, vid):
        raise KeyError('unknown voice %s/%s' % (eid, vid))
    key = hashlib.sha1(json.dumps([eid, vid, instructions or None, text]).encode()).hexdigest()[:20]
    f = TRY_CACHE / (key + '.wav')
    if not f.exists():
        wav = synth_raw(eid, vid, text, instructions)
        TRY_CACHE.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix('.part')
        tmp.write_bytes(wav)
        tmp.replace(f)
    return f.read_bytes()
