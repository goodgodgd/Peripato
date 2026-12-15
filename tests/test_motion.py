"""Motion measuring for reproducing an example video's motion (studio/tools/motion.py): what a frame measures,
which time a frame file stands for, that a known CSS animation is recovered from its frames, and how two curves
are compared. No video, browser or network: frames are synthetic arrays and files in a temporary folder.

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
"""
import pathlib
import sys
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))

import motion as M  # noqa: E402

RED = (214, 98, 87)


def frame(bar_w=0, w=200, h=100):
    """A dark 200×100 frame with a red bar from x=20, y=40..50, `bar_w` pixels wide."""
    a = np.full((h, w, 3), 15, dtype=np.uint8)
    if bar_w:
        a[40:50, 20:20 + bar_w] = RED
    return a


def bar_rows(easing, start, dur, t0=0.5, t1=2.5, fps=30, full=150):
    """Rows as `track` writes them for a bar that grows to `full` px with a CSS animation."""
    rows = []
    for i in range(int((t1 - t0) * fps) + 1):
        t = round(t0 + i / fps, 4)
        w = int(round(full * float(M.ease(easing, (t - start) / dur))))
        r = M.measure(frame(w), (0, 0, 1, 1), RED, 30)
        r['t'] = t
        rows.append(r)
    return rows


class Measure(unittest.TestCase):
    def test_box_and_centroid_of_the_coloured_pixels_inside_the_region(self):
        r = M.measure(frame(100), (0, 0, 1, 1), RED, 30)
        self.assertEqual((r['x0'], r['x1'], r['y0'], r['y1']), (0.1, 0.6, 0.4, 0.5))
        self.assertAlmostEqual(r['cx'], 0.3475, places=3)
        self.assertAlmostEqual(r['area'], 0.05, places=4)

    def test_nothing_matched_is_not_visible(self):
        r = M.measure(frame(0), (0, 0, 1, 1), RED, 30)
        self.assertEqual((r['area'], r['x1'], r['cx']), (0.0, '', ''))

    def test_region_cuts_the_search(self):
        r = M.measure(frame(100), (0.5, 0, 0.5, 1), RED, 30)
        self.assertEqual((r['x0'], r['x1']), (0.5, 0.6))

    def test_bright_picks_a_white_dot(self):
        a = frame(0)
        a[10:14, 100:104] = 250
        r = M.measure(a, (0, 0, 1, 1), bright=235)
        self.assertEqual((r['x0'], r['y0']), (0.5, 0.1))


class FrameTimes(unittest.TestCase):
    def test_shot_seconds_and_ffmpeg_numbers(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ('s01_1_t0.0.png', 's01_1_t0.5.png', 's01_1_t1.25.png', 'f_00001.png', 'f_00031.png'):
                (pathlib.Path(d) / n).write_bytes(b'')
            shots = M.frames_from_folder(d, 's01_1_t*.png', 154.09, 30)
            self.assertEqual([t for t, _ in shots], [154.09, 154.59, 155.34])
            ff = M.frames_from_folder(d, 'f_*.png', 153.5, 30)
            self.assertEqual([t for t, _ in ff], [153.5, 154.5])


class Fit(unittest.TestCase):
    def test_recovers_a_known_ease_in_out(self):
        res = M.fit(bar_rows('ease-in-out', 1.0, 0.5), 'x1')
        best = res['css'][0]
        self.assertIn(best['easing'], ('ease-in-out', 'in-out-sine'))
        self.assertAlmostEqual(best['start'], 1.0, delta=0.03)
        self.assertAlmostEqual(best['dur'], 0.5, delta=0.05)

    def test_recovers_linear_and_its_timing(self):
        best = M.fit(bar_rows('linear', 0.8, 1.2), 'x1')['css'][0]
        self.assertEqual(best['easing'], 'linear')
        self.assertAlmostEqual(best['start'], 0.8, delta=0.03)
        self.assertAlmostEqual(best['dur'], 1.2, delta=0.05)

    def test_tells_ease_out_from_ease_in(self):
        self.assertNotIn(M.fit(bar_rows('out-cubic', 1.0, 0.6), 'x1')['css'][0]['easing'],
                         ('ease-in', 'in-cubic', 'linear'))

    def test_fade_is_fitted_on_mean_brightness(self):
        """A grey label fading in: the colour match sees it only near full opacity, lum follows the fade."""
        rows = []
        for i in range(61):
            t = round(0.5 + i / 30, 4)
            a = frame()
            a[40:50, 20:120] = (15 + (np.array(RED) - 15) * float(M.ease('ease-out', (t - 1.0) / 0.4))).astype(np.uint8)
            rows.append(dict(M.measure(a, (0, 0.3, 1, 0.4), RED, 30), t=t))
        best = M.fit(rows, 'lum')['css'][0]
        self.assertIn(best['easing'], ('ease-out', 'out-quad', 'out-cubic', 'ease'))
        self.assertAlmostEqual(best['start'], 1.0, delta=0.03)
        self.assertAlmostEqual(best['dur'], 0.4, delta=0.06)
        first_matched = next(r['t'] for r in rows if r['area'])
        self.assertGreater(first_matched, 1.1)

    def test_noisy_last_frame_does_not_stretch_the_fade(self):
        """xreview: a 0.4 s fade (lum 0.10 -> 0.20) in a 2 s window, final frame +0.003 brighter."""
        rows = [dict(t=round(0.5 + i / 30, 4), area=0.0, x0='', y0='', x1='', y1='', cx='', cy='',
                     lum=0.10 + 0.10 * float(M.ease('ease-out', (0.5 + i / 30 - 1.0) / 0.4))) for i in range(61)]
        rows[-1]['lum'] += 0.003
        best = M.fit(rows, 'lum')['css'][0]
        self.assertAlmostEqual(best['start'], 1.0, delta=0.03)
        self.assertAlmostEqual(best['dur'], 0.4, delta=0.06)

    def test_scale_from_the_centre_starts_at_the_centre(self):
        """xreview: a box scaling from its centre: before it shows, x1 sits on the centre, not on the first x0."""
        rows = []
        for i in range(-6, 40):
            t = round(i / 30, 4)
            half = int(round(30 * float(M.ease('out-cubic', t / 0.45)))) if t > 0 else 0
            a = frame()
            if half:
                a[40:50, 100 - half:100 + half] = RED
            rows.append(dict(M.measure(a, (0, 0, 1, 1), RED, 30), t=t))
        t, p = M.progress(rows, 'x1')
        j = next(i for i, r in enumerate(rows) if r['x1'] != '')
        truth = float(M.ease('out-cubic', rows[j]['t'] / 0.45))
        self.assertAlmostEqual(float(p[j]), truth, delta=0.06)

    def test_still_element_has_nothing_to_fit(self):
        rows = [dict(M.measure(frame(80), (0, 0, 1, 1), RED, 30), t=i / 30) for i in range(20)]
        self.assertIsNone(M.fit(rows, 'x1'))


class Compare(unittest.TestCase):
    def test_same_motion_is_zero(self):
        rows = bar_rows('ease-in-out', 1.0, 0.5)
        res = M.compare(rows, rows, 'x1')
        self.assertEqual((res['rmse'], res['lag50']), (0.0, 0.0))

    def test_late_reproduction_shows_as_positive_lag(self):
        res = M.compare(bar_rows('ease-in-out', 1.0, 0.5), bar_rows('ease-in-out', 1.1, 0.5), 'x1')
        self.assertAlmostEqual(res['lag50'], 0.1, delta=0.035)
        self.assertGreater(res['rmse'], 0.05)

    def test_curves_that_never_overlap_are_an_error_not_nan(self):
        orig = bar_rows('ease', 154.2, 0.5, t0=154.0, t1=155.0)
        repro = bar_rows('ease', 0.2, 0.5, t0=0.0, t1=1.0)
        with self.assertRaises(ValueError):
            M.compare(orig, repro, 'x1')

    def test_path_progress_of_a_moving_dot(self):
        def dot_rows(delay):
            rows = []
            for i in range(61):
                t = i / 30
                u = float(M.ease('linear', (t - delay) / 1.0))
                a = frame(0)
                x = 20 + int(150 * u)
                a[45:49, x:x + 4] = 250
                rows.append(dict(M.measure(a, (0, 0, 1, 1), bright=235), t=t))
            return rows
        res = M.compare(dot_rows(0.2), dot_rows(0.3), path=True)
        self.assertAlmostEqual(res['lag50'], 0.1, delta=0.035)


if __name__ == '__main__':
    unittest.main()
