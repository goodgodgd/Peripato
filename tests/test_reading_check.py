"""lesson.py check on an episode's reading.json (reading-notes skill): the scene ids and order, the form, the markdown the
reading view does not draw, and formulas KaTeX cannot draw. No reading.json is a warning, never a failure: the lectures
made before it have none.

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

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio' / 'tools'))
import lesson as L  # noqa: E402

GOOD = {'lesson': 'quant-01', 'version': 1, 'scenes': [
    {'id': 's00', 'summary': ['기대값은 $E = pW - (1-p)L$이다.', '`a$b` 코드와 **굵게**.'],
     'details': '### 기호\n\n- $p$: 승률\n- $a < b$\n\n1. 첫째\n2. 둘째\n\n$$\\frac{1}{2}\n+ 1$$\n\n5 < 6 이고 -3%다. 2 * 3 * 4, #1 순위, **두\n줄**.\n\n'
                '`loss` > 0이면\n\n`a` - `b`\n\n`x` # 주석\n\n$x$ > 0이면'},
    {'id': 's01', 'summary': ['하나.', '둘.', '셋.', '넷.', '다섯.'], 'details': '여섯.'}]}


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

    def test_good_text_has_no_problem_and_its_math_is_found(self):
        self.write(GOOD)
        probs, math = L.reading_problems(self.d, self.outline)
        self.assertEqual(probs, [])
        self.assertEqual([m[1:] for m in math], [('E = pW - (1-p)L', False), ('\\frac{1}{2}\n+ 1', True), ('p', False), ('a < b', False),
                                               ('x', False)])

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

    def test_markdown_the_page_does_not_draw(self):
        for text, said in (('<b>굵게</b>', 'HTML'), ('줄<br>바꿈', 'HTML'), ('## 제목', 'a heading'), ('#### 제목', 'a heading'),
                           ('| a | b |', 'a table'), ('[글](http://x)', 'a link'), ('* 하나', 'a bullet'),
                           ('- 하나\n  - 둘', 'an indented list'), ('¶ 문단', '¶'), ('```\nx\n```', 'a ``` block'),
                           ('값은 5$다', 'a $ that is not math'), ('**굵게', 'a ** without its pair'),
                           ('**앞\n\n뒤**', 'a ** without its pair'), ('###제목', 'a heading'), ('> 인용', 'a quote'),
                           ('위\n\n---\n\n아래', 'a rule'), ('이 *기울임*은', 'italics'),
                           ('이 *`코드`*는', 'italics'), ('**앞 $$x$$ 뒤**', 'a ** without its pair')):
            with self.subTest(text=text):
                probs = self.problems(lambda r: r['scenes'][1].update(details=text))
                self.assertEqual(len(probs), 1, probs)
                self.assertIn('reading.json s01 details: ' + said, probs[0])
        self.assertIn('<b>', self.problems(lambda r: r['scenes'][1].update(details='긴 문단의 가운데에 <b>굵게</b> 쓴 글'))[0])   # shows where

    @unittest.skipUnless(shutil.which('google-chrome'), 'needs google-chrome (lesson.py check)')
    def test_check_warns_without_it_and_fails_on_a_bad_one(self):
        def check():
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                ok = L.check(self.d)
            return ok, buf.getvalue()
        ok, out = check()
        self.assertTrue(ok)
        self.assertRegex(out, r'^CLEAN\nwarn no reading\.json')
        self.write({**GOOD, 'scenes': GOOD['scenes'][:1]})
        ok, out = check()
        self.assertFalse(ok)
        self.assertNotIn('CLEAN', out)
        self.assertIn('no text for s01', out)
        bad = copy.deepcopy(GOOD)
        bad['scenes'][1]['details'] = '$$\\frac{1}{$$'
        self.write(bad)
        ok, out = check()
        if 'KaTeX did not load' in out:
            self.skipTest('offline: KaTeX comes from a CDN')
        self.assertFalse(ok)
        self.assertRegex(out, r'^reading\.json s01 details: KaTeX parse error')
        self.write(GOOD)
        self.assertEqual(check(), (True, 'CLEAN\n'))


if __name__ == '__main__':
    unittest.main()
