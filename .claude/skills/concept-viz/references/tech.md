# Peripato 개념 시각화 기술 조사

조사일: 2026-12-04 (모든 URL의 접근일). 검증하지 못한 것은 "확인 필요"로 표시했다. "일반 지식"은 이번 조사에서 공식 문서로 다시 확인하지 못한 내 기존 지식이다.

## 0. 현재 플레이어가 실제로 하는 일 (코드 확인)

읽은 파일: `player/app.js`, `player/app.css`, `design/themes/base.css`, `.claude/skills/scene-author/SKILL.md`.

- 시각은 `<audio>`가 쥐고 있다. `render()`가 `audio.currentTime`에서 장면·단계·자막을 계산한다(`app.js` 4–5행, 415–425행, 495–496행).
- `applyStep(slide, step, quick)`는 단계가 **바뀔 때만** 다음 클래스를 토글한다. `data-in`은 step ≥ k이면 `.on`, `data-out`은 `.off`, `data-dim`은 `.dim`, `data-hl`은 `.hl`. 요소별 클래스일 뿐이다.
- (2026-12-18) 단계가 요소에 하는 일(`PeripatoScene.state`), 움직임이 시작하는 단계(`playStep`), 장면 준비(`prep`: `data-sid`, 화살표 표식, 장면 폴더의 파일)는 `design/themes/shell/steps.js` 한 곳에 있다. 플레이어와 미리보기 덱(shots·썸네일·strip)이 같은 파일을 쓴다. 새 단계 속성은 여기에 더한다.
- **단계 번호는 slide에 클래스나 속성으로 노출되지 않는다.** CSS가 "지금 몇 단계인가"를 직접 알 수 없다. 장면 안 시간(초)도 CSS에 없다. 단계는 이산값이고 단계 안의 연속 시간은 CSS에 전달되지 않는다.
- 탐색(seek)이나 장면 전환 때는 `quick`로 `#stage`에 `.quick`을 잠깐 달아 전환을 끈다(제자리로 점프). 그 CSS는 `app.css`에 있다(확인 필요: `.quick` 규칙의 정확한 범위).
- 전환은 `#stage .slide [data-in]{transition: opacity .45s, translate .45s}`(`app.css` 82행)다. 벽시계(wall-clock) 시간이라 오디오 배속과 무관하다.
- KaTeX는 이미 `trust:true, strict:false`로 렌더한다(`app.js` 323행). `\htmlClass`, `\htmlId`, `\htmlData`, `\htmlStyle`을 지금 바로 쓸 수 있다.
- `base.css`의 `.slide.active .dr{animation:pp-draw}`와 `.a1`–`.f5` 애니메이션은 시안 엔진용이다. 플레이어가 `.active`가 아니라 `.cur`를 쓰는지 확인 필요.
- 모든 장면 조각이 처음부터 `#stage` 안에 있다(`app.js` 384행). 이 점이 SMIL 같은 "문서 시간 기반" 애니메이션에서 문제가 된다(A-3).

---

# A. 현재 규약 안에서 되는 것 (스크립트 없음)

## A-0. 핵심 원칙

1. **단계 = 이산 상태, 전환 = 상태 사이의 짧은 CSS 전환.** 이 구조가 seek에 가장 안전하다. 어느 단계로 점프해도 결과가 같다.
2. **연속·반복 애니메이션은 쓰지 않는다.** 화면은 `audio.currentTime`의 함수여야 하는데 반복 애니메이션은 벽시계의 함수다. 일시정지·되감기·배속·화면 꺼짐에서 어긋난다.
3. **플레이어에 작은 변경 두 가지를 넣으면 CSS만으로 훨씬 많은 일이 된다.** (아래 "제안 P1·P2")

### 제안 P1: slide에 단계를 노출 (플레이어 한 줄)
`applyStep`에서 `sl.dataset.step = step; sl.style.setProperty('--step', step)`.
- 이러면 `.slide[data-step="3"] .x{…}`, `.slide:is([data-step="3"],[data-step="4"]) …` 같은 규칙을 쓸 수 있다. `data-in` 요소를 일일이 달지 않아도 된다.
- 지금도 우회로가 있다. `.slide:has([data-in="3"].on) .target{…}`는 slide 안에 `data-in="3"` 요소가 하나라도 있으면(보이지 않는 `<i data-in="3">`도 된다) 3단계 이상에서 규칙을 건다. `:has()`는 2023-12부터 Baseline Widely available이다.
  - https://developer.mozilla.org/en-US/docs/Web/CSS/:has
  - 주의: MDN은 `body`·`:root` 같은 넓은 기준점을 피하라고 한다. `.slide:has(…)`는 slide가 하나라 괜찮다.
- `--step`을 `@property --step{syntax:"<integer>"…}`로 등록하면 `calc(var(--step) * 60px)`로 막대 높이·위치 등을 단계에서 계산할 수 있다(A-5).

### 제안 P2: 장면 안 시간 `--t`를 노출 (선택, 더 강력)
`render()`가 이미 매 프레임 `t`를 알고 있다. 이 값에서 장면 시작을 뺀 값을 `slide.style.setProperty('--t', sec)`로 쓴다(단계 경계에서만 쓰거나, 프레임마다 쓰되 slide 하나에만).
- 그러면 CSS가 **완전히 결정적인 연속 애니메이션**을 만들 수 있다:
  `animation: sweep 6s linear paused; animation-delay: calc(var(--t) * -1s);`
  일시정지 상태의 애니메이션에 음수 delay를 주어 그 시점에 고정하는 전형적인 스크럽 기법이다. 시간이 오디오에서 오므로 seek·배속·정지가 자동으로 맞는다.
- 비용: 프레임마다 custom property를 쓰면 해당 서브트리 스타일 재계산이 일어난다. 모바일에서 성능은 확인 필요. 대안은 P3.

### 제안 P3: Web Animations API로 일괄 seek (A-7 참조)
장면 로드 시 `slide.getAnimations({subtree:true})`를 모두 pause하고 `anim.currentTime = (t − t0)*1000`으로 맞춘다. 스크립트는 플레이어에 한 번만 두고, **장면 파일은 순수 CSS `@keyframes`로 쓰며 `animation-play-state`를 쓰지 않는다**. 가장 일반적이고 결정적이다. CSS 전환(transition)·애니메이션이 모두 `getAnimations()`에 잡히므로 단계 전환도 같은 시계로 묶을 수 있다.

---

## A-1. CSS transition (attribute/class 기반)

- **하는 일:** `data-in/out/dim/hl`가 하는 불투명도·이동·크기 변화. 막대의 `height`/`transform: scaleY()`, 원의 `r`/`cx`(SVG 2 geometry property는 Chrome에서 CSS로 가능, 확인 필요), 색, `stroke-width`.
- **패턴:** 분포·막대 변화(패턴 9), 병렬 대조, 강조 이동(`.hl`), 등장.
- **지원:** 전부 일반 지식 수준에서 Chrome Android·데스크톱 모두 문제없음. 단 `translate`/`scale`/`rotate` 개별 속성은 Chrome 104+(일반 지식).
- **seek 함정:** 전환은 클래스 토글 시점에 벽시계로 시작한다. 되감을 때 `.quick`이 필요하다. 빠르게 여러 단계를 넘기면 전환이 겹친다. 전환 길이는 0.3–0.6초로 짧게 두면 문제가 거의 없다.
- **object constancy:** 같은 도형을 *움직여서* 보여주면 학습자가 추적한다(C-7). 지우고 다시 그리지 말고 같은 요소의 값을 바꾼다. 요소를 단계마다 복제하는 대신 `data-in`으로 숨겨 놓고 위치만 바꾸는 식으로 쓴다.

## A-2. CSS @keyframes

- **하는 일:** 한 번 재생되는 다단계 움직임(튀어 오름, 순차 점등, 이동 후 정지). `.on`이 붙는 순간 `animation: x .8s both`가 시작되도록 `.on` 규칙 안에 쓴다.
- **결정성:** `animation-fill-mode: both`로 끝 상태를 유지한다. 앞 단계로 되감으면 `.on`이 빠지며 초기 상태가 된다. 한 번 재생(유한)만 쓴다.
- **금지:** `infinite` 반복, 펄스 효과를 기본값으로 쓰는 것. 정 필요하면 `data-hl` 활성(`.hl`)일 때만 켜고, 시각적 의미 없는 장식으로만 쓴다. 정지 상태 화면(예: 캡처, 오디오 모드, `prefers-reduced-motion`)에서도 의미가 완결되어야 한다.
- **stagger:** `style="--i:3"` + `animation-delay: calc(var(--i) * 80ms)`. 행렬 셀 순차 점등에 좋다.
- 참고: MDN CSS animations https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_animations (접근 2026-12-04, 이번에 본문 확인은 안 함)

## A-3. SVG SMIL (`<animate>`, `<animateMotion>`)

- **상태:** MDN은 `<animate>`를 Baseline Widely available(2020-01~)로 표시한다. https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/animate . Chrome이 폐기하려다 철회했다는 것은 일반 지식(확인 필요). Chrome Android·데스크톱·Safari·Firefox 모두 동작.
- **seek 문제 (이 프로젝트에서는 치명적):**
  - SMIL은 SVG 문서 시간(`<svg>` 로드 시점부터)을 따른다. 이 플레이어는 모든 장면을 시작할 때 DOM에 넣으므로, 장면에 들어서는 순간 SMIL은 이미 임의의 시점에 있다.
  - 오디오 정지·seek·배속과 무관하게 흐른다.
  - 제어하려면 `svg.pauseAnimations()`, `svg.setCurrentTime(sec)`(SVG 스펙, MDN은 이번에 확인 못 함, 일반 지식)이 필요한데 이것은 **스크립트**다. 플레이어가 호출하면 가능하지만 장면 규약(스크립트 없음)만으로는 불가능.
  - 속성 `begin="indefinite"`는 `beginElement()` 호출이 필요하다(스크립트).
- **결론:** 장면에서는 **쓰지 않는다**. 필요하면 CSS `offset-path`나 `stroke-dashoffset`로 대체한다. 플레이어가 `setCurrentTime`으로 SMIL을 구동하는 제안(P4)도 가능하지만 WAAPI(P3)가 더 단순하다.

## A-4. SVG 선 그리기 (`stroke-dasharray`/`dashoffset`, `pathLength="1"`)

- **현재 규약이 이미 쓰는 것.** `pathLength="1"`이면 길이를 모르고도 `stroke-dasharray:1; stroke-dashoffset:1→0`으로 그려진다. 모든 브라우저 지원(일반 지식, 확인 필요: 일부 브라우저의 `pathLength` + `vector-effect` 조합 버그).
- **패턴:** 데이터 흐름선(패턴 3), 화살표, 계보 간선, 곡선 그래프가 그려짐, 수식의 밑줄.
- **확장:**
  - 단계마다 이어 그리기: 한 경로를 `pathLength=1`로 두고 `dashoffset`을 단계별 값(1 → .6 → .3 → 0)으로 바꾼다. 그러려면 P1(`--step`)이 필요하거나 `data-in` 래퍼를 여러 개 둔다. 기존 규약은 경로를 여러 조각으로 쪼개 각각 `data-in`을 달면 해결된다.
  - 점선 흐름: `stroke-dasharray: .02 .03` + `dashoffset` 이동으로 "흐르는 점선". 이것은 연속 애니메이션이라 반복하면 결정적이지 않다. 단계가 켜질 때 한 번만 이동(유한 `@keyframes`)하고 멈춘다.
  - 마커 화살표는 선 끝이 그려지기 전에 먼저 보인다. 마커는 `data-in`으로 따로 지연시킨다.
- **함정:** `vector-effect: non-scaling-stroke`와 `pathLength`가 같이 쓰이면 대시 길이가 어긋나는 브라우저 이슈가 있다(확인 필요). 무대가 1280×720으로 확대·축소되므로 `non-scaling-stroke`는 쓰지 않는다.

## A-5. CSS `offset-path` (경로를 따라 움직임)

- **지원:** MDN은 `offset-path`를 Baseline Widely available(2022-03~)로 표시. `path("M…")`, `url(#id)`, `circle()` 등을 받는다. `offset-distance`를 0%→100%로 애니메이션한다. https://developer.mozilla.org/en-US/docs/Web/CSS/offset-path . `shape()` 함수는 아직 일부만 지원(확인 필요).
- **패턴:** 토큰이 파이프라인을 따라 흐른다(데이터 흐름, 패킷, 에이전트 이동, 입력→모듈→출력). 선 그리기(A-4)와 함께 쓰면 "선이 그려지고 점이 따라 흐른다".
- **구현 요령:** `.tok{offset-path:path("M…");offset-distance:0%;transition:offset-distance .9s ease}` + `.tok.on{offset-distance:100%}`. `transition`으로 구동하면 `data-in`과 같은 방식이라 규약을 안 깬다. `animation`을 `infinite`로 돌리지 않는다.
- **함정:** `offset-path: path()`는 요소 좌표계(요소 자신의 containing block 기준)를 쓰므로 SVG 안의 `<g>`에는 잘 안 맞는다. HTML 요소(`div.tok`)를 SVG 위에 절대 위치로 겹치는 편이 안전하다. SVG 요소에 쓸 때의 동작은 브라우저마다 달라 확인 필요. `offset-rotate`로 방향 고정(`0deg`)도 지정.

## A-6. CSS custom property + `@property` (숫자·길이 애니메이션)

- **지원:** MDN은 `@property`를 Baseline 2024(2024-07부터 최신 브라우저 모두), "Newly available"로 표시. https://developer.mozilla.org/en-US/docs/Web/CSS/@property . Firefox 128은 일반 지식(확인 필요). Chrome 85+(일반 지식). 모바일 Chrome 문제 없음.
- **하는 일:** 등록된 `<number>`/`<length>`/`<percentage>`/`<angle>`/`<color>` 변수는 `transition`과 `@keyframes`로 보간된다. 등록하지 않으면 값이 이산적으로 뜀.
- **패턴:**
  - 정규화된 막대·히스토그램(`--p:.4` → `height:calc(var(--p)*300px)`).
  - 확률 분포의 변화(softmax 온도 바꾸기)를 여러 막대의 `--p`만 바꿔 처리.
  - 그라디언트로 히트맵 셀 색 전환(`@property --c{syntax:"<color>"}`).
  - 숫자 카운터: `counter-reset: n var(--n)` + `::after{content:counter(n)}`. `--n`을 `<integer>`로 등록하고 0→42로 전환하면 숫자가 올라간다(CSS counter는 정수만). 숫자를 읽어야 하므로 이 효과는 장식 이상은 아니다.
  - 각도 보간(`--a` 등록, `rotate:var(--a)`)으로 벡터 회전.
  - 두 상태 사이를 `--t`(0→1) 하나로 보간하고 `calc()`로 모든 값을 파생(간이 morph, A-10).
- **seek 함정:** 전환은 `.on`/`.hl`에서 한다. 이산 상태 사이 보간이므로 안전. `.quick`이 값 점프도 처리.

## A-7. `:has()`로 단계 기반 스타일

- **지원:** Baseline Widely available(2023-12). Chrome 105+, Firefox 121+, Safari 15.4+(일반 지식).
- **패턴:** 한 요소의 `.on`/`.hl` 상태에 따라 *부모·형제·다른 영역*의 스타일을 바꾼다.
  - "수식의 항 `.t2`가 `.hl`일 때 도형 `.b2`도 강조": `.slide:has(.tex .t2.hl) .b2{…}`. 단 KaTeX의 `\htmlClass{t2}{…}`가 만든 span은 `data-hl` 속성을 직접 갖지 않으므로 별도 `data-hl` 요소를 slide 안에 두어야 `.hl`이 붙는다(A-9, 제안 P5).
  - 한 단계에 여러 곳이 동시에 바뀌는 연동(패턴 4).
  - 행렬에서 선택한 행·열을 교차해서 강조(`:has()` 안에서 `.row.hl`과 `.col.hl`).
- **함정:** 스타일 재계산 비용(MDN 성능 경고). 기준점은 `.slide`로 한정. 중첩 `:has()` 불가. 가상 요소는 `:has()` 안에서 불가.
- **대체:** P1(`data-step`)이 있으면 `:has()`보다 단순하다.

## A-8. CSS grid로 행렬·히트맵

- **하는 일:** `display:grid; grid-template-columns:repeat(var(--cols),1fr)`로 N×M 격자. 셀 색은 `--v`(0–1)로 `background: color-mix(in oklab, var(--bg), var(--ac) calc(var(--v)*100%))`.
  - `color-mix()`는 Chrome 111+, Firefox 113+, Safari 16.2+(일반 지식, 확인 필요).
- **패턴:** attention 행렬, 혼동 행렬, 가치 함수 격자(Gridworld), 이미지 패치 격자, 토큰×차원 행렬, 마스킹(상삼각 흐리게).
- **강조:** 행·열 하이라이트는 `data-hl`을 행·열 단위로 단 요소에 건다. 셀 전체에 `data-in`을 달면 단계가 많아지므로 행 단위로 묶는다(`<div class="row" data-in="3">`).
- **구현 팁:** 셀 개수가 많으면(64개 이상) 코드가 길어진다. 장면 파일은 Claude가 생성하므로 문제는 적지만 `lesson.py check`의 요소 수 제한이 있는지 확인 필요. 행렬이 SVG `<rect>` 격자보다 CSS grid가 글자 정렬에 유리하다.
- **접근성:** 색만으로 값을 전달하지 않는다. 핵심 셀에는 숫자를 표기한다.

## A-9. KaTeX `\textcolor`, `\htmlClass`, `\htmlId`, `\htmlData` (trust 필요)

- 근거: https://katex.org/docs/supported.html . `\htmlId`·`\htmlClass`·`\htmlStyle`·`\htmlData`는 `trust:true` 필요. `\textcolor`는 trust 없이 쓸 수 있다. 플레이어는 이미 `trust:true, strict:false`.
- **패턴 4 (수식-도형 색 매칭):** `\textcolor{#e8590c}{\pi_\theta}`와 같은 색 stroke의 도형.
- **단계별 항 강조:** `\htmlClass{t-pi}{\pi_\theta}`로 항에 클래스를 단다. 그런 다음 `.slide:has([data-hl].hl) .t-pi{color:var(--ac)}` 식으로 제어한다. 현재는 `data-hl`이 요소 자체에만 `.hl`을 붙인다. 수식 안 항에 단계별 `.hl`을 붙이려면:
  - 방법 1 (CSS만): 보이지 않는 마커 `<i data-hl="2,3" class="m-pi"></i>`를 같은 slide에 두고 `.slide:has(.m-pi.hl) .t-pi{…}`로 건다. 규약 변경 없음. 되도록 이 방법.
  - 방법 2 (플레이어, 제안 P5): `\htmlData{hl=2}{…}`로 만든 `data-hl`을 가진 요소도 `applyStep`이 훑도록 한다. `renderTex` 후에 `$$('[data-hl]')`를 호출하면 자동으로 잡히는지 확인 필요. 현재 `slides.forEach`가 `renderTex` 다음에 `[data-hl]` 초기값을 기록하므로(386행) KaTeX가 만든 `data-hl` 요소도 이미 포함될 가능성이 크다. **확인 필요: `\htmlData{hl=2,3}{x}`는 `data-hl="2,3"`을 만든다.** 그렇다면 규약 변경 없이 수식 항이 단계에 맞춰 강조된다.
- **소거(cancel):** `\cancel`, `\sout`은 trust 불필요(`cancel` 확장은 기본 포함, 확인 필요).
- **함정:** KaTeX span에는 `transition`을 걸어도 되지만 `display:inline-block`이 아니면 `transform`이 먹지 않는다. `\htmlClass` 안의 항은 줄바꿈 단위가 달라져 레이아웃이 약간 바뀔 수 있다.

- **확인 (2026-12-04, 스킬 작성 세션)**: 방법 2는 플레이어를 고치지 않고 된다. `\htmlData{hl=5}{\sqrt{d_k}}`가 `lesson.py shots`의 5단계 그림에서 강조됐다 (`examples/attention-demo/scenes/s01`). 플레이어는 `renderTex` 뒤에 `[data-hl]`를 모으고 `applyStep`이 단계마다 `[data-in]`을 다시 찾으므로 같은 순서로 동작한다(코드 읽기로 확인, 플레이어에서 재생해 보지는 않음).

## A-10. `mix-blend-mode`, 필터, 기타

- `mix-blend-mode: multiply`로 투명 히트맵을 겹쳐 두 분포의 겹침을 표현하거나, 어두운 배경에서 `screen`으로 빛이 합쳐지는 효과를 낸다. 지원은 Chrome 41+, Safari·Firefox 지원(일반 지식). 렌더 비용이 있으므로 몇 개 요소에만 쓴다.
- **morph:** SVG path `d` 속성은 CSS `d: path("…")`로 Chrome·Safari에서 전환된다. 단 **Firefox는 `d` CSS 속성 보간 지원이 늦어** 지원 확인 필요(Firefox 97+ 로 알려졌으나 확인 필요). 점의 개수·명령이 같을 때만 보간된다. 이 제약 때문에 일반 모양의 morph는 비권장. 대신 두 도형을 겹쳐 놓고 하나는 `opacity` 크로스 페이드(C-7의 "관련 없는 데이터는 크로스페이드" 규칙).
- **CSS counters:** 단계 번호 뱃지(① ② ③) 자동 부여, 수식 번호. `counter-increment`는 DOM 순서이므로 `data-in`으로 숨겨져 있어도(`opacity:0`) 센다. 숨길 때는 `display:none`이 아닌 `opacity:0`을 쓰는 지금 방식과 맞는다. 서식 일관성 용도.
- **clip-path / mask:** 영역이 쓸어서 나타나는 효과(`clip-path: inset(0 100% 0 0)` → `inset(0)`), 곡선 아래 면적 채우기. 전환 가능(`clip-path` 보간은 같은 함수끼리).

## A-11. 개념 패턴별 "현재 규약 안" 구현 가능성 요약

| 개념 패턴 | 지금 가능한가 | 방법 | 비고 |
|---|---|---|---|
| 데이터 흐름선 | 가능 | `path.draw` 단계 + `offset-path` 토큰 | A-4, A-5 |
| 행렬·히트맵 강조 | 가능 | CSS grid + 행 단위 `data-hl` | A-8 |
| 막대·분포 변화 | 가능 | `@property` 변수 + `transition` | 단 `.on` 토글이 값을 바꾸는 CSS 필요. 값이 단계마다 달라지면 P1이 있어야 깔끔 |
| 수식-도형 연동 | 가능(약간의 꼼수) | `\htmlData{hl=k}` 또는 마커 + `:has()` | A-9, 확인 필요 |
| 두 상태 간 morph | 제한적 | 같은 구조의 path·값만 | 일반 morph는 비권장(A-10) |
| 연속 움직임(진자, 확률 입자) | 불가(결정적이지 않음) | P2/P3 필요 | B절 |
| 3D | 불가 | 사전 렌더 or three.js | B절 |
| 함수 그래프 | 정적 SVG 가능 | 곡선을 미리 계산해 `path d`에 넣는다(Claude가 파이썬으로 좌표 생성 후 HTML에 삽입) | 슬라이더 같은 상호작용은 불가 |
| 트리·그래프 확장 | 가능 | 노드·간선 `data-in` + 선 그리기 | 12노드 이하 권장 |

## A-12. 요약: seek 결정성 규칙

1. 장면 HTML은 `단계 → 최종 모습`의 함수여야 한다. 단계 k로 바로 점프해도 같은 그림.
2. 한 번만 재생되는 유한 애니메이션(`fill-mode: both`)과 `transition`만 쓴다. `infinite`, SMIL, 타이머 기반 효과는 쓰지 않는다.
3. 초기 상태에서 숨길 요소는 `data-in`으로(0단계에 보일 것은 달지 않음) 둔다. 이미 규약대로이다.
4. 연속적인 시간 변화가 정말 필요하면 P2(`--t`) 또는 P3(WAAPI seek)을 도입한다. 그때 장면은 `animation-delay`를 쓰지 않고 `@keyframes`만 쓴다.
5. 배속(2×)에서도 0.5초 전환은 같은 벽시계 시간. 단계 간격이 0.5초보다 짧으면 전환이 덜 끝난 채 다음 단계로 간다. 단계 사이를 최소 1.5초 이상 두거나 전환을 0.4초 이하로 둔다.
6. 애니메이션 중에 화면을 끄거나 탭을 숨기면 CSS 전환은 완료 상태로 점프한다(브라우저 구현에 따라 다름, 확인 필요). `render(true)`가 `visibilitychange`에서 다시 맞춘다.

---

# B. 플레이어 변경 또는 사전 렌더가 필요한 도구 (제안)

평가 기준: (1) `seek(t)` 결정성, (2) 출력 형태(영상 vs 라이브 DOM), (3) 라이선스, (4) 크기, (5) Claude의 학습 비용(생성 신뢰도), (6) 장단점, (7) 권장 여부.

기본 전제: Peripato는 **"오디오 시간 → 상태" 순수 함수형** 플레이어다. 따라서 가장 잘 맞는 것은 **임의 시각으로 탐색 가능한(seekable) 타임라인**을 가진 도구, 또는 **미리 영상으로 렌더**한 것이다.

## B-0. 비교표

| 도구 | 잘하는 것 | 오디오 seek(t) 통합 | 출력 | 라이선스 | Claude 작성 난이도 | 권장 |
|---|---|---|---|---|---|---|
| **Web Animations API** (`getAnimations`, `currentTime`) | CSS 전환·`@keyframes`·JS 애니메이션 전체를 하나의 시계로 | 가장 자연스럽다. `anim.pause(); anim.currentTime=ms` | 라이브 DOM | 웹 표준 | 낮음 | **권장** (P3) |
| **CSS `--t` 스크럽** (P2) | 장면별 연속 움직임을 순수 CSS로 | 플레이어가 `--t`만 세팅 | 라이브 DOM | 없음 | 중간(`calc` 기법) | **권장** |
| **Manim Community** | 수학 변환(벡터·행렬·함수·기하·수식 변형), 3b1b 스타일 | 사전 렌더 영상(mp4/webm). 장면 길이 = 오디오 구간 맞춤 필요 | 영상 | MIT(원 저작자+커뮤니티 이중 표기) | 중간·높음(Claude가 코드를 잘 쓰나 렌더 반복 필요) | **조건부** |
| **ManimGL (3b1b)** | 같은 계열 + OpenGL 실시간 | 렌더 영상 | 영상 | MIT | 높음(문서 빈약) | 비권장 |
| **Motion Canvas** | 타임라인 코드(제너레이터), 오디오 동기 지원, 에디터 | 에디터에서 렌더 → 영상. 웹 임베드 플레이어(`@motion-canvas/player`)는 확인 필요 | 영상 또는 컴포넌트 | MIT | 중간 | **조건부** |
| **Revideo** | Motion Canvas 포크, 헤드리스 렌더 API, 오디오 | 헤드리스로 서버에서 렌더 → 영상 | 영상 | 확인 필요 | 중간 | 조건부(유지보수 상태 확인 필요) |
| **Remotion** | React로 영상. `useCurrentFrame`으로 프레임의 순수 함수 | 완전 결정적. 프레임 단위 | 영상(서버 렌더) 또는 `<Player>` 컴포넌트(라이브) | 개인·직원 3명 이하 영리조직 무료, 4명 이상 회사 라이선스(2026-12 기준 확인) | 낮음(React) | **조건부** (라이선스 확인) |
| **GSAP** | 가장 성숙한 타임라인, 스크럽(`tl.time(t)` / `progress`), SVG 플러그인(MorphSVG, DrawSVG) | `timeline.seek/time(t)`: 매우 좋음 | 라이브 DOM | 2025-04부터 모든 플러그인 포함 무료(Webflow). 노코드 경쟁 제품 제한(Standard "No Charge" License) | 낮음(Claude가 잘 안다) | **권장** (조건 확인) |
| **anime.js v4** | 경량 타임라인, `seek()`, 타이머, WAAPI 래퍼 | `timeline.seek(ms)` 있음 | 라이브 DOM | MIT | 낮음 | **권장** (GSAP 대안) |
| **Motion (motion.dev)** | `animate()`(2.3KB mini / 17KB hybrid), WAAPI 기반, scroll, 시간 탐색 | "Seek to a time or label"(기능 비교표) | 라이브 DOM | MIT(확인 필요) | 낮음 | 조건부 |
| **D3 (d3-transition)** | 데이터 조인, scale, 축, 정규 스케일 계산, object constancy | `d3-timer`는 벽시계. 탐색 가능하지 않음. **계산만 쓰고(scale, path, layout) 애니메이션은 CSS/WAAPI로** | SVG(라이브 또는 정적) | ISC(일반 지식, 확인 필요) | 낮음 | **조건부**(계산 도구로) |
| **Lottie / dotLottie** | AE에서 만든 아이콘·이펙트 | `seek(frame)`/`setFrame()` 있음(패키지마다 다름) | 라이브(canvas/SVG) | MIT(lottie-web), dotLottie 확인 필요 | 높음(자산을 AE로 제작. Claude가 직접 생성은 비현실적) | 비권장 |
| **Rive** | 상태머신 인터랙티브 캐릭터·UI | 상태머신은 play/pause 중심, seek 확인 필요 | canvas+WASM | MIT(런타임) | 높음(에디터 필요) | 비권장 |
| **Theatre.js** | 시각적으로 시퀀스 편집, three.js 연동 | `sequence.position = t`로 탐색(확인 필요) | 라이브 | `@theatre/core` Apache, `@theatre/studio` AGPL | 중간(스튜디오 UI 필요) | 비권장 |
| **three.js / WebGL** | 3D 장면 | 시간 t의 순수 함수로 짜면 결정적(직접 구현) | canvas | MIT(일반 지식) | 중간·높음 | **조건부**(3D가 꼭 필요한 주제만) |
| **Excalidraw / Mermaid** | 빠른 다이어그램 | 정적. 단계 표현은 요소 id에 `data-in` 후처리 | SVG | MIT(두 도구 모두 일반 지식, 확인 필요) | 낮음 | 조건부(Mermaid: 사전 SVG 생성만) |
| **Penrose** | 수학 개념을 DSL로 서술하면 자동 배치 | 정적 SVG 출력 | SVG | 확인 필요 | 높음(학습 비용 큼) | 비권장 |
| **Observable Plot** | 데이터 차트 한 줄 | 정적 SVG. 애니메이션 없음 | SVG | ISC(2021 글 기준, 확인 필요) | 낮음 | 조건부(차트 사전 생성) |

## B-1. Web Animations API (WAAPI)

- 근거: MDN `document.timeline`은 Baseline Widely available(2020-07~)이고 `getAnimations()`는 CSS 애니메이션·전환까지 포함한다. https://developer.mozilla.org/en-US/docs/Web/API/Document/timeline (이 페이지는 `getAnimations`/seek 예제를 담지 않는다. 아래 코드는 일반 지식).
- 통합: 플레이어가 장면 진입 시 `slide.getAnimations({subtree:true}).forEach(a=>a.pause())`, `render`마다 `a.currentTime = (t - t0)*1000`. CSS 전환(transition)은 클래스 토글 순간에 생기는 일회성 Animation이라 미리 pause하기 어렵다. 그래서 **단계 전환은 지금처럼 놔두고(벽시계)**, **연속 효과만 `@keyframes` + WAAPI seek**로 처리하는 혼합 구조가 현실적이다.
- 장점: 라이브러리 없음, 작성 쉬움(Claude는 CSS를 잘 쓴다), 결정적. 단점: 플레이어 코드가 늘고, 장면마다 `animation-fill-mode`·`animation-delay` 규칙을 지켜야 한다. `getAnimations`는 요소가 많으면 비용.
- 권장: **권장.** 첫 도입 순서 1순위(P3). 확인할 것: 같은 slide에서 `.quick` 처리와 충돌 여부.

## B-2. Manim Community / ManimGL

- 최신 안정판: 변경 기록상 v0.21.0(2026-08-10), v0.20.1(2026-02-27), 일부 사이트에 v0.22.0(날짜 확인 필요). https://docs.manim.community/en/stable/changelog/0.21.0-changelog.html
- ManimCE는 2020년에 3b1b/manim에서 갈라진 커뮤니티 포크이고 안정성·문서·시맨틱 버저닝을 우선한다. ManimGL은 Grant Sanderson 본인 버전으로 실시간 OpenGL 미리보기가 있고 문서가 빈약하다. 두 코드는 호환되지 않는다(`manim` vs `manimlib`). 출처는 2차 자료 중심이라 확인 필요: https://blog-quantumsketch.pages.dev/manim-ce-vs-manimgl/ , https://github.com/ManimCommunity/manim
- 라이선스: MIT(ManimCE는 원 저작권과 커뮤니티 저작권 이중 파일).
- 통합: 장면별 영상(mp4/webm, 투명 배경이 필요하면 webm/alpha 또는 `--transparent` 확인 필요)을 렌더해 `<video>`로 장면에 올린다. 오디오에 맞추려면 대본의 큐 시각을 알아야 하므로 순서가 **TTS → 큐 시각 → Manim에서 `self.wait(dt)`로 맞춰 렌더**여야 한다. 영상은 `video.currentTime = t - t0`로 seek 가능하나 모바일에서 seek 지연·키프레임 간격 문제가 있어 `-g 1`(모든 프레임 키프레임) 같은 인코딩 설정이 필요하다(확인 필요).
- 장점: 수학 시각화 품질, 수식 변형(`TransformMatchingTex`), 벡터·행렬·좌표계 기본 제공. 단점: 렌더 시간, 테마(CSS 토큰) 공유 불가(색을 따로 맞춰야 함), 서버에 LaTeX·Cairo·ffmpeg 필요, 텍스트(한글) 폰트 설정, 영상이라 `data-in` 단계 규약과 별개 시계.
- 권장: **조건부.** 수식 변형·선형대수·미적분 같은 Manim이 압도적인 일부 장면 유형만 "영상 장면" 템플릿으로 허용한다. 모든 장면의 기본으로는 비권장.

## B-3. Motion Canvas / Revideo

- Motion Canvas: TypeScript 제너레이터로 애니메이션 타임라인을 쓰고 실시간 미리보기 에디터가 있다. MIT, 음성 해설과 동기화 지원을 내세운다. https://github.com/motion-canvas/motion-canvas
- Revideo: Motion Canvas 포크로 헤드리스 렌더 API와 오디오 편집을 추가. https://github.com/redotvideo/revideo , https://docs.re.video/ . 라이선스·최근 커밋은 이번에 확인하지 못했다(확인 필요).
- 통합: 영상 렌더(위 Manim과 같은 구조). Motion Canvas 프로젝트를 웹에 임베드하는 `<motion-canvas-player>`가 있는 것으로 알려져 있다(확인 필요). 이것이 `time` 속성을 받으면 seek 가능한 라이브 장면이 된다.
- 장점: 웹 기술(TS, 캔버스) 기반이라 서버에 LaTeX 불필요, 코드 길이가 짧고 Claude가 TS를 잘 쓴다. 단점: 생태계가 Manim보다 작고 한글 텍스트·수식(LaTeX는 MathJax 노드)이 약하다. Motion Canvas의 정식 유지 상태 확인 필요.
- 권장: **조건부.** Manim 대안으로 평가해 볼 수 있으나 우선순위는 낮다.

## B-4. Remotion

- React 컴포넌트가 `useCurrentFrame()`의 순수 함수이므로 가장 결정적이다. 서버 렌더(영상)와 `<Player>`(브라우저 라이브 재생·seek) 모두 가능(후자는 일반 지식, 확인 필요).
- 라이선스: 개인과 직원 3명 이하 영리 조직은 무료, 4명 이상은 회사 라이선스. 가격 정보는 2026년 기준 Automators $0.01/렌더(월 최소 $100), Creators 좌석당 월 $25, Enterprise 월 $500부터(공식 페이지 검색 요약에서 확인, 정확한 현재 가격은 확인 필요). https://www.remotion.dev/docs/license , https://www.remotion.dev/docs/license/faq , 라이선스 원문 https://raw.githubusercontent.com/remotion-dev/remotion/HEAD/LICENSE.md
- Peripato는 개인·연구실·가족용이라 무료 범위에 들어갈 가능성이 크나 **연구실이 4명 이상의 조직으로 해석될 수 있어** 확인 필요. 공개 저장소에 올리는 코드라 상용 해석 여부도 확인 필요.
- 권장: **조건부.** 라이선스가 걸림돌이고 현재 규약(HTML 조각)과 철학이 다르다(React 번들 필요).

## B-5. GSAP

- 2025-04-30 발효 라이선스: Webflow 인수 후 GSAP과 이전 유료 플러그인(SplitText, MorphSVG 등)이 상업 프로젝트에서도 무료. 단 Webflow와 경쟁하는 노코드 시각 애니메이션 제작 도구에는 사용 불가. https://webflow.com/blog/gsap-becomes-free , https://gsap.com/community/standard-license/ (접근 2026-12-04, 검색 요약 기준, 라이선스 전문은 이번에 직접 읽지 못해 확인 필요)
- 이 프로젝트는 "코드 없는 시각 애니메이션 제작 도구"가 아니라 강의 생성 도구이므로 걸리지 않을 가능성이 크지만, AI가 장면을 만드는 도구가 "노코드 애니메이션 도구"로 해석될 소지가 있다. 확인 필요.
- 통합: `gsap.timeline({paused:true})`를 만들고 플레이어가 매 프레임 `tl.time(t - t0)`로 seek. 가장 성숙한 방식. MorphSVG로 임의의 path morph, DrawSVG, MotionPath 지원. 크기 약 30KB(gsap core, 일반 지식, 확인 필요).
- 문제: 스크립트가 필요하다. 지금 규약은 장면에 `<script>`가 없다. 따라서 **장면은 선언적 JSON/데이터 속성(예: `data-anim`)으로 표현하고 플레이어 쪽이 GSAP 타임라인을 구성**하는 중간 층이 필요하다. 그 DSL 설계가 큰 일이다.
- 권장: **조건부 권장.** WAAPI(B-1)로 충분한 동안은 도입하지 않는다. morph나 복잡한 시퀀싱이 꼭 필요하면 anime.js(MIT)를 먼저 검토.

## B-6. anime.js v4

- v4.0.0에서 Timer(`seek()`), Timeline, WAAPI 진입점(`waapi.animate()`)이 추가됐고 MIT. 문서의 timer·animation·timeline에 `seek()`가 있다. https://animejs.com/documentation/getting-started , https://newreleases.io/project/github/juliangarnier/anime/release/v4.0.0 (패키지 README는 4.5.0까지 존재 확인).
- 통합은 GSAP과 같다. 라이선스 부담이 없어 GSAP보다 안전하다.
- 권장: **조건부 권장.** 장면 외부(플레이어) 쪽에서만 쓴다.

## B-7. Motion (motion.dev)

- `animate()` mini 2.3KB / hybrid 17KB(문서 기준, 홈페이지는 3.2KB라고 달라 확인 필요). WAAPI 기반. 기능표에 "Seek to a time or label"이 있다. https://motion.dev/docs/feature-comparison , https://motion.dev/docs/animate
- WAAPI를 얇게 감싼 것이므로 B-1과 거의 중복. 권장: **조건부**(WAAPI로 부족할 때).

## B-8. D3

- 장점은 애니메이션이 아니라 **스케일·축·path 생성기·레이아웃(force, tree, sankey)·object constancy를 위한 데이터 조인**이다. `d3-transition`은 `d3-timer`(벽시계 rAF) 기반이라 오디오 seek와 맞지 않는다. 계산 도구로만 쓰고 결과 좌표를 정적 SVG/CSS 변수에 넣는 방식이 맞다.
- Claude는 파이썬이나 노드에서 D3로 좌표를 계산해 장면 HTML을 생성하는 파이프라인 도구로 쓸 수 있다(서버 생성 단계, 스크립트는 최종 장면에 남지 않음).
- 권장: **조건부**(생성 단계 도구).

## B-9. Lottie/dotLottie, Rive, Theatre.js

- dotLottie 플레이어는 `seek(frame|percent)`가 문서에 있으나 패키지마다 이름이 다르다(`seek`, `setFrame`). https://docs.lottiefiles.com/dotlottie-players/components/player-component/methods
- Rive 런타임은 MIT, 상태머신 play/pause는 확인했으나 seek는 확인하지 못했다. https://rive.app/docs/runtimes/web/state-machines
- Theatre.js: core Apache, studio AGPL 3.0. https://github.com/theatre-js/theatre
- 세 도구 모두 **디자이너가 에디터로 만드는 자산**이 전제다. Claude가 텍스트로 생성하기에 부적합. 권장: **비권장.**

## B-10. three.js / WebGL

- 3D 구조(예: 신경망 3D 시각화, 포인트 클라우드, SLAM 궤적)에서 유일한 선택지에 가깝다. 시간 t의 순수 함수로 장면을 갱신하면 결정적. Brendan Bycroft의 LLM Visualization(https://bbycroft.net/llm)이 이 방식의 대표 사례로 알려져 있으나 이번 조사에서 구현 방식을 페이지에서 확인하지 못했다(확인 필요).
- 모바일 성능, 번들 크기(three.js 약 600KB+, 확인 필요), 한글 텍스트 렌더, 장면 규약(스크립트 없음) 불일치.
- 권장: **조건부**(3D가 필수인 SLAM·로보틱스 장면에 한해 "사전 렌더 영상" 또는 "플레이어가 불러오는 모듈"로).

## B-11. Excalidraw / Mermaid / Penrose / Observable Plot

- Mermaid: 텍스트 → SVG 다이어그램 생성(노드-링크, 순서도, 시퀀스). 서버에서 사전 생성해 SVG의 요소에 `data-in`을 후처리로 붙일 수 있다. 라이선스는 이번에 확인 못 함(일반 지식 MIT, 확인 필요). 디자인이 테마와 맞지 않아 후처리 부담이 크다. 권장: **조건부**.
- Excalidraw: 손그림 스타일 SVG. 테마(활자·정돈된 미감)와 어울리지 않을 수 있음. 비권장(확인 필요).
- Penrose: 수학 개념을 Domain/Substance/Style 세 파일로 서술하고 제약 최적화로 자동 배치한다. https://penrose.cs.cmu.edu/docs/ref/ . 학습 비용이 크고 결과 제어가 어렵다. 라이선스 확인 필요. 비권장.
- Observable Plot: 데이터 차트를 짧은 코드로. 서버에서 정적 SVG로 생성해 요소에 `data-in`을 단다. 라이선스는 ISC로 알려져 있으나 확인 필요. 권장: **조건부.**

## B-12. 도입 순서 제안

1. **P1** `data-step`/`--step` 노출(코드 한 줄). 즉시.
2. **P5 확인:** `\htmlData{hl=…}`로 수식 항 강조가 현재 되는지 실험(코드 변경 없이 가능할 수 있음).
3. **P3 (WAAPI seek)** 또는 **P2 (`--t`)**: 연속 애니메이션이 필요한 첫 장면이 나왔을 때.
4. 3D·수식 변형처럼 현재 규약으로 불가능한 일부 장면만 **사전 렌더 영상 장면** 템플릿(Manim 또는 Motion Canvas)으로. 영상 장면은 `<video>`를 `data-in` 규약에 올리고 `video.currentTime = t - t0`로 seek.
5. GSAP/anime.js는 선언적 DSL을 설계할 이유가 생겼을 때만.

---

# C. 제작자·연구 자료와 설계 규칙

## C-1. 3Blue1Brown / Manim

- 이번 검색으로 Grant Sanderson이 **왜 Manim을 만들었는지, 설계 원칙이 무엇인지에 대한 직접 인용은 확보하지 못했다.** (확인 필요) 확인한 사실:
  - Manim은 2015년 초 그가 만들었고, 채널의 시각 자료를 위해 쓴 수학 애니메이션 Python 라이브러리다. 2차 자료(위키피디아, IAPS 인터뷰 요약)에서 확인. https://en.wikipedia.org/wiki/3Blue1Brown , https://iaps.info/2025/01/22/exploring-the-path-of-3blue1brown-a-conversation-with-grant-sanderson/
  - 2024-10 "How I animate 3Blue1Brown | A Manim demo with Ben Sparks"가 작업 방식을 보여준다(영상, 본문은 이번에 읽지 못함). https://www.3blue1brown.com/lessons/manim-demo/ , 소스 `github.com/3b1b/videos` `_2024/manim-demo/`
  - Summer of Math Exposition 안내(SoME1)와 3b1b "What makes a great math explanation?" 레슨에 조언이 있다고 한다. 본문은 이번에 읽지 못함. https://www.3blue1brown.com/lessons/some1 , https://www.3blue1brown.com/blog/some1
  - 팟캐스트 Lex Fridman #118, Dwarkesh Podcast에서 방식을 논한다. 인용은 확인하지 못했다. https://www.dwarkesh.com/p/grant-sanderson
- 이 항목은 **후속 조사 필요**(영상 자막을 antigravity `youtube-research`로 수집).
- 설계에서 확실히 말할 수 있는 것: Manim은 "코드로 장면을 구성하고, 각 변환을 명시적 객체 변환으로 표현"하는 방식이다. 이것은 D3의 object constancy와 같은 원리다(C-7).

## C-2. Jay Alammar, The Illustrated Transformer

- https://jalammar.github.io/illustrated-transformer/ (접근 2026-12-04)
- 구조: 블랙박스 하나로 시작 → 인코더·디코더 스택 → 하위 층 → **텐서가 흐르는 길을 따라감** → 단어 하나의 벡터로 직관 → 행렬로 일반화 → 확장(멀티헤드, 위치 인코딩, 잔차) → 전체 파이프라인과 학습. 앞 그림 위에 다음 그림을 쌓는다. 같은 예문("animal … tired")을 반복해 쓴다. 서문에서 "조금 단순화하고 개념을 하나씩 소개"한다고 밝힌다. 색 코딩은 위치 인코딩 그림에만 쓴다(패턴이 보이게 하려는 목적).

## C-3. Distill, Research Debt

- https://distill.pub/2017/research-debt/ (접근 2026-12-04)
- 설명 노력은 한 번이고 이해 비용은 독자 수만큼 곱해진다. 좋은 설명은 아이디어를 **변환**하는 일이며 발견만큼의 통찰이 필요할 수 있다. 설명이 어렵다는 것은 설명자가 덜 이해했다는 신호. 추상과 표기는 "연구의 사용자 인터페이스". 이 페이지는 인터랙티브 설명 자체에는 적은 내용만 담았다. Distill의 별도 인터랙티브 가이드라인은 이번에 읽지 못함(확인 필요).

## C-4. Bret Victor, Explorable Explanations

- http://worrydream.com/ExplorableExplanations/ (접근 2026-12-04)
- 세 기법: 반응형 문서, 탐색 가능한 예시, 맥락 정보. 같은 시스템의 **여러 표현을 동시에** 보여준다. 설명이 주(主)이고 상호작용은 선택적 깊이다. 저자가 안내한다. 단순화가 성립하는 곳과 깨지는 곳을 밝힌다. 기본 읽기 경로가 완결되어야 한다.
- Peripato에 적용: 영상형이라 상호작용은 제한적. "질문" 기능(Q&A)과 보충 장면이 "탐색"에 해당한다. 단순화의 한계를 말하는 규칙은 지금 바로 쓸 수 있다.

## C-5. Polo Club, Transformer Explainer

- Cho et al., arXiv 2408.04619 (2024). https://arxiv.org/abs/2408.04619 (접근 2026-12-04, 초록만 확인)
- 설계: 개요에서 데이터 흐름을 보이고 **요청 시 수학 세부를 점진적으로** 연다(다단계 추상화). 추상 단계 사이를 **부드러운 전환**으로 이어 고수준 구조와 저수준 연산을 연결한다. 사용자 입력과 하이퍼파라미터로 실험. 브라우저 안에서 실제 GPT-2를 실행해 실제 모델 동작을 보인다. 사용자 연구 90명에서 이해와 참여도의 유의미한 이점, 사용자 49만 명 이상(초록 기준). 연구 세부(비교 조건, 척도)는 확인 필요. 코드 저장소는 이번에 열어보지 못함(확인 필요).

## C-6. Brendan Bycroft, LLM Visualization

- https://bbycroft.net/llm (접근 2026-12-04). 본문이 JS 렌더링이라 이번에 구현·상호작용 방식을 확인하지 못했다(확인 필요). 근거 없이 쓰지 않는다. 일반적으로 알려진 점(3D로 nano-GPT를 단계별로 걸어 다님)은 후속 확인 필요.

## C-7. Mike Bostock

- Object Constancy: https://bost.ocks.org/mike/constancy/ (접근 2026-12-04). 같은 데이터 요소는 전환 중 같은 도형으로 유지해 눈으로 추적하게 한다. 키 함수로 조인. 계속 있는 요소는 이동·크기 변화(update), 새 것은 페이드인(enter), 사라질 것은 페이드아웃(exit). **움직임은 이해에 도움될 때만.** 관련 없는 데이터셋 사이는 크로스페이드 또는 즉시 전환(움직임이 거짓 연결을 암시하지 않도록). 축·눈금도 함께 전환.
- Towards Reusable Charts: https://bost.ocks.org/mike/chart/ (접근 2026-12-04). 클로저로 설정을 묶고 getter/setter로 노출하는 재사용 컴포넌트 구조. Peripato에서는 "템플릿 = 설정 가능한 컴포넌트"라는 사고와 같다.

## C-8. Mayer, 멀티미디어 학습 원칙

- 효과 크기(중앙값 d): 일관성(coherence) 0.86(18/19 양의 결과), 신호(signaling) 0.70(26/28), 중복(redundancy) 0.10(8/12). https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf (PDF 압축본이라 직접 못 읽고 검색 요약으로 확인, 확인 필요).
- 분절(segmenting) 56개 연구 메타분석에서 유지·전이에 작은~중간 효과. https://pmc.ncbi.nlm.nih.gov/articles/PMC7940870 (확인 필요, 검색 요약 기준)
- Noetel 등 메타-메타분석에서 가장 큰 효과는 시간·공간 근접, 신호. 양식(modality), 애니메이션, 일관성, 분절, 언어적 중복도 견고. https://www.doi.org/10.1007/S10648-018-9456-4 (확인 필요, 검색 요약 기준)
- 효과 크기는 측정 방식(Cohen d / Hedges g)이 달라 직접 비교하지 말 것.

## C-9. 설계 규칙 (조치 가능한 15개)

| # | 규칙 | 근거 | Peripato 적용 |
|---|---|---|---|
| 1 | 한 장면은 한 가지 개념만. 관련 없는 장식·움직임을 제거(일관성) | Mayer: coherence 중앙값 d 0.86 (C-8) | 장식용 반복 애니메이션 금지(A-12). `lesson.py lint`에 규칙 추가 후보 |
| 2 | 지금 말하는 것을 **강조(신호)**: 색·크기·흐려짐으로 | Mayer: signaling d 0.70 (C-8) | `data-hl`/`data-dim`을 단계마다 반드시 쓰고 대사의 핵심 대상 하나만 강조 |
| 3 | 말하는 순간 그 그림이 나타나게 (시간 근접) | Mayer: temporal contiguity (Noetel 메타-메타, C-8) | 큐 시각 = 요소 등장 시각. 대사보다 약간 앞서 등장 허용(0.3초). 대사 뒤에 나오지 않게 |
| 4 | 설명하는 글자는 **관련 그림 바로 옆**에 (공간 근접) | Mayer: spatial contiguity | 범례는 도형 옆, 라벨은 도형에 직접. 범례 표를 구석에 두지 않는다(패턴 2의 "상시 범례"는 도형 근처에서 재확인 필요) |
| 5 | **음성 + 그림**을 쓰고 화면에 대본 글자를 가득 채우지 않는다 (중복 원칙, 효과 작음 d 0.10 → 해롭지 않으나 이득도 없음) | Mayer: redundancy / modality | 화면 글자는 핵심어·수식·라벨로 한정. 플레이어는 자막이 기본 켜짐(`cc` 기본 true)이라 영상형에서는 "자막 끔"이 학습엔 유리할 수 있다. 사용자 선택은 존중하되 기본값을 재검토(확인 필요) |
| 6 | 긴 과정을 **자기 속도로 소화할 덩어리**로 나눈다 (분절) | Mayer: segmenting 56개 연구 (C-8) | 장면 30–90초(이미 규칙). 단계 3–8개. 단계 사이 숨 돌리는 간격 |
| 7 | **블랙박스 → 확대**: 큰 구조 먼저, 그다음 내부로 | Alammar (C-2), Transformer Explainer (C-5), 패턴 1 | 장면 1: 전체 3–4블록 → 이후 장면에서 한 블록 확대. 확대 때 화면의 위치·색을 유지 |
| 8 | **한 예시를 끝까지** 반복 사용 | Alammar (C-2) | 강의마다 극소 예시 하나(`lecture-theory` 규칙과 같음). 장면마다 새 예시 금지 |
| 9 | 직관 → 행렬/수식 순서 (먼저 벡터 하나, 그다음 행렬로 일반화) | Alammar (C-2) | 비유 → 그림 → 수식 순서(CLAUDE.md 4절 1항) 유지. 수식은 항 단위로 나타나게 |
| 10 | **같은 도형은 같은 도형으로 움직인다**. 지우고 다시 그리지 않는다 | Bostock object constancy (C-7) | 단계가 바뀔 때 요소를 이동·크기·색 변화(transition)로 표현. 새 요소는 페이드인, 사라질 것은 페이드아웃 |
| 11 | 관련 없는 화면 전환에는 움직임을 만들지 않는다. 컷 또는 크로스페이드 | Bostock (C-7) | 장면 간 전환은 컷/페이드. 장면 안 `translate` 효과는 의미 있는 이동에만 |
| 12 | 단순화가 성립하는 범위와 깨지는 곳을 말한다 | Bret Victor (C-4) | 장면 끝이나 "한계" 장면에 "이 그림은 …를 생략했다"를 한 줄. 대본 lint 후보 |
| 13 | 같은 시스템을 **두 표현으로** 나란히 (그림 + 수식, 그림 + 코드) | Bret Victor (C-4), 패턴 4·10 | 수식 항과 도형을 같은 색·같은 `data-hl`로 연결(A-9) |
| 14 | 기본 시청 경로가 **그 자체로 완결**. 상호작용·질문은 선택 | Bret Victor (C-4), Distill (C-3) | Q&A와 보충 장면은 선택 기능. 본 강의는 질문 없이 이해 가능해야 |
| 15 | 좋은 설명은 개념을 **변환**한다(비유·재구성). 설명이 막히면 이해가 덜 된 신호 | Distill Research Debt (C-3) | 자료조사 단계에서 "한 문장 설명이 안 되면 장면을 만들지 않는다" 점검 항목 추가 후보 |
| 16 | **긴 시간 걸리는 움직임은 설명을 따라가게** 하거나 정적 단계로 쪼갠다 (애니메이션 이득은 학습자 속도 조절이 있을 때 확실, 확인 필요) | Noetel(애니메이션 효과 견고, C-8) / 영상 특성상 속도 통제 부족 | 연속 애니메이션은 단계로 분절해 일시정지·되감기 때 정지 화면에서도 의미가 완결되게 |

(16개: 15개 요구 범위를 약간 넘겼다. 16번은 "확인 필요" 표시가 있어 필수는 아니다.)

## C-10. 이번 조사에서 확인하지 못한 것 (후속 조사 대상)

1. 3b1b가 Manim을 만든 이유와 설계 원칙의 직접 인용(영상 자막, SoME 안내).
2. Transformer Explainer 논문 본문의 구체적 설계 목표 문구와 GitHub 구현(https://github.com/poloclub/transformer-explainer, 확인 필요).
3. Bycroft LLM Visualization의 구현 방식.
4. Distill의 인터랙티브 기사 가이드라인.
5. Mayer 원칙의 원본 표(PDF 텍스트 추출 필요). 로컬 저장본: `/home/ian/.murmur/users/ian/claude/projects/-home-ian-work-Peripato/0a889147-862e-4f64-b00a-275a67fdc166/tool-results/webfetch-1796346244578-mljzwe.pdf`(`pdftotext`로 추출 가능, 확인 필요).
6. Revideo 라이선스·유지보수, Motion Canvas 웹 임베드 플레이어, Penrose 라이선스, Mermaid·Excalidraw 라이선스.
7. Firefox의 CSS `d:` 보간, `offset-path`의 SVG 요소 적용, 모바일에서 `--t` 프레임마다 갱신 성능은 실제 기기에서 측정해야 한다.

## 부록: 이번에 참조한 URL (접근일 2026-12-04)

- https://developer.mozilla.org/en-US/docs/Web/API/Document/timeline
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/animate
- https://developer.mozilla.org/en-US/docs/Web/CSS/@property
- https://developer.mozilla.org/en-US/docs/Web/CSS/offset-path
- https://developer.mozilla.org/en-US/docs/Web/CSS/:has
- https://katex.org/docs/supported.html
- https://webflow.com/blog/gsap-becomes-free , https://gsap.com/community/standard-license/
- https://animejs.com/documentation/getting-started , https://newreleases.io/project/github/juliangarnier/anime/release/v4.0.0
- https://motion.dev/docs/feature-comparison
- https://www.remotion.dev/docs/license , https://www.remotion.dev/docs/license/faq
- https://github.com/motion-canvas/motion-canvas , https://github.com/redotvideo/revideo
- https://docs.manim.community/en/stable/changelog/0.21.0-changelog.html
- https://github.com/theatre-js/theatre
- https://docs.lottiefiles.com/dotlottie-players/components/player-component/methods , https://rive.app/docs/runtimes/web/state-machines
- https://penrose.cs.cmu.edu/docs/ref/
- https://arxiv.org/abs/2408.04619
- https://distill.pub/2017/research-debt/
- http://worrydream.com/ExplorableExplanations/
- https://bost.ocks.org/mike/constancy/ , https://bost.ocks.org/mike/chart/
- https://jalammar.github.io/illustrated-transformer/
- https://www.3blue1brown.com/lessons/manim-demo/ , https://www.3blue1brown.com/lessons/some1
- https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC7940870 , https://www.doi.org/10.1007/S10648-018-9456-4
