"""Package a lesson folder for the web player (Phase 0 worker, SPEC 5.3-5.5).

  outline.json + glossary.json + scenes/sNN/{script.json,scene.html}
  -> build/tts/<hash>.wav     one synthesis per script line (cached by voice+text)
  -> build/audio.m4a          the whole lesson as one track (the player's clock)
  -> build/thumbs/sNN.jpg     final-state screenshot per scene (home cards, page overview)
  -> build/lesson.json        scenes with t0/t1, lines with t0/t1, step cues

Timing: each line is synthesised alone, so line boundaries are exact sums of WAV lengths.
A cue inside a line ("cue_at") is placed by its character position in the spoken text
(the STT service gives no word timestamps yet; SPEC 5.4 forced alignment is the next step).

Voices: data/settings.json (settings page), engines: server/tts/engines.json (peripato.voices).
Usage: cd server && .venv/bin/python -m peripato.package ../data/lessons/<id> [--no-thumbs | --extras-only]

Pages may carry "takeaway" (one line the player shows at the page end) and "quiz" (multiple choice the player asks
after the page; see page_extras). --extras-only refreshes just those fields in an already packaged lesson.
"""
import argparse, concurrent.futures as cf, datetime, hashlib, json, pathlib, subprocess, sys, wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))
import lesson as lessontool  # noqa: E402
from peripato import voices as V  # noqa: E402

SR = 44100
NAMES = {'peri': '페리', 'pato': '파토'}
LEAD, GAP, TURN, SCENE_GAP, TAIL = 0.4, 0.22, 0.32, 0.9, 1.2  # seconds of silence


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


speakable = V.speakable


def synth(text, v, cache, used=None):
    """One line with voice v = {engine, voice, instructions?}; cached; always returned as 44.1 kHz mono s16."""
    key = hashlib.sha1(json.dumps([v.get('engine'), v.get('voice'), v.get('instructions'), text]).encode()).hexdigest()[:16]
    f = cache / (key + '.wav')
    if used is not None:
        used.add(f.name)
    if not f.exists():
        raw = cache / (key + '.raw.wav')
        raw.write_bytes(V.synth_raw(v['engine'], v['voice'], text, v.get('instructions')))
        with wave.open(str(raw)) as w:
            ok = w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        if ok:
            raw.rename(f)
        else:
            subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-i', str(raw), '-ac', '1', '-ar', str(SR),
                            '-sample_fmt', 's16', str(f)], check=True)
            raw.unlink()
    with wave.open(str(f)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


def silence(sec):
    return np.zeros(int(round(sec * SR)), dtype=np.int16)


def thumbs(d, ids):
    out = d / 'build' / 'thumbs'
    out.mkdir(parents=True, exist_ok=True)
    deck = lessontool.deck(d)
    for n, sid in enumerate(ids, 1):
        png = out / (sid + '.png')
        lessontool.chrome('--window-size=1280,720', '--virtual-time-budget=5000', '--screenshot=' + str(png),
                          deck.as_uri() + '?thumb#%d' % n)
        if png.exists():
            subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-i', str(png), '-vf', 'scale=640:-2', '-q:v', '4',
                            str(out / (sid + '.jpg'))], check=True)
            png.unlink()


TAKEAWAY_SHOW = 4.0   # seconds before the end of a page that its one-line takeaway card is on screen at least


def quiz_ok(q):
    """A quiz is {q, choices:[2-4 strings], answer:index, why}. Returns a list of problems (empty = fine)."""
    probs = []
    if not isinstance(q, dict):
        return ['quiz is not an object']
    if not str(q.get('q', '')).strip():
        probs.append('quiz.q is empty')
    ch = q.get('choices')
    if not isinstance(ch, list) or not 2 <= len(ch) <= 4 or not all(isinstance(c, str) and c.strip() for c in ch):
        probs.append('quiz.choices must be 2-4 non-empty strings')
    elif not isinstance(q.get('answer'), int) or not 0 <= q['answer'] < len(ch):
        probs.append('quiz.answer must be an index into choices')
    if not str(q.get('why', '')).strip():
        probs.append('quiz.why is empty')
    return probs


def page_extras(sp, t0, t1, lines):
    """takeaway / quiz of a page (script.json) -> lesson.json fields. The quiz stops the player at the page end,
    the takeaway card shows from the start of the last spoken line (at least TAKEAWAY_SHOW s) to the page end."""
    out = {}
    tk = str(sp.get('takeaway', '')).strip()
    if tk:
        spoken = [l for l in lines if l['who'] != 'pause']
        start = spoken[-1]['t0'] if spoken else t1
        out['takeaway'] = tk
        out['takeaway_t'] = round(max(t0, min(start, t1 - TAKEAWAY_SHOW)), 3)
    q = sp.get('quiz')
    if q:
        bad = quiz_ok(q)
        if bad:
            raise SystemExit('%s: %s' % (sp.get('scene', '?'), '; '.join(bad)))
        out['quiz'] = {k: q[k] for k in ('q', 'choices', 'answer', 'why')}
        out['quiz_t'] = round(t1, 3)
    return out


def refresh_extras(d):
    """Copy takeaway / quiz from script.json into an existing build/lesson.json without re-synthesising anything."""
    d = pathlib.Path(d).resolve()
    f = d / 'build' / 'lesson.json'
    lesson = json.loads(f.read_text(encoding='utf-8'))
    n = 0
    for sc in lesson['scenes']:
        for k in ('takeaway', 'takeaway_t', 'quiz', 'quiz_t'):
            sc.pop(k, None)
        sp = json.loads((d / 'scenes' / sc['id'] / 'script.json').read_text(encoding='utf-8'))
        ex = page_extras(sp, sc['t0'], sc['t1'], sc['lines'])
        sc.update(ex)
        n += bool(ex)
    f.write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding='utf-8')
    print('%s: takeaway/quiz refreshed on %d pages' % (d.name, n))


def timeline(scenes, audio, gl, meta):
    """Lay the lesson out on one track: where every line, cue and scene starts and ends.
    scenes: [(id, script)], each spoken line carrying '_say' (the text the TTS was given);
    audio: {(who, say): samples}; meta: outline scenes by id.
    Returns (pieces of the track in order, the scenes of lesson.json, length in seconds)."""
    parts, t = [silence(LEAD)], LEAD
    out_scenes = []
    for si, (sid, sp) in enumerate(scenes):
        if si:
            parts.append(silence(SCENE_GAP)); t += SCENE_GAP
        t0, lines, cues, prev = t, [], [], None
        step = 0
        cues.append({'t': round(t0, 3), 'step': 0})
        for ln in sp['lines']:
            if prev is not None:
                g = TURN if ln['who'] != prev else GAP
                parts.append(silence(g)); t += g
            if ln['who'] == 'pause':
                a = silence(float(ln.get('sec', 4)))
            else:
                a = audio[(ln['who'], ln['_say'])]
            dur = len(a) / SR
            if 'cue' in ln and int(ln['cue']) != step:
                step = int(ln['cue']); cues.append({'t': round(t, 3), 'step': step})
            if ln.get('cue_at'):
                w, k = ln['cue_at']['word'], int(ln['cue_at']['step'])
                say = ln.get('_say', ln['text'])
                pos = say.find(speakable(w, gl))
                frac = (pos / max(1, len(say))) if pos >= 0 else 0
                cues.append({'t': round(t + frac * dur, 3), 'step': k}); step = k
            lines.append({'who': ln['who'], 'text': ln['text'], 't0': round(t, 3), 't1': round(t + dur, 3)})
            parts.append(a); t += dur; prev = ln['who']
        m = meta.get(sid, {})
        out_scenes.append({'id': sid, 'title': sp.get('title') or m.get('title', sid), 'sub': m.get('sub', ''),
                           'file': 'scenes/%s/scene.html' % sid, 'thumb': 'build/thumbs/%s.jpg' % sid,
                           't0': round(t0, 3), 't1': round(t, 3), 'lines': lines,
                           'cues': sorted(cues, key=lambda c: c['t']),
                           'sources': sp.get('sources', []),
                           **page_extras(sp, t0, t, lines)})
    parts.append(silence(TAIL)); t += TAIL
    return parts, out_scenes, t


def package(d, do_thumbs=True, workers=2, prune=True):
    d = pathlib.Path(d).resolve()
    outline = json.loads((d / 'outline.json').read_text(encoding='utf-8'))
    gl = json.loads((d / 'glossary.json').read_text(encoding='utf-8')) if (d / 'glossary.json').exists() else {}
    voices = V.settings()['voices']          # owner's choice in the settings page (data/settings.json)
    build = d / 'build'
    cache = build / 'tts'
    cache.mkdir(parents=True, exist_ok=True)

    meta = {s['id']: s for s in outline.get('scenes', [])}
    scenes = []
    for sd in lessontool.scene_dirs(d):
        sp = json.loads((sd / 'script.json').read_text(encoding='utf-8'))
        scenes.append((sd.name, sp))

    # synthesise every spoken line (cached), a couple at a time
    jobs = {}
    for sid, sp in scenes:
        for ln in sp['lines']:
            if ln['who'] != 'pause':
                ln['_say'] = speakable(ln['text'], gl)
                jobs[(ln['who'], ln['_say'])] = None
    print('lines to synthesise: %d (cached: %d)' % (len(jobs), len(list(cache.glob('*.wav')))), flush=True)
    used = set()
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(synth, say, voices[who], cache, used): (who, say) for who, say in jobs}
        for i, fu in enumerate(cf.as_completed(futs), 1):
            jobs[futs[fu]] = fu.result()
            if i % 20 == 0:
                print('  %d/%d' % (i, len(jobs)), flush=True)

    parts, out_scenes, t = timeline(scenes, jobs, gl, meta)
    pcm = np.concatenate(parts)

    wav = build / 'audio.wav'
    with wave.open(str(wav), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    # new track beside the old one; swapped in together with lesson.json at the end, so a lesson that is
    # being re-made (voice change) keeps playing from the old files until the new ones are complete
    new_audio = build / 'audio.new.m4a'
    subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-i', str(wav), '-c:a', 'aac', '-b:a', '80k',
                    '-movflags', '+faststart', str(new_audio)], check=True)
    wav.unlink()

    if do_thumbs:
        thumbs(d, [s['id'] for s in out_scenes])

    lesson = {
        'id': d.name, 'kind': outline.get('type', 'paper-review'), 'theme': outline.get('theme', 'quarterly'),
        'title': outline.get('title', d.name), 'short': outline.get('short', ''), 'desc': outline.get('desc', ''),
        'goals': outline.get('goals', []), 'tags': outline.get('tags', []), 'paper': outline.get('paper'),
        'series': outline.get('series') or {'id': d.name, 'title': outline.get('title', d.name), 'index': 1},
        'created': datetime.date.today().isoformat(),
        'speakers': {k: {'name': NAMES.get(k, k), **v} for k, v in voices.items()},
        'audio': 'build/audio.m4a', 'duration': round(t, 3),
        'scenes': out_scenes,
    }
    new_json = build / 'lesson.new.json'
    new_json.write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding='utf-8')
    new_audio.replace(build / 'audio.m4a')
    new_json.replace(build / 'lesson.json')
    if prune:   # lines of an earlier voice or an edited script are no longer needed
        for f in cache.glob('*.wav'):
            if f.name not in used:
                f.unlink()
    print('packaged %s: %d scenes, %.1f min' % (d.name, len(out_scenes), t / 60))
    return lesson


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--no-thumbs', action='store_true')
    ap.add_argument('--extras-only', action='store_true',
                    help='only copy takeaway/quiz from script.json into build/lesson.json (no TTS, no audio)')
    a = ap.parse_args()
    if a.extras_only:
        refresh_extras(a.dir)
    else:
        package(a.dir, not a.no_thumbs)
