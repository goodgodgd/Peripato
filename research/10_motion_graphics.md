# Peripato 심화 조사 10: 모션 그래픽으로 강의 시각화 끌어올리기

> **조사일**: 2026-12-15 (모든 URL 접근일)
> **요청**: 코드팩토리 채널의 기준 영상 [`cJxFvqTGPR0`](https://www.youtube.com/watch?v=cJxFvqTGPR0)과 같은 채널의 최근 영상처럼 모션 그래픽이 살아 있는 강의 화면을 만들려면 무엇을 해야 하는가.
> **조사 방법**:
> - R1 기준 영상 분석: `yt-dlp`(`.venv`, `--js-runtimes node`)로 메타·자막·480p 영상을 받고, `ffmpeg`로 프레임을 뽑아 확인했다. 전체는 5–30초 간격, 움직임 구간은 2–10fps로 봤다. 받은 파일은 스크래치 폴더에만 두었다.
> - R2 방법 조사: 유튜브 튜토리얼은 자막·메타로, 웹 글과 GitHub·arXiv는 직접 읽었다.
> - R3 스킬 조사: 공개 스킬·MCP 저장소의 `SKILL.md`·README를 직접 열어 읽었다. 내려받은 코드는 실행하지 않았다.
> - R4 시험: 스크래치 폴더에서 작은 시험 장면 하나로 카메라 이동, 경로 모핑, 시차 등장을 지금 플레이어 방식(애니메이션을 멈추고 `currentTime`을 오디오 시각으로 지정)으로 돌려 봤다.
> **표기**: **[확인]**은 프레임·자막·문서·코드에서 직접 본 것, **[추정]**은 추론이나 제안이다. 확인하지 못한 사실은 "확인 필요"로 적는다.
> **겹치지 않게 읽은 것**: `research/07_youtube_explainers.md`, `.claude/skills/concept-viz/`(특히 `references/tech.md` B절, SKILL.md 4.7·6절), `scene-author`, `theme-templates`, `SPEC.html` 5.4절. Manim·Motion Canvas·Remotion·GSAP·Lottie의 일반 비교는 tech.md B절에 있으므로 여기서는 **2025–2026에 새로 확인한 사실**만 적는다.

---

## 0. 결론 먼저

1. **기준 채널은 Peripato와 같은 방식으로 만든다.** 이 채널은 2026-04 영상([`LNvBxBYvt28`](https://www.youtube.com/watch?v=LNvBxBYvt28) 약 324–436초)에서 작업 방식을 설명했다. 자막(SRT)과 음성을 주고 AI에게 **HTML 장면**을 만들게 하고, 말하는 시각을 알기 때문에 그 시각에 맞춰 움직인다는 것이다 [확인]. 이번 분석 영상들에서 실제로 쓴 도구는 확인 필요다. 다만 화면 단서(웹폰트 UI, 같은 굵기·색의 외곽선과 연결선, 모션 블러와 탄성 효과 없음)가 이 설명과 맞는다 [추정].
   → 차이는 **도구가 아니라 움직임의 어휘와 시각 정밀도**다.
2. **기준 영상의 핵심 기법 8가지 중 7가지는 지금 규약(`data-in`/`data-hl`/`data-dim` + `data-play` 오디오 시계 + `mv-path`·`mv-draw`)으로 이미 만들 수 있다** [확인: 시험 장면]. 그런데 지금 장면에는 거의 쓰이지 않는다. 장면을 쓰는 스킬에 "언제 어떤 움직임을 쓰는가"라는 **처방(레시피)**이 없기 때문이다 [추정].
3. **빠진 것은 셋이다.**
   - (a) **카메라**: 한 그림 안에서 확대해 들어갔다가 나오는 움직임.
   - (b) **단어 시각**: 기준 영상은 대상의 이름이 나온 뒤 0.3–0.5초 안에 그 대상을 켠다. Peripato의 줄 안 큐(`cue_at`)는 아직 글자 위치 비율로 시각을 어림한다 (`server/peripato/package.py` 10–11행) [확인].
   - (c) **움직임 검사**: 끝난 그림만이 아니라 움직이는 도중도 본다.
4. **추천: 지금의 라이브 HTML + 오디오 시계 방식을 유지하고, 그 위에 "모션 처방 + 작은 플레이어 확장"을 3단계로 더한다** (4절).
   - 버린 것: Remotion·Manim으로 전면 이동, GSAP·anime.js 도입, View Transitions, After Effects·Keynote·Figma 같은 GUI 도구, AI 영상 생성, HyperFrames로 플레이어 교체. 이유는 4.3절.
5. **공개 스킬 중 통째로 들일 것은 없다.** 거의 모두 MP4 렌더가 목표이고 장면 안 `<script>`를 전제한다. 원칙 글은 HyperFrames, 3brown1blue, creating-explainer-videos 세 곳에서 내 말로 옮겨 쓸 만하다 (3절).

---

## 1. (R1) 기준 영상 분석

### 1.1 영상별 개요

| id | 주제 | 길이 | 모션 그래픽 / 화면 녹화 / 얼굴 | 스타일 |
|---|---|---|---|---|
| **cJxFvqTGPR0** (기준) | A2UI, 에이전트가 UI를 JSON으로 보냄 | 866 s | 약 88% / 약 10% / 오른쪽 아래 작은 얼굴 창만 [확인] | 거의 검은 배경, 밝은 회색 UI 목업, 어두운 코드 패널, **강조색은 민트 하나**. 한 화면에 패널 1–3개로 밀도가 매우 낮다 |
| **gP7l-Q3xW-g** | 개발의 기초 1화: 아키텍처 | 1501 s | 약 97% / 약 0% / 작은 얼굴 창만 [확인] | 밝은 크림 배경, 굵은 검은 외곽선의 평면 그림, 주황·청록 포인트. **빨강은 오류에만** 쓴다 |
| z-GwTV_qID8 (대체) | Claude Code Mods | 516 s | 약 100% [확인] | 검은 배경, 코랄 외곽선, 자막 속 핵심어 색칠 |
| 6vabSapGFqE (대체) | 효율적인 LLM 고르기 | 656 s | 약 45% / 약 55% [추정: 20초 간격 시트] | 연한 회녹색 배경, 흰 카드, 녹색 외곽선 |
| NSt7qhtXb_I · IYH3KfHpVuY · y7SgV6A7tDs · F0kYzwOhQyk | 새 모델 사용기 | 529–1005 s | 0% / 약 100% / 작은 얼굴 창 [확인: 30초 간격 시트로 끝까지] | 웹페이지·앱 화면 녹화. 설명용 그래픽은 없다 |

→ 이 채널의 모션 그래픽은 **개념 설명 편**에만 있다. 신제품 사용기는 화면 녹화다. 그래서 최근 5편 중 4편 대신 모션 그래픽이 있는 두 편(z-GwTV_qID8, 6vabSapGFqE)을 더 봤다.

### 1.2 말과의 동기화 (모든 기법에 공통) [확인]

- 대상이 등장하는 시각은 그 대상을 부르는 **명사구가 시작된 뒤 약 0.3–0.5초**다.
  - cJxFvqTGPR0 @193.5: 코드 토큰이 강조된다.
  - @443.1→443.5: 칩이 등장한다.
  - @445.0→445.5: 세 카드에 외곽선이 켜진다.
- 단위는 문장이 아니라 **문구**다. 코드 토큰이나 숫자는 **단어** 단위다.
- **장면 사이는 대부분 딱 끊는 컷**이다(6–20초 간격). 움직임은 장면 **안**에서 일어난다.
- 장면 안의 움직임은 대부분 0.2–0.6초로 짧다. 길게 움직이는 것은 데이터가 이동하는 경우(0.6–3초)뿐이다.

### 1.3 기법 목록

각 기법이 Peripato 지금 규약으로 되는지를 마지막 칸에 적었다. ✓는 지금 된다는 뜻이다. 영상의 그림·문장은 옮기지 않고 구조만 적는다.

| # | 기법 | 모양 (내 말로) | 왜 이해를 돕나 | 근거 (영상 @초) | 지금 규약으로 |
|---|---|---|---|---|---|
| A | **한 곳만 외곽선 강조** | 말하는 대상 하나에 강조색 외곽선이 0.25초 안에 켜지고 1–2초 머문다. 다음 대상으로 옮겨 간다 | 눈이 갈 곳이 늘 하나다. 그림을 다시 그리지 않으니 흐름이 안 끊긴다 | cJxF @19.5, @101.5–103, @142–143.5; gP7l @1142 | ✓ `data-hl` (지금 0.45초 전환) |
| B | **데이터가 선을 따라 이동** | 이벤트 이름 알약이 출발점에 0.6초 머문 뒤 0.6초 동안 감속하며 도착 노드로 간다. 도착하면 노드가 강조되고 결과가 나타난다. 반대 방향도 같다 | 누가 무엇을 누구에게 보내는지가 순서와 방향으로 보인다. 화살표만 있는 정지 그림보다 분명하다 | cJxF @64.4–66.0, @69.75–70.75, @268–269, @548.5–549, @799–805; z-Gw @95–101; 6vab @6–11 | ✓ `mv-path`(offset-path) + `data-play` |
| C | **말하는 순서대로 자라는 파이프라인** | 문구 하나에 노드 하나 또는 선 하나. 노드는 0.3초 이하, 선은 0.5초 동안 그려진다 | 귀로 들은 순서와 그림이 쌓이는 순서가 같다 | cJxF @268–288, @229–235.5; z-Gw @88–92; 6vab @0–5 | ✓ `data-in` + `path.dr` |
| D | **"원래라면" → "실제로는"** | 틀린 대안을 먼저 잠깐 보이고, 부정하는 말과 함께 20% 밝기로 흐린 뒤 그 자리에 맞는 것을 넣는다. 범위 밖의 것은 반투명 유령으로 띄웠다가 지운다 | 무엇이 아닌지를 먼저 보면 무엇인지가 분명해진다. 귀로도 "A가 아니라 B"로 완성된다 | cJxF @104–111, @280, @504–505.5; gP7l @109–113 | ✓ `data-dim` + `.swap` |
| E | **코드 토큰 ↔ 그림 요소 잇기** | 코드 한 줄에 띠가 깔리고, 그 줄이 만드는 화면 요소까지 선이 이어진다. 요소는 빈 외곽선이 되었다가 다시 채워진다. 토큰은 말하는 단어마다 칠해진다 | 코드 한 줄이 무엇을 만드는지가 바로 대응된다. "AI에게 지시할 만큼 아는 것"이라는 기술 스택 강의 목표에 딱 맞다 | cJxF @193.5–199.5, @543–547, @602.5–605.5; gP7l @879–890 | △ 장면 안 위치는 되지만 **단어 시각이 어림값**이다 |
| F | **줄 단위로 차오르는 출력과 성공 표시** | JSON이 0.5초에 한 줄씩 차는 동안 미리보기는 비어 있고 오류 바가 떠 있다. 닫는 괄호에서 성공 알약으로 바뀌고 결과 카드가 뜬다 | "끝까지 와야 읽힌다"는 제약을 시간으로 느끼게 한다 | cJxF @147–155.5 | ✓ `mv-in` + `--d` 계단 |
| G | **확대 → 변경 → 축소하며 파급** | 4층 그림에서 두 층만 0.6초 동안 확대한다(시작과 끝이 부드럽다). 정의가 바뀌는 순간 그 층이 빨개진다. 다시 축소하면 위층마다 "!" 배지와 빨간 화살표가 차례로 번진다 | 세부(무엇이 바뀌나)와 전체(어디까지 번지나)를 한 그림 안에서 오가므로 맥락을 잃지 않는다 | gP7l @589–599 (10fps), z-Gw @102 | △ `data-play` + `@keyframes`로는 된다 [확인: 시험]. **단계에 묶인 카메라 상태**는 없다 |
| H | **비유 ↔ 추상 아이콘 바꾸기** | 추상 도형들이 왼쪽부터 0.5초 간격으로 비유 그림으로 바뀌었다가 돌아오고, 한 칸만 남기고 흐려진다 | 비유와 실제 개념이 같은 자리에 겹쳐 연결이 자연스럽다 | gP7l @316.5–322 | ✓ `.swap` + `--d` |
| I | **유령 → 실체** | 구현 카드가 반투명 유령으로 먼저 꽂히고, 그래도 빌드가 통과한 뒤 실체로 채워진다. 공급자가 밀려 들어오고 통째로 바뀐다. 타입이 안 맞으면 빨갛게 끊긴다 | 의존성 역전·교체 가능성처럼 추상적인 원리를 끼우기와 빼기로 보여 준다 | gP7l @878–893, @904 | ✓ `data-in`/`data-out` + 클래스 |
| J | **하나가 여럿으로 퍼짐** | 칩 하나에서 세 칸으로 갈라지는 괄호선이 생기고, 세 카드가 동시에 강조된다 | "하나의 명세, 여러 구현"이 바로 보인다 | cJxF @440–447.5 | ✓ |
| K | **말하는 대로 쌓이는 장부** | 숫자를 말할 때마다 계산서에 줄이 붙는다. 바뀐 값은 녹색으로 칠해지며 바뀌고, 파생 값 칩이 생긴다 | 귀로 들은 숫자가 장부로 남아 계산을 따라갈 수 있다 | 6vab @265–273; cJxF @544–566 | △ 단어 시각 |
| L | **선형 → 원 구조 재배치** | 일렬 구조도가 가운데로 모여 동심원이 되고 커진다 | 같은 요소의 다른 관점(계층 vs 안팎)이 이어져 보인다 | gP7l @1128–1143 | ✗ 요소마다 자리 이동(FLIP)이 필요하다 |
| M | **카메라가 바닥선을 따라 이동, 빠지는 것은 떨어짐** | 긴 선반 위 상자들 사이로 화면이 미끄러진다. 화제에서 빠지는 물건은 아래로 떨어져 사라진다 | 큰 그림 안의 "지금 여기"를 유지한다 | gP7l @100–108, @136–152 | △ 카메라 |

### 1.4 만든 도구 추정

- 이 채널이 직접 밝힌 방식 [확인, `LNvBxBYvt28` 자막]:
  - Vrew(Whisper)로 자막을 만들고, 자막과 음성을 함께 주어 AI가 **웹 기반(HTML)** 애니메이션을 만들게 한다.
  - "어디서 무슨 말을 하는지 알기 때문에" 맞춰 움직인다.
  - 영상 파일로 뽑을 때는 Remotion 같은 도구를 쓴다고 말한다.
- 이번 영상들의 화면 단서 [확인]: 웹폰트로 그린 선명한 UI와 코드 서체, 창 점 3개 패널, CSS 그림자·둥근 모서리, 영상 전체에서 같은 굵기와 색의 선(디자인 토큰), 원 위의 곡선 글자(SVG textPath로 보임), 모션 블러·탄성·입자 없음.
- 이 단서들은 After Effects보다 HTML/SVG를 영상으로 렌더한 쪽에 가깝다 [추정]. 실제 렌더 도구(Remotion인지 화면 녹화인지 등)는 확인 필요다.

### 1.5 이 채널에서 배울 연출 규칙 [추정, 1.2–1.3에서 정리]

1. **한 번에 한 곳.** 강조는 늘 하나이고, 앞의 것은 꺼지거나 흐려진다.
2. **강조색 하나 + 오류색 하나.** 나머지는 중립색이다(cJxF 민트, gP7l 주황·청록 + 빨강은 오류에만).
3. **밀도를 낮춘다.** 패널 1–3개, 큰 여백. 움직임이 보이려면 정지한 것이 적어야 한다.
4. **이름이 들리면 0.3–0.5초 안에 켠다.** 미리 깔아 두지 않는다. 이미 concept-viz 3절 3항과 같은 원칙인데, 정밀도가 문장이 아니라 단어 수준이다.
5. **장면 전환은 컷, 움직임은 장면 안에서.** 화려한 장면 전환 효과는 없다. 대신 한 그림을 오래 두고 확대·축소, 강조 이동, 교체로 이야기를 끌고 간다.
6. **움직임은 짧게(0.2–0.6초), 이동만 길게.** 데이터가 가는 것, 파급이 번지는 것처럼 **움직임 자체가 뜻일 때만** 길게 움직인다.

---

## 2. (R2) 사람들이 알려 주는 제작 방법

### 2.1 튜토리얼과 글에서 본 갈래

| 갈래 | 대표 자료 | 요지 |
|---|---|---|
| After Effects 원칙 | Joshua Craigie, [10 Motion Design Principles](https://www.youtube.com/watch?v=Cz-GcIITNrs) (2025-06); Ben Marriott, [match cut](https://www.youtube.com/watch?v=ythBGTLjot8) (2022); Stephan Zammit, [5 AE Techniques](https://www.youtube.com/watch?v=daa5hKgo0Tw) (2026-04) | [확인, 자막] linear는 지루하니 그래프 에디터로 easing을 준다. match cut은 컷 앞뒤 대상·움직임을 맞추고 scale을 100→105 정도로만 준다. 반복 움직임은 화면보호기처럼 보이니 깬다. 복제 요소는 시차로 움직인다. 글자와 도형을 같은 리듬으로 움직인다. 부모 null을 카메라처럼 쓴다 |
| 슬라이드 모핑 | [Keynote Magic Move](https://support.apple.com/guide/keynote/add-transitions-tanff5ae749e/mac), [PowerPoint Morph 팁](https://support.microsoft.com/en-us/office/bc7f48ff-f152-4ee8-9081-d3121788024f) | [확인] 두 슬라이드에 같은 객체가 있으면 자동으로 이동·변형하고, 한쪽에만 있으면 페이드한다. PowerPoint는 `!!이름`으로 짝을 강제한다. **"같은 이름, 두 상태"**라는 생각이 핵심이다 |
| Figma 계열 | [Figma Motion](https://www.youtube.com/watch?v=wpGI6BmhbJU) (2026-06) | [확인, 메타] 디자인 파일 안의 타임라인. CSS·motion.dev 코드로 내보낸다 [확인, 검색 요약] |
| 3Blue1Brown 작업법 | [How I animate 3Blue1Brown](https://www.youtube.com/watch?v=rbu7Zu5X1zI) (2024-10), [3b1b/videos](https://github.com/3b1b/videos) | [확인] 장면을 한 줄씩 쌓고, 체크포인트로 되돌아가 한 블록만 다시 돈다. 영상 코드는 CC BY-NC-SA |
| **Claude Code + Remotion** | John Hartquist, [Vibe Code Technical Videos](https://www.youtube.com/watch?v=z7Bkf3Vc63U) (2025-12); [Remotion Agent Skills](https://www.remotion.dev/docs/ai/skills) | [확인, 자막] 대본 → TTS → 단어 시각 → "글자가 그 단어에 나오게 고쳐라". **Peripato와 같은 사후 정렬 구조**다 |
| **HTML → 영상 (에이전트용)** | [HeyGen HyperFrames](https://github.com/heygen-com/hyperframes) | [확인] "Write HTML. Render video. Built for agents." 멈춘 타임라인을 프레임마다 seek해 MP4로 렌더한다. 3절과 4.3절 참고 |
| 한국어 Claude 모션 그래픽 | 디자인하는AI, [Claude 고퀄리티 모션그래픽](https://www.youtube.com/watch?v=H7vcFRCs13w) (2026-11); Eric Park, [Opus 5.5 모션그래픽](https://www.youtube.com/watch?v=O0NR110DmLk) (2026-10); 오빠두엑셀 [제미나이 + 클로드](https://www.youtube.com/watch?v=KUcAEisnvic) (2026-11) | [확인, 자막] 아래 다섯 가지 (2.1.1) |
| Claude Motion·Design | [Claude Motion 도움말](https://support.claude.com/en/articles/17454997-get-started-with-claude-motion), Kevin Stratvert [영상](https://www.youtube.com/watch?v=ZE9URNHaP5M) (2026-08) | [확인] Team·Enterprise 베타. 코드 애니메이션을 MP4로 내보낸다. 내레이션 동기화는 SRT를 넣어서 한다 |
| ByteByteGo식 구조도 | Shiri Tech, [How ByteByteGo Creates…](https://www.youtube.com/watch?v=bOkPmhMzuzQ) (2025-09) | [확인, 자막] 대부분 AE로 만든다고 본다. 흐르는 선과 확대가 핵심이다 |
| 연구: 에이전트가 설명 영상을 만듦 | TheoremExplainAgent ([2502.19400](https://arxiv.org/abs/2502.19400)), Code2Video ([2510.01174](https://arxiv.org/abs/2510.01174)), LLM2Manim ([2604.05266](https://arxiv.org/abs/2604.05266)), OmniManim "See Before You Code" ([2605.15585](https://arxiv.org/abs/2605.15585)) | [확인, 초록] 대표 실패는 화면 밖으로 넘침, 요소 겹침, 지워지지 않은 잔여물, 크기 불일치다. 해법은 **코드를 쓰기 전에 키프레임 배치를 먼저 계획**하고 렌더 결과로 고치는 것이다. LLM2Manim은 기호 장부로 같은 기호를 끝까지 같게 쓴다 |

**2.1.1 디자인하는AI 영상의 다섯 가지 관찰** [확인, 한국어 자막]
1. 영상 생성 모델은 한글 글자를 뭉갠다. 코드 방식은 글자가 깨지지 않고 고치기 쉽다.
2. 레퍼런스 영상은 촘촘한 프레임으로 분석시킬수록 결과가 좋다.
3. 첫 결과의 약점은 "**카메라가 안 움직이고 장면을 잇는 공통 요소가 없어 슬라이드 넘기는 느낌**"이었고, 이 점을 피드백해 고쳤다. Peripato 지금 장면의 약점과 같은 말이다 [추정].
4. 배경음악 박자에 맞추니 리듬이 살았다. Peripato에서는 박자 대신 **음성 단어 시각**이 그 역할을 한다 [추정].
5. 다듬은 스타일은 스킬로 저장해 다시 쓴다.

### 2.2 튜토리얼들이 반복해서 가르치는 원칙

가장 구체적인 수치는 HyperFrames [`skills/hyperframes/references/motion.md`](https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes/references/motion.md)에 있다 [확인, Apache-2.0]. "Peripato 적용" 칸은 [추정] 제안이다.

| 원칙 | 내용 (출처) | Peripato 적용 |
|---|---|---|
| 역할별 easing | 등장은 꼬리가 긴 감속(expo-out 계열), 카메라·색 전환은 양쪽 부드럽게, 퇴장은 가속. linear는 회전·진행률만. **모든 요소가 같은 0.5초 페이드+상승이면 기계가 만든 티가 난다** (HyperFrames, Craigie) | 지금 `data-in`은 모두 `opacity .45s ease + 14px 상승` 한 가지다 (`player/app.css` 82–83행) [확인]. easing 토큰과 등장 종류 몇 개를 둔다 |
| 퇴장은 짧게 | 퇴장은 등장의 50–60% 길이로, 한 번에 떠난다 (HyperFrames) | `data-out`·`data-dim` 전환 0.35초는 이미 짧다. 유지 |
| 겹침과 시차 | 앞 요소가 30–50% 진행됐을 때 다음을 시작. 목록 40–80ms, 단어 60–120ms (HyperFrames). 균일 간격은 메트로놈 같다 (Emil Kowalski [choreograph](https://github.com/emilkowalski/skills)) | 시차 변수 `--i`와 기본 간격을 정한다 |
| 1/3 규칙 | 요소가 3개 이상이면 동시에 움직이는 것은 1/3 이하로 (LottieFiles [motion-design](https://github.com/LottieFiles/motion-design-skill)) | 점검표 항목 |
| 예고와 match cut | 움직이기 전에 살짝 당긴다. 컷 앞뒤 대상을 맞춘다 (Craigie, Marriott) | 장면 경계에서 같은 그림을 같은 좌표로 이어 쓴다 (concept-viz 3절 6항과 같음) |
| 카메라로 시선 이끌기 | 부모 그룹에만 확대·이동을 준다 (Zammit, HyperFrames). 카메라가 없으면 슬라이드 같다 (디자인하는AI). 재구도는 3초에 한 번보다 자주 하지 않는다 (PHANTOMTONYT [system-diagram-animation](https://github.com/PHANTOMTONYT/motion-design-skills)) | `.cam` 그룹 + 단계별 카메라 상태 (4.2 2단계) |
| 정지 시간 | 읽을 줄은 0.5초에 어절당 0.3초를 더해 멈춰 둔다. 결정적인 순간 앞에 0.3–0.75초 멈춤 (HyperFrames) | concept-viz 4.7 "끝난 그림 몇 초"를 이 공식으로 바꾼다 |
| 공회전 금지 | 숨쉬기·떠다니기 반복, 자리 잡은 뒤에도 움직이는 제목 금지 (HyperFrames, Zammit) | concept-viz 4.7 5항과 같음. 점검표에 명시 |
| 화살촉은 선 다음 | 연결선이 다 그려진 뒤 화살촉을 붙인다 (system-diagram-animation) | `path.dr`에 `marker-end`면 선이 그려지는 동안 끝에 화살촉이 먼저 보일 수 있다 [추정, 확인 필요] |
| 배치 먼저, 검사는 시각마다 | 넘침·겹침·잔여물이 LLM 애니메이션의 대표 실패다 (OmniManim). 의도를 단언(`appearsBy`, `staysInFrame` 등)으로 검사한다 (HyperFrames `.motion.json`) | `lesson.py check`는 단계의 끝 그림만 잰다. 움직이는 도중 표본 검사를 더한다 (4.2 3단계) |

### 2.3 방법별 비교 (Peripato 적합도)

판정 기준은 다섯 가지다. 실시간 HTML 패키지인가, 오디오 시계로 `seek(t)`가 결정적인가, 장면 단위로 고칠 수 있는가, 테마 토큰과 한글 글자 품질을 지키는가, Claude가 헤드리스로 쓸 수 있는가.

| 방법 | 장점 | 단점 | 라이선스·비용 | Peripato 적합 |
|---|---|---|---|---|
| **지금 방식 확장** (CSS 전환 + `@keyframes` + WAAPI seek, `offset-path`, CSS `d` 모핑) | 이미 플레이어에 있다. 장면에 스크립트가 없다. 결정적 [확인: 시험]. 테마 토큰과 KaTeX가 그대로 쓰인다 | 요소별 자리 이동(FLIP)과 다른 모양끼리의 모핑은 도구가 필요하다. CSS `d`는 Safari·iOS 미지원 [확인, MDN BCD. 사용 기기는 갤럭시와 PC라 영향 적음] | 웹 표준 | **상**: 기준 영상 기법 대부분이 이것으로 된다 |
| HyperFrames | 모델이 Peripato와 거의 같다(HTML + 멈춘 타임라인 seek). 에이전트 스킬, lint, 키프레임 스크린샷, 움직임 단언 검사 | 장면마다 GSAP 스크립트가 기본. 1920×1080 기본. v0.10.x로 빠르게 바뀌는 중. CLI가 사용 기록을 보낸다는 안내가 있다 [확인] | Apache-2.0, 렌더 무료 | **원칙과 검사 아이디어는 상**. **MP4 내보내기 경로는 중** [추정, 시험 안 함]. **플레이어 교체는 하**: Q&A, 퀴즈, 단계, 자막이 맞지 않는다 |
| GSAP (+MorphSVG·SplitText·Flip) | 가장 성숙한 타임라인. `tl.seek()`가 결정적. **2025-04-30부터 모든 플러그인 무료** ([Standard License](https://gsap.com/community/standard-license/)) [확인] | 장면에 스크립트가 들어가야 한다(또는 플레이어에 선언형 층). 되감기 함정(`visibility` tween 등) | 무료. 금지 조항은 Webflow 경쟁 노코드 도구뿐 | **중**: 지금 WAAPI로 대부분 되므로 보류. 다른 모양끼리의 모핑이 꼭 필요할 때 다시 본다 |
| anime.js v5 | `engine.update(time)`으로 외부 시계 구동 (2026-12-01 v5.0.0) [확인] | GSAP과 같은 규약 문제 | MIT | **중**: GSAP의 대안 |
| Remotion | 프레임 결정적, 공식 Claude Code 스킬 | React·TSX로 다시 써야 한다. 영상이다 | 개인·3인 이하·비영리 무료, 그 밖은 유료 ([pricing](https://www.remotion.dev/docs/license/pricing)) [확인]. 대학 연구실이 비영리에 해당하는지는 확인 필요 | **하**: 장면 단위 질문·테마를 잃는다 |
| Manim + LLM 에이전트 | 수식 변형·선형대수 표현력 | 렌더 시간, 한글 폰트, 영상이라 테마와 따로 논다. 실패 유형이 많다 | MIT (ManimCE) | **중** (수식 변형 장면만 미리 렌더한 영상으로. 기존 결론과 같음) |
| Motion Canvas | 짧은 코드 | 마지막 정식 릴리스 3.17.2 (2024-12), 이후 사실상 정체 [확인, GitHub·npm] | MIT | **하** |
| View Transitions API | 코드 몇 줄로 상태 A→B 모핑(웹판 Magic Move). Android Chrome·Samsung Internet 23+ 지원 [확인, caniuse] | 이벤트로 시작하는 벽시계 동작. 옛 화면은 정지 이미지. 오디오 시각으로 되감기·배속이 안 된다(`getAnimations()`로 잡을 수 있는지 확인 필요) | 웹 표준 | **하**: 장면 안에는 맞지 않는다 |
| After Effects / Keynote·PPT 모핑 / Figma·Jitter | 연출 자유도, 강좌가 많다 | 사람이 GUI로 만든다. 결과가 영상이다 | 유료 앱 | **하**: 원칙만 가져온다 |
| AI 영상 생성 (Seedance 등) | 플랫 일러스트 질감 | 한글이 뭉개진다 (디자인하는AI) [확인, 자막]. 수정·seek가 안 된다 | 유료 | **하** |
| Claude Motion | 한 번에 쓰기 쉽다 | Team·Enterprise 베타. 헤드리스 파이프라인 밖 | 요금제 | **하** (참고용) |

---

## 3. (R3) 모션 그래픽 스킬·MCP 조사

판정 기준은 다섯 가지다. 라이브 HTML(영상 아님), 오디오 시계 seek, 장면 안 `<script>` 없음, 한국어, 공개 저장소.

| # | 이름 · 출처 | 라이선스 · 규모 | 하는 일 | 판정 |
|---|---|---|---|---|
| 1 | **HyperFrames** [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (`skills/hyperframes`, `.claude/skills/motion-doctrine`) | Apache-2.0 · ★약 10만 · 2026-12-14 [확인] | HTML+GSAP를 멈춘 채 프레임마다 seek해 MP4로. 슬라이드쇼 모드, 움직임 단언 검사 | **참고만** (가장 유용). 처방·수치·검사 아이디어 |
| 2 | **3brown1blue** [AmitSubhash/3brown1blue](https://github.com/AmitSubhash/3brown1blue) | MIT · ★71 [확인] | Manim 스킬. 논문 해설 구조와 설명 설계 규칙 | **참고만**: 장면마다 "답하는 질문", 기호마다 존재 이유, 끝까지 남는 기준 그림, 밀도 점증 |
| 3 | **creating-explainer-videos** [wzwailr/creating-explainer-videos-skill](https://github.com/wzwailr/creating-explainer-videos-skill) | MIT · ★5 [확인] | 음성 시각에 묶인 cue 동기 HTML/SVG/GSAP → MP4 | **참고만** (구조가 가장 비슷하다): cue마다 focus/from/action/to/handoff, 메커니즘 덮임 검사, cue 최소 길이 2.2초 |
| 4 | **motion-design** [LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) | MIT · ★4.5k [확인] | easing·길이·안무 원칙 (UI 중심) | **참고만** (일부). "배경 ambient 층을 항상 둔다"는 규칙은 Peripato의 "꾸밈을 뺀다"와 충돌하므로 뺀다 |
| 5 | **choreograph** [emilkowalski/skills](https://github.com/emilkowalski/skills) | MIT [확인] | 여러 요소의 역할(주연·조연·장식·정지)과 순서·겹침 | **참고만** (일부) |
| 6 | **system-diagram-animation** [PHANTOMTONYT/motion-design-skills](https://github.com/PHANTOMTONYT/motion-design-skills) | MIT · ★34 [확인] | 구조도: 노드가 자라고 선이 그려지고 패킷이 지나감 | **참고만**: 화살촉은 선 다음, 활성색 하나 + 실패색 하나, 재구도 간격 |
| 7 | **showreel** [revfactory/showreel](https://github.com/revfactory/showreel) | MIT · ★80 [확인] | 한국어 모션그래픽 영상 | **참고만** (한글 타이포): 마스크로 글자를 드러낼 때 위아래 여백 .12–.18em이 없으면 받침이 잘린다 |
| 8 | stem-explainer-video (liangdabiao) | 라이선스 없음 [확인] | AI 그림 → AI 영상 → Remotion 자막 | 아이디어만 ("움직임 자체가 지식일 때만 비싼 움직임"). 글은 옮기지 않는다 |
| 9 | [greensock/gsap-skills](https://github.com/greensock/gsap-skills) (공식) | MIT [확인] | GSAP API 사용법 | 안 씀 (GSAP을 들이면 그때) |
| 10 | [remotion-dev/skills](https://github.com/remotion-dev/skills) (공식) | 저장소 라이선스 표기 없음, Remotion 자체는 조건부 무료 [확인] | React → MP4 | 안 씀 |
| 11 | [adithya-s-k/manim_skill](https://github.com/adithya-s-k/manim_skill), [abhiemj/manim-mcp-server](https://github.com/abhiemj/manim-mcp-server) | MIT [확인] | Manim 장면 작성 / 렌더 MCP | 안 씀 (수식 영상 장면을 할 때만 다시 봄) |
| 12 | [iart-ai/explainer-video-skills](https://github.com/iart-ai/explainer-video-skills) `diagram-animation` | MIT [확인] | 노드 → 선 → 라벨 공개 | 안 씀: 예시가 벽시계(`requestAnimationFrame`)를 쓰고 concept-viz와 겹친다 |
| 13 | nexu-io/html-video, bang-motion, motionmaxxing, explainroo | Apache/MIT [확인] | 홍보·브랜드 영상 MP4 | 안 씀: 미학이 홍보물이다 (예: 카운터·작은 머리 라벨 금지) |
| 14 | [excalidraw/excalidraw-mcp](https://github.com/excalidraw/excalidraw-mcp) | 확인 필요 | 손그림 구조도를 실시간으로 그림 | 안 씀 (초안 스케치용으로만 생각해 볼 수 있음) |
| 15 | Anthropic 공식 [`canvas-design`·`algorithmic-art`·`slack-gif-creator`](https://github.com/anthropics/skills) | [확인] | 정적 그림, p5.js, GIF | 안 씀: 움직임 스킬이 없다 |
| 16 | After Effects MCP, rive-mcp, Lottie Creator MCP, Blender MCP | MIT/프리웨어 [확인] | 데스크톱 도구 원격 조작, .riv·Lottie 생성 | 안 씀: seek가 안 되고 저작 비용이 크다 |

**공통 결론** [확인 + 추정]: 통째로 설치할 것은 없다. 공통 이유는 넷이다.
- MP4가 목표라 장면 단위 수정·질문·테마 전환을 잃는다.
- 장면 안 `<script>`가 필요하다.
- 벽시계·무한 반복·rAF를 쓴다.
- 미학이 홍보물이다.

위 1–3번의 원칙은 **내 말로 요약하고 출처를 달아** concept-viz에 넣는다. 원문을 통째로 복사하지 않는다. 저장소가 공개이고, 라이선스 표기가 없는 것도 있기 때문이다.

---

## 4. (R4) 판단과 추천

### 4.1 진단: 지금 무엇이 모자란가

| 기준 영상에 있는 것 | Peripato 지금 | 원인 |
|---|---|---|
| 강조 하나가 옮겨 다님, 나머지는 흐림 (A, D, N) | 규약(`data-hl`, `data-dim`)은 있다 | 스킬에 "한 번에 한 곳" 처방은 있지만 등장 방식이 한 가지라 단조롭다 |
| 데이터가 선을 따라 감 (B) | `mv-path` 있음 (2026-12-12) | 언제 쓰는지 처방이 없다. 예시가 NeRF 장면 하나뿐이다 |
| 확대 → 축소 (G, M) | 없음 | 카메라 개념이 없다. `data-play` + `@keyframes`로 흉내는 된다 [확인: 시험] |
| 이름이 들리는 순간 켜짐 (0.3–0.5초) | 줄 단위 큐는 정확하다. 줄 안 큐(`cue_at`)는 **글자 위치 비율** | 단어 시각이 없다 (SPEC 5.4 결정은 강제 정렬, 아직 구현 전) [확인] |
| 등장의 종류가 여럿 (그리기, 채우기, 유령→실체, 떨어짐) | 모든 `data-in`이 같은 0.45초 페이드+상승 | 플레이어 CSS 한 줄 (`app.css` 82–83행) |
| 한 그림을 오래 두고 이야기를 끌고 감 | 장면 30–90초, 그림이 장면마다 새로 | 처방 부족 (concept-viz 3절 6항 "같은 것은 옮긴다"가 있으나 구체적인 방법이 없다) |
| 움직이는 도중도 깔끔 | `check`는 끝 그림만 잰다 | 검사 범위 |

**핵심 판단** [추정]: 기준 채널과 Peripato의 차이는 엔진이 아니라 **움직임을 고르는 처방, 단어 시각, 카메라** 세 가지다. 그래서 새 도구를 들이기보다 지금 구조를 넓히는 것이 비용 대비 효과가 가장 크다.

### 4.2 추천: "모션 처방 + 오디오 시계 확장" 3단계

**1단계: 스킬만 바꿈 (플레이어 변경 없음).** 반나절–하루 [추정].
- `concept-viz`에 **"모션 처방"** 절을 더한다. 처방마다 언제 쓰는지, 단계와 시간, 마크업 예시를 적는다.
  - **처방 8개**: ① 강조 이동 ② 자라는 파이프라인 ③ 데이터 이동(`mv-path`, 머무름 0.6초 → 이동 0.6초 → 도착 강조) ④ "원래라면 → 실제로는" ⑤ 코드 토큰 ↔ 그림 잇기 ⑥ 차오르는 출력과 성공 표시 ⑦ 유령 → 실체 ⑧ 비유 ↔ 추상 바꾸기.
  - **카메라 처방**: `data-play` 단계의 `.cam` 그룹 `@keyframes`로 확대 → 변경 → 축소. 지금도 된다 [확인: 시험].
- 2.2절의 수치 원칙을 옮긴다: 역할별 easing, 시차 40–120ms, 1/3 규칙, 정지 시간 공식, 공회전 금지, 화살촉은 선 다음.
- 3절의 1–3번에서 빌린 설계 규칙을 내 말로 옮긴다: 장면마다 답하는 질문, 끝까지 남는 기준 그림, 밀도 점증, cue마다 focus·from·to.
- `theme-templates`: 처방 ②③⑤의 템플릿을 `src/`에 더하고 네 테마 덱에 넣는다(`check.sh`).
- `scene-author` 점검표에 넷을 더한다: 개념 장면마다 처방 하나 이상, 강조는 한 곳, 강조색 하나 + 오류색 하나, 모든 요소가 같은 등장 금지.
- 확인: 기존 강의 한 편(예: `atelier/2026.12.02_slam-decade` 03편)의 장면 2–3개를 처방대로 다시 써서 `shots --at`과 휴대폰에서 비교한다.

**2단계: 플레이어 작은 확장.** 하루–이틀, 플레이어 수십 줄 + 시험 [추정].
- **단계 노출**: `applyStep`에서 `slide.dataset.step = step` (tech.md 제안 P1). 미리보기 `STEP_JS`도 같이 고친다.
  - 이것으로 **단계별 카메라**가 CSS만으로 된다: `.slide[data-step="3"] .cam{transform:…}` + 0.6초 ease-in-out 전환. seek 때는 지금처럼 `.quick`으로 전환을 끈다.
  - `data-cam` 같은 새 속성보다 이 방식이 규약을 덜 늘린다.
- **등장 종류와 easing 토큰**: `base.css`/`app.css`에 몇 가지를 둔다.
  - 등장 클래스: `.e-pop`(작게 시작), `.e-draw`(선 그리기), `.e-fill`(유령 → 실체), `.e-drop`(떨어져 퇴장).
  - 토큰: `--ease-enter`(등장, expo-out 계열), `--ease-cam`(카메라, in-out).
  - 기본 등장은 지금 그대로 둔다.
- **단어 시각**: `cue_at`을 글자 비율에서 **실제 단어 시각**으로 바꾼다 (SPEC 5.4 결정 그대로).
  - 줄을 한 줄씩 합성하므로 정렬은 그 줄 하나만 돌면 된다.
  - faster-whisper는 단어 타임스탬프를 낼 수 있다 [추정]. 다만 Murmur STT 서비스가 그것을 내주는지는 확인 필요다 (`package.py` 주석은 "아직 안 준다").
  - 안 되면 WhisperX 정렬 모듈로 간다 (research/02).
  - 이것이 "이름이 들리는 순간 켜짐"의 바탕이다.

**3단계: 검사와 연속성.** 필요해질 때 [추정].
- **움직임 도중 검사**: `lesson.py check`에 `data-play` 단계의 표본 시각(예: 25·50·75%)에서 무대 밖 넘침과 겹침을 재는 항목을 더한다. 아이디어는 HyperFrames `.motion.json`, OmniManim에서 왔다.
- **같은 id, 두 상태 (웹판 Magic Move)**: 단계 k와 k+1에서 같은 `data-id` 요소의 자리를 플레이어가 재고(FLIP), `transform` 애니메이션을 WAAPI로 만들어 오디오 시계로 돌린다.
  - 장면에는 스크립트가 필요 없다.
  - 기준 영상의 L(선형 → 원 재배치)과 장면 경계의 match cut이 이것으로 된다.
  - 비용이 가장 크다. 1·2단계로 모자랄 때만 한다.
- **다른 모양끼리의 모핑**: 빌드할 때 flubber 같은 도구로 중간 경로를 계산해 CSS `d` 키프레임으로 낸다. Safari에서는 최종 그림만 보인다.
- (선택) **MP4 내보내기**: 강의를 유튜브나 오프라인 영상으로 낼 일이 생기면, 플레이어 `seek(t)`를 헤드리스 Chrome으로 프레임마다 찍는다. HyperFrames의 사용자 정의 frame adapter를 쓰는 것도 방법이다. 시험하지 않았다.

### 4.3 버린 안과 이유

| 안 | 버린 이유 |
|---|---|
| Remotion으로 이동 | 장면을 TSX로 다시 써야 한다. 결과가 영상이라 장면 단위 질문·수정·테마 전환·오프라인 HTML을 잃는다. 연구실 라이선스 해당 여부도 확인 필요다. 기준 채널도 Remotion은 마지막 영상 출력에만 쓴다고 했다 |
| Manim 전면 사용 | 같은 이유(영상)에 렌더 시간, 한글 폰트 문제가 더해진다. 수식 변형 장면에 한정해 쓰는 기존 결론(concept-viz 6절)을 유지한다 |
| GSAP / anime.js 도입 | "장면에 스크립트 없음" 규약을 바꿔야 한다. 기준 영상의 움직임은 지금 WAAPI seek로 된다 [확인: 시험]. GSAP이 무료가 되었다는 것은 바뀐 사실이지만 지금 필요하지 않다. 다른 모양끼리의 런타임 모핑이 꼭 필요해지면 다시 본다 |
| View Transitions API | 벽시계로 돌아 오디오 시각의 되감기·배속을 재현할 수 없다 |
| HyperFrames로 플레이어 교체 | Q&A, 퀴즈, 단계 모델, 자막, 공유가 맞지 않는다. 원칙·검사 아이디어와 (나중의) MP4 경로만 빌린다 |
| AE·Keynote·Figma 같은 GUI 도구 | 헤드리스 Claude가 쓸 수 없다. 사람 시간이 든다 |
| AI 영상 생성 | 한글이 뭉개진다. seek와 수정이 안 된다 |
| 장면 사이 화려한 전환 효과 | 기준 영상도 컷을 쓴다. 효과는 장면 안 움직임에서 나온다 |

### 4.4 비용과 위험

- **비용**
  - 1단계는 스킬 문서와 템플릿 작업이라 반나절–하루다.
  - 2단계는 플레이어 수십 줄, 미리보기, unittest, 휴대폰·PC 스크린샷 확인을 합쳐 하루–이틀이다.
  - 단어 정렬은 Murmur STT가 단어 시각을 내주는지에 따라 반나절–이틀이다(확인 필요).
  - 장면 한 개를 쓰는 데 드는 생성 토큰과 시간은 늘어난다. 처방과 템플릿이 그만큼을 줄여 준다 [추정].
- **위험**
  - ① **움직임 과잉.** 꾸밈이 늘면 Mayer의 일관성 원칙과 디자인 취향("창의적 포인트 1–2개")에 어긋난다. 대책은 "움직임 하나 = 개념 하나", 강조 한 곳, 공회전 금지를 점검표로 묶는 것이다.
  - ② **귀로만 들을 때의 완성도.** 움직임은 화면 쪽 보너스일 뿐이다. 대사가 움직임에 기대면 안 된다("보시다시피" 금지는 그대로).
  - ③ **기기 차이.** CSS `d`는 iOS 미지원이다. 사용 기기는 갤럭시와 PC다. 저사양 휴대폰에서 큰 SVG 확대는 성능 확인이 필요하다.
  - ④ **단어 정렬 정확도.** 한국어 단어 시각의 오차가 0.3초를 넘으면 "말하는 순간 켜짐"이 어긋난다. 그때는 줄 시작 큐로 돌아가면 된다.
  - ⑤ **라이선스.** 참고한 스킬 글은 요약과 출처만 남긴다.

### 4.5 다음 구현 단계 (사용자가 고른 뒤)

1. concept-viz에 "모션 처방" 절을 쓴다. 처방 8개 + 카메라, 2.2절 수치, 3절 설계 규칙. scene-author 점검표에도 더한다.
2. theme-templates에 처방 ②③⑤ 템플릿을 네 테마로 더하고 `check.sh` CLEAN을 받는다.
3. 기존 강의 한 편에서 장면 2–3개를 처방대로 다시 쓰고, 휴대폰과 PC에서 전후를 비교해 사용자에게 보인다.
4. 플레이어에 단계 노출(`data-step`), 등장 종류, easing 토큰을 넣는다. 테스트와 미리보기도 함께 고친다.
5. Murmur STT 단어 시각을 확인하고 `cue_at`을 실제 단어 시각으로 바꾼다(SPEC 5.4).
6. (필요하면) `check`에 움직임 도중 검사를 넣고, `data-id` FLIP을 넣는다.

---

## 5. 시험 기록 (스크래치, 저장소 밖)

- 시험 장면 하나에 셋을 넣었다.
  - `.cam` 그룹의 확대·이동 `@keyframes` (6초, in-out).
  - CSS `d` 경로 모핑 (사각형 → 삼각형, expo-out).
  - 시차 등장 3개 (`--i`×90ms).
- 플레이어의 `runMotion`처럼 모든 애니메이션을 `pause()`하고 `currentTime`을 지정했다. Chrome 헤드리스로 0–6.5초의 8개 시각을 찍었다.
- 결과 [확인]
  - 세 움직임 모두 의도한 중간 모습이 나왔다.
  - 앞으로 갔다가 같은 시각(2.1초)을 다시 찍은 그림이 바이트까지 같았다(`cmp`). 결정적이다.
  - SVG 확대에서 한글 글자가 선명하다(벡터).
- 파일: `/tmp/claude-1000/-home-ian-work-Peripato/772ef874-d76d-42b3-b023-a487068ac5cd/scratchpad/proto/` (`proto.html`, `sheet.png`). 기준 영상 프레임은 같은 스크래치의 `yt/`에 있다. 둘 다 저장소에는 넣지 않았다.

## 6. 확인하지 못한 것

- 기준 영상들의 실제 렌더 도구 (HTML 장면이라는 것은 채널 설명으로 확인. Remotion인지 녹화인지는 확인 필요).
- Murmur STT(8701)가 단어 타임스탬프를 내주는지.
- View Transitions 애니메이션을 `getAnimations()`로 seek할 수 있는지.
- `path.dr` + `marker-end`에서 화살촉이 먼저 보이는지 (플레이어 화면에서 직접 확인 필요).
- Remotion 라이선스에서 대학 연구실이 "비영리"에 해당하는지.
- 웨일의 Chromium 버전 (`whale://version`).

## 부록: 출처 (접근일 2026-12-15)

- 기준 채널 영상: [cJxFvqTGPR0](https://www.youtube.com/watch?v=cJxFvqTGPR0), [gP7l-Q3xW-g](https://www.youtube.com/watch?v=gP7l-Q3xW-g), [z-GwTV_qID8](https://www.youtube.com/watch?v=z-GwTV_qID8), [6vabSapGFqE](https://www.youtube.com/watch?v=6vabSapGFqE), [NSt7qhtXb_I](https://www.youtube.com/watch?v=NSt7qhtXb_I), [IYH3KfHpVuY](https://www.youtube.com/watch?v=IYH3KfHpVuY), [y7SgV6A7tDs](https://www.youtube.com/watch?v=y7SgV6A7tDs), [F0kYzwOhQyk](https://www.youtube.com/watch?v=F0kYzwOhQyk), 작업 방식 설명 [LNvBxBYvt28](https://www.youtube.com/watch?v=LNvBxBYvt28)
- 튜토리얼·글: 2.1절 표의 링크
- 기술 사실
  - GSAP: [Standard License](https://gsap.com/community/standard-license/), [timeline.seek](https://gsap.com/docs/v3/GSAP/Timeline/seek())
  - Remotion: [LICENSE](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md), [pricing](https://www.remotion.dev/docs/license/pricing)
  - View Transitions: [caniuse](https://caniuse.com/view-transitions), [Chrome 2025](https://developer.chrome.com/blog/view-transitions-in-2025)
  - CSS `d`: MDN 브라우저 호환 데이터
  - anime.js v5 릴리스 노트, Motion Canvas GitHub·npm, flubber GitHub
- 스킬: 3절 표의 링크
- 연구: arXiv 2502.19400, 2510.01174, 2507.14306, 2601.13453, 2604.05266, 2605.15585
