"""Package a lesson folder for the web player (Phase 0 worker, SPEC 5.3-5.5).

  outline.json + glossary.json + scenes/sNN/{script.json,scene.html}
  -> build/tts/<hash>.wav     one synthesis per script line (cached by voice+text)
  -> build/audio.m4a          the whole lesson as one track (the player's clock)
  -> build/thumbs/sNN.jpg     final-state screenshot per scene (home cards, page overview), 640 wide
  -> build/reading/sNN.webp   the same screenshot at 2560x1440 (the reading view's picture of the scene)
  -> build/lesson.json        scenes with t0/t1, lines with t0/t1, step cues

Timing: each line is synthesised alone, so line boundaries are exact sums of WAV lengths.
A cue inside a line ("cue_at", one or a list) is placed where its word is heard: peripato.align runs the speech
recogniser on that line's WAV for word times (cached as build/tts/<hash>.words.json). Without them (no recogniser,
the words do not match) it falls back to the word's character position in the spoken text.

Every line made here is checked before the lesson is put together (peripato.voicecheck): two speech recognisers and
the level of the sound against the script, another take when a line fails (kept in voice_takes.json). A line no take
gets right stops the packaging: the old lesson.json and audio stay, nothing is published, and the lines are listed.
  --voice-ok s03#4 ...   a person listened to these reported lines and accepts them (#: line index in script.json, from 0)
  --no-voice-check       package without the check (a recogniser is down); the lines are checked the next time

Voices: data/settings.json (settings page), engines: server/tts/engines.json (peripato.voices).
Usage: cd server && ../.venv/bin/python -m peripato.package ../atelier/<YYYY.MM.DD_series>/episodes/NN [--no-thumbs | --extras-only]
       [--voice-ok sNN#i ... | --no-voice-check]
Run on an episode in the atelier, it then publishes it to data/lessons/<id>/ (lesson.py publish).
The web app's re-voice (resynth) runs package() on that published copy, which holds everything package needs.

Pages may carry "takeaway" (one line the player shows at the page end) and "quiz" (multiple choice the player asks
after the page; see page_extras). --extras-only refreshes just those fields in an already packaged lesson.
The fields of lesson.json, and who reads each: LESSON_JSON below.
"""
import argparse, concurrent.futures as cf, datetime, hashlib, json, pathlib, subprocess, sys, wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))
import lesson as lessontool  # noqa: E402
from peripato import align, voicecheck as VC, voices as V  # noqa: E402

SR = 44100

# lesson.json, the contract between this packager, the server (app.py: library and lesson routes, resynth.py) and the
# player (player/app.js, clock.js). Per place in the file: field -> (always written, who reads it, meaning).
# "Always written": every lesson this packager makes has the key (its value may be null); lessons packaged before
# 2026-12-18 lack workspace and session.
# "-" = nobody reads it yet. tests/test_core.py LessonJson checks package() against it and records what the server
# reads; tests/test_player.py PlayerReads records what the player reads. A new field or a new reader: add it here.
# Owner only: share links get lesson.json without the fields app.py OWNER_ONLY names (workspace, session, series.plan).
LESSON_JSON = {
    '': {
        'id': (True, 'server', 'lesson id: data/lessons/<id>/ (outline.json id, else from the folder name)'),
        'kind': (True, 'server player', 'lecture type: paper-review | lineage | theory | stack (outline type)'),
        'theme': (True, 'server player', 'scene theme (design/themes/<theme>/)'),
        'title': (True, 'server player', 'lesson title'),
        'short': (True, 'server player', 'short title (library summary; the reading view\'s bar)'),
        'desc': (True, 'server player', 'one-paragraph description (the reading view\'s head)'),
        'goals': (True, '-', 'learning goals (outline goals)'),
        'tags': (True, 'server', 'tags'),
        'paper': (True, '-', 'the reviewed paper, as outline.json has it (title, authors, venue, arxiv, code), or null'),
        'series': (True, 'server', 'the 강의 (series) this lesson belongs to: see "series"'),
        'created': (True, 'server', 'date packaged (YYYY-MM-DD)'),
        'speakers': (True, 'server player', 'voices it was made with, by role (peri, pato): see "speakers.*"'),
        'audio': (True, 'player', 'the one audio track, relative to the lesson folder (build/audio.m4a)'),
        'duration': (True, 'server player', 'length of the track in seconds'),
        'scenes': (True, 'server player', 'pages in order: see "scenes[]"'),
        'workspace': (True, '-', 'the episode folder relative to atelier/ (sources, notes, the session), or null'),
        'session': (True, '-', 'the Claude session that wrote the lesson (outline.json session; claude --resume), or null'),
    },
    'series': {
        'id': (True, 'server', 'series id (series board #/s/<id>)'),
        'title': (True, 'server', 'series title'),
        'index': (True, 'server', 'episode number in the series'),
        'total': (False, '-', 'planned number of episodes'),
        'desc': (False, 'server', 'series description'),
        'plan': (False, '-', 'the series plan file in the atelier (series_plan.json)'),
    },
    'speakers.*': {
        'name': (True, 'player', 'shown name (페리, 파토)'),
        'engine': (True, 'server', 'TTS engine (resynth: made with an earlier voice?)'),
        'voice': (True, 'server', 'voice of that engine'),
        'instructions': (False, 'server', 'voice instructions, for engines that take them'),
    },
    'scenes[]': {
        'id': (True, 'player', 'page id sNN (scene folder, data-sid)'),
        'title': (True, 'server player', 'page title (chapters, page list)'),
        'sub': (True, '-', 'page subtitle (outline)'),
        'file': (True, 'player', 'scenes/sNN/scene.html'),
        'thumb': (True, 'server player', 'build/thumbs/sNN.jpg'),
        't0': (True, 'server player', 'page start on the track (s)'),
        't1': (True, 'player', 'page end on the track (s)'),
        'lines': (True, 'player', 'spoken lines in order: see "scenes[].lines[]"'),
        'cues': (True, 'player', 'step changes in time order, the first is step 0 at t0: see "scenes[].cues[]"'),
        'sources': (True, '-', 'where the page comes from (script.json sources)'),
        'takeaway': (False, 'player', 'one line to remember, shown near the page end'),
        'takeaway_t': (False, 'player', 'when the takeaway card may show (s)'),
        'quiz': (False, 'player', 'multiple choice asked at the page end: see "scenes[].quiz"'),
        'quiz_t': (False, 'player', 'when the quiz is asked: the page end (s)'),
    },
    'scenes[].lines[]': {
        'who': (True, 'player', 'peri | pato | pause'),
        'text': (True, 'player', 'the line as written (subtitles)'),
        't0': (True, 'player', 'start (s)'),
        't1': (True, 'player', 'end (s)'),
    },
    'scenes[].cues[]': {
        't': (True, 'player', 'when the step starts (s)'),
        'step': (True, 'player', 'the step (data-in etc. in scene.html)'),
    },
    'scenes[].quiz': {
        'q': (True, 'player', 'question'),
        'choices': (True, 'player', 'choices'),
        'answer': (True, 'player', 'index of the right choice'),
        'why': (True, 'player', 'explanation shown after answering'),
    },
}


def workspace_of(d, old=None):
    """The episode folder relative to atelier/, or (packaging the published copy for a re-voice) the old lesson.json's."""
    atelier = lessontool.ATELIER.resolve()
    if d.is_relative_to(atelier):
        return d.relative_to(atelier).as_posix()
    return (old or {}).get('workspace')
NAMES = {'peri': '페리', 'pato': '파토'}
LEAD, GAP, TURN, SCENE_GAP, TAIL = 0.4, 0.22, 0.32, 0.9, 1.2  # seconds of silence


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def wav_name(text, v):
    """The cache file of one line in voice v: the same text in the same voice is synthesised once."""
    return hashlib.sha1(json.dumps([v.get('engine'), v.get('voice'), v.get('instructions'), text]).encode()).hexdigest()[:16] + '.wav'


def make(text, v, out):
    """Synthesise text with voice v = {engine, voice, instructions?, seed?} into out: 44.1 kHz mono s16. out appears
    only when it is complete."""
    raw, done = out.with_suffix('.raw.wav'), out.with_suffix('.44k.wav')
    try:
        raw.write_bytes(V.synth_raw(v['engine'], v['voice'], text, v.get('instructions'), seed=v.get('seed')))
        with wave.open(str(raw)) as w:
            ok = w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        if ok:
            raw.rename(out)
        else:
            subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-i', str(raw), '-ac', '1', '-ar', str(SR),
                            '-sample_fmt', 's16', str(done)], check=True)
            done.rename(out)
    finally:
        raw.unlink(missing_ok=True)
        done.unlink(missing_ok=True)


def samples(f):
    with wave.open(str(f)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


def synth(text, v, cache, used=None):
    """The samples of one line with voice v (make); cached. The seed is not in the file's name: a line has one sound."""
    f = cache / wav_name(text, v)
    if used is not None:
        used.update((f.name, VC.record(f).name))
    if not f.exists():
        VC.expect(f)
        make(text, v, f)
    return samples(f)


def take_of(v, say, takes):
    """Voice v with the seed chosen for this line, if one was."""
    seed = takes.seed(pathlib.Path(wav_name(say, v)).stem)
    return v if seed is None else {**v, 'seed': seed}


def silence(sec):
    return np.zeros(int(round(sec * SR)), dtype=np.int16)


def thumbs(d, ids):
    """Per scene one final-state screenshot at twice the 1280x720 stage: build/thumbs/sNN.jpg (640 wide) and
    build/reading/sNN.webp (2560x1440, the reading view's picture, SPEC 7.3)."""
    out, big = d / 'build' / 'thumbs', d / 'build' / 'reading'
    out.mkdir(parents=True, exist_ok=True)
    big.mkdir(parents=True, exist_ok=True)
    pages = lessontool.deck_pages(d)
    deck = lessontool.own_deck(d, pages, 'thumbs')
    page = {sd.name: n for n, sd in enumerate(pages, 1)}
    # at the scene's last step, as the player leaves it: without a step the deck also shows the parts that went out
    last = {sd.name: lessontool.steps_of((sd / 'scene.html').read_text(encoding='utf-8'))[-1] for sd in pages}
    try:
        for sid in ids:
            if sid not in page:     # a scene with a script but no scene.html yet has no page in the deck
                continue
            png = out / (sid + '.png')
            lessontool.chrome('--window-size=1280,720', '--virtual-time-budget=5000', '--screenshot=' + str(png),
                              '--force-device-scale-factor=2', deck.as_uri() + '?thumb&step=%d#%d' % (last[sid], page[sid]))
            if png.exists():
                subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-i', str(png), '-vf', 'scale=640:-2', '-q:v', '4',
                                str(out / (sid + '.jpg'))], check=True)
                subprocess.run([ffmpeg(), '-y', '-loglevel', 'error', '-i', str(png), '-c:v', 'libwebp', '-quality', '90',
                                str(big / (sid + '.webp'))], check=True)
                png.unlink()
    finally:
        deck.unlink(missing_ok=True)


TAKEAWAY_SHOW, TAKEAWAY_CLEAR = lessontool.TAKEAWAY_SHOW, lessontool.TAKEAWAY_CLEAR   # see lessontool.takeaway_start


class ScriptError(ValueError):
    """A script.json the packager refuses. An ordinary error, so the re-synthesis job records it and goes on."""


class VoiceError(ValueError):
    """Lines whose sound does not say the script (voicecheck.report). Like ScriptError, an ordinary error."""


def check_voices(lines, audio, voices, takes):
    """voicecheck.check_lines on the lesson's lines, with the samples in audio replaced where a line was spoken again.
    VoiceError with the list when a line is left that nobody should hear."""
    failed, n = VC.check_lines(
        lines, lambda ln, seed, out: make(ln['say'], {**voices[ln['who']], 'seed': seed}, out), takes)
    for who, say in audio:
        audio[(who, say)] = samples(lines[pathlib.Path(wav_name(say, voices[who])).stem]['wav'])
    print('voice check: %d new lines heard, %d spoken again, %d failed%s'
          % (n['checked'], n['respoken'], len(failed),
             '; %d lines are older than the check and were not looked at' % n['old'] if n['old'] else ''), flush=True)
    if failed:
        raise VoiceError(VC.report(failed, len(lines)))


def page_extras(sp, t0, t1, lines, cues=()):
    """takeaway / quiz of a page (script.json) -> lesson.json fields. The quiz stops the player at the page end,
    the takeaway card shows from the start of the last spoken line (at least TAKEAWAY_SHOW s) to the page end, but not
    before TAKEAWAY_CLEAR s after the page's last step cue (cues: [{t, step}]) so the finished picture is seen first."""
    out = {}
    tk = str(sp.get('takeaway', '')).strip()
    if tk:
        out['takeaway'] = tk
        out['takeaway_t'] = lessontool.takeaway_start(t0, t1, lines, cues)
    q = sp.get('quiz')
    if q:
        bad = lessontool.quiz_ok(q)
        if bad:
            raise ScriptError('%s: %s' % (sp.get('scene', '?'), '; '.join(bad)))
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
        ex = page_extras(sp, sc['t0'], sc['t1'], sc['lines'], sc.get('cues', []))
        sc.update(ex)
        n += bool(ex)
    f.write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding='utf-8')
    print('%s: takeaway/quiz refreshed on %d pages' % (d.name, n))


def timeline(scenes, audio, gl, meta, words=None):
    """Lay the lesson out on one track: where every line, cue and scene starts and ends.
    scenes: [(id, script)], each spoken line carrying '_say' (the text the TTS was given);
    audio: {(who, say): samples}; meta: outline scenes by id;
    words: {(who, say): word times heard in that line (peripato.align)} for lines with a cue_at, when known.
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
            cas = lessontool.cue_ats(ln)
            say = ln.get('_say', ln['text'])
            for c, pos in zip(cas, lessontool.cue_chars(say, cas, gl)):
                k = int(c['step'])
                if pos is None:
                    print('%s: cue_at word %r is not in the spoken line; its cue falls at the line start' % (sid, c['word']))
                heard = (words or {}).get((ln['who'], say))     # [] when the recogniser heard nothing in the line
                at = align.time_at(heard, say, pos) if heard is not None else None
                if at is None and heard is not None and pos is not None:
                    print('%s: cue_at word %r: the heard words do not match the line well enough; its cue falls by '
                          'character share' % (sid, c['word']))
                if at is None:          # no word times for this line: the word's share of the line's characters
                    at = (pos or 0) / max(1, len(say)) * dur
                cues.append({'t': round(t + min(max(at, 0.0), dur), 3), 'step': k}); step = k
            lines.append({'who': ln['who'], 'text': ln['text'], 't0': round(t, 3), 't1': round(t + dur, 3)})
            parts.append(a); t += dur; prev = ln['who']
        m = meta.get(sid, {})
        out_scenes.append({'id': sid, 'title': sp.get('title') or m.get('title', sid), 'sub': m.get('sub', ''),
                           'file': 'scenes/%s/scene.html' % sid, 'thumb': 'build/thumbs/%s.jpg' % sid,
                           't0': round(t0, 3), 't1': round(t, 3), 'lines': lines,
                           'cues': sorted(cues, key=lambda c: c['t']),
                           'sources': sp.get('sources', []),
                           **page_extras(sp, t0, t, lines, cues)})
    parts.append(silence(TAIL)); t += TAIL
    return parts, out_scenes, t


def package(d, do_thumbs=True, workers=2, prune=True, check=True, voice_ok=()):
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
        for i, ln in enumerate(sp.get('lines', [])):
            try:
                lessontool.cue_ats(ln, '%s line %d' % (sd.name, i))
            except lessontool.CueAtError as e:      # refused before any synthesis, with the scene, line and keys
                raise ScriptError(str(e)) from None
        scenes.append((sd.name, sp))

    # synthesise every spoken line (cached), a couple at a time
    jobs, lines, unread = {}, {}, []
    for sid, sp in scenes:
        for i, ln in enumerate(sp['lines']):
            if ln['who'] != 'pause':
                say = ln['_say'] = lessontool.speakable(ln['text'], gl)
                unread += ['%s line %d: %s' % (sid, i, c) for c in lessontool.unread(say)]
                jobs[(ln['who'], say)] = None
                f = cache / wav_name(say, voices[ln['who']])
                lines.setdefault(f.stem, {'who': ln['who'], 'say': say, 'wav': f, 'at': []})['at'].append((sid, i))
    if unread:
        raise ScriptError('signs without a reading in glossary.json: ' + ', '.join(unread))
    takes = VC.Takes(d)
    if voice_ok:
        wrong = VC.accept(voice_ok, lines, takes)
        if wrong:
            raise VoiceError('--voice-ok %s: 앞 포장의 소리 검사가 보고한 줄이 아닙니다. 보고된 소리를 들어 본 줄만 넘길 수 있습니다.'
                             % ' '.join(wrong))
    if check and any(not ln['wav'].exists() for ln in lines.values()):
        VC.ready()              # before minutes of synthesis, not after
    print('lines to synthesise: %d (cached: %d)' % (len(lines), sum(ln['wav'].exists() for ln in lines.values())), flush=True)
    used = set()
    with cf.ThreadPoolExecutor(workers) as ex:
        # one job per sound: both speakers may have the same voice and say the same line
        futs = {key: ex.submit(synth, ln['say'], take_of(voices[ln['who']], ln['say'], takes), cache, used)
                for key, ln in lines.items()}
        for i, fu in enumerate(cf.as_completed(futs.values()), 1):
            fu.result()
            if i % 20 == 0:
                print('  %d/%d' % (i, len(futs)), flush=True)
    for who, say in jobs:
        jobs[(who, say)] = futs[pathlib.Path(wav_name(say, voices[who])).stem].result()
    if check:
        check_voices(lines, jobs, voices, takes)

    # where the words of a cue_at are actually heard (cached beside the line's audio; char share when unknown)
    words = align.words_for_lines([(who, ln['_say'], cache / wav_name(ln['_say'], voices[who]))
                                   for sid, sp in scenes for ln in sp['lines']
                                   for who in [ln['who']] if who != 'pause' and lessontool.cue_ats(ln)], used)
    parts, out_scenes, t = timeline(scenes, jobs, gl, meta, words)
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

    lid = lessontool.lesson_id(d, outline)
    try:
        old = json.loads((build / 'lesson.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        old = None
    lesson = {
        'id': lid, 'kind': outline.get('type', 'paper-review'), 'theme': lessontool.theme_of(outline),
        'title': outline.get('title', lid), 'short': outline.get('short', ''), 'desc': outline.get('desc', ''),
        'goals': outline.get('goals', []), 'tags': outline.get('tags', []), 'paper': outline.get('paper'),
        'series': outline.get('series') or {'id': lid, 'title': outline.get('title', lid), 'index': 1},
        'created': datetime.date.today().isoformat(),
        'speakers': {k: {'name': NAMES.get(k, k), **v} for k, v in voices.items()},
        'audio': 'build/audio.m4a', 'duration': round(t, 3),
        'scenes': out_scenes,
        'workspace': workspace_of(d, old), 'session': outline.get('session'),
    }
    new_json = build / 'lesson.new.json'
    new_json.write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding='utf-8')
    new_audio.replace(build / 'audio.m4a')
    new_json.replace(build / 'lesson.json')
    if prune:   # lines of an earlier voice or an edited script are no longer needed
        for f in [*cache.glob('*.wav'), *cache.glob('*.words.json'), *cache.glob('*.check.json')]:
            if f.name not in used:
                f.unlink()
        takes.keep(lines)
    print('packaged %s: %d scenes, %.1f min' % (d.name, len(out_scenes), t / 60))
    if not check:
        left = sum(VC.read_record(ln['wav']) == {} for ln in lines.values())
        print('소리 검사를 하지 않았습니다(--no-voice-check): 새로 합성한 %d줄은 대본대로 말했는지 확인되지 않았습니다. '
              '인식기를 켜고 다시 포장하면 검사합니다.' % left)
        bad = ['%s#%d' % ln['at'][0] for key, ln in lines.items() if VC.failing(key, ln, takes)]
        if bad:
            print('앞 포장의 소리 검사를 통과하지 못한 줄 %d개가 그대로 들어갔습니다: %s' % (len(bad), ', '.join(bad)))
    return lesson


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--no-thumbs', action='store_true')
    ap.add_argument('--extras-only', action='store_true',
                    help='only copy takeaway/quiz from script.json into build/lesson.json (no TTS, no audio)')
    ap.add_argument('--voice-ok', nargs='+', default=[], metavar='sNN#i',
                    help='lines the last run reported that a person listened to and accepts')
    ap.add_argument('--no-voice-check', action='store_true', help='package without checking the sound of new lines')
    a = ap.parse_args()
    try:
        if a.extras_only:
            refresh_extras(a.dir)
        else:
            package(a.dir, not a.no_thumbs, check=not a.no_voice_check, voice_ok=a.voice_ok)
    except (ScriptError, VoiceError) as e:
        sys.exit(str(e))
    except VC.EarsOff as e:
        sys.exit('%s\n강의를 올리지 않았습니다. 인식기가 꺼져 있으면 켜고(systemctl --user start murmur-stt murmur-stt-cohere), 켜져 있으면 '
                 'GPU가 한가할 때 다시 돌립니다. 만든 소리와 들은 글은 남아 있어 이어서 합니다. '
                 '검사 없이 올리려면 --no-voice-check를 붙입니다.' % e)
    if pathlib.Path(a.dir).resolve().parent != lessontool.LESSONS.resolve():   # a workspace, not the published copy
        lessontool.publish(a.dir)
