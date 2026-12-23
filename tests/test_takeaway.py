"""The takeaway card (recall-aids 1절) dims the slide. It must not come before the finished picture has been seen
undimmed: not earlier than TAKEAWAY_CLEAR s after the page's last step cue (step > 0), still lasting to the page end.
The card keeps at least TAKEAWAY_MIN s; when that cuts the undimmed hold short, lint warns on the packaged page."""
import contextlib, io, json, pathlib, sys, tempfile, unittest
from unittest import mock

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'server'))
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))

import lesson as lessontool  # noqa: E402
from peripato import package as P  # noqa: E402

VOICES = {'peri': {'engine': 'supertonic', 'voice': 'F1'}, 'pato': {'engine': 'supertonic', 'voice': 'M1'}}
LAST = '가나 다라 마바 사아 자차 카타 파하'       # 14 syllables: 7 s


def half_second_a_syllable(text, v, cache, used=None):
    return np.zeros(int(len(text.replace(' ', '')) * 0.5 * P.SR), dtype=np.int16)


def lesson_dir(case, scripts):
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    d = pathlib.Path(tmp.name) / 'demo'
    (d / 'scenes').mkdir(parents=True)
    (d / 'outline.json').write_text(json.dumps({'type': 'theory', 'theme': 'sumi', 'title': 't'}), encoding='utf-8')
    for sid, sp in scripts.items():
        (d / 'scenes' / sid).mkdir()
        (d / 'scenes' / sid / 'script.json').write_text(json.dumps(sp, ensure_ascii=False), encoding='utf-8')
        (d / 'scenes' / sid / 'scene.html').write_text(
            '<section class="slide"><p data-in="1">a</p><p data-in="2">b</p></section>', encoding='utf-8')
    return d


def script(takeaway='한 줄.'):
    # peri '가나' 0.4-1.4 (cue 1), pato 1.72-3.72, peri LAST 4.04-11.04 with step 2 on '다라' (heard 0.2 s in)
    return {'takeaway': takeaway, 'lines': [
        {'who': 'peri', 'text': '가나', 'cue': 1}, {'who': 'pato', 'text': '다라마바'},
        {'who': 'peri', 'text': LAST, 'cue_at': {'word': '다라', 'step': 2}}]}


class TakeawayAfterTheFinishedPicture(unittest.TestCase):
    def package(self, scripts, heard_at):
        d = lesson_dir(self, scripts)
        say = lessontool.speakable(LAST, {})
        heard = {('peri', say): [{'w': ' 가나', 's': 0.0, 'e': heard_at}, {'w': ' 다라', 's': heard_at, 'e': heard_at + 0.3},
                                 {'w': ' 마바 사아 자차 카타 파하', 's': heard_at + 0.3, 'e': 7.0}]}
        with mock.patch.object(P, 'synth', half_second_a_syllable), \
                mock.patch.object(P.V, 'settings', lambda: {'voices': VOICES}), \
                mock.patch.object(P.align, 'words_for_lines', lambda lines, used=None: heard), \
                mock.patch('builtins.print'):
            return d, P.package(d, do_thumbs=False, check=False)

    def lint(self, d):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            lessontool.lint(d)
        return [x for x in out.getvalue().splitlines() if 'takeaway card' in x]

    def test_the_card_waits_for_the_last_step_to_be_seen(self):
        d, L = self.package({'s01': script()}, 0.2)
        sc = L['scenes'][0]
        self.assertEqual(sc['cues'][-1], {'t': 4.24, 'step': 2})
        self.assertEqual(sc['t1'], 11.04)
        # the old rule put it at the last line's start (4.04), before step 2 was even drawn
        self.assertEqual(sc['takeaway_t'], 7.74)
        self.assertEqual(self.lint(d), [])          # 3.3 s of card: enough

    def test_a_late_last_step_keeps_the_card_and_is_a_lint_warning(self):
        d, L = self.package({'s01': script()}, 1.5)
        sc = L['scenes'][0]
        self.assertEqual(sc['takeaway_t'], 8.04)     # the card keeps its 3 s; the picture gets 2.5 s, not 3.5
        self.assertEqual(self.lint(d), [
            'warn s01: the finished picture is seen only 2.5s before the takeaway card dims it (last step cue at '
            '5.1s into the page, card 3.0s, page ends at 10.6s; want 3.5s): move the last cue earlier or end the page '
            'with a short line'])

    def test_a_step_at_the_very_end_still_leaves_the_card_its_time(self):
        lines = [{'who': 'peri', 't0': 1.0, 't1': 9.0}]
        cues = [{'t': 1.0, 'step': 0}, {'t': 8.0, 'step': 3}]
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 1.0, 9.0, lines, cues)['takeaway_t'], 6.0)   # card 3 s

    def test_without_steps_the_old_rule_holds(self):
        lines = [{'who': 'peri', 't0': 10.0, 't1': 12.0}, {'who': 'pause', 't0': 12.3, 't1': 14.0}]
        only_start = [{'t': 5.0, 'step': 0}]
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 5.0, 14.0, lines, only_start)['takeaway_t'], 10.0)
        # a step cue long before the last line does not hold the card back
        early = only_start + [{'t': 6.0, 'step': 1}]
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 5.0, 14.0, lines, early)['takeaway_t'], 10.0)

    def test_a_thinking_pause_after_the_last_line_does_not_hold_the_card(self):
        lines = [{'who': 'peri', 't0': 10.0, 't1': 12.0}, {'who': 'pause', 't0': 12.3, 't1': 20.0}]
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 5.0, 20.0, lines, [{'t': 5.0, 'step': 0}])['takeaway_t'], 10.0)

    def test_only_step_cues_hold_the_card(self):
        lines = [{'who': 'peri', 't0': 5.5, 't1': 13.0}]
        # the page's start (step 0) is no picture to wait for: the card at the last line, 5.5 s
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 5.0, 14.0, lines, [{'t': 5.0, 'step': 0}])['takeaway_t'], 5.5)
        # a single step 1 at 7 s is the finished picture: the card from 7 + 3.5 s
        one = [{'t': 5.0, 'step': 0}, {'t': 7.0, 'step': 1}]
        self.assertEqual(P.page_extras({'takeaway': 'x'}, 5.0, 14.0, lines, one)['takeaway_t'], 10.5)

    def test_extras_only_uses_the_cues_already_packaged(self):
        d, L = self.package({'s01': script('옛 한 줄.')}, 0.2)
        f = d / 'build' / 'lesson.json'
        old = json.loads(f.read_text(encoding='utf-8'))
        old['scenes'][0]['takeaway_t'] = 4.04          # as the old rule left it
        f.write_text(json.dumps(old), encoding='utf-8')
        (d / 'scenes' / 's01' / 'script.json').write_text(json.dumps(script('새 한 줄.'), ensure_ascii=False),
                                                          encoding='utf-8')
        with mock.patch('builtins.print'):
            P.refresh_extras(d)
        sc = json.loads(f.read_text(encoding='utf-8'))['scenes'][0]
        self.assertEqual((sc['takeaway'], sc['takeaway_t']), ('새 한 줄.', 7.74))



def packaged(case, pages):
    """An episode folder with build/lesson.json made of pages (t0, t1, cues, lines, takeaway or None: no script.json,
    '' : a script.json without one) and their script.json."""
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    d = pathlib.Path(tmp.name)
    (d / 'build').mkdir()
    scenes = []
    for i, (t0, t1, cues, lines, tk) in enumerate(pages):
        sid = 's%02d' % (i + 1)
        (d / 'scenes' / sid).mkdir(parents=True)
        if tk is not None:
            (d / 'scenes' / sid / 'script.json').write_text(json.dumps({'takeaway': tk}), encoding='utf-8')
        sc = {'id': sid, 't0': t0, 't1': t1, 'cues': [{'t': t, 'step': k} for t, k in cues], 'lines': lines}
        if tk:
            sc.update(takeaway=tk, takeaway_t=lessontool.takeaway_start(t0, t1, lines, sc['cues']))
        scenes.append(sc)
    (d / 'build' / 'lesson.json').write_text(json.dumps({'scenes': scenes}), encoding='utf-8')
    return d


class TakeawayLint(unittest.TestCase):
    """lint warns on a page with a takeaway whose last step (step > 0) comes too late for the TAKEAWAY_CLEAR hold."""
    LINES = [{'who': 'peri', 't0': 0.5, 't1': 9.0}]

    def test_a_single_late_step_is_warned(self):
        d = packaged(self, [(0.0, 10.0, [(0.0, 0), (6.0, 1)], self.LINES, '한 줄.')])
        self.assertEqual(len(lessontool.takeaway_problems(d)), 1)

    def test_pages_without_steps_or_without_a_takeaway_are_not_warned(self):
        d = packaged(self, [(0.0, 10.0, [(0.0, 0)], self.LINES, '한 줄.'),           # the card at 0.5 s: no picture to wait for
                            (10.0, 20.0, [(10.0, 0), (16.0, 1)], self.LINES, ''),    # a late step but no takeaway
                            (20.0, 30.0, [(20.0, 0), (26.0, 1)], self.LINES, None)])  # no script.json at all
        self.assertEqual(lessontool.takeaway_problems(d), [])


if __name__ == '__main__':
    unittest.main()
