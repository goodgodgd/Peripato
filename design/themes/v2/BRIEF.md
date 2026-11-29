# 디자인 테마 v2 작업 지시 (공통)

너는 Peripato(보고 듣고 묻는 개념 강의 스튜디오)의 **장면 디자인 테마**를 만든다. 배경은 `/home/ian/work/Peripato/CLAUDE.md`, 장면 규약은 `studio/.claude/skills/scene-author/SKILL.md`를 읽는다. (아이 강의는 이 프로젝트에서 빠졌다. 무시한다.)

이번은 **모델별 통합 작업**이다. 강의 유형별로 나누지 않고, 네가 **테마 4개**(밝은 2 + 어두운 2)를 만든다. 테마 하나 = **9장짜리 덱** 하나다.

## 1. 사용자가 이미 고른 취향 (v1 시안 분석 — 이것이 출발점)

v1(`design/themes/<유형>/claude-t*.html`, `gemini-t*.html`, 20×5 시안)에서 사용자가 고른 것:
논문 리뷰 claude t2-journal·t3-aurora / gemini t1-atelier-paper·t4-obsidian-studio, 논문 계보 claude t1-metro·t3-gitlog / gemini t2-obsidian-atlas, 원천 이론 claude t3-neon-grid / gemini t2-editorial·t5-biolum, 기술 스택 claude t1-terminal·t3-letterpress / gemini t2-editorial-paper·t4-soft-bento.
**고르지 않은 것**: blueprint 전부, chalkboard 전부, notebook, poster, corkboard, constellation, papercut, bauhaus, popblock, swiss(brutalist 포함), terminal-crt, archive, textbook, archival-chronicle, sketch.

먼저 고른 것 몇 장과 안 고른 것 몇 장을 직접 열어 눈으로 비교한 뒤 시작한다 (`index.html` → 각 파일의 `?thumb&p=1`).

| 축 | 고른 것의 공통점 | 안 고른 것의 공통점 → **하지 말 것** |
|---|---|---|
| 배경 | 따뜻한 크림·베이지, 또는 순흑이 아닌 숯색·먹색 | 파랑·초록·보라·민트 배경, 코르크, 순백+원색 |
| 서체 | 깔끔한 고딕, 또는 명조 제목+고딕 본문. 모노는 숫자·라벨에만 | 손글씨체, 굵은 디스플레이체, 모노 위주 |
| 장식 | 거의 평면. 카드·가는 선·큰 숫자 | 모눈·점·노이즈·줄무늬·주사선, 스티커·테이프·포스트잇, 두꺼운 테두리 |
| 구조 | 큰 숫자나 한 줄 요지가 먼저 보이고 구조도 선이 차분하다 | 소품·질감이 화면을 채우고 칸이 촘촘하다 |
| 대비 | 선명하되 부드럽다 | 흰+검정+빨강처럼 날카롭거나 파랑 바탕 노랑처럼 자극적이다 |

주의: 어두운 쪽에서 고른 aurora·neon-grid·biolum에는 형광 광채와 점 격자가 있었다. 사용자의 글("형광 싫음, 점·줄무늬 싫음")이 우선이므로 **어두운 바탕 분위기와 레이아웃만 가져오고 광채(glow)·점 격자는 뺀다.**

## 2. 사용자 요구사항 (모두 필수)

1. 밝은 테마 2 + 어두운 테마 2.
2. **배경**: 밝은 것은 흰색이 아닌 옅은 베이지·크림(예: `#f1e9d8` 부근). 어두운 것은 순검정이 아닌 부드러운 숯색·먹색(예: `#1e1d1b`, `#1d2026` 부근). **파랑·초록 배경 금지.** 배경에 줄무늬·점·격자·노이즈·그라데이션 질감 금지 (단색 또는 아주 약한 단색 면 분할만).
3. **대비**: 본문 글자와 배경의 명도 대비는 **약 9~14:1**을 목표로 한다 (눈이 아프지 않을 만큼 부드럽게, 글자는 선명하게). 순백(`#fff`) 글자·순흑(`#000`) 배경·순흑 글자 금지. 밝은 글자는 `#e9e4d8` 부근, 어두운 글자는 `#26221c` 부근. 대비는 계산해서 NOTES.md에 적는다.
4. **서체**: 고딕·명조·모노만. **필기체·손글씨·캘리그래피 금지.** 글자는 선명하게 (얇은 굵기 300 이하 금지, 본문 weight 400~500, 강조 700).
5. **형광(neon) 스타일 금지.** 포인트색은 채도를 낮춘 한 가지(+ 필요하면 보조 한 가지). 
6. **글자 크기 (갤럭시 S23+ 가로 화면에서 80cm 거리에서 읽혀야 한다)**: 무대 1280×720 기준 **본문 32px 이상, 보조 설명·표 셀 26px 이상, 출처(`.srcnote`)·라벨 22px 이상**, 제목 52–64px, 핵심 숫자 90px 이상. 이보다 작은 글자 금지(예외 없음). 그래서 **글은 짧게** — 한 화면에 메시지 하나, 문장 하나는 20자 안팎~한 줄.
7. **형식 요소는 공간을 먹지 않는다**: 고정 제목 칸·머리띠·바닥띠를 두지 않는다. 장면 제목은 본문과 같은 흐름 안의 한 줄(높이 ≤ 70px)이고, 구간 라벨·진행 표시는 **28px 높이 이내의 작은 한 줄**이다. 불필요한 장식·빈 여백 금지. 바깥 여백은 **좌우 40px, 위 32px 이내**. 본문이 화면의 **80% 이상**을 차지해야 한다.
8. **깔끔한 가운데 창의적 포인트 1~2개**: 테마마다 기억에 남는 시그니처 요소를 한두 개만 (예: 강조 줄의 마커식 밑줄, 숫자 옆 눈금자, 단계 번호의 모양, 구조도 선의 끝 모양, 큰 숫자의 배치). 나머지는 조용하게.
9. 아래 **80px(y > 640)은 자막 자리 — 비운다.** 보이는 요소는 모두 y 32–640 안.
10. 한국어. 전문 용어는 영어 병기. 수치는 샘플이므로 `.srcnote`에 "샘플" 표시 (실제 논문·도구 이름은 써도 되고, 수치는 확신이 없으면 "샘플"로).

## 3. 테마 4개: 원형(archetype)

| | 분위기 | v1 참고 (구조·정서만, 장식은 빼고) |
|---|---|---|
| **t1 (밝음)** | 학술지·편집 디자인: 크림 바탕, 명조 제목 + 고딕 본문, 포인트색 하나, 큰 숫자 | claude journal·letterpress, gemini atelier-paper·editorial |
| **t2 (밝음)** | 정돈된 카드형: 연한 베이지~웜그레이, 고딕, 둥근 모서리 카드, 노선도(metro)식 흐름선 | claude metro, gemini soft-bento·editorial-paper |
| **t3 (어두움)** | 개발자 터미널·git log: 웜 숯색 바탕, 모노 라벨+고딕 본문, 프롬프트·diff 같은 요소 | claude gitlog·terminal, gemini obsidian-studio |
| **t4 (어두움)** | 옵시디언·잉크: 깊은 먹색(파랑 아님, 회색 기운) 바탕, 고딕, 은은한 유리 카드·가는 선, 광채 없음 | claude aurora, gemini obsidian-atlas·biolum |

원형 안에서 **너만의 해석**을 한다. 4개가 서로 다르게 보여야 한다 (밝기·서체 성격·도형 언어·강조 방식).

## 4. 덱 구성: 9장 (4개 테마 모두 같은 순서·같은 내용)

비교가 목적이므로 문구와 내용은 모든 테마에서 같게 하고 디자인만 다르게 푼다. 내용은 아래 고정:

| # | 유형 | 페이지 | 내용 |
|---|---|---|---|
| 1 | — | **제목** | 강의 시리즈 제목 슬라이드: "Peripato", 부제 "보고 듣고 묻는 개념 강의", 오늘의 강의 목록 4줄(논문 리뷰·논문 계보·원천 이론·기술 스택) |
| 2 | 논문 리뷰 | 한눈에 | DiT(Scalable Diffusion Models with Transformers, Peebles & Xie, ICCV 2023): 한 줄 요약 + 핵심 수치 3개(샘플) |
| 3 | 논문 리뷰 | 모델 구조도 | DiT 블록: 입력 패치 → 트랜스포머 블록 N개(adaLN-Zero 조건) → 출력, 텐서 shape 표기, 데이터 흐름선 |
| 4 | 논문 계보 | 시간축 계보 | 확산 모델: DDPM(2020) → DDIM·Score SDE → LDM(2022) → DiT(2023)… 연도·갈래·계승/대안선 |
| 5 | 논문 계보 | 비교표 | 논문 4편 × 기준 4개(백본·잠재공간·조건 주입·특징), DiT 행 강조 |
| 6 | 원천 이론 | 비유 → 그림 | KL 발산: 일상 비유 한쪽(예: 지도 두 장의 길 안내 차이) + 분포 두 곡선 도형 한쪽 |
| 7 | 원천 이론 | 수식 전개 | KL(P‖Q)=Σ P log(P/Q) 항별 색-말풍선 매칭 (KaTeX 사용, CDN: cdn.jsdelivr.net/npm/katex@0.16.9) |
| 8 | 기술 스택 | 구성 요소 | FastAPI: 요청 → Starlette 라우터 → Pydantic 검증 → 함수 → 응답, 계층 다이어그램 |
| 9 | 기술 스택 | 코드 예제 | 10~14줄 FastAPI 최소 코드(덩어리 강조) + 실행 결과(JSON) |

(주의: 9장 모두 위 순서. 장 수·순서를 바꾸지 않는다.)

## 5. 기술 규칙 — 공용 덱 셸 사용 (이미 만들어져 있다. 고치지 않는다)

공용 셸: `design/themes/v2/shell/deck.css`, `deck.js`. 셸이 해 주는 일: 왼쪽 슬라이드 요약(썸네일) 목록, 좌우 가장자리에 마우스를 가져가면 숨은 화살표, ← → / PageUp·Down / Space / Home·End / 스와이프, URL `#n`, 1280×720 무대를 창에 맞춰 축소.

파일: `design/themes/v2/<네 이름>/t1-<이름>.html` ~ `t4-<이름>.html` (영어 소문자 kebab) + `index.html`(4개 테마 첫 장 썸네일 비교판, 클릭하면 해당 덱 열림, 테마별 한 줄 설명) + `NOTES.md`.

각 테마 HTML 구조:
```html
<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>…</title>
<link rel="stylesheet" href="../shell/deck.css">
<style> :root{ /* 모든 색·서체·간격 토큰 */ --shell-bg:…; --shell-rail:…; --shell-accent:…; }
 .slide{ background:var(--bg); color:var(--tx); … } … </style></head>
<body><main id="deck">
  <section class="slide">…1280×720 무대…</section> ×9
</main><script src="../shell/deck.js"></script></body></html>
```
- 파일 하나에 `<style>`을 모두 넣는다(자기완결). 외부 CDN은 서체(Pretendard, Noto Serif KR, IBM Plex Mono 등 Google Fonts)와 KaTeX만.
- **색은 `:root` 변수로만** 쓴다. 슬라이드 안에 색 하드코딩 금지 (SVG 포함, `var(--…)`). 이미지는 인라인 SVG.
- 셸이 슬라이드를 **복제해서 썸네일**을 만든다. 따라서 (a) 선택자를 `#deck …`가 아니라 `.slide …`로 시작한다, (b) 서로 다른 슬라이드가 같은 `id`를 쓰지 않는다(SVG `marker`·`gradient` id는 `t1-`처럼 접두사로 유일하게), (c) **요소는 기본 상태에서 모두 보여야 한다.**
- **모션**: 활성 슬라이드에만 `.slide.active` 클래스가 붙는다. 등장 애니메이션은 `.slide.active .x{animation:…}` 형태로만 쓴다 (기본 상태는 완성된 모습 → 썸네일이 완성 모습). 슬라이드당 요소가 차례로 나타나는 1.5초 안팎의 짧은 모션. `prefers-reduced-motion`이면 끈다.
- 무대 밖 요소 금지. 가로 넘침·겹침·잘림 금지.

## 6. 마치기 전에 반드시

1. 4개 테마 × 9장 = 36장을 헤드리스 Chrome으로 스크린샷을 찍어 **직접 눈으로 본다**. 스크린샷은 저장소 밖 임시 폴더에. 덱 페이지는 `#n`으로 장을 지정:
   `google-chrome --headless=new --no-sandbox --hide-scrollbars --window-size=1280,720 --virtual-time-budget=5000 --screenshot=/tmp/x.png "file:///…/t1-….html#3"`
2. 점검 스크립트(임시)로 다음을 36장에 대해 검사: 보이는 글자 요소의 최소 font-size(≥22px, 본문은 ≥32px), 요소의 아래 끝 ≤ 640, 위 끝 ≥ 32, 가로 넘침, 본문 대비. 위반 0이 될 때까지 고친다.
3. 모바일 모사: 창 크기 851×393(갤럭시 S23+ 가로)로도 한두 장을 찍어 글자가 읽히는지 본다.
4. 안 고른 취향 점검: 모눈·점·줄무늬·필기체·파랑/초록 배경·형광이 하나도 없는지 확인.
5. **git 커밋·푸시 금지.** `NOTES.md`에 테마별 한 줄 평(강점·약점·추천), 대비비 표, 한 일 요약, 확인 못 한 것을 한국어로 적는다.

## 7. 하지 말 것

- `CLAUDE.md`, `SPEC.html`, `studio/`, `design/assets/`, 기존 `design/themes/<유형>/`, `design/themes/v2/shell/`, 다른 모델의 폴더 수정 금지.
- 사용자에게 질문하지 말고, 모르면 가장 합리적인 선택을 하고 NOTES.md에 적는다.
