# Peripato 강의 영상 제작 방법론 종합 조사 보고서

> **조사 기준**: [CLAUDE.md](file:///home/ian/work/Peripato/CLAUDE.md) 및 [SPEC.html](file:///home/ian/work/Peripato/SPEC.html)의 설계 원칙 + 유튜브(YouTube) 실전 튜토리얼·오픈소스 파이프라인 사례 종합

---

## 1. Peripato 요구사항 핵심 요약

[CLAUDE.md](file:///home/ian/work/Peripato/CLAUDE.md)에 정의된 Peripato의 목표는 일반 유튜브 영상 편집과 결이 다릅니다. 아래 5가지 조건을 만족하는 기술과 지시 전략이 필요합니다.

1. **개념 우선(비유 → 그림 → 수식)**: 코드 구현이 아니라 논문/분야(LLM, RL, SLAM 등)의 직관적 이해가 목적.
2. **오디오 단독 성립**: 지하철(시청)뿐 아니라 운전·도보(청취) 중에도 "이 그림에서 보듯이" 없이 음성만으로 이해 가능해야 함.
3. **장면(Scene) 단위 모듈화**: 30–90초 단위의 독립 장면(`대본 + 시각화 + 타이밍 큐 + 출처`)으로 구성해 부분 재생성·실시간 Q&A가 가능해야 함.
4. **한국어 + 영어 원어 + 수식(KaTeX)**: 발음 사전(SLAM → 슬램, PPO → 피피오)과 수식의 구어체 풀이 필수.
5. **Linux 서버 + Tailscale 1인 스튜디오**: 무거운 생성·TTS·렌더링은 서버에서 비동기로 처리.

---

## 2. 어떤 기술들이 들어가는가? (유튜브 실전 사례 기반)

유튜브에서 **Claude Code** 등 코딩 에이전트로 강의·설명 영상을 자동 생성하는 파이프라인은 크게 **① 시각화 엔진, ② TTS 및 오디오-화면 동기화, ③ 자동 시각 검수(QA)**의 3개 축으로 수렴합니다.

```mermaid
flowchart LR
    A["입력 (논문 PDF / arXiv / 주제)"] --> B["1. 스토리보드 & 대본 생성 (LLM)"]
    B --> C["2. TTS 음성 합성 + 발음 사전"]
    C --> D["3. 타임스탬프 추출 (Whisper / TTS 메타)"]
    D --> E["4. 장면 시각화 코드 생성 (HTML+GSAP / Remotion / Manim)"]
    E --> F["5. 자동 시각 검수 (Playwright 스크린샷)"]
    F -->|"겹침·깨짐 발견 시"| E
    F -->|"통과"| G["6. 강의 패키지 / MP4 출력"]
```

### 2.1 모션 그래픽·시각화 엔진 3대 패러다임 비교

| 엔진 | 작동 방식 | 유튜브 실전 트렌드 및 강점 | Peripato 적합성 및 한계 |
| :--- | :--- | :--- | :--- |
| **HTML + SVG + GSAP + KaTeX/D3** | 웹 표준 HTML/SVG로 장면을 짜고 GSAP 타임라인으로 애니메이션 제어 | Claude로 애프터이펙트 없이 60fps 모션 그래픽 생성. `greensock/gsap-skills` 등 에이전트 스킬 활용 확산 | **최적 ([SPEC.html](file:///home/ian/work/Peripato/SPEC.html) 추천안)**. PWA/모바일 웹 플레이어에서 즉시 재생·배속·Q&A 연동 가능. 렌더링 대기 시간 거의 없음 |
| **Remotion** (React 기반) | React 컴포넌트(`<Sequence>`, `interpolate`, `spring`)로 영상을 코딩해 MP4 렌더링 | 현재 유튜브에서 **"Claude Code + Remotion"** 조합이 가장 활발 (`npx skills add remotion-dev/skills`). `@remotion/captions`로 자막/강조 싱크가 강력 | **높음 (MP4 출력 시)**. 단, Node/Chromium 렌더링 비용과 시간이 크고, 실시간 인터랙티브 Q&A보다는 완성형 영상 파일 제작에 적합 |
| **Manim + `manim-voiceover`** | Python 기반 수학/알고리즘 애니메이션 (3Blue1Brown 엔진) | `Claude Code + Manim` 튜토리얼 및 오픈소스 파이프라인(`ludium_video` 등) 다수. 수식 변형·벡터·3D 기하 설명력 압도적 | **보조 클립용 추천**. LaTeX 설치 필요, 렌더링 느림. 일반 슬라이드는 HTML로 만들고 수식/기하 핵심 장면만 Manim 클립으로 삽입하는 하이브리드 방식이 이상적 |
| **Slidev / Reveal.js / Marp** | 마크다운 기반 프레젠테이션 프레임워크 | Claude로 빠르게 강의 슬라이드 초안 생성 가능 (Slidev는 MCP 지원) | 정적 슬라이드에 가까워 모션 그래픽 표현력이 제한적 |

### 2.2 음성 합성(TTS) 및 오디오-화면 동기화 (Audio-First 패턴)

유튜브의 성공적인 자동화 파이프라인은 모두 **"화면을 먼저 만들고 음성을 맞추는 것"이 아니라 "음성을 먼저 생성하고 타임스탬프에 화면을 맞추는(Audio-First)"** 방식을 택합니다.

- **무료/오픈소스 TTS (Phase 0 즉시 도입 가능)**:
  - **`edge-tts`**: Microsoft Edge Read Aloud 기반 Python 라이브러리. **완전 무료·무제한·API 키 불필요**. 한국어 신경망 음성(`ko-KR-SunHiNeural`, `ko-KR-InJoonNeural`, `ko-KR-HyunsuNeural`) 품질이 매우 자연스럽고 속도·피치 조절 및 문장/단어 경계 메타데이터 추출까지 지원.
  - **`Kokoro-82M` (`kokoro-onnx`)**: 8,200만 파라미터 초경량 오픈소스(Apache-2.0). GPU 없이 일반 CPU에서도 빠르게 구동되는 로컬 TTS. (오프라인/프라이버시 중시 시 대안)
- **유료 고품질 TTS (품질 고도화 단계)**:
  - **Azure Speech / ElevenLabs**: SSML(발음 기호·강세·휴지 정밀 제어)과 단어 단위 타임스탬프 안정성이 뛰어남.
- **오디오-화면 동기화 기술**:
  - **Whisper 기반 강제 정렬 (`faster-whisper` / `@remotion/install-whisper-cpp`)**: 생성된 `.mp3`를 입력해 단어·문장별 정확한 시작/종료 초(`captions.json`)를 뽑아낸 뒤, GSAP 타임라인이나 Remotion 프레임에 바인딩.
  - **Manim 사용 시**: `manim-voiceover` 플러그인이 TTS 길이에 맞춰 애니메이션 재생 시간(`run_time`)을 자동 조절.

### 2.3 자동 시각 검수 (Visual QA)

AI가 코드로 그린 모션 그래픽의 고질병은 **텍스트 겹침, 화면 밖 잘림, 수식 렌더링 깨짐**입니다.
- **해결책**: **Playwright MCP** (`@playwright/mcp`)를 Claude Code에 연결해 헤드리스 브라우저로 장면을 열고, 애니메이션의 주요 타임스탬프(예: 25%, 50%, 90% 시점)를 스크린샷으로 캡처해 Claude가 직접 눈으로 보고 수정하게 만듭니다.

---

## 3. 미리 설치해야 할 것들 (현재 서버 점검 결과 반영)

현재 작업 중인 Linux 서버(`/home/ian/work/Peripato`)의 설치 상태를 직접 확인한 결과입니다.

### 현재 서버 설치 현황

| 구분 | 도구 | 상태 | 비고 |
| :--- | :--- | :--- | :--- |
| **기본 런타임** | `python3`, `node`, `npm`, `npx` | ✅ 설치됨 | 바로 사용 가능 |
| **에이전트/네트워크** | `claude` (Claude Code), `tailscale` | ✅ 설치됨 | 서버 본체 구성 준비 완료 |
| **미디어/음성** | `ffmpeg`, `edge-tts` | ❌ 미설치 | **Phase 0 필수 설치** |
| **시각 검수** | `playwright` (Chromium 포함) | ❌ 미설치 | **Phase 0 강력 권장** |
| **수식/영상 확장** | `manim`, `latex`/`pdflatex` | ❌ 미설치 | Manim 클립 도입 시 선택 설치 |
| **무료 보조 AI** | `gemini` (Gemini CLI) | ❌ 미설치 | 무료 보조 에이전트 활용 시 선택 |

### 단계별 설치 체크리스트

#### 1단계: Phase 0 필수 설치 (HTML + GSAP + 무료 TTS 노선)
```bash
# 1. 미디어 처리 (오디오 병합·길이 측정·추후 MP4 변환)
sudo apt update && sudo apt install -y ffmpeg

# 2. 무료 한국어 TTS 및 타임스탬프 추출(Whisper)
pip install edge-tts faster-whisper

# 3. 자동 시각 검수용 Playwright + Claude Code MCP 등록
npx playwright install chromium
claude mcp add playwright -- npx @playwright/mcp@latest
```

#### 2단계: Remotion을 메인 또는 보조 렌더러로 쓰고 싶을 때 (선택)
```bash
# Remotion 프로젝트 스캐폴딩 + 공식 에이전트 스킬 주입
npx create-video@latest --yes --blank remotion-studio
cd remotion-studio
npx skills add remotion-dev/skills
```

#### 3단계: Manim으로 3Blue1Brown급 수학/SLAM 애니메이션을 넣을 때 (선택)
```bash
# LaTeX 및 시스템 의존성 (용량이 크므로 필요 시 설치)
sudo apt install -y libcairo2-dev libpango1.0-dev texlive-latex-base texlive-latex-extra
pip install manim manim-voiceover
```

---

## 4. 클로드 외에 강의 영상 생성에 적합한 무료 AI 툴

Peripato처럼 **"내 서버에서 자동화할 수 있는 도구"**와 **"웹에서 바로 써볼 수 있는 비교·보조 도구"**로 나누어 정리했습니다.

### A. 코드·서버 파이프라인에 연동 가능한 무료 AI (Claude 보조용)

| 도구 | 무료 조건 | 강점 | Peripato 활용 포인트 |
| :--- | :--- | :--- | :--- |
| **Gemini CLI** (`@google/gemini-cli`) | 개인 Google 계정 로그인 시 넉넉한 무료 일일 할당량 제공 | 긴 컨텍스트 윈도우(논문 PDF 다수 입력에 강함), MCP·스킬 지원, 유튜브에 `Gemini CLI + Remotion` 튜토리얼 다수 | 논문 묶음 1차 요약·개념 지도·초안 대본 작성에 사용해 **Claude 토큰 비용 절감** |
| **Ollama + 로컬 오픈소스 LLM** | 100% 무료 (로컬 자원) | 오프라인·무제한 실행 | 발음 사전 치환, JSON 스키마 정리, 단순 메타데이터 추출 등 경량 후처리 |

### B. 웹 기반 원클릭 무료 AI 툴 (빠른 훑기·비교용)

| 도구 | 무료 범위 | 장점 | Peripato 대비 한계 |
| :--- | :--- | :--- | :--- |
| **Google NotebookLM** (Video / Audio Overview) | 구글 계정 무료 (일일/생성 한도 존재) | 논문 PDF 업로드 후 클릭 몇 번으로 **슬라이드+음성 설명 영상(Video Overview)**과 2인 팟캐스트 자동 생성 | 대본 줄 단위 수정 불가, 정밀한 LaTeX 수식/아키텍처 도식화 약함, 생성에 20~30분 소요, 장면별 Q&A 불가. **"새 논문 5분 맛보기용"**으로 병행 추천 |
| **Canva for Education** | **교수/교육자 인증 시 Pro 기능 무료** | Magic Design으로 깔끔한 슬라이드 자동 생성 + 브라우저 내장 TTS/녹음 | 자동화 API 파이프라인 구축 불가, 수동 편집 중심 |
| **Microsoft Clipchamp / CapCut** | 무료 티어 제공 (기본 내보내기/자동 자막) | 무료 AI 음성 합성 및 한국어 자동 자막 생성 우수 | GUI 기반 편집기라 서버 자동화 불가 |
| **InVideo AI / HeyGen / Fliki** | 소량의 무료 체험 크레딧 | 프롬프트만으로 스톡 영상·아바타 강의 생성 | 무료 버전은 **워터마크·짧은 길이 제한**이 강해 10~20분 논문 강의에는 부적합 |

> [!TIP]
> **현실적인 무료 조합 전략**: 긴 논문 PDF 여러 편을 빠르게 훑을 때는 **NotebookLM**을 쓰고, 출퇴근길에 깊이 이해하고 질문까지 할 핵심 강의는 **Peripato (Claude Code + 보조 Gemini CLI + 무료 `edge-tts` + HTML/GSAP)**로 생성하는 투트랙 전략이 비용 대비 효율이 가장 높습니다.

---

## 5. 어떤 식으로 지시해야 하는가? (프롬프팅 & 워크플로우 전략)

유튜브의 Remotion·Manim·GSAP 실전 강좌들이 공통으로 경고하는 실패 패턴은 **"한 번의 모호한 프롬프트로 전체 영상을 만들라고 시키는 것"**입니다. 이 경우 밋밋한 텍스트 나열(이른바 *Slideshow Slop*)과 화면 깨짐이 발생합니다.

### 핵심 지시 원칙 6가지

1. **규칙과 스킬을 먼저 심어두기 (`studio/CLAUDE.md` & Skills)**
   - 매번 프롬프트에 길게 쓰지 말고 `studio/CLAUDE.md`에 고정 규칙(비유→그림→수식 순서, 오디오 단독 이해 원칙, 한국어+영어 원어 병기, 발음 사전, 출처 메타데이터)을 작성합니다.
   - Remotion(`remotion-dev/skills`)이나 GSAP(`greensock/gsap-skills`) 스킬을 설치해 API 환각을 차단합니다.
2. **4단계 분할 지시 (한 번에 다 시키지 않기)**
   - **Step 1 (설계)**: "논문을 읽고 10~15분 분량의 장면 목록(스토리보드 JSON)만 먼저 짜줘. 각 장면의 핵심 질문, 비유, 시각 다이어그램 유형, 원문 페이지 출처를 포함해."
   - **Step 2 (대본 검수)**: "스토리보드가 확정됐으니 장면 1~N의 한국어 해설 대본을 써줘. 화면을 못 보는 운전자가 들어도 100% 이해되게 쓰고, TTS용 발음 사전 규칙을 적용해."
   - **Step 3 (Audio-First)**: "`edge-tts`로 각 장면 오디오를 생성하고 `faster-whisper`로 문장별 타임스탬프 JSON을 뽑아줘."
   - **Step 4 (시각화 + 자동 검수)**: "타임스탬프 JSON에 맞춰 장면별 HTML/SVG/GSAP 코드를 작성해. 한 장면씩 만들고 Playwright로 25%·50%·90% 시점을 스크린샷 찍어 겹침이 없는지 확인한 뒤 다음 장면으로 넘어가."
3. **추상적 형용사 대신 수치와 시간(Chronometric)으로 지시**
   - ❌ *"인트로를 좀 더 세련되고 빠르게 만들어줘."*
   - ✅ *"제목은 0.6초(18프레임) 안에 바운스 없이 정착시키고, 2.5초에 왼쪽 입력 노드에서 오른쪽 어텐션 블록으로 화살표가 0.8초 동안 그려지게 해줘."*
4. **"Slideshow Slop" 방지 제약 조건 명시**
   - *"한 장면에 불릿 포인트 3줄 이상 금지. 텍스트 대신 박스·화살표·그래프·상태 변화 애니메이션으로 표현해. 수식은 KaTeX로 띄우되, 한 번에 전체 수식을 보여주지 말고 해설에 맞춰 항(term)별로 하이라이트해."*
5. **Props/데이터 분리 지시**
   - *"장면 레이아웃 템플릿(비교형, 흐름도형, 수식 분해형, 계보 타임라인형)과 실제 콘텐츠 데이터(JSON)를 분리해서, 나중에 텍스트나 색상을 바꿀 때 코드 전체를 다시 짜지 않게 해줘."*
6. **장면 단위 부분 수정 지시**
   - 완성 후 마음에 안 드는 부분이 있으면 전체를 다시 만들지 말고 **"Scene 3의 15초~25초 구간에서 KL 페널티 직관 비유가 약해. 고무줄이 원점에서 너무 멀어지지 않게 당기는 SVG 애니메이션으로 바꾸고 대본과 오디오만 재생성해줘"**처럼 핀포인트로 지시합니다.

### 바로 쓸 수 있는 실전 지시문 예시 (Phase 0 테스트용)

```text
[작업 목표]
첨부한 논문(또는 arXiv 링크)을 바탕으로 출퇴근길 12분 분량의 개념 강의를 만들어줘.

[규칙]
1. studio/CLAUDE.md의 원칙(비유→그림→수식, 오디오 단독 이해 가능, 출처 메타데이터 필수)을 지켜.
2. 바로 코딩하지 말고, 먼저 8~10개 장면으로 구성된 storyboard.json만 작성해서 나에게 보여줘.
3. 각 장면은 60~90초 분량이며, 시각화 유형은 [흐름도 / 비교표 / 수식 하이라이트 / 그래프 변화] 중 하나를 지정해.
4. 내가 스토리보드를 승인하면, 그때 대본 작성 → edge-tts 생성 → 타임스탬프 추출 → HTML+SVG+GSAP 구현 → Playwright 스크린샷 검수 순서로 진행해.
```

---

## 6. 유튜브에서 직접 찾아볼 만한 추천 검색어 & 주요 레퍼런스

실제 화면과 코드 워크플로우를 눈으로 확인하고 싶을 때 유튜브에서 아래 키워드/영상들을 참고하면 도움이 됩니다.

- **Claude Code + Remotion / 모션 그래픽**:
  - *"Claude Code + Remotion = FREE Motion Graphics Tutorial"* (TechNuggets / Pouya Eti)
  - *"How to Use Remotion With Claude Code to Edit Videos Automatically"* (A.I. World)
  - 한국어 검색어: `클로드 코드 리모션`, `코딩 없이 말로만 만드는 모션그래픽 공장`
- **Claude Code + Manim (수학/논문 설명 파이프라인)**:
  - *"The Video That Made Itself: an AI-driven Pipeline for Educational Videos"* (GitHub `Augustinus12835/ludium_video` 기반 E2E 파이프라인)
  - *"I Talked to Claude and Got a Math Animation (Manim Tutorial)"* (Tiltwave Studios)
  - *"This Claude Code Skill Animates Math Like 3Blue1Brown's Manim"* (Code With Robby)
- **무료 AI 툴 & TTS**:
  - *"Free App Hidden Gem: Remotion Video / Motion Graphics Generator!"* (Gemini CLI 연동)
  - 한국어 검색어: `NotebookLM 동영상 오버뷰 사용법`, `edge-tts 무료 파이썬`, `Kokoro TTS 설치`
- **Playwright 시각 검수**:
  - *"Using Playwright with Claude Code: Complete Guide"* (`@playwright/mcp` 활용)
