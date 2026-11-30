#!/bin/bash
# 템플릿 한 장을 네 테마로 찍어 한 장에 모은다 (2×2: quarterly linen / commit sumi).
# 사용: design/themes/shot.sh <유형> <번호|이름> [출력 폴더]     예: shot.sh paper-review "손실 함수" /tmp/shots
# 새 템플릿을 더했거나 고쳤을 때 이 그림을 직접 보고 네 테마 모두 괜찮은지 확인한다. check.sh가 못 잡는 것(빈 공간, 어색한 줄바꿈)을 본다.
HERE=$(cd "$(dirname "$0")" && pwd)
Y=$1; KEY=$2; OUT=${3:-$(mktemp -d)}; mkdir -p "$OUT"
[ -n "$Y" ] && [ -n "$KEY" ] || { sed -n 2,3p "$0"; exit 1; }
python3 "$HERE/build.py" >/dev/null || exit 1
N=$(python3 "$HERE/build.py" show "$Y" "$KEY" | head -1 | python3 -c "
import sys, subprocess
label = sys.stdin.readline()[3:].split('|')[0].strip()
rows = [l.split('|') for l in subprocess.run(['python3', '$HERE/build.py', 'list', '$Y'], capture_output=True, text=True).stdout.splitlines() if l.startswith('| ')]
print(next((r[1].strip() for r in rows if r[2].strip() == label), ''))")
[ -n "$N" ] || { echo "템플릿을 찾지 못했다: $Y $KEY"; exit 1; }
for t in quarterly linen commit sumi; do
  P=$(mktemp -d)
  google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=1280,720 --virtual-time-budget=5000 \
    --user-data-dir="$P" --screenshot="$OUT/$t-$Y-$N.png" "file://$HERE/$t/$Y.html?thumb#$N" >/dev/null 2>&1
  rm -rf "$P"
done
python3 - "$OUT" "$Y" "$N" <<'PY'
import sys
out, y, n = sys.argv[1:4]
try:
    from PIL import Image
except ImportError:
    print('PIL 없음: 낱장만 저장했다 ->', out); sys.exit()
W, H = 1280, 720
sheet = Image.new('RGB', (W * 2 + 12, H * 2 + 12), (128, 128, 128))
for i, t in enumerate(['quarterly', 'linen', 'commit', 'sumi']):
    sheet.paste(Image.open('%s/%s-%s-%s.png' % (out, t, y, n)).resize((W, H)), ((i % 2) * (W + 12), (i // 2) * (H + 12)))
p = '%s/sheet-%s-%s.png' % (out, y, n)
sheet.save(p); print(p)
PY
