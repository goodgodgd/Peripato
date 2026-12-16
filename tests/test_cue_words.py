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
            return P.package(d, do_thumbs=False)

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

    def test_a_line_that_does_not_match_gives_no_time(self):
        self.assertIsNone(AL.time_at([{'w': ' 전혀 다른 말', 's': 0, 'e': 1}], self.SAY, 0))
        self.assertIsNone(AL.time_at([], self.SAY, 0))
        self.assertIsNone(AL.time_at(self.WORDS, self.SAY, None))

    def test_word_times_are_cached_beside_the_wav(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        wav = pathlib.Path(tmp.name) / 'ab12.wav'
        wav.write_bytes(b'')
        with mock.patch.object(AL, 'recognise', return_value=self.WORDS) as rec:
            used = set()
            self.assertEqual(AL.words_for_lines([('peri', self.SAY, wav), ('peri', self.SAY, wav)], used),
                             {('peri', self.SAY): self.WORDS})
            AL.words_for(wav, self.SAY)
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


if __name__ == '__main__':
    unittest.main()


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
            sections = page.read_text(encoding='utf-8').split('<section')[1:]
            seen.append((page.name, sections[n - 1].split('data-sid="')[1][:3]))
        with mock.patch.object(lessontool, 'chrome', chrome):
            lessontool.shots(d, ['s02'], quiet=True)
        self.assertEqual([sid for _, sid in seen], ['s02'])
        self.assertNotEqual(seen[0][0], 'deck.html')
        self.assertEqual(sorted(p.name for p in (d / 'build').glob('deck*.html')), ['deck.html'])   # own deck removed

    def test_sections_carry_their_scene_id(self):
        d = lesson_dir(self, {'s01': {'lines': []}}, scenes={'s01': '<section class="slide"><p>one</p></section>'})
        self.assertIn('<section data-sid="s01" class="slide">', lessontool.deck(d).read_text(encoding='utf-8'))
