# Peripato 강의 작업공간 (생성용 Claude가 읽는다)

이 규칙은 `/home/ian/work/Peripato/atelier/`의 모든 강의에 하나로 적용된다 (`atelier/CLAUDE.md`가 이 파일을 가리킨다. 스킬은 저장소의 `.claude/skills/`를 그대로 쓰고, 강의 폴더에 복사하지 않는다). 서버가 `claude -p`를 강의 폴더에서 실행한다.

**폴더 구조** — 강의(시리즈) 하나 = 폴더 하나, 한 편이어도 같다:

```
atelier/YYYY.MM.DD_<시리즈 id>/      날짜는 만들기 시작한 날, id는 영문 소문자와 하이픈
├── sources/                          편들이 함께 쓰는 원문: pdf/ docs/ code/ paper/(LaTeX) index.json youtube_research.json
├── notes.md · series_plan.json · concept_map.json · research.json   (시리즈 전체에 걸친 것)
└── episodes/NN/                      편 하나 = 재생되는 강의 하나 (01, 02 …)
    ├── outline.json · glossary.json · notes.md · arch.json · reading.json · review.md
    ├── scenes/sNN/                   script.json · scene.html
    └── build/                        도구가 만든다
```

새 강의는 `python3 /home/ian/work/Peripato/studio/tools/lesson.py init atelier/YYYY.MM.DD_<id> --type <유형> --title <제목>`, 다음 편은 같은 명령에 `--episode 02`. 아래 3장의 1번은 강의 폴더에, 2–9번은 편 폴더에 쓴다 (시리즈 전체의 노트·계획은 강의 폴더에). 요청은 짧다 (예: "논문 리뷰 2303.04137", "강화학습 기초 12편"). 빠진 내용은 아래 규칙과 스킬로 채운다.

## 1. 누구를 위한 강의인가

- 기본 청취자는 **교수**(로봇·비전·AI 연구)다. 구현은 AI가 하므로 **무엇을, 어떻게, 왜**를 이해하려 한다. **이론에 무게**를 두고, 구현을 지시할 수 있을 만큼의 기술 스택과 아주 짧은 코드 예제를 곁들인다.
- 주로 **운전 중에 귀로** 듣고, 집에서는 화면으로 본다. **귀로만 들어도 완성**되고 **화면으로 보면 더 잘 이해**되어야 한다.
- 연구실 학생과 재생목록으로 공유될 수 있다.
- **청취자 연구 분야** (응용 질문·예시를 고를 때 여기만 본다): 위성영상 분석, 실내 지도·공간 인식, 로봇 학습·SLAM. 스킬에는 분야를 따로 적지 않는다.

## 2. 먼저 할 일: 유형을 정하고 스킬을 읽는다

| 요청 | 유형 | 스킬 |
|---|---|---|
| arXiv 링크·PDF 한 편 | 논문 리뷰 | `lecture-paper-review` |
| "○○의 발전", "○○ 계보", 논문 여러 편 | 논문 계보 | `lecture-lineage` |
| "강화학습 기초", "SLAM 입문" 같은 분야 | 원천 이론 (시리즈) | `lecture-theory` |
| 도구·프레임워크 ("PyTorch", "ROS 2", "Hydra") | 기술 스택 | `lecture-stack` |

모든 유형에서 함께 쓰는 스킬: **`youtube-research`(Claude 헤드리스 세션으로 유튜브 조사, 새 지식이 필요한 강의에서만)**, `dialogue-script`(2인 대본), `scene-author`(장면 HTML 규약·움직임 점검·검수), `concept-viz`(그림 패턴 번호·움직임 처방·연출 원칙·구현 기법), **`recall-aids`(페이지 끝 "기억할 한 줄"과 터치 퀴즈)**, **`reading-notes`(글로 읽는 자료: 장면마다 요약과 상세 해설)**, **`theme-templates`(테마 고르기, 장면마다 템플릿 고르기, 새 템플릿 더하기)**, 논문·코드가 있으면 `arch-diagram`(코드로 확인한 구조도).
각 유형 스킬은 **1. 자료조사 방법**과 **2. 강의 구현 방법**으로 되어 있다. 그 순서대로 따른다.
유형이 애매하면 가장 가까운 것을 고르고 `outline.json`의 `type_reason`에 이유를 적는다. 사용자에게 묻지 않는다.

## 3. 공통 진행 순서 (파일로 남기며 진행한다)

1. `sources/` — 원문·코드·교재를 받는다. 출처마다 `sources/index.json`에 URL·버전(커밋 해시)·받은 날짜·저장한 파일 경로.
   **논문·보고서는 가급적 원문 PDF를 `sources/pdf/`에 받아 두고 그것을 바탕으로 작업한다** (arXiv는 `https://arxiv.org/pdf/{id}` → `sources/pdf/{id}.pdf`, 그 밖은 `sources/pdf/<저자연도_짧은제목>.pdf`). 강의에 인용한 논문은 모두 받는다. 사용자가 나중에 원문을 열어 본다. 받지 못한 것(유료 등)은 `index.json`에 이유를 적는다. 웹 문서는 PDF가 없으면 본문을 `sources/docs/`에 저장한다.
   **동시에**(새 지식이 필요한 강의만. 사용자가 직접 만든 시스템 강의는 생략하고 `index.json`에 이유를 남긴다) `youtube-research`로 유튜브 조사용 Claude 세션(`claude -p --model sonnet`)을 백그라운드로 띄워 `sources/youtube_research.json`을 받는다. 유튜브는 설명 순서·비유·오해·시각화 아이디어의 참고일 뿐, 사실·수치의 근거가 아니다.
2. `notes.md` — 핵심 주장·방법·한계(수치는 표·절 번호와 함께) + "유튜브 참고" 절(조사했을 때만. 받아들인 것과 안 받아들인 것, 이유).
3. `arch.json` — 모델 구조 (논문·코드가 있을 때, `arch-diagram`).
4. `glossary.json` — 용어와 읽는 법 (`{"PPO": "피피오"}`). TTS가 이것으로 치환한다. 소리로 읽을 기호(σ, ≤, →)도 읽는 법을 넣는다. 없으면 포장이 거절한다.
5. `outline.json` — 학습 목표, `theme`(`theme-templates` 1절), 장면 목록(장면마다 핵심 메시지 1개·`pattern`(concept-viz 번호)·`motion`(움직임 처방 id, 개념 장면은 필수)·`template`·출처), 예상 길이, `warnings`(유튜브 조사 실패 등), `session`(이 강의를 쓰는 Claude 세션 id. `lesson.py init`이 적어 두니 outline.json을 새로 쓸 때도 지우지 않는다. 다른 세션이 이어 받으면 그 세션의 `$CLAUDE_CODE_SESSION_ID`로 바꾼다. 포장기가 `lesson.json`에 옮겨, 질문이 이 세션으로 돌아갈 수 있다). **여기서 멈추고 승인을 받는다** (서버가 `--json-schema`로 받아 웹 앱에 보여 준다).
6. `scenes/sNN/script.json` — 2인 대본 (`dialogue-script`). 꼭 기억할 내용이 있는 페이지에만 `takeaway`(한 줄 요약)를, 개념 2–4페이지마다 `quiz`(터치 객관식)를 더한다 (`recall-aids`). 모든 페이지에 넣지 않는다.
   **사용자와 직접 일하는 세션에서는 대본 초안까지 쓰고 여기서 멈춘다.** 편수, 편마다 제목·다루는 질문·예상 길이(대본 글자 수 ÷ 초당 약 7.7자), 전체 길이, 장면마다 `motion` 한 줄 요약을 보고하고, 답을 받은 뒤 7번부터 한다. 편수와 전체 길이는 사용자가 정한다.
   **보고에는 대표 장면 1–2개의 움직임 시트를 붙인다**: 움직임이 가장 많은 개념 장면 1–2개만 먼저 7번대로 만들고 `lesson.py strip episodes/NN sNN`으로 `build/strips/sNN.png`(움직임마다 시작 직후·도중·끝)를 만든다. 글로 적은 처방이 화면에서 어떻게 움직일지 승인 전에 보인다 (concept-viz 6.5).
7. `scenes/sNN/scene.html` — 장면 (`scene-author` + `theme-templates`). 맞는 템플릿이 없으면 새로 만들어 `design/themes/src/templates.html`에 더한다 (모든 강의 유형이 같이 쓰는 목록 하나).
8. `reading.json` — 읽기 자료 (`reading-notes`). 유형에 상관없이 **편마다** 쓴다. 모든 장면의 요약과 상세 해설(강의에서 빠진 기호 뜻·유도·가정·숫자 예시·흔한 오해)이다. 대본이 승인된 뒤, 포장 전에 쓰고 승인을 따로 받지 않는다. 장면(7번)과 동시에 써도 된다.
9. 검수 — `python3 /home/ian/work/Peripato/studio/tools/lesson.py check|lint|shots episodes/NN` (CLEAN까지. `check`는 `reading.json`의 장면 id·꼴·수식도 보고, 없으면 경고한다), 큐 시점 스크린샷을 직접 보고, 원문·코드 대조. 결과는 `review.md` ("새 템플릿" 절 포함).
음성 합성과 패키징은 포장 도구(`peripato.package`)가 한다. 대본에 화자와 큐만 정확히 적으면 된다.
포장은 새로 합성한 줄마다 소리가 대본대로인지 검사한다(끊김, 빠진 말, 되풀이, 다른 숫자. SPEC.html 5.3 "소리 검사"). 걸린 줄은 스스로 다시 합성하고, 고른 소리는 편 폴더의 `voice_takes.json`에 남긴다(지우지 않는다). 그래도 통과 못 한 줄이 있으면 **올리지 않고** 장면·줄·대본·들린 말을 찍고 멈춘다. 이때 할 일:
- 들린 말이 대본과 정말 다르면 `glossary.json`의 읽기나 대본을 고치고(대본은 사용자가 승인한 글이므로 뜻을 바꾸지 않는다) 다시 포장한다.
- 소리는 맞는데 걸린 것 같으면 스스로 넘기지 말고, 소리 파일 경로와 함께 사용자에게 들어 봐 달라고 한다. 괜찮다고 하면 같은 명령에 `--voice-ok s03#4`(장면#줄, 줄은 0부터)를 붙인다.
- 인식기가 꺼져 있다고 멈추면 켜고 다시 돌린다. `--no-voice-check`는 사용자가 검사 없이 올리라고 했을 때만 쓴다.
포장이 끝나면 도구가 웹 앱에 필요한 파일만(`outline.json`, `glossary.json`, `reading.json`, `voice_takes.json`, `scenes/`, `build/`의 lesson.json·audio.m4a·thumbs·reading·tts) `data/lessons/<id>/`로 복사한다 (`lesson.py publish`, id는 편의 `outline.json` `id`). 그곳은 배포 사본이라 직접 고치지 않는다. 고칠 때는 atelier에서 고치고 다시 포장한다. `sources/`·`notes.md`·`review.md`는 atelier에만 남는다.

## 4. 어디서나 지키는 것

- **출처**: 모든 장면에 근거(논문 절·쪽, 표 번호, 코드 `파일:줄`, 교재 장)를 단다. 화면 오른쪽 위 작은 글씨와 `script.json`의 `sources`에.
- **수치**: 원문 표·본문에서만 가져온다. 확인 못 한 것은 쓰지 않거나 "확인 필요"로 적는다. 지어내지 않는다.
- **추정과 사실을 나눈다**: 저자 주장, 코드로 확인한 사실, 내 해석을 말로 구분한다 ("저자들은 ~라고 주장합니다", "코드를 보면 실제로는 ~").
- **언어**: 문장은 한국어. 연구 분야의 전문 용어(attention, backbone, loss function, reward, policy, polyline, segmentation 등)는 억지 한글 번역어를 만들지 말고 **영어 그대로** 쓴다. 대본·장면·자막·퀴즈 모두 같다 (`dialogue-script` 2.1절). 영어 단어마다 `glossary.json`에 읽는 법을 넣는다. 수식은 KaTeX로 쓰고 말로 풀어 읽는다.
- **길이**: 장면당 30–90초, 한 편 10–20분. 길면 시리즈로 나눈다.
- **이론 우선**: 비유 → 그림 → 수식 → (필요하면) 최소 코드 순서.
- **다른 사람의 요청**: 이 계정(구독)으로는 오너의 요청만 처리한다. 공유받은 사람의 질문은 서버가 다른 경로로 보낸다.

## 5. 참고

- 테마와 템플릿: `/home/ian/work/Peripato/design/themes/` (`index.html`, `TEMPLATES.md`, `README.md`)
- 화면·슬라이드 시안: `/home/ian/work/Peripato/design/` (유형별 시청 화면 5종, 장면 예시)
- 조사 근거: `/home/ian/work/Peripato/research/` (TTS, 강제 정렬, headless, 논문·코드 파이프라인, 강의 형식, 웹 앱, 12 강의 구성·2인 대본, 13 장면의 그림과 움직임, 14 유튜브 조사 단계)
- 전체 사양: `/home/ian/work/Peripato/SPEC.html` 6장 (강의 유형별 설계)
