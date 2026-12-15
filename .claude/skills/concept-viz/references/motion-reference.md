# 예시 영상의 움직임을 장면으로 다시 만들기 (motion reference)

예시 영상(유튜브 해설 영상 등)에서 마음에 드는 움직임을 골라 **Peripato 장면(scene.html, `data-play`, 오디오 시계 `seek`)으로 다시 만드는 절차**다. 분석이 목표가 아니라 **재현**이 목표다. 그래서 끝은 "원본과 재현을 같은 시계에서 대조해 통과"다.

근거: `research/13_visualization_motion.md` 5절 (IZYLqsy2A3o 움직임 3개, jBJPbYfbhuA 움직임 1묶음을 이 절차로 재현·대조, 2026-12-15). 결과 예시: `data/research/video-analysis/<영상id>/repro/`.

```
예시 영상 → ① 받기·색인 → ② 고를 움직임 찾기 → ③ Gemini에 재현용 표 묻기 → ④ motion.py로 재기
         → ⑤ 재현 사양(motion spec JSON) → ⑥ 장면 구현 → ⑦ 원본과 대조 → ⑧ data에 남기기
```

## 도구마다 믿을 것

| 정보 | 로컬 측정 (`motion.py`) | Claude Eyes (로컬) | agy Gemini (영상 클립을 봄) |
|---|---|---|---|
| 무엇이 움직이나 (이름·뜻) | 못 함 | 시트·burst를 보고 Claude가 붙임 | **잘함** [이것만 믿는다] |
| 어디서 어디로 (위치·크기) | **잰다** (픽셀) | burst 8fps로 눈으로 | 비율 0–1로 꽤 맞음 (jBJP ±0.01) — 측정으로 확인 |
| 언제 (시작 시각) | **잰다** (1/30초) | 컷·단어 시각 (whisper, 자막과 차 중앙값 0.1초) | 0.1–0.4초 오차 |
| 얼마나 (길이) | **잰다** | 못 함 (8fps면 0.5초에 4장) | **틀릴 때가 많다** (IZYL 0.45→0.9, 2.0→1.0) |
| 어떻게 (easing·튕김) | **잰다** (CSS 곡선 맞춤, 넘침 비율) | 못 함 | 말로는 맞을 때가 있다 ("튕김 1.08배" 맞음, "단어에 정확히 맞춤" 틀림) |
| 컷·장면 전환 | 화면 차분 | **잘함** (하드 컷 22/22) | 맞음 |
| 말과의 동기 | 자막 줄 시작과 비교 | 단어 시각 | **믿지 않는다** (IZYL에서 단어 동기화 틀림) |

원칙: **Gemini는 이름과 후보, 숫자는 motion.py.** Gemini가 준 위치·시각은 ④에서 어디를 잴지 고르는 데 쓴다.

## ① 받기·색인 (Claude Eyes)

- `eyes index <유튜브 주소>` — 영상을 받아 컷, 프레임 시트, 단어 자막, 화면 글자를 한 번에 만든다. 결과는 `~/.cache/eyes/youtube-<id>/` (`video.mp4` 포함).
  - 업로드 자막이 있으면 `--transcriber captions` (8.5분 영상 5분 반). 없으면 whisper.cpp CPU가 거의 실시간이라(19분 영상 24분) 필요한 구간만 잘라 색인한다.
  - HTTP 403이 나면 잠시 뒤 다시 한다(일시적).
- bear 설치 상태: `~/.local/bin/{eyes,ffmpeg,ffprobe,whisper-cli,yt-dlp}`, `eyes setup` = READY. 다른 기계는 `uv tool install git+https://github.com/moritzkremb/claude-eyes` 뒤 `eyes setup --fix` (sudo 없으면 ffmpeg 정적 빌드, whisper.cpp 소스 빌드를 직접).
- 받은 영상(mp4)은 `data`에 두지 않는다. 다시 받을 수 있다.

## ② 고를 움직임 찾기

- `eyes overview <ref>`의 컷 목록과 시트로 장면을 훑고, 후보 순간에 `eyes burst <ref> <초>` (1초에 8장)로 무엇이 어떤 경로로 움직이는지 본다.
- 고르는 기준: 개념의 과정을 보여 주는 움직임(쌓임, 계기, 순환, 대비, 등장 순서). 꾸밈만인 것은 뺀다 (SKILL.md 4.7 원칙 1).
- 고른 움직임마다 **영상 구간 10–60초**와 그때 내레이션 줄의 시작 시각(`eyes transcript --words`)을 적는다.

## ③ Gemini에 재현용 표 묻기 (agy 헤드리스)

공개 유튜브 영상만, `gemini-4-neon-medium`만. agy가 영상을 받아 클립을 잘라 모델에 넣는다(클립이 Google로 간다 — 공개 영상이라 허용). 한 구간에 약 3분, 10만 토큰대.

```bash
agy -p "$(cat prompt.txt)" --model gemini-4-neon-medium --output-format json --dangerously-skip-permissions > out.json
```

`prompt.txt` (구간과 주소만 바꾼다, 원본 `data/research/video-analysis/jBJPbYfbhuA/gemini/p_jBJP_30_40.txt`):

```
다음 공개 유튜브 영상의 <A>초부터 <B>초까지만 직접 보고(화면과 소리) 모션 그래픽 움직임을 분석해 주세요: <주소>
목적: 이 움직임을 웹 장면(HTML/SVG + CSS 애니메이션)으로 다시 만들려 한다. 그래서 움직임마다 아래 칸을 채운 표로 답하세요.
- id, 무엇이 움직이나(요소 이름·색·모양), 어디서 어디로(화면 위치를 가로·세로 비율 0~1로, 크기·모양 변화),
- 시작 시각(초, 소수 첫째 자리), 걸린 시간(초), 움직임 종류(페이드/커짐/이동/선 그리기/모핑/색 바뀜/카메라),
- 속도감(일정/천천히 시작/천천히 멈춤/둘 다/튕김), 여러 요소면 시차(초),
- 그 순간 내레이션의 단어(움직임이 어느 단어와 같이 시작하나), 이 움직임이 전하려는 뜻 한 줄.
규칙: 확실하지 않으면 "불확실", 못 봤으면 "모름". 지어내지 마세요. 한국어로.
```

"무엇을 분석해 달라"가 아니라 **"다시 만들 칸을 채워 달라"**고 물어야 위치·크기·시차까지 나온다. 일이 끝나면 agy가 받은 영상(`~/.gemini/antigravity-cli/brain/<대화id>/scratch/*.mp4`)을 지운다.

## ④ motion.py로 재기

`studio/tools/motion.py track`: 영상(또는 프레임 폴더)에서 한 요소를 ROI(화면 비율 x,y,w,h) 안의 색으로 골라 1/30초마다 상자·중심·면적·평균 밝기를 재고, `--fit`이 가장 잘 맞는 CSS 애니메이션(easing, 시작, 길이)과 t10/t50/t90을 낸다.

```bash
V=~/.cache/eyes/youtube-<id>/video.mp4
# 커지기·자라기: 오른쪽 끝 x1 (또는 면적)
.venv/bin/python studio/tools/motion.py track $V --start 33 --dur 2 --roi 0.18,0.28,0.2,0.22 --bright 200 --fit x1 --win 33.2,34.4 --csv char_o.csv
# 페이드: 평균 밝기 lum (색 맞춤은 거의 불투명해져야 잡혀서 늦게 나온다)
.venv/bin/python studio/tools/motion.py track $V --start 33 --dur 2 --roi 0.234,0.583,0.086,0.07 --bright 120 --fit lum --csv label_o.csv
```

- 요소 고르기: 색이 분명하면 `--color '#rrggbb' --tol 40`, 흰 점·흰 그림이면 `--bright 200`. ROI는 그 요소만 들어가게 좁게(③의 위치를 쓴다).
- 무엇을 맞추나: 왼쪽에서 자라는 막대 `x1`, 커짐 `x1`(중심 고정이면 한쪽 끝), 세로 막대 `y0`, 이동 `cx`/`cy`, 점이 경로를 돎 → `compare --path`, 페이드 `lum`, 칸 채우기·개수는 `area`.
- **튕김(넘침)**: CSV의 폭(`x1−x0`) 최댓값 / 마지막 값. jBJP 캐릭터 1.086 → `cubic-bezier(.34,1.56,.64,1)` (`out-back`)로 1.099.
- 가운데에서 커지는 것도 `x1`로 맞춘다. 보이기 전 자리는 두 끝이 함께 움직이면 상자 가운데로 채운다(도구가 알아서 한다).
- **easing을 하나로 못 정할 때**: 0.4–0.5초 움직임은 후보 곡선의 rmse 차가 0.001–0.005라 계열을 가르지 못한다. 그때는 강의 하나에 한 계열(대칭 ease-in-out, 등장은 out-cubic)로 통일한다.
- **시작 시각은 줄 시작과 비교**: 움직임은 대개 단어가 아니라 **문장(자막 줄) 시작**에 붙는다(IZYL 비용 막대: 줄 시작 +0.04초, 단어 "학습 비용"보다 2.6초 앞). 줄 시작부터의 간격이 장면의 `--d`가 된다.
- 카운터 숫자는 OCR(0.3초 간격)로 키프레임을 읽는다.

## ⑤ 재현 사양 (motion spec JSON)

장면을 쓰기 전에 잰 값을 한 파일에 적는다. 장면은 이 파일만 보고 쓸 수 있어야 한다. 형식 `peripato-motion-spec/1`:

```json
{
 "format": "peripato-motion-spec/1",
 "source": {"video": "<id>", "url": "…", "frame": [1280, 720], "fps": 30, "window": [30.0, 40.0],
            "measured_with": "motion.py track …; names from Gemini"},
 "motions": [
  {"id": "M", "name": "무엇이 어떻게 (한 줄)", "concept": "이 움직임이 전하는 뜻",
   "cue": {"step": 1, "line": "그 문장", "line_start": 33.27},
   "elements": [
    {"id": "char_l", "what": "요소와 원본 픽셀 자리 (x0,y0)-(x1,y1)",
     "from": {"transform": "scale(0)"}, "to": {"transform": "scale(1)"}, "origin": "center",
     "t0": 33.29, "d": 0.02, "dur": 0.6, "easing": "cubic-bezier(.34,1.56,.64,1)",
     "measured": {"metric": "x1", "best": "out-back 0.63s rmse 0.006", "overshoot": 1.086}},
    {"id": "char_r", "same_as": "char_l", "what": "…", "t0": 33.69, "d": 0.42}
   ]}
 ],
 "repro": {"scene": "scenes/s01/scene.html",
           "compare": [{"element": "char_l", "metric": "x1", "rmse": 0.022, "lag50": 0.003}],
           "pass": "…", "gaps": ["못 맞춘 것"]},
 "gemini_vs_measured": {"char": "Gemini 값과 측정이 어디서 맞고 틀렸나"}
}
```

- 시각은 모두 **원본 영상 시계**. `d` = `t0 − cue.line_start` (장면에서는 `data-play` 단계 시작부터의 간격 `--d`).
- `from`/`to`는 CSS 속성 그대로. 같은 움직임의 반복은 `same_as`로 줄인다. 여러 번 도는 것은 `cycles: [{t0, dur, easing}]`, 일정 박자 채우기는 `schedule: [{범위, t_half_first, interval}]`, 숫자는 `keys: [[t, 값], …]` (IZYL 예: `data/research/video-analysis/IZYLqsy2A3o/repro/motion_spec.json`).
- 값을 어디서 얻었는지 `measured`에 남긴다. Gemini에서만 온 값은 `"from_gemini": true`로 표시한다.

## ⑥ 장면 구현

- 연구용 재현은 스크래치 강의 폴더에서 한다: `lesson.py init <스크래치>/…`, 장면 하나, 대본 줄마다 `cue`. 원본 좌표를 그대로 쓰려고 장면 안에 원본 크기(1280×720, 또는 `viewBox="0 0 854 480"` svg)의 판을 절대 위치로 깐다.
- 움직임은 SKILL.md 4.7 규약대로: `data-play="k"` 단계 = 그 문장의 `cue`, 요소의 평소 스타일 = 끝 그림, `@keyframes s01-…{from{…}}`만, 시차는 `style="--d:.42s"`. 공용 부품(`mv-grow`, `mv-in`, `mv-path`, `mv-count` …)이 맞으면 그것을 쓴다.
- 실제 강의로 옮길 때는 원본 그림·글꼴을 베끼지 않는다. **움직임(시각·길이·곡선·순서·시차)만** 가져오고 그림은 테마 토큰으로 새로 그린다.

## ⑦ 원본과 대조

```bash
.venv/bin/python studio/tools/lesson.py deck <편>
.venv/bin/python studio/tools/motion.py shots <편> s01 --step 1 --from 0 --to 1.2 --every 0.0333 -j 8
.venv/bin/python studio/tools/motion.py track <편>/build/motion --pattern 's01_1_t*.png' --start <줄 시작> --roi … --csv char_r.csv
.venv/bin/python studio/tools/motion.py compare char_o.csv char_r.csv --metric x1 --win 33.2,34.4
```

- 재현 shots의 `--start`는 그 단계 문장의 원본 시작 시각이다. 그래야 두 곡선이 같은 시계에 놓인다.
- **통과**: 진행 곡선 rmse < 0.06, 50% 시차 |lag50| < 0.1초 또는 움직임 길이의 5%(긴 채우기). 넘침이 있으면 넘침 비율 차 < 0.03.
- 재현 shots는 단계의 0초에서 시작해도 된다. 첫 프레임에 요소가 안 보이면(area 0) 그 값이 시작값이고, 움직임이 바로 이어져도 거절하지 않는다. 첫 프레임에 이미 보이면서 움직이고 있으면(창이 움직임 중간에서 시작) 여전히 거절한다.
- 값을 못 내면(요소가 안 움직이거나 한 번도 안 보임) `compare`는 0이 아닌 종료 코드와 어느 쪽(orig/repro)인지 이유를 낸다. 출력이 `None`이면서 통과한 것처럼 끝나지 않는다.
- 원본 창(`--win`)은 움직임 앞뒤에 멈춘 프레임이 몇 장씩 들어가게 잡는다. 진행 0과 1을 양 끝 3장의 중앙값으로 정한다.
- 원본/재현 프레임을 위아래로 붙인 시트(중간 한 장, 끝 한 장)를 눈으로 본다.
- 2026-12-16 다시 따라 해 봄: IZYL 막대 A(bar1) 재현 shots 0초 시작 → rmse 0.027 · lag50 0.023초 (통과).
- 지금까지의 결과: IZYL 막대 rmse 0.010–0.022, 토큰 칸 0.010–0.017, 점 순환 0.044 · lag50 0.008초; jBJP 캐릭터 0.022–0.031, 라벨 0.009–0.023 · lag50 ≤0.03초, 넘침 1.099 vs 1.086.

## ⑧ data에 남기기

`data/research/video-analysis/<영상id>/` (git 제외, `data`는 apps-data 링크):

| 폴더 | 내용 |
|---|---|
| `eyes/` | overview, shots, 단어 자막 (Eyes 캐시에서 복사) |
| `gemini/` | 프롬프트 `p_*.txt`, 원본 응답 `out_*.json`, 대조 프레임 `verify/` |
| `measure/`, `sheets/` | 영상 전체 움직임 타임라인, 접촉 시트 |
| `repro/` | `motion_spec.json`, 원본/재현 CSV(`*_o.csv`, `*_r.csv`), 대조 시트 PNG, 재현 장면 `scenes/`, `outline.json` |

## 하지 않는 것

- Gemini의 길이·easing·단어 동기화 숫자를 그대로 장면에 넣지 않는다.
- 비공개 영상, 개인 파일을 Gemini에 보내지 않는다. 유료 API·가입을 쓰지 않는다.
- 0.5초 움직임을 8fps 이하 프레임으로 판단하지 않는다(30fps로 잰다).
