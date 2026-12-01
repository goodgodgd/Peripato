"""Voice engines and the narrator choice (SPEC 5.3).

  server/tts/engines.json   engines and their voices (written when an engine is installed)
  data/voices/catalog.json  audition samples per voice (data/voices/<engine>/<voice>__A.wav)
  data/settings.json        {"voices": {"peri": {engine, voice, instructions?}, "pato": {...}}}

Every engine speaks the same OpenAI-compatible API: POST /v1/audio/speech {input, voice, response_format:"wav",
instructions?} -> WAV. The two Murmur services are always listed, even before engines.json exists.
페리 is the female main lecturer, 파토 the male sidekick (owner's decision, 2026-12-01).
"""
import json, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
ENGINES = ROOT / 'server' / 'tts' / 'engines.json'
SAMPLES = ROOT / 'data' / 'voices'
SETTINGS = ROOT / 'data' / 'settings.json'

MURMUR = [
    {'id': 'supertonic', 'name': 'Supertonic 3 (Murmur)', 'model': 'supertonic-3', 'license': 'OpenRAIL-M',
     'url': 'http://127.0.0.1:8713/v1/audio/speech', 'device': 'CPU', 'supports_instructions': False,
     'voices': [{'id': v, 'label': l, 'gender': 'female' if v[0] == 'F' else 'male'} for v, l in [
         ('F1', '여성 1 (차분한 낮은 톤)'), ('F2', '여성 2 (밝고 경쾌)'), ('F3', '여성 3 (아나운서)'), ('F4', '여성 4 (또렷하고 자신감)'),
         ('F5', '여성 5 (부드럽고 다정)'), ('M1', '남성 1 (활기찬)'), ('M2', '남성 2 (낮고 묵직)'), ('M3', '남성 3 (신뢰감 있는 발표 톤)'),
         ('M4', '남성 4 (부드럽고 친근)'), ('M5', '남성 5 (따뜻하고 잔잔)')]]},
]
DEFAULT = {'peri': {'engine': 'supertonic', 'voice': 'F3'}, 'pato': {'engine': 'supertonic', 'voice': 'M1'}}


def _read(p, default):
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def engines():
    out = {e['id']: e for e in MURMUR}
    for e in _read(ENGINES, []):
        out[e['id']] = e
    return list(out.values())


def engine(eid):
    for e in engines():
        if e['id'] == eid:
            return e
    raise KeyError('unknown engine %r' % eid)


def catalog():
    return _read(SAMPLES / 'catalog.json', {'lines': {}, 'samples': []})


def settings():
    s = _read(SETTINGS, {})
    v = dict(DEFAULT)
    v.update({k: x for k, x in (s.get('voices') or {}).items() if k in DEFAULT and x.get('engine') and x.get('voice')})
    return {'voices': v}


def save_settings(body):
    cur = settings()
    for k, x in (body.get('voices') or {}).items():
        if k in DEFAULT and x.get('engine') and x.get('voice'):
            engine(x['engine'])
            cur['voices'][k] = {'engine': x['engine'], 'voice': x['voice'], **({'instructions': x['instructions']} if x.get('instructions') else {})}
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding='utf-8')
    return cur


def voice_meta(eid, vid):
    for v in engine(eid).get('voices', []):
        if v['id'] == vid:
            return v
    return {}


def synth_raw(eid, vid, text, instructions=None, timeout=300):
    """WAV bytes from one engine. Voice-level default instructions apply when none are given."""
    e = engine(eid)
    body = {'input': text, 'voice': vid, 'response_format': 'wav'}
    ins = instructions or voice_meta(eid, vid).get('instructions')
    if ins and e.get('supports_instructions'):
        body['instructions'] = ins
    req = urllib.request.Request(e['url'], data=json.dumps(body).encode(), headers={'content-type': 'application/json'})
    return urllib.request.urlopen(req, timeout=timeout).read()
