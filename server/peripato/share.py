"""Share links (Phase 2, SPEC 7.1): one link opens one 강의 (a series and all its episodes) read-only.

A link is https://<ID>.<tailnet>/peripato/share/<key>/ . The Murmur Hub lets GET/HEAD under share/
through without its login (murmur-app.toml `public`), so the key is the only thing that guards a lesson:
it is random and unguessable, and revoking a link deletes its key at once.

The links live in data/shares.json:  {"<key>": {"series": "<series id>", "created": "<ISO time>"}}
"""
import datetime, json, os, pathlib, re, secrets

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILE = pathlib.Path(os.environ.get('PERIPATO_SHARES') or ROOT / 'data' / 'shares.json')
KEY_RE = re.compile(r'^[A-Za-z0-9_-]{16,64}$')


def _read():
    try:
        d = json.loads(FILE.read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(d):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix('.part')
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
    tmp.replace(FILE)


def links(series=None):
    """Every link, or those of one series, oldest first."""
    out = [{'key': k, **v} for k, v in _read().items() if series is None or v.get('series') == series]
    return sorted(out, key=lambda x: x.get('created', ''))


def create(series):
    """The series' link: the one it already has, else a new one."""
    have = links(series)
    if have:
        return have[0]
    d = _read()
    key = secrets.token_urlsafe(12)   # 16 characters, 96 bits
    d[key] = {'series': series, 'created': datetime.datetime.now().isoformat(timespec='seconds')}
    _write(d)
    return {'key': key, **d[key]}


def revoke(key):
    """Delete a link. False when there was none."""
    d = _read()
    if key not in d:
        return False
    del d[key]
    _write(d)
    return True


def series_of(key):
    """The series a key opens, or None for a key that is malformed, unknown or revoked."""
    if not KEY_RE.match(key or ''):
        return None
    return (_read().get(key) or {}).get('series')
