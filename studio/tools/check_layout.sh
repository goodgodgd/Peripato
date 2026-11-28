#!/bin/bash
# 장면 자동 레이아웃 검사 (scene-author 스킬 4절 1번).
# 사용: studio/tools/check_layout.sh <강의 HTML 파일...>
# 장면마다 마지막 단계에서 보이는 요소의 아래 끝이 무대 y 620을 넘거나, 글자가 18px보다 작으면 줄마다 보고한다.
# .srcnote(출처)와 KaTeX 내부는 뺀다. 문제가 없으면 CLEAN. 페이지는 Peripato.watch(design/assets/player.js)로 동작해야 한다.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
for f in "$@"; do
  src=$(realpath "$f")
  python3 - "$src" "$TMP/page.html" "$HERE/layout_checker.js" <<'PY'
import sys, os
src, dst, chk = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
base = 'file://' + os.path.dirname(src) + '/'
s = s.replace('<head>', '<head><base href="' + base + '">', 1)
s = s.replace('</body>', '<script>' + open(chk, encoding='utf-8').read() + '</script></body>')
open(dst, 'w', encoding='utf-8').write(s)
PY
  echo "== $f"
  timeout 90 google-chrome --headless=new --no-sandbox --disable-gpu --window-size=1440,900 --virtual-time-budget=9000 --dump-dom "file://$TMP/page.html" 2>/dev/null | python3 -c "
import sys,re,html
m=re.search(r'<pre id=\"__chk\">(.*?)</pre>', sys.stdin.read(), re.S)
print(html.unescape(m.group(1)) if m else 'NO RESULT (JS error?)')"
done
