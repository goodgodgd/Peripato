#!/bin/bash
# 테마 덱 자동 레이아웃 검사. 사용: design/themes/check.sh [유형...]   (TH="quarterly linen" 으로 테마 한정)
# 장마다 검사: 보이는 요소가 y 32-640, x 40-1240 안인가, 글자 22px 이상·굵기 400 이상인가,
# 글자가 카드·그림 밖으로 나갔는가, 글자끼리 겹치는가, 라벨 줄·제목 줄이 넘치는가. 문제가 없으면 CLEAN.
HERE=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
python3 "$HERE/build.py" >/dev/null || exit 1
for t in ${TH:-quarterly linen commit sumi}; do for y in ${@:-paper-review lineage theory stack}; do
python3 - "$HERE/$t/$y.html" "$TMP/page.html" "$HERE/check.js" <<'PY'
import sys, os
src, dst, chk = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
s = s.replace('<head>', '<head><base href="file://' + os.path.dirname(src) + '/">', 1)
s = s.replace('</body>', '<script>' + open(chk, encoding='utf-8').read() + '</script></body>')
open(dst, 'w', encoding='utf-8').write(s)
PY
echo "== $t/$y"
timeout 90 google-chrome --headless=new --no-sandbox --disable-gpu --window-size=1430,720 --virtual-time-budget=9000 --dump-dom "file://$TMP/page.html" 2>/dev/null | python3 -c "
import sys,re,html
m=re.search(r'<pre id=\"__chk\">(.*?)</pre>', sys.stdin.read(), re.S)
print(html.unescape(m.group(1)) if m else 'NO RESULT (JS error?)')"
done; done
