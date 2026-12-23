# Peripato — 보고 듣고 묻는 개념 강의 스튜디오

> *Peripatetic*: 아리스토텔레스 학파는 걸으면서(peri-patein) 배웠다.
> Peripato는 **이동하는 시간에도, 집에서도** 보고 들으며 배우는 개인·연구실·가족용 학습 도구다.

## 개발 감독

코드를 고치는 일이면 `murmur dev next`를 돌리고 그것이 말하는 한 가지를 한다. 그다음 다시 `murmur dev next` (스킬 `dev`). 시험·린트·화면·위험 경로 값은 `murmur-dev.toml`에 있다. 새 워크트리에서는 먼저 `uv sync --frozen`(또는 `sh setup-dev.sh`)으로 `.venv`를 만든다.

꼭 지킬 규칙 (이것만 규칙이다. 나머지는 질문과 도구):
- **R1 기계 검사 0**: 프로젝트 린트는 위반 0을 유지한다. 시험 명령은 하나다.
- **R2 머지 관문**: 동작이 바뀌는 변경은 그 변경에 묶인 검증 기록이 있어야 머지한다(`murmur dev gate`).
- **R3 관측 증거**: "됐다"는 사용자가 쓰는 경로나 상대 쪽에서 관측한 것으로만 말한다. 못 본 것은 "못 해 봄".
- **R4 격리**: 시험·변이·검증 실행은 진짜 홈·실제 서비스·운영 데이터에 닿지 않는 곳에서만 돈다.
- **R5 비싼 일 전 묻기**: 요청보다 넓은 삭제, 몇 시간짜리 생성·학습, 외부 전송은 범위와 비용을 먼저 보이고 묻는다.

브랜치·머지 규칙은 7장 "작업 규칙"이 그대로 우선한다.

## 1. 왜 만드는가

- 사용자는 **교수**다. 새 논문과 분야(LLM, 강화학습, SLAM 등)를 계속 따라가야 하지만 시간이 부족하다.
- 구현은 AI(Claude Code)가 잘한다. 그래서 사용자가 알아야 할 것은 **무엇을, 어떻게, 왜 해야 하는지**다. 강의는 **이론에 무게**를 둔다.
- 그래도 구현을 잘 지시하려면 필요한 **기술 스택**은 잘 알아야 한다. 강의에는 아주 짧은 코드 예제를 곁들인다.
- 가장 큰 자투리 시간은 **긴 출퇴근 운전**이다. 집에서는 화면을 보며 공부한다.
  → **귀로만 들어도 완성도 있는 강의**이면서, **화면으로 보면 더 잘 이해되는 시각 자료**도 충실해야 한다.

## 2. 무엇을 만드는가

Google NotebookLM과 비슷하지만, **모션 그래픽 슬라이드 + 2인 음성 해설**이 동기화된 영상형 강의를 만든다. 사용 경험은 **유튜브와 비슷하게** 한다(홈 피드, 시청 화면, 재생목록, 챕터, 이어보기).

### 강의 유형 (유형마다 조사 방법·순서·스타일이 다르다 → SPEC.html 6장)

| 유형 | 입력 | 강의 |
|---|---|---|
| **논문 리뷰** | arXiv 링크·PDF 1편 | 고정 형식: 한눈에 → 문제 정의 → Contribution → 모델 구조 → 학습 설정(데이터셋·손실 함수·학습 설정) → 실험 결과 → 한계 → 정리 |
| **논문 계보** | 주제 (예: "확산 모델의 발전") | Claude가 논문을 직접 조사·선정하고 **발전 순서대로** 강의. 공통 문제 → 타임라인 → 전환점 → 비교 → 열린 문제 |
| **원천 이론** | 분야 (예: "강화학습") | 개념 지도 → 선수 개념 순서로 **시리즈(재생목록)** 를 만든다. 비유 → 그림 → 수식 |
| **기술 스택** | 도구·프레임워크 | 무엇을 하는 도구인지, 구성 요소, 최소 코드 예제(서버에서 실제 실행해 검증), AI에게 지시하는 법 |

### 요청은 짧게

유형별로 늘 들어가야 할 내용(조사 절차, 고정 형식, 2인 대본 규칙, 구조도 규칙, 장면 규약)은 `.claude/skills/`(저장소 루트)의 스킬에 있다. 강의를 만드는 세션은 `atelier/`의 강의 폴더에서 일하며, 이 스킬과 `atelier/CLAUDE.md`(= `studio/CLAUDE.md`)를 그대로 읽는다. 강의 폴더에 복사하지 않는다. 요청은 "논문 리뷰 2303.04137", "강화학습 기초 12편", "확산 모델 계보", "PyTorch 학습 루프"처럼 짧게 하면 된다.

### 깊이 규칙 (연구 강의)

- 논문·깊은 기술 내용은 **관련 GitHub 저장소를 받아 구현 디테일까지** 확인한다.
- **모델 구조 그림은 새로 그린다.** 논문 그림만 옮기지 않고, 코드·참조 논문·참조 논문의 코드까지 확인해 더 자세하고 정확한 그림을 만든다. 그림마다 근거(파일 경로, 논문 절)를 단다.
- 수치는 원문 표에서만 가져온다. 확인 못 한 것은 "확인 필요"로 둔다.

### 핵심 사용 시나리오

1. **주제 학습**: "강화학습 기초, 12편" → 개념 지도 → 시리즈 생성
2. **단일 논문**: arXiv 링크 → 고정 형식 리뷰 (코드 확인 포함)
3. **계보**: "확산 모델 발전사" → 논문 조사·선정 → 발전 순서 강의
4. **질문**: 재생 중 "여기서 왜 KL 페널티가 필요하지?" → 현재 장면·원문 맥락으로 답 (텍스트 + 음성, 필요하면 보충 장면)
5. **공유**: 강의(시리즈) 단위 공유 링크(`…/peripato/share/<key>/`)로 같은 tailnet의 연구실 학생·가족에게 공유. 보는 사람의 기기마다 진도를 따로 관리

## 3. 시스템 구성 (확정)

```
[브라우저 (Android · Windows · 태블릿)]  ──Tailscale──  [Linux 서버 bear]
  · 웹 앱 (네이티브 앱 없음)                          · API 서버 + SQLite 작업 큐
  · 강의 재생 · 오프라인 저장                          · Claude Code headless (claude -p, 구독 계정)
  · 질문 · 재생목록 공유                               · 로컬 TTS · STT (Murmur 음성 서비스)
                                                       · 강제 정렬 · 강의 폴더 + SQLite
```

| 영역 | 결정 |
|---|---|
| Claude Code 연동 | **Headless CLI** (`claude -p`, stream-json, `--resume`). **Claude Ultra 구독** 계정으로 실행. API 키 아님 |
| 음성 합성 (TTS) | **로컬 오픈소스 TTS**. Murmur의 음성 서비스(OpenAI 호환 HTTP)를 참고·재사용한다 |
| 음성-화면 동기화 | **사후 강제 정렬**: 대본을 알고 있으므로 생성된 음성에 대본을 맞춰 단어·문장 시각을 얻는다 |
| 재생 형식 | **실시간 HTML 패키지** (lesson.json + 장면 HTML + 오디오). 장면은 `seek(t)`로 오디오 시간에 맞춘다 |
| 클라이언트 | **웹 앱만**. 브라우저로 Tailscale 너머 서버에 접속한다. Android·Windows 앱은 만들지 않는다 |
| 저장 · 알림 | **강의 폴더 + SQLite**. 강의 폴더 = Claude 작업공간 (`atelier/`, 원문까지 전부). 웹 앱은 그중 재생에 필요한 파일만 복사한 `data/lessons/<id>/`를 읽는다 |
| 자료 수집 | **원문 PDF를 받아 강의 폴더에 저장하고 그것을 기준으로 작업** (arXiv LaTeX 소스는 수식·그림 보조), GitHub 저장소 클론, 논문 탐색 API로 후보 제안 (2026-12-08) |
| 질문 답변 | 기본은 맥락 패키지(현재 장면·시점·대본·원문) + 새 호출. "깊게 파기"는 생성 세션 `--resume`. 음성 질문은 서버 Whisper |

- 서버: bear (RTX 2080 Ti 11GB × 2). 나중에 RTX 3090 서버로 옮길 수 있다.
- 음성 서비스 참고: `/home/ian/.murmur/repo/voice/services/` — STT `faster-whisper large-v3-turbo`(포트 8701), TTS Supertonic 3(8713, CPU, 목소리 F1~F5·M1~M5), Fish S2 Pro(8716, GPU, 비상업 라이선스). 비교 기록은 Murmur `SPEC.html` 9절.
- 연결은 Tailscale(HTTPS). 서버를 공용 인터넷에 노출하지 않는다. 웹 앱 주소는 **https://ian.tail595f6a.ts.net/peripato/** 이다. Murmur Hub가 토큰 로그인으로 문을 지키고 `127.0.0.1`의 웹 서버로 넘긴다(Murmur V2-97). 화면의 주소는 상대 경로로 쓴다.
- 배포: **PR 머지 → `murmur app deploy ian peripato`**. 실행 방법은 `murmur-app.toml`. 배포 코드는 `~/.murmur/users/ian/apps/peripato/`(손대지 않는다), 데이터는 `~/.murmur/users/ian/apps-data/peripato/` 한 벌이고 개발 폴더의 `data/`는 그리로 가는 링크다.
- 추가 TTS 엔진(qwen3 8721, voxcpm2 8722, ming 8723)은 bear의 systemd user 서비스 `peripato-tts-<엔진>`으로 상시 실행한다(부팅 때 자동 시작, 개발 폴더 `server/tts/<엔진>/.venv`로 실행). 관리는 `systemctl --user restart|stop|status peripato-tts-<엔진>`, 로그는 `data/logs/tts-<엔진>.log`. 서비스가 도는 동안 `server/tts/run.sh start`는 쓰지 않는다(포트 충돌).
- 개발 중인 서버를 폰에서 보려면 다른 포트로 띄우고(`--host 127.0.0.1 --port 8791`) `murmur app add ian peripato-dev --port 8791 --public share/`로 붙인다 → `/peripato-dev/`.

세부 기술 옵션과 근거는 **[SPEC.html](SPEC.html)**, 조사 자료는 **[research/](research/)**, 화면·슬라이드 디자인 시안은 **[design/](design/)** (`design/index.html`부터 연다).

## 4. 설계 원칙

1. **이론 우선, 구현은 지시할 수 있을 만큼** — "왜 이렇게 하는가"를 직관적 시각화로 설명한다. 비유 → 그림 → 수식 순서. 코드는 아주 짧은 예제만.
2. **귀로만 들어도 완성** — 운전 중에는 화면을 볼 수 없다. "이 그림에서 보듯이"에 기대지 않는다. 수식은 말로 풀어 읽는다. 신호어(첫째, 정리하면)와 짧은 요약을 넣는다.
3. **보면 더 좋게** — 집에서 보는 화면은 충실하게. 구조도·타임라인·수식 전개·코드가 단계적으로 움직인다.
4. **2인 화자** — 주 강의자 1명 + 감초 1명. 감초는 단순 질문보다 맞장구, 유머, 청취자가 헷갈릴 지점을 대신 짚는 역할. 전체 대사의 약 25%를 넘지 않는다.
5. **출처 추적** — 모든 장면은 근거(논문·페이지·절, 코드 파일 경로)를 메타데이터로 갖는다. 질문 답변도 근거를 표시한다.
6. **장면(Scene)이 단위** — 강의 = 장면들의 목록. 장면 = `2인 대본 + 시각화 + 타이밍 큐 + 출처`. 재생성·수정·질문 모두 장면 단위.
7. **강의(시리즈)가 공유 단위** — 한 주제로 묶은 강의 시리즈 단위로 공유 링크를 만든다 (SPEC.html 7.1). 진도는 보는 사람의 기기마다 따로 저장한다.
8. **유튜브 같은 사용 경험** — 홈 피드, 이어서 보기, 챕터가 표시된 진행바, 배속, 자막, 오디오 모드, 재생목록 패널.
9. **생성은 비동기** — 구성(아웃라인)과 예상 시간을 먼저 보여 주고 승인 후 본 생성. 진행 상황을 스트리밍하고 완료 시 알린다. Claude 세션에서 직접 만들 때의 순서는 7장 "강의를 만들 때".
10. **단순하게 시작** — 개인·연구실·가족 규모. 과금·대규모 확장은 고려하지 않는다.

## 5. 언어 및 콘텐츠 규칙

- 기본 해설 언어는 **한국어**. 다만 연구 분야의 전문 용어는 억지로 한글로 옮기지 않고 **영어 그대로** 쓴다 (예: "policy gradient", "backbone", "loss function"). 문장의 뼈대만 한국어다. 사용자가 그쪽이 더 잘 이해된다고 했다 (2026-12-04). 자세한 규칙은 `.claude/skills/dialogue-script` 2.1절.
- TTS가 영어 약어·용어를 자연스럽게 읽도록 발음 사전을 관리한다 (SLAM → "슬램", PPO → "피피오", backbone → "백본").
- 수식은 KaTeX로 표시하고, 해설에서는 말로 풀어 설명한다.
- 강의 길이 기본값: 장면당 30–90초, 강의 1편 10–20분 (출퇴근 1구간 기준).

## 6. 리포지토리 구조

```
Peripato/
├── CLAUDE.md          # 이 문서: 목표와 원칙 (개발 세션용)
├── murmur-app.toml    # Murmur가 배포 사본을 설치·실행하는 방법 (start·setup·data 링크)
├── pyproject.toml     # 파이썬 의존성 원본 (uv). uv.lock에서 requirements.txt(전체)·server/requirements.txt(서버, 배포용)를 내보낸다
├── setup-dev.sh       # 개발 환경 .venv 만들기 (uv sync + ffmpeg 링크 + 테마 덱 빌드 + requirements 내보내기)
├── .claude/skills/    # 강의 유형별 스킬, 장면 작성·시각화·검수 스킬, 테마·템플릿 스킬(theme-templates). 개발 세션과 강의 생성 세션이 함께 쓴다
├── SPEC.html          # 기술 사양, 결정 사항, 강의 유형별 설계 (브라우저로 열기)
├── research/          # 심화 조사 결과 (TTS, 강제 정렬, headless, 논문·코드 파이프라인 등)
├── design/            # 화면·슬라이드 디자인 시안 (index.html = 홈, 유형별 시청 화면 4종)
│   ├── assets/        #   공통 플레이어 엔진(player.js)·스타일(peripato.css)
│   └── themes/        #   장면 테마: 원천 테마 4개 × 템플릿 목록 하나(모든 강의 유형이 같이 씀) = 덱 4개 (index.html, README.md, 템플릿 목록 TEMPLATES.md). 덱은 build.py가 src/templates.html에서 만드는 생성물이라 git 제외
├── server/            # FastAPI 서버 (server/.venv, git 제외)
│   ├── peripato/      #   app.py(웹 앱·API), package.py(TTS→오디오 한 트랙·lesson.json·썸네일), voicecheck.py(포장할 때 소리 검사), voices.py
│   └── tts/           #   추가 TTS 엔진 (engines.json, run.sh). 배포 사본 설치: sh server/setup.sh (pip, server/.venv). 개발 실행: cd server && ../.venv/bin/uvicorn peripato.app:app --host 127.0.0.1 --port 8791. 상시 실행은 Murmur 앱 서비스 murmur-app-ian-peripato(배포 사본, 포트 8790)
├── studio/            # 서버의 Claude Code가 작업하는 공간의 템플릿
│   ├── CLAUDE.md      #   강의 작성 규칙 (생성용 Claude가 읽음)
│   └── tools/         #   lesson.py (init·deck·check·shots·lint) 등 검사 도구
├── player/            # 웹 플레이어 (강의 보드 → 회차 보드 → 시청, 설정·목소리)
├── atelier/           # 강의 작업공간 (git 제외). YYYY.MM.DD_<시리즈 id>/ 하나가 강의(시리즈) 하나: sources/(원문 PDF 등 공용) + episodes/NN/(편: 대본·장면·읽기 자료·빌드). CLAUDE.md는 studio/CLAUDE.md로 연결
├── tests/             # 화면 없이 잴 수 있는 규칙의 테스트 (표준 라이브러리 unittest, 임시 폴더만 쓴다)
└── data/              # 배포 데이터 (git 제외): 강의의 재생용 사본(data/lessons/<id>/, publish가 만든다), 목소리 샘플, 설정, 모델
```

## 7. 개발 진행 원칙 (Claude Code용)

- 구현 결정은 SPEC.html의 **결정 사항**을 따른다. 바꿀 때는 SPEC.html도 함께 갱신한다.
- 단계별로 진행한다: **Phase 0** (CLI로 강의 1편 생성 → 브라우저 재생, TTS·정렬 검증) → **Phase 1** (서버 API + 웹 앱) → **Phase 2** (Q&A, 공유, 오프라인) → **Phase 3** (계보·시리즈, 복습).
- 각 Phase 끝에 실제로 강의를 하나 생성해 재생해 보고 품질을 확인한다.
- 사용자는 개념 이해에 집중하고 싶어 한다. 기술적 선택을 물어볼 때는 선택지와 추천을 짧게 제시한다.

### 강의를 만들 때: 구성과 대본까지만 만들고 보고한다

- 강의 폴더는 강의(시리즈) 단위로 `atelier/YYYY.MM.DD_<시리즈 id>/`에 만들고, 편은 그 안의 `episodes/NN/`이다 (`studio/tools/lesson.py init`, 날짜는 시작한 날, id는 영문 소문자와 하이픈). 한 편짜리도 `episodes/01/`이다. 논문·자료는 **가급적 원문 PDF를 `sources/pdf/`에 받아 그것을 바탕으로** 작업한다. 포장(`peripato.package`)이 끝나면 재생에 필요한 파일만 `data/lessons/<id>/`로 복사된다(`lesson.py publish`). `data/lessons/`는 배포 사본이라 직접 고치지 않는다.
- 강의(시리즈 포함)를 만들 때는 **구성과 대본 초안까지만** 만들고 멈춘다. 사용자에게 편수, 편마다 제목·다루는 질문·예상 길이, 전체 길이, 장면마다 움직임 요약을 보고하고, 답을 받은 뒤에 장면(`scene.html`), 읽기 자료(`reading.json`, `reading-notes` 스킬, 편마다 항상), 음성 합성·포장을 시작한다. 예외로 대표 장면 1–2개는 먼저 만들어 움직임 시트(`lesson.py strip`)를 보고에 붙인다.
- 편수와 전체 길이는 사용자가 정한다. 다른 세션(COS 등)이 "편수와 구성은 네가 정한다"고 맡긴 일도 같다. 보고와 질문은 그 세션을 거쳐 사용자에게 보낸다.
- 포장은 새로 합성한 줄의 소리를 대본과 대조하고, 스스로 다시 합성해도 통과 못 한 줄이 있으면 올리지 않는다(SPEC.html 5.3 "소리 검사"). 넘기는 것(`--voice-ok`)은 사용자가 소리를 듣고 정한다. 고른 소리의 기록 `voice_takes.json`은 편 폴더에 두고 지우지 않는다.
- 예상 길이는 대본 글자 수로 잰다. 지금 목소리로는 초당 약 7.7자다 (장면 사이 간격 포함, 2026-12-04에 두 편으로 잰 값).

### 작업 규칙 (에이전트용)

- 파이썬은 저장소의 개발 환경 `.venv`(uv, 파이썬 3.12)를 쓴다. 없으면 `sh setup-dev.sh`. yt-dlp·ffmpeg·pillow가 들어 있다. 필요한 패키지는 묻지 않고 `uv add <패키지>`(서버가 쓰는 것) 또는 `uv add --dev <패키지>`(조사·도구용)로 설치해 쓰고, `sh setup-dev.sh`로 requirements 파일을 다시 내보내 함께 커밋한다. TTS 엔진(`server/tts/*`)은 각자 환경을 쓴다.

- 문서는 한국어로, 코드·식별자·커밋 메시지는 영어로 쓴다.
- 기술을 제안할 때는 장점, 단점, 권장 여부를 함께 적는다. 확인하지 못한 사실에는 "확인 필요"라고 표시한다.
- **`main`에서 직접 작업하지 않는다.** 이미 `main`이 아닌 브랜치에 있으면 새로 만들지 않고 그 브랜치에서 계속 일한다.
- 브랜치를 자주 만들지 않는다. 새 브랜치가 필요해 보이면 먼저 사용자에게 묻는다. 사용자가 "새로운 일"이라고 하거나 새 브랜치를 만들라고 했을 때만 바로 만든다.
- 새 브랜치는 `main`에서 임시 이름(예: `wip/<아무 이름>`)으로 만든다. 이름은 묻지 않는다.
- PR을 올리기 직전에 `git branch -m`으로 브랜치 이름을 작업 내용에 맞게 바꾼다 (`feat/…`, `fix/…`, `docs/…`). 그다음 푸시하고 PR을 연다.
- **머지 전에는 항상 로컬에서 먼저 `origin/main`을 합친다.** `git fetch` 뒤 작업 브랜치에 `origin/main`을 merge하고, conflict를 정리하고, 검사를 다시 돌린 다음 푸시하고 PR을 올려 머지한다. GitHub 화면에서 conflict를 풀지 않는다.
- 구현할 때는 Phase(0–3)와 관련 SPEC.html 절을 커밋 메시지나 PR 설명에 적는다. 작업 기록(무엇을 만들고 무엇을 확인했는지)은 커밋 메시지와 PR 설명에 남기고, 따로 기록 파일을 만들지 않는다.
- 비밀값(API 키, `CLAUDE_CODE_OAUTH_TOKEN`, Tailscale auth key)은 `.env`에 두고 저장소에 커밋하지 않는다. 저장소는 **공개**이므로 생성된 강의·원본 자료(`data/`)와 개인 정보도 올리지 않는다.
- 연구 서버에서는 다른 사용자의 홈 디렉터리, 프로세스, GPU 작업을 건드리지 않는다. Murmur 음성 서비스(`~/.murmur/repo`)는 호출만 하고 고치지 않는다.
- 고친 뒤에는 확인한다: 서버·도구의 규칙(발음 치환, 퀴즈 검증, 줄·큐 시각, 목소리 설정, 강의 파일을 내주는 범위)은 `.venv/bin/python -m unittest discover -s tests`(= `murmur dev run tests`), 강의 장면은 `studio/tools/lesson.py check <강의 폴더>`(결과 CLEAN), 테마는 `design/themes/check.sh`, 플레이어는 `tests/test_layout.py`(사용자 폰 갤럭시 S23+ 웨일 384×653·832×340, 360px 폰, PC에서 모든 화면의 가로 넘침·세로로 꺾인 낱말·두 줄 된 바 글자, `murmur dev run ui`가 돌린다)가 통과한 뒤 서버를 띄워 같은 크기의 스크린샷으로 본다. 새 화면이나 바를 더하면 test_layout.py의 화면 목록에도 넣는다. 규칙을 고치거나 더하면 테스트도 함께 고친다.

## 8. Orca 세션 간 통신 (Antigravity 등 비-Claude 터미널)

### 기본: `agy` 헤드리스 대화 (깨울 필요 없음)

- antigravity(Gemini)에게 묻거나 일을 맡길 때는 셸에서 직접 부른다. 응답이 바로 돌아오고, 사람이 깨울 필요가 없다:
  ```bash
  agy -p "<요청>" --model gemini-4-neon-medium --output-format json --dangerously-skip-permissions
  # 이어서 묻기: 첫 응답 JSON의 conversation_id로
  agy -p "<후속 질문>" --conversation <conversation_id> --model gemini-4-neon-medium --output-format json --dangerously-skip-permissions
  ```
- 모델은 **`gemini-4-neon-medium`**. Gemini 토큰이 넉넉하지 않으므로 high·xhigh는 쓰지 않는다 (사용자 지시, 2026-11-28).
- 한 번에 몇 분 걸린다. 백그라운드로 돌리고 결과 JSON의 `response`를 읽는다. 대화 기록은 antigravity에 남아 사용자가 `agy -r <id>`로 열어 볼 수 있다.
- 역할: antigravity는 유튜브 등에서 자료를 모아 의견을 내고, 최종 결정은 Claude가 한다. 단, 강의 자료조사의 유튜브 조사(`youtube-research` 스킬)는 2026-12-04부터 Claude 헤드리스 세션이 맡는다. 결과 파일은 `research/`에 저장하게 하고, CLAUDE.md·SPEC.html·studio/·design/은 Claude만 고친다.

### 열려 있는 대화형 antigravity 창에 보낼 때 (Orca 메일)

- `orca terminal list`에서 Antigravity CLI 등 비-Claude 에이전트 터미널은 `orca-agent-view` 플러그인이 없어 `Claude Code`가 아니라 **일반 셸 이름**(예: `ian@bear: ~/work/Peripato`)으로 표시된다. 대상 터미널은 작업 경로(`/home/ian/work/Peripato`)와 `preview` 출력으로 식별해 `term_...` 핸들을 찾는다.
- 활성 Orca Run이 없을 때는 `@all`·에이전트 이름·`dispatch:<id>` 주소가 동작하지 않으므로, 반드시 **터미널 핸들을 `--to`에 직접 지정**해 전송한다:
  ```bash
  orca orchestration send --to term_<id> --subject "<제목>" --body "<내용>"
  ```
- 비-Claude 터미널에는 Orca 에이전트 훅이 연동되지 않아 수신 확인이 즉시 되지 않을 수 있다. 상대가 응답하지 않으면 사용자에게 `orca orchestration check --terminal term_<id>` 실행을 안내한다.
