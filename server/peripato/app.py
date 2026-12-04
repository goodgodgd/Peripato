"""Peripato web server (Phase 1 start, SPEC 5.6-5.8): serves the web player and packaged lessons.

  /                      player/index.html (single-page app: library -> series -> watch)
  /api/library           every packaged lesson grouped by series
  /api/lessons/{id}      build/lesson.json of one lesson
  /lessons/{id}/...      scenes/ and build/ of one lesson folder (nothing else: sources stay private)
  /themes/...            design/themes (theme CSS used by scenes)

Run: server/.venv/bin/uvicorn peripato.app:app --app-dir server --host 127.0.0.1 --port 8790
Deployed by Murmur at https://<ID>.<tailnet>/peripato/ behind the Hub login (murmur-app.toml, SPEC 5.7);
never bind a public interface.
"""
import hashlib, json, os, pathlib

from fastapi import FastAPI, HTTPException, Body
from fastapi.responses import FileResponse, JSONResponse, Response

from . import voices as V
from . import resynth as RS
from fastapi.staticfiles import StaticFiles

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = pathlib.Path(os.environ.get('PERIPATO_DATA', ROOT / 'data' / 'lessons'))
PLAYER = ROOT / 'player'

app = FastAPI(title='Peripato', docs_url=None, redoc_url=None)


def lessons():
    out = []
    for f in sorted(DATA.glob('*/build/lesson.json')):
        try:
            out.append(json.loads(f.read_text(encoding='utf-8')))
        except (OSError, ValueError):
            continue
    return out


def summary(L):
    return {k: L.get(k) for k in ('id', 'kind', 'theme', 'title', 'short', 'desc', 'duration', 'created', 'tags')} | {
        'index': L['series'].get('index', 1), 'scenes': len(L['scenes']),
        'thumb': 'lessons/%s/%s' % (L['id'], L['scenes'][0]['thumb']) if L['scenes'] else None,
        'chapters': [{'title': s['title'], 't0': s['t0']} for s in L['scenes']]}


@app.get('/api/library')
def library():
    groups = {}
    for L in lessons():
        s = L['series']
        g = groups.setdefault(s['id'], {'id': s['id'], 'title': s['title'], 'desc': s.get('desc', ''),
                                        'kind': L['kind'], 'lessons': []})
        g['lessons'].append(summary(L))
    for g in groups.values():
        g['lessons'].sort(key=lambda x: x['index'])
        g['count'] = len(g['lessons'])
        g['duration'] = sum(x['duration'] for x in g['lessons'])
        g['thumb'] = g['lessons'][0]['thumb']
        g['updated'] = max(x['created'] or '' for x in g['lessons'])
    ser = sorted(groups.values(), key=lambda g: g['updated'], reverse=True)
    return {'series': ser}


@app.get('/api/lessons/{lid}')
def lesson(lid: str):
    f = DATA / lid / 'build' / 'lesson.json'
    if '/' in lid or not f.exists():
        raise HTTPException(404)
    return JSONResponse(json.loads(f.read_text(encoding='utf-8')))


@app.get('/lessons/{lid}/{path:path}')
def lesson_file(lid: str, path: str):
    base = (DATA / lid).resolve()
    f = (base / path).resolve()
    if not (f.is_relative_to(base / 'scenes') or f.is_relative_to(base / 'build')) or not f.is_file():
        raise HTTPException(404)
    return FileResponse(f, headers={'Cache-Control': 'no-cache'})


@app.get('/api/voices')
def voices():
    """Engines (server/tts/engines.json + Murmur defaults), audition samples, current choice."""
    return {'engines': V.engines(), 'catalog': V.catalog(), 'settings': V.settings(), 'lines': V.try_lines()}


@app.put('/api/settings')
def put_settings(body: dict = Body(...)):
    try:
        return V.save_settings(body)
    except KeyError as e:   # a voice that is not (or no longer) in the list
        raise HTTPException(404, str(e))


@app.delete('/api/voices/{eid}/{vid}')
def delete_voice(eid: str, vid: str):
    """Delete (hide) one voice from the list. 409 when 페리 or 파토 uses it."""
    try:
        V.delete_voice(eid, vid)
    except KeyError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(409, 'in use by ' + ','.join(e.args[0]))
    return voices()


@app.post('/api/tts/try')
def tts_try(body: dict = Body(...)):
    """One voice reading an example sentence ({line: id}, glossary applied) or a custom one ({text}); cached."""
    if body.get('line'):
        ln = next((x for x in V.try_lines() if x['id'] == body['line']), None)
        if not ln:
            raise HTTPException(404, 'unknown line')
        text = V.speakable(ln['text'], ln['glossary'])
    else:
        text = str(body.get('text', ''))[:300].strip()
    if not text:
        raise HTTPException(400, 'empty text')
    try:
        wav = V.synth_cached(body.get('engine'), body.get('voice'), text, body.get('instructions'))
    except KeyError as e:
        raise HTTPException(404, str(e))
    except OSError as e:
        raise HTTPException(502, 'engine not reachable: %s' % e)
    return Response(wav, media_type='audio/wav')


@app.get('/api/resynth')
def resynth_state():
    """Lessons made with an earlier narrator choice, and the progress of the job that re-makes them."""
    want = V.settings()['voices']
    stale = [{'id': L['id'], 'title': L.get('title', L['id'])} for L in lessons() if RS.is_stale(L, want)]
    return {'stale': stale, 'job': RS.state()}


@app.post('/api/resynth')
def resynth_start(body: dict = Body(default={})):
    """Re-synthesise the stale lessons (optional {ids: [...]}) with the current voices, in the background."""
    try:
        RS.start(lessons(), DATA, body.get('ids'))
    except (OSError, KeyError) as e:
        raise HTTPException(502, 'engine not reachable: %s' % e)
    return resynth_state()


@app.get('/voices/{path:path}')
def voice_file(path: str):
    base = V.SAMPLES.resolve()
    f = (base / path).resolve()
    if not f.is_relative_to(base) or not f.is_file() or f.suffix not in ('.wav', '.mp3', '.m4a', '.ogg'):
        raise HTTPException(404)
    return FileResponse(f)


@app.get('/')
@app.get('/index.html')
def index():
    """The page names app.js/app.css with a content hash, so a phone that cached the old files must fetch the new ones.
    (Chromium's reload re-checks only the page, not the files it loads.)"""
    html = (PLAYER / 'index.html').read_text(encoding='utf-8')
    for name in ('app.js', 'app.css'):
        v = hashlib.sha1((PLAYER / name).read_bytes()).hexdigest()[:10]
        html = html.replace('"%s"' % name, '"%s?v=%s"' % (name, v))
    return Response(html, media_type='text/html', headers={'Cache-Control': 'no-cache'})


class Revalidated(StaticFiles):
    """Static files the browser must re-check every time (ETag keeps it cheap), so a deploy shows up at once."""
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers['Cache-Control'] = 'no-cache'
        return r


app.mount('/themes', Revalidated(directory=ROOT / 'design' / 'themes'), name='themes')
app.mount('/', Revalidated(directory=PLAYER, html=True), name='player')
