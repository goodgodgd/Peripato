"""Every page of the web player laid out on the screens it is watched on, with long real-sized titles.

The phone is the owner's Galaxy S23+ in Naver Whale: a 1080 x 2340 screenshot of it (2026-12-21) gives a 384 px wide
viewport at device pixel ratio 2.8125 (the board's 26 px title had a 90 px line pitch: no text scaling), about 653 px
high under the address bar in portrait, 832 x 340 in landscape. A 360 px phone is checked as a margin, and a PC.

On each screen, each page (lesson list, episode board, watch view, reading view with its text and with script lines
only, settings, a share link's board), and each box that opens over one (the watch view's menu, page list, takeaway,
quiz and end card, the share box, the delete question), must have:
- no sideways scroll: neither the page nor anything on it is wider than the screen, and no text or button is past its
  side, but for the rows meant to be pushed with a finger (FIND's ROWS);
- no text or formula cut by the box that holds it, or out of its button (an ellipsis is fine; so is a $$ formula or a
  row of chips as long as its box can be pushed sideways);
- no word broken into a column (two or more lines, none wider than about two characters: how "강의" and "공유" came
  out in the top bar, one syllable per line);
- no label on two lines: the text in a button that holds no sentence (FIND's WRAPS), a top or bottom bar, the controls row, a chip, a pill, a menu or a box's row of buttons fits on one line
  (an ellipsis is fine), unless it is clamped to a set number of lines on purpose (-webkit-line-clamp, the watch view's
  title: two). Titles of cards and lists may wrap.
This is a help that finds the common breaks, not a proof that a page is right: a new screen is still looked at.
The slide itself (#stage) is left out: the scene checks (studio/tools/lesson.py check) own it.

Skipped when Playwright or Google Chrome is not installed. Run from the repo root: .venv/bin/python -m unittest tests.test_layout
"""
import importlib.util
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

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_player import sync_playwright, write_lesson  # noqa: E402

# the real long titles of 2026-12-21 (the series the bug was seen on), and longer ones
SERIES = '퀀트 트레이딩 기본기 — 추세를 믿고, 모델을 의심하는 법 그리고 아주 길게 이어지는 부제목'
DESC = ('추세추종으로 수익을 내고 싶지만, 이어질 추세와 꺾일 추세를 가르기 어렵고 모델이 과거에만 맞춘 것인지 평가하기 어려운 '
        '사람을 위한 다섯 편. 시리즈 내내 \'4주 규칙\' 하나를 계산하고, 판단하고, 의심하고, 다듬는다.')
EPISODES = ['퀀트 트레이딩 기본기 ① 엣지의 산수 — 돈은 어디서 오고, 얼마나 작은가',
            '추세는 왜 생기나 — Time-Series Momentum과 Cross-Sectional Momentum의 차이',
            '백테스트의 거짓말']
# ep1's reading text (ep2 and ep3 have none: their cards show the script): every kind of block it may hold
EQ = ('$$E[\\max_n \\widehat{SR}_n] \\approx \\sqrt{V}\\Big((1-\\gamma)\\Phi^{-1}\\Big[1-\\frac{1}{N}\\Big]'
      '+\\gamma\\,\\Phi^{-1}\\Big[1-\\frac{1}{Ne}\\Big]\\Big)$$')
READING = {'summary': ['거래 한 번의 기대값은 승률 $p$, 평균 이익 $W$, 평균 손실 $L$, 왕복 비용 $c$로 $E = pW - (1-p)L - c$다. ' + DESC,
                       '기대 최대 Sharpe ratio는 시도 횟수와 함께 자란다. **Time-Series Momentum**과 `np.sqrt(365)`도 한 문단에 섞인다.',
                       '식은 다음과 같다.\n\n' + EQ],
           'details': '### 유도와 Cross-Sectional Momentum\n\n' + DESC + '\n\n' + EQ + '\n\n'
                      '- $p$: 이기는 거래의 비율.\n- $0.3 \\times 10 - 0.7 \\times 2 - 0.4 = +1.2\\%$다.\n\n1. 첫째 단계\n2. 둘째 단계'}

SCREENS = {
    'S23+ portrait': dict(viewport={'width': 384, 'height': 653}, device_scale_factor=2.8125, is_mobile=True, has_touch=True),
    'S23+ landscape': dict(viewport={'width': 832, 'height': 340}, device_scale_factor=2.8125, is_mobile=True, has_touch=True),
    '360 phone': dict(viewport={'width': 360, 'height': 640}, device_scale_factor=3, is_mobile=True, has_touch=True),
    'PC': dict(viewport={'width': 1440, 'height': 900}),
}

# what is wrong on the page now: [(kind, text, lines)]
FIND = """() => {
  const SKIP = '#stage, .rstage, .katex, svg, [hidden], script, style';
  const ROWS = '.chips, .rchips, .eq';                              // meant to be pushed sideways with a finger,
  const pushed = e => { for (let r = e.closest(ROWS); r; r = r.parentElement.closest(ROWS))      // and only if they can be
    if (/auto|scroll/.test(getComputedStyle(r).overflowX)) return r; return null; };
  const WRAPS = '.qo, .pgc, .pli, .card';                          // buttons that hold a sentence or a title
  const out = [], vw = document.documentElement.clientWidth;    // a phone's innerWidth grows with what overflows
  const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
  if (sw > vw + 1) out.push(['sideways scroll', `${sw} > ${vw}`, 0]);
  const shown = e => { const c = getComputedStyle(e); return c.visibility !== 'hidden' && c.display !== 'none' && e.getClientRects().length; };
  // the watch view and the boxes are position: fixed, so what sticks out of them does not widen the document
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest(SKIP) || pushed(e) || !shown(e)) continue;
    if (/auto|scroll/.test(getComputedStyle(e).overflowX) && e.scrollWidth > e.clientWidth + 1)
      out.push(['scrolls sideways inside', e.className, e.scrollWidth - e.clientWidth]);
    const q = e.getBoundingClientRect();
    if (e.matches('button, input, textarea, a') && (q.left < -1 || q.right > vw + 1)) out.push(['off the screen', e.id || e.className, Math.round(q.right)]);
  }
  // the lines of text in an element: rects that do not overlap from top to bottom (a smaller word on a line starts lower)
  const rectsOf = n => { const r = document.createRange(); r.selectNodeContents(n); return [...r.getClientRects()].filter(q => q.width > 0.5 && q.height > 0.5); };
  const linesOf = rects => { let n = 0, end = -1e9; for (const q of [...rects].sort((a, b) => a.top - b.top)) if (q.top > end - 3) { n++; end = q.bottom; } else end = Math.max(end, q.bottom); return n; };
  const textIn = e => { const out = [], tw = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
    for (let n; (n = tw.nextNode());) if (n.textContent.trim() && !n.parentElement.closest(SKIP) && shown(n.parentElement)) out.push(...rectsOf(n)); return out; };
  for (const e of document.querySelectorAll('button, .pill, .kind, .shared-tag'))
    if (!e.closest(SKIP + ', ' + WRAPS) && shown(e) && linesOf(textIn(e)) > 1) out.push(['label on two lines', e.textContent.trim().slice(0, 40), linesOf(textIn(e)), e.className]);
  // up from what is drawn between left and right: nothing may cut it or be narrower than it (a button), up to the screen
  // itself. A box with an ellipsis or a row that can be pushed sideways may, and then stands for what is in it.
  const fits = (el, left, right, txt) => {
    let e = el;
    for (; e && e !== document.body; e = e.parentElement) {
      const c = getComputedStyle(e), q = e.getBoundingClientRect(), clips = c.overflowX !== 'visible';
      if (!clips && !e.matches('button, .pill')) continue;
      if (clips && (c.textOverflow === 'ellipsis' || pushed(e) === e)) { left = Math.max(left, q.left); right = Math.min(right, q.right); }
      else if (left < q.left - 1 || right > q.right + 1) { out.push(['text cut or out of its box', txt.slice(0, 40), e.className]); return; }
    }
    if (e === document.body && (left < -1 || right > vw + 1)) out.push(['text off the screen', txt.slice(0, 40), 0]);
  };
  // a formula is one drawing: only its sides count (KaTeX's own boxes inside it are left out)
  for (const k of document.querySelectorAll('.katex')) {
    const qs = [...k.querySelectorAll('.katex-html .base')].map(b => b.getBoundingClientRect()).filter(q => q.width);
    if (!k.parentElement.closest(SKIP) && shown(k) && qs.length)
      fits(k.parentElement, Math.min(...qs.map(q => q.left)), Math.max(...qs.map(q => q.right)), k.querySelector('annotation')?.textContent || k.textContent);
  }
  const LABEL = '.rmeta, .rmore > summary, .bar, .topb, .botb, .crow, .ovh, .cfm-b, .qh, .qact, .btns';
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = w.nextNode());) {
    const txt = n.textContent.replace(/\\s+/g, ' ').trim();
    const el = n.parentElement;
    if (txt.length < 2 || !el || el.closest(SKIP) || !shown(el)) continue;
    const cs = getComputedStyle(el);
    const rects = rectsOf(n);
    if (!rects.length) continue;
    fits(el, Math.min(...rects.map(q => q.left)), Math.max(...rects.map(q => q.right)), txt);
    const lines = linesOf(rects);
    if (lines < 2) continue;
    const fs = parseFloat(cs.fontSize);
    if (Math.max(...rects.map(q => q.width)) < 2.2 * fs) out.push(['word in a column', txt.slice(0, 40), lines, el.className]);
    else if (el.closest(LABEL) && !el.closest('button, .pill, .kind, .shared-tag, ' + WRAPS) && !(parseInt(cs.webkitLineClamp) > 1)) out.push(['label on two lines', txt.slice(0, 40), lines, el.className]);
  }
  return out;
}"""

# Player rules (app.css) that reach an element inside a slide: scene themes and the player share one document.
# The browser matches them, with every template's markup put on the stage and every state class the player toggles put
# on what holds the stage. A selector that names .slide aims at slides on purpose; "*" is the box-sizing reset.
REACH = """([host, slides, states, extra]) => {
  const stage = document.querySelector(host);
  for (let e = stage; e; e = e.parentElement) e.classList.add(...states);
  stage.insertAdjacentHTML('beforeend', slides);
  const inside = [...stage.querySelectorAll('.slide *')], found = [...extra];
  const walk = rules => { for (const r of rules) { if (r.selectorText) found.push(...r.selectorText.split(/,(?![^()]*\\))/)); else if (r.cssRules) walk(r.cssRules); } };
  for (const sheet of document.styleSheets) if ((sheet.href || '').includes('/app.css')) walk(sheet.cssRules);
  return found.map(s => s.trim()).filter(s => s !== '*' && !/\\.slide(?![\\w-])/.test(s) && inside.some(e =>
    e.matches(s.replace(/::[\\w-]+|:(hover|focus-visible|focus-within|focus|active)(?![\\w-])/g, '') || '*')));
}"""
# On purpose: no transitions while a slide is drawn still.
MEANT_REACH = {'#stage.quick *', '.rstage *'}
# Already leaking into slides before this check (the home feed's cards, the filter chips, the reading view's titles and
# pictures). Do not add to it.
OLD_REACH = {'.chips', '.card', '.card:hover', '.card:focus-visible', '.rsc h2', '.rfig img'}

OPEN = "document.querySelectorAll('details').forEach(e => { e.open = true; })"
SRV = {}


def setUpModule():
    if sync_playwright is None:
        raise unittest.SkipTest('playwright not installed')
    SRV['tmp'] = tempfile.TemporaryDirectory()
    d = pathlib.Path(SRV['tmp'].name)
    for i, title in enumerate(EPISODES):
        lid = f'ep{i + 1}'
        write_lesson(d / 'lessons' / lid, lid, [
            {'id': 's01', 'title': title, 'file': 'scenes/s01/scene.html', 'thumb': 'build/none.jpg', 't0': 0.0, 't1': 30.0,
             'html': f'<section class="slide"><h2>{title}</h2></section>', 'cues': [{'t': 0.0, 'step': 0}],
             'takeaway': EPISODES[1], 'takeaway_t': 5.0,
             'quiz': {'q': DESC, 'choices': EPISODES, 'answer': 1, 'why': DESC}, 'quiz_t': 27.0,
             'lines': [{'who': 'peri', 'text': DESC, 't0': 0.0, 't1': 29.0}]}])
        f = d / 'lessons' / lid / 'build' / 'lesson.json'
        L = json.loads(f.read_text(encoding='utf-8'))
        L.update(title=title, short=title, desc=DESC,
                 series={'id': 'quant', 'title': SERIES, 'desc': DESC, 'index': i + 1, 'total': len(EPISODES)})
        f.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8')
    (d / 'lessons' / 'ep1' / 'reading.json').write_text(json.dumps(
        {'lesson': 'ep1', 'version': 1, 'scenes': [{'id': 's01', **READING}]}, ensure_ascii=False), encoding='utf-8')
    # every bank voice has its clip here, so the settings page lists the same voices on every machine
    (d / 'voices' / 'refs').mkdir(parents=True)
    for v in json.loads((ROOT / 'server' / 'tts' / 'voicebank.json').read_text(encoding='utf-8'))['voices']:
        (d / 'voices' / 'refs' / (v['id'] + '.wav')).touch()
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    env = dict(os.environ, PERIPATO_DATA=str(d / 'lessons'), PERIPATO_SHARES=str(d / 'shares.json'),
               PERIPATO_SETTINGS=str(d / 'settings.json'), PERIPATO_VOICES=str(d / 'voices'),
               PERIPATO_VOICE_REFS=str(d / 'voices' / 'refs'))
    SRV['proc'] = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'peripato.app:app', '--app-dir', str(ROOT / 'server'),
                                    '--host', '127.0.0.1', '--port', str(port)], env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    SRV['base'] = f'http://127.0.0.1:{port}/'
    try:
        start_rest()
    except BaseException:
        tearDownModule()                                 # unittest does not call it when setUpModule fails
        raise


def start_rest():
    for _ in range(100):
        try:
            urllib.request.urlopen(SRV['base'] + 'api/library', timeout=1); break
        except OSError:
            time.sleep(0.1)
    req = urllib.request.Request(SRV['base'] + 'api/shares', data=b'{"series": "quant"}', method='POST',
                                 headers={'content-type': 'application/json'})
    SRV['share'] = json.loads(urllib.request.urlopen(req, timeout=5).read())['key']
    SRV['pw'] = sync_playwright().start()
    try:
        SRV['br'] = SRV['pw'].chromium.launch(channel='chrome', args=['--autoplay-policy=no-user-gesture-required'])
    except Exception as e:  # pragma: no cover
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


class PageLayout(unittest.TestCase):
    def pages(self):
        b, k = SRV['base'], SRV['share']
        # (name, url, what shows when the page is ready)
        return [('lesson list', b + '#/', '.card, a[href^="#/s/"]'),
                ('episode board', b + '#/s/quant', '.head h1'),
                ('watch (paused, controls shown)', b + '#/w/ep1?autoplay=0', '.slide.cur'),
                ('reading (text)', b + '#/r/ep1', '.rdet'),
                ('reading (script lines)', b + '#/r/ep2', '.rsum .script'),
                ('settings', b + '#/settings', '.vlist'),    # not .bar: the error page has one too
                ('share link board', b + f'share/{k}/', '.head h1'),
                ('share link reading', b + f'share/{k}/#/r/ep1', '.rdet')]

    def test_no_broken_words_or_sideways_scroll(self):
        for screen, opt in SCREENS.items():
            ctx = SRV['br'].new_context(**opt)
            self.addCleanup(ctx.close)
            pg = ctx.new_page()
            for name, url, ready in self.pages():
                with self.subTest(screen=screen, page=name):
                    pg.goto('about:blank'); pg.goto(url)
                    pg.wait_for_selector(ready, timeout=10000, state='attached')
                    pg.evaluate(OPEN)
                    pg.wait_for_timeout(300)                     # fonts and fit()
                    self.assertEqual(pg.evaluate(FIND), [])

    def boxes(self):
        board, watch = SRV['base'] + '#/s/quant', SRV['base'] + '#/w/ep1?autoplay=0&t=%s'
        play = lambda pg: pg.evaluate('document.querySelector("audio").play()')  # noqa: E731

        def page_list(pg):
            pg.click('#bMore'); pg.click('.menu [data-act=ov]')

        def answer(pg):
            play(pg); pg.click('.qo[data-i="0"]')

        # (name, url, what opens it, what shows when it is open)
        return [('menu', watch % 2, lambda pg: pg.click('#bMore'), '.menu'),
                ('page list', watch % 2, page_list, '.ov .pgc'),
                ('takeaway', watch % 12, lambda pg: None, '#tk:not([hidden])'),
                ('quiz', watch % 26.5, play, '#quiz'),
                ('quiz answered', watch % 26.5, answer, '.qfb:not([hidden])'),
                ('end card', watch % 29.5, play, '#endcard'),
                ('share box', board, lambda pg: pg.click('#bShare'), '.share-in [data-cut]'),
                ('delete question', SRV['base'] + '#/settings', lambda pg: pg.click('.vrow:not(.on) .vdel'), '.cfm [data-ok]')]

    def open_box(self, pg, url, start, ready):
        pg.goto('about:blank'); pg.goto(url)
        pg.wait_for_function('''() => document.querySelector('.head h1, .rdet') ||
            (document.querySelector('.slide.cur') && document.querySelector('audio').readyState >= 1)''')
        start(pg)
        pg.wait_for_selector(ready, timeout=10000)
        pg.wait_for_timeout(300)                                     # fonts and fit()

    def reach(self, url, host, ready, extra=()):
        spec = importlib.util.spec_from_file_location('theme_build', ROOT / 'design' / 'themes' / 'build.py')
        build = importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
        slides = ''.join(f'<section class="slide">{t[5]}</section>' for t in build.templates())
        states = sorted(set(re.findall(r"classList\.(?:add|toggle)\('([\w-]+)'", (ROOT / 'player' / 'app.js').read_text(encoding='utf-8'))))
        ctx = SRV['br'].new_context()
        self.addCleanup(ctx.close)
        pg = ctx.new_page()
        pg.goto(SRV['base'] + url)
        pg.wait_for_selector(ready, timeout=10000, state='attached')
        return set(pg.evaluate(REACH, [host, slides, states, list(extra)])) - OLD_REACH - MEANT_REACH

    def test_no_player_rule_reaches_into_a_slide(self):
        for url, host, ready in (('#/w/ep1?autoplay=0', '#stage', '.slide.cur'), ('#/r/ep1', '.rstage', '.rstage')):
            with self.subTest(page=url):
                self.assertEqual(self.reach(url, host, ready), set(), 'scope these to the player (an id), or rename the theme class')

    def test_a_reaching_rule_is_seen(self):
        """The check itself: a theme's class or element, scoped only by what holds the stage, is still inside a slide."""
        bad = ['.tk', '.watch .tk', '#stage .tk', 'body.watching .tk', '.tkon .tk', '.watch text', '.tk:hover', '.tk::after']
        fine = ['#tk', '#tk span', '.topb .tk', '#stage .slide .tk']
        self.assertEqual(self.reach('#/w/ep1?autoplay=0', '#stage', '.slide.cur', bad + fine), set(bad))

    def test_boxes_over_a_page(self):
        for screen, opt in SCREENS.items():
            ctx = SRV['br'].new_context(**opt)
            self.addCleanup(ctx.close)
            pg = ctx.new_page()
            for name, url, start, ready in self.boxes():
                with self.subTest(screen=screen, box=name):
                    self.open_box(pg, url, start, ready)
                    self.assertEqual(pg.evaluate(FIND), [])

    def test_a_broken_page_is_seen(self):
        """The check itself: each of these, put on a good page, must be reported on every screen."""
        off = ('sideways scroll', 'scrolls sideways inside', 'off the screen', 'text off the screen', 'text cut or out of its box')
        broken = {None: [('.page { min-width: 1900px }', off[:1])],
                  'reading': [('.rsum .eq, .rdet .eq { overflow: visible } .eq .katex { font-size: 60px }', off[4:]),
                              ('.eq { overflow-x: hidden !important } .eq .katex { font-size: 60px }', off[4:]),
                              ('.rsum .eq, .rdet .eq { width: max-content; min-width: 100% } .eq .katex { font-size: 60px }', off[4:]),
                              ('.rchips { overflow: hidden } .rchips button { min-width: 1900px }', off[2:3]),
                              ('.rsum p .katex { font-size: 1900px }', off[4:])],
                  'menu': [('.menu button { max-width: 44px }', ('word in a column', 'label on two lines')),
                           ('#bMore { transform: translateX(1900px) }', off[2:3]),
                           ('.menu button { width: 60px; white-space: nowrap }', off[4:])],
                  'page list': [('.ov .grid { grid-template-columns: 1900px }', off[1:2])],
                  'quiz': [('.qo { white-space: nowrap } .qo span { flex: 0 0 1900px }', off[1:2])],
                  'share box': [('.cfm-in { min-width: 1900px }', off[2:3])],
                  'delete question': [('.cfm-in p { white-space: nowrap; width: 1900px; text-indent: 1800px }', off[3:]),
                                      ('.chips button em { display: block }', ('label on two lines',)),
                                      ('.settings .head p { white-space: nowrap; text-overflow: ellipsis; overflow: hidden; width: 1900px; margin-left: 1700px }', off[3:4]),
                                      ('.chips button { white-space: normal; height: auto; max-width: 70px }', ('label on two lines', 'word in a column'))]}
        boxes = {b[0]: b[1:] for b in self.boxes()}
        boxes[None] = (SRV['base'] + '#/s/quant', lambda pg: None, '.head h1')
        boxes['reading'] = (SRV['base'] + '#/r/ep1', lambda pg: pg.evaluate(OPEN), '.rdet p')
        for screen, opt in SCREENS.items():
            ctx = SRV['br'].new_context(**opt)
            self.addCleanup(ctx.close)
            pg = ctx.new_page()
            for box, cases in broken.items():
                self.open_box(pg, *boxes[box])
                for css, kinds in cases:
                    with self.subTest(screen=screen, box=box, css=css):
                        if '.katex' in css and not pg.query_selector('.katex'):
                            self.skipTest('offline: KaTeX comes from a CDN')
                        tag = pg.add_style_tag(content=css)
                        try:
                            found = pg.evaluate(FIND)
                        finally:
                            tag.evaluate('e => e.remove()')
                        self.assertTrue({f[0] for f in found} & set(kinds), found)


if __name__ == '__main__':
    unittest.main()
