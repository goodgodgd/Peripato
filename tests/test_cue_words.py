"""Moments inside a sentence (concept-viz 6.2, research/13 7.2 단어 시각): a line carries one or more cue_at, each
opens a step where its word is heard. Word times come from peripato.align (mocked here: no recogniser runs)."""
import contextlib, io, json, pathlib, sys, tempfile, unittest
from unittest import mock

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'server'))
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))

import lesson as lessontool  # noqa: E402
from peripato import align as AL, package as P  # noqa: E402

VOICES = {'peri': {'engine': 'supertonic', 'voice': 'F1'}, 'pato': {'engine': 'supertonic', 'voice': 'M1'}}


def two_seconds_a_line(text, v, cache, used=None):
    return np.zeros(2 * P.SR, dtype=np.int16)


def lesson_dir(case, scripts, glossary=None, scenes=None):
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    d = pathlib.Path(tmp.name) / 'demo'
    (d / 'scenes').mkdir(parents=True)
    (d / 'outline.json').write_text(json.dumps({'type': 'theory', 'theme': 'sumi', 'title': 't'}), encoding='utf-8')
    (d / 'glossary.json').write_text(json.dumps(glossary or {}), encoding='utf-8')
    for sid, sp in scripts.items():
        (d / 'scenes' / sid).mkdir()
        (d / 'scenes' / sid / 'script.json').write_text(json.dumps(sp, ensure_ascii=False), encoding='utf-8')
        if scenes and sid in scenes:
            (d / 'scenes' / sid / 'scene.html').write_text(scenes[sid], encoding='utf-8')
    return d


class CueAtList(unittest.TestCase):
    def package(self, scripts, words=None):
        d = lesson_dir(self, scripts)
        with mock.patch.object(P, 'synth', two_seconds_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch.object(P.align, 'words_for_lines', lambda lines, used=None: words or {}), \
                mock.patch('builtins.print'):
            return P.package(d, do_thumbs=False, check=False)

    def test_several_moments_in_one_line_by_character_share(self):
        L = self.package({'s01': {'lines': [{'who': 'peri', 'text': '가나 다라 가나 마바', 'cue': 1,
                                             'cue_at': [{'word': '다라', 'step': 2}, {'word': '가나', 'step': 3}]}]}})
        t0 = L['scenes'][0]['lines'][0]['t0']
        # '다라' at character 3 of 11, the second '가나' (searched after '다라') at 6, in a two-second line
        self.assertEqual(L['scenes'][0]['cues'], [{'t': 0.4, 'step': 0}, {'t': t0, 'step': 1},
                                                  {'t': round(t0 + 2 * 3 / 11, 3), 'step': 2},
                                                  {'t': round(t0 + 2 * 6 / 11, 3), 'step': 3}])

    def test_heard_word_times_win_over_the_character_share(self):
        say = '가나 다라 마바'
        heard = {('peri', say): [{'w': ' 가나', 's': 0.1, 'e': 0.4}, {'w': ' 다라', 's': 1.5, 'e': 1.7},
                                 {'w': ' 마바', 's': 1.7, 'e': 1.9}]}
        L = self.package({'s01': {'lines': [{'who': 'peri', 'text': say, 'cue_at': {'word': '다라', 'step': 1}}]}},
                         heard)
        self.assertEqual(L['scenes'][0]['cues'][1], {'t': round(0.4 + 1.5, 3), 'step': 1})

    def test_heard_words_that_do_not_match_fall_back_and_say_so(self):
        say = '가나 다라 마바'
        heard = {('peri', say): [{'w': ' 전혀 다른 말', 's': 0.1, 'e': 1.9}]}
        d = lesson_dir(self, {'s01': {'lines': [{'who': 'peri', 'text': say, 'cue_at': {'word': '다라', 'step': 1}}]}})
        out = io.StringIO()
        with mock.patch.object(P, 'synth', two_seconds_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch.object(P.align, 'words_for_lines', lambda lines, used=None: heard), \
                contextlib.redirect_stdout(out):
            L = P.package(d, do_thumbs=False, check=False)
        self.assertEqual(L['scenes'][0]['cues'][1], {'t': round(0.4 + 2 * 3 / 8, 3), 'step': 1})
        self.assertIn("s01: cue_at word '다라': the heard words do not match the line well enough", out.getvalue())
        heard = {('peri', say): [{'w': ' 가나', 's': 0.1, 'e': 0.4}, {'w': ' 다라', 's': 1.5, 'e': 1.7},
                                 {'w': ' 마바', 's': 1.7, 'e': 1.9}]}
        out = io.StringIO()
        with mock.patch.object(P, 'synth', two_seconds_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch.object(P.align, 'words_for_lines', lambda lines, used=None: heard), \
                contextlib.redirect_stdout(out):
            P.package(d, do_thumbs=False, check=False)
        self.assertNotIn('do not match', out.getvalue())          # matched words: no notice
        out = io.StringIO()
        with mock.patch.object(P, 'synth', two_seconds_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch.object(P.align, 'words_for_lines', lambda lines, used=None: {('peri', say): []}), \
                contextlib.redirect_stdout(out):
            P.package(d, do_thumbs=False, check=False)
        self.assertIn('do not match', out.getvalue())             # nothing heard in the line: said too

    def test_only_spoken_lines_with_moments_are_aligned(self):
        seen = []
        d = lesson_dir(self, {'s01': {'lines': [{'who': 'peri', 'text': '가나', 'cue': 1},
                                                {'who': 'pause', 'text': '', 'sec': 1},
                                                {'who': 'pato', 'text': '다라 마바', 'cue_at': {'word': '마바', 'step': 2}}]}})
        with mock.patch.object(P, 'synth', two_seconds_a_line), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch.object(P.align, 'words_for_lines', lambda lines, used=None: seen.extend(lines) or {}), \
                mock.patch('builtins.print'):
            P.package(d, do_thumbs=False, check=False)
        self.assertEqual([(who, say) for who, say, _ in seen], [('pato', '다라 마바')])
        self.assertEqual(seen[0][2].name, P.wav_name('다라 마바', VOICES['pato']))

    def test_cache_names_stay_the_same(self):
        # every cached line is found by this name: a change re-synthesises every lecture
        self.assertEqual(P.wav_name('가나', VOICES['peri']), '%s.wav' % __import__('hashlib').sha1(
            b'["supertonic", "F1", null, "\\uac00\\ub098"]').hexdigest()[:16])


class TimeAt(unittest.TestCase):
    WORDS = [{'w': ' 같은', 's': 5.82, 'e': 6.12}, {'w': ' 2016년,', 's': 6.12, 'e': 6.98},
             {'w': ' 디에스오는', 's': 7.3, 'e': 7.82}, {'w': ' 점을', 's': 7.82, 'e': 8.14}]
    SAY = '같은 이천십육년, 디에스오는 점을'

    def test_a_word_heard_as_written_starts_at_its_word(self):
        self.assertEqual(AL.time_at(self.WORDS, self.SAY, self.SAY.find('디에스오')), 7.3)
        self.assertEqual(AL.time_at(self.WORDS, self.SAY, self.SAY.find('점을')), 7.82)

    def test_a_word_heard_differently_falls_between_its_neighbours(self):
        # '이천십육년' was recognised as '2016년': placed between '같은' (ends 6.12) and '년' (inside the 2016년 word)
        t = AL.time_at(self.WORDS, self.SAY, self.SAY.find('십육'))
        self.assertTrue(5.9 < t < 6.98, t)

    def test_the_recogniser_is_let_go_after_a_packaging_run(self):
        seen = []
        with tempfile.TemporaryDirectory() as tmp:
            wav = pathlib.Path(tmp) / 'a.wav'
            wav.write_bytes(b'')

            def fake(w, say):
                AL._model = 'loaded'
                seen.append(say)
                return [{'w': ' 가나', 's': 0, 'e': 1}]
            with mock.patch.object(AL, 'words_for', fake):
                got = AL.words_for_lines([('peri', '가나', wav)])
            self.assertEqual(got, {('peri', '가나'): [{'w': ' 가나', 's': 0, 'e': 1}]})
            self.assertIsNone(AL._model)

            def boom(w, say):
                AL._model = 'loaded'
                raise RuntimeError('out of memory')
            with mock.patch.object(AL, 'words_for', boom), self.assertRaises(RuntimeError):
                AL.words_for_lines([('peri', '가나', wav)])
            self.assertIsNone(AL._model)

    def test_the_recogniser_stays_on_the_cpu_unless_asked(self):
        gpus = mock.Mock(stdout='9000\n10000\n')
        with mock.patch.dict('os.environ', {}, clear=False), mock.patch('subprocess.run', return_value=gpus) as run:
            __import__('os').environ.pop('PERIPATO_ALIGN_DEVICE', None)
            self.assertEqual(AL.device(), 'cpu')
            run.assert_not_called()
            for asked, got in (('cuda:0', 'cuda:0'), ('auto', 'cuda:1'), ('cpu', 'cpu')):
                __import__('os').environ['PERIPATO_ALIGN_DEVICE'] = asked
                self.assertEqual(AL.device(), got, asked)
        with mock.patch.dict('os.environ', {'PERIPATO_ALIGN_DEVICE': 'auto'}), \
                mock.patch('subprocess.run', return_value=mock.Mock(stdout='2999\n3000\n')):
            self.assertEqual(AL.device(), 'cuda:1')         # 3 GB free is enough
        with mock.patch.dict('os.environ', {'PERIPATO_ALIGN_DEVICE': 'auto'}), \
                mock.patch('subprocess.run', return_value=mock.Mock(stdout='2000\n2999\n')):
            self.assertEqual(AL.device(), 'cpu')

    def test_a_line_that_does_not_match_gives_no_time(self):
        self.assertIsNone(AL.time_at([{'w': ' 전혀 다른 말', 's': 0, 'e': 1}], self.SAY, 0))
        self.assertIsNone(AL.time_at([], self.SAY, 0))
        self.assertIsNone(AL.time_at(self.WORDS, self.SAY, None))
        self.assertIsNone(AL.time_at(self.WORDS, self.SAY, self.SAY.find('없는 말')))     # str.find's -1

    # '셋넷' is heard as digits: matched runs '가나' (0-1 s) and '다라' (2-3 s), the digit words in between
    GAP = [{'w': ' 가나', 's': 0.0, 'e': 1.0}, {'w': ' 3', 's': 1.2, 'e': 1.5}, {'w': ' 4', 's': 1.5, 'e': 2.0},
           {'w': ' 다라', 's': 2.0, 'e': 3.0}]

    def test_letters_between_matched_runs_are_spread_on_the_script(self):
        say = '가나 셋넷 다라'
        # last matched letter '나' is heard at 0.5 s (half way through its word), the next run starts at 2.0 s;
        # '셋' and '넷' are letters 1 and 2 of the 3 steps between them
        self.assertAlmostEqual(AL.time_at(self.GAP, say, say.find('셋')), 1.0)
        self.assertAlmostEqual(AL.time_at(self.GAP, say, say.find('넷')), 1.5)
        self.assertEqual(AL.time_at(self.GAP, say, say.find('다라')), 2.0)       # first letter of a matched run
        self.assertEqual(AL.time_at(self.GAP, say, say.find('라')), 2.5)        # inside a word: its share

    def test_letters_before_the_first_or_after_the_last_match(self):
        words = [{'w': ' 가나', 's': 0.0, 'e': 1.0}, {'w': ' 다라', 's': 2.0, 'e': 3.0}]
        say = '가나 다라 셋'
        self.assertEqual(AL.time_at(words, say, say.find('셋')), 2.5)    # the last heard letter
        say = '셋 가나 다라'
        self.assertEqual(AL.time_at(words, say, 0), 0.0)                 # the first heard letter
        say = '가나 다라.'
        self.assertEqual(AL.time_at(words, say, len(say) - 1), 2.5)       # past the last letter: the last letter
        heard_more = words + [{'w': ' 마바', 's': 3.0, 'e': 4.0}]         # heard after the last match: not used
        self.assertEqual(AL.time_at(heard_more, '가나 다라 셋', 6), 2.5)

    def test_a_first_word_heard_differently_opens_where_it_is_said(self):
        # the line starts with '이천십육년' heard as '2016년': the first matched letter is '년', inside that word,
        # so the cue used to open 0.8 s late. The line start (first heard letter) is the neighbour before it.
        words = [{'w': ' 2016년에', 's': 0.0, 'e': 1.2}, {'w': ' 디에스오가', 's': 1.3, 'e': 1.9},
                 {'w': ' 나왔다', 's': 1.9, 'e': 2.4}]
        say = '이천십육년에 디에스오가 나왔다'
        self.assertEqual(AL.time_at(words, say, 0), 0.0)
        self.assertAlmostEqual(AL.time_at(words, say, say.find('십육')), 0.4)       # 2 of the 4 unmatched letters
        self.assertEqual(AL.time_at(words, say, say.find('디에스오')), 1.3)        # matched words stay where heard
        # one letter heard differently at the start ('셋' as '3'), and a line whose first word starts after 0 s
        one = [{'w': ' 3', 's': 0.0, 'e': 0.3}, {'w': ' 가나', 's': 0.4, 'e': 1.0}]
        self.assertEqual(AL.time_at(one, '셋 가나', 0), 0.0)
        two = [{'w': ' 34', 's': 0.2, 'e': 0.5}, {'w': ' 가나', 's': 0.6, 'e': 1.2}, {'w': ' 다라', 's': 1.2, 'e': 1.8}]
        self.assertAlmostEqual(AL.time_at(two, '셋넷 가나 다라', 0), 0.2)
        self.assertAlmostEqual(AL.time_at(two, '셋넷 가나 다라', 1), 0.4)          # half way from 0.2 to 0.6
        late = [{'w': ' 음,', 's': 0.0, 'e': 0.3}] + [dict(w, s=w['s'] + 0.5, e=w['e'] + 0.5) for w in words]
        self.assertLess(AL.time_at(late, '음, ' + say, 3), 0.5 + 0.2)             # after a matched word too

    def test_the_match_threshold(self):
        words = [{'w': ' 가나다', 's': 0.0, 'e': 3.0}]
        self.assertEqual(AL.time_at(words, '가나다라마', 1), 1.0)         # 3 of 5 letters = MIN_MATCH: used
        self.assertIsNone(AL.time_at(words, '가나다라마바', 1))           # 3 of 6: not
        self.assertIsNone(AL.time_at(words, '...', 0))                     # nothing to match in the script
        self.assertEqual(AL.match('가나다라', [{'w': ' 가나'}, {'w': '다'}]), 0.75)
        self.assertEqual(AL.match('가나', []), 0.0)
        self.assertEqual(AL.match('...', [{'w': '가'}]), 0.0)

    def test_the_script_as_prompt_only_when_the_plain_pass_is_poor(self):
        class W:
            def __init__(self, w, s, e):
                self.word, self.start, self.end = w, s, e

        class Seg:
            def __init__(self, words):
                self.words = words

        class Model:
            def __init__(self, passes):
                self.passes, self.prompts = passes, []

            def transcribe(self, pcm, initial_prompt=None, **kw):
                self.prompts.append(initial_prompt)
                return [Seg(self.passes[len(self.prompts) - 1])], None

        good, poor = [W(' 가나', 0, 1), W(' 다라', 1, 2)], [W(' 다라', 1, 2)]
        for passes, prompts, want in [([good], [None], ' 가나'), ([poor, good], [None, '가나 다라'], ' 가나'),
                                      ([good[:1] + [W(' 다', 1, 2)], poor], [None, '가나 다라'], ' 가나'),
                                      # as good as the first pass: the first stays
                                      ([good[:1] + [W(' 다', 1, 2)], [W(' 가', 0, 1), W(' 나다', 1, 2)]],
                                       [None, '가나 다라'], ' 가나')]:
            m = Model(passes)
            with self.subTest(prompts=prompts), mock.patch.object(AL, 'load', return_value=m), \
                    mock.patch.object(AL, 'pcm16k', return_value=None):
                got = AL.recognise('x.wav', '가나 다라')
                self.assertEqual(m.prompts, prompts)
                self.assertEqual(got[0]['w'], want)
        m = Model([[W(' 가나다라마바사아자', 0, 1)]])                   # 9 of 10 letters: good enough, one pass
        with mock.patch.object(AL, 'load', return_value=m), mock.patch.object(AL, 'pcm16k', return_value=None):
            AL.recognise('x.wav', '가나다라마바사아자차')
        self.assertEqual(m.prompts, [None])

    def test_word_times_are_cached_beside_the_wav(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        wav = pathlib.Path(tmp.name) / 'ab12.wav'
        wav.write_bytes(b'')
        with mock.patch.object(AL, 'recognise', return_value=self.WORDS) as rec:
            self.assertEqual(AL.words_for(wav, self.SAY), self.WORDS)       # recognised, then written
            used = set()
            self.assertEqual(AL.words_for_lines([('peri', self.SAY, wav), ('peri', self.SAY, wav)], used),
                             {('peri', self.SAY): self.WORDS})
            self.assertEqual(AL.words_for(wav, self.SAY), self.WORDS)       # from the cache file
        self.assertEqual(rec.call_count, 1)
        self.assertEqual(used, {'ab12.words.json'})
        with mock.patch.object(AL, 'recognise', return_value=None):     # another text: not the cached one
            self.assertIsNone(AL.words_for(wav, '다른 말'))

    def test_no_recogniser_means_no_word_times(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        wav = pathlib.Path(tmp.name) / 'cd34.wav'
        wav.write_bytes(b'')
        with mock.patch.object(AL, 'load', return_value=None):
            self.assertEqual(AL.words_for_lines([('peri', self.SAY, wav)]), {})
        self.assertFalse(wav.with_name('cd34.words.json').exists())


class LintMoments(unittest.TestCase):
    def lint(self, script, scene, glossary=None):
        d = lesson_dir(self, {'s01': script}, glossary, {'s01': scene})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            lessontool.lint(d)
        return out.getvalue().splitlines()[2:]

    SCENE = '<section class="slide"><p data-in="1">a</p><p data-in="2">b</p><p data-in="3">c</p></section>'

    def test_a_list_of_moments_is_clean(self):
        script = {'lines': [{'who': 'peri', 'text': '가나 다라 마바', 'cue': 1,
                             'cue_at': [{'word': '다라', 'step': 2}, {'word': '마바', 'step': 3}]}]}
        self.assertEqual(self.lint(script, self.SCENE), ['LINT CLEAN'])

    def test_moments_must_go_up_and_be_spoken_in_order(self):
        script = {'lines': [{'who': 'peri', 'text': '가나 다라 마바', 'cue': 2,
                             'cue_at': [{'word': '마바', 'step': 3}, {'word': '다라', 'step': 1}]}]}
        self.assertEqual(self.lint(script, self.SCENE), [
            's01 line 0: cue_at step 1 is not after step 3 (steps go up through the line)',
            "s01 line 0: cue_at word '다라' is not in the spoken line (glossary readings applied, after the cue_at "
            "before it); its cue would fall at the line start"])

    def test_a_cue_that_goes_back_is_reported(self):
        script = {'lines': [{'who': 'peri', 'text': '가나', 'cue': 2}, {'who': 'peri', 'text': '다라', 'cue': 1},
                            {'who': 'peri', 'text': '마바', 'cue': 3}]}
        self.assertEqual(self.lint(script, self.SCENE), ['s01 line 1: cue 1 goes back from step 2 (steps go up line by line)'])

    def test_late_delays_and_unprefixed_ids(self):
        scene = ('<section class="slide"><svg data-play="1"><clipPath id="cp"></clipPath><clipPath id="s01-ok"></clipPath>'
                 '<circle class="mv-in" style="--d:4.6s"/><circle class="mv-in" style="--d:0.3s;--dur:5s"/></svg></section>')
        out = self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}, scene)
        self.assertEqual(out[0], "s01: id 'cp' must start with 's01-'")
        self.assertIn('warn s01: --d over 3s (4.6s): put that moment on its word with cue_at', out)


    def test_line_and_moment_steps_at_the_edges(self):
        same = {'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}, {'who': 'peri', 'text': '다라', 'cue': 1}]}
        self.assertEqual(self.lint(same, '<section class="slide"><p data-in="1">a</p></section>'),
                         ['LINT CLEAN'])
        at_cue = {'lines': [{'who': 'peri', 'text': '가나 다라', 'cue': 2, 'cue_at': {'word': '다라', 'step': 2}}]}
        self.assertIn('s01 line 0: cue_at step 2 is not after step 2 (steps go up through the line)', self.lint(at_cue, self.SCENE))
        first = {'lines': [{'who': 'peri', 'text': '가나 다라', 'cue': 1, 'cue_at': {'word': '가나', 'step': 2}}]}
        self.assertNotIn('is not in the spoken line', ' '.join(self.lint(first, self.SCENE)))

    def test_a_word_said_twice_is_found_after_the_moment_before_it(self):
        self.assertEqual(lessontool.cue_chars('가나 가나 다라 마바', [{'word': '가나'}, {'word': '가나'}], {}), [0, 3])
        self.assertEqual(lessontool.cue_chars('가나 다라', [{'word': '가나'}, {'word': '가나'}], {}), [0, None])

    def test_nth_picks_the_appearance_of_a_word_said_again(self):
        say = '점 하나 그리고 점 둘 그리고 점 셋'
        self.assertEqual(lessontool.cue_chars(say, [{'word': '점', 'nth': 2}], {}), [say.find('점 둘')])
        self.assertEqual(lessontool.cue_chars(say, [{'word': '점', 'nth': 3}], {}), [say.find('점 셋')])
        # counted from the moment before it
        self.assertEqual(lessontool.cue_chars(say, [{'word': '하나'}, {'word': '점', 'nth': 2}], {}),
                         [say.find('하나'), say.find('점 셋')])
        for bad in (4, 0, -1, '2', True, 1.5):
            self.assertEqual(lessontool.cue_chars(say, [{'word': '점', 'nth': bad}], {}), [None], bad)

    def test_nth_and_unknown_keys_in_lint(self):
        ok = {'lines': [{'who': 'peri', 'text': '가나 다라 가나', 'cue': 1, 'cue_at': {'word': '가나', 'nth': 2, 'step': 2}}]}
        self.assertEqual(self.lint(ok, '<section class="slide"><p data-in="1">a</p><p data-in="2">b</p></section>'),
                         ['LINT CLEAN'])
        far = {'lines': [{'who': 'peri', 'text': '가나 다라 가나', 'cue': 1, 'cue_at': {'word': '가나', 'nth': 3, 'step': 2}}]}
        self.assertIn("s01 line 0: cue_at word '가나' is not in the spoken line (glossary readings applied, nth 3); "
                      "its cue would fall at the line start", self.lint(far, self.SCENE))
        typo = {'lines': [{'who': 'peri', 'text': '가나 다라', 'cue': 1, 'cue_at': {'word': '다라', 'n': 2, 'step': 2}}]}
        self.assertIn("s01 line 0: cue_at has unknown keys ['n'] (word, step, nth)", self.lint(typo, self.SCENE))

    def test_a_cue_at_without_a_step_names_its_scene_line_and_keys(self):
        for bad, why in (({'word': '다라', 'stpe': 2}, "has no step (keys: ['stpe', 'word'])"),
                         ({'word': '다라', 'step': 'two'}, "step 'two' is not a step number"),
                         ('다라', "is not an object {word, step}"), ({}, "has no step (keys: [])")):
            script = {'lines': [{'who': 'peri', 'text': '가나'}, {'who': 'peri', 'text': '가나 다라', 'cue': 1,
                                                                  'cue_at': [{'word': '다라', 'step': 2}, bad]}]}
            out = self.lint(script, self.SCENE)       # no KeyError: the problem is listed and lint goes on
            self.assertIn('s01 line 1: cue_at %s' % why, ' '.join(out), out)
            d = lesson_dir(self, {'s01': script})
            with mock.patch.object(P, 'synth', two_seconds_a_line), \
                    mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                    mock.patch('builtins.print'), self.assertRaises(P.ScriptError) as e:
                P.package(d, do_thumbs=False, check=False)
            self.assertIn('s01 line 1: cue_at %s' % why, str(e.exception))

    def test_a_staggered_entrance_is_not_a_late_moment(self):
        # dots coming in one after another 0.3 s apart: the last ones pass 3 s but no sentence moment is guessed
        dots = ''.join('<circle class="mv-in" style="--d:%gs;--dur:.3s"/>' % (0.3 * k) for k in range(1, 14))
        scene = '<section class="slide"><svg data-play="1">%s</svg></section>' % dots
        self.assertNotIn('--d over', ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}, scene)))
        # a lone late moment in the same step, and a chain that breaks before it, are still caught
        late = scene.replace('</svg>', '<text class="mv-in" style="--d:5.5s">x</text></svg>')
        self.assertIn('warn s01: --d over 3s (5.5s)', ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}, late)))
        # three in a row is a stagger already, and so is one that starts at 3 s exactly, 0.6 s apart
        for vals in ((2.8, 3.2, 3.6), (3.0, 3.6, 4.2)):
            three = scene.replace(dots, ''.join('<i class="mv-in" style="--d:%gs"></i>' % v for v in vals))
            self.assertNotIn('--d over', ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}, three)), vals)
        # an element after a closed step belongs to the step around it, not to the one closed before it
        after = ('<section class="slide"><div data-in="1">%s</div><p class="mv-in" style="--d:3.6s">y</p></section>' % dots)
        self.assertIn('warn s01: --d over 3s (3.6s)',
                      ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}, after)))
        # a delay in the scene's own <style> counts; text that only shows CSS does not
        styled = ('<section class="slide"><div><style>[data-sid=s01] .x{--d:4.2s}</style></div><p data-in="1">'
                  '<code>--d:9s</code></p></section>')
        out = ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}, styled))
        self.assertIn('warn s01: --d over 3s (4.2s)', out)
        self.assertNotIn('9s', out)
        # a stagger that starts late is a late moment, all of it
        lateall = scene.replace('</svg>', ''.join('<i class="mv-in" data-in="2" style="--d:%gs"></i>' % v
                                                  for v in (3.5, 3.8, 4.1, 4.4)) + '</svg>')
        self.assertIn('warn s01: --d over 3s (3.5s, 3.8s, 4.1s, 4.4s)',
                      ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}, {'who': 'peri', 'text': '다라', 'cue': 2}]}, lateall)))
        # a stagger in another step does not carry a late moment of this step
        two = ('<section class="slide"><div data-in="1">%s</div><div data-in="2"><p class="mv-in" style="--d:3.6s">y</p>'
               '</div></section>' % dots)
        out = ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}, {'who': 'peri', 'text': '다라', 'cue': 2}]}, two))
        self.assertIn('warn s01: --d over 3s (3.6s)', out)

    def test_a_label_among_a_stagger_is_still_a_late_moment(self):
        # R8a: a chain of dots 0.3 s apart (0.3 .. 3.9 s) does not carry a lone label whose seconds fall among its
        # values (3.5 s) or in its 0.6 s tail (4.4 s): those are timed by guess, element by element
        dots = ''.join('<circle class="mv-in" style="--d:%gs"/>' % (0.3 * k) for k in range(1, 14))
        lines = {'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}
        among = ('<section class="slide"><svg data-play="1">%s<text class="mv-in" style="--d:3.5s">x</text>'
                 '<text class="mv-in" style="--d:4.4s">y</text></svg></section>' % dots)
        self.assertIn('warn s01: --d over 3s (3.5s, 4.4s)', ' '.join(self.lint(lines, among)))
        self.assertEqual(lessontool.late_delays(among), [3.5, 4.4])
        # dots wrapped one by one in <g transform> are still one chain of their kind
        wrapped = ('<section class="slide"><svg data-play="1">%s</svg></section>'
                   % ''.join('<g transform="translate(%d 0)"><ellipse class="mv-in" style="--d:%gs"/></g>' % (k, 0.3 * k)
                             for k in range(1, 14)))
        self.assertEqual(lessontool.late_delays(wrapped), [])
        # arrows and their labels coming in by turns (0.4 s apart, 0.8 s within each kind) are a stagger
        turns = ''.join('<path class="mv-draw" style="--d:%gs"/><text class="mv-in" style="--d:%gs">t</text>'
                        % (0.8 * k, 0.8 * k + 0.4) for k in range(7))
        self.assertEqual(lessontool.late_delays('<svg data-play="1">%s</svg>' % turns), [])

    def test_a_three_second_delay_is_not_late(self):
        scene = ('<section class="slide"><svg data-play="1"><circle class="mv-in" style="--d:3s"/></svg></section>')
        self.assertNotIn('--d over 3s', ' '.join(self.lint({'lines': [{'who': 'peri', 'text': '가나', 'cue': 1}]}, scene)))


class OwnDecks(unittest.TestCase):
    """B13: shots/check/thumbnails shoot pages by number; each run uses its own deck file, built from one page list."""

    def test_shots_pages_come_from_its_own_deck_even_if_the_shared_one_changes(self):
        d = lesson_dir(self, {'s01': {'lines': []}, 's02': {'lines': []}},
                       scenes={'s01': '<section class="slide"><p>one</p></section>',
                               's02': '<section class="slide"><p>two</p></section>'})
        seen = []

        def chrome(*args, timeout=90):
            url = args[-1]
            page = pathlib.Path(url.split('?')[0][len('file://'):])
            n = int(url.rsplit('#', 1)[1])
            # another run rebuilds build/deck.html meanwhile with a new first scene
            (d / 'scenes' / 's00').mkdir(exist_ok=True)
            (d / 'scenes' / 's00' / 'scene.html').write_text('<section class="slide"><p>zero</p></section>')
            lessontool.deck(d)
            pages = page.read_text(encoding='utf-8').split('<script type="text/x-scene"')[1:]   # page n = n-th scene
            seen.append((page.name, pages[n - 1].split('data-sid="')[1][:3]))
        with mock.patch.object(lessontool, 'chrome', chrome):
            lessontool.shots(d, ['s02'], quiet=True)
        self.assertEqual([sid for _, sid in seen], ['s02'])
        self.assertNotEqual(seen[0][0], 'deck.html')
        self.assertEqual(sorted(p.name for p in (d / 'build').glob('deck*.html')), ['deck.html'])   # own deck removed

    def test_sections_carry_their_scene_id(self):
        # the page puts each scene in place with design/themes/shell/steps.js, which adds data-sid (like the player)
        d = lesson_dir(self, {'s01': {'lines': []}}, scenes={'s01': '<section class="slide"><p>one</p></section>'})
        src = lessontool.deck(d).read_text(encoding='utf-8')
        self.assertIn('<script type="text/x-scene" data-sid="s01"><section class="slide">', src)
        self.assertIn('PeripatoScene.prep(', src)


class ExitKeepsEntrance(unittest.TestCase):
    """data-exit=drop must not replace the transition of an entrance kind on the same element (xreview #1): its
    transition rule is scoped to .off, the state it animates into."""

    def test_drop_transition_only_on_off(self):
        import re
        css = (ROOT / 'player' / 'app.css').read_text()
        rules = re.findall(r'([^{}]*\[data-exit=drop\][^{}]*)\{([^}]*)\}', css)
        self.assertTrue(rules)
        for sel, body in rules:
            if 'transition' in body:
                for part in re.split(r',(?![^()]*\))', sel):     # top-level commas only (:is(#stage,.rstage))
                    self.assertIn('.off', part, part)


if __name__ == '__main__':
    unittest.main()
