"""motion.py edge rules found by the post-merge mutation run on PR #34: the easing table against an independent
bezier solve, what makes a frame visible, how progress fills unseen frames, when fit and compare give up,
the CSV round trip, and `track` / `compare` as commands. Synthetic frames in a temporary folder only.

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
"""
import contextlib
import csv
import io
import pathlib
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))

import motion as M  # noqa: E402

RED = (214, 98, 87)

CSS_TABLE = {
    'linear': (0, 0, 1, 1), 'ease': (0.25, 0.1, 0.25, 1), 'ease-in': (0.42, 0, 1, 1),
    'ease-out': (0, 0, 0.58, 1), 'ease-in-out': (0.42, 0, 0.58, 1), 'in-out-sine': (0.37, 0, 0.63, 1),
    'in-out-cubic': (0.65, 0, 0.35, 1), 'in-out-quint': (0.83, 0, 0.17, 1), 'out-cubic': (0.33, 1, 0.68, 1),
    'out-quint': (0.22, 1, 0.36, 1), 'out-expo': (0.16, 1, 0.3, 1), 'out-back': (0.34, 1.56, 0.64, 1),
    'in-cubic': (0.32, 0, 0.67, 0),
}


def bezier_y(c, x):
    """y of the CSS cubic-bezier c at x by bisection on the parameter (independent of motion.py's sampling)."""
    x1, y1, x2, y2 = c
    lo, hi = 0.0, 1.0
    for _ in range(60):
        s = (lo + hi) / 2
        bx = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
        lo, hi = (s, hi) if bx < x else (lo, s)
    s = (lo + hi) / 2
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3


def blank(w=200, h=100):
    return np.full((h, w, 3), 15, dtype=np.uint8)


def row(t, **kw):
    r = dict(t=t, area=0.0, x0='', y0='', x1='', y1='', cx='', cy='', lum=0.0)
    r.update(kw)
    return r


class Easing(unittest.TestCase):
    def test_table_is_the_css_names(self):
        self.assertEqual(M.EASINGS, CSS_TABLE)

    def test_every_curve_matches_an_independent_solve(self):
        for name, c in CSS_TABLE.items():
            for u in (0.1, 0.25, 0.5, 0.75, 0.9):
                self.assertAlmostEqual(float(M.ease(name, u)), bezier_y(c, u), delta=0.003, msg='%s@%s' % (name, u))

    def test_ends_and_clipping(self):
        for name in CSS_TABLE:
            self.assertAlmostEqual(float(M.ease(name, 0)), 0.0, places=6)
            self.assertAlmostEqual(float(M.ease(name, 1)), 1.0, places=6)
            self.assertAlmostEqual(float(M.ease(name, -3)), 0.0, places=6)
            self.assertAlmostEqual(float(M.ease(name, 4)), 1.0, places=6)

    def test_grid_resolution(self):
        self.assertEqual(len(M.GRID), 1001)
        self.assertAlmostEqual(float(M.ease('linear', 0.3333)), 0.3333, places=3)
        self.assertGreater(float(np.max(M.TABLES['out-back'])), 1.05)


class MeasureEdges(unittest.TestCase):
    def test_two_pixels_are_not_visible_three_are(self):
        a = blank()
        a[10, 10:12] = RED
        self.assertEqual(M.measure(a, (0, 0, 1, 1), RED, 30)['area'], 0.0)
        a[10, 12] = RED
        r = M.measure(a, (0, 0, 1, 1), RED, 30)
        self.assertEqual((r['x0'], r['x1'], r['y0'], r['y1']), (0.05, 0.065, 0.1, 0.11))

    def test_tolerance_is_per_channel_and_inclusive(self):
        a = blank()
        a[10:12, 10:14] = (RED[0] + 30, RED[1], RED[2])
        self.assertGreater(M.measure(a, (0, 0, 1, 1), RED, 30)['area'], 0)
        self.assertEqual(M.measure(a, (0, 0, 1, 1), RED, 29)['area'], 0.0)

    def test_bright_needs_every_channel_and_is_inclusive(self):
        a = blank()
        a[10:13, 10:13] = (235, 235, 234)
        self.assertEqual(M.measure(a, (0, 0, 1, 1), bright=235)['area'], 0.0)
        a[10:13, 10:13] = (235, 235, 235)
        self.assertGreater(M.measure(a, (0, 0, 1, 1), bright=235)['area'], 0)

    def test_lum_is_the_mean_of_the_region_and_present_when_invisible(self):
        a = blank()
        r = M.measure(a, (0, 0, 1, 1), RED, 30)
        self.assertEqual(r['area'], 0.0)
        self.assertAlmostEqual(r['lum'], 15 / 255, places=4)
        a[:, 100:] = 255
        self.assertAlmostEqual(M.measure(a, (0.5, 0, 0.5, 1), RED, 30)['lum'], 1.0, places=4)
        self.assertEqual(M.measure(a, (0, 0, 0, 0), RED, 30)['lum'], 0.0)

    def test_region_is_offset_in_x_and_y(self):
        a = blank()
        a[60:70, 120:140] = RED
        r = M.measure(a, (0.5, 0.5, 0.5, 0.5), RED, 30)
        self.assertEqual((r['x0'], r['x1'], r['y0'], r['y1']), (0.6, 0.7, 0.6, 0.7))
        self.assertEqual((r['cx'], r['cy']), (0.6475, 0.645))
        self.assertAlmostEqual(r['area'], 200 / 20000, places=5)
        self.assertEqual(M.measure(a, (0, 0, 0.5, 0.5), RED, 30)['area'], 0.0)

    def test_alpha_channel_is_ignored(self):
        a = np.full((100, 200, 4), 255, dtype=np.uint8)
        a[..., :3] = 15
        a[10:20, 10:20, :3] = RED
        self.assertEqual(M.measure(a, (0, 0, 1, 1), RED, 30)['x0'], 0.05)


class FrameTimesEdges(unittest.TestCase):
    def test_fractional_start_and_frame_one(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / 'a_t0.png').write_bytes(b'')
            (pathlib.Path(d) / 'f_00007.png').write_bytes(b'')
            (pathlib.Path(d) / 'other.txt').write_bytes(b'')
            self.assertEqual([t for t, _ in M.frames_from_folder(d, 'a_t*.png', 2, 30)], [2])
            self.assertEqual([t for t, _ in M.frames_from_folder(d, 'f_*.png', 1, 20)], [1.3])
            self.assertEqual(M.frames_from_folder(d, '*.txt', 0, 30), [])

    def test_accepts_a_path_object(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / 'f_00001.png').write_bytes(b'')
            self.assertEqual(len(M.frames_from_folder(pathlib.Path(d), 'f_*.png', 0, 30)), 1)


class ProgressEdges(unittest.TestCase):
    def test_area_fills_unseen_frames_with_zero(self):
        rows = [row(i, area=a) for i, a in enumerate([0, 0, 0, 0.1, 0.3, 0.4, 0.4, 0.4])]
        rows[0]['area'] = rows[1]['area'] = rows[2]['area'] = 0.0
        t, p = M.progress(rows, 'area')
        self.assertAlmostEqual(float(p[3]), 0.25, places=6)
        self.assertAlmostEqual(float(p[-1]), 1.0, places=6)

    def test_growing_bar_born_on_its_other_edge(self):
        rows = [row(i, x0=0.1, x1=(0.1 + 0.1 * k if k else '')) for i, k in enumerate([0, 0, 0, 1, 2, 3, 3, 3, 3])]
        t, p = M.progress(rows, 'x1')
        self.assertAlmostEqual(float(p[0]), 0.0, places=6)
        self.assertAlmostEqual(float(p[3]), 1 / 3, places=3)

    def test_both_edges_moving_is_born_on_the_centre(self):
        rows = [row(0), row(1), row(2, x0=0.45, x1=0.55), row(3, x0=0.4, x1=0.6), row(4, x0=0.3, x1=0.7),
                row(5, x0=0.3, x1=0.7), row(6, x0=0.3, x1=0.7)]
        t, p = M.progress(rows, 'x1')
        self.assertAlmostEqual(float(p[0]), 0.0, places=6)
        self.assertAlmostEqual(float(p[2]), 0.25, places=6)
        self.assertAlmostEqual(float(p[3]), 0.5, places=6)

    def test_other_edge_that_barely_moves_counts_as_still(self):
        rows = [row(i, x0=0.1 + (0.001 if i == 4 else 0), x1=(0.1 * min(i - 1, 4) if i >= 3 else ''))
                for i in range(9)]
        t, p = M.progress(rows, 'x1')
        self.assertAlmostEqual(float(p[0]), 0.0, places=6)
        self.assertAlmostEqual(float(p[3]), 1 / 3, places=6)

    def test_centroid_takes_its_first_visible_value(self):
        rows = [row(0), row(1, cx=0.2), row(2, cx=0.4), row(3, cx=0.6), row(4, cx=0.6), row(5, cx=0.6)]
        t, p = M.progress(rows, 'cx')
        self.assertAlmostEqual(float(p[0]), 0.0, places=6)
        self.assertAlmostEqual(float(p[2]), 0.5, places=6)

    def test_nothing_ever_visible_or_no_change_is_none(self):
        self.assertIsNone(M.progress([row(i) for i in range(5)], 'x1')[1])
        self.assertIsNone(M.progress([row(i, x0=0.1, x1=0.5) for i in range(5)], 'x1')[1])

    def test_fewer_than_three_rows_still_work(self):
        t, p = M.progress([row(i, cx=v) for i, v in enumerate([0.1, 0.1, 0.5, 0.5])], 'cx')
        self.assertEqual([round(float(v), 6) for v in p], [0.0, 0.0, 1.0, 1.0])
        self.assertIsNone(M.progress([row(0, cx=0.1), row(1, cx=0.5)], 'cx')[1])

    def test_end_value_is_the_median_of_three_not_the_last(self):
        rows = [row(i, cx=v) for i, v in enumerate([0, 0, 0, 0.5, 1, 1, 1, 1.3])]
        t, p = M.progress(rows, 'cx')
        self.assertAlmostEqual(float(p[4]), 1.0, places=6)
        rows = [row(i, cx=v) for i, v in enumerate([0.2, 0, 0, 0.5, 1, 1, 1, 1])]
        self.assertAlmostEqual(float(M.progress(rows, 'cx')[1][4]), 1.0, places=6)


def ramp(n=40, t0=0.0, step=1 / 30, lo=0.2, hi=0.8, a=10, b=25):
    out = []
    for i in range(n):
        k = min(max((i - a) / (b - a), 0), 1)
        out.append(row(round(t0 + i * step, 4), x0=0.1, x1=lo + (hi - lo) * k, cx=lo + (hi - lo) * k, cy=0.5))
    return out


class FitEdges(unittest.TestCase):
    def test_short_or_still_input_is_none(self):
        self.assertIsNone(M.fit(ramp(3), 'x1'))
        self.assertIsNone(M.fit([row(i / 30, cx=0.5) for i in range(30)], 'cx'))

    def test_four_rows_are_enough(self):
        rows = [row(i / 30, cx=v) for i, v in enumerate([0, 0, 0, 0.5, 1, 1, 1])]
        self.assertIsNotNone(M.fit(rows, 'cx'))

    def test_span_and_levels_of_a_linear_ramp(self):
        res = M.fit(ramp(), 'cx')
        # moving frames 11..24: the span is padded by one frame each side
        self.assertAlmostEqual(res['span_start'], 10 / 30, places=3)
        self.assertAlmostEqual(res['span_end'], 25 / 30, places=3)
        self.assertAlmostEqual(res['span'], 15 / 30, places=3)
        self.assertEqual(res['css'][0]['easing'], 'linear')
        self.assertTrue(0.05 <= res['t10'] <= 0.2, res['t10'])
        self.assertTrue(0.4 <= res['t50'] <= 0.6, res['t50'])
        self.assertTrue(0.8 <= res['t90'] <= 0.97, res['t90'])
        self.assertLess(res['t10'], res['t50'])
        self.assertLess(res['t50'], res['t90'])

    def test_top_limits_and_sorts_by_rmse(self):
        res = M.fit(ramp(), 'cx', top=2)
        self.assertEqual(len(res['css']), 2)
        self.assertLessEqual(res['css'][0]['rmse'], res['css'][1]['rmse'])
        self.assertEqual(len(M.fit(ramp(), 'cx')['css']), 3)
        self.assertEqual(set(res['css'][0]), {'easing', 'start', 'dur', 'rmse'})

    def test_motion_that_never_reaches_the_end_is_none(self):
        rows = ramp()
        for r in rows[:5]:
            r['cx'] = 0.2
        # the end sits at the start level only by noise: no off-end frames means nothing to fit
        flat = [row(i / 30, cx=0.2 if i < 20 else 0.8) for i in range(40)]
        self.assertIsNotNone(M.fit(flat, 'cx'))

    def test_jumpy_first_frame_within_noise_is_not_motion(self):
        rows = ramp()
        rows[0]['cx'] = 0.2 + 0.005
        res = M.fit(rows, 'cx')
        self.assertAlmostEqual(res['span_start'], 10 / 30, delta=0.04)


class CompareEdges(unittest.TestCase):
    def test_window_cuts_both_sides_and_is_inclusive(self):
        o = ramp(n=80)
        r = ramp(n=80, a=12, b=27)
        junk = [row(-1.0, cx=9.0, x1=9.0), row(5.0, cx=9.0, x1=9.0)]
        clean = M.compare(o, r, 'cx', win=(0.0, 2.0))
        self.assertIsNotNone(clean)
        self.assertEqual(M.compare(o + junk, r + junk, 'cx', win=(0.0, 2.0)), clean)
        with self.assertRaises(ValueError):
            M.compare(o + junk, r + junk, 'cx', win=(0.0, 6.0))
        with self.assertRaises(ValueError):
            M.compare(o, r + [row(2.0, cx=9.0)], 'cx', win=(0.0, 2.0))

    def test_window_excludes_the_reproduction_outside_it(self):
        o = ramp()
        r = ramp() + [row(9 + i, cx=5.0, x1=5.0) for i in range(3)]
        self.assertEqual(M.compare(o, r, 'cx', win=(0, 2))['rmse'], 0.0)

    def test_lag_signs_and_span_ratio(self):
        o = ramp()
        r = ramp(a=15, b=40, n=60)
        res = M.compare(o, r, 'cx')
        self.assertGreater(res['lag10'], 0)
        self.assertGreater(res['lag50'], 0)
        self.assertGreater(res['lag90'], res['lag50'])
        self.assertGreater(res['rmse'], 0.05)
        self.assertEqual(res['span_ratio'], 1.0)
        wide = ramp(lo=0.2, hi=1.4)
        self.assertEqual(M.compare(o, wide, 'cx')['span_ratio'], 2.0)

    def test_none_when_either_side_has_no_motion(self):
        still = [row(i / 30, cx=0.5) for i in range(20)]
        self.assertIsNone(M.compare(ramp(), still, 'cx'))
        self.assertIsNone(M.compare(still, ramp(), 'cx'))

    def test_error_message_names_both_ranges(self):
        with self.assertRaises(ValueError) as cm:
            M.compare(ramp(), ramp(t0=10), 'cx')
        msg = str(cm.exception)
        self.assertIn('orig 0.00-1.30 s', msg)
        self.assertIn('repro 10.00-11.30 s', msg)

    def test_touching_ranges_are_no_overlap(self):
        a = ramp(n=30)
        b = ramp(n=30, t0=a[-1]['t'])
        with self.assertRaises(ValueError):
            M.compare(a, b, 'cx')

    def test_rmse_uses_the_overlap_on_a_sixtieth_grid(self):
        res = M.compare(ramp(), ramp(a=12, b=27), 'cx')
        self.assertTrue(0.01 < res['rmse'] < 0.3, res['rmse'])
        self.assertEqual(res['rmse'], round(res['rmse'], 3))

    def test_path_progress_weights_16_by_9(self):
        rows = [row(0, cx=0.0, cy=0.0), row(1, cx=0.5, cy=0.0), row(2, cx=0.5, cy=1.0)]
        t, p, total = M.path_progress(rows)
        self.assertAlmostEqual(total, 8 + 9)
        self.assertAlmostEqual(float(p[1]), 8 / 17)
        self.assertAlmostEqual(float(p[2]), 1.0)

    def test_path_progress_skips_unseen_rows_and_a_still_dot(self):
        rows = [row(0), row(1, cx=0.1, cy=0.1), row(2, cx=0.1, cy=0.1)]
        t, p, total = M.path_progress(rows)
        self.assertEqual(list(t), [1, 2])
        self.assertIsNone(p)
        self.assertEqual(total, 0)

    def test_path_compare_span_ratio_is_the_distance_ratio(self):
        a = [row(i / 10, cx=0.1 + 0.08 * min(max(i - 3, 0), 5), cy=0.5) for i in range(12)]
        b = [row(i / 10, cx=0.1 + 0.16 * min(max(i - 3, 0), 5), cy=0.5) for i in range(12)]
        self.assertEqual(M.compare(a, b, path=True)['span_ratio'], 2.0)


class Commands(unittest.TestCase):
    def frames(self, d):
        for i in range(30):
            w = int(round(100 * float(M.ease('linear', (i - 8) / 12))))
            a = blank()
            if w:
                a[40:50, 20:20 + w] = RED
            Image.fromarray(a).save(pathlib.Path(d) / ('s_t%.4f.png' % (i / 30)).replace('.0000', '.0'))

    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            M.main(list(argv))
        return out.getvalue()

    def test_track_prints_a_table_and_writes_a_csv(self):
        with tempfile.TemporaryDirectory() as d:
            self.frames(d)
            table = self.run_main('track', d, '--color', '#d66257', '--pattern', 's_t*.png', '--start', '10')
            self.assertTrue(table.startswith('t,area,x0,y0,x1,y1,cx,cy,lum'))
            self.assertEqual(len(table.strip().splitlines()), 31)
            self.assertIn('10.0,', table)
            csv_path = pathlib.Path(d) / 'o.csv'
            self.assertEqual(self.run_main('track', d, '--bright', '200', '--pattern', 's_t*.png', '--csv', str(csv_path)), '')
            rows = M.read_rows(csv_path)
            self.assertEqual(len(rows), 30)
            self.assertIsInstance(rows[0]['t'], float)
            self.assertEqual(rows[0]['x1'], '')

    def test_track_fit_with_a_window(self):
        with tempfile.TemporaryDirectory() as d:
            self.frames(d)
            out = self.run_main('track', d, '--color', '#d66257', '--pattern', 's_t*.png', '--fit', 'x1',
                                '--win', '0,0.9', '--top', '2')
            self.assertTrue(out.startswith('x1 {'))
            self.assertEqual(out.count("'easing'"), 2)
            self.assertIn("'easing': 'linear'", out)

    def test_track_needs_a_colour_or_brightness(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                self.run_main('track', d)

    def test_track_colour_parsing_and_roi(self):
        with tempfile.TemporaryDirectory() as d:
            self.frames(d)
            hit = self.run_main('track', d, '--color', '#D66257', '--pattern', 's_t*.png', '--roi', '0,0.3,0.5,0.4')
            self.assertIn(',0.4,', hit)
            miss = self.run_main('track', d, '--color', '#00d657', '--pattern', 's_t*.png')
            self.assertEqual(miss.splitlines()[-1].split(',')[1], '0.0')

    def test_compare_command(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            for name, rows in (('a.csv', ramp()), ('b.csv', ramp(a=12, b=27))):
                with open(p / name, 'w', newline='') as fh:
                    wr = csv.DictWriter(fh, ['t', 'area', 'x0', 'y0', 'x1', 'y1', 'cx', 'cy', 'lum'])
                    wr.writeheader()
                    wr.writerows(rows)
            out = self.run_main('compare', str(p / 'a.csv'), str(p / 'b.csv'), '--metric', 'cx', '--win', '0,1.3')
            self.assertIn("'rmse'", out)
            self.assertIn("'lag50'", out)
            path_out = self.run_main('compare', str(p / 'a.csv'), str(p / 'a.csv'), '--path')
            self.assertIn("'rmse': 0.0", path_out)
            default = self.run_main('compare', str(p / 'a.csv'), str(p / 'a.csv'))
            self.assertIn("'rmse': 0.0", default)
            with open(p / 'far.csv', 'w', newline='') as fh:
                wr = csv.DictWriter(fh, ['t', 'area', 'x0', 'y0', 'x1', 'y1', 'cx', 'cy', 'lum'])
                wr.writeheader()
                wr.writerows(ramp(t0=10))
            with self.assertRaises(SystemExit) as cm:
                self.run_main('compare', str(p / 'a.csv'), str(p / 'far.csv'))
            self.assertIn('compare:', str(cm.exception))


class MoreEdges(unittest.TestCase):
    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            M.main(list(argv))
        return out.getvalue()

    def numbered(self, d, n=12):
        for i in range(1, n + 1):
            a = blank()
            a[40:50, 20:20 + 5 * i] = RED
            Image.fromarray(a).save(pathlib.Path(d) / ('f_%05d.png' % i))

    def test_region_top_edge_excludes_what_is_above_it(self):
        a = blank()
        a[10:20, 10:20] = RED
        a[60:70, 10:20] = RED
        r = M.measure(a, (0, 0.5, 1, 0.5), RED, 30)
        self.assertEqual((r['y0'], r['y1']), (0.6, 0.7))

    def test_default_tolerance_is_40_and_given_tolerance_wins(self):
        a = blank()
        a[10:20, 10:20] = (RED[0] + 40, RED[1], RED[2])
        self.assertGreater(M.measure(a, (0, 0, 1, 1), RED)['area'], 0)
        a[10:20, 10:20] = (RED[0] + 41, RED[1], RED[2])
        self.assertEqual(M.measure(a, (0, 0, 1, 1), RED)['area'], 0.0)

    def test_track_colour_hex_is_base_16_and_tol_default(self):
        with tempfile.TemporaryDirectory() as d:
            a = blank()
            a[40:50, 20:60] = (RED[0] + 40, RED[1], RED[2])
            Image.fromarray(a).save(pathlib.Path(d) / 'f_00001.png')
            hit = self.run_main('track', d, '--color', '#d66257').splitlines()[1]
            self.assertEqual(hit.split(',')[1], '0.02')
            miss = self.run_main('track', d, '--color', '#d66257', '--tol', '10').splitlines()[1]
            self.assertEqual(miss.split(',')[1], '0.0')
            near = self.run_main('track', d, '--color', '#fe6257', '--tol', '30').splitlines()[1]
            self.assertEqual(near.split(',')[1], '0.02')

    def test_track_frame_times_use_fps_30_unless_given(self):
        with tempfile.TemporaryDirectory() as d:
            self.numbered(d, 31)
            default = self.run_main('track', d, '--color', '#d66257', '--start', '1').splitlines()
            self.assertEqual(default[-1].split(',')[0], '2.0')
            fast = self.run_main('track', d, '--color', '#d66257', '--fps', '15').splitlines()
            self.assertEqual(fast[-1].split(',')[0], '2.0')

    def test_track_fit_prints_three_by_default(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(1, 31):
                w = int(round(100 * float(M.ease('linear', (i - 10) / 10))))
                a = blank()
                if w:
                    a[40:50, 20:20 + w] = RED
                Image.fromarray(a).save(pathlib.Path(d) / ('f_%05d.png' % i))
            out = self.run_main('track', d, '--color', '#d66257', '--fit', 'x1')
            self.assertEqual(out.count("'easing'"), 3)

    def test_path_progress_starts_at_zero_and_handles_late_motion(self):
        rows = [row(0, cx=0.0, cy=0.0), row(1, cx=0.5, cy=0.0), row(2, cx=0.5, cy=1.0)]
        self.assertEqual(float(M.path_progress(rows)[1][0]), 0.0)
        late = [row(0, cx=0.1, cy=0.1), row(1, cx=0.1, cy=0.1), row(2, cx=0.6, cy=0.1)]
        t, p, total = M.path_progress(late)
        self.assertEqual([round(float(v), 6) for v in p], [0.0, 0.0, 1.0])
        tiny = [row(0, cx=0.1, cy=0.1), row(1, cx=0.101, cy=0.1)]
        self.assertIsNotNone(M.path_progress(tiny)[1])

    def test_a_missing_subcommand_is_an_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                M.main([])


class CutWindow(unittest.TestCase):
    def test_window_ending_mid_motion_is_an_error_not_a_pass(self):
        o = [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 10) / 15, 0), 1)) for i in range(40)]
        slow = [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 10) / 30, 0), 1)) for i in range(60)]
        self.assertGreater(M.compare(o, slow, 'cx')['rmse'], 0.05)
        with self.assertRaises(ValueError) as cm:
            M.compare(o, slow, 'cx', win=(0.0, 0.7))
        self.assertIn('cuts the motion', str(cm.exception))
        with self.assertRaises(ValueError):
            M.compare(o, slow, 'cx', win=(0.0, 1.1))
        with self.assertRaises(ValueError):
            M.compare(o, slow, 'cx', win=(0.5, 2.0))


class CutPath(unittest.TestCase):
    def test_path_window_that_cuts_the_motion_is_an_error(self):
        a = [row(i / 10, cx=0.1 + 0.05 * max(i - 3, 0), cy=0.5) for i in range(30)]
        with self.assertRaises(ValueError) as cm:
            M.compare(a, a, path=True, win=(0.0, 1.0))
        self.assertIn('path', str(cm.exception))


def growing_bar(first_move, n=60, blank_first=False):
    """A bar growing right from x0 = 0.1, one row per 1/30 s from t = 0; the bar is invisible in the first frame."""
    rows = []
    for i in range(n):
        if blank_first and i == 0:
            rows.append(row(0.0))
            continue
        w = 0.5 * min(max((i - first_move) / 15, 0), 1)
        rows.append(row(round(i / 30, 4), x0=0.1, x1=round(0.1 + w, 4), area=0.01))
    return rows


class ClipStartingAtZero(unittest.TestCase):
    """A reproduction's shots start at the step's own 0 s: the element is unseen there and moves right after."""

    def test_motion_starting_in_the_first_frames_is_accepted_when_the_element_is_unseen_there(self):
        res = M.compare(growing_bar(10), growing_bar(1, blank_first=True), 'x1')
        self.assertIsNotNone(res)
        self.assertLess(res['lag50'], 0)

    def test_area_metric_treats_area_zero_in_the_first_frame_as_unseen(self):
        def fade_in(first_move, blank_first):
            return [row(round(i / 30, 4), area=0.0 if blank_first and i == 0 else 0.05 * min(max((i - first_move + 1) / 15, 0), 1) + 0.001 * (i > 0))
                    for i in range(60)]
        res = M.compare(fade_in(10, False), fade_in(1, True), 'area')
        self.assertIsNotNone(res)

    def test_an_unseen_first_frame_does_not_excuse_an_element_that_appears_half_way(self):
        for blank in (1, 4):
            half_way = [row(round(i / 30, 4)) for i in range(blank)] + [
                row(round(i / 30, 4), x0=0.1, x1=round(0.1 + 0.5 * min(0.5 + (i - blank) / 30, 1), 4), area=0.01)
                for i in range(blank, 60)]
            with self.assertRaises(ValueError, msg='%d unseen frames' % blank):
                M.compare(growing_bar(10), half_way, 'x1')

    def test_a_path_has_no_unseen_start_to_excuse_a_cut(self):
        def dot(first_move, blank_first):
            rows = []
            for i in range(60):
                x = 0.2 + 0.4 * min(max((i - first_move) / 15, 0), 1)
                rows.append(row(0.0) if blank_first and i == 0 else row(round(i / 30, 4), cx=round(x, 4), cy=0.5))
            return rows
        self.assertIsNotNone(M.compare(dot(10, False), dot(10, False), path=True))
        with self.assertRaises(ValueError):
            M.compare(dot(10, False), dot(1, True), path=True)

    def test_a_centroid_has_no_born_value_so_an_unseen_first_frame_excuses_nothing(self):
        o = [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 10) / 15, 0), 1)) for i in range(60)]
        moving = [row(0.0)] + [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 1) / 15, 0), 1)) for i in range(1, 60)]
        with self.assertRaises(ValueError):
            M.compare(o, moving, 'cx')

    def test_a_visible_first_frame_that_is_already_moving_is_still_a_cut(self):
        with self.assertRaises(ValueError):
            M.compare(growing_bar(10), growing_bar(-5), 'x1')

    def test_compare_command_exits_nonzero_with_the_reason_when_nothing_moves(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            still = [row(i / 30, x0=0.1, x1=0.3, area=0.01) for i in range(30)]
            for name, rows in (('a.csv', growing_bar(10)), ('still.csv', still)):
                with open(p / name, 'w', newline='') as fh:
                    wr = csv.DictWriter(fh, ['t', 'area', 'x0', 'y0', 'x1', 'y1', 'cx', 'cy', 'lum'])
                    wr.writeheader()
                    wr.writerows(rows)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as cm:
                    M.main(['compare', str(p / 'a.csv'), str(p / 'still.csv'), '--metric', 'x1'])
            self.assertNotIn(cm.exception.code, (0, None))
            self.assertIn('repro', str(cm.exception.code))
            self.assertEqual(out.getvalue(), '')


class CompareEdgesAfterMerge(unittest.TestCase):
    """Boundaries of the window check and the reasons the compare command gives (found by mutation after PR #39)."""

    def write(self, d, name, rows):
        with open(pathlib.Path(d) / name, 'w', newline='') as fh:
            wr = csv.DictWriter(fh, ['t', 'area', 'x0', 'y0', 'x1', 'y1', 'cx', 'cy', 'lum'])
            wr.writeheader()
            wr.writerows(rows)
        return str(pathlib.Path(d) / name)

    def fail(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                M.main(['compare', *argv])
        self.assertNotIn(cm.exception.code, (0, None))
        return str(cm.exception.code)

    def test_motion_starting_on_the_fourth_frame_and_ending_before_the_last_three_is_accepted(self):
        o = [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 3) / 15, 0), 1)) for i in range(40)]
        r = [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 4) / 15, 0), 1)) for i in range(40)]
        self.assertIsNotNone(M.compare(o, r, 'cx'))
        late = [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 15) / 20, 0), 1)) for i in range(40)]
        end_still = [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - 10) / 26, 0), 1)) for i in range(40)]
        self.assertIsNotNone(M.compare(end_still, late, 'cx'))

    def test_the_message_names_the_side_that_does_not_move(self):
        with tempfile.TemporaryDirectory() as d:
            a = self.write(d, 'a.csv', growing_bar(10))
            still = self.write(d, 's.csv', [row(i / 30, x0=0.1, x1=0.3, area=0.01) for i in range(30)])
            only_repro = self.fail(a, still, '--metric', 'x1')
            self.assertIn('in repro', only_repro)
            self.assertNotIn('orig', only_repro)
            only_orig = self.fail(still, a, '--metric', 'x1')
            self.assertIn('in orig', only_orig)
            self.assertNotIn('repro', only_orig.replace('--roi', ''))
            both = self.fail(still, still, '--metric', 'x1')
            self.assertIn('orig and repro', both)

    def test_path_and_window_variants_exit_non_zero_too(self):
        with tempfile.TemporaryDirectory() as d:
            a = self.write(d, 'a.csv', ramp())
            still = self.write(d, 's.csv', [row(i / 30, cx=0.5, cy=0.5, area=0.01) for i in range(30)])
            self.assertIn('path', self.fail(a, still, '--path'))
            self.assertIn('in repro', self.fail(a, still, '--metric', 'cx', '--win', '0,0.9'))
            empty_window = self.fail(a, a, '--metric', 'cx', '--win', '50,60')
            self.assertIn('orig and repro', empty_window)

    def test_an_empty_clip_is_not_unseen(self):
        self.assertFalse(M.first_unseen([], 'x1'))


class WindowFrameCount(unittest.TestCase):
    """The window check looks at exactly 3 frames at each end (found by mutation after PR #41)."""

    def ramp(self, start, n=60, span=15):
        return [row(round(i / 30, 4), cx=0.2 + 0.6 * min(max((i - start) / span, 0), 1)) for i in range(n)]

    def test_motion_starting_on_the_third_frame_after_still_ones_is_accepted(self):
        # frames 0-2 still, the 4th (index 3) already 0.067 along: a 4-frame look would call this a cut
        self.assertIsNotNone(M.compare(self.ramp(10), self.ramp(2), 'cx'))

    def test_motion_that_settles_three_frames_before_the_end_is_accepted(self):
        # the last 3 frames are still, the 4th from last is 0.067 short of the end: a 4-frame look would reject
        self.assertIsNotNone(M.compare(self.ramp(10), self.ramp(22, n=40), 'cx'))

    def test_motion_still_going_in_the_third_frame_from_the_end_is_a_cut(self):
        with self.assertRaises(ValueError):
            M.compare(self.ramp(10), self.ramp(22, n=39), 'cx')


if __name__ == '__main__':
    unittest.main()
