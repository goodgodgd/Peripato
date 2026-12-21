"""Peripato web server (Phase 1 start, SPEC 5.6-5.8): serves the web player and packaged lessons.

  /                      player/index.html (single-page app: library -> series -> watch)
  /api/library           every packaged lesson grouped by series
  /api/lessons/{id}      build/lesson.json of one lesson
  /lessons/{id}/...      scenes/, build/ and reading.json (the text of the reading view) of one lesson folder
                         (nothing else: sources stay private)
  /themes/...            design/themes (theme CSS used by scenes)
  /api/shares            share links of a 강의 (owner only: list, create, revoke)
  /share/<key>/...       what one share link opens, read-only: the same read routes (view) scoped to its one series,
                         plus the player files, icons and themes the page loads (share_files)

Run: server/.venv/bin/uvicorn peripato.app:app --app-dir server --host 127.0.0.1 --port 8790
Deployed by Murmur at https://<ID>.<tailnet>/peripato/ behind the Hub login (murmur-app.toml, SPEC 5.7);
only share/ passes the login (GET/HEAD, SPEC 7.1). Never bind a public interface.
"""
import hashlib, json, logging, mimetypes, os, pathlib

from fastapi import APIRouter, Body, Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response

from . import share as SH
from . import voices as V
from . import resynth as RS
from . import store
from fastapi.staticfiles import StaticFiles

mimetypes.add_type('application/manifest+json', '.webmanifest')   # home-screen shortcut: name and icon
# The shortcut's manifest and icons. pwa/ is public at the Hub (murmur-app.toml): a phone fetches the manifest without the login cookie.
PWA = {'pwa/' + n for n in ('manifest.webmanifest', 'icon.svg', 'icon-192.png', 'icon-512.png')}
PLAYER_FILES = ('app.js', 'clock.js', 'app.css')   # what index.html loads from player/: content-hashed, also on share links

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = pathlib.Path(os.environ.get('PERIPATO_DATA', ROOT / 'data' / 'lessons'))
PLAYER = ROOT / 'player'
THEMES = ROOT / 'design' / 'themes'

app = FastAPI(title='Peripato', docs_url=None, redoc_url=None)
log = logging.getLogger('peripato')


@app.exception_handler(store.BrokenFile)
def broken_file(request, e):
    """A broken data file (shares.json, settings.json) is shown, not read as empty and written over. The owner's pages
    get the file and the reason; a share link (no login) only learns that the server cannot answer: the log has it."""
    log.error('%s %s: %s', request.method, request.url.path, e)
    shared = getattr(request.state, 'shared', False)     # set by scope() before it reads shares.json
    return JSONResponse({'detail': 'server data file is broken' if shared else str(e)}, status_code=500)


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


def scope(request: Request):
    """The series a request may see: None = all of them (the owner's pages, behind the Hub login); under
    /share/<key>/ the link's one series (404 for an unknown or revoked key). Every read route asks this."""
    key = request.path_params.get('key')
    if key is None:
        return None
    request.state.shared = True          # before reading shares.json: an error on the way must not show paths
    return shared_series(key)


def visible(sc, lid):
    return sc is None or any(x['id'] == lid for x in sc['lessons'])


# the read routes, mounted twice (below): as they are for the owner, and under /share/{key} for a link
view = APIRouter()

# lesson.json fields only the owner gets (package.py LESSON_JSON): where the lesson was made, by which session, and
# (in "series") the series plan file's path. A share link's lesson.json leaves them out, by either way it is read
# (api/lessons, lessons/<id>/build/lesson.json).
OWNER_ONLY = ('workspace', 'session', 'series.plan')


def for_link(L):
    out = {k: v for k, v in L.items() if k not in OWNER_ONLY}
    if isinstance(out.get('series'), dict):
        out['series'] = {k: v for k, v in out['series'].items() if 'series.' + k not in OWNER_ONLY}
    return out


@view.get('/api/library')
def library(sc=Depends(scope)):
    return {'series': series_list()} if sc is None else {'series': [sc], 'shared': True}


def series_list():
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
    return sorted(groups.values(), key=lambda g: g['updated'], reverse=True)


@view.get('/api/lessons/{lid}')
def lesson(lid: str, sc=Depends(scope)):
    f = DATA / lid / 'build' / 'lesson.json'
    if '/' in lid or not f.exists() or not visible(sc, lid):
        raise HTTPException(404)
    L = json.loads(f.read_text(encoding='utf-8'))
    return JSONResponse(L if sc is None else for_link(L))


@view.get('/lessons/{lid}/{path:path}')
def lesson_file(lid: str, path: str, sc=Depends(scope)):
    base = (DATA / lid).resolve()
    f = (base / path).resolve()
    reading = f == base / 'reading.json'            # the reading view's text: summaries and details only (SPEC 7)
    if not (reading or f.is_relative_to(base / 'scenes') or f.is_relative_to(base / 'build')) or not f.is_file() \
            or not visible(sc, lid):
        raise HTTPException(404)
    if sc is not None and f.suffix == '.json' and not reading:   # a link gets lesson.json (without the owner's fields),
        if f != (base / 'build' / 'lesson.json').resolve():      # reading.json, no other json
            raise HTTPException(404)                             # (a cut packaging leaves build/lesson.new.json)
        return lesson(lid, sc)
    return FileResponse(f, headers={'Cache-Control': 'no-cache'})


@app.get('/api/shares')
def shares(series: str):
    return {'links': SH.links(series)}


@app.post('/api/shares')
def share_create(body: dict = Body(...)):
    """The share link of one 강의 (series): the one it has, else a new one."""
    sid = str(body.get('series', ''))
    if not any(s['id'] == sid for s in series_list()):
        raise HTTPException(404, 'unknown series')
    return SH.create(sid)


@app.delete('/api/shares/{key}')
def share_revoke(key: str):
    if not SH.revoke(key):
        raise HTTPException(404)
    return {'ok': True}


def shared_series(key):
    sid = SH.series_of(key)
    s = next((x for x in series_list() if x['id'] == sid), None) if sid else None
    if not s:
        raise HTTPException(404)
    return s


@app.get('/share/{key}')
def share_slash(key: str, sc=Depends(scope)):
    return RedirectResponse('/share/%s/' % key)   # the Hub puts /peripato in front


# what a share page loads besides the read routes: the player files, its home-screen icons and the themes. The owner
# gets these from the StaticFiles mounts at the end; a link gets them here, only for a live key.
share_files = APIRouter(dependencies=[Depends(scope)])


def no_cache(f):
    return FileResponse(f, headers={'Cache-Control': 'no-cache'})


def player_file(name):
    return lambda: no_cache(PLAYER / name)


for _name in PLAYER_FILES + tuple(sorted(PWA)):
    share_files.add_api_route('/' + _name, player_file(_name), methods=['GET'], include_in_schema=False)


@share_files.get('/themes/{path:path}')
def share_theme(path: str):
    base = THEMES.resolve()
    f = (base / path).resolve()
    if not f.is_relative_to(base) or not f.is_file():
        raise HTTPException(404)
    return no_cache(f)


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


@view.get('/')
@view.get('/index.html')
def index(sc=Depends(scope)):
    """The page names app.js/app.css with a content hash, so a phone that cached the old files must fetch the new ones.
    (Chromium's reload re-checks only the page, not the files it loads.)"""
    html = (PLAYER / 'index.html').read_text(encoding='utf-8')
    for name, f in [(n, PLAYER / n) for n in PLAYER_FILES] + [
                    ('themes/shell/steps.js', THEMES / 'shell' / 'steps.js')]:   # the scene rules, shared with previews
        v = hashlib.sha1(f.read_bytes()).hexdigest()[:10]
        html = html.replace('"%s"' % name, '"%s?v=%s"' % (name, v))
    return Response(html, media_type='text/html', headers={'Cache-Control': 'no-cache'})


class Revalidated(StaticFiles):
    """Static files the browser must re-check every time (ETag keeps it cheap), so a deploy shows up at once."""
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers['Cache-Control'] = 'no-cache'
        return r


app.include_router(view)
app.include_router(view, prefix='/share/{key}')
app.include_router(share_files, prefix='/share/{key}')
app.mount('/themes', Revalidated(directory=THEMES), name='themes')
app.mount('/', Revalidated(directory=PLAYER, html=True), name='player')
