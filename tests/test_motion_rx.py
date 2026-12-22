"""Motion prescriptions (concept-viz 6절): the outline names them, lint holds concept scenes to them.

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
Every test works in a temporary folder; nothing reads atelier/ or data/.
"""
import contextlib, io, json, pathlib, re, shutil, sys, tempfile, unittest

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
        # an unclosed <li> closes with its parent, so a part after the [data-play] list is outside it
        self.assertFalse(L.has_motion('<ul data-play="1"><li>a</ul><b class="mv-fade">x</b>'))
        self.assertTrue(L.has_motion('<ul data-play="1"><li>a<b class="mv-fade">x</b></ul>'))
        # a stray end tag (nothing of that name is open) changes nothing
        self.assertTrue(L.has_motion('<div data-play="1"></span><b class="mv-fade">x</b></div>'))
        # only the parts the themes define move: a misspelt mv-move does nothing
        self.assertFalse(L.has_motion('<g data-play="1"><path class="mv-move" d="M0 0"/></g>'))
        self.assertTrue(L.has_motion('<g data-play="1"><path class="fl mv-draw" d="M0 0"/></g>'))
        # a stray end tag of a void element (</img>) does not close the element around it
        self.assertTrue(L.has_motion('<div data-play="1"><span><img src="a"></img></span><b class="mv-fade">x</b></div>'))

    def test_what_motion_problems_returns(self):
        cases = [({'pattern': 'F1', 'motion': 'data-move'}, MOVING, [], True),
                 ({'pattern': 'F1', 'motion': 'data-move'}, STILL, ['data-move but scene.html has no motion'], False),
                 ({'pattern': 'F1', 'motion': [1]}, MOVING, ['motion must be a prescription id or a list'], False),
                 ({'pattern': 'N2', 'motion': [1]}, MOVING, ['motion must be a prescription id or a list'], None),
                 ({'pattern': 'N2', 'motion': 'process'}, MOVING, [], None),
                 ({'pattern': 'F1흐름선', 'motion': 'data-move'}, MOVING, [], True),
                 ({'pattern': 'F흐름선', 'motion': 'data-move'}, MOVING, ['is not a concept-viz number'], None)]
        for sc, frag, wants, moves in cases:
            with self.subTest(sc=sc, frag=frag[:40]):
                probs, got = L.motion_problems('s01', sc, frag)
                self.assertEqual(len(probs), len(wants))
                for p, w in zip(probs, wants):
                    self.assertIn(w, p)
                self.assertIs(got, moves)

    def test_camera_prescriptions_need_a_camera(self):
        cam = ('<style>[data-sid=s01][data-step="2"] .cam{transform:scale(1.8)}</style>'
               '<section class="slide"><h2>제목</h2><div class="cam"><p data-in="1">a</p></div></section>')
        cases = [({'pattern': 'C1', 'motion': 'zoom-in-out'}, cam, [], True),
                 ({'pattern': 'C1', 'motion': 'zoom-in-out'}, MOVING, ['zoom-in-out but scene.html has no camera'], False),
                 # a camera plus a part: each needs its own
                 ({'pattern': 'C1', 'motion': ['evidence-zoom', 'data-move']}, cam,
                  ['data-move but scene.html has no motion'], False),
                 ({'pattern': 'C1', 'motion': ['evidence-zoom', 'data-move']}, cam.replace('</section>', MOVING), [], True)]
        for sc, frag, wants, moves in cases:
            with self.subTest(sc=sc, frag=frag[-40:]):
                probs, got = L.motion_problems('s01', sc, frag)
                self.assertEqual(len(probs), len(wants), probs)
                for p, w in zip(probs, wants):
                    self.assertIn(w, p)
                self.assertIs(got, moves)
        # a .cam without a rule that places it, or a step rule for something else, is not a camera
        self.assertFalse(L.has_camera('<div class="cam"></div>'))
        self.assertFalse(L.has_camera('<style>[data-step="2"] .box{opacity:0}</style><div class="cam"></div>'))

    def test_a_step_that_only_moves_the_camera_is_a_step(self):
        frag = ('<style>[data-sid=s01][data-step="3"] .cam{transform:scale(2)}</style>'
                '<div class="cam"><p data-in="1">a</p><p data-in="2">b</p></div>')
        self.assertEqual(L.steps_of(frag), [0, 1, 2, 3])

    def test_names_that_are_not_prescriptions(self):
        d = self.episode({'s01': ({'pattern': 'C1', 'motion': ['line-to-ring', 'wiggle']}, MOVING),
                          's02': ({'pattern': 'C2', 'motion': 'focus-shift'}, STILL),
                          's03': ({'pattern': '좌우 병렬 대조', 'motion': 'instead-of'}, MOVING),
                          's04': ({'pattern': 'E1', 'motion': {'what': '항이 켜진다'}}, MOVING)})
        out = self.lint(d)
        self.assertIn("s01: motion 'line-to-ring' is 일렬 → 원 재배치 (3단계: 같은 요소의 두 자리); pick one that works now", out)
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
                 ('no-date', False, True),           # a new folder without a date
                 ('no-date', True, False)]           # an older layout or a published copy: old work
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



class DeckHighlight(unittest.TestCase):
    """A theme deck shows each template finished: the elements highlighted at the template's last data-hl step
    carry .hl there, the others keep only data-hl (design/themes/build.py last_hl)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'design' / 'themes'))
        import build
        cls.last_hl = staticmethod(build.last_hl)

    def test_only_the_last_step_gets_hl(self):
        body = ('<tr data-hl="2"><td>a</td></tr><tr class="x" data-hl="3,5"><td>b</td></tr>'
                '<rect data-hl="4" x="1"/><rect class="bx" data-hl="5"/><p data-hl="1,5" class="say">c</p>')
        self.assertEqual(self.last_hl(body),
                         '<tr data-hl="2"><td>a</td></tr><tr class="hl x" data-hl="3,5"><td>b</td></tr>'
                         '<rect data-hl="4" x="1"/><rect class="hl bx" data-hl="5"/>'
                         '<p data-hl="1,5" class="hl say">c</p>')

    def test_tag_without_class_gets_one(self):
        self.assertEqual(self.last_hl('<tr data-hl="2"><td>a</td></tr>'), '<tr data-hl="2" class="hl"><td>a</td></tr>')
        self.assertEqual(self.last_hl('<rect x="1" data-hl="2"/>'), '<rect x="1" data-hl="2" class="hl"/>')

    def test_steps_compare_as_numbers_and_only_class_attr_changes(self):
        body = '<i data-hl="12" title=" class=\'q\'"></i><b data-hl="9" class="k">x</b><i class="a" data-hl="1,12"></i>'
        self.assertEqual(self.last_hl(body),
                         '<i data-hl="12" title=" class=\'q\'" class="hl"></i><b data-hl="9" class="k">x</b>'
                         '<i class="hl a" data-hl="1,12"></i>')

    def test_body_without_data_hl_is_unchanged(self):
        body = '<div class="card">a</div><svg><rect class="bx"/></svg>'
        self.assertEqual(self.last_hl(body), body)


@unittest.skipUnless(shutil.which('google-chrome'), 'needs google-chrome (lesson.py check)')
class CheckSeesMotion(unittest.TestCase):
    """lesson.py check (themes/check.js) reads a cross-fade in .swap as one card at a time: an mv-out part is off
    screen from its [data-play] step, an mv-fade part on screen from it (concept-viz 6절 fix-in-place)."""

    def check(self, old_cls, new_cls, play=' data-play="2"'):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = pathlib.Path(tmp.name) / '2026.12.17_swap' / 'episodes' / '01'
        (d / 'scenes' / 's01').mkdir(parents=True)
        (d / 'scenes' / 's01' / 'scene.html').write_text(
            '<section class="slide"><h2>제목</h2><div class="body"><div class="swap"%s style="height:200px">'
            '<div class="card bad %s"><pre>lr = 1e-1</pre></div><div class="card good %s"><pre>lr = 1e-4</pre></div>'
            '</div></div></section>' % (play, old_cls, new_cls), encoding='utf-8')
        (d / 'scenes' / 's01' / 'script.json').write_text(json.dumps(
            {'lines': [{'who': 'peri', 'text': '가.'}, {'who': 'peri', 'text': '나.', 'cue': 2}]}), encoding='utf-8')
        (d / 'outline.json').write_text(json.dumps({'type': 'theory', 'scenes': [{'id': 's01'}]}), encoding='utf-8')
        (d / 'reading.json').write_text(json.dumps(
            {'lesson': 'swap-01', 'version': 1, 'scenes': [{'id': 's01', 'summary': ['가.', '나.'], 'details': '다.'}]}), encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            ok = L.check(d)
        return ok, buf.getvalue()

    def test_cross_fade_is_clean_and_plain_overlap_is_not(self):
        self.assertEqual(self.check('mv-out', 'mv-fade'), (True, 'CLEAN\n'))
        ok, out = self.check('', '')
        self.assertFalse(ok)
        self.assertIn('OVERLAP s01', out)
        ok, out = self.check('mv-out', '')       # the new card is there from the start: overlaps the old one
        self.assertFalse(ok)
        self.assertIn('OVERLAP s01', out)


if __name__ == '__main__':
    unittest.main()
