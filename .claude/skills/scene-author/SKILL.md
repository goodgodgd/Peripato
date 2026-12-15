---
name: scene-author
description: Peripato 장면 HTML(scene.html)을 만들고 검수할 때 항상 쓴다. 1280×720 무대, 대사 큐에 맞춰 단계적으로 나타나는 data-in 규약, 자막 자리, 출처 표기, 테마 규칙, 헤드리스 브라우저 스크린샷 검수 절차를 정한다.
---

# 장면 HTML

## 0. 파일 형식 (웹 플레이어 `player/`가 읽는 형식)

- `scenes/sNN/scene.html`은 **`<section class="slide">` 조각 하나**다. `<html>`·`<head>`·`<script>`를 넣지 않는다. 장면만의 움직임이 있으면 맨 앞에 `<style>` 하나(`@keyframes <장면id>-이름`, 색은 토큰만, `concept-viz` 4.7). 테마 CSS(`design/themes/base.css` + `<테마>/theme.css`)와 KaTeX는 플레이어가 붙인다.
- 안의 구조는 템플릿 그대로: `<div class="top"><span class="kick"><i class="kn">03</i><b class="kt">논문 리뷰</b><em class="kp">템플릿 이름</em></span><span class="srcnote">출처</span></div>` + `<h2>` + `<div class="body …">`.
- 템플릿의 `.a1`–`.a5`·`.f1`–`.f5`는 지우고 `data-in="k"`로 바꾼다 (대본의 `cue`와 같은 숫자). `.dr` 선은 `class="fl dr" pathLength="1" data-in="k"`로 두면 그려지며 나타난다. 단계 0에 보일 것은 `data-in`을 달지 않는다.
- 화살표 표식은 템플릿처럼 `url(#m)` `url(#c)` `url(#a)` `url(#t)`로 쓴다. `<defs>`는 도구·플레이어가 장면마다 넣는다.
- 수식은 `<div class="tex" data-tex="…">` (줄 안 수식은 `class="tex inline"`).
- 화면 캡처 같은 이미지는 그 장면 폴더(`scenes/sNN/`)에 두고 폴더 기준 상대 경로로 쓴다: `<img src="shot.png" alt="…">`, SVG 안은 `<image href="shot.png">`. 따옴표는 큰따옴표. 미리보기 덱과 플레이어가 앞에 장면 폴더를 붙인다(`with_assets`). CSS `url(…)`과 다른 장면 폴더(`../s03/…`)는 쓰지 않는다. 이미지는 가로 1280px 안팎의 PNG·JPG로 줄여 둔다. 개인 정보가 든 화면은 넣지 않는다.
- 도구 (`studio/tools/lesson.py`): `deck <폴더>` → `build/deck.html` 미리보기(`?step=k`로 그 단계 모습), `check <폴더>` → 레이아웃 검사 **CLEAN**이어야 한다, `shots <폴더> [sNN]` → 단계마다 스크린샷 `build/shots/sNN_k.png`, `lint <폴더>` → 큐·발음 사전·파토 비율·화면 의존 표현 검사.

## 1. 무대와 테마

- 크기 **1280×720 px**. 위치는 px로 쓴다. 플레이어가 화면에 맞춰 축소·확대한다.
- 보이는 요소는 모두 **y 32–640, x 40–1240** 안에 둔다. **아래 80px(y > 640)은 비운다.** 재생 중 자막이 그 자리에 뜬다.
- 글자: 본문 32px 이상, 보조 설명·표 셀·코드 26px 이상, 라벨·출처 22px 이상, 제목 52px 한 줄. 굵기 400 이상. 수치의 원본은 `design/themes/README.md`의 "지키는 규칙"이다.
- 출처: 라벨 줄 오른쪽의 `.srcnote`. 모든 장면에 있다.
- 장면을 쓰기 전에 **`theme-templates` 스킬**을 읽는다. 어느 테마를 쓸지, 장면마다 어느 템플릿을 쓸지, 템플릿을 장면으로 옮기는 법, 맞는 템플릿이 없을 때 새로 만들어 네 테마 모두에 더하는 법이 거기 있다.
- 테마(원천 테마)는 4개다: `quarterly` `linen` `commit` `sumi`. 템플릿은 모든 강의 유형이 같이 쓰는 예시 페이지 목록 하나다(정보의 모양으로 나뉜다). 위치: `/home/ian/work/Peripato/design/themes/` (목록 `TEMPLATES.md`, 규칙 `README.md`).
- 한 강의는 테마 하나만 쓴다. 색·서체·모양은 테마의 토큰과 클래스로만 쓴다. 장면에 색 값을 직접 적지 않는다. 배치와 부품(카드, 라벨, 표, 막대, 코드)은 `design/themes/base.css`에 있다 (`theme-templates` 4절).
- **용어 표기**: 화면 글자도 대본과 같다. 연구 분야 전문 용어는 영어 그대로(`backbone`, `loss function`, `polyline`), 설명 문장은 한국어. 한글 번역어 + 괄호 영어 병기를 하지 않는다 (`dialogue-script` 2.1절).
- `design/*.html`과 `design/assets/`는 초기 화면 시안이다. 장면의 문법과 수치는 거기서 가져오지 않는다.

## 2. 단계 규약 (대사와 맞물림)

- 대본 줄의 `cue` 값 = 장면의 현재 단계. 단계가 바뀌면:
  - `data-in="k"`: 단계 ≥ k이면 나타남 (살짝 올라오며)
  - `data-out="k"`: 단계 ≥ k이면 사라짐
  - `data-dim="k"`: 단계 ≥ k이면 흐려짐 (지나간 내용)
  - `data-hl="k,m"`: 단계가 k 또는 m일 때 강조
  - SVG 선: `<path class="fl dr" pathLength="1" data-in="k">` → 그려지며 나타남 (부모 `<g data-in>` 안에 있어도 된다)
  - 수식: `<div class="tex" data-tex="\nabla_\theta J(\theta)">`
  - `data-play="k"`: 이 요소 안의 CSS 애니메이션(`mv-*` 부품, 장면 `<style>`의 `@keyframes <장면id>-…`)이 단계 k가 시작된 순간부터 **오디오 시계로** 움직인다. 평소 스타일이 마지막 그림이다 (`concept-viz` 4.7)
- 등장 효과는 CSS `translate`·`scale`로 처리된다. 요소의 `transform`(가운데 정렬, SVG transform 속성)은 그대로 써도 된다.
- 한 장면에 단계는 3–8개. 대사 한두 줄마다 화면이 한 번 바뀌는 정도.
- 플레이어가 오디오 시각에서 지금 단계를 구해 요소에 클래스를 붙이고 뗀다. 장면 안의 `<script>`는 실행되지 않는다. 그래서 장면은 어느 단계로 바로 뛰어도 같은 그림이어야 한다. 상태 바꾸기(`.swap`), 격자(`.mx`), 수식 항 강조(`\htmlData{in=k}`) 같은 기법은 `concept-viz` 4절.

## 3. 시각화 문법 (유튜브 우수 사례에서 뽑은 12개, research/13 1.1절에 concept-viz 번호 대응)

| # | 패턴 | 언제 | 구현 힌트 |
|---|---|---|---|
| 1 | 거시→미시 줌 | 복잡한 구조 | 장면 A: 2–4블록 → 장면 B: 한 블록 확대 (12노드 이하) |
| 2 | 상시 shape 범례 | 텐서 차원 추적 | 왼쪽 아래 고정 범례, 화살표 위 `[B, T, D]` |
| 3 | 데이터 흐름선 | 순전파·통신·파이프라인 | `path.dr` 단계별, 조건은 `url(#c)`, 대안은 `url(#a)` |
| 4 | 수식-도형 색 매칭 | 수식 항의 의미 | KaTeX `\textcolor`와 SVG stroke 같은 색, 같은 `data-hl` |
| 5 | 수식 1줄 전개 + 항 소거 | 유도·증명 | 행마다 `data-in`, 사라지는 항은 다음 단계에 줄긋기·`data-dim` |
| 6 | 2D 장난감 반례 | 기존 방법이 왜 실패하나 | 점·궤적 3–5개. 단계마다 `data-in`·`data-out`으로 상태를 바꾼다 |
| 7 | 좌우 병렬 대조 | A vs B, before/after | 2열 같은 행 높이, 한 행씩 동시에 |
| 8 | 시간축 계보 DAG | 발전사, 시리즈 지도 | 가로 연도·세로 갈래, 계승 실선/대안 점선 주황/결합 초록 |
| 9 | 분포·막대 변화 | 확률·스케줄·분산 | 상태마다 막대 묶음을 두고 `.swap`으로 바꾼다. 길이는 `--v` (`concept-viz` 4.2) |
| 10 | 덩어리 코드 강조 + 옆 설명 | 10–20줄 코드 | 현재 덩어리만 진하게, 오른쪽 설명 카드 교체 (`data-in`/`data-out`) |
| 11 | 버그→수정 대조 | 흔한 실수 | 빨간 카드(버그·증상) → 초록 카드(1줄 수정·정상) |
| 12 | 누적 진행 체크포인트 | 3–5분마다 중간 요약 | 0장 목차 칩 재등장: 끝난 구간 체크, 현재 강조, 남은 구간 흐림 |

개념 종류(구조·흐름·행렬·확률·변화·비교·비유·수식)별 패턴과 연출 원칙, `.swap`·`.mx`·KaTeX 항 강조 같은 구현 기법은 **`concept-viz` 스킬**에 있다. 그림이 중심인 장면은 그것을 먼저 읽는다.

장면마다 패턴 하나를 주로 쓰고, 그 패턴을 담은 템플릿을 `theme-templates` 스킬 2절대로 고른다.  `youtube_research.json`의 `visual_patterns` 제안을 먼저 본다.

## 4. 검수 (반드시)

도구는 `python3 /home/ian/work/Peripato/studio/tools/lesson.py <명령> <편 폴더>`로 부른다 (편 폴더 = `atelier/<강의>/episodes/NN`).

1. **자동 레이아웃 검사 (먼저)**: `check` (헤드리스 Chrome). 장면마다 마지막 상태에서 보이는 요소가 y 32–640·x 40–1240 안인지, 글자가 22px 이상·굵기 400 이상인지, 글자가 카드·그림 밖으로 나갔는지, 글자끼리 겹치는지, 라벨 줄·제목 줄이 넘치는지 잰다. **CLEAN**이 될 때까지 고친다.
2. **대본과 맞는지**: `lint`. 큐 번호와 장면의 단계, 발음 사전, 파토 비율, 화면 의존 표현, `takeaway`·`quiz` 필드를 본다. **LINT CLEAN**이 될 때까지 고친다.
3. **단계마다 스크린샷**: `shots [sNN …]` → `build/shots/sNN_k.png`.
4. 움직임이 있는 장면은 `shots <편> sNN --at 1,3,6`으로 움직임 중간도 찍는다 (`sNN_k_t<초>.png`).
5. 스크린샷을 직접 보고 확인: 겹침, 잘림, 빈 공간, 글자 크기, 아래 80px(y > 640) 침범, 출처 유무. `check`는 마지막 상태만 재므로 중간 단계는 여기서 본다.
6. 대사와 화면이 맞는지: 그 단계의 대사가 말하는 것이 화면에 있는가.
7. 문제는 고치고 다시 찍는다. 결과를 `review.md`에 장면별 한 줄로.
