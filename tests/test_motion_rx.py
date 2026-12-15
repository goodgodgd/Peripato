"""Motion prescriptions (concept-viz 6절): the outline names them, lint holds concept scenes to them.

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
Every test works in a temporary folder; nothing reads atelier/ or data/.
"""
import contextlib, io, json, pathlib, re, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))

import lesson as L  # noqa: E402

SKILL = ROOT / '.claude' / 'skills' / 'concept-viz' / 'SKILL.md'
RECIPES = ROOT / '.claude' / 'skills' / 'concept-viz' / 'references' / 'motion-rx.md'
STILL = '<section class="slide"><h2>제목</h2><p data-in="1">a</p><p data-in="2">b</p></section>'
MOVING = ('<section class="slide"><h2>제목</h2><p data-in="1">a</p>'
          '<svg data-play="2"><path class="fl mv-draw" pathLength="1" d="M0 0 H9"/></svg></section>')


class Catalogue(unittest.TestCase):
    def test_skill_table_lists_exactly_the_lint_ids(self):
        text = SKILL.read_text(encoding='utf-8')
        sec = text[text.index('### 6.3'):text.index('### 6.4')]
        rows = set(re.findall(r'^\| `([a-z-]+)` \|', sec, re.M))
        self.assertEqual(rows, set(L.RX))
        for later in L.RX_LATER:
            self.assertIn('`%s`' % later, sec)

    def test_every_recipe_moves_the_way_lint_wants(self):
        text = RECIPES.read_text(encoding='utf-8')
        blocks = dict(re.findall(r'^### ([a-z-]+)\n.*?```html\n(.*?)```', text, re.M | re.S))
        self.assertEqual(set(blocks), set(L.RX), 'one recipe per prescription')
        for rx, frag in blocks.items():
            with self.subTest(rx=rx):
                frag = frag.replace('s04-', 's01-')
                mo = [rx] if rx != 'focus-shift' else [rx, 'scan-cursor']
                if rx == 'focus-shift':
                    frag += '<i data-play="1" class="mv-lit"></i>'
                probs, moves = L.motion_problems('s01', {'pattern': 'C2', 'motion': mo}, frag)
                self.assertEqual(probs, [])
                self.assertTrue(moves)


class MotionRules(unittest.TestCase):
    def episode(self, scenes, lecture='2026.12.20_new', packaged=False):
        """A lecture folder in a temp dir: scenes = {sid: (outline scene fields, scene.html)}."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name) / lecture / 'episodes' / '01'
        d.mkdir(parents=True)
        out = []
        for sid, (fields, html) in scenes.items():
            (d / 'scenes' / sid).mkdir(parents=True)
            (d / 'scenes' / sid / 'scene.html').write_text(html, encoding='utf-8')
            steps = [k for k in L.steps_of(html) if k]
            lines = [{'who': 'peri', 'text': '문장.', 'cue': k} for k in steps] or [{'who': 'peri', 'text': '문장.'}]
            (d / 'scenes' / sid / 'script.json').write_text(json.dumps({'lines': lines}), encoding='utf-8')
            out.append(dict({'id': sid}, **fields))
        (d / 'outline.json').write_text(json.dumps({'type': 'theory', 'scenes': out}, ensure_ascii=False),
                                        encoding='utf-8')
        if packaged:
            (d / 'build').mkdir()
            (d / 'build' / 'lesson.json').write_text('{}', encoding='utf-8')
        return d

    def lint(self, d):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            L.lint(d)
        return buf.getvalue().splitlines()[2:]

    def test_a_still_concept_scene_fails(self):
        d = self.episode({'s01': ({'pattern': 'F1 흐름선', 'motion': 'static: 그림이 단순하다'}, STILL)})
        out = self.lint(d)
        self.assertEqual(out[0], 'motion on 0/1 concept scenes (concept-viz 6절)')
        self.assertEqual(out[1:], ['s01: F1 is a concept scene; give it a motion prescription other than focus-shift '
                                   '(concept-viz 6절)'])

    def test_a_prescription_without_motion_in_the_scene_fails(self):
        d = self.episode({'s01': ({'pattern': 'F1', 'motion': 'data-move'}, STILL)})
        self.assertIn('s01: motion data-move but scene.html has no motion (an mv-* part or @keyframes inside a '
                      '[data-play] element)', self.lint(d))

    def test_a_moving_concept_scene_and_exempt_scenes_pass(self):
        d = self.episode({'s00': ({'pattern': 'N1 표지'}, STILL),
                          's01': ({'pattern': 'F1', 'motion': ['growing-pipeline', 'focus-shift']},
                                  MOVING.replace('<p data-in="1">', '<p data-in="1" data-hl="1,2">')),
                          's02': ({'pattern': 'K1 코드'}, STILL),
                          's03': ({'pattern': 'N3', 'motion': 'process'}, MOVING),
                          's04': ({'pattern': 'N2 중간 요약', 'motion': 'static: 칩만 바뀐다'}, STILL)})
        self.assertEqual(self.lint(d), ['motion on 1/1 concept scenes (concept-viz 6절)', 'LINT CLEAN'])

    def test_motion_outside_data_play_does_not_count(self):
        html = '<section class="slide"><svg><path class="mv-draw" data-in="1" pathLength="1" d="M0 0"/></svg></section>'
        self.assertFalse(L.has_motion(html))
        self.assertTrue(L.has_motion('<style>@keyframes s01-x{from{opacity:0}}</style><g data-play="1"><i class="s01-x"></i></g>'))
        self.assertTrue(L.has_motion('<div data-play="1"><p>a<br>b</p><span><b class="mv-count"></b></span></div>'))
        self.assertFalse(L.has_motion('<div data-play="1"><p>a</p></div><b class="mv-count"></b>'))
        self.assertFalse(L.has_motion('<g data-play="1"><path d="M0 0"/></g><path class="mv-draw" d="M0 0"/>'))

    def test_names_that_are_not_prescriptions(self):
        d = self.episode({'s01': ({'pattern': 'C1', 'motion': ['zoom-in-out', 'wiggle']}, MOVING),
                          's02': ({'pattern': 'C2', 'motion': 'focus-shift'}, STILL),
                          's03': ({'pattern': '좌우 병렬 대조', 'motion': 'instead-of'}, MOVING),
                          's04': ({'pattern': 'E1', 'motion': {'what': '항이 켜진다'}}, MOVING)})
        out = self.lint(d)
        self.assertIn("s01: motion 'zoom-in-out' is 확대 → 변경 → 축소 (2단계: 플레이어 카메라); pick one that works now", out)
        self.assertIn("s01: motion 'wiggle' is not a prescription (concept-viz 6절)", out)
        self.assertIn('s02: motion focus-shift but data-hl lands on fewer than two steps', out)
        self.assertIn('s02: C2 is a concept scene; give it a motion prescription other than focus-shift (concept-viz 6절)', out)
        self.assertIn("s03: pattern '좌우 병렬 대조' is not a concept-viz number (S1-E3, K1, N1-N5; concept-viz 2절)", out)
        self.assertIn('s04: motion is a description object; name prescription ids instead, e.g. "process" '
                      '(concept-viz 6절)', out)

    def test_old_packaged_lectures_only_warn(self):
        scenes = {'s01': ({'pattern': '좌우 병렬 대조'}, STILL), 's02': ({'pattern': 'F1'}, STILL)}
        out = self.lint(self.episode(scenes, lecture='2026.12.12_old', packaged=True))
        self.assertEqual(out[0], 'motion on 0/1 concept scenes; packaged before 2026.12.17: motion rules are warnings '
                                 '(concept-viz 6절)')
        self.assertEqual(out[1], 'LINT CLEAN')
        self.assertTrue(out[2].startswith("warn s01: pattern '좌우 병렬 대조'"))
        self.assertTrue(out[3].startswith('warn s02: F1 is a concept scene'))

    def test_which_episodes_are_held_to_the_rules(self):
        cases = [('2026.12.12_old', True, False),    # packaged before the rules: warnings
                 ('2026.12.12_old', False, True),    # a new episode of an old series
                 ('2026.12.17_new', True, True),     # started on the day the rules begin
                 ('no-date', False, True)]
        for lecture, packaged, strict in cases:
            with self.subTest(lecture=lecture, packaged=packaged):
                self.assertEqual(L.motion_strict(self.episode({}, lecture, packaged)), strict)

    def test_an_outline_without_scenes_is_not_judged(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name)
        (d / 'scenes' / 's01').mkdir(parents=True)
        (d / 'scenes' / 's01' / 'script.json').write_text('{"lines": [{"who": "peri", "text": "가.", "cue": 1}]}')
        (d / 'scenes' / 's01' / 'scene.html').write_text(STILL.replace(' data-in="2"', ''), encoding='utf-8')
        (d / 'outline.json').write_text('{"type": "theory"}')
        self.assertEqual(self.lint(d), ['LINT CLEAN'])


if __name__ == '__main__':
    unittest.main()
