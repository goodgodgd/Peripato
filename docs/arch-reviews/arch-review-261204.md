# 구조 점검: Peripato (2026-12-04, 커밋 2b0bc63)

첫 점검이다. 비교할 지난 보고서는 없다. 다음 점검은 이 파일의 숫자와 견준다.

## 결론

- **진단**: 구조의 뼈대(오디오가 시계, 강의 폴더가 단위, 템플릿 원본 한 곳)는 건강하다. 문제는 세 가지다. 같은 규칙이 서버와 작성 도구에 두 벌 있어 이미 어긋났고, 강의를 쓰는 Claude가 읽는 스킬에 옛 시안 엔진의 규칙이 남아 있고, 자동 테스트가 하나도 없다.
- **추천 1**: 강의 형식 규칙(발음 치환, 퀴즈 검증)을 한 곳에 둔다 (A1).
- **추천 2**: `scene-author` 스킬에서 옛 엔진 규칙을 걷어 내고, 지금 강의 폴더에는 못 쓰는 검사 도구를 지운다 (A2).
- **추천 3**: 핵심 규칙에 테스트를 붙인다. `package()`의 시각 계산을 입출력에서 떼어 낸다 (A4).

사용자가 고른 것(2026-12-04): A1~A4 모두, A5의 버그 4개 모두. PR 3개로 나눈다(① 이 보고서와 정리, ② 구조 개선, ③ 버그 수정).

## 지금 구조

- **규모**: 소스 파일 64개, 11,401줄. 저장소 나이 27일, 커밋 34개(제목에 fix가 든 것 2개).
- **확장자별**: html 32, py 13, css 8, sh 6, js 5.

### 모듈 지도

| 모듈 | 책임 한 줄 | 숨기는 것 |
|---|---|---|
| `server/peripato/app.py` | 웹 앱과 패키지된 강의를 HTTP로 내준다 | 주소 체계, 캐시 헤더, 강의 폴더에서 내줄 수 있는 범위 |
| `server/peripato/package.py` | 강의 폴더를 오디오 한 트랙과 `lesson.json`으로 포장한다 | 줄·큐 시각 계산, TTS 캐시, 새 파일로 바꿔치기하는 순서 |
| `server/peripato/voices.py` | 목소리 엔진 목록과 화자 선택을 읽고 쓴다 | 엔진 호출 형식, 설정 파일 위치, 숨긴 목소리 |
| `server/peripato/resynth.py` | 옛 목소리로 만든 강의를 백그라운드에서 다시 만든다 | 작업 상태(메모리 한 벌) |
| `server/tts/common/ttsbase.py` | 로컬 TTS 엔진의 공통 서버 껍데기 | 지연 적재, 유휴 해제, 음량 맞추기 |
| `server/tts/common/voicebank.py` | 참조 음성으로 고정한 목소리 목록 | 목록 파일과 참조 음성 위치 |
| `server/tts/<엔진>/server.py` | 엔진 하나를 공통 껍데기에 끼운다 | 모델 적재와 합성 호출 |
| `studio/tools/lesson.py` | 강의 폴더 도구(초기화, 미리보기 덱, 레이아웃 검사, 스크린샷, 대본 검사) | 강의 폴더 구조, 미리보기 덱 형식 |
| `design/themes/build.py` | 템플릿 원본과 테마 4개로 덱 16개와 목록을 만든다 | 템플릿 원본 형식(`@@`, `@when`) |
| `design/themes/check.js` | 덱 한 장의 레이아웃 규칙을 잰다 | 수치 한도(y 32–640, 22px 등) |
| `player/app.js` | 강의 보드, 회차 보드, 설정, 시청 화면 | 진도 저장, 오디오 시각에서 장면·단계·자막 구하기 |
| `design/*.html`, `design/assets/` | 초기 화면 시안(실제 재생 경로가 아니다) | — |

### 의존 방향

```
[브라우저] player/app.js ──HTTP──▶ server/peripato/app.py
                                      │
                                      ├─▶ voices.py ──▶ tts/common/voicebank.py
                                      │       └─HTTP─▶ TTS 엔진 (tts/<엔진>/server.py ─▶ ttsbase.py, voicebank.py)
                                      └─▶ resynth.py ─▶ package.py ─▶ voices.py
                                                             └─▶ studio/tools/lesson.py ─▶ design/themes (css, check.js)
[CLI] lesson.py, package.py, build.py, tts/voicebank.py, tts/audition.py
```

- import 순환은 없다.
- 서버가 `studio/tools/lesson.py`를 `sys.path`에 넣어 불러 쓴다(`package.py:24-26`). 방향은 맞다(서버 → 도구 → 테마).

## 숫자 요약

- **테스트**: 자동 테스트 파일 0개, CI 없음. 문서의 확인 명령은 `design/themes/check.sh`(16개 덱 모두 CLEAN, 3회 같음)와 `lesson.py check`(강의 한 편 CLEAN)이고 레이아웃만 잰다.
- **핫스팟 상위 5** (커밋 수 × 줄 수):

| 파일 | 커밋 | 줄 | 점수 |
|---|---|---|---|
| `player/app.js` | 8 | 720 | 5760 |
| `player/app.css` | 8 | 313 | 2504 |
| `design/themes/linen/theory.html` (생성물) | 8 | 243 | 1944 |
| `server/peripato/app.py` | 7 | 175 | 1225 |
| `design/themes/quarterly/theory.html` (생성물) | 5 | 244 | 1220 |

- **import 순환**: 없음.
- **숨은 결합 상위 5** (함께 바뀌는데 import 없음): `app.css`↔`app.js` 6회, `app.css`↔`app.py` 4회, `app.js`↔`voices.py` 4회, `linen/*.html`끼리 4회(생성물), `app.css`↔`voices.py` 3회.
- **API 대조**: 서버에만 있거나 화면에만 있는 경로 없음.
- **생성물의 비중**: 덱 16개 2,620줄(원본 `src/`는 582줄). 지금까지 덱에 더해진 줄은 2,840줄로, 원본에 더해진 582줄의 약 5배다.

## 변경 시나리오

| # | 시나리오 | 고칠 곳 | 파일 | 막히는 이유 |
|---|---|---|---|---|
| 1 | 큐 시각을 글자 위치 대신 강제 정렬로 구한다 (SPEC 5.4) | 4곳 | `package.py`(합성, 시각 계산, 캐시 정리), `lesson.py`(lint의 단어 검사) | 시각 계산이 `package()` 102줄 한가운데에 있고 테스트가 없다. 발음 치환 규칙이 두 벌이라 "말한 글자"의 기준이 둘이다 |
| 2 | 장면 단계 속성을 하나 더한다 | 6곳 | `app.js`, `app.css`, `lesson.py`(STEP_JS, steps_of), `check.js`, 스킬 2개 | 단계 규약이 플레이어, 미리보기 덱, 검사에 따로 구현돼 있다 |
| 3 | `script.json`에 페이지 필드를 하나 더한다 | 4–5곳 | `package.py`(out_scenes, refresh_extras), `lesson.py`(lint), `app.js` | `lesson.json` 형식을 정의한 곳이 없다 |
| 4 | 시청 화면에 질문 패널을 붙인다 (Phase 2) | 6곳 이상 | `app.js`(watchView 390줄), `app.css`, `app.py`, 새 작업 코드 | 팝업 상태가 `quizOpen`·`.menu`·`.ov` 검사로 흩어져 있다. 서버의 백그라운드 작업 코드는 재합성 전용이다 |
| 5 | 템플릿을 하나 더한다 | 1곳 + 생성물 4개 | `src/<유형>.html` | 원본은 한 곳이라 싸다. 생성된 덱 4개의 diff와 머지 충돌이 따라온다 |

## 추천

### A1. 강의 형식 규칙이 서버와 작성 도구에 두 벌 있다 (고름 → PR ②)

- **문제**: 같은 규칙을 `lesson.py`(lint)와 서버(`package.py`, `voices.py`)가 따로 구현한다.
- **증거**:
  - 발음 치환: `voices.py`의 `speakable()`과 `lesson.py`의 `said()`가 같은 정규식이다. `said()`의 주석이 "voices.py speakable()이 주는 대로"라고 적고 있다. 이 로직을 건드린 커밋이 3개다.
  - 퀴즈 검증: `package.py`의 `quiz_ok()`와 `lesson.py` lint의 인라인 검사. 이미 어긋났다. lint는 보기가 빈 문자열인지 보지 않는다.
  - 재현: 보기가 `["가", ""]`인 퀴즈는 lint가 `LINT CLEAN`이고 `quiz_ok()`는 `quiz.choices must be 2-4 non-empty strings`를 낸다.
  - 시나리오 1, 3.
- **영향**: 작성 세션이 검사를 통과했다고 보고한 강의가 포장에서 멈춘다. 규칙을 고칠 때 한쪽만 고치기 쉽다.
- **제안**: 두 규칙을 `lesson.py` 한 곳에 두고 서버가 불러 쓴다. `package.py`는 이미 `lesson.py`를 import한다.
- **비용**: 파일 3개, 약 20줄 감소.
- **위험과 대책**: 서버가 `lesson.py`에 더 기댄다. 포장 결과(`lesson.json`, 오디오 해시)를 전후로 비교해 같음을 확인한다.
- **안 하면**: 강제 정렬로 바꿀 때 "말한 글자"의 기준이 둘로 남는다.

### A2. `scene-author` 스킬에 옛 시안 엔진 규칙이 남아 있다 (고름 → PR ②)

- **문제**: 강의를 쓰는 Claude가 읽는 스킬 한 파일에 서로 다른 규칙 두 벌이 있다. 필수라고 적힌 검사는 지금 강의 폴더에서 돌릴 수 없다.
- **증거** (`.claude/skills/scene-author/SKILL.md`):
  - 1절은 y ≤ 620, 본문 24px, `.s-title`, 대본 줄 `[who, text, step, sec]`를 말한다. 실제 규칙은 y ≤ 640, 본문 32px, `.top .kick`, `script.json`의 `{who, text, cue}`다(`design/themes/check.js`, `README.md`).
  - 2절 끝과 3절의 6·9번은 `window.scene`과 `onStep`을 말한다. 플레이어는 장면을 HTML 조각으로 넣기 때문에 장면 안의 스크립트는 돌지 않는다.
  - 4절 1번은 `studio/tools/check_layout.sh <lesson.html>`을 "먼저" 돌리라고 한다. 이 도구는 `design/assets/player.js`의 `Peripato._state`가 있어야 하고, 지금 형식에는 `lesson.html`이 없다.
  - `dialogue-script` 62행은 서버가 강제 정렬로 큐 단어를 찾는다고 적었다. 실제로는 글자 위치로 잡는다(`package.py`).
  - `theme-templates`는 템플릿이 "유형마다 9–12개"라고 한다. 지금은 9~21개다.
  - 플레이어의 빈 목록 안내(`app.js`)는 저장소 루트에서 `python -m peripato.package`를 치라고 한다. 그 명령은 `No module named 'peripato'`로 실패한다(`cd server`가 필요).
- **영향**: 작성 세션마다 어느 규칙이 맞는지 다시 가려야 한다. 틀린 쪽을 따르면 레이아웃 검사에서 걸려 다시 쓴다.
- **제안**: 스킬을 지금 도구(`lesson.py check/shots/lint`)와 테마 규칙에 맞게 고친다. `check_layout.sh`, `layout_checker.js`를 지운다. `design/` 시안은 시안으로 둔다.
- **비용**: 스킬 3개, 도구 2개 삭제, 화면 문구 1줄.
- **위험과 대책**: 이미 만든 강의 폴더에는 옛 스킬 복사본이 남는다(알아 둠 5번).
- **안 하면**: 강의를 만들 때마다 같은 혼란이 되풀이된다.

### A3. 생성된 테마 덱 16개가 git에 들어 있다 (고름 → PR ②)

- **문제**: `build.py`가 만드는 `design/themes/<테마>/<유형>.html`을 커밋한다.
- **증거**: 템플릿 하나를 고치면 덱 4개가 함께 바뀐다. 테마 CSS를 고치면 주소의 해시(`?v=`) 때문에 그 테마의 덱 4개가 모두 바뀐다. 핫스팟 15위 안의 8개가 생성물이다. 커밋 19fcaa6 "Rebuild theme decks after merging main"은 main을 합친 뒤 주소의 해시만 바뀌어 덱 16개를 다시 빌드한 커밋이다. 시나리오 5.
- **영향**: 리뷰할 diff가 4~5배로 늘고, 템플릿 브랜치를 합칠 때마다 다시 빌드해야 한다.
- **제안**: 덱 16개를 `.gitignore`에 넣는다. `setup-dev.sh`와 배포의 `server/setup.sh`가 `build.py`를 돌린다. `TEMPLATES.md`(목록)는 계속 커밋한다.
- **비용**: 설정 3줄, 문서 3곳.
- **위험과 대책**: 새로 받은 저장소에는 덱이 없다. `check.sh`와 `shot.sh`는 스스로 빌드한다. 문서에 빌드 명령을 적는다.
- **안 하면**: 템플릿이 늘수록 충돌이 잦아진다(이론 유형은 벌써 21개).

### A4. 자동 테스트가 없고 `package()`에 계산과 입출력이 섞여 있다 (고름 → PR ②)

- **문제**: 줄·큐 시각, 발음 치환, 퀴즈 검증, 재합성 대상 판정을 시험하는 코드가 없다. 시각 계산은 TTS 호출과 ffmpeg 실행 사이에 끼어 있다(`package()` 102줄).
- **증거**: 테스트 파일 0개. 시나리오 1이 바로 이 계산을 바꾼다.
- **영향**: 시각 계산을 고치면 강의 한 편을 실제로 포장해 귀로 듣는 것 말고는 확인할 방법이 없다.
- **제안**: 시각 계산을 음성 배열만 받는 함수로 떼고, 표준 라이브러리 `unittest`로 약 10개를 붙인다. 의존성은 늘리지 않는다.
- **비용**: 새 파일 1개, `package.py` 한 함수.
- **위험과 대책**: 떼어 낼 때 결과가 바뀔 수 있다. 실제 강의 한 편의 `lesson.json`과 오디오 해시를 전후로 비교한다.
- **안 하면**: 강제 정렬 작업이 안전망 없이 시작된다.

### A5. 점검 중 찾은 버그 4개 (고름 → PR ③)

| # | 버그 | 확인 |
|---|---|---|
| 1 | 퀴즈가 잘못된 강의를 "새 목소리로 다시 만들기" 하면 작업이 서버를 다시 띄울 때까지 "진행 중"으로 남는다. `page_extras()`가 `SystemExit`을 던지는데 `resynth._run`은 `Exception`만 잡는다 | 재현함 (스레드 종료 뒤 `running: True`) |
| 2 | 없는 목소리로 `PUT /api/settings`를 부르면 500이 난다. 삭제와 듣기 경로는 404를 준다 | 재현함 |
| 3 | lint는 통과하는데 포장에서 어긋난다. (가) 빈 퀴즈 보기. (나) `cue_at` 단어를 lint는 원문에서, 포장은 발음 치환 뒤 글자에서 찾는다. 못 찾으면 큐가 말없이 줄 처음으로 간다 | (가) 재현함, (나) 코드로 확인 |
| 4 | 잠재 버그. (가) `theme`이 없는 outline은 썸네일(유형 기본 테마)과 재생(`quarterly`)의 테마가 다르다. (나) `scene.html`이 없는 장면 뒤로 썸네일이 한 칸씩 밀린다 | 코드로 확인. 지금 강의 8편은 해당 없음 |

## 알아 둠 (지금은 고치지 않을 것)

1. **단계 규약이 다섯 곳에 있다**: `app.js`(applyStep)와 `app.css`, `lesson.py`(STEP_JS, steps_of), `check.js`(life), 옛 시안 엔진. 미리보기 덱은 `?step`이 없으면 `data-out` 요소도 모두 보인다. 썸네일을 그 상태로 찍으므로 `data-out`을 쓰는 장면은 겹쳐 찍힌다. 지금 강의 중 `data-out`을 쓰는 장면은 0개다. 단계 속성을 다음에 더할 때 한 파일(`shell/steps.js`)로 모은다.
2. **`app.js`가 가장 뜨거운 파일이다**: `watchView`가 390줄짜리 함수 하나다. 질문 패널(Phase 2)을 붙이기 전에 팝업 여닫기와 키 처리를 한 곳으로 모은다. 지금 쪼개면 `index.html`의 해시 주소 처리(`app.js`, `app.css`만 안다)를 함께 바꿔야 한다.
3. **화살표 표식과 KaTeX 설정이 세 벌이다**: `build.py`, `lesson.py`, `app.js`. `build.py`만 첫 번째 `<svg>`에만 표식을 넣고, 수식을 늘 `displayMode:true`로 그린다. 들어온 뒤 바뀐 적이 없다.
4. **엔진 포트가 세 곳에 있다**: `run.sh`, `tts/voicebank.py`의 `PORTS`, `engines.json`. `voicebank`라는 모듈도 둘이다(`tts/voicebank.py` 도구와 `tts/common/voicebank.py`). 도구는 `sys.path` 순서 덕에 맞는 쪽을 부른다.
5. **강의 폴더마다 스킬 복사본이 있다**: `lesson.py init`이 `.claude/skills`를 복사한다(CLAUDE.md 2장의 규칙). 지금 강의 8편의 복사본은 모두 저장소와 다르다. 옛 강의 폴더에서 다시 연 세션은 옛 규칙을 따른다.
6. **없는 목소리는 말없이 기본 목소리로 바뀐다**: `voices.settings()`의 문서화된 동작이다. `voicebank.json`이 깨지거나 참조 음성이 없으면 강의 전체가 Supertonic으로 만들어지고, 다른 강의가 모두 "옛 목소리"로 보인다.
7. **`lesson.json`에 아무도 읽지 않는 필드가 있다**: `goals`, `paper`, 장면의 `sub`와 `sources`. 플레이어는 출처를 보여 주지 않는다(장면 안의 `.srcnote`만 보인다). CLAUDE.md 원칙 5와 견줘 볼 일이다.
8. **개발 폴더의 `data/`는 운영 데이터다**: 개발 서버와 도구가 실제 강의를 고친다. 시험은 `PERIPATO_DATA`와 `PERIPATO_SETTINGS`로 임시 폴더를 가리켜야 한다.
9. **`studio/CLAUDE.md`는 서버가 `claude -p`를 돌린다고 적는다**: 그 서버 코드는 아직 없다(Phase 1). 지금 포장은 사람이나 세션이 명령으로 한다.
10. **`engines.json`의 Supertonic 목소리는 4개, `voices.py`의 기본 목록은 6개다**: 파일이 있으면 파일이 이긴다.

## 검토했지만 뺀 것

- **`app.js`를 지금 파일 여러 개로 쪼개기**: 뜨겁지만 최근 변경 8번이 모두 한 화면 안에서 끝났다. 질문 패널이 올 때 한다.
- **`ttsbase.make_app` 108줄, `lint` 75줄, `audition.main` 67줄**: 길지만 한 가지 일을 하고 잘 안 바뀐다.
- **`design/*.html` 시안과 `design/assets/` 삭제**: 실제 재생 경로는 아니지만 CLAUDE.md가 시안으로 정해 두었다. 스킬이 가리키는 부분만 정리한다(A2).
- **강의 유형 목록 네 곳(`lesson.py`, `build.py`, `app.js`, CSS)**: 유형은 네 개로 고정돼 있다. 다섯 번째 유형을 넣을 계획이 없다.
- **`requirements.txt` 두 벌**: `uv.lock`에서 내보내는 것이고 배포가 쓴다.

## 건강함, 유지

- **오디오가 시계다**: 장면, 단계, 자막을 모두 `audio.currentTime`에서 구한다(`app.js`). 탐색, 배속, 화면 끄기에 따로 맞출 상태가 없다.
- **포장이 끝난 뒤에 바꿔치기한다**: 새 오디오와 `lesson.json`을 옆에 만들고 마지막에 함께 바꾼다(`package.py`). 다시 만드는 동안 옛 강의가 그대로 재생된다. 설정 파일도 같은 방식으로 쓴다.
- **템플릿 원본이 한 곳이다**: `src/<유형>.html`. 빌드가 `@when` 누락과 이름 중복을 막는다.
- **TTS 엔진 껍데기**: 지연 적재, 유휴 해제, 한 번에 하나만 합성.
- **파일을 내주는 경로가 범위를 지킨다**: 강의 폴더에서는 `scenes/`와 `build/`만 나간다(확인: `outline.json` 404, `../settings.json` 404).
- **화면 주소가 내용 해시를 갖는다**: 배포하면 폰이 새 `app.js`를 받는다.

## 결정 기록 갱신 제안

- SPEC 5.5: "테마 덱은 생성물이라 커밋하지 않는다. `setup-dev.sh`와 배포의 `server/setup.sh`가 만든다" (A3).
- SPEC 5.5: "강의 형식 규칙(발음 치환, 퀴즈 검증)은 `studio/tools/lesson.py` 한 곳에 둔다. 서버가 불러 쓴다" (A1).
- CLAUDE.md 7장: 확인 명령에 `python -m unittest discover -s tests`를 더한다 (A4).

## 프로젝트 원칙과 부딪히는 제안 (사람이 정할 것)

- **강의 폴더의 스킬 복사본** (알아 둠 5번): CLAUDE.md 2장은 강의 폴더를 만들 때 스킬을 복사한다고 정했다. 복사 대신 저장소의 스킬을 가리키면 옛 규칙이 남지 않는다. 다만 강의 폴더가 "그때의 규칙"을 스스로 갖고 있다는 장점이 사라진다. 추천: 지금은 그대로 두고, 옛 강의를 다시 고칠 일이 생길 때 정한다.
