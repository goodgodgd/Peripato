---
name: scene-author
description: Peripato 장면 HTML(scene.html)을 만들고 검수할 때 항상 쓴다. 1280×720 무대, 대사 큐에 맞춰 단계적으로 나타나는 data-in 규약, 자막 자리, 출처 표기, 유형별 색, 헤드리스 브라우저 스크린샷 검수 절차를 정한다.
---

# 장면 HTML

시안과 동작하는 엔진: `/home/ian/work/Peripato/design/` (`assets/player.js`, `assets/peripato.css`, 유형별 예시 4종). 새 장면은 이 예시들과 같은 문법으로 쓴다.

## 1. 무대

- 크기 **1280×720 px**. 위치는 px로 쓴다. 플레이어가 화면에 맞춰 축소·확대한다.
- **아래 100px(y > 620)은 비운다** — 재생 중 자막이 그 자리에 뜬다. 보이는 요소는 모두 y 40–620 안에.
- 제목: `.s-title` (작은 머리말 `.kick` + `h2` 44px). 본문 글자 **24px 이상**, 보조 설명 18px 이상.
- 출처: `.srcnote` (오른쪽 위 작은 글씨). 모든 장면에 있다.
- 색: 유형색 하나 + 중립색. 논문 리뷰 파랑 `#6ea8ff`, 계보 보라 `#c084fc`, 이론 초록 `#3ecf8e`, 스택 주황 `#f5a524`. 색은 의미 구분에만 쓴다.
- 대본 줄 형식은 `[who, text, step, sec]` (sec는 pause 줄의 멈춤 초).
- 공용 부품: `.card`, `.chipx`, `.big`/`.mid`/`.sm`, `.code`(+ `.k .f .s .c .n` 강조), `.tex`(KaTeX).

## 1.5 테마와 페이지 형식 (모양은 여기를 따른다)

- 최종 테마는 4개다: `quarterly`(밝음·학술지), `linen`(밝음·카드), `commit`(어두움·터미널), `sumi`(어두움·먹색). 위치: `/home/ian/work/Peripato/design/themes/` (`README.md`, `index.html`).
- 강의 유형마다 **페이지 형식 견본 덱**이 있다: `design/themes/<테마>/<유형>.html` (원본은 `src/<유형>.html`). 장면을 만들 때 그 유형 덱에서 같은 페이지 유형을 찾아 배치와 클래스를 그대로 쓴다. 한 강의는 테마 하나만 쓴다.
- 색·서체·모양은 `<테마>/theme.css`의 토큰으로만 쓴다. 장면에 색을 직접 적지 않는다.
- **글자 크기·여백은 테마 규칙이 1절보다 우선한다**: 본문 32px 이상, 보조·표 셀·코드 26px 이상, 라벨·출처 22px 이상, 제목 52px 한 줄, 보이는 요소는 y 32–640(아래 80px이 자막 자리). 1절의 수치(44px 제목, 24px 본문, y 620)와 유형색은 `design/assets` 예시 엔진 기준이다.
- 검사: `design/themes/check.sh` (결과 CLEAN).

## 2. 단계 규약 (대사와 맞물림)

- 대본 줄의 `cue` 값 = 장면의 현재 단계. 단계가 바뀌면:
  - `data-in="k"`: 단계 ≥ k이면 나타남 (`.pop` 커지며, `.left` 왼쪽에서)
  - `data-out="k"`: 단계 ≥ k이면 사라짐
  - `data-dim="k"`: 단계 ≥ k이면 흐려짐 (지나간 내용)
  - `data-hl="k,m"`: 단계가 k 또는 m일 때 강조
  - SVG 선: `<path class="draw" pathLength="1" data-in="k">` → 그려지며 나타남 (부모 `<g data-in>` 안에 있어도 된다)
  - 수식: `<div class="tex" data-tex="\nabla_\theta J(\theta)">`
- 등장 효과는 CSS `translate`·`scale`로 처리된다. 요소의 `transform`(가운데 정렬, SVG transform 속성)은 그대로 써도 된다.
- 한 장면에 단계는 3–8개. 대사 한두 줄마다 화면이 한 번 바뀌는 정도.
- 실제 패키지에서는 장면이 `window.scene = { duration, seek(t), play(), pause() }`를 노출하고, 플레이어가 오디오 시각으로 `seek(t)`를 부른다. 단계 규약은 그 안에서 같은 방식으로 동작한다.

## 3. 시각화 문법 (유튜브 우수 사례에서 뽑은 12개, research/07 C절)

| # | 패턴 | 언제 | 구현 힌트 |
|---|---|---|---|
| 1 | 거시→미시 줌 | 복잡한 구조 | 장면 A: 2–4블록 → 장면 B: 한 블록 확대 (12노드 이하) |
| 2 | 상시 shape 범례 | 텐서 차원 추적 | 왼쪽 아래 고정 범례, 화살표 위 `[B, T, D]` |
| 3 | 데이터 흐름선 | 순전파·통신·파이프라인 | `path.draw` 단계별, 조건·skip은 점선·다른 색 |
| 4 | 수식-도형 색 매칭 | 수식 항의 의미 | KaTeX `\textcolor`와 SVG stroke 같은 색, 같은 `data-hl` |
| 5 | 수식 1줄 전개 + 항 소거 | 유도·증명 | 행마다 `data-in`, 사라지는 항은 다음 단계에 줄긋기·`data-dim` |
| 6 | 2D 장난감 반례 | 기존 방법이 왜 실패하나 | 점·궤적 3–5개, `onStep`에서 평균 충돌 등 |
| 7 | 좌우 병렬 대조 | A vs B, before/after | 2열 같은 행 높이, 한 행씩 동시에 |
| 8 | 시간축 계보 DAG | 발전사, 시리즈 지도 | 가로 연도·세로 갈래, 계승 실선/대안 점선 주황/결합 초록 |
| 9 | 분포·막대 변화 | 확률·스케줄·분산 | `onStep`에서 높이 transition |
| 10 | 덩어리 코드 강조 + 옆 설명 | 10–20줄 코드 | 현재 덩어리만 진하게, 오른쪽 설명 카드 교체 (`data-in`/`data-out`) |
| 11 | 버그→수정 대조 | 흔한 실수 | 빨간 카드(버그·증상) → 초록 카드(1줄 수정·정상) |
| 12 | 누적 진행 체크포인트 | 3–5분마다 중간 요약 | 0장 목차 칩 재등장: 끝난 구간 체크, 현재 강조, 남은 구간 흐림 |

장면마다 패턴 하나를 주로 쓰고, `youtube_research.json`의 `visual_patterns` 제안을 먼저 본다.

## 4. 검수 (반드시)

1. **자동 레이아웃 검사 (먼저)**: `/home/ian/work/Peripato/studio/tools/check_layout.sh <lesson.html>` (헤드리스 Chrome) — 장면마다 마지막 단계에서 보이는 요소의 아래 끝 ≤ 620, 글자 ≥ 18px(`.srcnote` 제외), 무대 가로 넘침 0. 위반이 0일 때까지 고친다.
2. 단계마다 스크린샷: `google-chrome --headless=new --no-sandbox --window-size=1440,900 --virtual-time-budget=5000 --screenshot=review/sNN_k.png "file://…/lesson.html?s=N&step=k"`
3. 스크린샷을 직접 보고 확인: 겹침, 잘림, 빈 공간, 글자 크기, 아래 100px(y > 620) 침범, 출처 유무.
4. 대사와 화면이 맞는지: 그 단계의 대사가 말하는 것이 화면에 있는가.
5. 문제는 고치고 다시 찍는다. 결과를 `review.md`에 장면별 한 줄로.
