"""The reading view (#/r/<lesson>, SPEC 7) and its ways in, seen in a real browser.

One page to scroll, a card per scene (B 카드형): its picture (build/reading/sNN.webp, else the scene drawn at its last
step), its page number (from 1), its summary with a ¶ per paragraph, '상세 해설 +' folded, 여기부터 듣기; scene chips in the
sticky bar. The text is reading.json beside the lesson; a scene (or a whole episode) without it shows its script lines. Ways in: the episode board's '보기 | 읽기' switch (kept per device, on a share link too), and
in the watch view a button below the slide (portrait), in the right side bar (phone landscape) or in the controls row (PC),
none of them over the slide. A synthetic two-episode series in a temporary folder, served on a free local port.
Nothing leaves the machine: KaTeX (a CDN script in the player) is a stand-in that marks math the way KaTeX does, so the
tests see that the reading view hands math to KaTeX (inline or display), not KaTeX's own drawing; fonts and other CDN
files are refused. Skipped when Playwright or Google Chrome is not installed.

Run from the repo root:  .venv/bin/python -m unittest tests.test_reading
"""
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_player import sync_playwright, write_lesson  # noqa: E402

BOX = '<div data-in="{k}" class="b{k}" style="position:absolute;left:{x}px;top:300px;width:200px;height:100px">step {k}</div>'
SCENES = ['<section class="slide"><h2>one</h2>' + BOX.format(k=1, x=100) + BOX.format(k=2, x=500)
          + '<span class="tex inline" data-tex="a + \\htmlData{in=2}{b}"></span>'      # a step made by KaTeX
          + '<b class="hl2" data-hl="2">lit at 2</b>'                                       # highlighted at the last step
          + '<style>@keyframes rgrow{from{opacity:0}to{opacity:1}}</style>'
          + '<i class="anim" style="animation:rgrow 4s 2s both">grows late</i></section>',  # a motion: shown at its end
          '<section class="slide"><h2>two</h2><p>plain</p></section>']
READING = {'lesson': 'ra', 'version': 1, 'scenes': [
    {'id': 's01', 'summary': ['첫 문단은 **굵게**와 $x^2$ 수식.', '둘째 문단 `a$b$c` 코드.'],
     'details': '### 소제목\n\n문단 <b>태그</b>.\n\n- 하나\n- 둘\n\n1. 첫째\n2. 둘째\n\n$$\\sum_i x_i$$'}]}   # s02: none


def series(les, lid, index):
    f = les / lid / 'build' / 'lesson.json'
    L = json.loads(f.read_text(encoding='utf-8'))
    L['series'] = {'id': 'ser', 'title': '읽기 시리즈', 'index': index, 'total': 2}
    L['speakers'] = {'peri': {'name': '페리'}, 'pato': {'name': '파토'}}
    if lid == 'ra':
        L['title'], L['short'] = '읽기 첫 편', ''                # no short title: the bar shows the title
    f.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8')


def make(les):
    write_lesson(les / 'ra', 'ra', [
        {'id': f's0{i + 1}', 'title': f'page {i + 1}', 'file': f'scenes/s0{i + 1}/scene.html', 'thumb': 'build/none.jpg',
         't0': 15.0 * i, 't1': 15.0 * (i + 1), 'html': SCENES[i],
         'cues': [{'t': 0.0, 'step': 0}, {'t': 2.0, 'step': 1}, {'t': 5.0, 'step': 2}] if i == 0 else [{'t': 15.0, 'step': 0}],
         'lines': [{'who': 'peri', 'text': f'페리 대사 {i + 1}', 't0': 15.0 * i, 't1': 15.0 * i + 6},
                   {'who': 'pato', 'text': f'파토 대사 {i + 1}', 't0': 15.0 * i + 6, 't1': 15.0 * i + 14}]}
        for i in range(2)])
    (les / 'ra' / 'reading.json').write_text(json.dumps(READING, ensure_ascii=False), encoding='utf-8')
    write_lesson(les / 'rb', 'rb', [
        {'id': 's01', 'title': 'only', 'file': 'scenes/s01/scene.html', 'thumb': 'build/none.jpg', 't0': 0.0, 't1': 30.0,
         'html': '<section class="slide"><h2>only</h2></section>', 'cues': [{'t': 0.0, 'step': 0}],
         'lines': [{'who': 'peri', 'text': '대본만 있는 편', 't0': 0.0, 't1': 29.0}]}])
    series(les, 'ra', 1)
    series(les, 'rb', 2)
    from PIL import Image                               # rb's s01 has its picture from packaging (2560x1440)
    (les / 'rb' / 'build' / 'reading').mkdir(parents=True)
    Image.new('RGB', (2560, 1440), (200, 40, 40)).save(les / 'rb' / 'build' / 'reading' / 's01.webp', quality=90)


SRV = {}


def setUpModule():
    if sync_playwright is None:
        raise unittest.SkipTest('playwright not installed')
    SRV['tmp'] = tempfile.TemporaryDirectory()
    d = pathlib.Path(SRV['tmp'].name)
    make(d / 'lessons')
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    env = dict(os.environ, PERIPATO_DATA=str(d / 'lessons'), PERIPATO_SHARES=str(d / 'shares.json'),
               PERIPATO_SETTINGS=str(d / 'settings.json'))
    SRV['proc'] = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'peripato.app:app', '--app-dir', str(ROOT / 'server'),
                                    '--host', '127.0.0.1', '--port', str(port)], env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    SRV['base'] = f'http://127.0.0.1:{port}/'
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(SRV['base'] + 'api/lessons/ra', timeout=1); break
            except OSError:
                time.sleep(0.1)
        req = urllib.request.Request(SRV['base'] + 'api/shares', data=b'{"series": "ser"}', method='POST',
                                     headers={'content-type': 'application/json'})
        SRV['share'] = json.loads(urllib.request.urlopen(req, timeout=5).read())['key']
        SRV['pw'] = sync_playwright().start()
        try:
            SRV['br'] = SRV['pw'].chromium.launch(channel='chrome', args=['--autoplay-policy=no-user-gesture-required'])
        except Exception as e:  # pragma: no cover
            raise unittest.SkipTest('Google Chrome not available: %s' % str(e).splitlines()[0])
    except BaseException:
        tearDownModule()                                 # unittest does not call it when setUpModule fails
        raise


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


PHONE = dict(viewport={'width': 384, 'height': 653}, device_scale_factor=2.8125, is_mobile=True, has_touch=True)
LAND = dict(viewport={'width': 832, 'height': 340}, device_scale_factor=2.8125, is_mobile=True, has_touch=True)
PC = dict(viewport={'width': 1440, 'height': 900})
RECT = 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }'


# window.katex as the player calls it: renderToString(tex, {displayMode}) and render(tex, element); render makes
# \htmlData{in=k}{x} an element with data-in=k, as KaTeX does with trust (scene steps inside math)
KATEX = ('window.katex = {renderToString: (t, o) => { const e = document.createElement("span"); e.textContent = t; '
         'const k = \'<span class="katex">\' + e.innerHTML + \'</span>\'; '
         'return o && o.displayMode ? \'<span class="katex-display">\' + k + \'</span>\' : k; }, '
         'render: (t, el) => { el.textContent = t; el.innerHTML = el.innerHTML.replace(/\\\\htmlData\\{in=(\\d+)\\}\\{([^{}]*)\\}/g, '
         '\'<span class="hd" data-in="$1">$2</span>\'); }};')


def offline(route):
    if route.request.url.startswith(SRV['base']):
        route.continue_()
    elif route.request.url.endswith('/katex.min.js'):
        route.fulfill(status=200, content_type='text/javascript', body=KATEX)
    else:
        route.abort()


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[1], b[1]) > 0.5


class Reading(unittest.TestCase):
    def page(self, opt=PC):
        ctx = SRV['br'].new_context(**opt)
        self.addCleanup(ctx.close)
        ctx.route('**/*', offline)
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        self.addCleanup(lambda: self.assertEqual(errs, []))
        return pg

    def drawn(self, pg, lid='ra', q=''):
        pg.goto(f"{SRV['base']}#/r/{lid}{q}")
        pg.wait_for_function('() => document.querySelectorAll(".rfig").length && '
                             '[...document.querySelectorAll(".rfig")].every(f => f.classList.contains("drawn"))')

    def test_markdown_is_the_agreed_subset_and_nothing_else(self):
        pg = self.page()
        pg.goto(SRV['base'] + '#/r/ra')
        pg.wait_for_function('() => window.PeripatoMd && window.katex')
        md = lambda s: pg.evaluate('s => PeripatoMd(s)', s)
        self.assertEqual(md('a **b** `c<d>` <i>x</i>\n이어짐\n\n둘째'),
                         '<p>a <b>b</b> <code>c&lt;d&gt;</code> &lt;i&gt;x&lt;/i&gt; 이어짐</p><p>둘째</p>')
        self.assertEqual(md('### 제목\n- 하나\n이어서\n- 둘\n\n3. 셋\n4. 넷'),
                         '<h4>제목</h4><ul><li>하나 이어서</li><li>둘</li></ul><ol start="3"><li>셋</li><li>넷</li></ol>')
        inline = md('값 $x^2$ 와 `$y$`')
        self.assertIn('class="katex"', inline)
        self.assertIn('<code>$y$</code>', inline)                 # math inside code stays text
        self.assertTrue(md('앞 $$\\frac{a}{b}$$ 뒤').startswith('<p>앞</p><div class="eq"><span class="katex-display">'))

    def test_scenes_in_order_with_picture_summary_and_folded_details(self):
        pg = self.page()
        self.drawn(pg)
        self.assertEqual(pg.eval_on_selector_all('.rsc', 'l => l.map(e => e.id)'), ['r-s01', 'r-s02'])
        s1 = '#r-s01 '
        # the picture: the scene at its last step (step 2): everything it brings in is shown
        self.assertEqual(pg.eval_on_selector(s1 + '.rstage .slide', 'e => e.dataset.step'), '2')
        self.assertEqual(pg.eval_on_selector_all(s1 + '.rstage [data-in]', 'l => l.map(e => getComputedStyle(e).opacity)'), ['1', '1', '1'])
        self.assertTrue(pg.eval_on_selector(s1 + '.rstage .tex .hd', 'e => e.classList.contains("on")'))   # the step in the math too
        self.assertTrue(pg.eval_on_selector(s1 + '.rstage .hl2', 'e => e.classList.contains("hl")'))
        self.assertEqual(pg.eval_on_selector(s1 + '.rstage .anim', 'e => getComputedStyle(e).opacity'), '1')
        self.assertTrue(pg.query_selector('link[data-theme-css]'))       # the scene theme, for the drawn pictures
        self.assertEqual(pg.text_content('.reading .bar .crumb'), '읽기 첫 편 · 읽기')
        w = pg.eval_on_selector(s1 + '.rfig', 'e => e.clientWidth')
        self.assertAlmostEqual(pg.eval_on_selector(s1 + '.rstage', 'e => e.getBoundingClientRect().width'), w, delta=1)
        # summary: one ¶ per paragraph, bold, math, code
        self.assertEqual(pg.eval_on_selector_all(s1 + '.para', 'l => l.map(e => e.querySelector(".pil").textContent)'), ['¶', '¶'])
        self.assertEqual(pg.text_content(s1 + '.para b'), '굵게')
        self.assertEqual(pg.eval_on_selector_all(s1 + '.rsum .katex', 'l => l.length'), 1)
        self.assertEqual(pg.query_selector(s1 + '.rsum .katex-display'), None)          # inline math stays inline
        self.assertEqual(pg.text_content(s1 + '.rsum code'), 'a$b$c')
        # the card's head: one page number, from 1, in the badge (no n/N beside it)
        self.assertEqual(pg.text_content(s1 + '.rtag'), '1')
        self.assertIsNone(pg.query_selector(s1 + '.rof'))
        self.assertEqual(pg.text_content(s1 + '.rbody h2'), 'page 1')
        # details folded until '상세 해설 +'
        self.assertFalse(pg.is_visible(s1 + '.rdet'))
        self.assertRegex(pg.text_content(s1 + '.rmore summary'), r'^상세 해설\+$')
        pg.click(s1 + '.rmore summary')
        self.assertTrue(pg.is_visible(s1 + '.rdet'))
        self.assertEqual(pg.text_content(s1 + '.rdet h4'), '소제목')
        self.assertIn('<b>태그</b>', pg.text_content(s1 + '.rdet'))       # HTML in the text shows as text
        self.assertEqual(pg.eval_on_selector_all(s1 + '.rdet li', 'l => l.length'), 4)
        self.assertTrue(pg.is_visible(s1 + '.rdet .katex-display'))
        pg.click(s1 + '.rmore summary')
        self.assertFalse(pg.is_visible(s1 + '.rdet'))
        # s02 has no text in reading.json: its script lines, with the speakers' names; no 펼치기
        self.assertEqual(pg.eval_on_selector_all('#r-s02 .script p', 'l => l.map(e => e.textContent)'),
                         ['페리페리 대사 2', '파토파토 대사 2'])
        self.assertEqual(pg.query_selector('#r-s02 .rmore'), None)
        self.assertIn('요약이 없는 장면은', pg.text_content('.rnote'))

    def test_an_episode_without_reading_json_shows_its_script(self):
        pg = self.page(PHONE)
        self.drawn(pg, 'rb')
        self.assertIn('아직 읽기 글이 없어', pg.text_content('.rnote'))
        self.assertEqual(pg.text_content('#r-s01 .script p'), '페리대본만 있는 편')
        self.assertLessEqual(pg.evaluate('document.documentElement.scrollWidth'), 384)

    def test_the_picture_from_packaging_is_used_when_there_is_one(self):
        pg = self.page(PHONE)
        self.drawn(pg, 'rb')                              # rb s01 has build/reading/s01.webp: not drawn live
        self.assertEqual(pg.eval_on_selector('#r-s01 .rfig img', 'e => [e.naturalWidth, e.naturalHeight]'), [2560, 1440])
        self.assertEqual(pg.query_selector('#r-s01 .rstage .slide'), None)
        pg = self.page(PHONE)
        self.drawn(pg, 'ra')                              # ra has none: drawn live, the broken image gone
        self.assertEqual(pg.query_selector('#r-s01 .rfig img'), None)
        self.assertIsNotNone(pg.query_selector('#r-s01 .rstage .slide'))

    def test_scene_chips_jump_to_their_card(self):
        pg = self.page(PHONE)
        self.drawn(pg)
        self.assertEqual(pg.eval_on_selector_all('.rchips button', 'l => l.map(e => e.textContent)'), ['1 page 1', '2 page 2'])
        pg.click('.rchips [data-s=s02]')
        pg.wait_for_function('() => location.hash === "#/r/ra?s=s02"')
        pg.wait_for_function('() => { const t = document.querySelector("#r-s02").getBoundingClientRect().top; '
                             'return Math.abs(t - document.querySelector(".rtop").offsetHeight - 8) < 3 || '
                             'Math.abs(scrollY + innerHeight - document.documentElement.scrollHeight) < 2; }')
        self.assertLessEqual(pg.evaluate('document.documentElement.scrollWidth'), 384)

    def test_listen_from_a_scene_and_come_back_to_it(self):
        pg = self.page(PHONE)
        self.drawn(pg)
        pg.click('#r-s02 [data-listen]')
        pg.wait_for_function('() => location.hash.startsWith("#/w/ra?t=15.01") && document.querySelector(".slide.cur")')
        pg.wait_for_function('() => Math.abs(document.querySelector("audio").currentTime - 15.01) < 0.5')
        pg.go_back()
        pg.wait_for_function('() => document.querySelector("#r-s02 .rfig.drawn")')
        self.assertEqual(pg.evaluate('location.hash'), '#/r/ra?s=s02')
        # scrolled to it: under the sticky bar, or as far as the page goes (it is the last scene)
        top, bar, end = pg.evaluate('() => [document.querySelector("#r-s02").getBoundingClientRect().top, '
                                    'document.querySelector(".rtop").offsetHeight, '
                                    'Math.abs(scrollY + innerHeight - document.documentElement.scrollHeight) < 2]')
        self.assertGreaterEqual(top, bar)
        self.assertTrue(abs(top - bar - 8) < 3 or (end and top < 653 / 2), (top, bar))

    def test_listen_then_read_again_keeps_one_reading_view_in_the_history(self):
        pg = self.page(PHONE)
        pg.goto(SRV['base'] + '#/s/ser')
        pg.click('.mode [data-m=read]')
        pg.click('.card[data-lid=ra]')
        pg.wait_for_function('() => document.querySelector("#r-s01 .rfig.drawn")')
        pg.click('#r-s01 [data-listen]')                  # listen from page 1 ...
        pg.wait_for_function('() => location.hash.startsWith("#/w/ra") && document.querySelector("audio")?.readyState >= 1')
        pg.evaluate('() => { const a = document.querySelector("audio"); a.currentTime = 16; }')   # ... on to page 2
        pg.wait_for_function('() => document.querySelector(".slide.cur")?.dataset.sid === "s02"')
        pg.click('#bRead2')                               # ... and read again: at page 2
        pg.wait_for_function('() => location.hash === "#/r/ra?s=s02" && document.querySelector("#r-s02 .rfig.drawn")')
        pg.click('.reading .bar .back')                   # one ← to the episode board
        pg.wait_for_function('() => location.hash === "#/s/ser" && document.querySelector(".board")')

    def test_back_arrow_goes_to_the_episode_board(self):
        pg = self.page()
        self.drawn(pg)
        pg.click('.reading .bar .back')
        pg.wait_for_function('() => location.hash === "#/s/ser" && document.querySelector(".board")')
        self.assertEqual(pg.query_selector('link[data-theme-css]'), None)  # the scene theme does not follow to the board

    def test_watch_opened_from_the_board_goes_on_to_reading_not_back(self):
        pg = self.page(PC)
        pg.goto(SRV['base'] + '#/s/ser')
        pg.click('.mode [data-m=watch]')
        pg.click('.card[data-lid=ra]')
        pg.wait_for_function('() => location.hash === "#/w/ra" && document.querySelector("audio")?.readyState >= 1')
        pg.keyboard.press('r')                            # the key R
        pg.wait_for_function('() => location.hash === "#/r/ra?s=s01" && document.querySelector("#r-s01 .rfig")')

    def test_scrolling_lets_go_of_the_scene_it_opened_at(self):
        pg = self.page(PHONE)
        self.drawn(pg, 'ra', '?s=s02')
        pg.mouse.wheel(0, -2000)                          # the reader scrolls up ...
        pg.wait_for_function('() => scrollY === 0')
        pg.click('#r-s01 .rmore summary')                 # ... and opens details above: the page does not jump back
        pg.wait_for_timeout(300)
        top = pg.eval_on_selector('#r-s01 .rmore summary', 'e => e.getBoundingClientRect().top')
        self.assertTrue(0 <= top < 653, top)

    def test_board_switch_opens_reading_and_is_kept_also_on_a_share_link(self):
        pg = self.page(PHONE)
        pg.goto(SRV['base'] + '#/s/ser')
        pg.wait_for_selector('.mode button[data-m=read]')
        self.assertEqual(pg.get_attribute('.mode [data-m=watch]', 'aria-pressed'), 'true')
        self.assertTrue(pg.is_visible('.card .dur.w'))
        pg.click('.mode [data-m=read]')
        self.assertEqual(pg.get_attribute('.mode [data-m=read]', 'aria-pressed'), 'true')
        self.assertTrue(pg.is_visible('.card .dur.r'))
        self.assertEqual(pg.evaluate('localStorage.getItem("pp:board")'), '"read"')
        pg.click('.card[data-lid=ra]')
        pg.wait_for_function('() => location.hash === "#/r/ra" && document.querySelector(".rsc")')
        pg.goto(SRV['base'] + f"share/{SRV['share']}/")
        pg.wait_for_selector('.mode [data-m=read][aria-pressed=true]')
        pg.click('.card[data-lid=ra]')
        pg.wait_for_function('() => location.hash === "#/r/ra" && document.querySelector("#r-s01 .rfig.drawn")')
        self.assertEqual(pg.eval_on_selector_all('#r-s01 .para', 'l => l.length'), 2)     # reading.json through the link
        pg.goto(SRV['base'] + f"share/{SRV['share']}/#/s/ser")
        pg.click('.mode [data-m=watch]')
        pg.click('.card[data-lid=rb]')
        pg.wait_for_function('() => location.hash === "#/w/rb" && document.querySelector(".slide.cur")')

    def open_watch(self, pg, t=16):
        pg.goto(f"{SRV['base']}#/w/ra?t={t}&autoplay=0")
        pg.wait_for_function('() => { const a = document.querySelector("audio"); return a && a.readyState >= 1 && document.querySelector(".slide.cur"); }')

    def to_reading(self, pg, btn):
        from playwright.sync_api import TimeoutError as Late
        pg.evaluate('() => document.querySelector("audio").play()')
        pg.wait_for_function('() => !document.querySelector("audio").paused')
        for _ in range(5):                                # the controls hide 2.8 s after play: a slow machine clicks later
            try:
                pg.click(btn, timeout=2000)
                break
            except Late:
                pg.evaluate('() => { const a = document.querySelector("audio"); a.pause(); a.play(); }')     # shows them again
        pg.wait_for_function('() => location.hash === "#/r/ra?s=s02" && document.querySelector("#r-s02 .rfig")')
        self.assertTrue(pg.evaluate('document.querySelector("audio").paused'))

    def test_portrait_button_sits_below_the_slide(self):
        pg = self.page(PHONE)
        self.open_watch(pg)
        self.assertFalse(pg.is_visible('#bRead'))
        self.assertTrue(pg.is_visible('.below #bRead2'))
        b, wv = pg.eval_on_selector('#bRead2', RECT), pg.eval_on_selector('#wv', RECT)
        self.assertGreater(b[1], wv[3])
        self.assertEqual(pg.eval_on_selector('#bRead2', 'e => e.getClientRects().length'), 1)
        self.assertLess(pg.eval_on_selector('#bRead2', 'e => e.getBoundingClientRect().height'), 40)   # one line
        for sel in ('#bRead2', '.pli'):                    # what is below the slide takes taps (.chrome lets them through)
            self.assertTrue(pg.eval_on_selector(sel, 'e => { e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect(); '
                                                     'return e.contains(document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2)); }'), sel)
        self.to_reading(pg, '#bRead2')

    def test_landscape_button_in_the_right_bar_between_next_page_and_ten_seconds_ahead(self):
        pg = self.page(LAND)
        self.open_watch(pg)
        pg.wait_for_selector('.watch.gut')
        pg.mouse.click(5, 170)                            # show the controls
        st, b = pg.eval_on_selector('#stage', RECT), pg.eval_on_selector('#bRead', RECT)
        nxt, fwd, rew = (pg.eval_on_selector(s, RECT) for s in ('#pNext', '#bFwd', '#bRew'))
        self.assertGreaterEqual(b[0], st[2] - 0.5)        # in the right bar, not over the slide
        self.assertAlmostEqual(b[0], fwd[0], delta=0.5)
        self.assertGreaterEqual(b[1], nxt[3])
        self.assertLessEqual(b[3], fwd[1])
        self.assertAlmostEqual(b[1], rew[1], delta=0.5)   # level with 10 s back on the left
        for s in ('#pNext', '#bFwd', '#bFull', '#bMore'):
            self.assertFalse(overlap(b, pg.eval_on_selector(s, RECT)), s)
        # out of fullscreen, tapping the book goes to the reading view without entering fullscreen first
        pg.evaluate('() => document.exitFullscreen()')
        pg.wait_for_function('() => !document.fullscreenElement')
        pg.evaluate('() => { window.fsAsked = 0; const f = Element.prototype.requestFullscreen; '
                    'Element.prototype.requestFullscreen = function(){ window.fsAsked++; return f.apply(this, arguments); }; }')
        self.to_reading(pg, '#bRead')
        self.assertEqual(pg.evaluate('window.fsAsked'), 0)

    def test_pc_button_in_the_controls_row(self):
        pg = self.page(PC)
        self.open_watch(pg)
        pg.mouse.move(700, 400)
        self.assertTrue(pg.is_visible('.crow #bRead'))
        self.to_reading(pg, '#bRead')


if __name__ == '__main__':
    unittest.main()
