"""Rules of a lesson that have no screen to look at: what the TTS is given, quiz checks, line and cue times,
which lessons need new voices, what the server lets out of a lesson folder, what a workspace publishes.

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
Nothing here reads or writes data/: every test works in a temporary folder with a fake synthesiser.
"""
import contextlib, io, json, pathlib, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'server'))
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))

import lesson as lessontool  # noqa: E402
from fastapi import HTTPException  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402
from peripato import app as A, package as P, resynth as RS, share as SH, store, voices as V  # noqa: E402

VOICES = {'peri': {'engine': 'supertonic', 'voice': 'F1'}, 'pato': {'engine': 'supertonic', 'voice': 'M1'}}
QUIZ = {'q': '무엇이 정하나?', 'choices': ['가', '나', '다'], 'answer': 1, 'why': '이유'}


def write_lesson(d, scripts, outline=None):
    (d / 'outline.json').write_text(json.dumps(outline or {'type': 'theory', 'theme': 'sumi', 'title': '시험 강의'}),
                                    encoding='utf-8')
    for sid, sp in scripts.items():
        (d / 'scenes' / sid).mkdir(parents=True)
        (d / 'scenes' / sid / 'script.json').write_text(json.dumps(sp, ensure_ascii=False), encoding='utf-8')


def one_second_a_line(text, v, cache, used=None):
    return np.zeros(P.SR, dtype=np.int16)


class Speakable(unittest.TestCase):
    def test_glossary_readings_replace_written_terms(self):
        gl = {'PPO': '피피오', 'KL': '케이엘', '(Policy Gradient)': ' 폴리시 그래디언트', 'GPU': '지피유'}
        self.assertEqual(V.speakable('<b>PPO</b>는  KL (Policy Gradient) 방법', gl), '피피오는 케이엘 폴리시 그래디언트 방법')

    def test_plain_terms_match_whole_words_only(self):
        self.assertEqual(V.speakable('GPU1과 GPU', {'GPU': '지피유'}), 'GPU1과 지피유')

    def test_longest_term_wins(self):
        gl = {'loss': '로스', 'loss.backward()': '로스 닷 백워드'}
        self.assertEqual(V.speakable('loss.backward() 다음', gl), '로스 닷 백워드 다음')


class Quiz(unittest.TestCase):
    def test_well_formed_quiz_has_no_problems(self):
        self.assertEqual(lessontool.quiz_ok(QUIZ), [])

    def test_each_broken_field_is_reported(self):
        for bad in ({'q': ' '}, {'choices': ['가']}, {'choices': ['가', '']}, {'choices': ['가', 1]},
                    {'choices': list('가나다라마')}, {'answer': 3}, {'answer': '1'}, {'why': ''}):
            with self.subTest(bad=bad):
                self.assertTrue(lessontool.quiz_ok(dict(QUIZ, **bad)))
        self.assertTrue(lessontool.quiz_ok(['not', 'an', 'object']))


class Packaging(unittest.TestCase):
    """package() with every spoken line exactly one second long."""

    def package(self, scripts, outline=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name) / 'demo'
        d.mkdir()
        write_lesson(d, scripts, outline)
        with mock.patch.object(P, 'synth', one_second_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch('builtins.print'):
            return d, P.package(d, do_thumbs=False, check=False)

    def test_line_and_scene_times(self):
        d, L = self.package({
            's01': {'title': '첫 장면', 'lines': [{'who': 'peri', 'text': '하나.'}, {'who': 'peri', 'text': '둘.'},
                                               {'who': 'pato', 'text': '셋.'}]},
            's02': {'lines': [{'who': 'pause', 'text': '생각해 보기', 'sec': 2}, {'who': 'peri', 'text': '넷.'}]},
        })
        s1, s2 = L['scenes']
        # lead 0.4 | 1 s | same speaker 0.22 | 1 s | other speaker 0.32 | 1 s
        self.assertEqual([(ln['t0'], ln['t1']) for ln in s1['lines']], [(0.4, 1.4), (1.62, 2.62), (2.94, 3.94)])
        self.assertEqual((s1['t0'], s1['t1'], s1['title']), (0.4, 3.94, '첫 장면'))
        # scene gap 0.9 | pause 2 s | other speaker 0.32 | 1 s | tail 1.2
        self.assertEqual([(ln['t0'], ln['t1']) for ln in s2['lines']], [(4.84, 6.84), (7.16, 8.16)])
        self.assertEqual((s2['t0'], s2['t1'], s2['title']), (4.84, 8.16, 's02'))
        self.assertEqual(L['duration'], 9.36)
        self.assertEqual((L['id'], L['kind'], L['theme'], L['audio']), ('demo', 'theory', 'sumi', 'build/audio.m4a'))
        self.assertEqual(L['series'], {'id': 'demo', 'title': '시험 강의', 'index': 1})
        self.assertEqual(L['speakers']['peri'], {'name': '페리', 'engine': 'supertonic', 'voice': 'F1'})
        self.assertEqual(json.loads((d / 'build' / 'lesson.json').read_text(encoding='utf-8')), L)
        self.assertGreater((d / 'build' / 'audio.m4a').stat().st_size, 0)

    def test_cues_at_line_starts_and_inside_a_line(self):
        _, L = self.package({'s01': {'lines': [
            {'who': 'peri', 'text': '처음.'},
            {'who': 'peri', 'text': '둘째.', 'cue': 1},
            {'who': 'peri', 'text': '가나다라마 U-Net 바사', 'cue_at': {'word': 'U-Net', 'step': 2}},
            {'who': 'peri', 'text': '같은 단계.', 'cue': 2},
        ]}}, {'type': 'theory', 'theme': 'sumi', 'title': 't'})
        lines = L['scenes'][0]['lines']
        # 'U-Net' starts at character 6 of 14, so its cue is 6/14 into the one-second line
        self.assertEqual(L['scenes'][0]['cues'], [{'t': 0.4, 'step': 0}, {'t': lines[1]['t0'], 'step': 1},
                                                  {'t': round(lines[2]['t0'] + 6 / 14, 3), 'step': 2}])

    def test_cue_word_is_looked_up_in_the_spoken_text(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name) / 'demo'
        d.mkdir()
        write_lesson(d, {'s01': {'lines': [{'who': 'peri', 'text': 'PPO는 KL을 씁니다',
                                           'cue_at': {'word': 'KL', 'step': 1}}]}})
        (d / 'glossary.json').write_text(json.dumps({'PPO': '피피오', 'KL': '케이엘'}), encoding='utf-8')
        with mock.patch.object(P, 'synth', one_second_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), mock.patch('builtins.print'):
            L = P.package(d, do_thumbs=False, check=False)
        # spoken text is '피피오는 케이엘을 씁니다': '케이엘' starts at character 5 of 13
        self.assertEqual(L['scenes'][0]['cues'][1], {'t': round(0.4 + 5 / 13, 3), 'step': 1})

    def test_a_cue_word_that_is_not_spoken_falls_at_the_line_start_with_a_warning(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name) / 'demo'
        d.mkdir()
        write_lesson(d, {'s01': {'lines': [{'who': 'peri', 'text': '먼저.'},
                                           {'who': 'peri', 'text': 'U-Net 구조', 'cue_at': {'word': 'Net', 'step': 1}}]}})
        (d / 'glossary.json').write_text(json.dumps({'U-Net': '유넷'}), encoding='utf-8')
        with mock.patch.object(P, 'synth', one_second_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), mock.patch('builtins.print') as said:
            L = P.package(d, do_thumbs=False, check=False)
        sc = L['scenes'][0]
        self.assertEqual(sc['cues'][1], {'t': sc['lines'][1]['t0'], 'step': 1})
        warned = [c.args[0] for c in said.call_args_list if 'cue_at' in str(c.args[0])]
        self.assertEqual(warned, ["s01: cue_at word 'Net' is not in the spoken line; its cue falls at the line start"])

    def test_a_lesson_without_a_theme_gets_the_one_of_its_type_everywhere(self):
        d, L = self.package({'s01': {'lines': [{'who': 'peri', 'text': '하나.'}]}}, {'type': 'theory', 'title': 't'})
        (d / 'scenes' / 's01' / 'scene.html').write_text('<section class="slide"></section>', encoding='utf-8')
        self.assertEqual(L['theme'], 'sumi')                                    # what the player loads
        self.assertIn('/sumi/theme.css', lessontool.deck(d).read_text(encoding='utf-8'))   # what check, shots and thumbnails show
        self.assertEqual(lessontool.theme_of({'type': 'theory', 'theme': 'linen'}), 'linen')
        self.assertEqual(lessontool.theme_of({}), 'quarterly')

    def test_thumbnails_use_the_page_numbers_of_the_deck(self):
        d, _ = self.package({sid: {'lines': [{'who': 'peri', 'text': '하나.'}]} for sid in ('s01', 's02', 's03')})
        # s02 has a script but no page yet: the deck skips it
        for sid, body in (('s01', ''), ('s03', '<p data-out="2">a</p><p data-in="2">b</p>')):
            (d / 'scenes' / sid / 'scene.html').write_text('<section class="slide">%s</section>' % body, encoding='utf-8')
        with mock.patch.object(lessontool, 'chrome') as chrome:
            P.thumbs(d, ['s01', 's02', 's03'])
            P.thumbs(d, [])                           # again (re-packaging): the folders are already there
        arg = lambda c, k: next(a.split('=', 1)[1] for a in c.args if a.startswith(k))
        shot = [(pathlib.Path(arg(c, '--screenshot=')).stem, c.args[-1].rsplit('?', 1)[1], arg(c, '--force-device-scale-factor='))
                for c in chrome.call_args_list]
        self.assertEqual(shot, [('s01', 'thumb&step=0#1', '2'), ('s03', 'thumb&step=2#2', '2')])   # last step; twice the stage: the reading picture

    def test_takeaway_and_quiz_times(self):
        lines = [{'who': 'peri', 't0': 10.0, 't1': 12.0}, {'who': 'pause', 't0': 12.3, 't1': 14.0}]
        ex = P.page_extras({'takeaway': ' 한 줄 ', 'quiz': dict(QUIZ, extra='dropped')}, 5.0, 14.0, lines)
        # the card shows from the last spoken line, the quiz is asked when the page ends
        self.assertEqual(ex, {'takeaway': '한 줄', 'takeaway_t': 10.0, 'quiz': QUIZ, 'quiz_t': 14.0})
        # ... and at least 4 s before the page ends, but never before the page starts
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 5.0, 12.5, lines)['takeaway_t'], 8.5)
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 9.5, 12.5, lines)['takeaway_t'], 9.5)
        self.assertEqual(P.page_extras({}, 5.0, 14.0, lines), {})

    def test_a_bad_quiz_is_an_error_of_the_script_not_an_exit(self):
        with self.assertRaises(P.ScriptError) as e:
            P.page_extras({'scene': 's07', 'quiz': dict(QUIZ, answer=9)}, 0.0, 9.0, [])
        self.assertEqual(str(e.exception), 's07: quiz.answer must be an index into choices')
        self.assertIsInstance(e.exception, ValueError)

    def test_extras_only_refresh_follows_the_script(self):
        d, L = self.package({'s01': {'takeaway': '옛 한 줄', 'quiz': QUIZ, 'lines': [{'who': 'peri', 'text': '하나.'}]}})
        self.assertIn('quiz', L['scenes'][0])
        write = json.dumps({'takeaway': '새 한 줄', 'lines': [{'who': 'peri', 'text': '하나.'}]}, ensure_ascii=False)
        (d / 'scenes' / 's01' / 'script.json').write_text(write, encoding='utf-8')
        with mock.patch('builtins.print'):
            P.refresh_extras(d)
        sc = json.loads((d / 'build' / 'lesson.json').read_text(encoding='utf-8'))['scenes'][0]
        self.assertEqual(sc['takeaway'], '새 한 줄')
        self.assertNotIn('quiz', sc)
        self.assertNotIn('quiz_t', sc)
        self.assertEqual(sc['lines'], L['scenes'][0]['lines'])


def json_paths(v, at=''):
    """Every place of a lesson.json value as LESSON_JSON names it: ('scenes[].lines[]', 'who'), ..."""
    if isinstance(v, dict):
        for k, x in v.items():
            yield at, k
            sub = (at + '.' if at else '') + (k + '.*' if at == '' and k == 'speakers' else k)
            if at == '' and k == 'speakers':
                for role in x.values():
                    yield from json_paths(role, 'speakers.*')
            elif k in ('series', 'quiz') or isinstance(x, list):
                yield from json_paths(x, sub)
    elif isinstance(v, list):
        for x in v:
            yield from json_paths(x, at + '[]')


def documented(reader=None):
    """(place, field) pairs in LESSON_JSON, those a reader ('server', 'player') reads when given."""
    return {(at, k) for at, fs in P.LESSON_JSON.items() for k, (_, who, _) in fs.items() if reader is None or reader in who.split()}


class Recorder(dict):
    """A loaded lesson.json that notes every field read through it, as (place, field) like LESSON_JSON."""
    def __init__(self, v, at, seen):
        super().__init__(v)
        self._at, self._seen = at, seen

    def _wrap(self, k, x):
        sub = 'speakers.*' if (self._at, k) == ('', 'speakers') else (self._at + '.' if self._at else '') + k
        if self._at == 'speakers':
            return Recorder(x, 'speakers.*', self._seen) if isinstance(x, dict) else x
        if isinstance(x, dict):
            return Recorder(x, 'speakers' if sub == 'speakers.*' else sub, self._seen)
        if isinstance(x, list):
            return [Recorder(e, sub + '[]', self._seen) if isinstance(e, dict) else e for e in x]
        return x

    def __getitem__(self, k):
        if self._at != 'speakers':
            self._seen.add((self._at, k))
        return self._wrap(k, super().__getitem__(k))

    def get(self, k, d=None):
        return self[k] if k in self else (self._seen.add((self._at, k)) if self._at != 'speakers' else None) or d


class LessonJson(unittest.TestCase):
    """lesson.json is defined in one place (package.py LESSON_JSON): the packager writes what it says, the server reads
    only fields it lists as read by the server (the player's side: test_player.py PlayerReads)."""

    def package(self, at=None, outline=None, old=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name) / (at or 'demo')
        d.mkdir(parents=True)
        write_lesson(d, {'s01': {'lines': [{'who': 'peri', 'text': '하나.'}, {'who': 'pato', 'text': '둘.', 'cue': 1}],
                                 'takeaway': '기억', 'quiz': QUIZ}, 's02': {'lines': [{'who': 'peri', 'text': '셋.'}]}},
                     outline)
        if old:
            (d / 'build').mkdir()
            (d / 'build' / 'lesson.json').write_text(json.dumps(old), encoding='utf-8')
        with mock.patch.object(P, 'synth', one_second_a_line), mock.patch.object(lessontool, 'ATELIER', pathlib.Path(tmp.name) / 'atelier'), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), mock.patch('builtins.print'):
            return d, P.package(d, do_thumbs=False, check=False)

    def test_always_written_means_every_lesson_has_it(self):
        # a lesson with nothing optional (no takeaway, quiz, series or session in outline.json, voices without
        # instructions) has exactly the fields marked always written, place by place
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name) / 'plain'
        d.mkdir()
        write_lesson(d, {'s01': {'lines': [{'who': 'peri', 'text': '하나.'}]}})
        with mock.patch.object(P, 'synth', one_second_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), mock.patch('builtins.print'):
            L = P.package(d, do_thumbs=False, check=False)
        got = set(json_paths(L))
        for at, fs in P.LESSON_JSON.items():
            if at != 'scenes[].quiz':
                with self.subTest(at=at):
                    self.assertEqual({k for a, k in got if a == at}, {k for k, (always, _, _) in fs.items() if always})

    def test_the_packager_writes_the_documented_fields(self):
        _, L = self.package()
        got = set(json_paths(L))
        self.assertLessEqual({(a, k) for a, k in got if not a.startswith('series')}, documented())   # series: as outline has it
        required = {(at, k) for at, fs in P.LESSON_JSON.items() for k, (req, _, _) in fs.items() if req}
        self.assertLessEqual({(a, k) for a, k in required if a not in ('scenes[].quiz',)}, got)
        self.assertIn(('scenes[]', 'quiz'), got)
        # a quiz, when a page has one, has exactly the fields marked always written
        self.assertEqual({k for a, k in got if a == 'scenes[].quiz'},
                         {k for k, (always, _, _) in P.LESSON_JSON['scenes[].quiz'].items() if always})

    def test_the_way_back_to_the_workspace_and_the_session(self):
        _, L = self.package('atelier/2026.12.09_rl/episodes/01',
                            {'type': 'theory', 'theme': 'sumi', 'title': 't', 'session': 'sess-1'})
        self.assertEqual((L['workspace'], L['session']), ('2026.12.09_rl/episodes/01', 'sess-1'))
        # a re-voice packages the published copy (outside atelier/): it keeps the workspace the lesson had
        _, L = self.package('data/lessons/rl-01', {'type': 'theory', 'theme': 'sumi', 'title': 't', 'session': 'sess-1'},
                            old={'workspace': '2026.12.09_rl/episodes/01'})
        self.assertEqual((L['workspace'], L['session']), ('2026.12.09_rl/episodes/01', 'sess-1'))
        _, L = self.package()                                              # neither known: null, not a guess
        self.assertEqual((L['workspace'], L['session']), (None, None))

    def test_owner_only_fields_are_lesson_json_fields(self):
        for name in A.OWNER_ONLY:
            table, _, field = name.rpartition('.')
            self.assertIn(field, P.LESSON_JSON[table])
        self.assertEqual(set(A.OWNER_ONLY), {'workspace', 'session', 'series.plan'})

    def test_the_server_reads_only_fields_listed_for_it(self):
        d, L = self.package()
        data = d.parent / 'lessons'
        (data / 'demo').mkdir(parents=True)
        shutil.copytree(d / 'build', data / 'demo' / 'build')
        seen = set()
        loaded = A.lessons
        with mock.patch.object(A, 'DATA', data), mock.patch.object(A, 'lessons', lambda: [Recorder(x, '', seen) for x in loaded()]), \
                mock.patch.object(V, 'SETTINGS', d.parent / 'settings.json'):          # not the real data/settings.json
            http = TestClient(A.app)
            self.assertEqual(http.get('/api/library').json()['series'][0]['id'], 'demo')
            self.assertEqual(http.get('/api/lessons/demo').json()['id'], 'demo')
            self.assertEqual(http.get('/api/resynth').status_code, 200)
        RS.is_stale(Recorder(L, '', seen), VOICES)
        self.assertIn(('', 'speakers'), seen)                              # the recorder sees the reads
        self.assertLessEqual(seen, documented('server'))


class Resynth(unittest.TestCase):
    def test_a_lesson_is_stale_when_any_voice_differs(self):
        made = {'peri': {'name': '페리', 'engine': 'ming', 'voice': 'v01'},
                'pato': {'name': '파토', 'engine': 'voxcpm2', 'voice': 'v08', 'instructions': ''}}
        want = {'peri': {'engine': 'ming', 'voice': 'v01'}, 'pato': {'engine': 'voxcpm2', 'voice': 'v08'}}
        self.assertFalse(RS.is_stale({'speakers': made}, want))
        self.assertTrue(RS.is_stale({'speakers': made}, dict(want, pato={'engine': 'voxcpm2', 'voice': 'v09'})))
        self.assertTrue(RS.is_stale({'speakers': made}, dict(want, peri={'engine': 'ming', 'voice': 'v01',
                                                                       'instructions': '차분하게'})))
        self.assertTrue(RS.is_stale({}, want))


    def job(self, items, root, package=None):
        """Run the background job's body here, on a private copy of its state; returns the state it leaves."""
        fresh = dict(running=True, ids=[i for i, _ in items], done=0, total=len(items), current=None, errors=[],
                     started=0, finished=None)
        with mock.patch.dict(RS._state, fresh), mock.patch.object(P, 'synth', one_second_a_line), \
                mock.patch.object(P.VC, 'ready'), mock.patch.object(P, 'check_voices'), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch('builtins.print'), mock.patch.object(RS.traceback, 'print_exc'):
            try:
                with mock.patch.object(P, 'package', package or P.package):
                    RS._run(items, root)
            finally:
                self.state = RS.state()
        return self.state

    def test_a_lesson_the_packager_refuses_is_reported_and_the_job_goes_on(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        for lid, quiz in (('bad', dict(QUIZ, choices=['가', ''])), ('good', QUIZ)):
            (root / lid).mkdir()
            write_lesson(root / lid, {'s01': {'scene': 's01', 'quiz': quiz, 'lines': [{'who': 'peri', 'text': '하나.'}]}})
        st = self.job([('bad', 'Bad'), ('good', 'Good')], root)
        self.assertEqual((st['running'], st['done'], st['current']), (False, 2, None))
        self.assertEqual([e['id'] for e in st['errors']], ['bad'])
        self.assertIn('quiz.choices', st['errors'][0]['error'])
        self.assertFalse((root / 'bad' / 'build' / 'lesson.json').exists())
        self.assertTrue((root / 'good' / 'build' / 'lesson.json').exists())

    def test_the_job_never_stays_running_after_its_thread_ends(self):
        def dies(*a, **k):
            raise SystemExit('the thread ends here')
        with self.assertRaises(SystemExit):
            self.job([('x', 'X')], pathlib.Path('/nonexistent'), package=dies)
        self.assertFalse(self.state['running'])
        self.assertIsNotNone(self.state['finished'])


class Lint(unittest.TestCase):
    """lint must refuse what the packager refuses or silently moves."""

    def lint(self, script, glossary=None, scene='<section class="slide"><p data-in="1">x</p></section>'):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name)
        write_lesson(d, {'s01': script})
        (d / 'scenes' / 's01' / 'scene.html').write_text(scene, encoding='utf-8')
        (d / 'glossary.json').write_text(json.dumps(glossary or {}), encoding='utf-8')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            lessontool.lint(d)
        return out.getvalue().splitlines()[2:]      # after the two count lines

    def test_a_good_script_is_clean(self):
        script = {'quiz': QUIZ, 'lines': [{'who': 'peri', 'text': '하나.'}, {'who': 'pato', 'text': '둘.', 'cue': 1}]}
        self.assertEqual(self.lint(script), ['LINT CLEAN'])

    def test_quiz_problems_are_the_packagers(self):
        for bad in ({'choices': ['가', '']}, {'choices': ['가', 1]}, {'answer': 3}, {'why': ' '}):
            with self.subTest(bad=bad):
                quiz = dict(QUIZ, **bad)
                script = {'quiz': quiz, 'lines': [{'who': 'peri', 'text': '하나.', 'cue': 1}]}
                self.assertEqual(self.lint(script), ['s01: ' + '; '.join(lessontool.quiz_ok(quiz))])
        long = {'quiz': dict(QUIZ, choices=['가' * 61, '나']), 'lines': [{'who': 'peri', 'text': '하나.', 'cue': 1}]}
        self.assertIn('over 60 chars', self.lint(long)[0])

    def test_cue_word_is_checked_in_the_spoken_line(self):
        def line(word):
            return {'lines': [{'who': 'peri', 'text': 'U-Net 구조를 봅니다', 'cue_at': {'word': word, 'step': 1}}]}
        gl = {'U-Net': '유넷'}
        self.assertEqual(self.lint(line('U-Net'), gl), ['LINT CLEAN'])
        self.assertEqual(self.lint(line('구조'), gl), ['LINT CLEAN'])
        for word in ('Net', '없는 말', ''):
            with self.subTest(word=word):
                self.assertEqual(self.lint(line(word), gl), [
                    's01 line 0: cue_at word %r is not in the spoken line (glossary readings applied); '
                    'its cue would fall at the line start' % word])

    def test_scene_motion_rules(self):
        script = {'lines': [{'who': 'peri', 'text': '하나.', 'cue': 1}]}
        ok = ('<section class="slide"><style>@keyframes s01-go{from{opacity:0}}</style>'
              '<svg data-play="1"><circle class="mv-in"/></svg></section>')
        self.assertEqual(self.lint(script, scene=ok), ['LINT CLEAN'])
        bad = '<section class="slide"><style>@keyframes go{from{opacity:0}}</style><script>x()</script><p data-in="1">a</p></section>'
        self.assertEqual(self.lint(script, scene=bad), ["s01: @keyframes go must start with 's01-'",
                                                        's01: scene.html has a <script> (the player does not run it)'])
        # a motion step no line reaches is a step nobody cues
        self.assertIn('s01: steps [2] in scene.html but no line cues them',
                      self.lint(script, scene='<section class="slide"><p data-in="1">a</p><g data-play="2"></g></section>'))

    def test_cue_position_is_one_rule(self):
        self.assertEqual(lessontool.cue_pos('피피오는 케이엘을 씁니다', 'KL', {'KL': '케이엘'}), 5 / 13)
        self.assertEqual(lessontool.cue_pos('가나다', '가', {}), 0.0)
        self.assertIsNone(lessontool.cue_pos('가나다', '라', {}))
        self.assertIsNone(lessontool.cue_pos('가나다', '', {}))


class SceneSteps(unittest.TestCase):
    def test_steps_named_in_a_scene(self):
        frag = ('<section class="slide"><p data-in="2">a</p><p data-out="4" data-dim="3">b</p><i data-hl="1,5">c</i>'
                r'<div class="tex" data-tex="\htmlData{in=6}{x} + \htmlData{hl=7,8}{y}"></div></section>')
        self.assertEqual(lessontool.steps_of(frag), [0, 1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(lessontool.steps_of('<g data-play="9"></g>'), [0, 9])

    def test_steps_where_motion_starts(self):
        # shots --at frames these steps: each data-play step, or the scene start when it animates without one
        self.assertEqual(lessontool.motion_steps('<g data-play="2"><i class="mv-in"></i></g><g data-play="4"></g>'), [2, 4])
        self.assertEqual(lessontool.motion_steps('<circle class="dot mv-path"/>'), [0])
        self.assertEqual(lessontool.motion_steps('<style>@keyframes s01-a{}</style>'), [0])
        self.assertEqual(lessontool.motion_steps('<p data-in="1">still</p>'), [])

    def test_arrow_markers_get_the_scene_prefix(self):
        out, same = scene_js('[S.prep(\'<section class="slide"><svg viewBox="0 0 1 1"><path marker-end="url(#m)"/></svg><svg><path/></svg></section>\', "s03"),'
                             ' S.prep(\'<section><svg></svg></section>\', "s03")]')
        self.assertIn('marker-end="url(#s03-m)"', out)
        self.assertEqual(out.count('<marker id="s03-m"'), 2)
        self.assertTrue(out.startswith('<section data-sid="s03" class="slide">'))
        self.assertEqual(same, '<section data-sid="s03"><svg></svg></section>')

    def test_what_a_step_does_to_an_element(self):
        el = lambda **d: '{dataset: %s}' % json.dumps(d)
        got = scene_js('[%s].map(e => [1, 2, 3].map(k => S.state(e, k)))' % ','.join(
            [el(**{'in': '2'}), el(out='2'), el(dim='3'), el(hl='1,3'), el()]))
        on = lambda *v: [dict(zip(('on', 'off', 'dim', 'hl'), x)) for x in v]
        F, T = False, True
        self.assertEqual(got, [on((F, F, F, F), (T, F, F, F), (T, F, F, F)),    # data-in="2": on from step 2
                               on((T, F, F, F), (T, T, F, F), (T, T, F, F)),    # data-out="2": off from step 2
                               on((T, F, F, F), (T, F, F, F), (T, F, T, F)),    # data-dim="3"
                               on((T, F, F, T), (T, F, F, F), (T, F, F, T)),    # data-hl="1,3": only at those steps
                               on((T, F, F, F), (T, F, F, F), (T, F, F, F))])

    def test_motion_starts_at_the_nearest_data_play_inside_the_scene(self):
        got = scene_js('(() => { const scene = {contains: p => !p.outside}, at = p => ({closest: () => p});'
                       ' return [S.playStep(at({dataset: {play: "3"}}), scene), S.playStep(at(null), scene),'
                       ' S.playStep(null, scene), S.playStep(at({dataset: {play: "2"}, outside: true}), scene)]; })()')
        self.assertEqual(got, [3, 0, 0, 0])   # its data-play; none: the scene start; one outside the scene does not count


def node_js(path, expr, name):
    """Evaluate expr in node with `name` = the browser file at path (it exports itself to node too)."""
    node = shutil.which('node')
    if not node:
        raise unittest.SkipTest('node not installed')
    code = 'const %s = require(%s); console.log(JSON.stringify(%s));' % (name, json.dumps(str(path)), expr)
    return json.loads(subprocess.run([node, '-e', code], capture_output=True, text=True, check=True).stdout)


def scene_js(expr):
    """Evaluate expr with S = design/themes/shell/steps.js (the scene rules the player and the previews share)."""
    return node_js(ROOT / 'design' / 'themes' / 'shell' / 'steps.js', expr, 'S')


def clock_js(expr):
    """Evaluate expr with C = player/clock.js (audio time -> page, step, line in the watch view)."""
    return node_js(ROOT / 'player' / 'clock.js', expr, 'C')


# two pages: page 1 from 0 s, steps 1 and 2 at 2 s and 5 s, and step 3 at 6 s keeping step 2's framing; page 2 from 15 s
CLOCK = json.dumps([
    {'t0': 0, 't1': 15, 'cues': [{'t': 0, 'step': 0}, {'t': 2, 'step': 1}, {'t': 5, 'step': 2}, {'t': 6, 'step': 3}],
     'lines': [{'t0': 0.5, 't1': 4}, {'t0': 4.5, 't1': 14}]},
    {'t0': 15, 't1': 30, 'cues': [{'t': 16, 'step': 1}], 'lines': []}])


class PlayerClock(unittest.TestCase):
    """Where the watch view is at audio time t (player/clock.js): the page, the cue and step, the line and its subtitle
    chunk, when a step's motion starts and where a camera or pan move began. A time a hair (1 ms) before a start counts
    as started: seeks and the packager's rounding land there."""

    def at(self, expr):
        return clock_js('(() => { const P = %s; return %s; })()' % (CLOCK, expr))

    def test_page_at_a_time(self):
        self.assertEqual(self.at('[-1, 0, 14.9, 15 - 1e-3, 15, 99].map(t => C.sceneAt(P, t))'), [0, 0, 0, 1, 1, 1])

    def test_cue_and_step_at_a_time(self):
        self.assertEqual(self.at('[1.99, 2 - 1e-3, 5 - 1e-3, 7].map(t => [C.cueAt(P[0], t), C.stepAt(P[0], t)])'),
                         [[0, 0], [1, 1], [2, 2], [3, 3]])
        self.assertEqual(self.at('[C.cueAt(P[1], 15), C.stepAt(P[1], 15), C.stepAt(P[1], 16)]'), [-1, 0, 1])  # before its first cue: step 0

    def test_line_at_a_time(self):
        self.assertEqual(self.at('[0.49, 0.5 - 1e-3, 4.2, 4.5, 14.5].map(t => C.lineAt(P[0], t))'), [-1, 0, 0, 1, 1])
        self.assertEqual(self.at('C.lineAt(P[1], 20)'), -1)

    def test_when_a_steps_motion_starts(self):
        # step k starts at the first cue that reaches it; no step (0) is the page start; a step no cue reaches never starts
        self.assertEqual(self.at('[0, 1, 2, 3, 4].map(k => C.playStart(P[0], k))'), [0, 2, 5, 6, None])  # Infinity -> null in JSON
        self.assertEqual(self.at('C.playStart(P[1], 0)'), 15)

    def test_a_move_starts_where_the_framing_last_changed(self):
        # steps 2 and 3 share a framing: at step 3 the move still runs from step 2's cue; a new framing starts its own
        self.assertEqual(self.at('[3, 2, 1, -1].map(i => C.runStart(P[0], i, (a, b) => a >= 2 && b >= 2))'), [2, 2, 1, -1])
        self.assertEqual(self.at('C.runStart(P[0], 3, () => true)'), 0)    # nothing changes: back to the first cue

    def test_subtitle_chunks(self):
        short = 'a short line'
        self.assertEqual(clock_js('C.chunks(%s)' % json.dumps(short)), [short])
        long = '첫째 마디는 여기까지 이어지는 말입니다, 둘째 마디도 꽤 길게 이어지는 말입니다. 셋째 마디는 짧습니다.'
        got = clock_js('C.chunks(%s)' % json.dumps(long))
        self.assertGreater(len(got), 1)
        self.assertTrue(all(len(c) <= 46 for c in got), got)
        self.assertEqual(' '.join(got), long)                              # split at clause ends, nothing lost
        # clauses are joined while the chunk stays within 46 characters (exactly 46 still fits), then a new one starts
        a, b = 'a' * 20 + ', ', 'b' * 22 + ', '
        self.assertEqual(clock_js('C.chunks(%s)' % json.dumps(a + b + 'ccccc')), [(a + b).strip(), 'ccccc'])

    def test_subtitles_are_not_cut_inside_a_number_or_a_quote(self):
        # a clause ends at a mark with a space after it. Each case: the chunks its line is shown in
        for want in (
                ['우연히 나온 것이 아닐 확률입니다. 여러 번 시도했다는 것까지 셈합니다.', '보통 0.95를 넘으면 통과로 봅니다.'],
                ['두 전략의 상관이 없으면 기대하는 값은 그대로 더해져서, 합쳐서 1.0이 됩니다.', '두 배입니다.'],
                ['표본이 짧으면 문턱은 1.73까지 오르고, 그 문턱을 넘는 비율은 39.5%,', '절반이 안 됩니다.'],
                ['저소득 성인에게 월 1,000달러를 3년 동안 준 무작위 실험이 있습니다,', '결과는 엇갈렸습니다.'],
                ['코드를 읽지 않는 사람은 "이 린 평가, 어디까지 됐어?"라고 물을 수 있을까요?', '네, 있습니다.'],
                ['앞에 공사 차량이 차로를 막고 있어서 천천히 서행한다고 말합니다. "서행한다."', '그렇게 말하고 나서 실제로 속도를 줄입니다.'],
                ['정말 그럴까요? 그렇습니다! 버전 2.0은, 앞의 1.5와 다르게 끝이 숫자 3.', '그래도 문장은 여기서 나뉩니다.']):
            with self.subTest(line=want):
                self.assertEqual(clock_js('C.chunks(%s)' % json.dumps(' '.join(want))), want)
        alone = '문장 부호가 하나도 없이 길게 이어지는 말은 나눌 곳이 없으니 마흔여섯 자를 넘어도 그대로 한 번에 보인다'
        self.assertEqual(clock_js('C.chunks(%s)' % json.dumps(alone)), [alone])

    def test_subtitle_chunk_shown_at_a_time(self):
        # a line's time is split evenly between its chunks; before the line or past its end it stays on the first or last
        self.assertEqual(clock_js('[9.999, 10, 12.4, 12.5, 14.99, 20].map(t => C.chunkAt({t0: 10, t1: 15}, 2, t))'),
                         [0, 0, 0, 1, 1, 1])


ASSET_CASES = [
    ('<img src="shot.png" alt="a">', '<img src="P/shot.png" alt="a">'),
    ('<svg><image href="img/x.jpg"/></svg>', '<svg><image href="P/img/x.jpg"/></svg>'),
    ('<image xlink:href="y.png"/>', '<image xlink:href="P/y.png"/>'),
    ('<img src="https://e.org/a.png">', None), ('<img src="/abs.png">', None), ('<img src="data:image/png;base64,AA">', None),
    ('<a href="#top">x</a>', None), ('<p data-src="a.png">', None), ('<img src="">', None),
]


class SceneAssets(unittest.TestCase):
    """A scene's own image files are relative to its folder, in the deck and in the player alike (shell/steps.js)."""
    def test_relative_files_get_the_scene_folder(self):
        out = scene_js('%s.map(f => S.prep(f, "s01", "P/"))' % json.dumps([f for f, _ in ASSET_CASES]))
        self.assertEqual(out, [w or f for f, w in ASSET_CASES])

    def test_the_deck_points_back_to_the_scene_folder(self):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            (d / 'scenes' / 's02').mkdir(parents=True)
            (d / 'outline.json').write_text('{"type": "stack"}')
            (d / 'scenes' / 's02' / 'scene.html').write_text('<section class="slide"><img src="shot.png"></section>')
            (d / 'scenes' / 's02' / 'shot.png').write_bytes(b'png')
            deck = lessontool.deck(d)
            if not shutil.which('google-chrome'):
                self.skipTest('google-chrome not installed')
            dom = lessontool.chrome('--virtual-time-budget=2000', '--dump-dom', deck.as_uri()).stdout
            src = re.search(r'<img src="([^"]+)"', dom).group(1)
            self.assertEqual(src, '../scenes/s02/shot.png')
            self.assertIn('<section data-sid="s02" class="slide', dom)
            self.assertTrue((deck.parent / src).resolve().is_file())

    def test_a_scene_with_a_script_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            (d / 'scenes' / 's01').mkdir(parents=True)
            (d / 'outline.json').write_text('{}')
            (d / 'scenes' / 's01' / 'scene.html').write_text('<section class="slide"><script>x()</script></section>')
            with self.assertRaises(SystemExit) as e:
                lessontool.deck(d)
            self.assertIn('no <script>', str(e.exception))


class Server(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = pathlib.Path(tmp.name)
        patch = mock.patch.object(A, 'DATA', self.data)
        patch.start()
        self.addCleanup(patch.stop)

    def lesson(self, lid, series, index, created, duration=60.0):
        b = self.data / lid / 'build'
        b.mkdir(parents=True)
        (self.data / lid / 'scenes' / 's01').mkdir(parents=True)
        (self.data / lid / 'scenes' / 's01' / 'scene.html').write_text('<section class="slide"></section>')
        (self.data / lid / 'outline.json').write_text('{}')
        scenes = [{'id': 's01', 'title': '첫 장면', 't0': 0.4, 't1': duration, 'thumb': 'build/thumbs/s01.jpg'}]
        (b / 'lesson.json').write_text(json.dumps({
            'id': lid, 'kind': 'theory', 'theme': 'sumi', 'title': lid, 'duration': duration, 'created': created,
            'series': {'id': series, 'title': series.upper(), 'index': index}, 'scenes': scenes}), encoding='utf-8')

    def test_library_groups_lessons_by_series(self):
        self.lesson('rl-a', 'rl', 2, '2026-12-02')
        self.lesson('rl-b', 'rl', 1, '2026-12-01', duration=90.0)
        self.lesson('slam', 'slam', 1, '2026-12-03')
        (self.data / 'broken' / 'build').mkdir(parents=True)
        (self.data / 'broken' / 'build' / 'lesson.json').write_text('{not json')
        ser = TestClient(A.app).get('/api/library').json()['series']
        self.assertEqual([s['id'] for s in ser], ['slam', 'rl'])            # newest first
        rl = ser[1]
        self.assertEqual([x['id'] for x in rl['lessons']], ['rl-b', 'rl-a'])  # by episode number, not by folder name
        self.assertEqual((rl['count'], rl['duration'], rl['updated']), (2, 150.0, '2026-12-02'))
        self.assertEqual(rl['thumb'], 'lessons/rl-b/build/thumbs/s01.jpg')
        self.assertEqual(rl['lessons'][0]['chapters'], [{'title': '첫 장면', 't0': 0.4}])

    def test_only_scenes_and_build_leave_a_lesson_folder(self):
        self.lesson('rl-1', 'rl', 1, '2026-12-01')
        (self.data / 'secret.json').write_text('{}')
        http = TestClient(A.app)
        get = lambda path: http.get('/lessons/rl-1/' + path)
        self.assertEqual(get('scenes/s01/scene.html').text, '<section class="slide"></section>')
        self.assertEqual(get('build/lesson.json').json()['id'], 'rl-1')
        (self.data / 'rl-1' / 'scenes' / 's01' / 'shot.png').write_bytes(b'png')     # a scene's own image
        self.assertEqual(get('scenes/s01/shot.png').content, b'png')
        for path in ('outline.json', '%2e%2e/secret.json', 'scenes/%2e%2e/outline.json', 'build/nope.json'):
            with self.subTest(path=path):
                self.assertEqual(get(path).status_code, 404)
        self.assertEqual(http.get('/api/lessons/nope').status_code, 404)
        self.assertEqual(http.get('/api/lessons/rl-1').json()['id'], 'rl-1')

    def test_reading_json_is_the_one_more_file_of_a_lesson_folder(self):
        self.lesson('rl-1', 'rl', 1, '2026-12-01')
        get = lambda path: TestClient(A.app).get('/lessons/rl-1/' + path)
        self.assertEqual(get('reading.json').status_code, 404)                    # an episode without one
        (self.data / 'rl-1' / 'reading.json').write_text('{"lesson": "rl-1", "version": 1, "scenes": []}', encoding='utf-8')
        (self.data / 'rl-1' / 'reading.json.bak').write_text('{}')
        (self.data / 'rl-1' / 'notes.json').write_text('{}')
        self.assertEqual(get('reading.json').json()['lesson'], 'rl-1')
        for path in ('outline.json', 'reading.json.bak', 'notes.json', 'reading.json/x', 'build/../outline.json'):
            with self.subTest(path=path):
                self.assertEqual(get(path).status_code, 404)


class Share(unittest.TestCase):
    """A share link opens one 강의 read-only: its series, its lessons' scenes and build, the player and themes.
    Seen over HTTP, as the Hub passes it on (GET under /share/<key>/), so the checks hold however the routes are made."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = pathlib.Path(tmp.name) / 'lessons'
        self.data.mkdir()
        for p in (mock.patch.object(A, 'DATA', self.data), mock.patch.object(SH, 'FILE', pathlib.Path(tmp.name) / 'shares.json'),
                  mock.patch.object(V, 'SETTINGS', pathlib.Path(tmp.name) / 'settings.json')):
            p.start()
            self.addCleanup(p.stop)
        for lid, ser, i in (('rl-1', 'rl', 1), ('rl-2', 'rl', 2), ('slam-1', 'slam', 1)):
            Server.lesson(self, lid, ser, i, '2026-12-0%d' % i)
        self.http = TestClient(A.app)

    def get(self, key, path):
        """GET /share/<key>/<path>: the response (status 200), else its status code."""
        r = self.http.get('/share/%s/%s' % (key, path))
        return r if r.status_code == 200 else r.status_code

    def test_one_link_per_series_and_revoking_closes_it(self):
        a = A.share_create({'series': 'rl'})
        self.assertRegex(a['key'], SH.KEY_RE)
        self.assertEqual(A.share_create({'series': 'rl'})['key'], a['key'])        # the same link again
        self.assertNotEqual(A.share_create({'series': 'slam'})['key'], a['key'])
        self.assertEqual([x['key'] for x in A.shares('rl')['links']], [a['key']])
        with self.assertRaises(HTTPException):
            A.share_create({'series': 'nope'})
        self.assertEqual(self.get(a['key'], 'api/library').json()['series'][0]['id'], 'rl')
        A.share_revoke(a['key'])
        self.assertEqual(self.get(a['key'], 'api/library'), 404)
        self.assertEqual(self.get(a['key'], ''), 404)
        self.assertEqual(A.shares('rl')['links'], [])
        with self.assertRaises(HTTPException):
            A.share_revoke(a['key'])

    def test_a_link_lets_out_only_its_own_series(self):
        k = A.share_create({'series': 'rl'})['key']
        lib = self.get(k, 'api/library').json()
        self.assertEqual([s['id'] for s in lib['series']], ['rl'])
        self.assertEqual(lib['shared'], True)
        self.assertEqual([x['id'] for x in lib['series'][0]['lessons']], ['rl-1', 'rl-2'])
        self.assertEqual(self.get(k, 'api/lessons/rl-2').json()['id'], 'rl-2')
        self.assertEqual(self.get(k, 'lessons/rl-1/scenes/s01/scene.html').text, '<section class="slide"></section>')
        for path in ('', 'index.html'):
            with self.subTest(path=path):
                self.assertIn('<script src="app.js?v=', self.get(k, path).text)
        self.assertIn('Peripato', self.get(k, 'app.js').text)
        self.assertIn('--', self.get(k, 'themes/base.css').text)
        self.assertEqual(self.http.get('/share/%s' % k, follow_redirects=False).headers['location'], '/share/%s/' % k)
        for path in ('api/lessons/slam-1', 'lessons/slam-1/build/lesson.json', 'lessons/slam-1/scenes/s01/scene.html',
                     'lessons/rl-1/outline.json', 'lessons/rl-1/%2e%2e/slam-1/build/lesson.json', 'themes/%2e%2e/%2e%2e/CLAUDE.md',
                     'api/voices', 'api/settings', 'api/shares?series=slam', 'api/resynth', 'voices/x.wav',
                     'api/lessons/rl-1/x', 'settings', 'nope.js', 'pwa/nope.png'):
            with self.subTest(path=path):
                self.assertEqual(self.get(k, path), 404)

    def test_a_link_leaves_out_where_and_by_whom_a_lesson_was_made(self):
        f = self.data / 'rl-1' / 'build' / 'lesson.json'
        L = json.loads(f.read_text(encoding='utf-8')) | {'workspace': '2026.12.01_rl/episodes/01', 'session': 'sess-1'}
        L['series'] = L['series'] | {'plan': 'atelier/2026.12.01_rl/series_plan.json'}
        f.write_text(json.dumps(L), encoding='utf-8')
        k = A.share_create({'series': 'rl'})['key']
        for path in ('api/lessons/rl-1', 'lessons/rl-1/build/lesson.json'):
            with self.subTest(path=path):
                shared = self.get(k, path).json()
                self.assertEqual(shared['id'], 'rl-1')
                self.assertFalse({'workspace', 'session'} & set(shared))
                self.assertNotIn('plan', shared['series'])
                self.assertEqual(shared['series']['id'], 'rl')
                self.assertNotIn('sess-1', self.get(k, path).text)
                self.assertNotIn('series_plan', self.get(k, path).text)
                owner = self.http.get('/' + path).json()                    # the owner's pages: as packaged
                self.assertEqual((owner['workspace'], owner['session']), ('2026.12.01_rl/episodes/01', 'sess-1'))
                self.assertEqual(owner['series']['plan'], 'atelier/2026.12.01_rl/series_plan.json')

    def test_a_link_opens_no_json_of_build_but_lesson_json(self):
        build = self.data / 'rl-1' / 'build'
        (build / 'lesson.new.json').write_text('{"workspace": "x"}', encoding='utf-8')     # a cut packaging leaves it
        k = A.share_create({'series': 'rl'})['key']
        self.assertEqual(self.get(k, 'lessons/rl-1/build/lesson.new.json'), 404)
        self.assertEqual(self.http.get('/lessons/rl-1/build/lesson.new.json').status_code, 200)   # the owner still can
        self.assertEqual(self.get(k, 'lessons/rl-1/build/lesson.json').json()['id'], 'rl-1')
        (build / 'audio.m4a').write_bytes(b'audio')
        self.assertEqual(self.get(k, 'lessons/rl-1/build/audio.m4a').content, b'audio')

    def test_a_link_opens_the_reading_text_of_its_own_series_only(self):
        for lid in ('rl-1', 'slam-1'):
            (self.data / lid / 'reading.json').write_text(json.dumps({'lesson': lid, 'version': 1, 'scenes': []}), encoding='utf-8')
        k = A.share_create({'series': 'rl'})['key']
        self.assertEqual(self.get(k, 'lessons/rl-1/reading.json').json()['lesson'], 'rl-1')
        self.assertEqual(self.get(k, 'lessons/rl-2/reading.json'), 404)              # an episode without one
        self.assertEqual(self.get(k, 'lessons/slam-1/reading.json'), 404)            # another series
        self.assertEqual(self.get(k, 'lessons/rl-1/outline.json'), 404)

    def test_a_link_opens_no_other_route_with_another_series(self):
        # every GET route the owner has, asked under a link of rl with slam's lesson: 404, except what a link is meant
        # to open (the page, its series, the player files, themes, home-screen icons); a route added later is covered too
        k = A.share_create({'series': 'rl'})['key']
        fill = {'lid': 'slam-1', 'path': 'build/lesson.json', 'eid': 'supertonic', 'vid': 'F1'}
        meant = {'/', '/index.html', '/api/library'}
        seen = 0
        for route, ops in A.app.openapi()['paths'].items():          # every route, also those of included routers
            if 'get' not in ops or route.startswith('/share'):
                continue
            path = route
            for name, v in fill.items():
                path = path.replace('{%s}' % name, v)
            self.assertNotIn('{', path, 'a new path parameter: give it a value in fill')
            got = self.get(k, path.lstrip('/'))
            with self.subTest(route=route):
                if route in meant:
                    self.assertEqual(got.status_code, 200)
                    self.assertNotIn('slam', got.text)
                else:
                    self.assertEqual(got, 404)
            seen += 1
        self.assertGreater(seen, 8)

    def test_a_link_writes_nothing(self):
        # the Hub passes only GET and HEAD under share/; the server itself has no other method there either
        k = A.share_create({'series': 'rl'})['key']
        before = SH.FILE.read_text()
        for method, path, body in (('POST', 'api/shares', {'series': 'slam'}), ('DELETE', 'api/shares/' + k, None),
                                   ('PUT', 'api/settings', {}), ('POST', 'api/resynth', {}), ('POST', 'api/tts/try', {'text': 'a'})):
            with self.subTest(method=method, path=path):
                r = self.http.request(method, '/share/%s/%s' % (k, path), json=body)
                self.assertIn(r.status_code, (404, 405))
        self.assertEqual(SH.FILE.read_text(), before)
        self.assertFalse(V.SETTINGS.exists())

    def test_home_screen_icon_is_served_on_both_paths(self):
        """A phone's "add to home screen" reads the manifest (pwa/, public at the Hub); every icon it names must load, also under a share link."""
        page = (A.PLAYER / 'index.html').read_text(encoding='utf-8')
        self.assertIn('href="pwa/manifest.webmanifest"', page)
        man = json.loads((A.PLAYER / 'pwa' / 'manifest.webmanifest').read_text(encoding='utf-8'))
        self.assertEqual(man['start_url'], '../')                         # back to the page the shortcut was made from
        self.assertIn('512x512', [i['sizes'] for i in man['icons']])
        self.assertIn('"pwa/"', (A.ROOT / 'murmur-app.toml').read_text(encoding='utf-8'))
        k = A.share_create({'series': 'rl'})['key']
        for src in ['manifest.webmanifest'] + [i['src'] for i in man['icons']]:
            with self.subTest(src=src):
                self.assertFalse(src.startswith('/'))                    # the Hub puts /peripato in front
                want = (A.PLAYER / 'pwa' / src).read_bytes()
                self.assertEqual(self.http.get('/pwa/' + src).content, want)
                self.assertEqual(self.get(k, 'pwa/' + src).content, want)

    def test_a_broken_links_file_is_reported_and_never_written_over(self):
        A.share_create({'series': 'rl'})
        broken = SH.FILE.read_text()[:-3]                       # cut off: no longer JSON
        SH.FILE.write_text(broken)
        with self.assertRaises(store.BrokenFile):
            A.share_create({'series': 'slam'})
        self.assertEqual(SH.FILE.read_text(), broken)           # the old links are still there to repair
        # what a page is told: the owner gets the file and the reason; a share link, no paths. Also when the server
        # runs under a root path (uvicorn --root-path): the request path then starts with it, not with /share/
        for root in ('', '/peripato'):
            http = TestClient(A.app, root_path=root, raise_server_exceptions=False)
            with self.subTest(root=root), self.assertLogs('peripato', 'ERROR'):
                r = http.get(root + '/api/shares?series=rl')
                self.assertEqual(r.status_code, 500)
                self.assertIn('shares.json is not valid JSON', r.json()['detail'])
            for path in ('api/library', '', 'lessons/rl-1/build/lesson.json'):
                with self.subTest(root=root, path=path), self.assertLogs('peripato', 'ERROR'):
                    r = http.get('%s/share/%s/%s' % (root, 'A' * 16, path))
                    self.assertEqual((r.status_code, r.json()['detail']), (500, 'server data file is broken'))
        self.assertEqual(SH.FILE.read_text(), broken)

    def test_a_link_gets_the_scene_rules_the_player_needs(self):
        key = A.share_create({'series': 'rl'})['key']
        self.assertEqual(self.get(key, 'themes/shell/steps.js').content, (A.THEMES / 'shell' / 'steps.js').read_bytes())
        self.assertRegex(self.get(key, '').text, r'"themes/shell/steps\.js\?v=[0-9a-f]{10}"')   # a deploy reaches phones

    def test_a_link_gets_every_player_file_the_page_loads(self):
        # each local script and stylesheet index.html names is content-hashed and served under the share link too
        key = A.share_create({'series': 'rl'})['key']
        page = self.get(key, '').text
        local = re.findall(r'(?:src|href)="(?!https?:|pwa/)([^"?]+)\?v=[0-9a-f]{10}"', page)
        self.assertIn('clock.js', local)
        self.assertEqual(re.findall(r'(?:src|href)="(?!https?:|pwa/)([^"?]+)"', page), [])   # none left unhashed
        for f in local:
            with self.subTest(f=f):
                r = self.get(key, f)
                self.assertEqual(r.content, ((A.THEMES / f[7:]) if f.startswith('themes/') else (A.PLAYER / f)).read_bytes())
                self.assertEqual(r.headers['cache-control'], 'no-cache')

    def test_unknown_or_malformed_keys_open_nothing(self):
        A.share_create({'series': 'rl'})
        for key in ('short', 'x' * 20, '..%2F..%2Fetc', 'a' * 65, 'A' * 16):
            for path in ('', 'api/library', 'app.js', 'themes/base.css', 'lessons/rl-1/build/lesson.json'):
                with self.subTest(key=key, path=path):
                    self.assertEqual(self.get(key, path), 404)


class VoiceSettings(unittest.TestCase):
    """Only the built-in Supertonic voices: no engines.json, no voice bank, settings in a temporary file."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = pathlib.Path(tmp.name) / 'settings.json'
        for name, value in (('SETTINGS', self.file), ('ENGINES', pathlib.Path(tmp.name) / 'none.json')):
            patch = mock.patch.object(V, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(V.VB, 'voices_for', lambda engine: [])
        patch.start()
        self.addCleanup(patch.stop)

    def test_saved_choice_is_read_back_and_unknown_voices_fall_back(self):
        self.assertEqual(V.settings()['voices'], V.DEFAULT)
        V.save_settings({'voices': {'peri': {'engine': 'supertonic', 'voice': 'F1'}}})
        self.assertEqual(V.settings()['voices'], dict(V.DEFAULT, peri={'engine': 'supertonic', 'voice': 'F1'}))
        self.file.write_text(json.dumps({'voices': {'peri': {'engine': 'gone', 'voice': 'x'}}}))
        self.assertEqual(V.settings()['voices'], V.DEFAULT)
        with self.assertRaises(KeyError):
            V.save_settings({'voices': {'pato': {'engine': 'supertonic', 'voice': 'zzz'}}})

    def test_saving_an_unknown_voice_is_refused_as_not_found(self):
        with self.assertRaises(HTTPException) as e:
            A.put_settings({'voices': {'pato': {'engine': 'supertonic', 'voice': 'zzz'}}})
        self.assertEqual((e.exception.status_code, e.exception.detail), (404, "'unknown voice supertonic/zzz'"))
        self.assertFalse(self.file.exists())
        saved = A.put_settings({'voices': {'pato': {'engine': 'supertonic', 'voice': 'F1'}}})
        self.assertEqual(saved['voices']['pato'], {'engine': 'supertonic', 'voice': 'F1'})

    def test_a_broken_settings_file_is_reported_and_never_written_over(self):
        V.delete_voice('supertonic', 'F1')                      # settings.json now holds the hidden list
        self.file.write_text('{"hidden": ["supertonic/F1"], ')
        for call in (V.settings, lambda: V.save_settings({'voices': {'pato': {'engine': 'supertonic', 'voice': 'F2'}}}),
                     lambda: V.delete_voice('supertonic', 'F2')):
            with self.assertRaises(store.BrokenFile):
                call()
        self.assertEqual(self.file.read_text(), '{"hidden": ["supertonic/F1"], ')
        self.file.write_text('[]')                              # JSON, but not the settings object
        with self.assertRaises(store.BrokenFile):
            V.settings()

    def test_settings_cut_inside_a_character_are_broken_too(self):
        self.file.write_bytes('{"voices": {"peri": {"instructions": "차분'.encode()[:-1])   # half a UTF-8 character
        with self.assertRaises(store.BrokenFile):
            V.delete_voice('supertonic', 'F2')        # not the "voice in use" ValueError (409)

    def test_settings_are_written_where_asked_and_stay_readable_by_hand(self):
        nested = self.file.parent / 'a' / 'b' / 'settings.json'
        store.write(nested, {'hidden': ['x'], 'note': '차분한'})
        self.assertEqual(nested.read_text(encoding='utf-8'), '{\n "hidden": [\n  "x"\n ],\n "note": "차분한"\n}')
        self.assertEqual(store.read(nested, {}), {'hidden': ['x'], 'note': '차분한'})

    def test_a_voice_in_use_cannot_be_deleted(self):
        with self.assertRaises(ValueError):
            V.delete_voice('supertonic', V.DEFAULT['peri']['voice'])
        with self.assertRaises(KeyError):
            V.delete_voice('supertonic', 'zzz')
        V.delete_voice('supertonic', 'F1')
        self.assertEqual(json.loads(self.file.read_text())['hidden'], ['supertonic/F1'])
        self.assertNotIn('F1', [v['id'] for v in V.engine('supertonic')['voices']])


class Publish(unittest.TestCase):
    """An episode is made in atelier/YYYY.MM.DD_<series>/episodes/NN/; the web app gets only what it plays."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = pathlib.Path(self.tmp.name)
        self.ws, self.root = t / 'atelier' / '2026.12.08_slam-papers' / 'episodes' / '01', t / 'data' / 'lessons'
        self.ws.mkdir(parents=True)
        write_lesson(self.ws, {'s01': {'lines': [{'who': 'peri', 'text': '하나.'}]}},
                     {'id': 'vggt-long', 'type': 'paper-review', 'title': 'VGGT-Long'})
        files = ['glossary.json', 'reading.json', 'notes.md', 'review.md', 'CLAUDE.md', 'scenes/s01/scene.html', 'scenes/s01/fig.png',
                 'sources/pdf/2507.16443.pdf', 'sources/index.json', 'build/lesson.json', 'build/audio.m4a',
                 'build/thumbs/s01.jpg', 'build/reading/s01.webp', 'build/tts/ab.wav', 'build/deck.html', 'build/shots/s01_0.png',
                 '.claude/skills/x/SKILL.md']
        for f in files:
            (self.ws / f).parent.mkdir(parents=True, exist_ok=True)
            (self.ws / f).write_text(f)

    def published(self, dest):
        return sorted(str(p.relative_to(dest)) for p in dest.rglob('*') if p.is_file())

    def test_only_what_the_player_needs_is_copied_under_the_id_without_the_date(self):
        dest = lessontool.publish(self.ws, self.root)
        self.assertEqual(dest, self.root / 'vggt-long')
        self.assertEqual(self.published(dest), ['build/audio.m4a', 'build/lesson.json', 'build/reading/s01.webp', 'build/thumbs/s01.jpg',
                                                'build/tts/ab.wav', 'glossary.json', 'outline.json', 'reading.json',
                                                'scenes/s01/fig.png', 'scenes/s01/scene.html', 'scenes/s01/script.json'])
        self.assertEqual((dest / 'build/tts/ab.wav').stat().st_ino, (self.ws / 'build/tts/ab.wav').stat().st_ino)
        self.assertNotEqual((dest / 'scenes/s01/scene.html').stat().st_ino, (self.ws / 'scenes/s01/scene.html').stat().st_ino)
        self.assertEqual([p.name for p in self.root.parent.iterdir()], ['lessons'])   # no staging folders left

    def test_publishing_again_replaces_the_old_copy(self):
        lessontool.publish(self.ws, self.root)
        (self.root / 'vggt-long' / 'stray.txt').write_text('x')
        (self.ws / 'scenes/s01/fig.png').unlink()
        dest = lessontool.publish(self.ws, self.root)
        self.assertNotIn('stray.txt', self.published(dest))
        self.assertNotIn('scenes/s01/fig.png', self.published(dest))
        self.assertEqual(list(self.root.iterdir()), [dest])

    def test_outline_id_wins_and_an_unpackaged_or_published_folder_is_refused(self):
        self.assertEqual(lessontool.lesson_id(self.ws, {}), 'slam-papers-01')
        self.assertEqual(lessontool.lesson_id(pathlib.Path('2026.12.08_rl-basics'), {}), 'rl-basics')
        dest = lessontool.publish(self.ws, self.root)
        with self.assertRaises(SystemExit):
            lessontool.publish(dest, self.root)
        (self.ws / 'build/lesson.json').unlink()
        with self.assertRaises(SystemExit):
            lessontool.publish(self.ws, self.root)

    def test_init_makes_a_lecture_with_shared_sources_and_episodes_and_copies_no_rules(self):
        lec = pathlib.Path(self.tmp.name) / 'atelier' / '2026.12.09_rl-basics'
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.dict('os.environ', {'CLAUDE_CODE_SESSION_ID': 'sess-1'}):
            ep = lessontool.init(lec, 'theory', title='강화학습 기초')
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.dict('os.environ', clear=True):
            lessontool.init(lec, 'theory', title='강화학습 기초', episode='02')
        o = json.loads((ep / 'outline.json').read_text(encoding='utf-8'))
        self.assertEqual((o['id'], o['series']), ('rl-basics-01', {'id': 'rl-basics', 'title': '강화학습 기초', 'index': 1}))
        self.assertEqual(o['session'], 'sess-1')                        # the session that writes it (claude --resume)
        o2 = json.loads((lec / 'episodes/02/outline.json').read_text(encoding='utf-8'))
        self.assertEqual((o2['id'], o2['session']), ('rl-basics-02', None))  # outside Claude Code: unknown
        self.assertTrue((lec / 'sources' / 'pdf').is_dir())
        rules = lec.parent / 'CLAUDE.md'
        self.assertEqual(rules.resolve(), ROOT / 'studio' / 'CLAUDE.md')
        self.assertFalse(any(p.name in ('CLAUDE.md', '.claude') for p in lec.rglob('*')))


# Two drawn lines (.dr, the theme's pp-draw): one plain, one inside a motion group that starts at step 1.
DRAWN = ('<section class="slide"><style>@keyframes s01-go{from{opacity:0}}</style>'
         '<svg width="1280" height="720" viewBox="0 0 1280 720" style="position:absolute;left:0;top:0">'
         '<path class="dr" pathLength="1" d="M100 300 H1180" style="stroke:#ff0000;stroke-width:24;fill:none"/>'
         '<g data-play="1"><path class="dr" pathLength="1" d="M100 500 H1180" style="stroke:#ff0000;stroke-width:24;fill:none"/>'
         '<circle cx="900" cy="640" r="20" style="animation:s01-go 2s both"/></g>'
         '<path class="fl" d="M100 650 H600" marker-end="url(#m)" style="stroke:#ff0000;stroke-width:2"/></svg></section>')
# Its arrowhead (marker, design/themes/shell/steps.js prep): tip at x=601, base at x=588, y 644-655; the 2px line itself is y 649-650.
HEAD = [(590, 646), (590, 653)]


@unittest.skipUnless(shutil.which('google-chrome'), 'needs google-chrome (shots, thumbnails)')
class PreviewPictures(unittest.TestCase):
    """shots and package thumbnails show the finished picture: a drawn line is drawn to its end (not cut, not missing)
    and an arrow has its head."""

    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        write_lesson(self.d, {'s01': {'lines': [{'who': 'peri', 'text': '하나.', 'cue': 1}]}})
        (self.d / 'scenes' / 's01' / 'scene.html').write_text(DRAWN, encoding='utf-8')

    def assert_lines_drawn(self, png, scale=1.0):
        from PIL import Image
        im = Image.open(png).convert('RGB')
        for y in (300, 500):
            for x in (150, 640, 1130):     # start, middle and end of each line
                r, g, b = im.getpixel((int(x * scale), int(y * scale)))
                with self.subTest(png=png.name, x=x, y=y):
                    self.assertTrue(r > 180 and g < 90 and b < 90, 'no red line at (%d,%d): %s' % (x, y, (r, g, b)))

    def assert_arrowhead(self, png, scale=1.0):
        from PIL import Image
        im = Image.open(png).convert('RGB')
        bg = im.getpixel((int(590 * scale), int(630 * scale)))
        for x, y in HEAD:
            px = im.getpixel((int(x * scale), int(y * scale)))
            with self.subTest(png=png.name, x=x, y=y):
                self.assertGreater(sum(abs(p - q) for p, q in zip(px, bg)), 90, 'no arrowhead at (%d,%d): %s' % (x, y, px))

    def test_shots_draw_the_lines(self):
        with contextlib.redirect_stdout(io.StringIO()):
            lessontool.shots(self.d)
        self.assert_lines_drawn(self.d / 'build' / 'shots' / 's01_1.png')
        self.assert_arrowhead(self.d / 'build' / 'shots' / 's01_1.png')

    def test_thumbnail_draws_the_lines(self):
        P.thumbs(self.d, ['s01'])
        self.assert_lines_drawn(self.d / 'build' / 'thumbs' / 's01.jpg', scale=0.5)
        self.assert_arrowhead(self.d / 'build' / 'thumbs' / 's01.jpg', scale=0.5)
        from PIL import Image
        big = self.d / 'build' / 'reading' / 's01.webp'               # the reading view's picture: the same, at 2x
        with Image.open(big) as im:
            self.assertEqual(im.size, (2560, 1440))
        self.assert_lines_drawn(big, scale=2)
        self.assert_arrowhead(big, scale=2)


class VoxAbruptEnd(unittest.TestCase):
    """VoxCPM2 sometimes stops in the middle of the last syllable, and does so every time with the same seed: such a
    take is spoken again with the next seed, a finished one is kept as it is."""
    SR = 1000

    @classmethod
    def setUpClass(cls):
        import importlib.util, types
        sys.path.insert(0, str(ROOT / 'server' / 'tts' / 'common'))
        cls.seeds = []
        cls.fake_torch = types.SimpleNamespace(manual_seed=cls.seeds.append)
        with mock.patch.dict(sys.modules, {'torch': cls.fake_torch}):
            spec = importlib.util.spec_from_file_location('vox_server', ROOT / 'server' / 'tts' / 'voxcpm2' / 'server.py')
            cls.V = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.V)
        import ttsbase
        cls.T = ttsbase

    def take(self, ends_well, level=0.1):
        x = np.full(self.SR, level, dtype=np.float32)
        if ends_well:
            x[-60:] *= np.linspace(1, 0, 60, dtype=np.float32) ** 3
        return x

    def speak(self, takes, text='끝까지 말하는 문장입니다.', seed=None, voice=None):
        """Speak with a fake model whose k-th generation gives takes[k]; returns (audio, seeds used)."""
        left = list(takes)
        e = self.V.VoxEngine()
        e.sample_rate = self.SR
        e._m = type('M', (), {'generate': lambda self, **k: left.pop(0)})()
        self.seeds.clear()
        with mock.patch.dict(sys.modules, {'torch': self.fake_torch}), \
                mock.patch.object(e, '_full', lambda v: voice or {'instructions': 'x', 'seed': 7}):
            return e.synthesize(text, {'id': 'v'}, None, None, seed), list(self.seeds)

    def test_ends_abruptly(self):
        self.assertTrue(self.T.ends_abruptly(self.take(False), self.SR))
        self.assertFalse(self.T.ends_abruptly(self.take(True), self.SR))
        self.assertFalse(self.T.ends_abruptly(np.zeros(100), self.SR))
        self.assertFalse(self.T.ends_abruptly(np.zeros(0), self.SR))

    def test_ends_abruptly_is_relative_to_the_pieces_own_level(self):
        self.assertTrue(self.T.ends_abruptly(self.take(False, 0.005), self.SR))
        self.assertFalse(self.T.ends_abruptly(self.take(True, 0.005), self.SR))
        faded = self.take(False)
        faded[-60:] = 0.001  # 40 dB down, not digital silence
        self.assertFalse(self.T.ends_abruptly(faded, self.SR))

    def test_ends_abruptly_from_20_db_down(self):
        for db, abrupt in ((19, True), (21, False)):
            x = self.take(False)
            x[-60:] *= 10 ** (-db / 20)
            self.assertEqual(self.T.ends_abruptly(x, self.SR), abrupt, f'last 60 ms {db} dB down')

    def test_ends_abruptly_judges_the_last_20_ms_not_the_last_sample(self):
        x = self.take(False)
        x[-1] = 0  # a zero crossing while the voice is still sounding
        self.assertTrue(self.T.ends_abruptly(x, self.SR))

    def test_a_finished_take_is_kept_with_the_voices_seed(self):
        good = self.take(True)
        out, seeds = self.speak([good])
        self.assertEqual(seeds, [7])
        np.testing.assert_array_equal(out, good)

    def test_a_bank_voice_without_a_seed_starts_at_zero(self):
        # the seed decides how a line sounds: bank voices have none and must keep the one they were made with
        _, seeds = self.speak([self.take(True)], voice={'ref': 'r.wav', 'ref_text': 't'})
        self.assertEqual(seeds, [0])

    def test_an_abrupt_take_is_spoken_again_with_the_next_seed(self):
        good = self.take(True, 0.2)
        out, seeds = self.speak([self.take(False), self.take(False), good], seed=20)
        self.assertEqual(seeds, [20, 21, 22])
        np.testing.assert_array_equal(out, good)

    def test_every_piece_of_a_long_line_is_spoken(self):
        text = ' '.join(['이것은 조금 긴 문장이라 여러 조각으로 나뉩니다.'] * 12)
        pieces = self.T.split_text(text)
        self.assertGreater(len(pieces), 1)
        out, seeds = self.speak([self.take(True)] * len(pieces), text=text)
        self.assertEqual(len(seeds), len(pieces))
        self.assertGreaterEqual(len(out), len(pieces) * self.SR)

    def test_the_first_take_is_kept_and_logged_when_none_ends_well(self):
        takes = [self.take(False, 0.1 * (k + 1)) for k in range(self.V.TAKES)]
        with self.assertLogs('peripato.tts.voxcpm2', 'WARNING'):
            out, seeds = self.speak(takes)
        self.assertEqual(len(seeds), 4)  # SPEC 7.3: four takes, the first one included
        np.testing.assert_array_equal(out, takes[0])


class MingCutRetry(unittest.TestCase):
    """Ming's decode loop can end without its stop head (out of room): the line then stops mid-sentence.
    The engine must notice and speak such a piece again in halves, and leave finished pieces alone."""

    @classmethod
    def setUpClass(cls):
        import importlib.util, types
        sys.path.insert(0, str(ROOT / 'server' / 'tts' / 'common'))
        fake = types.SimpleNamespace(manual_seed=lambda s: None, inference_mode=contextlib.nullcontext)
        with mock.patch.dict(sys.modules, {'torch': fake}):
            spec = importlib.util.spec_from_file_location('ming_server', ROOT / 'server' / 'tts' / 'ming' / 'server.py')
            cls.M = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.M)
        cls.fake_torch = fake
        import ttsbase
        cls.T = ttsbase

    def engine(self, room, split=lambda text: [text]):
        """A fake model that can finish a fragment of at most `room` characters; longer ones end without a stop.
        Like upstream, one synthesize() samples once per fragment that `split` cuts the text into."""
        said = []

        class Model:
            def sample(self, text):
                for _ in text[:room]:
                    yield None, False
                if len(text) <= room:
                    yield None, True

        class Wav(np.ndarray):
            def float(self): return self
            def cpu(self): return self
            def numpy(self): return np.asarray(self)

        class Tts:
            model = Model()
            def synthesize(self, text, **kw):
                said.append(text)
                n = sum(1 for f in split(text) for _ in self.model.sample(f))
                return np.ones(n, dtype=np.float32).view(Wav)

        e = self.M.MingEngine()
        e._m = Tts()
        e._watch_stops()
        return e, said

    def speak(self, e, text):
        with mock.patch.dict(sys.modules, {'torch': self.fake_torch}):
            return e.synthesize(text, {'id': 'vd-peri-calm'}, None, None, None)

    def test_a_finished_piece_is_spoken_once(self):
        e, said = self.engine(room=100)
        with self.assertNoLogs('peripato.tts.ming', 'WARNING'):
            self.speak(e, '짧은 문장입니다. 둘째 문장입니다.')
        self.assertEqual(said, ['짧은 문장입니다. 둘째 문장입니다.'])

    def test_a_cut_piece_is_spoken_again_in_halves_at_a_sentence_end(self):
        e, said = self.engine(room=20)
        text = '다만 RTX 3080 Ti에서 한 프레임 추적에 1초. 매핑에 1.44초가 걸렸습니다.'
        out = self.speak(e, text)
        self.assertEqual(said, [text, '다만 RTX 3080 Ti에서 한 프레임 추적에 1초.', '다만 RTX 3080 Ti에서', '한 프레임 추적에 1초.',
                                '매핑에 1.44초가 걸렸습니다.'])
        # every character of the line is in the audio: no piece was left cut
        # (the fake gives one sample per character plus one for the step that stops)
        self.assertEqual(int(out.sum()), sum(len(p) + 1 for p in said[2:]))

    def test_halve_prefers_sentence_then_comma_then_space(self):
        self.assertEqual(self.T.halve('하나입니다. 둘, 셋입니다.'), ['하나입니다.', '둘, 셋입니다.'])
        self.assertEqual(self.T.halve('하나와 둘, 셋과 넷'), ['하나와 둘,', '셋과 넷'])
        self.assertEqual(self.T.halve('하나 둘 셋 넷'), ['하나 둘', '셋 넷'])
        self.assertEqual(self.T.halve('하나'), ['하나'])
        self.assertEqual(self.T.halve('a b'), ['a', 'b'])

    def test_one_cut_fragment_among_several_is_noticed(self):
        e, said = self.engine(room=10, split=lambda t: t.split('|'))
        self.speak(e, '긴 조각은 끝을 맺지 못합니다|끝')
        self.assertGreater(len(said), 1)

    def test_gives_up_after_three_halvings_and_says_so(self):
        e, said = self.engine(room=0)
        with self.assertLogs('peripato.tts.ming', 'WARNING') as logs:
            out = self.speak(e, ' '.join(['가나'] * 16))
        self.assertEqual(len(said), 1 + 2 + 4 + 8)
        self.assertEqual(sum('still cut' in m for m in logs.output), 8)
        self.assertGreater(len(out), 0)

    def test_a_cut_piece_with_nowhere_to_cut_keeps_its_audio(self):
        e, said = self.engine(room=2)
        with self.assertLogs('peripato.tts.ming', 'WARNING') as logs:
            out = self.speak(e, '띄어쓰기없는긴낱말')
        self.assertEqual(said, ['띄어쓰기없는긴낱말'])
        self.assertIn('cannot be split', logs.output[0])
        self.assertEqual(len(out), 2)

    def test_every_attempt_uses_the_asked_seed_else_the_voice_seed_else_zero(self):
        e, _ = self.engine(room=5)
        voice = {'id': 'vd-peri-calm'}
        for asked, voice_seed, expected in ((7, 3, 7), (None, 3, 3), (None, None, 0)):
            seeds = []
            full = {'instructions': 'x'} if voice_seed is None else {'instructions': 'x', 'seed': voice_seed}
            self.fake_torch.manual_seed = seeds.append
            with mock.patch.object(e, '_full', return_value=full), \
                    mock.patch.dict(sys.modules, {'torch': self.fake_torch}):
                e.synthesize('하나 둘 셋 넷', voice, None, None, asked)
            self.assertEqual(seeds, [expected] * 3)


if __name__ == '__main__':
    unittest.main()
