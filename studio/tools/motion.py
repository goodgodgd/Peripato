"""Measure a motion in an example video, and check a Peripato scene that reproduces it.

The motion-reference procedure (.claude/skills/concept-viz/references/motion-reference.md) uses three commands:

  motion.py track <video|frame folder> --roi x,y,w,h --color '#rrggbb' [--fit x1] [--csv out.csv]
      Follow one element, picked by colour inside a region (fractions of the frame), frame by frame: matched area,
      bounding box, centroid, and the region's mean brightness (lum, for a fade). A video is read with ffmpeg
      between --start and --start+--dur at --fps (30).
      A folder holds frames named ..._<n>.png (ffmpeg, 1-based, at --start + (n-1)/--fps) or ..._t<s>.png
      (scene shots, at --start + s). --fit turns one column into a 0..1 progress curve and gives the CSS
      animation that matches it best: easing, start and duration ("css"), plus t10/t50/t90 of the moving span.
  motion.py shots <episode> <sNN> --step k --from 0 --to 2 --every 0.0333 [-j 8]
      Screenshots of one scene step every --every seconds after the step starts (the deck's ?step=k&at=s,
      as `lesson.py shots --at`), in parallel, to build/motion/<sNN>_<k>_t<s>.png.
  motion.py compare <orig.csv> <repro.csv> --metric x1 --win t0,t1 [--path]
      The two progress curves of one motion on one clock: RMSE (0..1), time lag at 10/50/90% (repro − orig,
      seconds), span ratio. --path compares the distance travelled by the centroid (a moving dot).

Time on both sides is the original video's clock: give the reproduction's shots --start = the time its cue
step starts in the original (the narration line's start).
"""
import argparse
import concurrent.futures as cf
import csv
import glob
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

# CSS cubic-bezier control points. The first five are CSS keywords; the rest are the common named curves.
EASINGS = {
    'linear': (0, 0, 1, 1),
    'ease': (0.25, 0.1, 0.25, 1),
    'ease-in': (0.42, 0, 1, 1),
    'ease-out': (0, 0, 0.58, 1),
    'ease-in-out': (0.42, 0, 0.58, 1),
    'in-out-sine': (0.37, 0, 0.63, 1),
    'in-out-cubic': (0.65, 0, 0.35, 1),
    'in-out-quint': (0.83, 0, 0.17, 1),
    'out-cubic': (0.33, 1, 0.68, 1),
    'out-quint': (0.22, 1, 0.36, 1),
    'out-expo': (0.16, 1, 0.3, 1),
    'out-back': (0.34, 1.56, 0.64, 1),
    'in-cubic': (0.32, 0, 0.67, 0),
}
GRID = np.linspace(0, 1, 1001)


def bezier_table(x1, y1, x2, y2):
    """y of a CSS cubic-bezier at GRID x (Newton-free: sample the curve densely, then interpolate)."""
    s = np.linspace(0, 1, 4001)
    bx = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
    by = 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3
    return np.interp(GRID, bx, by)


TABLES = {name: bezier_table(*c) for name, c in EASINGS.items()}


def ease(name, u):
    return np.interp(np.clip(u, 0, 1), GRID, TABLES[name])


# ---------------------------------------------------------------- track

def frames_from_video(path, start, dur, fps, tmp):
    subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', str(path), '-t', str(dur), '-vf', 'fps=%g' % fps,
                    os.path.join(tmp, 'f_%05d.png')], check=True)
    return frames_from_folder(tmp, 'f_*.png', start, fps)


def frames_from_folder(folder, pattern, start, fps):
    """(time, file) for frames ..._t<s>.png (start + s) or ..._<n>.png (start + (n-1)/fps), sorted by time."""
    out = []
    for f in glob.glob(os.path.join(str(folder), pattern)):
        m = re.search(r'_t(\d+(?:\.\d+)?)\.png$', f)
        if m:
            out.append((round(start + float(m.group(1)), 4), f))
        elif m := re.search(r'(\d+)\.png$', f):
            out.append((round(start + (int(m.group(1)) - 1) / fps, 4), f))
    return sorted(out)


def measure(rgb, roi, color=None, tol=40, bright=None):
    """One frame (H×W×3 array): area (fraction of the frame), bbox x0,y0,x1,y1 and centroid cx,cy (fractions)
    of the pixels within `tol` of `color` (or with every channel >= `bright`) inside `roi` (x,y,w,h fractions),
    and lum, the mean brightness of the whole roi (0..1): a fade that a colour match only sees near full opacity.
    Fewer than 3 pixels = not visible: area 0 and empty coordinates (lum is always given)."""
    a = np.asarray(rgb, dtype=np.int16)[..., :3]
    h, w = a.shape[:2]
    x, y, rw, rh = roi
    X0, Y0, X1, Y1 = int(x * w), int(y * h), int((x + rw) * w), int((y + rh) * h)
    sub = a[Y0:Y1, X0:X1]
    mask = sub.min(axis=2) >= bright if bright is not None else np.abs(sub - np.array(color)).max(axis=2) <= tol
    lum = round(float(sub.mean()) / 255, 5) if sub.size else 0.0
    ys, xs = np.nonzero(mask)
    if len(xs) < 3:
        return dict(area=0.0, x0='', y0='', x1='', y1='', cx='', cy='', lum=lum)
    fx, fy = (lambda v: round((X0 + v) / w, 4)), (lambda v: round((Y0 + v) / h, 4))
    return dict(area=round(len(xs) / (w * h), 5), x0=fx(xs.min()), y0=fy(ys.min()), x1=fx(xs.max() + 1),
                y1=fy(ys.max() + 1), cx=fx(xs.mean()), cy=fy(ys.mean()), lum=lum)


def first_unseen(rows, metric):
    """True when the element is not visible in the first frame (area 0, or an empty coordinate)."""
    if not rows:
        return False
    return rows[0][metric] == '' or (metric == 'area' and float(rows[0]['area']) == 0)


def progress(rows, metric):
    """Times and 0..1 progress of `metric` from its start to its end value, each the median of the first / last
    3 frames so that one noisy end frame does not move the scale (give a window with still frames on both sides;
    a clip whose first frame has the element unseen, such as a reproduction's shots from 0 s, starts at its born value).
    A frame where the element is not visible counts as zero size: area 0; an edge sits where the box was born:
    on the opposite edge of the first visible box when that edge stays put (a bar growing right from x0 has
    x1 = x0 before it shows), on its centre when both edges move (scale from the centre); a centroid takes its
    first visible value."""
    t = np.array([r['t'] for r in rows], dtype=float)
    v = np.array([np.nan if r[metric] == '' else float(r[metric]) for r in rows])
    if np.isnan(v).all():
        return t, None
    seen = next(r for r in rows if r[metric] != '')
    opposite = {'x1': 'x0', 'x0': 'x1', 'y1': 'y0', 'y0': 'y1'}
    if metric == 'area':
        fill = 0.0
    elif metric in opposite:
        other = np.array([float(r[opposite[metric]]) for r in rows if r[opposite[metric]] != ''])
        own = v[~np.isnan(v)]
        both_move = np.ptp(other) > 0.25 * np.ptp(own) if np.ptp(own) > 0 else False
        fill = ((float(seen[metric]) + float(seen[opposite[metric]])) / 2 if both_move
                else float(seen[opposite[metric]]))
    else:
        fill = v[~np.isnan(v)][0]
    unseen_start = first_unseen(rows, metric)
    v[np.isnan(v)] = fill
    k = min(3, len(v))
    # an element unseen in the first frame starts exactly at its born value, even if it moves from frame 2 on
    v0 = fill if unseen_start else float(np.median(v[:k]))
    v1 = float(np.median(v[-k:]))
    if abs(v1 - v0) < 1e-9:
        return t, None
    return t, (v - v0) / (v1 - v0)


def fit(rows, metric, top=3, eps=0.02):
    """The CSS animation (easing, start, duration) whose whole curve best matches the progress of `metric`,
    and the moving span's t10/t50/t90. Give rows of ONE motion (a window around it)."""
    t, p = progress(rows, metric)
    if p is None or len(t) < 4:
        return None
    # noise level from the still ends: a jittery first or last frame must not stretch the moving span
    k = min(3, len(p))
    noise = max(float(np.max(np.abs(p[:k] - np.median(p[:k])))), float(np.max(np.abs(p[-k:] - np.median(p[-k:])))))
    tol = max(eps, 2 * noise)
    off_start = np.abs(p) > tol
    off_end = np.abs(p - 1) > tol
    if not off_start.any() or not off_end.any():
        return None
    i0 = max(int(np.nonzero(off_start)[0][0]) - 1, 0)
    i1 = min(int(np.nonzero(off_end)[0][-1]) + 1, len(t) - 1)
    if i1 <= i0:
        return None
    ts, te = t[i0], t[i1]
    span = te - ts
    q = np.clip(p, -0.2, 1.2)

    def at(level):
        j = np.nonzero(q[i0:i1 + 1] >= level)[0]
        return round(float((t[i0 + j[0]] - ts) / span), 2) if len(j) and span > 0 else None

    css = []
    for name in EASINGS:
        best = None
        for d in np.arange(max(span * 0.8, 0.05), span * 2.0 + 0.2, 0.01):
            for s0 in np.arange(ts - 0.3 * d, ts + 0.1, 0.01):
                e = float(np.sqrt(np.mean((ease(name, (t - s0) / d) - q) ** 2)))
                if best is None or e < best[0]:
                    best = (e, s0, d)
        css.append({'easing': name, 'start': round(float(best[1]), 3), 'dur': round(float(best[2]), 2),
                    'rmse': round(best[0], 4)})
    css.sort(key=lambda c: c['rmse'])
    return dict(css=css[:top], span_start=round(float(ts), 3), span_end=round(float(te), 3),
                span=round(float(span), 3), t10=at(0.1), t50=at(0.5), t90=at(0.9))


def cmd_track(a):
    from PIL import Image
    if not a.color and a.bright is None:
        sys.exit('give --color or --bright')
    color = tuple(int(a.color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)) if a.color else None
    roi = [float(v) for v in a.roi.split(',')]
    tmp = None
    try:
        if os.path.isdir(a.src):
            frames = frames_from_folder(a.src, a.pattern, a.start, a.fps)
        else:
            tmp = tempfile.mkdtemp(prefix='motion_')
            frames = frames_from_video(a.src, a.start, a.dur, a.fps, tmp)
        rows = []
        for t, f in frames:
            r = measure(Image.open(f).convert('RGB'), roi, color, a.tol, a.bright)
            r['t'] = t
            rows.append(r)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    keys = ['t', 'area', 'x0', 'y0', 'x1', 'y1', 'cx', 'cy', 'lum']
    if a.csv:
        with open(a.csv, 'w', newline='') as fh:
            wr = csv.DictWriter(fh, keys)
            wr.writeheader()
            wr.writerows(rows)
    if a.fit:
        if a.win:
            w0, w1 = (float(v) for v in a.win.split(','))
            rows = [r for r in rows if w0 <= r['t'] <= w1]
        print(a.fit, fit(rows, a.fit, a.top))
    elif not a.csv:
        wr = csv.DictWriter(sys.stdout, keys)
        wr.writeheader()
        wr.writerows(rows)


# ---------------------------------------------------------------- compare

def read_rows(path):
    rows = []
    for r in csv.DictReader(open(path)):
        r['t'] = float(r['t'])
        rows.append(r)
    return rows


def path_progress(rows):
    rows = [r for r in rows if r['cx'] != '']
    t = np.array([r['t'] for r in rows])
    x = np.array([float(r['cx']) * 16 for r in rows])  # 16:9 so a step right weighs as much as a step down
    y = np.array([float(r['cy']) * 9 for r in rows])
    d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    return t, (d / d[-1] if d[-1] > 0 else None), d[-1]


def compare(orig, repro, metric='x1', win=None, path=False):
    """RMSE between two progress curves on a 1/60 s grid, lag (repro − orig) at 10/50/90 %, span ratio."""
    if win:
        orig = [r for r in orig if win[0] <= r['t'] <= win[1]]
        repro = [r for r in repro if win[0] <= r['t'] <= win[1]]

    def curve(rows):
        if path:
            t, p, total = path_progress(rows)
            vals = total
        else:
            t, p = progress(rows, metric)
            vals = None
        # unseen in the first frame = born there, but only if it shows up near its start value: an element that
        # appears already half-way (a cut, or hidden by something else) is still a cut. A path starts at its
        # first visible frame and a centroid has no born value, so neither has an unseen start.
        unseen_start = not path and metric not in ('cx', 'cy') and first_unseen(rows, metric)
        appears_late = bool(unseen_start and p is not None and float(
            p[next(i for i, r in enumerate(rows) if not first_unseen([r], metric))]) > 0.25)
        if p is not None and (appears_late or max(0 if unseen_start else np.ptp(p[:3]), np.ptp(p[-3:])) > 0.04):
            raise ValueError('the window (or clip) cuts the motion: the first or last 3 frames are still moving, so '
                             '0%% and 100%% are wrong and the curves would agree by construction; widen --win so '
                             'that still frames come before and after the motion (metric %s)'
                             % ('path' if path else metric))
        if path:
            return t, p, vals
        vals = [float(r[metric]) for r in rows if r[metric] != '']
        return t, p, (max(vals) - min(vals)) if vals else 0

    to, po, so = curve(orig)
    tr, pr, sr = curve(repro)
    if po is None or pr is None:
        return None
    lo, hi = max(to[0], tr[0]), min(to[-1], tr[-1])
    if hi <= lo:
        raise ValueError('the two curves do not overlap in time (orig %.2f-%.2f s, repro %.2f-%.2f s): '
                         'track the reproduction with --start = its cue line start in the original'
                         % (to[0], to[-1], tr[0], tr[-1]))
    grid = np.arange(lo, hi, 1 / 60)
    rmse = float(np.sqrt(np.mean((np.interp(grid, to, po) - np.interp(grid, tr, pr)) ** 2)))

    def first(t, p, lv):
        j = np.nonzero(p >= lv)[0]
        return t[j[0]] if len(j) else np.nan

    lag = {lv: round(float(first(tr, pr, lv) - first(to, po, lv)), 3) for lv in (0.1, 0.5, 0.9)}
    return dict(rmse=round(rmse, 3), lag10=lag[0.1], lag50=lag[0.5], lag90=lag[0.9],
                span_ratio=round(float(sr / so), 2) if so else None)


def _moves(rows, metric, win, path):
    if win:
        rows = [r for r in rows if win[0] <= r['t'] <= win[1]]
    try:
        p = path_progress(rows)[1] if path else progress(rows, metric)[1]
    except (ValueError, StopIteration, IndexError):
        return False
    return p is not None


def cmd_compare(a):
    win = tuple(float(v) for v in a.win.split(',')) if a.win else None
    orig, repro = read_rows(a.orig), read_rows(a.repro)
    try:
        res = compare(orig, repro, a.metric, win, a.path)
    except ValueError as e:
        sys.exit('compare: %s' % e)
    if res is None:
        what = 'path' if a.path else a.metric
        sys.exit('compare: no motion to compare in %s of metric %s (it never changes, or is never visible in the '
                 'window): check --metric, --roi/--color of the track, and --win' % (
                     ' and '.join(n for n, rows in (('orig', orig), ('repro', repro)) if not _moves(rows, a.metric, win, a.path))
                     or 'orig or repro', what))
    print(res)


# ---------------------------------------------------------------- shots

def cmd_shots(a):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import lesson
    d = pathlib.Path(a.episode).resolve()
    deck = lesson.deck(d)
    names = [sd.name for sd in lesson.deck_pages(d)]
    if a.scene not in names:
        sys.exit('%s: no scene %s (have %s)' % (d, a.scene, ', '.join(names)))
    n = names.index(a.scene) + 1
    out = d / 'build' / 'motion'
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('%s_%d_t*.png' % (a.scene, a.step)):
        old.unlink()  # a re-run with another range must not leave frames that `track --pattern` would mix in
    count = int(round((a.to - a.frm) / a.every)) + 1
    times = [round(a.frm + i * a.every, 3) for i in range(count)]

    def one(s):
        f = out / ('%s_%d_t%s.png' % (a.scene, a.step, s))
        r = lesson.chrome('--window-size=1280,720', '--virtual-time-budget=5000', '--screenshot=' + str(f),
                          deck.as_uri() + '?thumb&step=%d&at=%s#%d' % (a.step, s, n))
        return f if r.returncode == 0 and f.exists() and f.stat().st_size > 0 else None

    with cf.ThreadPoolExecutor(a.j) as ex:
        made = list(ex.map(one, times))
    missing = [s for s, f in zip(times, made) if f is None]
    if missing:
        sys.exit('shots: Chrome made no picture at %s s (%d of %d); a curve with gaps is not a measurement'
                 % (', '.join(map(str, missing[:8])), len(missing), len(times)))
    print('%d shots in %s (%s_%d_t*.png)' % (len(made), out, a.scene, a.step))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('track', help='follow one element by colour, fit a CSS animation')
    p.add_argument('src', help='video file, or a folder of frames')
    p.add_argument('--start', type=float, default=0, help='video: where to start; folder: time of frame 1 / t0')
    p.add_argument('--dur', type=float, default=5, help='video: seconds to read')
    p.add_argument('--fps', type=float, default=30)
    p.add_argument('--pattern', default='*.png', help='folder: frame file glob')
    p.add_argument('--roi', default='0,0,1,1', help='x,y,w,h fractions of the frame')
    p.add_argument('--color', help='#rrggbb of the element')
    p.add_argument('--tol', type=int, default=40, help='max per-channel distance from --color')
    p.add_argument('--bright', type=int, help='instead of --color: every channel >= this (a white dot)')
    p.add_argument('--fit', help='column to fit: area, x0, y0, x1, y1, cx, cy, lum (fade)')
    p.add_argument('--win', help='t0,t1: fit only this window (one motion)')
    p.add_argument('--top', type=int, default=3, help='how many CSS fits to print')
    p.add_argument('--csv', help='write the per-frame table here')
    p.set_defaults(func=cmd_track)
    p = sub.add_parser('compare', help='original vs reproduction progress curves')
    p.add_argument('orig')
    p.add_argument('repro')
    p.add_argument('--metric', default='x1')
    p.add_argument('--win', help='t0,t1 on the original clock')
    p.add_argument('--path', action='store_true', help='progress = distance travelled by the centroid')
    p.set_defaults(func=cmd_compare)
    p = sub.add_parser('shots', help='dense screenshots of one scene step (headless Chrome)')
    p.add_argument('episode')
    p.add_argument('scene')
    p.add_argument('--step', type=int, default=1)
    p.add_argument('--from', dest='frm', type=float, default=0)
    p.add_argument('--to', type=float, default=2)
    p.add_argument('--every', type=float, default=1 / 30)
    p.add_argument('-j', type=int, default=8)
    p.set_defaults(func=cmd_shots)
    a = ap.parse_args(argv)
    a.func(a)


if __name__ == '__main__':
    main()
