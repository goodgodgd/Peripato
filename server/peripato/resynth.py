"""Re-make the voices of lessons that were packaged with an earlier narrator choice (settings page).

A packaged lesson records the voices it was made with (lesson.json "speakers"). When the settings now
name other voices, the lesson is *stale*: package() is run again for it, which re-synthesises only the
lines whose voice changed (cache key = engine + voice + instructions + text), re-lays the single audio
track, and rewrites the line/cue times. Scenes, thumbnails and the script are untouched. The new lines pass the same
sound check as at packaging (voicecheck); a lesson with a line that does not keeps its old voice and is reported.

One background job at a time, lessons one after another (a lesson takes minutes on the GPU engines).
State lives in memory: a restart of the web service ends a running job; start it again to continue
(lines already made are cached).
"""
import json, threading, time, traceback

from . import package as P, voicecheck as VC, voices as V


def _norm(v):
    v = v or {}
    return (v.get('engine'), v.get('voice'), v.get('instructions') or None)


def is_stale(lesson, want=None):
    want = want or V.settings()['voices']
    sp = lesson.get('speakers') or {}
    return any(_norm(sp.get(who)) != _norm(v) for who, v in want.items())


_lock = threading.Lock()
_state = {'running': False, 'ids': [], 'done': 0, 'total': 0, 'current': None, 'errors': [], 'started': None, 'finished': None}


def state():
    with _lock:
        return json.loads(json.dumps(_state))


def check_engines(want):
    """Fail early (OSError/KeyError) when a chosen engine or a recogniser of the sound check is not running, before any
    lesson is touched."""
    VC.ready()
    for who, v in want.items():
        V.synth_raw(v['engine'], v['voice'], '확인', v.get('instructions'), timeout=180)


def _run(items, root):
    try:
        for lid, title in items:
            with _lock:
                _state['current'] = {'id': lid, 'title': title}
            try:
                P.package(root / lid, do_thumbs=False, workers=1)
            except Exception as e:   # keep going with the other lessons
                traceback.print_exc()
                with _lock:
                    _state['errors'].append({'id': lid, 'error': str(e)[:200]})
            with _lock:
                _state['done'] += 1
    finally:   # however this thread ends, the job is over: a job left "running" refuses every later start
        with _lock:
            _state.update(running=False, current=None, finished=time.time())


def start(lessons, root, ids=None):
    """lessons: parsed lesson.json list. Starts a job for the stale ones (limited to ids); returns state()."""
    want = V.settings()['voices']
    items = [(L['id'], L.get('title', L['id'])) for L in lessons
             if is_stale(L, want) and (not ids or L['id'] in ids)]
    with _lock:
        if _state['running']:
            return json.loads(json.dumps(_state))
    if not items:
        return state()
    check_engines(want)
    with _lock:
        if _state['running']:
            return json.loads(json.dumps(_state))
        _state.update(running=True, ids=[i for i, _ in items], done=0, total=len(items), current=None,
                      errors=[], started=time.time(), finished=None)
    threading.Thread(target=_run, args=(items, root), daemon=True).start()
    return state()
