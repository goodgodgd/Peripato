"""Web player rules seen in a real browser.

The camera (.cam, concept-viz 4.8) follows the audio clock: right after a seek, or while paused, the
camera is where natural playback has it at that audio time (the previous step's transform eased towards this step's
over the .cam transition's duration). A synthetic lesson (one scene, silent WAV) in a temporary folder, served by the
app on a free local port, driven in headless Chrome with the player's own keys (l/j = 10 s, space = play/pause).
On a phone in landscape the controls never cover the slide and a tap brings them back (PlayerControls), also beside a
notch (a simulated safe-area inset). In phone portrait the stage is shown at a readable scale and pans to what the
current step brings in (PlayerPortrait). The takeaway card waits until the finished picture has been seen clear, and a
link that changes only the hash goes to its page and step, or opens another lesson; reopening resumes unless the lesson
was finished (PlayerLinks, a second two-page lesson and a third, wide). What opens over the watch view (the menu,
the page list, a quiz, the end card) closes in a fixed order and takes the keys while open (PlayerLayers, a fourth lesson).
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


# a two-page lesson. Page 1: what step 1 brings in sits at stage x 900-1100, step 2's at 100-300; its takeaway was
# packaged at the last step's start (5 s), so the card waits until 5 + 3.5 s. Page 2: its last step (26 s) comes too
# late for the 3.5 s hold, so the card still keeps 3 s before the page end (30 s): from 27 s.
BOX = '<div data-in="{k}" style="position:absolute;left:{x}px;top:300px;width:200px;height:100px">step {k}</div>'
TWO = ['<section class="slide"><h2>one</h2>' + BOX.format(k=1, x=900) + BOX.format(k=2, x=100) + '</section>',
       '<section class="slide"><h2>two</h2>' + BOX.format(k=1, x=100) + BOX.format(k=2, x=500) + '</section>']
TWO_CUES = [[(0, 0), (2, 1), (5, 2)], [(15, 0), (20, 1), (26, 2)]]
# a third lesson. Page 1: step 1 brings in a line and, by the scene's per-step CSS ([data-step="1"]), colours the title.
# Page 2 has no steps; its takeaway was packaged at 16 s and shows from then.
WIDE = ['<section class="slide"><style>[data-sid=s01][data-step="1"] h2{color:rgb(200,0,0)}</style><h2>wide</h2>'
        '<div data-in="1" style="position:absolute;left:140px;top:300px;width:1000px;height:60px">a long line</div></section>',
        '<section class="slide"><h2>plain</h2><p>no steps</p></section>']
# a 10 s motion that starts with step 1 ([data-play="1"], concept-viz 4.7)
MOTION = ('<section class="slide"><style>@keyframes s02-grow{from{width:0}to{width:1000px}}</style><h2>after</h2>'
          '<div data-play="1"><i id="mv" style="display:block;height:20px;animation:s02-grow 10s linear both"></i></div></section>')
LONG = '이 줄은 자막이 세 줄이 넘을 만큼 아주 길게 이어지는 문장인데, 휴대폰 세로 화면에서도 아래의 강의 제목을 덮지 않아야 합니다.'


def write_lesson(les, lid, scenes):
    for sc in scenes:
        (les / 'scenes' / sc['id']).mkdir(parents=True)
        (les / 'scenes' / sc['id'] / 'scene.html').write_text(sc.pop('html'), encoding='utf-8')
    (les / 'build').mkdir()
    with wave.open(str(les / 'build' / 'audio.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        w.writeframes(b'\0\0' * 8000 * 30)
    L = {'id': lid, 'kind': 'theory', 'theme': 'linen', 'title': lid, 'short': lid, 'desc': '',
         'series': {'id': lid, 'title': lid, 'index': 1, 'total': 1}, 'created': '2026-12-17',
         'speakers': {'peri': {'name': '페리'}}, 'audio': 'build/audio.wav', 'duration': 30.0, 'scenes': scenes}
    (les / 'build' / 'lesson.json').write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8')


def make_lesson(d):
    write_lesson(d / 'cam', 'cam', [{'id': 's01', 'title': 'camera', 'file': 'scenes/s01/scene.html', 'thumb': 'build/none.jpg',
                                     't0': 0.0, 't1': 30.0, 'cues': [{'t': t, 'step': k} for t, k in CUES], 'html': SCENE,
                                     'lines': [{'who': 'peri', 'text': '카메라', 't0': 0.0, 't1': 29.0}]}])
    write_lesson(d / 'two', 'two', [{'id': f's0{i + 1}', 'title': f'page {i + 1}', 'file': f'scenes/s0{i + 1}/scene.html',
                                     'thumb': 'build/none.jpg', 't0': 15.0 * i, 't1': 15.0 * (i + 1), 'html': TWO[i],
                                     'cues': [{'t': t, 'step': k} for t, k in TWO_CUES[i]],
                                     'takeaway': f'기억할 것 {i + 1}', 'takeaway_t': TWO_CUES[i][-1][0],
                                     'lines': [{'who': 'peri', 'text': LONG, 't0': 15.0 * i, 't1': 15.0 * i + 14}]}
                                    for i in range(2)])
    write_lesson(d / 'wide', 'wide', [
        {'id': 's01', 'title': 'wide', 'file': 'scenes/s01/scene.html', 'thumb': 'build/none.jpg', 't0': 0.0, 't1': 15.0,
         'html': WIDE[0], 'cues': [{'t': 0.0, 'step': 0}, {'t': 2.0, 'step': 1}],
         'lines': [{'who': 'peri', 'text': '긴 줄', 't0': 0.0, 't1': 14.0}]},
        {'id': 's02', 'title': 'plain', 'file': 'scenes/s02/scene.html', 'thumb': 'build/none.jpg', 't0': 15.0, 't1': 30.0,
         'html': WIDE[1], 'cues': [{'t': 15.0, 'step': 0}], 'takeaway': '단계 없는 쪽', 'takeaway_t': 16.0,
         'lines': [{'who': 'peri', 'text': '단계 없음', 't0': 15.0, 't1': 29.0}]}])
    # a fourth lesson with a quiz: page 1 (0-10 s) asks it at 9 s (the right choice is the second), its takeaway shows
    # from 5 s; page 2 runs to the end (30 s), and its step 1 (12 s) starts a motion (MOTION)
    write_lesson(d / 'quiz', 'quiz', [
        {'id': 's01', 'title': 'asked', 'file': 'scenes/s01/scene.html', 'thumb': 'build/none.jpg', 't0': 0.0, 't1': 10.0,
         'html': '<section class="slide"><h2>asked</h2></section>', 'cues': [{'t': 0.0, 'step': 0}],
         'takeaway': '퀴즈 전', 'takeaway_t': 5.0,
         'quiz': {'q': '어느 것?', 'choices': ['하나', '둘', '셋'], 'answer': 1, 'why': '둘이니까'}, 'quiz_t': 9.0,
         'lines': [{'who': 'peri', 'text': '묻기 전', 't0': 0.0, 't1': 9.0}]},
        {'id': 's02', 'title': 'after', 'file': 'scenes/s02/scene.html', 'thumb': 'build/none.jpg', 't0': 10.0, 't1': 30.0,
         'html': MOTION, 'cues': [{'t': 10.0, 'step': 0}, {'t': 12.0, 'step': 1}],
         'lines': [{'who': 'peri', 'text': '묻고 나서', 't0': 10.0, 't1': 29.0}]}])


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
        # the same link without &shot is for watching: the camera then moves on the audio clock as ever, whether only
        # the hash changes (same page) or the link opens in a fresh page
        self.pg.evaluate('() => { location.hash = "#/w/cam?s=0&step=1&autoplay=0"; }')
        self.pg.wait_for_timeout(200)
        t, _ = self.assertAt()
        self.assertLess(t, 5.1)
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
  return {stage: [st.left, st.top, st.right, st.bottom], ctl, vw: innerWidth, watch: document.querySelector('#watch').className,
          paused: document.querySelector('audio').paused};
}"""


class PlayerControls(unittest.TestCase):
    """Phone landscape: the controls sit beside the stage and in its subtitle band, never over the slide's content
    (stage y 0-640), except the big ▶/⏸ in its middle, and a tap on the slide brings them back without pausing.
    PC keeps the overlay bars."""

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
        # Galaxy S23+ landscape, a narrower side bar (57 px) where the 52 px page arrows used to reach the slide, and a
        # bar of exactly 52 px (a 44 px button, a 4 px gap on each side): still room for the controls beside the slide
        for vp in ({'width': 832, 'height': 384}, {'width': 790, 'height': 380}, {'width': 744, 'height': 360}):
            with self.subTest(vp=vp):
                self.landscape(vp)

    def test_phone_landscape_beside_a_notch(self):
        # a 40 px safe-area inset (simulated with --sa-l / --sa-r, app.css .saprobe) on the left, or on the right when
        # the phone is turned the other way: the side buttons stay off the stage and out of the inset; at 790 px the
        # bars are too narrow for it, so the stage shrinks
        for side in ('l', 'r'):
            for vp in ({'width': 832, 'height': 384}, {'width': 790, 'height': 380}):
                with self.subTest(vp=vp, side=side):
                    self.landscape(vp, inset=40, side=side)

    def landscape(self, vp, inset=0, side='l'):
        pg = self.page(viewport=vp, device_scale_factor=2, is_mobile=True, has_touch=True)
        if inset:
            pg.evaluate(f'() => document.documentElement.style.setProperty("--sa-{side}", "{inset}px")')
            pg.set_viewport_size({'width': vp['width'] + 1, 'height': vp['height']}); pg.wait_for_timeout(100)
            pg.set_viewport_size(vp); pg.wait_for_timeout(100)
        g = self.tap_middle(pg)
        self.assertFalse(g['paused'], 'a tap on the slide must not pause')
        self.assertNotIn('idle', g['watch'].split(), 'a tap brings the controls back')
        self.assertIn('gut', g['watch'].split())
        l, t, r, b = g['stage']
        content_b = t + (b - t) * 640 / 720
        names = {c[0] for c in g['ctl']}
        self.assertTrue({'bUp', 'bPlay', 'bRew', 'bFwd', 'bMore', 'bFull', 'prog'} <= names, names)
        self.assertIn('bigplay', names, 'a tap shows the big ▶/⏸ in the middle while playing')
        self.assertBigPlayCentred(g)
        for n, cl, ct, cr, cb in g['ctl']:
            if n == 'bigplay':                            # over the slide on purpose, and only while the controls show
                continue
            overlap = min(cr, r) - max(cl, l) > 0.5 and min(cb, content_b) - max(ct, t) > 0.5
            self.assertFalse(overlap, f'{n} {(cl, ct, cr, cb)} covers the slide {(l, t, r, content_b)}')
            if n not in ('prog', 'time'):                 # the side buttons: also clear of the stage's band, and of the inset
                self.assertFalse(min(cr, r) - max(cl, l) > 0.5, f'{n} {(cl, cr)} reaches the stage {(l, r)}')
                if side == 'l':
                    self.assertGreaterEqual(cl, inset - 0.5, f'{n} {(cl, cr)} under the {inset} px inset')
                else:
                    self.assertLessEqual(cr, vp['width'] - inset + 0.5, f'{n} {(cl, cr)} under the {inset} px inset')
        pg.wait_for_function('() => document.querySelector("#watch").classList.contains("idle")', timeout=5000)

    def assertBigPlayCentred(self, g):
        l, t, r, b = g['stage']
        l, r = max(l, 0), min(r, g['vw'])                 # the part on screen (portrait zoom clips the sides)
        bl, bt, br, bb = next(c[1:] for c in g['ctl'] if c[0] == 'bigplay')
        self.assertAlmostEqual((bl + br) / 2, (l + r) / 2, delta=1)
        self.assertAlmostEqual((bt + bb) / 2, (t + b) / 2, delta=1)

    def bigplay_opacity(self, pg):
        pg.wait_for_timeout(400)                          # past its .25 s fade
        return float(pg.evaluate('() => getComputedStyle(document.querySelector("#bigplay")).opacity'))

    def test_phone_portrait_big_play_while_playing(self):
        # Galaxy S23+ portrait: a tap on the slide shows the big ⏸ in its middle without pausing; it goes when the
        # controls go idle
        pg = self.page(viewport={'width': 384, 'height': 832}, device_scale_factor=2, is_mobile=True, has_touch=True)
        g = self.tap_middle(pg)
        self.assertFalse(g['paused'], 'a tap on the slide must not pause')
        self.assertIn('bigplay', {c[0] for c in g['ctl']})
        self.assertBigPlayCentred(g)
        self.assertEqual(self.bigplay_opacity(pg), 1)
        pg.wait_for_function('() => document.querySelector("#watch").classList.contains("idle")', timeout=5000)
        self.assertEqual(self.bigplay_opacity(pg), 0)

    def test_pc_keeps_the_overlay(self):
        pg = self.page(viewport={'width': 1440, 'height': 900})
        pg.mouse.move(700, 400); pg.mouse.move(710, 400)
        g = pg.evaluate(LAYOUT)
        self.assertNotIn('gut', g['watch'].split())
        self.assertNotIn('idle', g['watch'].split(), 'moving the mouse shows the controls')
        self.assertIn('ttl', {c[0] for c in g['ctl']})


def ready(pg):
    pg.wait_for_function('() => { const a = document.querySelector("audio"); return a && a.readyState >= 2 && document.querySelector(".slide.cur"); }')
    pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')


STATE = """() => ({t: document.querySelector('audio').currentTime, page: [...document.querySelectorAll('#stage > .slide')].findIndex(s => s.classList.contains('cur')),
  step: document.querySelector('.slide.cur').dataset.step, tk: !document.querySelector('#tk').hidden})"""


class PlayerLinks(unittest.TestCase):
    def setUp(self):
        self.pg = SRV['br'].new_page(viewport={'width': 1440, 'height': 900})

    def tearDown(self):
        self.pg.close()

    def at(self, q, fresh=True, lid='two'):
        if fresh:
            self.pg.goto('about:blank')
            self.pg.goto(f"{SRV['base']}#/w/{lid}?{q}&autoplay=0")
        else:
            self.pg.evaluate(f'() => {{ location.hash = "#/w/{lid}?{q}&autoplay=0"; }}')
        ready(self.pg)
        return self.pg.evaluate(STATE)

    def test_a_hash_change_goes_to_its_page_and_step(self):
        g = self.at('s=0&step=1')
        self.assertEqual((g['page'], g['step']), (0, '1'))
        g = self.at('s=1&step=2', fresh=False)            # same lesson, only the hash changes
        self.assertEqual((g['page'], g['step']), (1, '2'))
        self.assertAlmostEqual(g['t'], 26.01, places=2)
        g = self.at('t=3', fresh=False)
        self.assertEqual((g['page'], g['step']), (0, '1'))
        self.assertAlmostEqual(g['t'], 3, places=2)

    def test_a_hash_link_to_another_lesson_opens_it(self):
        self.at('s=1&step=1')
        self.pg.evaluate('() => { location.hash = "#/w/wide?t=4&autoplay=0"; }')
        self.pg.wait_for_function('() => document.querySelector(".slide.cur h2")?.textContent === "wide"', timeout=5000)
        ready(self.pg)
        g = self.pg.evaluate(STATE)
        self.assertEqual((g['page'], g['step']), (0, '1'))
        self.assertAlmostEqual(g['t'], 4, places=2)

    def test_reopening_resumes_unless_finished(self):
        # what this device saved before (pp:prog:<lesson>, written when the viewer leaves): nothing -> the start;
        # stopped at 10 s -> 2 s before it; watched to the end -> the start again
        def reopen(p):
            self.pg.goto('about:blank')
            self.pg.goto(SRV['base'])
            self.pg.evaluate('p => p ? localStorage.setItem("pp:prog:two", JSON.stringify(p)) : localStorage.removeItem("pp:prog:two")', p)
            self.pg.goto(f"{SRV['base']}#/w/two?autoplay=0")
            ready(self.pg)
            return self.pg.evaluate(STATE)['t']
        self.assertAlmostEqual(reopen(None), 0, places=2)
        self.assertAlmostEqual(reopen({'t': 10, 'dur': 30, 'done': False}), 8, places=2)
        self.assertAlmostEqual(reopen({'t': 29, 'dur': 30, 'done': True}), 0, places=2)

    def test_takeaway_waits_for_the_clear_picture(self):
        # page 1: the last step at 5 s, takeaway_t 5 s -> the card from 8.5 s
        for t, on in ((5.2, False), (8.3, False), (8.7, True)):
            with self.subTest(t=t):
                self.assertEqual(self.at(f't={t}')['tk'], on)
        # page 2: the last step at 26 s, page end 30 s -> the card keeps 3 s: from 27 s
        for t, on in ((26.8, False), (27.2, True)):
            with self.subTest(t=t):
                self.assertEqual(self.at(f't={t}')['tk'], on)
        # a page without steps has no picture to wait for: the card shows at its packaged time (16 s)
        for t, on in ((15.5, False), (16.5, True)):
            with self.subTest(t=t):
                self.assertEqual(self.at(f't={t}', lid='wide')['tk'], on)


PORTRAIT = """() => {
  const st = document.querySelector('#stage'), m = new DOMMatrix(getComputedStyle(st).transform), box = document.querySelector('#stagebox').getBoundingClientRect();
  const r = s => { const e = document.querySelector(s); if(!e || e.offsetParent === null) return null; const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  return {scale: m.a, x: m.e, box: [box.left, box.top, box.right, box.bottom], arrows: [r('#pPrev'), r('#pNext')], row: [r('#cPrev'), r('#cNext'), r('#bZoom')],
          cc: r('#ccln2'), title: r('.below .lt'), watch: document.querySelector('#watch').className};
}"""


class PlayerPortrait(unittest.TestCase):
    """Phone portrait (Galaxy S23+, 384x832): 확대 보기 shows the stage at scale 0.5 (the themes' smallest text, 22 stage
    px, at 11 CSS px) and pans to what the step brings in, on the audio clock; the toggle goes back to fit-to-width.
    Page arrows sit in the controls row and the subtitle never covers the title below it."""

    def setUp(self):
        self.ctx = SRV['br'].new_context(viewport={'width': 384, 'height': 832}, device_scale_factor=2, is_mobile=True, has_touch=True)
        self.pg = self.ctx.new_page()

    def tearDown(self):
        self.ctx.close()

    def at(self, q, lid='two'):
        self.pg.goto('about:blank')
        self.pg.goto(f"{SRV['base']}#/w/{lid}?{q}&autoplay=0")
        ready(self.pg)
        return self.pg.evaluate(PORTRAIT)

    def test_zoom_pans_to_the_step(self):
        g = self.at('t=1')                                # step 0: the left edge
        self.assertAlmostEqual(g['scale'], 0.5, places=3)
        self.assertAlmostEqual(g['x'], 0, delta=0.5)
        self.assertAlmostEqual(g['box'][3] - g['box'][1], 360, delta=1)   # full stage height
        g = self.at('t=4')                                # step 1 (900-1100): the window (768 stage px) at its right end
        self.assertAlmostEqual(g['x'], -512 * 0.5, delta=0.5)
        g = self.at('t=2.25')                             # 0.25 s into the 0.5 s move: half way (eased)
        self.assertAlmostEqual(g['x'], -256 * 0.5, delta=1)
        g = self.at('t=6')                                # step 2 (100-300): back to the left edge
        self.assertAlmostEqual(g['x'], 0, delta=0.5)
        g = self.at('t=21')                               # page 2, step 1 (100-300)
        self.assertAlmostEqual(g['x'], 0, delta=0.5)
        g = self.at('t=27')                               # page 2, step 2 (500-700): centred, 600 - 384
        self.assertAlmostEqual(g['x'], -216 * 0.5, delta=0.5)

    def test_a_review_shot_of_a_step_shows_where_the_window_goes(self):
        g = self.at('s=0&step=1&shot')                    # at the start of step 1, the move done: the right end
        self.assertAlmostEqual(g['x'], -512 * 0.5, delta=0.5)

    def test_the_scenes_per_step_css_holds_while_zoomed(self):
        self.at('t=4', lid='wide')                        # step 1 colours the title (measuring the pan must not undo it)
        self.assertEqual(self.pg.evaluate('() => getComputedStyle(document.querySelector(".slide.cur h2")).color'), 'rgb(200, 0, 0)')

    def test_a_small_landscape_window_shows_the_whole_stage(self):
        self.pg.set_viewport_size({'width': 600, 'height': 340})   # narrower than 1280 x 0.5, but not portrait
        g = self.at('t=4')
        self.assertNotIn('pz', g['watch'].split())
        self.assertLessEqual(1280 * g['scale'], 600 + 0.5)
        self.assertAlmostEqual(g['box'][2] - g['box'][0], 600, delta=1)

    def test_toggle_fits_the_width_and_is_remembered(self):
        self.at('t=4')
        self.pg.click('#bZoom')
        self.pg.wait_for_timeout(200)
        g = self.pg.evaluate(PORTRAIT)
        self.assertAlmostEqual(g['scale'], 0.3, places=3)
        self.assertAlmostEqual(g['x'], 0, delta=0.5)
        self.assertNotIn('pz', g['watch'].split())
        g = self.at('t=4')                                # remembered on this device
        self.assertAlmostEqual(g['scale'], 0.3, places=3)
        self.pg.click('#bZoom')
        self.pg.wait_for_timeout(200)
        self.assertAlmostEqual(self.pg.evaluate(PORTRAIT)['scale'], 0.5, places=3)

    def test_arrows_in_the_row_and_subtitle_above_the_title(self):
        g = self.at('t=4')
        self.assertEqual(g['arrows'], [None, None], 'no page arrows over the stage')
        self.assertTrue(all(g['row']), g['row'])
        for b in g['row']:
            self.assertGreaterEqual(b[1], g['box'][3] - 0.5, f'{b} is not below the stage {g["box"]}')
        self.assertIsNotNone(g['cc'])
        self.assertLessEqual(g['cc'][3], g['title'][1] + 0.5, f'subtitle {g["cc"]} over the title {g["title"]}')

    def test_row_arrows_turn_the_page_and_stop_at_the_ends(self):
        self.at('t=4')
        ends = lambda: self.pg.evaluate('() => [document.querySelector("#cPrev").disabled, document.querySelector("#cNext").disabled]')
        self.assertEqual(ends(), [True, False])           # first page: nothing before it
        self.pg.click('#cNext')
        self.pg.wait_for_timeout(100)
        self.assertEqual(self.pg.evaluate(STATE)['page'], 1)
        self.assertEqual(ends(), [False, True])           # last page: nothing after it


    def test_turning_subtitles_off_and_on_frees_and_restores_their_room(self):
        self.at('t=4')
        box = lambda: self.pg.evaluate('() => { const r = document.querySelector(".ccbox").getBoundingClientRect(); '
                                       'return [r.height, document.querySelector("#ccln2").textContent]; }')
        h, txt = box()
        self.assertGreater(h, 40)
        self.pg.keyboard.press('c')                       # subtitles off: no blank room left behind
        self.pg.wait_for_timeout(100)
        self.assertEqual(box()[0], 0)
        self.pg.keyboard.press('c')                       # and on again: the room and the line come back
        self.pg.wait_for_timeout(100)
        self.assertEqual(box(), [h, txt])


LAYERS = """() => ({menu: !!document.querySelector('.menu'), ov: !!document.querySelector('.ov'), quiz: !!document.querySelector('#quiz'),
          end: !!document.querySelector('#endcard'), tk: !document.querySelector('#tk').hidden,
          paused: document.querySelector('#audio').paused, idle: document.querySelector('#watch').classList.contains('idle'),
          hash: location.hash, t: document.querySelector('#audio').currentTime})"""


class PlayerLayers(unittest.TestCase):
    """What opens over the watch view: the top-bar menu, the page list, a quiz at a page end, the end card.
    Escape closes the menu first, then the page list, and only then leaves; a quiz pauses the audio and takes
    the keys; the controls do not hide while the menu or the page list is open."""

    def setUp(self):
        self.pg = SRV['br'].new_page(viewport={'width': 1440, 'height': 900})

    def tearDown(self):
        self.pg.close()

    def open(self, q, lid='quiz'):
        self.pg.goto('about:blank')
        self.pg.goto(f"{SRV['base']}#/w/{lid}?{q}&autoplay=0")
        ready(self.pg)

    def state(self):
        self.pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
        return self.pg.evaluate(LAYERS)

    def key(self, k):
        self.pg.keyboard.press(k)
        self.pg.wait_for_timeout(50)
        return self.state()

    def test_escape_closes_the_menu_then_the_page_list_then_leaves(self):
        self.open('t=1')
        self.pg.click('#bMore')
        self.assertTrue(self.state()['menu'])
        g = self.key('Escape')                                # the menu closes; the watch view stays
        self.assertEqual((g['menu'], g['hash'].startswith('#/w/quiz')), (False, True))
        self.pg.click('#bMore')
        self.pg.click('.menu [data-act=ov]')                  # the menu's page list: the menu closes, the list opens
        g = self.state()
        self.assertEqual((g['menu'], g['ov']), (False, True))
        g = self.key('Escape')
        self.assertEqual((g['ov'], g['hash'].startswith('#/w/quiz')), (False, True))
        self.pg.click('#bMore')
        g = self.key('g')                                     # g over the menu: the menu makes way for the list
        self.assertEqual((g['menu'], g['ov']), (False, True))
        self.assertFalse(self.key('g')['ov'])                 # g again closes the list
        self.pg.keyboard.press('Escape')                      # nothing open: Escape leaves
        self.pg.wait_for_function('() => !location.hash.startsWith("#/w/")', timeout=5000)

    def test_the_menu_closes_on_a_tap_outside_or_on_its_button(self):
        self.open('t=1')
        self.pg.click('#bMore')
        self.pg.click('#bMore')
        self.assertFalse(self.state()['menu'])
        self.pg.click('#bMore')
        self.pg.mouse.click(700, 450)
        self.assertFalse(self.state()['menu'])

    def test_controls_stay_while_the_menu_is_open(self):
        self.open('t=1')
        self.pg.evaluate('() => document.querySelector("#audio").play()')
        self.pg.click('#bMore')
        self.pg.wait_for_timeout(3300)                       # the idle timer is 2.8 s
        g = self.state()
        self.assertEqual((g['paused'], g['menu'], g['idle']), (False, True, False))
        self.key('Escape')
        self.pg.mouse.move(700, 300)
        self.pg.wait_for_timeout(3300)
        self.assertTrue(self.state()['idle'])

    def test_a_quiz_stops_at_the_page_end_and_takes_the_keys(self):
        self.open('t=8.5')                                    # page 1's quiz is asked at 9 s
        self.pg.evaluate('() => document.querySelector("#audio").play()')
        self.pg.wait_for_function('() => !!document.querySelector("#quiz")', timeout=5000)
        g = self.state()
        self.assertEqual((g['quiz'], g['paused'], g['tk']), (True, True, False))   # the takeaway card makes way
        g = self.key('g')                                     # keys go to the quiz, not to the page list
        self.assertEqual((g['quiz'], g['ov']), (True, False))
        self.key('2')
        self.assertIn('정답입니다', self.pg.inner_text('#quiz .qfb'))
        g = self.key('Enter')
        self.assertEqual((g['quiz'], g['paused']), (False, False))

    def test_escape_skips_an_unanswered_quiz(self):
        self.open('t=8.5')
        self.pg.evaluate('() => document.querySelector("#audio").play()')
        self.pg.wait_for_function('() => !!document.querySelector("#quiz")', timeout=5000)
        g = self.key('Escape')
        self.assertEqual((g['quiz'], g['paused'], g['hash'].startswith('#/w/quiz')), (False, False, True))

    def test_a_quiz_is_asked_only_while_playing_with_quizzes_on(self):
        self.open('t=8.5')                                    # paused: a seek over the quiz time asks nothing
        self.pg.evaluate('() => { location.hash = "#/w/quiz?t=9.5&autoplay=0"; }')
        self.pg.wait_for_timeout(400)
        self.assertFalse(self.state()['quiz'])
        self.open('t=8.5')
        self.key('q')                                         # quizzes off: playing over the quiz time goes on
        self.pg.evaluate('() => document.querySelector("#audio").play()')
        self.pg.wait_for_function('() => document.querySelector("#audio").currentTime > 9.4', timeout=5000)
        g = self.state()
        self.assertEqual((g['quiz'], g['paused']), (False, False))

    def test_turning_the_page_drops_an_open_quiz(self):
        self.open('t=8.5')
        self.pg.evaluate('() => document.querySelector("#audio").play()')
        self.pg.wait_for_function('() => !!document.querySelector("#quiz")', timeout=5000)
        self.pg.evaluate('() => { location.hash = "#/w/quiz?s=1&autoplay=0"; }')
        self.pg.wait_for_function('() => !document.querySelector("#quiz")', timeout=5000)
        self.assertFalse(self.state()['quiz'])

    def test_the_end_card_and_play_again(self):
        self.open('t=8.5')
        self.pg.evaluate('() => document.querySelector("#audio").play()')
        self.pg.wait_for_function('() => !!document.querySelector("#quiz")', timeout=5000)
        self.key('2')
        self.key('Enter')
        self.pg.evaluate('() => { location.hash = "#/w/quiz?t=29.3"; }')
        self.pg.wait_for_function('() => !!document.querySelector("#endcard")', timeout=5000)
        self.assertIn('퀴즈 1개 중 1개 정답', self.pg.inner_text('#endcard'))
        self.pg.click('#eOv')                                 # the end card's page list
        g = self.state()
        self.assertEqual((g['end'], g['ov']), (False, True))
        self.key('Escape')
        self.pg.evaluate('() => { location.hash = "#/w/quiz?t=29.4"; document.querySelector("#audio").play(); }')
        self.pg.wait_for_function('() => !!document.querySelector("#endcard")', timeout=5000)
        self.pg.click('#eAgain')
        g = self.state()
        self.assertEqual((g['end'], g['paused']), (False, False))
        self.assertLess(g['t'], 2)

    def test_playing_again_by_key_drops_the_end_card(self):
        self.open('t=29.3')
        self.pg.evaluate('() => document.querySelector("#audio").play()')
        self.pg.wait_for_function('() => !!document.querySelector("#endcard")', timeout=5000)
        g = self.key(' ')                                     # space plays (from the start): the end card goes
        self.assertEqual((g['end'], g['paused']), (False, False))


class PlayerMotion(unittest.TestCase):
    """A scene's CSS animation runs on the audio clock from the cue of its [data-play] step."""

    def test_a_motion_starts_at_its_steps_cue(self):
        pg = SRV['br'].new_page(viewport={'width': 1440, 'height': 900})
        self.addCleanup(pg.close)
        for t, ms in ((11, 0), (13.5, 1500), (16, 4000)):
            with self.subTest(t=t):
                pg.goto('about:blank')
                pg.goto(f"{SRV['base']}#/w/quiz?t={t}&autoplay=0")
                ready(pg)
                got = pg.evaluate('() => document.querySelector("#mv").getAnimations()[0].currentTime')
                self.assertAlmostEqual(got, ms, delta=30)


# Wraps the lesson.json the player fetches (api/lessons/<id>) in a Proxy that notes every field read, as
# "place|field" with the places of LESSON_JSON (scenes[].lines[], speakers.*, ...). The player's own caches (_x) and
# what JS itself asks (then, length, array methods) are not fields.
RECORD_READS = """(() => {
  const reads = window.__reads = new Set(), made = new WeakMap(), skip = new Set(['then', 'toJSON', 'length']);
  const wrap = (v, at) => {
    if(v === null || typeof v !== 'object') return v;
    if(made.has(v)) return made.get(v);
    const p = new Proxy(v, {get(t, k, r){
      const x = Reflect.get(t, k, r);
      if(typeof k !== 'string' || k.startsWith('_') || skip.has(k) || (Array.isArray(t) ? !/^\\d+$/.test(k) : k in Object.prototype)) return x;
      if(Array.isArray(t)) return wrap(x, at + '[]');
      if(at === 'speakers') return wrap(x, 'speakers.*');
      reads.add(at + '|' + k);
      return wrap(x, at === '' && k === 'speakers' ? 'speakers' : (at ? at + '.' : '') + k);
    }});
    made.set(v, p); return p;
  };
  const json = Response.prototype.json;
  Response.prototype.json = async function(){ const v = await json.call(this); return /\\/api\\/lessons\\//.test(this.url) ? wrap(v, '') : v; };
})()"""


class PlayerReads(unittest.TestCase):
    """The player reads only fields lesson.json's table (server/peripato/package.py LESSON_JSON) lists as read by
    the player: recorded in a real session through a page, its quiz, the menu, the page list, the end card and the
    reading view."""

    def test_the_player_reads_only_fields_listed_for_it(self):
        sys.path[:0] = [str(ROOT / 'server'), str(ROOT / 'studio' / 'tools')]
        from peripato import package
        allowed = {(at, k) for at, fs in package.LESSON_JSON.items() for k, (_, who, _) in fs.items() if 'player' in who.split()}
        pg = SRV['br'].new_page(viewport={'width': 1440, 'height': 900})
        self.addCleanup(pg.close)
        pg.add_init_script(RECORD_READS)
        pg.goto(f"{SRV['base']}#/w/quiz?t=8.5&autoplay=0")
        ready(pg)
        pg.evaluate('() => document.querySelector("#audio").play()')
        pg.wait_for_function('() => !!document.querySelector("#quiz")', timeout=5000)
        pg.keyboard.press('2'); pg.keyboard.press('Enter')
        pg.click('#bMore'); pg.click('.menu [data-act=ov]'); pg.keyboard.press('Escape')
        pg.evaluate('() => { location.hash = "#/w/quiz?t=29.3"; document.querySelector("#audio").play(); }')
        pg.wait_for_function('() => !!document.querySelector("#endcard")', timeout=5000)
        pg.evaluate('() => { location.hash = "#/r/quiz"; }')                 # the reading view (SPEC 7.3) reads too
        pg.wait_for_function('() => document.querySelectorAll(".rsc .rfig.drawn").length > 0', timeout=5000)
        seen = {tuple(x.split('|')) for x in pg.evaluate('() => [...window.__reads]')}
        self.assertIn(('', 'desc'), seen)                                    # the recorder saw the reading view
        self.assertIn(('scenes[].quiz', 'answer'), seen)                  # the recorder saw the quiz being asked
        self.assertIn(('speakers.*', 'name'), seen)
        self.assertLessEqual(seen, allowed)


if __name__ == '__main__':
    unittest.main()
