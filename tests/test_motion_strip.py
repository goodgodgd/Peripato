"""Motion in the outline report (concept-viz 6.5): the strip sheet of a scene mid-motion, and the motion fields the
YouTube research asks for (youtube-research 4절).

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
Every test works in strings or a temporary folder; nothing reads atelier/ or data/ and no browser runs.
"""
import contextlib, io, json, pathlib, re, shutil, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))

import lesson as L  # noqa: E402

YT = ROOT / '.claude' / 'skills' / 'youtube-research' / 'SKILL.md'
STILL = '<section class="slide"><h2>제목</h2><p data-in="1">a</p><p data-in="2">b</p></section>'
TWO_MOVES = ('<section class="slide"><p data-in="1">a</p>'
             '<svg data-play="2"><path class="fl mv-draw" pathLength="1" d="M0 0 H9"/></svg>'
             '<g data-play="4"><circle class="mv-in" r="3"/></g></section>')


class StripRows(unittest.TestCase):
    def test_one_row_per_motion_step_then_the_finished_step(self):
        rows = L.strip_rows(TWO_MOVES, 's03', ('0.3', '1'))
        self.assertEqual([[f for f, _ in r] for r in rows],
                         [['s03_2_t0.3.png', 's03_2_t1.png', 's03_2.png'],
                          ['s03_4_t0.3.png', 's03_4_t1.png', 's03_4.png']])
        self.assertEqual(rows[1][1][1], '단계 4 · +1초')
        self.assertEqual(rows[1][2][1], '단계 4 · 끝')

    def test_the_names_are_the_ones_shots_writes(self):
        # shots: sNN_k.png for each step, sNN_k_t<s>.png for each --at second of a step that starts a motion
        for row in L.strip_rows(TWO_MOVES, 's03', L.STRIP_AT):
            for f, _ in row:
                self.assertRegex(f, r'^s03_\d+(_t[\d.]+)?\.png$')

    def test_a_scene_without_motion_shows_its_steps(self):
        rows = L.strip_rows(STILL, 's01')
        self.assertEqual([f for f, _ in rows[0]], ['s01_0.png', 's01_1.png', 's01_2.png'])

    def test_a_scene_animating_without_a_play_step_starts_at_zero(self):
        frag = '<section class="slide"><style>@keyframes s02-x{from{opacity:0}}</style><p class="s02-a">a</p></section>'
        self.assertEqual(L.strip_rows(frag, 's02', ('1',))[0][0][0], 's02_0_t1.png')


class StripPage(unittest.TestCase):
    def test_page_points_at_the_shots_and_escapes_the_title(self):
        rows = L.strip_rows(TWO_MOVES, 's03', ('1',))
        page = L.strip_html('s03 <a & b>', rows, '/tmp/x/build/shots')
        self.assertIn('file:///tmp/x/build/shots/s03_2_t1.png', page)
        self.assertIn('s03 &lt;a &amp; b&gt;', page)
        self.assertEqual(page.count('<img'), 4)
        self.assertIn('white-space:nowrap', page)     # a wrapped title would push the last captions out of the window


class YoutubeMotionFields(unittest.TestCase):
    def test_schema_asks_for_motion_on_each_pattern_and_in_the_synthesis(self):
        text = YT.read_text(encoding='utf-8')
        block = text[text.index('## 4.'):]
        schema = json.loads(re.search(r'```json\n(.*?)\n```', block, re.S).group(1))
        mo = schema['videos'][0]['visual_patterns'][0]['motion']
        self.assertTrue({'what', 'how', 'dur_s', 'beat', 't_range', 'rx', 'verified_via'} <= set(mo))
        self.assertTrue({'concept', 'rx', 'how', 'dur_s', 'from'} <= set(schema['synthesis']['motions'][0]))

    def test_prompt_lists_exactly_the_prescriptions_lint_knows(self):
        text = YT.read_text(encoding='utf-8')
        line = re.search(r'처방 id: ([a-z\- ]+)', text).group(1)
        self.assertEqual(set(line.split()), set(L.RX))


class StripCommand(unittest.TestCase):
    """strip() end to end with the browser replaced: shots are not taken, the 'screenshot' is a file chrome() writes."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.ep = self.tmp / 'episodes' / '01'
        for sid, frag in (('s01', STILL), ('s03', TWO_MOVES)):
            (self.ep / 'scenes' / sid).mkdir(parents=True)
            (self.ep / 'scenes' / sid / 'scene.html').write_text(frag, encoding='utf-8')
        (self.ep / 'outline.json').write_text(json.dumps({'id': 'x', 'scenes': [
            {'id': 's01', 'title': '표지', 'motion': 'static: 표지'},
            {'id': 's03', 'title': '접기 <예>', 'motion': ['repeat-count', 'process']}]}, ensure_ascii=False), encoding='utf-8')
        self.calls, self.pages = [], []

        def chrome(*args, timeout=90):
            self.calls.append(args)
            shot = next(a for a in args if a.startswith('--screenshot='))[len('--screenshot='):]
            page = pathlib.Path(args[-1][len('file://'):])
            self.pages.append(page.read_text(encoding='utf-8'))
            pathlib.Path(shot).write_bytes(b'png')
        self.saved = L.shots, L.chrome, L.motion_times
        L.shots = lambda d, only=(), at=(), quiet=False, times=None: []
        L.chrome = chrome
        L.motion_times = lambda d, only: {}

    def tearDown(self):
        L.shots, L.chrome, L.motion_times = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_strip(self, only, at=()):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            made = L.strip(self.ep, only, at)
        return made, out.getvalue()

    def test_one_sheet_per_named_scene_and_no_page_left_behind(self):
        made, out = self.run_strip(['s03'])
        self.assertEqual([f.name for f in made], ['s03.png'])
        self.assertTrue(made[0].exists())
        self.assertEqual(list((self.ep / 'build' / 'strips').glob('*.html')), [])
        self.assertIn('s03.png', out)

    def test_window_fits_the_rows_and_columns(self):
        self.run_strip(['s03'], ('0.3', '1'))
        size = next(a for a in self.calls[0] if a.startswith('--window-size='))
        w, h = map(int, size.split('=')[1].split(','))
        cols, rows = 3, 2      # two seconds + finished, two motion steps
        self.assertGreaterEqual(w, cols * L.STRIP_W)
        self.assertLess(w, (cols + 1) * L.STRIP_W)
        self.assertGreaterEqual(h, rows * L.STRIP_H)
        self.assertLess(h, (rows + 1) * L.STRIP_H)

    def test_title_names_the_scene_and_its_prescriptions(self):
        self.run_strip(['s03', 's01'])
        self.assertIn('s03 접기 &lt;예&gt; — motion: repeat-count, process', self.pages[1])
        self.assertIn('s01 표지 — motion: static: 표지', self.pages[0])

    def test_a_scene_without_scene_html_is_an_error_not_an_empty_sheet(self):
        with self.assertRaisesRegex(ValueError, 's05'):
            self.run_strip(['s03', 's05'])
        self.assertEqual(self.calls, [])

    def test_running_again_replaces_the_sheet(self):
        self.run_strip(['s03'])
        made, _ = self.run_strip(['s03'])
        self.assertTrue(made[0].exists())


class Arguments(unittest.TestCase):
    def test_scenes_and_seconds_in_any_order(self):
        self.assertEqual(L.scenes_and_at(['s03', '--at', '0.3,1', 's07']), (['s03', 's07'], ('0.3', '1')))
        self.assertEqual(L.scenes_and_at(['--at', '2,', 's01']), (['s01'], ('2',)))
        self.assertEqual(L.scenes_and_at(['s01', '--at', '1']), (['s01'], ('1',)))

    def test_without_at_every_argument_is_a_scene(self):
        self.assertEqual(L.scenes_and_at(['s01', 's02']), (['s01', 's02'], ()))

    def test_at_without_seconds_is_an_error(self):
        with self.assertRaises(ValueError):
            L.scenes_and_at(['s01', '--at'])



class StripFrames(unittest.TestCase):
    """B2: frames come from when the step's motions really run, not fixed seconds."""

    def test_start_middle_end_of_the_step_motion(self):
        self.assertEqual(L.frames_for([[0.2, 0.6], [4.6, 5.0], [5.2, 13.2]]), ('0.5', '6.7', '12.9'))

    def test_a_short_motion_gets_what_fits(self):
        self.assertEqual(L.frames_for([[0.0, 0.4]]), ('0.3',))
        self.assertEqual(L.frames_for([[1.0, 2.0]]), ('1.3', '1.8'))
        self.assertEqual(L.frames_for([[1.0, 1.3]]), ('1.1',))     # not the step's end: that is the last frame anyway
        self.assertEqual(L.frames_for([[1.05, 1.06]]), ('1.4',))   # nothing fits: just after the start

    def test_rows_use_the_times_of_their_step(self):
        frag = '<section class="slide"><g data-play="1"><i class="mv-in"></i></g><g data-play="2"><i class="mv-in"></i></g></section>'
        rows = L.strip_rows(frag, 's05', ('1',), {('s05', 2): ('0.5', '6.7')})
        self.assertEqual([c for c, _ in rows[0]], ['s05_1_t1.png', 's05_1.png'])
        self.assertEqual([c for c, _ in rows[1]], ['s05_2_t0.5.png', 's05_2_t6.7.png', 's05_2.png'])


if __name__ == '__main__':
    unittest.main()
