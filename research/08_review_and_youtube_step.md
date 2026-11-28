# Peripato 심화 조사 08: 현행 스킬·시안 비판 수정안 및 파이프라인 "유튜브 조사 단계" 설계

> **작성·확인일**: 2026-11-28  
> **근거**: [07_youtube_explainers.md](07_youtube_explainers.md)의 유튜브 20+편 실측 분석, `/home/ian/work/Peripato/studio/.claude/skills/*/SKILL.md` 8종, `/home/ian/work/Peripato/design/*.html` 5종 및 `design/assets/player.js`, `CLAUDE.md`, `SPEC.html` 6장 전수 대조.  
> **표기 원칙**: 코드·파일에서 직접 확인한 결함(`[확인]`)과 유튜브 사례 기반 개선 제안(`[제안]`)을 구분한다. 본 문서는 제안서이며, `CLAUDE.md`·`SPEC.html`·`studio/`·`design/`의 최종 수정 결정은 Claude가 한다.

---

## 0. 결론 먼저 (Executive Summary)

1. **현행 스킬 8개와 시안 5종은 뼈대가 매우 탄탄하지만, 4가지 구조적 갭이 확인되었다 `[확인]`:**
   - **규칙-시안 불일치**: `scene-author`의 핵심 규칙(`y > 630` 자막 안전 영역, 최소 `18px`)과 `dialogue-script`의 핵심 규칙(화면 의존 표현 금지)이 시안 5종 중 4종(`paper-review`, `theory`, `stack`, `kids`)에서 깨져 있다.
   - **스킬-시안 구성 불일치**: `lecture-paper-review`는 11장면(데이터셋·손실·학습 분리)인데 `paper-review.html`은 9장면이고, `lecture-kids`는 2단 형제 구조(찌릿이 첫째 심화 미션)를 요구하는데 `kids.html`에는 누락되어 있으며 `charsPerSec: 4.6`이 연령 규칙(3.0~4.2)을 초과한다.
   - **유튜브 조사 단계 부재**: 5개 유형 스킬 모두 `자료조사 방법`에 유튜브 강의 참조(antigravity 세션)가 빠져 있고, 유튜브 우수 사례의 핵심 시각화 문법(수식-도형 색 매칭, 상시 텐서 shape 범례, 좌우 병렬 대조, Bug-to-Fix Diff, 유아 Ten-Frame/합체)이 `scene-author`에 아직 반영되지 않았다.
   - **감초(파토) 금지 규칙 보강 필요**: `dialogue-script`에 NotebookLM형 "빈 맞장구 단독 발화"와 팟캐스트형 "라디오 오프닝·사적 농담" 금지 조항이 명시적으로 추가되어야 한다.
2. **파이프라인 "유튜브 조사 단계"는 `1단계 자료 수집` 내 병렬 보조 단계(하드 타임아웃 3분, 실패 시 무중단 폴백)로 넣는다 `[제안]`.**
   - 생성용 Claude가 `agy -p ... --model gemini-4-neon-medium --output-format json --dangerously-skip-permissions`로 호출해 `sources/youtube_research.json`을 생성한다.
   - **모델 충돌 확인 `[확인]`**: 협업 요청서에는 `--model gemini-4-neon-xhigh`로 적혔으나, `CLAUDE.md` 8절(131줄)에는 *"토큰 절약을 위해 `gemini-4-neon-medium`만 쓰고 high·xhigh는 쓰지 않는다(2026-11-28 사용자 지시)"*로 명시되어 있다. 기본값은 `gemini-4-neon-medium`으로 통일하고, Claude가 최종 확정하는 것을 권장한다.
   - **COPPA 우회 규칙 필수**: 아이 강의(`lecture-kids`)는 유튜브 아동용 정책으로 비인증 `yt-dlp`가 차단되므로(`07_youtube_explainers.md` 확인), `yt-dlp` 대신 공식 교육 가이드(NCETM·BBC·EBS) 및 비-COPPA 교육자 영상 웹 검색 경로로 자동 분기해야 한다.

---

## D. 현행 스킬 8개 및 시안 5종에 대한 구체적 비판과 수정안

### D.1 공통 구조 개편 제안 (5개 유형별 스킬) `[제안]`

사용자의 새 요구("스킬은 강의 유형별로 만들고, 각 스킬에 **자료조사 방법**과 **강의 구현 방법**을 정리한다")에 맞춰, 5개 유형별 스킬(`lecture-*.md`)의 목차를 아래와 같이 통일한다.

```markdown
## 1. 자료조사 방법
  1.1 1차 원천 자료 (논문/코드/교재/공식문서/교육과정)
  1.2 유튜브 우수 강의 조사 (antigravity 세션 → sources/youtube_research.json)
  1.3 조사 산출물 체크리스트
## 2. 강의 구현 방법
  2.1 장면 순서 (고정/권장 틀)
  2.2 이 유형의 핵심 시각화 문법 (07 C절 패턴 매핑)
  2.3 2인 대본·설명 스타일
  2.4 끝내기 전 검수 체크리스트
```

---

### D.2 스킬 8개별 파일·줄 단위 비판 및 수정안

#### 1) `studio/.claude/skills/lecture-paper-review/SKILL.md`
- **비판 1 (줄 11–21, 조사 절차)**: 유튜브 해설 영상 조사가 빠져 있다. Umar Jamil·Outlier·Jia-Bin Huang처럼 **"20초 장난감 반례"**나 **"독자가 가장 헷갈리는 수식 항"**을 미리 수집하면 1장(문제 정의)과 3·5장 품질이 크게 오른다.
  - **수정안**: 5번(`맥락`) 뒤에 `6. 유튜브 해설 참고: antigravity(agy)로 해당 논문(또는 직전 기반 논문) 해설 영상 2–3편을 조사해 sources/youtube_research.json에 저장한다. 비유·장난감 반례·자주 짚는 오해·시각화 아이디어만 참고하며 대사·그림을 베끼지 않는다.` 추가.
- **비판 2 (줄 25–37, 장면 0~10 고정 형식 vs `design/paper-review.html` 9장면 불일치 `[확인]`)**: 스킬은 `4 데이터셋 / 5 손실 함수 / 6 학습 설정`을 3장면으로 쪼갰으나, 15~20분 분량에서 `데이터셋`과 `학습 설정`을 단독 장면으로 떼면 표 낭독이 되어 운전 중 청취가 지루해진다(그래서 시안에서도 하나로 합쳤다). 반면 `3 모델 구조`는 코드 디테일이 많아 1장면에 욱여넣으면 과밀해진다.
  - **수정안 (의견 갈림 포인트 ①)**: 장면 4·5·6을 **`4. 손실 함수 (수식+코드 위치)`**와 **`5. 데이터셋 · 학습 설정 (학습 vs 추론 차이 포함)`** 2장면으로 합치고(총 10장면), 대신 **`3. 모델 구조`를 거시(전체 흐름) → 미시(핵심 블록·논문/코드 차이) 2장면 분할 허용**으로 명시(Umar Jamil 교훈).
- **비판 3 (줄 30, 33)**: 학습(Training)과 추론(Inference)의 구조·루프 차이가 학습 설정 한 줄에만 묻혀 있다.
  - **수정안**: 줄 30 끝에 `학습 경로와 추론 경로가 다르면(예: teacher forcing, DDIM, EMA) 별도 단계(cue)로 분리해 표시한다.` 추가.

#### 2) `studio/.claude/skills/lecture-lineage/SKILL.md`
- **비판 1 (줄 11–18, 조사)**: 서베이·OpenAlex·S2만 있고 유튜브 계보/비교 강의 조사가 없다.
  - **수정안**: 5번 뒤에 `6. 유튜브 계보·비교 영상 참고(agy): 주제 발전사·패러다임 비교 영상 2–3편에서 공통 축(병목 지표)과 직관적 대조 방식을 조사해 sources/youtube_research.json에 저장한다.` 추가.
- **비판 2 (줄 26, 전환점 깊이 보기)**: `"직전 한계 → 아이디어 → 구조·수식 변화 → 핵심 실험"`만 있고, AI Coffee Break(`firXjwZ_6KI`)와 Welch Labs(`0VLAoVGf_74`)에서 검증된 **단일 병목 축 고정**, **복선 멘트**, **좌우 대칭 대조**가 빠져 있다.
  - **수정안**: 줄 26을 `전환점 깊이 보기 (2–4개) | 계보 전체를 관통하는 단일 병목 축(예: 걸음 수, KV 캐시) 위에서 좌우 대칭 Before→After(학습·추론 동일 축 비교) + 핵심 실험 한 줄. 앞 전환점에서 뒤 전환점으로 이어질 복선 1문장 포함.`으로 교체.
- **비판 3 (줄 28, 사용자 연구 하드코딩 `[확인]`)**: `"사용자 연구(위성영상, 실내지도, 로봇)"`이 스킬 본문에 하드코딩되어 다른 주제/연구실 학생용 강의에 어색할 수 있다.
  - **수정안**: 줄 28을 `열린 문제 | 아직 안 풀린 것 2개 + (요청/프로필에 사용자 연구 분야가 주어진 경우) 응용 질문 1–2개`로 범용화.
- **비판 4 (줄 29)**: 15~20분 계보 강의 중간에 **중간 요약 체크포인트**(Karpathy `[17:52]` `Summary so far`) 지시가 없다.
  - **수정안**: 줄 33 뒤에 `- 전환점 2개가 끝나면 15초짜리 중간 요약("지금까지 바뀐 축 두 가지")을 넣어 운전 청취자가 타임라인 위치를 놓치지 않게 한다.` 추가.

#### 3) `studio/.claude/skills/lecture-theory/SKILL.md`
- **비판 1 (줄 11–16, 조사)**: 유튜브 대표 이론 강의(3Blue1Brown, StatQuest, Steve Brunton, Cyrill Stachniss 등) 조사가 빠져 있다.
  - **수정안**: 4번 뒤에 `5. 유튜브 명강의 참고(agy): 해당 개념의 대표 시각화 강의 2–3편에서 직관 비유·극소 예시(2단어/3상태 등)·오개념 포인트를 조사해 sources/youtube_research.json에 저장한다.` 추가.
- **비판 2 (줄 28–36, 장면 순서)**: StatQuest의 **단일 극소 예시 끝까지 관통**, 3B1B의 **단순화 선언**, Stachniss의 **`What Went Wrong?` 실패 사례**가 빠져 있다.
  - **수정안**:
    - 줄 29(`비유`)에 `편 전체를 관통할 극소 예시 1개(예: 3상태 게임, 2단어 문장)를 정하고, 예외는 나중에 다룬다는 '단순화 선언' 1문장을 넣는다.` 추가.
    - 줄 31(`수식`)에 `수식 각 항과 앞 장면 도형을 동일 색으로 매칭하고, 항이 소거되는 순간을 단계 애니메이션으로 강조한다.` 추가.
    - 줄 33(`함정`)을 `함정 · 실패 사례 (What Went Wrong?) | 흔한 오해 1개 + 실제로 알고리즘이 깨지는 구체적 실패 사례와 처방`으로 교체.

#### 4) `studio/.claude/skills/lecture-stack/SKILL.md`
- **비판 1 (줄 11–16, 조사)**: 유튜브 스택 개요/아키텍처 영상 조사 누락 + 줄 16에 `위성영상·실내지도·로봇` 하드코딩.
  - **수정안**: `5. 유튜브 개요 영상 참고(agy): 공식 문서 외에 아키텍처·통신 흐름을 잘 시각화한 개요 영상 2편을 조사(sources/youtube_research.json).` 추가, 줄 16은 `사용자의 실제 연구 파이프라인(프로필 또는 요청에 명시된 도메인)에서 쓰이는 자리 1개`로 범용화.
- **비판 2 (줄 22–28, 장면 순서)**:
  - Raymond Andrade(`7TVWlADXwRw`) 교훈인 **참조 시스템 1개 고정**, Nana(`3c-iBn73dDE`) 교훈인 **기존 대안과의 계층 비교(A vs B)**, Karpathy(`VMj-3S1tku0`) 교훈인 **의도적 버그→1줄 수정 Diff**와 **디버깅 명령**이 빠져 있다.
  - **수정안**:
    - 줄 22(`왜 필요한가`): `기존 대안과의 계층 비교(예: Docker vs VM, Hydra vs argparse) 1카드 포함` 추가.
    - 줄 23(`한 장 그림`): `편 전체에서 재사용할 참조 시스템 1개(예: 28×28 분류 파이프라인)를 고정` 추가.
    - 줄 27(`버그 지도`): `증상 → 원인 → 의도적 버그 1줄 수정 Diff + AI 결과 검증용 실행 명령 2–3개`로 강화.

#### 5) `studio/.claude/skills/lecture-kids/SKILL.md`
- **비판 1 (줄 20–24, 조사 — COPPA 차단 미반영 `[확인]`)**: 유튜브 아동용 채널은 `yt-dlp`가 차단되므로, 스킬에 **아이 강의 전용 조사 경로**를 명시해야 생성용 Claude가 헛돌지 않는다.
  - **수정안**: 줄 23을 `2. 유튜브·교육 가이드 조사(agy): 아동용 유튜브 영상은 COPPA 정책으로 yt-dlp 자막 추출이 차단되므로, antigravity에게 웹 검색 모드로 NCETM(Numberblocks 교사 가이드)·BBC BlocksUniverse(Alphablocks)·EBS 한글이야호/호기심딱지 커리큘럼·언어치료사(SLP) 페이싱 가이드를 조사하게 한다(sources/youtube_research.json).`으로 교체.
- **비판 2 (줄 28–34, 과목별 핵심 시각 기법·보상 누락)**:
  - **수정안**:
    - 줄 31(`공통 탐구`)에 `과목별 핵심 시각 규칙: 수학은 1×10 선형 외에 2×5 Ten-Frame 배열과 역연산(10-1=9) 포함(Numberblocks), 한글·영어는 자모/음소 물리 합체 → 실제 사물 보상 → 1글자 교체 루프(Alphablocks·한글이야호).` 추가.
    - 줄 34(`칭찬·부모 미션`)에 `마지막에 오늘의 '딱지/배지' 획득 화면(호기심딱지 방식)으로 성취감 마무리.` 추가.
- **비판 3 (줄 46, `pause` JSON 형식과 `player.js` 불일치 `[확인]`)**: 스킬은 `{"who": "pause", "text": "말해 볼까?", "sec": 4}`를 쓰라고 하지만, `design/assets/player.js` 154–156줄은 튜플 `[who, text, step]`만 받고 `sec`를 무시한다.
  - **수정안**: 스킬의 `script.json` 규격(`{"who": "pause", "text": "...", "sec": 4, "cue": k}`)을 정본으로 유지하되, 실제 플레이어 구현 시 줄별 `sec`를 반드시 존중하도록 `scene-author`와 `SPEC.html`에 명시.

#### 6) `studio/.claude/skills/dialogue-script/SKILL.md`
- **비판 1 (줄 15–17, 감초 금지 규칙 보강)**: B절에서 검증된 NotebookLM의 빈 맞장구(`"Exactly."`)와 팟캐스트의 라디오 인사·사적 농담을 막는 구체적 금지 규칙이 부족하다.
  - **수정안**: 줄 17 뒤에 아래 3줄 추가:
    - `- 빈 맞장구 단독 발화 금지: 파토의 줄이 "맞아요!", "정확합니다!", "대단하네요!"처럼 감탄·동의만으로 끝나면 탈락. 매 발화에 [비유 번역 / 오개념 제기 / 비교 질문 / 전환 브레이크] 중 하나가 반드시 들어야 한다.`
    - `- 라디오 오프닝 금지: "안녕하세요, 오늘 방송에 오신 것을..." 같은 인사를 쓰지 않고 첫 줄부터 핵심 질문·반전으로 시작(콜드 오픈).`
    - `- 사적 일화·내부 농담 금지: 개념과 직접 이어지지 않는 유머는 삭제한다.`
- **비판 2 (줄 22, 53, 화면 의존 금지어 목록 불충분 `[확인]`)**: 현재 검색 목록 `"보듯", "보시면", "여기 보", "왼쪽", "오른쪽", "빨간"`만으로는 시안 `paper-review.html`의 `"아래에 적어 두었습니다"`, `"화면에 표 번호를"`을 못 잡는다.
  - **수정안**: 줄 53을 `- [ ] 화면 의존 표현이 없다 (검색: "보듯", "보시면", "여기 보", "왼쪽", "오른쪽", "위쪽", "아래에", "빨간", "파란", "화면에", "그림은", "표는").`으로 확장.
- **비판 3 (줄 46, `cue_at` 폴백 누락)**: 강제 정렬에서 `cue_at.word` 매칭이 실패할 때의 동작이 안 적혀 있다.
  - **수정안**: 줄 46 끝에 `단어 정렬 매칭 실패 시 해당 줄의 시작 시각으로 자동 폴백한다.` 추가.

#### 7) `studio/.claude/skills/arch-diagram/SKILL.md`
- **비판 1 (줄 17, 21–36, 텐서 범례·모드 구분·색 매칭 누락)**: Umar Jamil의 상시 shape 범례와 학습/추론 분리가 `arch.json` 스키마에 없다.
  - **수정안**: `arch.json`에 `"legend": {"B": "배치", "To": "관측 길이=2", "D": "특징 차원"}`와 각 간선의 `"mode": "both|train|infer"`, 노드의 `"color_token": "#6ea8ff"`(수식 항 색 매칭용) 필드 추가.
- **비판 2 (줄 43)**: 노드 12개 초과 시 분할 기준이 모호하다.
  - **수정안**: 줄 43을 `노드는 한 화면에 12개 이하. 초과 시 [장면 A: 거시 2–4블록 전체 흐름] → [장면 B: 핵심 블록 내부 확대]로 2장면 분리한다.`로 구체화.

#### 8) `studio/.claude/skills/scene-author/SKILL.md`
- **비판 1 (줄 13, 44–49, 자동 레이아웃 검수 부재 `[확인]`)**: `아래 90px(y > 630) 비우기`, `보조 글자 18px 이상` 규칙이 눈대중 검수에만 맡겨져 있어 실제 시안 5종 중 4종이 규칙을 어겼다.
  - **수정안**: 4절 검수 1번과 2번 사이에 자동 DOM 검사 추가:
    - `1.5 자동 레이아웃 검증: 헤드리스 브라우저에서 모든 가시 요소의 boundingBox.bottom <= 630 (자막 영역 침범 금지), computedStyle.fontSize >= 18 (우상단 .srcnote 제외), viewport(1280×720) 가로 넘침 0건을 스크립트로 먼저 체크한다.`
- **비판 2 (줄 32–42, 시각화 고르기 표 확장)**: 07 C절의 검증된 패턴 6종이 빠져 있다.
  - **수정안**: 표에 `수식-도형 색 매칭`, `좌우 병렬 대조(A vs B)`, `버그→수정 1줄 Diff`, `중간 요약 체크포인트(Summary-So-Far)`, `2D 장난감 반례`, `유아 Ten-Frame / 물리 합체` 6행 추가.

---

### D.3 시안 5종(`design/*.html`) + `player.js` 구체적 결함 및 수정안 `[확인]`

| 파일 | 위치 (줄) | 확인된 문제 | 구체적 수정안 |
| :--- | :--- | :--- | :--- |
| `design/paper-review.html` | `L226`, `L231`, `L236`, `L334` | `"왼쪽 위의 관측 쪽"`, `"오른쪽의 1차원 U-Net"`, `"아래에 적어 두었습니다"`, `"화면에 표 번호를"` — **`dialogue-script` 화면 의존 금지 위반** | 각각 `"관측 인코더부터"`, `"본체는 시간축 1차원 U-Net"`, `"출처 탭에 남겨 두었습니다"`, `"원문 표 1~4를 참고하세요"`로 수정 |
| `design/paper-review.html` | `L223` | `.grounds`가 `top:596px; font-size:14px` — 최소 18px 위반 및 3줄 시 `y>630` 자막 침범 | `.grounds`를 `16–18px` 1줄 요약(`top:592px`)으로 줄이거나 우상단 `.srcnote`+출처 탭으로 통합 |
| `design/paper-review.html` | `L240` (`s04`) | 데이터셋·손실·학습설정이 1장면에 합쳐져 스킬(4·5·6 분리)과 불일치 | 스킬·시안 합의로 `손실 함수`만 단독 장면으로 분리(총 10장면) |
| `design/lineage.html` | `L177` vs `L181` | `s03` `src`는 `"arXiv 초판 기준 연도"`인데 `.srcnote`는 `"학회 발표 기준"`으로 **자기 모순** | 둘 다 `"arXiv 초판 기준 (학회 연도는 출처 탭 병기)"`로 통일 |
| `design/lineage.html` | `L244` | `s06` SVG `width="560" height="250" viewBox="0 0 560 330"` — 가로세로 비율 왜곡 | `height="250"`에 맞춰 `viewBox="0 0 560 250"`으로 좌표 재조정 |
| `design/theory.html` | `L15`, `L167`, `L222`, `L253`, `L276` | **자막 안전 영역(`y > 630`) 대규모 침범**: `s02` `bottom:22px`(`y=698`), `s04` `top:590;height:90`(`y=680`), `s05` `top:600`, `s06` `top:636` | 모든 하단 요약 바·수식 행의 상단 간격을 10~15px씩 당겨 모든 가시 요소 하단을 `y ≤ 620`으로 고정 |
| `design/stack.html` | `L196`, `L199`, `L321`, `L324` | **자막 안전 영역 침범**: `s04` `top:320;height:340`(`y=660`), `s08` `top:150;height:500`(`y=650`) | `s04` 카드 높이 `280px`, `s08` 카드 높이 `450px`로 축소(`y ≤ 600`) |
| `design/stack.html` | `L239` | `opt.zero_grad(); loss_fn(...).backward(); opt.step()` 한 줄 세미콜론 압축 — 네 박자 1:1 하이라이트 불가 | 4줄로 분리하고 `data-hl`을 각 박자에 맞춰 순차 점등 |
| `design/kids.html` | `L390` | `charsPerSec: 4.6` — `lecture-kids` 규칙(4세 3.0~3.8, 6세 3.5~4.2)보다 빠름 | `charsPerSec: 3.6`으로 하향 |
| `design/kids.html` | 전체(`s01`–`s07`) | 스킬 3절의 **첫째용 심화 미션(찌릿이, 2~3분, 둘째 중단 안내)** 누락 + 수학 10칸이 1×10 선형만 존재 | `s06b`에 **5+5 Ten-Frame 배열 + 찌릿이 심화 미션(역연산 `10-3=?`)** 1장면 추가, `s07`에 **딱지 획득 보상** 추가 |
| `design/assets/player.js` | `L154–156` | `pause` 줄이 개별 `sec`를 못 읽고 전역 `cfg.pauseSec || 4`만 사용 | `[who, text, step, sec]` 또는 `{who, text, cue, sec}` 형태에서 줄별 `sec` 우선 적용 |

---

## E. 파이프라인에 넣을 "유튜브 조사 단계" 설계

### E.1 파이프라인 내 위치와 모델 선택

```text
[1단계: 자료 수집 (sources/)]
  ├── (Claude) 1차 원천 자료 수집 (arXiv LaTeX / GitHub / OpenAlex·S2 / 공식문서 / 교육과정)
  └── (병렬 호출: agy -p) 유튜브 강의·시각화 조사 → sources/youtube_research.json  [하드 타임아웃 180초]
         │ (실패/타임아웃 시 경고만 남기고 무중단 폴백)
         ▼
[2단계: notes.md / arch.json / outline.json 작성 (Claude)]
  └── 1차 원천(사실·수치·코드) + youtube_research.json(비유·오개념·시각화 아이디어) 결합
```

- **호출 명령 (확정 권고안)**:
  ```bash
  agy -p "<프롬프트>" \
    --model gemini-4-neon-medium \
    --output-format json \
    --dangerously-skip-permissions
  ```
  - **모델 정책 확인 `[확인]`**: 협업 요청서에는 `--model gemini-4-neon-xhigh`가 예시로 적혔으나, `CLAUDE.md` 8절(131줄)의 사용자 지시(2026-11-28)는 *"Gemini 토큰이 넉넉하지 않으므로 `gemini-4-neon-medium`을 쓰고 high·xhigh는 쓰지 않는다"*이다. 실제 1차 조사(영상 20+편 메타·자막 분석)도 `gemini-4-neon-medium`으로 충분히 안정적으로 수행되었으므로 **기본값은 `gemini-4-neon-medium`**을 권장한다(Claude가 최종 결정).

### E.2 생성용 Claude가 쓸 프롬프트 템플릿

```text
[Peripato 유튜브 자료조사 요청]
- 강의 유형: {lecture_type}   # paper-review | lineage | theory | stack | kids
- 주제 / 논문: {topic_or_paper_title} (arXiv: {arxiv_id_or_none})
- 청취자: {audience}          # 교수·연구실(운전 청취+화면 병행) | 만 4·6세 아이
- 출력 파일: {lesson_dir}/sources/youtube_research.json

규칙:
1. 아래 검색어 전략으로 유튜브에서 우수한 강의·설명 영상 2~3편(최대 4편)을 찾는다.
   - `yt-dlp` 경로: /home/ian/.pyenv/versions/3.12.8/bin/yt-dlp (프로그램 신규 설치 금지)
   - 아이 강의(`kids`)처럼 COPPA로 yt-dlp가 차단되면 즉시 웹 검색(NCETM/BBC/EBS 공식 가이드 및 비-COPPA 교사 해설)으로 전환한다.
2. 각 영상의 메타데이터(채널, 제목, URL, 길이, 조회수, 게시일), 챕터, 자막(`.json3`)을 확인한다.
3. **저작권 준수**: 자막 문장이나 슬라이드 그림을 그대로 옮기지 않는다. "설명 순서, 비유/장난감 반례, 청취자가 헷갈리는 오개념 포인트, 시각화 기법(HTML/SVG로 새로 구현할 아이디어)"만 구조화된 요약으로 추출한다.
4. 확인한 사실(yt-dlp 자막·챕터)과 추정(시각 연출 추론)을 `verified_via` 필드로 구분한다.
5. 시간 예산은 총 180초다. 시간이 부족하면 확보한 영상까지만 JSON으로 저장하고 종료한다.
6. 최종 결과는 반드시 지정된 JSON 스키마로 {lesson_dir}/sources/youtube_research.json에 저장하고, 응답 본문에는 저장 경로와 핵심 인사이트 3줄만 출력한다.
```

### E.3 유형별 검색어 생성 규칙 & 영상 선정 기준

| 유형 | 검색어 생성 템플릿 (우선순위순) | 신뢰 채널 우선 풀 (화이트리스트 힌트) | 편수 · 길이 기준 |
| :--- | :--- | :--- | :--- |
| **논문 리뷰** | ① `"{논문명}" paper explained`<br>② `"{약칭}" architecture math code`<br>③ `"{저자/기관}" "{논문명}"` | Umar Jamil, Yannic Kilcher, AI Coffee Break, Outlier, Jia-Bin Huang, Welch Labs | **2–3편** · `10–60분` (10분 미만 뉴스/하이프 제외) |
| **논문 계보** | ① `"{주제}" evolution OR history explained`<br>② `"{A}" vs "{B}" explained`<br>③ `"{주제}" survey OR overview ML` | Welch Labs, AI Coffee Break, Andrej Karpathy, 3Blue1Brown, Computerphile | **2–3편** · `12–60분` |
| **원천 이론** | ① `"{개념}" visually explained`<br>② `"{개념}" clearly explained`<br>③ `"{분야}" lecture "{개념}"` | 3Blue1Brown, StatQuest, Steve Brunton, Cyrill Stachniss, Andrej Karpathy | **2–3편** · `10–40분` (챕터 보유 영상 우대) |
| **기술 스택** | ① `"{도구}" architecture OR concepts overview`<br>② `"{도구}" tutorial pipeline`<br>③ `"{도구}" vs "{대안}"` | Andrej Karpathy, Raymond Andrade(ROS2), TechWorld with Nana, Patrick Loeber, ByteByteGo | **2편** · `8–30분` (2시간 풀코스는 초반 개념 챕터만 추출) |
| **아이 강의** | (웹 검색 우선) ① `"{주제}" Numberblocks OR Alphablocks NCETM`<br>② `"{주제}" EBS 한글이야호 OR 호기심딱지 구성`<br>③ `"{주제}" 유아 수학/한글 지도법` | BBC NCETM, BlocksUniverse, EBS, 언어치료(SLP) 가이드 *(비-COPPA 교육자 해설 유튜브 보조)* | **2–3개 자료** (공식 교육 가이드 + 활동 순서) |

- **영상 선정 스코어링 기준 (4축)**:
  1. **채널 신뢰도(40%)**: 위 우선 풀 또는 대학·학회·공식 저자 발표 영상.
  2. **구조·자막 품질(25%)**: 챕터(`chapters`) 보유 + 수동/원어 자막(`en-orig`/`ko-orig`) 존재 여부.
  3. **조회수·반응(20%)**: 성인 연구 기준 1만 회 이상 우대(단, 6개월 이내 최신 논문은 1천 회 이상도 허용).
  4. **최신성·적정 길이(15%)**: 기술 스택·계보는 최근 3년 이내 우선, 3분 미만 쇼츠/하이프(Two Minute Papers류)는 참고용 1편 이하로 제한.

### E.4 출력 JSON 스키마 (`sources/youtube_research.json`)

```json
{
  "schema_version": "1.0",
  "checked_date": "2026-11-28",
  "lecture_type": "paper-review",
  "query_topic": "Diffusion Policy (arXiv:2303.04137)",
  "queries_used": ["Diffusion Policy paper explained", "Diffusion Policy architecture"],
  "status": "ok",
  "videos": [
    {
      "id": "bCz4OMemCcA",
      "url": "https://www.youtube.com/watch?v=bCz4OMemCcA",
      "channel": "Umar Jamil",
      "title": "Attention is all you need (Transformer) ...",
      "duration_sec": 3484,
      "view_count": 819106,
      "upload_date": "2023-05-28",
      "verified_via": "yt-dlp-sub",
      "chapters": [
        {"t": "01:10", "title": "RNN and their problems"},
        {"t": "44:59", "title": "Training"}
      ],
      "explanation_techniques": {
        "hook_or_toy_example": "3노드 계산 그래프에서 0.5를 100번 곱해 기울기 소실 직관화 [03:36, 05:14]",
        "analogies": ["RNN을 토큰마다 반복하는 for 루프로 비유 [02:36]"],
        "misconceptions_addressed": ["학습(Teacher Forcing)과 추론(Autoregressive)의 마스킹·입력 차이 [44:59, 52:09]"],
        "recap_pattern": "매크로 블록(Encoder/Decoder) 선제시 후 내부 줌인 [08:07]"
      },
      "visual_patterns": [
        {"pattern": "상시 텐서 Shape 범례", "timestamp": "29:02", "peripato_hint": "SVG 좌하단 고정 범례 + 화살표 위 shape"},
        {"pattern": "마스킹 행렬 변환", "timestamp": "43:39", "peripato_hint": "주대각선 위 -inf → 0 단계 애니메이션"}
      ],
      "adopt": ["거시→미시 2장면 분리", "학습 vs 추론 경로 분리"],
      "avoid": ["58분 단일 길이", "'그림에서 보듯' 시각 의존 표현"]
    }
  ],
  "synthesis_for_claude": {
    "recommended_toy_example": "2D 장애물 좌/우 회피 평균 충돌 시연",
    "recommended_analogies": ["조건부 FiLM = 층마다 볼륨 손잡이 조절"],
    "must_clarify_misconceptions": ["행동 MSE는 평균 붕괴, 잡음 MSE는 다봉 분포 보존"],
    "recommended_visual_patterns": ["상시 텐서 Shape 범례", "수식-도형 색 매칭", "학습 vs 추론 분리"]
  },
  "copyright_notice": "설명 구조·비유 아이디어·시각화 패턴만 추상화해 참고함. 대사·수치·그림은 원 논문 및 공식 코드에서 새로 작성할 것."
}
```

### E.5 `yt-dlp` 실행 명령, 예외 처리, 시간 예산, 저작권 원칙

1. **표준 `yt-dlp` 명령 (설치 금지, 기존 pyenv 3.12.8 바이너리 사용 `[확인]`)**:
   ```bash
   YTDLP=/home/ian/.pyenv/versions/3.12.8/bin/yt-dlp
   NODE=/home/ian/.local/bin/node

   # 1) 후보 탐색 (빠른 메타만, 5개 후보)
   $YTDLP --flat-playlist --dump-json --no-warnings "ytsearch5:<검색어>"

   # 2) 선정된 영상의 전체 메타 + 챕터 + 자막(json3) 추출 (영상 다운로드 금지)
   $YTDLP --skip-download --no-warnings --no-playlist \
     --js-runtimes node:$NODE \
     --write-info-json --write-sub --write-auto-sub \
     --sub-lang "en-orig,en,ko-orig,ko" --sub-format json3 \
     -o "sources/yt_tmp/%(id)s.%(ext)s" "https://www.youtube.com/watch?v=<ID>"
   ```
   - 임시 `.json3`/`.info.json` 파일은 요약 완료 후 삭제하고 `sources/youtube_research.json`만 남긴다(강의 패키지 용량·저작권 보호).
2. **자막 없는 영상 / COPPA 차단 / 실패 처리**:
   - **자막 없음**: `chapters` + `description`(타임스탬프 목록)이 있으면 `verified_via: "yt-dlp-chapters"`로 구조만 채택하고, 둘 다 없으면 다음 후보 영상으로 즉시 스킵한다(오디오를 받아 Whisper로 돌리는 것은 시간 예산 초과이므로 금지).
   - **COPPA 차단 (`This video is not available`)**: `lecture-kids` 또는 아동용 태그 영상에서 발생 시 재시도하지 않고 즉시 `search_web` 폴백(`verified_via: "web-guide"`)으로 전환.
   - **네트워크/429/타임아웃 실패**: `youtube_research.json`에 `"status": "skipped", "reason": "..."`만 기록하고 **생성 파이프라인을 중단하지 않는다**(유튜브 조사는 품질 증폭기이지 필수 블로커가 아님).
3. **시간 예산 (총 180초 하드 캡)**:
   - 후보 검색(`--flat-playlist`, 쿼리 2~3개 병렬): **30초**
   - 선정 영상 2~3편 메타·자막 추출(병렬): **60초**
   - 자막 핵심 구간 파싱 + `youtube_research.json` 생성: **90초**
   - 서버 워커(또는 Claude 호출 측)는 `agy -p` 프로세스에 `timeout 210`을 걸어 무한 대기를 방지한다.
4. **저작권·학술 윤리 원칙**:
   - **복제 금지**: 유튜브 자막 문장 번역 복제, 채널 고유 유행어/인사말, 영상 스크린샷·도표 트레이싱을 금지한다.
   - **참고 범위 한정**: (a) 개념 전개 순서, (b) 대중적 비유·장난감 반례 아이디어, (c) 학습자가 자주 헷갈리는 질문, (d) 시각화 문법(패턴 종류)만 추상화해 참고한다.
   - **출처 위계 고정**: 강의의 사실·수치·수식·코드 근거는 **반드시 1차 원천(원 논문·공식 GitHub·표준 교재·공식 문서)**에만 의존한다. 유튜브 영상에서 본 수치나 주장은 원 논문/코드에서 재확인하지 못하면 절대 강의에 넣지 않는다.
