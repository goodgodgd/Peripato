"""lesson.py check on an episode's reading.json (reading-notes skill): the scene ids and order, the form, and what the
player's own md() leaves raw on the page: common marks it does not draw (a help, not every form), formulas KaTeX cannot draw. No reading.json is a warning,
never a failure: the lectures made before it have none.

Run from the repo root:  .venv/bin/python -m unittest tests.test_reading_check
"""
import contextlib
import copy
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
import unittest.mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))
import lesson as L  # noqa: E402

GOOD = {'lesson': 'quant-01', 'version': 1, 'scenes': [
    {'id': 's00', 'summary': ['기대값은 $E = pW - (1-p)L$이다.', '`a$b` 코드와 **굵게**.'],
     'details': '### 1. 기호\n\n- $p$: 승률\n- $a < b$\n  이어서\n\n1. 첫째\n2. 둘째\n\n$$\\begin{aligned}\na &= \\frac{1}{2} \\\\\n  - b\n'
                '\\end{aligned}$$\n\n5 < 6 이고 $\\sqrt{x^*} \\le y^*$, -3%다. `2 * 3`, a_b_c, #1 순위, P(A|B), a[0], 학습_데이터_분할, [0,1] (예: 0.5), $30\\%$, **두\n줄**.\n\n'
                '`loss` > 0이면\n\n`a` - `b`\n\n`x` # 주석\n\n$x$ > 0이면\n\n|x|는 절댓값\n\nN < M 이고 K>3, `f[0](x)`, `N<M`, $N<M$, 3~5, `**`와 `$`\r\n끝\n\n$$\ne = u\n$$\n\n$$\\begin{aligned}\nu &= 1 \\\\\ni &= 2\n\\end{aligned}$$'},
    {'id': 's01', 'summary': ['하나.', '둘.', '셋.', '넷.', '다섯.'], 'details': '여섯.'}]}

# (text the reading view does not draw, what check says of it)
RAW = [('<b>굵게</b>', 'HTML'), ('줄<br>바꿈', 'HTML'), ('<a href="x">글</a>', 'HTML'), ('가&nbsp;나', 'an HTML entity'),
       ('<del>줄</del>', 'HTML'), ('<details open>글', 'HTML'), ('<font color=red>글', 'HTML'), ('가 &#x2014; 나', 'an HTML entity'), ('&frac12;', 'an HTML entity'),
       ('## 제목', 'a heading'), ('#### 제목', 'a heading'), ('###제목', 'a heading'), ('- ### 제목', 'a heading'), ('### 제목 ###', 'a heading'),
       ('제목\n--', 'a rule or an underlined'), ('제목\n=', 'a rule or an underlined'), ('위\n\n*****', 'a * outside'),
       ('| a | b |', 'a table'), ('표\n| a | b |', 'a table'), ('a | b\n---|---\n1 | 2', 'a table'),
       ('a | b\n:-:|:-:\n1 | 2', 'a table'), ('a | b\n-|-\n1 | 2', 'a table'), ('- [ ] 할 일', 'a task list'),
       ('[글](http://x)', 'a link'), ('![그림](a.png)', 'a link'), ('[부록](readme)', 'a link'), ('[1]: http://x', 'a link'),
       ('[부록](docs/a.md "설명")', 'a link'), ('[1]: docs/a.md', 'a link'), ('* 하나', 'a * outside'), ('+ 하나', 'a list other'), ('위\n*\n아래', 'a * outside'), ('`코드`[글](u)', 'a link'), ('abc[글](u)', 'a link'), ('PPO[paper](ppo.pdf)', 'a link'), ('[부록 [A] 유도](docs/a.md)', 'a link'),
       ('[글][1]', 'a link'), ('위\n[여러\n줄]: a.md', 'a link'), ('f[0](x)', 'a link'), ('<div 글', 'HTML'), ('N<M', 'HTML'), ('표\n:-:', 'a table'), ('1) 하나', 'a list other'),
       ('- - 둘', 'a list other'), ('- 하나\n  - 둘', 'an indented list'), ('¶ 문단', '¶'), ('```\nx\n```', 'a ``` block'),
       ('~~취소~~', 'a strikethrough'), ('값은 5$다', 'a $ that is not math'), ('> 인용', 'a quote'), ('- > 인용', 'a quote'),
       ('위\n\n---\n\n아래', 'a rule'), ('위\r\n---\r\n아래', 'a rule'), ('이 *기울임*은', 'a * outside'), ('abc*글*', 'a * outside'), ('**굵게**_글_', 'a _ at the edge'), ('이 _기울임_은', 'a _ at the edge'),
       ('이 *`코드`*는', 'a * outside'), ('이 *승률 * 이익*이', 'a * outside'), ('_가 _ 나_', 'a _ at the edge'), ('2*3', 'a * outside'), ('`x`_', 'a _ at the edge'), ('***강조***', 'a * outside'), ('__굵게__', 'a _ at the edge'), ('**굵게', 'a * outside'), ('**앞\n\n뒤**', 'a * outside'),
       ('**앞 $$x$$ 뒤**', 'a * outside'), ('- **하나\n- 둘** 끝', 'a * outside'), ('### 소**제목\n본문** 이다', 'a * outside'),
       ('식 \\(x^2\\)', 'a \\ outside math'), ('30\\%', 'a \\ outside math'), ('$3 \times 10$', 'a control character'),
       ('$E = 30% - 2%$', 'a % that hides'), *(('$$a \n%s b$$' % c, 'a \\n that became') for c in (
           'eq abla eg ot otin exists mid leq geq less gtr sim parallel onumber olimits warrow earrow').split()),
        ('$$a \\\\% b$$', 'a % that hides')]


needs_chrome = unittest.skipUnless(shutil.which('google-chrome'), 'needs google-chrome (lesson.py check)')


class ReadingCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = pathlib.Path(tmp.name).resolve() / '2026.12.22_quant' / 'episodes' / '01'
        for sid in ('s00', 's01'):
            (self.d / 'scenes' / sid).mkdir(parents=True)
            (self.d / 'scenes' / sid / 'scene.html').write_text('<section class="slide"><h2>제목</h2></section>', encoding='utf-8')
        self.outline = {'type': 'theory', 'scenes': [{'id': 's00'}, {'id': 's01'}]}
        (self.d / 'outline.json').write_text(json.dumps(self.outline), encoding='utf-8')

    def write(self, reading):
        (self.d / 'reading.json').write_text(reading if isinstance(reading, str) else json.dumps(reading), encoding='utf-8')

    def problems(self, change):
        r = copy.deepcopy(GOOD)
        change(r)
        self.write(r)
        return L.reading_problems(self.d, self.outline)[0]

    def test_every_scene_once_in_page_order(self):
        for change, said in ((lambda r: r['scenes'].pop(), 'no text for s01'),
                             (lambda r: r['scenes'][1].update(id='s07'), 'no text for s01; no such scene: s07'),
                             (lambda r: r['scenes'].reverse(), 'page order'),
                             (lambda r: r['scenes'].append(r['scenes'][0]), 'page order')):
            with self.subTest(said=said):
                probs = self.problems(change)
                self.assertEqual(len(probs), 1, probs)
                self.assertIn(said, probs[0])

    def test_form(self):
        s0 = lambda r: r['scenes'][0]  # noqa: E731
        for change, said in ((lambda r: r.update(lesson='quant-02'), "lesson is 'quant-02', not 'quant-01'"),
                             (lambda r: r.pop('version'), 'version'),
                             (lambda r: s0(r).update(summary='글'), 'summary must be a list'),
                             (lambda r: s0(r).update(summary=['하나']), 'summary must be a list of 2-5'),
                             (lambda r: s0(r).update(summary=['가'] * 6), 'summary must be a list of 2-5'),
                             (lambda r: s0(r).update(summary=['가', ' ']), 's00 summary: must be a text'),
                             (lambda r: s0(r).pop('details'), 's00 details: must be a text')):
            with self.subTest(said=said):
                probs = self.problems(change)
                self.assertEqual(len(probs), 1, probs)
                self.assertIn(said, probs[0])
        for bad in ('{', '[]', '{"scenes": {}}', '{"scenes": ["s00"]}'):
            with self.subTest(bad=bad):
                self.write(bad)
                self.assertEqual(len(L.reading_problems(self.d, self.outline)[0]), 1)

    def check(self):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            ok = L.check(self.d)
        return ok, buf.getvalue()

    def check_texts(self, texts):
        """check on a lesson with one scene for each of the texts, as its details."""
        for i in range(len(texts)):
            (self.d / 'scenes' / ('s%02d' % i)).mkdir(exist_ok=True)
        self.write({'lesson': 'quant-01', 'version': 1, 'scenes': [
            {'id': 's%02d' % i, 'summary': ['하나.', '둘.'], 'details': t} for i, t in enumerate(texts)]})
        return self.check()

    @needs_chrome
    def test_what_the_page_would_show_raw(self):
        ok, out = self.check_texts([t for t, _ in RAW])
        self.assertFalse(ok)
        for i, (text, said) in enumerate(RAW):
            with self.subTest(text=text):
                self.assertIn('reading.json s%02d details: %s' % (i, said), out)
        self.assertIn('s00 details: HTML: "<b>굵게</b>"', out)       # and shows where

    @needs_chrome
    def test_check_warns_without_it_and_fails_on_a_bad_one(self):
        ok, out = self.check()
        self.assertTrue(ok)
        self.assertRegex(out, r'^CLEAN\nwarn no reading\.json')
        self.write({**GOOD, 'scenes': GOOD['scenes'][:1]})
        ok, out = self.check()
        self.assertFalse(ok)
        self.assertNotIn('CLEAN', out)
        self.assertIn('no text for s01', out)
        self.write(GOOD)
        ok, out = self.check()
        self.assertTrue(ok, out)
        self.assertRegex(out, r'^CLEAN\n(warn reading\.json: KaTeX did not load.*\n)?$')
        self.assertEqual(self.check_texts(['수식이 없다.', '여기도.']), (True, 'CLEAN\n'))      # offline too

    @needs_chrome
    def test_formulas_katex_does_not_draw(self):
        ok, out = self.check_texts(['$$\\frac{1}{$$', '값 $\\htmlData{in=2}{x^2} + 1$', '$\\nosuch$', '$x^2$',
                                   '$\\genfrac(){0pt}{\\displaystyle}{n}{k}$'])
        if 'KaTeX did not load' in out:
            self.skipTest('offline: KaTeX comes from a CDN')
        self.assertFalse(ok)
        self.assertRegex(out, r'reading\.json s00 details: .*KaTeX parse error')
        self.assertIn('reading.json s01 details: KaTeX does not draw \\htmlData', out)
        self.assertRegex(out, r'reading\.json s02 details: .*nosuch')
        self.assertNotIn('s03', out)
        self.assertIn('reading.json s04 details: KaTeX does not draw \\genfrac', out)       # throws, no red text on the page

    @needs_chrome
    def test_texts_that_were_not_drawn_are_a_problem(self):
        self.write(GOOD)
        with unittest.mock.patch.object(L, 'player_md', lambda: 'function md(){ throw 1; }'):
            ok, out = self.check()
        self.assertFalse(ok)
        self.assertIn('not drawn', out)

    def test_formulas_that_were_not_tried_are_a_warning(self):
        self.write(GOOD)
        page = '<pre id="__chk">CLEAN</pre><pre id="__rd" hidden="" class="untried"></pre>'
        with unittest.mock.patch.object(L, 'chrome', lambda *a, **k: unittest.mock.Mock(stdout=page)):
            self.assertEqual(self.check(), (True, 'CLEAN\nwarn reading.json: KaTeX did not load, its math was not tried\n'))

    def test_no_md_in_the_player_stops_and_leaves_nothing_behind(self):
        self.write(GOOD)
        (self.d / 'app.js').write_text('const esc = 1;', encoding='utf-8')
        with unittest.mock.patch.object(L, 'PLAYER_JS', self.d / 'app.js'), self.assertRaisesRegex(SystemExit, 'md'):
            L.check(self.d)
        self.assertEqual(list(self.d.glob('build/*')), [])


if __name__ == '__main__':
    unittest.main()
