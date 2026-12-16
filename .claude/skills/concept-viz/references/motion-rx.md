# 모션 처방 마크업 (concept-viz 6절의 "어떻게" 칸)

처방마다 지금 장면 규약(`data-in`·`data-hl`·`data-play`·`mv-*`, 오디오 시계 seek)으로 쓰는 가장 작은 꼴이다. 좌표·글은 예시다. 실제 장면은 템플릿의 배치 클래스 안에 넣는다.
`tests/test_motion_rx.py`가 아래 `html` 블록마다 `lesson.py`의 움직임 판정을 돌린다(블록 바로 위 `### <처방 id>` 제목으로 짝을 찾는다). 블록을 고치면 시험도 통과해야 한다.

공통 규칙
- 움직이는 것은 `[data-play="k"]` 요소(자신 포함) 안에 둔다. 단계 k의 대사 줄이 시작될 때부터 오디오 시계로 돈다. k는 대본의 `cue`와 같다.
- **박자**: 첫 움직임은 `--d:.25s` (문장 시작 뒤 0.2–0.3초). 같은 단계의 뒤따르는 움직임은 앞의 `--d + --dur`에서 시작한다.
- **길이**: 페이드 .37s, 국소 변형 .47s, 이동 .6s(데이터 이동은 .6–3s), 과정 4–12s.
- **곡선**: `--ease`를 쓰지 않으면 부품마다 맞는 토큰이 기본이다(2026-12-16, `.slide`의 변수). 등장(`mv-in` `mv-fade` `mv-enter` `mv-ghost` `mv-head`)은 `--e-in`(out-cubic), 사라짐(`mv-out`)은 `--e-out`(in-cubic), 나머지 움직임은 `--e-move`(대칭 in-out, 예전 기본과 같다). 카메라(`.cam`)는 `--e-cam`(in-out cubic). 손으로 곡선을 바꿀 때도 토큰을 쓴다: `--ease:var(--e-in)`. 한 강의 안에서 같은 종류의 움직임에 다른 곡선을 섞지 않는다.
- 처음부터 보이는 부품(`mv-path`의 점, `mv-shift`, `mv-count`, `mv-lit`·`mv-turn`의 대상)이 그 단계 전에는 없어야 하면 `data-in="k"`도 단다. `mv-in`·`mv-fade`·`mv-enter`·`mv-draw`·`mv-wipe`·`mv-grow`·`mv-ghost`·`mv-head`는 시작 전 모습이 비어 있어 `data-in`이 필요 없다. `lesson.py check`(겹침 검사)도 그렇게 본다: `mv-in`·`mv-fade`·`mv-enter`·`mv-ghost`·`mv-grow`는 그 `data-play` 단계부터, `mv-out`은 그 단계 전까지만 화면에 있다. 그래서 `.swap` 안의 교차 페이드는 겹침이 아니다.
- 평소 스타일 = 끝난 그림. 끝난 그림만 봐도 결론이 보여야 한다(썸네일, 되감기 직후, `check`).

## 시선 이끌기

### focus-shift
말하는 행·노드에만 강조. 다음 문장에서 다음 대상으로 옮겨 간다. 이것만으로는 개념 장면의 처방이 되지 않는다(늘 함께 쓰는 바탕).
```html
<table class="cmp"><tr data-hl="2"><td>DDPM</td><td>1000</td></tr><tr data-hl="3"><td>DDIM</td><td>50</td></tr></table>
```

### flash-value
뜻밖의 수치가 0.2초에 오류색이 되고, 0.2초 머문 뒤 0.4초에 돌아온다(`mv-flash`, 기본 .8s). 다른 색이면 `--fc:var(--ac)`.
```html
<p class="say" data-play="3">메모리 <b class="mv-flash" style="--d:.25s">41 GB</b></p>
```

### highlighter
인용 문장의 핵심 구절에 형광펜 띠가 왼쪽에서 오른쪽으로 약 0.7초에 지나간다(`mv-sweep`).
```html
<p class="say" data-play="2">“모든 토큰 쌍을 <span class="mv-sweep" style="--d:.25s">한 번에 비교</span>한다”</p>
```

## 순서와 흐름

### growing-pipeline
문장 하나에 노드 하나, 선 하나. 들은 순서대로 쌓인다. 단계마다 `data-play` 묶음 하나.
```html
<svg viewBox="0 0 1200 300">
<g data-play="1"><rect class="bx mv-in" x="40" y="110" width="220" height="90" style="--d:.25s;--dur:.4s"/><text class="tn mid" x="150" y="165">encoder</text></g>
<g data-play="2"><path class="fl mv-draw" pathLength="1" d="M260 155 H400" style="--d:.25s;--dur:.4s"/>
<rect class="bx mv-in" x="400" y="110" width="220" height="90" style="--d:.65s;--dur:.4s"/><text class="tn mid mv-fade" x="510" y="165" style="--d:.65s">latent</text></g>
</svg>
```

### data-move
알약 모양 표시가 출발 노드에서 도착 노드로 선을 따라 간다(.6–3s). 도착하면 도착 노드가 잠깐 켜진다(`mv-lit`, `--d` = 이동의 `--d + --dur`).
```html
<svg viewBox="0 0 1200 300"><g data-play="3" data-in="3">
<rect class="bx mv-lit" x="700" y="110" width="220" height="90" style="--d:1.25s;--dur:.5s"/>
<circle class="dotP mv-path" r="12" style="offset-path:path('M260 155 H700');--d:.25s;--dur:1s"/>
</g></svg>
```

### rail-travel
경로의 모양이 뜻일 때. 곡선이 그려지고(`mv-draw`), 점이 그 위를 지나고(`mv-path`, 같은 `d`), 경로가 사라진다(그린 선을 `mv-out` 묶음으로 감싼다. 같은 선을 하나 더 겹치면 처음부터 보여 그리기를 가린다).
```html
<svg viewBox="0 0 1200 300"><g data-play="2" data-in="2">
<g class="mv-out" style="--d:2.6s;--dur:.3s"><path class="fl mv-draw" pathLength="1" d="M100 250 C400 40 800 40 1100 250" style="--d:.25s;--dur:.8s"/></g>
<circle class="dotP mv-path" r="12" style="offset-path:path('M100 250 C400 40 800 40 1100 250');--d:1.05s;--dur:1.5s"/>
</g></svg>
```

### pass-through
이동하는 점이 지나는 층의 부품을 하나씩 켠다. 층마다 `mv-lit`의 `--d` = 점이 그 층에 닿는 시각.
```html
<svg viewBox="0 0 1200 400"><g data-play="2" data-in="2">
<circle class="dotP mv-path" r="12" style="offset-path:path('M600 40 V360');--d:.25s;--dur:1.5s;--ease:linear"/>
<rect class="bx mv-lit" x="450" y="100" width="300" height="60" style="--d:.55s"/>
<rect class="bx mv-lit" x="450" y="240" width="300" height="60" style="--d:1.25s"/>
</g></svg>
```

### fan-out
하나의 명세에서 여러 구현으로 갈라지는 선이 함께 그려지고(`mv-draw` 같은 `--d`), 끝에서 세 칸이 함께 켜진다.
```html
<svg viewBox="0 0 1200 400"><g data-play="2">
<path class="fl mv-draw" pathLength="1" d="M300 200 L700 80" style="--d:.25s;--dur:.5s"/>
<path class="fl mv-draw" pathLength="1" d="M300 200 L700 200" style="--d:.25s;--dur:.5s"/>
<path class="fl mv-draw" pathLength="1" d="M300 200 L700 320" style="--d:.25s;--dur:.5s"/>
<g class="mv-fade" style="--d:.75s"><rect class="bx hl" x="700" y="50" width="200" height="60"/><rect class="bx hl" x="700" y="170" width="200" height="60"/><rect class="bx hl" x="700" y="290" width="200" height="60"/></g>
</g></svg>
```

## 대비와 바로잡기

### instead-of
흔한 오해(틀린 대안)를 한 단계 보인 뒤, 다음 단계에 20% 밝기로 흐리고(`mv-dim`) 그 자리에 맞는 것을 넣는다(옆에서 오면 `mv-enter`, 제자리면 `mv-fade`). 멈춤 .3–.75s를 둔다. `mv-enter`는 시작 전에 숨어 있으므로 `data-in`이 필요 없다.
```html
<div class="vs" data-play="3">
<div class="card bad mv-dim" style="--d:.25s;--dur:.37s"><p>평균 행동으로 간다</p></div>
<div class="card good mv-enter" style="--d:.9s;--dx:-40px"><p>두 봉우리를 따로 기억한다</p></div>
</div>
```

### fix-in-place
틀린 문장·설정이 같은 상자 안에서 0.45초 교차 페이드로 고쳐진다. 테두리 색은 상자를 둘 겹쳐 바꾼다(`.swap`). `.swap`의 카드는 겹쳐 놓이므로(`position:absolute`) `.swap`에 높이를 준다. 없으면 높이 0 상자 밖으로 글자가 나가 check가 OUTCARD로 막는다.
```html
<div class="swap" data-play="2" style="height:160px">
<div class="card bad mv-out" style="--d:.25s;--dur:.45s"><pre>lr = 1e-1</pre></div>
<div class="card good mv-fade" style="--d:.25s;--dur:.45s"><pre>lr = 1e-4</pre></div>
</div>
```

### step-aside
원래 대상이 약 0.7초에 옆으로 비켜나고(그 자리에 놓인 채 `--dx`에서 출발 = 비켜 선 자리가 평소 자리), 빈자리에 비교 대상이 들어온다.
```html
<div class="two" data-play="2">
<div class="card mv-shift" style="--d:.25s;--dur:.7s;--dx:320px"><p>CNN</p></div>
<div class="card hl mv-fade" style="--d:.95s"><p>ViT</p></div>
</div>
```

### one-side-grows
같은 축 위에서 한쪽 막대만 늘어나고 다른 쪽은 그대로다. 늘어나는 쪽 막대(`.br` 안의 `<i>`)만 `mv-grow`. 막대 길이 `--v`는 %로 쓴다.
```html
<div class="bars" data-play="2">
<div class="br"><span class="bl">RNN 메모리</span><i style="--v:30%"></i></div>
<div class="br hl"><span class="bl">attention 메모리</span><i class="mv-grow" style="--v:90%;--d:.25s;--dur:1.2s"></i></div>
</div>
```

## 비용과 규모를 시간으로

### scan-cursor
"매번 다 읽는다"는 비용. 강조가 목록을 한 칸에 약 0.25초로 지나간다(`mv-lit`, `--d`를 .25s씩). 끝나면 아무것도 강조되지 않는다.
```html
<div class="chips" data-play="2">
<span class="mv-lit" style="--d:.25s">t1</span><span class="mv-lit" style="--d:.5s">t2</span>
<span class="mv-lit" style="--d:.75s">t3</span><span class="mv-lit" style="--d:1s">t4</span>
</div>
```

### repeat-count
같은 이동을 되풀이하며 횟수 배지가 올라간다. 배지의 `--dur` = 한 바퀴 × 횟수.
```html
<svg viewBox="0 0 1200 300"><g data-play="2" data-in="2">
<circle class="dotP mv-path" r="12" style="offset-path:path('M200 150 a200 100 0 1 0 400 0 a200 100 0 1 0 -400 0');--d:.25s;--dur:1s;--rep:3;--ease:linear"/>
</g></svg>
<p class="say" data-play="2"><b class="mv-count" style="--from:0;--to:3;--d:.25s;--dur:3s;--ease:linear"></b>회</p>
```

### param-motion
설정 값이 바뀌면 움직임이 바뀐다. 값마다 단계 하나, 같은 경로에 `--rep`만 다르게(`.swap`).
```html
<svg viewBox="0 0 1200 300"><g class="swap">
<g data-in="2" data-out="3" data-play="2"><circle class="dotP mv-path" r="12" style="offset-path:path('M200 150 H1000');--d:.25s;--dur:1s"/></g>
<g data-in="3" data-play="3"><circle class="dotP mv-path" r="12" style="offset-path:path('M200 150 H1000');--d:.25s;--dur:1s;--rep:3"/></g>
</g></svg>
```

### unroll-loop
반복 고리를 일자 띠로 펼쳐 센다. 고리는 사라지고(`mv-out`) 띠의 칸이 차례로 생긴다(`mv-in`, 칸마다 `--d` .08s 간격).
```html
<svg viewBox="0 0 1200 300"><g data-play="3">
<circle class="ax mv-out" cx="200" cy="150" r="80" style="--d:.25s;--dur:.3s"/>
<rect class="bx mv-in" x="320" y="120" width="80" height="60" style="--d:.55s"/><rect class="bx mv-in" x="410" y="120" width="80" height="60" style="--d:.63s"/>
<rect class="bx mv-in" x="500" y="120" width="80" height="60" style="--d:.71s"/>
</g></svg>
```

### linked-gauges
값 하나가 여러 비용을 끌고 갈 때. 카운터·막대·칸 채우기를 같은 `--d`·`--dur`로 함께 움직인다.
```html
<div class="split" data-play="2">
<p class="say"><b class="mv-count" style="--from:1;--to:200;--d:.25s;--dur:3s"></b>장</p>
<div class="bars"><div class="br bad"><span class="bl">메모리</span><i class="mv-grow" style="--v:80%;--d:.25s;--dur:3s"></i></div></div>
</div>
```

### bars-plateau
막대를 0.37초씩 0.5초 간격으로 세우고, 끝에 정체선(점선)을 0.7초에 긋는다.
```html
<svg viewBox="0 0 1200 400"><g data-play="2">
<rect class="barN mv-growy" x="200" y="200" width="80" height="150" style="--d:.25s;--dur:.37s"/>
<rect class="barN mv-growy" x="320" y="120" width="80" height="230" style="--d:.75s;--dur:.37s"/>
<rect class="barN mv-growy" x="440" y="105" width="80" height="245" style="--d:1.25s;--dur:.37s"/>
<path class="fl cnd mv-draw" pathLength="1" d="M180 100 H560" style="--d:1.9s;--dur:.7s"/>
</g></svg>
```

## 구성과 교체

### ghost-to-solid
끼우고 빼기. 반투명 유령으로 먼저 꽂히고(30%), 조건이 맞으면 실체가 된다(`mv-ghost`, 기본 2s: 0.3s 나타남 → 머묾 → 0.7s 실체).
```html
<svg viewBox="0 0 1200 300"><g data-play="2"><rect class="bx hl mv-ghost" x="500" y="100" width="200" height="90" style="--d:.25s"/></g></svg>
```

### metaphor-swap
추상 도형이 비유 그림으로 바뀌었다가 다음 단계에 돌아온다. 같은 자리 `.swap`에 둘을 겹치고 교차 페이드.
```html
<div class="swap" data-play="2" style="height:160px">
<div class="card mv-out" style="--d:.25s;--dur:.37s"><p>key · value 표</p></div><div class="card hl mv-fade" style="--d:.25s;--dur:.37s"><p>도서관 색인 카드</p></div>
</div>
```

### metaphor-pills
비유 하나가 여러 부품에 대응할 때. 대사가 그 짝을 말할 때 그림 위에 알약이 하나씩 붙는다(단계마다 하나).
```html
<div class="chips"><span class="mv-in" data-play="2" style="--d:.25s;--dur:.37s">카드 = 노드</span><span class="mv-in" data-play="3" style="--d:.25s;--dur:.37s">실 = 엣지</span></div>
```

### code-to-figure
코드 한 줄에 띠가 깔리고(`mv-sweep`) 그 줄이 만드는 그림 요소가 잠깐 켜진다(`mv-lit`). 지금은 줄 단위(문장 시작) 박자라 "어림"이다. 줄과 그림을 잇는 선이 필요하면 같은 SVG 안에 `mv-draw`.
```html
<div class="codeex" data-play="2">
<pre><span class="mv-sweep" style="--d:.25s">loss.backward()</span></pre>
<svg viewBox="0 0 400 200"><rect class="bx mv-lit" x="40" y="60" width="300" height="80" style="--d:.95s"/></svg>
</div>
```

### clause-reading
흐린 노드 사슬을 깔아 두고, 문장마다 질의의 절 하나에 밑줄(`mv-draw`)이 그어지며 그 노드가 켜진다.
```html
<svg viewBox="0 0 1200 300">
<g data-play="2"><path class="fl mv-draw" pathLength="1" d="M100 80 H360" style="--d:.25s;--dur:.4s"/><rect class="bx mv-lit" x="100" y="160" width="260" height="80" style="--d:.65s"/></g>
<g data-play="3"><path class="fl mv-draw" pathLength="1" d="M400 80 H700" style="--d:.25s;--dur:.4s"/><rect class="bx mv-lit" x="400" y="160" width="300" height="80" style="--d:.65s"/></g>
</svg>
```

### filling-output
"끝까지 와야 읽힌다". 출력이 한 줄씩 차는 동안 오류 바가 떠 있다가(`mv-out`으로 끝에 사라짐), 닫는 줄에서 성공 표시가 들어온다.
```html
<div class="col" data-play="2">
<pre><span class="mv-fade" style="--d:.25s">{"step": 1,</span>
<span class="mv-fade" style="--d:.55s"> "loss": 0.42</span>
<span class="mv-fade" style="--d:.85s">}</span></pre>
<p class="card bad mv-out" style="--d:.85s;--dur:.2s">parse error</p>
<p class="card good mv-in" style="--d:1.05s;--dur:.37s">OK</p>
</div>
```

### running-ledger
숫자를 말할 때마다 계산서에 줄이 붙고 바뀐 값은 잠깐 색이 바뀐다. 단계마다 줄 하나(`mv-fade`), 바뀐 합계는 `mv-flash --fc:var(--ac)`. 줄 안의 단어 시각은 어림이다(2단계).
```html
<table class="cmp"><tr data-play="2"><td class="mv-fade" style="--d:.25s">토큰 4k × 32층</td></tr>
<tr data-play="3"><td class="mv-flash" style="--d:.25s;--fc:var(--ac)">= 21 GB</td></tr></table>
```

### card-fold
논문 카드를 소개한 뒤 0.4초에 머리말 크기로 작아지며 위로 올라가고, 아래에 본문이 쌓인다. 장면 `<style>`에 그 장면만의 `@keyframes`를 쓴다(장면 id 접두).
```html
<style>@keyframes s04-fold{from{transform:translateY(220px) scale(1.8)}} .slide .s04-fold{animation:s04-fold .4s ease-in-out .25s both}</style>
<div class="col" data-play="2"><div class="card s04-fold"><p>Vaswani et al. 2017</p></div><p class="say mv-fade" style="--d:.7s">본문 첫 줄</p></div>
```

## 과정

### process
개념 자체가 시간에 따라 일어나는 과정(쌓임, 수렴, 접힘, 휨과 폄, 갱신)일 때. 4–12초 한 덩어리, 끝난 그림을 몇 초 보인다. 템플릿 "움직이는 그림"과 `concept-viz` 4.7.
```html
<div class="col" data-play="2">
<svg viewBox="0 0 1200 300"><path class="cP mv-draw" pathLength="1" d="M150 150 C400 30 700 270 1040 140" style="--dur:6s;--ease:linear"/>
<circle class="dotP mv-path" r="14" style="offset-path:path('M150 150 C400 30 700 270 1040 140');--dur:6s;--ease:linear"/></svg>
</div>
```

## 카메라 (2단계, concept-viz 4.8)

### zoom-in-out
큰 그림의 한 자리에서 세부가 바뀔 때. 그 단계에 `.cam`이 그 자리로 확대되고(`--e-cam` .7s), 확대한 채로 바뀌는 것이 움직이고, 다음 단계에 원래 구도로 돌아온다. 마지막 단계는 원래 구도. 폰 세로에서 작은 라벨을 읽히게 하는 데도 쓴다.
```html
<style>[data-sid=s04][data-step="2"] .cam{transform:translate(-300px,-120px) scale(1.6)}</style>
<div class="body" style="overflow:hidden"><div class="cam">
<svg viewBox="0 0 1200 400"><rect class="bx" x="40" y="60" width="300" height="200"/>
<g data-play="2"><path class="fl mv-draw" pathLength="1" d="M520 220 H700" style="--d:.8s"/></g></svg>
</div></div>
```

### evidence-zoom
스크린숏·표의 한 칸이 근거일 때. 그 칸으로 확대하고, 판정 알약이 붙고, 다음 단계에 원래 구도.
```html
<style>[data-sid=s04][data-step="2"] .cam{transform:translate(-520px,-200px) scale(2)}</style>
<div class="body" style="overflow:hidden"><div class="cam">
<img src="fig.png" alt="표 3"><span class="tag mv-in" data-play="2" style="--d:.8s;position:absolute;left:700px;top:260px">맞음</span>
</div></div>
```

## 부품 쓰는 법 (2026-12-16 추가·수정, 모션 1단계 평가 B8–B10)

처방이 아니라 처방 안에서 쓰는 부품이다(`design/themes/base.css`). 시간 변수는 모두 같다: `--d`(시작), `--dur`(길이), `--rep`(반복), `--ease`(곡선, 없으면 부품의 토큰).

#### 점선 그리기 (`mv-draw` on 점선, `mv-wipe`)
점선(`stroke-dasharray` 속성, `.dash`, `.cnd`, `.alt`, `.cQ`)에 `mv-draw`를 달면 점선을 유지한 채 잘라 보이는 창(clip-path)이 왼쪽에서 오른쪽으로 열린다. 방향은 `.rtl` `.ttb` `.btt`. 장면 클래스로 점선을 만들었으면 `.dash`를 쓰거나 `mv-draw` 대신 `mv-wipe`를 단다. **점선에는 `pathLength="1"`을 달지 않는다**(점선 간격도 길이 1 기준이 되어 실선이 된다). 창은 상자 전체를 지나가므로 선의 방향과 창의 방향을 맞춘다(오른쪽→왼쪽 선이면 `.rtl`). `marker-end` 화살촉도 창 안에 있어 마지막에 드러난다. `--wb`(기본 30px)는 상자 밖 여유(선 굵기·화살촉).
```html
<path class="fl cnd mv-draw" d="M100 200 H700" marker-end="url(#c)" style="--d:.25s;--dur:.8s"/>
<path class="fl thin dash mv-draw ttb" d="M760 60 V300" style="--d:.25s;--dur:.6s"/>
```

#### 잠깐 켜기 (`mv-lit`) — 요소 종류마다 다르다
HTML 상자는 연한 배경과 안쪽 테두리. SVG 글자(`text`)는 강조색 글자. 닫힌 도형(`rect` `circle` `ellipse` `polygon`)은 연한 면과 강조색 테두리. 열린 선(`path` `line`)은 강조색 선만(면을 칠하지 않는다). 닫힌 `path`에 면도 켜려면 `.fill`. `<g>`에 달면 묶음 전체가 빛난다(`mv-glow`와 같다).
```html
<text class="tn mv-lit" x="100" y="80" style="--d:.25s">ORB-SLAM2</text>
<path class="area mv-lit fill" d="M300 40 L400 40 L350 100 Z" style="--d:.5s"/>
```

#### 지나가는 형광펜 (`mv-sweep.pass`)
띠가 왼쪽에서 들어와(앞 30%) 머물다가(가운데 40%) 오른쪽으로 빠진다(끝 30%). 끝난 그림에 띠가 남지 않는다. 기본 2s. 한 화면에 강조를 하나만 남길 때(평가 B5) 띠가 남는 `mv-sweep` 대신 쓴다.
```html
<p class="say" data-play="4"><span class="mv-sweep pass" style="--d:.25s;--dur:2.4s">ORB-SLAM3가 실행</span>한다</p>
```

#### 나타나며 들어오기 (`mv-enter`)와 출발 변환 (`--from-t`)
`mv-enter`는 제 단계 전에는 숨어 있고, `--dx`·`--dy`만큼 떨어진 자리에서 out-cubic으로 오며 처음 40% 동안 나타난다(기본 .6s). `mv-shift`는 같은 이동이지만 처음부터 보인다(비켜 서기). 둘 다 `--from-t`에 변환 하나를 통째로 주면 그것이 출발 모습이다(`translate`와 `rotate`·`scale`을 함께). SVG 요소의 회전 중심은 `--from-o`(기본은 그 요소 상자의 왼쪽 위, `center`면 가운데). `--from-t`가 있으면 `--dx`·`--dy`는 무시된다.
```html
<div class="card good mv-enter" data-play="3" style="--d:.9s;--dx:-56px"><p>두 봉우리를 따로 기억한다</p></div>
<g class="mv-enter" data-play="2" style="--d:.25s;--dur:.8s;--from-t:translate(-120px,40px) rotate(-30deg);--from-o:center"><rect class="bx" x="600" y="160" width="140" height="60"/></g>
```

#### 번갈아 켜기 (`mv-turn`)
두 대상이 번갈아 켜진다(A가 켜진 동안 B는 꺼짐). 한 주기 `--dur`(기본 1.6s)의 앞 절반에 켜지고 뒤 절반에 꺼지며, `--rep`(기본 3)번 되풀이한 뒤 꺼진 채 끝난다. B의 `--d`를 A보다 `--dur`의 절반만큼 늦춘다. 요소 종류에 따른 켜짐은 `mv-lit`과 같다(HTML 상자·SVG 글자·닫힌 도형·열린 선·`<g>`는 빛남). 셋 이상을 돌리면 `--dur`를 개수만큼 나눠 `--d`를 늦추되, 켜진 몫이 주기의 절반이므로 둘 이상이 함께 켜지는 순간이 생긴다(셋 이상은 `mv-lit`을 `--d`로 늘어놓는 scan-cursor가 낫다).
```html
<div class="two" data-play="5">
<div class="card mv-turn" style="--d:.25s;--dur:1.6s;--rep:3"><p>특징점 지도</p></div>
<div class="card mv-turn" style="--d:1.05s;--dur:1.6s;--rep:3"><p>IMU 사전적분</p></div>
</div>
```

#### 묶음 다시 켜기 (`mv-glow`)
이미 그려진 선 여러 개(그래프 전체, 경로 묶음)를 한 번에 잠깐 빛낸다. 선을 다시 그리지 않는다(평가 B10: 선 17개를 겹쳐 그린 대신). `<g>`에 단다. 기본 1s, 15–70% 구간에 강조색 빛. `--rep`로 되풀이.
```html
<g class="mv-glow" data-play="3" style="--d:.25s;--dur:1.2s">
<path class="fl" d="M100 300 L300 120 L500 260"/><path class="fl" d="M100 120 L500 300"/>
</g>
```

#### 그린 뒤 화살촉 (`mv-head`)
`marker-end`를 `mv-draw` 선에 바로 달면 화살촉이 그리기 전부터 보인다. 선과 화살촉을 나눈다: `--d`·`--dur`를 감싸는 `<g>`에 두고, 그 안에 그리는 선(`mv-draw`, 화살촉 없음)과 같은 `d`의 쌍둥이 선(`mv-head` + `marker-end`, 선은 그리지 않음)을 둔다. `mv-head`는 `--d + --dur`(선이 다 그려진 때)에 `--hd`(기본 .12s) 동안 나타난다. 점선은 `mv-draw`가 창으로 열리므로 화살촉을 그 선에 그대로 달아도 마지막에 나온다.
```html
<g data-play="2" style="--d:.25s;--dur:.8s">
<path class="fl mv-draw" pathLength="1" d="M100 150 H600"/>
<path class="mv-head" d="M100 150 H600" marker-end="url(#m)"/>
</g>
```

#### 글자 테두리 (`.halo`)
선 위에 얹히는 라벨이 읽히게 글자 뒤에 배경색 테두리를 둔다. SVG는 `text`나 글자를 담은 `<g>`에(`paint-order:stroke`, 8px), HTML 글자는 그림자 고리. 카드 위 글자는 `.halo.oncard`(카드색). 장면마다 따로 만들지 않는다.
```html
<g class="halo"><text class="tb mid" x="245" y="230">ORB-SLAM2</text><text class="tr mid tsub" x="245" y="308">지도 재사용</text></g>
```

#### 카메라 감싸개 (`.cam`)
그림 전체를 감싸는 `<g>`나 `<div>`에 `.cam`을 달면 transform이 `--cam-dur`(기본 1s) 동안 `--e-cam`으로 바뀐다. 기준점은 왼쪽 위라 `translate`·`scale` 값을 무대 좌표로 읽는다. 단계마다 transform은 장면 `<style>`이 정한다. 웹 플레이어는 이 transition을 끄고 같은 움직임(앞 단계 → 이 단계, 같은 길이·곡선)을 오디오 시계로 돌린다: 일시정지하면 멈추고, 탐색하면 그 시각의 자리에 놓인다(2026-12-17, `player/app.js` runCam). 플레이어가 장면 루트에 `data-sid`와 지금 단계 `data-step`을 달아 주므로, 단계별 transform은 `[data-sid=s09][data-step="3"] .cam{…}`처럼 고른다(위 `zoom-in-out`·`evidence-zoom` 처방).
```html
<g class="cam s09-cam"><!-- 그림 전체 --></g>
```
