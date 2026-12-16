"""Web player rules seen in a real browser.

The camera (.cam, concept-viz 4.8) follows the audio clock: right after a seek, or while paused, the
camera is where natural playback has it at that audio time (the previous step's transform eased towards this step's
over the .cam transition's duration). A synthetic lesson (one scene, silent WAV) in a temporary folder, served by the
app on a free local port, driven in headless Chrome with the player's own keys (l/j = 10 s, space = play/pause).
On a phone in landscape the controls never cover the slide and a tap brings them back (PlayerControls).
Skipped when Playwright or Google Chrome is not installed.

Run from the repo root:  .venv/bin/python -m unittest discover -s tests
"""
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

I = (1, 0, 0, 1, 0, 0)
S1 = (2, 0, 0, 2, -100, -50)
DUR = 0.8                     # the scene sets --cam-dur:.8s; base.css eases with --e-cam
CUES = [(0, 0), (5, 1), (10, 2), (20, 3), (25, 4), (25.3, 5)]
CAM = {0: I, 1: S1, 2: S1, 3: I, 4: S1, 5: S1}

SCENE = '''<section class="slide">
<style>
[data-sid=s01][data-step="1"] .cam,[data-sid=s01][data-step="2"] .cam,[data-sid=s01][data-step="4"] .cam,[data-sid=s01][data-step="5"] .cam{transform:translate(-100px,-50px) scale(2)}
</style>
<h2>camera</h2>
<div class="body"><div class="cam" style="--cam-dur:.8s;width:400px;height:200px"><p data-in="1">zoomed</p></div></div>
</section>'''


def bez(x, c=(.65, 0, .35, 1)):
    """CSS cubic-bezier(c) at x, by bisection on the curve parameter."""
    x1, y1, x2, y2 = c
    lo, hi = 0.0, 1.0
    for _ in range(60):
        s = (lo + hi) / 2
        if 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3 < x:
            lo = s
        else:
            hi = s
    s = (lo + hi) / 2
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3


def want(t):
    k = max(i for i, (c, _) in enumerate(CUES) if c <= t + 1e-3)
    while k > 0 and CAM[CUES[k - 1][1]] == CAM[CUES[k][1]]:      # a step with the same framing: the move goes on
        k -= 1
    if k == 0:
        return I
    e = bez(min(1.0, (t - CUES[k][0]) / DUR))
    a, b = CAM[CUES[k - 1][1]], CAM[CUES[k][1]]
    return tuple(x + (y - x) * e for x, y in zip(a, b))


def mat(s):
    return I if s == 'none' else tuple(float(x) for x in re.findall(r'-?[\d.e+-]+', s))


def make_lesson(d):
    les = d / 'cam'
    (les / 'scenes' / 's01').mkdir(parents=True)
    (les / 'build').mkdir()
    (les / 'scenes' / 's01' / 'scene.html').write_text(SCENE, encoding='utf-8')
    with wave.open(str(les / 'build' / 'audio.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        w.writeframes(b'\0\0' * 8000 * 30)
    L = {'id': 'cam', 'kind': 'theory', 'theme': 'linen', 'title': 'camera', 'short': 'camera', 'desc': '',
         'series': {'id': 'cam', 'title': 'camera', 'index': 1, 'total': 1}, 'created': '2026-12-17',
         'speakers': {'peri': {'name': '페리'}}, 'audio': 'build/audio.wav', 'duration': 30.0,
         'scenes': [{'id': 's01', 'title': 'camera', 'file': 'scenes/s01/scene.html', 'thumb': 'build/none.jpg',
                     't0': 0.0, 't1': 30.0, 'cues': [{'t': t, 'step': k} for t, k in CUES],
                     'lines': [{'who': 'peri', 'text': '카메라', 't0': 0.0, 't1': 29.0}]}]}
    (les / 'build' / 'lesson.json').write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8')


SRV = {}


def setUpModule():
    if sync_playwright is None:
        raise unittest.SkipTest('playwright not installed')
    SRV['tmp'] = tempfile.TemporaryDirectory()
    d = pathlib.Path(SRV['tmp'].name)
    make_lesson(d / 'lessons')
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    env = dict(os.environ, PERIPATO_DATA=str(d / 'lessons'), PERIPATO_SHARES=str(d / 'shares.json'),
               PERIPATO_SETTINGS=str(d / 'settings.json'))
    SRV['proc'] = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'peripato.app:app', '--app-dir', str(ROOT / 'server'),
                                    '--host', '127.0.0.1', '--port', str(port)], env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    SRV['base'] = f'http://127.0.0.1:{port}/'
    for _ in range(100):
        try:
            urllib.request.urlopen(SRV['base'] + 'api/lessons/cam', timeout=1); break
        except OSError:
            time.sleep(0.1)
    SRV['pw'] = sync_playwright().start()
    try:
        SRV['br'] = SRV['pw'].chromium.launch(channel='chrome', args=['--autoplay-policy=no-user-gesture-required'])
    except Exception as e:  # pragma: no cover
        tearDownModule()
        raise unittest.SkipTest('Google Chrome not available: %s' % str(e).splitlines()[0])


def tearDownModule():
    if SRV.get('br'):
        SRV['br'].close()
    if SRV.get('pw'):
        SRV['pw'].stop()
    if SRV.get('proc'):
        SRV['proc'].terminate(); SRV['proc'].wait(10)
    if SRV.get('tmp'):
        SRV['tmp'].cleanup()
    SRV.clear()


class PlayerCamera(unittest.TestCase):
    @property
    def base(self):
        return SRV['base']

    def setUp(self):
        self.pg = SRV['br'].new_page(viewport={'width': 1440, 'height': 900})

    def tearDown(self):
        self.pg.close()

    def open(self, t):
        self.pg.goto(f'{self.base}#/w/cam?t={t}&autoplay=0')
        self.pg.wait_for_function('() => { const a = document.querySelector("audio"); return a && a.readyState >= 2 && document.querySelector(".slide.cur .cam"); }')

    def cam(self, wait_ms=0):
        """(audio time, .cam matrix) on the next frame (the player draws on requestAnimationFrame)."""
        self.pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
        if wait_ms:
            self.pg.wait_for_timeout(wait_ms)
        t, tr = self.pg.evaluate('() => [document.querySelector("audio").currentTime, getComputedStyle(document.querySelector(".slide.cur .cam")).transform]')
        return t, mat(tr)

    def assertAt(self, wait_ms=0, t_exp=None):
        t, m = self.cam(wait_ms)
        if t_exp is not None:
            self.assertAlmostEqual(t, t_exp, places=2)
        w = want(t)
        for a, b, tol in zip(m, w, (.005, 1, 1, .005, .5, .5)):
            self.assertAlmostEqual(a, b, delta=tol, msg=f't={t:.3f} got {m} want {w}')
        return t, m

    def test_seek_lands_on_the_camera_of_that_time(self):
        self.open(0.3)
        self.pg.keyboard.press('l')                       # 10.3 s: step 2, same framing as step 1, no move
        self.assertAt(t_exp=10.3)
        self.pg.keyboard.press('l')                       # 20.3 s: 0.3 s into the move back to the full view
        _, m = self.assertAt(t_exp=20.3)
        self.assertTrue(1.2 < m[0] < 1.95, m)             # in between, not snapped to either end
        _, m2 = self.assertAt(wait_ms=600)                # paused: it stays there
        self.assertEqual(m, m2)
        self.pg.keyboard.press('j')                       # back to 10.3 s: zoomed, at once
        self.assertAt(t_exp=10.3)

    def test_opening_in_the_middle_of_a_move(self):
        self.open(5.3)
        _, m = self.assertAt(t_exp=5.3)
        self.assertTrue(1.05 < m[0] < 1.95, m)

    def test_a_step_with_the_same_framing_does_not_cut_the_move_short(self):
        self.open(25.5)                                   # step 5 (25.3 s) starts 0.3 s into the move of step 4
        _, m = self.assertAt(t_exp=25.5)
        self.assertTrue(1.05 < m[0] < 1.95, m)

    def test_a_review_shot_of_a_step_shows_its_framing(self):
        self.pg.goto(f'{self.base}#/w/cam?s=0&step=1&shot')
        self.pg.wait_for_function('() => { const a = document.querySelector("audio"); return a && a.readyState >= 2 && document.querySelector(".slide.cur .cam"); }')
        t, m = self.cam()
        self.assertLess(t, 5.1)                           # at the start of step 1, where the move only begins
        for a, b in zip(m, S1):
            self.assertAlmostEqual(a, b, delta=.01, msg=m)
        # the same link without &shot is for watching: the camera then moves on the audio clock as ever
        self.pg.close()
        self.pg = SRV['br'].new_page(viewport={'width': 1440, 'height': 900})
        self.pg.goto(f'{self.base}#/w/cam?s=0&step=1&autoplay=0')
        self.pg.wait_for_function('() => { const a = document.querySelector("audio"); return a && a.readyState >= 2 && document.querySelector(".slide.cur .cam"); }')
        self.assertAt()

    def test_pause_freezes_the_move(self):
        self.open(4.8)
        self.pg.keyboard.press(' ')
        self.pg.wait_for_function('() => document.querySelector("audio").currentTime >= 5.25', timeout=10000)
        self.pg.keyboard.press(' ')
        t, m = self.assertAt()
        self.assertLess(t, 5.8)                           # paused inside the 0.8 s move
        t2, m2 = self.assertAt(wait_ms=900)
        self.assertEqual((t, m), (t2, m2))



# where the controls sit while they show: (stage rect, rects of the visible controls) in CSS px
LAYOUT = """() => {
  const st = document.querySelector('#stage').getBoundingClientRect();
  const shown = e => e.offsetParent !== null && getComputedStyle(e).display !== 'none';
  const ctl = ['#bUp', '#bMore', '#bFull', '#bPlay', '#bRew', '#bFwd', '#prog', '#time', '#bigplay', '#topb .ttl', '#pPrev', '#pNext']
    .map(s => document.querySelector(s)).filter(shown).map(e => { const r = e.getBoundingClientRect(); return [e.id || e.className, r.left, r.top, r.right, r.bottom]; });
  return {stage: [st.left, st.top, st.right, st.bottom], ctl, watch: document.querySelector('#watch').className,
          paused: document.querySelector('audio').paused};
}"""


class PlayerControls(unittest.TestCase):
    """Phone landscape: the controls sit beside the stage and in its subtitle band, never over the slide's content
    (stage y 0-640), and a tap on the slide brings them back without pausing. PC keeps the overlay bars."""

    def page(self, **opt):
        ctx = SRV['br'].new_context(**opt)
        self.addCleanup(ctx.close)
        pg = ctx.new_page()
        pg.goto(f"{SRV['base']}#/w/cam?t=1")
        pg.wait_for_function('() => { const a = document.querySelector("audio"); return a && !a.paused && a.currentTime > 1.1; }')
        pg.wait_for_function('() => document.querySelector("#watch").classList.contains("idle")', timeout=8000)
        return pg

    def tap_middle(self, pg):
        x, y = pg.evaluate('() => { const r = document.querySelector("#stagebox").getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
        pg.touchscreen.tap(x, y)
        pg.wait_for_timeout(450)                          # past the double-tap window
        return pg.evaluate(LAYOUT)

    def test_phone_landscape_controls_beside_the_slide(self):
        # Galaxy S23+ landscape, and a narrower side bar (57 px) where the 52 px page arrows used to reach the slide
        for vp in ({'width': 832, 'height': 384}, {'width': 790, 'height': 380}):
            with self.subTest(vp=vp):
                self.landscape(vp)

    def landscape(self, vp):
        pg = self.page(viewport=vp, device_scale_factor=2, is_mobile=True, has_touch=True)
        g = self.tap_middle(pg)
        self.assertFalse(g['paused'], 'a tap on the slide must not pause')
        self.assertNotIn('idle', g['watch'].split(), 'a tap brings the controls back')
        self.assertIn('gut', g['watch'].split())
        l, t, r, b = g['stage']
        content_b = t + (b - t) * 640 / 720
        names = {c[0] for c in g['ctl']}
        self.assertTrue({'bUp', 'bPlay', 'bRew', 'bFwd', 'bMore', 'bFull', 'prog'} <= names, names)
        self.assertNotIn('bigplay', names)
        for n, cl, ct, cr, cb in g['ctl']:
            overlap = min(cr, r) - max(cl, l) > 0.5 and min(cb, content_b) - max(ct, t) > 0.5
            self.assertFalse(overlap, f'{n} {(cl, ct, cr, cb)} covers the slide {(l, t, r, content_b)}')
        pg.wait_for_function('() => document.querySelector("#watch").classList.contains("idle")', timeout=5000)

    def test_pc_keeps_the_overlay(self):
        pg = self.page(viewport={'width': 1440, 'height': 900})
        pg.mouse.move(700, 400); pg.mouse.move(710, 400)
        g = pg.evaluate(LAYOUT)
        self.assertNotIn('gut', g['watch'].split())
        self.assertNotIn('idle', g['watch'].split(), 'moving the mouse shows the controls')
        self.assertIn('ttl', {c[0] for c in g['ctl']})


if __name__ == '__main__':
    unittest.main()
