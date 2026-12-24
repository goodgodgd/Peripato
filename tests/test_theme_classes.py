"""Scene themes and the player share one document, so a player rule must not reach inside a slide."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLASS = re.compile(r'\.([a-zA-Z][\w-]*)')
# Already leaking into slides before this test (the home feed's cards and filter chips). Do not add to it.
OLD = {'.chips', '.chips button', '.card', '.card:hover', '.card:focus-visible'}


def selectors(css):
    css = re.sub(r'/\*.*?\*/|url\([^)]*\)', '', css.read_text(encoding='utf-8'), flags=re.S)
    for head in re.findall(r'([^{};]+)\{', css):
        yield from (s.strip() for s in head.split(',') if not s.strip().startswith('@'))


class ThemeClasses(unittest.TestCase):
    def test_no_player_rule_matches_by_theme_classes_alone(self):
        themes = [ROOT / 'design/themes/base.css', *ROOT.glob('design/themes/*/theme.css')]
        scene = {name for f in themes for s in selectors(f) for name in CLASS.findall(s)} - {'slide'}
        clashes = [s for s in selectors(ROOT / 'player/app.css')
                   if s not in OLD and '#' not in s and CLASS.findall(s) and set(CLASS.findall(s)) <= scene]
        self.assertEqual(clashes, [], 'scope these to the player (an id), or rename the theme class')


if __name__ == '__main__':
    unittest.main()
