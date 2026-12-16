"""Motion in the outline report (concept-viz 6.5): the strip sheet of a scene mid-motion, and the motion fields the
YouTube research asks for (youtube-research 4절).

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
Every test works in strings or a temporary folder; nothing reads atelier/ or data/ and no browser runs.
"""
import json, pathlib, re, sys, unittest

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


if __name__ == '__main__':
    unittest.main()
