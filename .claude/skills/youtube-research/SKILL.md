---
name: youtube-research
description: Peripato 강의의 자료조사 단계에서, 같은 주제를 이미 잘 설명한 영상이 있어 새 지식이 필요할 때 쓴다(사용자가 직접 만든 시스템을 설명하는 강의는 생략). 별도 Claude 세션(claude -p, sonnet)을 백그라운드로 띄워 유튜브에서 같은 주제를 잘 설명·시각화한 영상을 조사하고, 설명 순서·비유·오개념·시각화 패턴을 sources/youtube_research.json으로 받는다. 1차 원천 조사와 병렬로 돌린다.
---

# 유튜브 조사 (Claude 헤드리스 세션)

요즘 유튜브에는 논문·이론을 강의하거나 시각화한 좋은 영상이 많다. **무엇을 어떤 순서로 설명하는지, 어떤 비유를 쓰는지, 어떻게 시각화하는지**를 참고해 강의 품질을 높인다. 사실·수치·수식·코드의 근거는 쓰지 않는다 — 그것은 1차 원천(논문, 공식 코드, 교재, 공식 문서, 교육과정)에서만 가져온다.

## 1. 언제·어떻게 부르나

- **새 지식이 필요한 강의에서만 한다** (사용자 결정, 2026-12-04). 논문·이론·외부 도구처럼 설명 순서·비유·오해를 남에게서 배울 것이 있으면 1차 원천 조사를 시작하면서 백그라운드로 함께 띄운다.
- **생략하는 경우**: 사용자가 직접 만든 시스템(Murmur, Peripato 등)을 설명하는 강의처럼 저장소·문서만 보면 되는 강의. 생략하면 `sources/index.json`에 `youtube_session: null`과 `youtube_skipped: "이유"`를 남기고, `youtube_research.json`은 만들지 않으며, `outline.json`의 `warnings`에는 아무것도 넣지 않는다(실패가 아니다). 애매하면 사용자에게 묻는다.
- 실행 방식은 **별도 Claude 헤드리스 세션**(`claude -p`)이다. 처음에는 antigravity(Gemini)에 맡겼지만, Gemini가 유튜브를 Claude보다 꼭 잘 보는 것은 아니어서 Claude로 바꿨다 (사용자 지시, 2026-12-04).
- 명령 (bash 도구의 백그라운드 실행으로 띄우고, 끝나면 알림을 받는다):
  ```bash
  cd <강의 폴더>
  timeout 1200 claude -p "$(cat sources/youtube_prompt.txt)" \
    --model sonnet --output-format json --dangerously-skip-permissions \
    > sources/youtube_claude.json 2> sources/youtube_claude.err
  ```
- 왜 서브에이전트(Agent 도구)가 아니라 `claude -p`인가:
  - 시간 상한(`timeout`)·종료 코드·결과 JSON(`is_error`, `session_id`)이 분명해서 아래 실패 처리를 그대로 쓸 수 있다.
  - 강의를 만드는 세션이 대화형이든 헤드리스(`claude -p`)든, 나중에 서버 작업자가 띄우든 똑같이 동작한다.
  - 모델을 `sonnet`으로 고정한다. 조사·요약에는 충분하고, 강의를 쓰는 본 세션의 사용량을 아낀다.
  - 조사 과정이 별도 세션으로 남아 `claude -r <session_id>`로 다시 열어 볼 수 있다.
  - `claude` 명령을 쓸 수 없는 환경이면 같은 프롬프트를 Agent 도구(model: sonnet, 백그라운드)로 넘긴다. 이때는 `session_id` 대신 "agent"라고 적는다.
- 프롬프트는 아래 템플릿을 채워 `sources/youtube_prompt.txt`로 저장한 뒤 넘긴다.
- 시간 상한 20분 (시험 실행 2026-12-04, 칼만 필터: 영상 3편 자막 확인까지 약 2분·10턴. Gemini 때는 약 14분). 실패(종료 코드 ≠ 0, JSON 없음, `is_error` == true, `youtube_research.json` 없음 또는 `status` == failed)면 **한 번 다시** 부른다. `partial`은 유효한 결과로 쓴다. 그래도 실패면 `youtube_research.json`에 `{"status": "failed", "reason": "…"}`를 남기고 진행하되, `outline.json`의 `warnings`에 "유튜브 조사 실패: 이유"를 넣는다 (아웃라인 승인 화면에 표시됨).
- 결과 JSON의 `session_id`를 `sources/index.json`에 적는다(`youtube_session`). 사용자가 `claude -r <id>`로 조사 과정을 열어 볼 수 있다.

## 2. 프롬프트 템플릿

```text
[Peripato 유튜브 자료조사]
- 강의 유형: {paper-review | lineage | theory | stack}
- 주제: {주제 또는 논문 제목} (arXiv: {id 또는 없음})
- 청취자: 교수·연구실 (운전 중 귀로 + 집에서 화면)
- 검색어 후보: {아래 3절 규칙으로 만든 2~3개}
- 저장: {강의 폴더}/sources/youtube_research.json (아래 스키마)

규칙:
1. 유튜브에서 이 주제를 잘 설명한 영상 2~3편(최대 4편)을 고른다. 고르는 기준: 채널 신뢰도(저자 발표·연구자·교육자 우선), 챕터·원어 자막 유무, 조회수, 최신성·적정 길이. 조회수가 낮아도 30일 이내 게시에 설명 품질이 좋으면 허용. 3분 미만 쇼츠·과장형 요약은 많아야 1편. **NotebookLM 등 AI 자동 생성 팟캐스트 영상은 제외**(자막을 열어 확인).
2. 도구(설치 금지): Peripato 개발 환경 /home/ian/work/Peripato/.venv/bin 을 PATH 앞에 둔다 (yt-dlp·ffmpeg가 있다). 없으면 YTDLP=$(command -v yt-dlp); `$YTDLP --version`이 실패하면(pyenv shim) ~/.pyenv/versions/*/bin/yt-dlp 중 최신. 모든 yt-dlp 호출에 --js-runtimes node 를 붙인다 (JS 챌린지).
   후보: $YTDLP --flat-playlist --dump-json --no-warnings "ytsearch5:<검색어>"
   선정 영상은 **한 편씩 순차로** (병렬 요청은 429): $YTDLP --skip-download --no-playlist --ignore-errors --sleep-subtitles 2 \
     --write-info-json --write-sub --write-auto-sub --sub-lang "<언어 하나: en 또는 ko>" --sub-format json3 \
     -o "sources/yt_tmp/%(id)s.%(ext)s" <URL>
   자막이 없거나 429면 챕터·설명란만 쓰고(verified_via: yt-dlp-chapters), 둘 다 없으면 다른 영상으로 넘어간다.
   아동용(COPPA) 영상이 막히면 재시도하지 말고 웹 검색(교사용 가이드·방송사 교육 자료)으로 바꾼다.
   화면 확인(선택, ffmpeg가 있을 때): 시각화가 핵심인 영상 1~2편은 시각화 구간만 저화질로 받아 프레임을 보고 패턴을 확인한다.
     영상+음성이 합쳐진 저화질 형식은 없을 때가 많아 따로 받아 ffmpeg로 합친다(위 -f). 그래도 막히면 프레임은 건너뛰고 status를 partial로 둔다(시험 실행에서 실제로 막혔다).
     $YTDLP -f "bv*[height<=480]+ba/b[height<=480]" --download-sections "*<시작>-<끝>" -o "sources/yt_tmp/%(id)s.%(ext)s" <URL>
     ffmpeg -i <파일> -vf "select='gt(scene,0.3)',scale=640:-1" -vsync vfr sources/yt_tmp/<id>_%03d.jpg
     프레임은 Read 도구로 직접 본다. 이렇게 확인한 패턴은 verified_via: yt-dlp-frames. 영상 파일은 끝나면 지운다.
3. 영상마다 추출: 구성 순서(타임스탬프), 첫 1분의 도입 방식(훅·장난감 반례), 비유, 청취자가 헷갈리는 지점과 푸는 방법, 시각화 기법(무엇을 어떻게 움직이나)과 Peripato에서 HTML/SVG 단계 애니메이션으로 새로 만들 힌트(concept-viz 스킬의 패턴 번호가 맞으면 함께 적는다), 가져올 것 / 피할 것.
   - **움직임 칸**: 시각화 패턴마다 `motion`을 채운다 — 무엇이 움직이나(what), 어떻게(how: 이동·그려짐·쌓임·흐려짐·교차·수렴), 길이(dur_s, 프레임으로 잰 어림), 박자(beat: 대사의 어느 말에 맞춰 시작하나), 근거 구간(t_range), 가장 가까운 처방(rx, 맞는 것이 없으면 null). 움직임은 정지 프레임 한두 장으로는 안 보인다: 그 구간을 1초에 4장 정도로 뽑아 본다(`-vf "fps=4,scale=640:-1"`). 처방 id: focus-shift flash-value highlighter growing-pipeline data-move rail-travel pass-through fan-out instead-of fix-in-place step-aside one-side-grows scan-cursor repeat-count param-motion unroll-loop linked-gauges bars-plateau ghost-to-solid metaphor-swap metaphor-pills code-to-figure clause-reading filling-output running-ledger card-fold process zoom-in-out evidence-zoom
   - 어떤 움직임을 **그대로 따라 만들어야** 하면(시각·길이·곡선까지) 이 조사로 끝내지 말고 `concept-viz/references/motion-reference.md` 절차로 그 구간을 잰다.
4. 저작권: 자막 문장·채널 말투·그림을 옮기지 않는다. 구조·아이디어만 요약한다. 영상에서 본 수치·주장은 적더라도 "원문 확인 필요"로 표시한다.
5. 확인한 것(자막·챕터·프레임으로 확인)과 추정(화면 연출 추측)을 verified_via로 나눈다.
6. 끝나면 sources/yt_tmp/를 지운다. JSON의 요약 키 이름은 반드시 `synthesis`. 응답에는 저장 경로·걸린 시간·핵심 3줄만.
```

## 3. 검색어 만들기 (유형별)

| 유형 | 검색어 (우선순위) | 먼저 볼 채널 (힌트) |
|---|---|---|
| 논문 리뷰 | `"{논문명}" paper explained` / `"{약칭}" architecture math code` / `"{저자}" "{논문명}"` (저자 발표 영상) | Umar Jamil, Yannic Kilcher, AI Coffee Break, Outlier, Jia-Bin Huang, Welch Labs, 저자 학회 발표 |
| 논문 계보 | `"{주제}" evolution explained` / `"{A}" vs "{B}" explained` / `"{주제}" overview` | Welch Labs, AI Coffee Break, Andrej Karpathy, 3Blue1Brown, Computerphile |
| 원천 이론 | `"{개념}" visually explained` / `"{개념}" clearly explained` / `"{분야}" lecture "{개념}"` | 3Blue1Brown, StatQuest, Steve Brunton, Cyrill Stachniss, Karpathy |
| 기술 스택 | `"{도구}" concepts overview` / `"{도구}" vs "{대안}"` / `"{도구}" tutorial` (긴 강좌는 개념 챕터만) | Karpathy, TechWorld with Nana, ByteByteGo, 공식 채널 |

## 4. 결과 스키마 (`sources/youtube_research.json`)

```json
{
  "schema_version": "1.1",
  "checked_date": "YYYY-MM-DD",
  "lecture_type": "paper-review",
  "topic": "…",
  "queries_used": ["…"],
  "status": "ok | partial | failed",
  "reason": "",
  "videos": [{
    "url": "…", "channel": "…", "title": "…", "duration_sec": 0, "view_count": 0, "upload_date": "YYYY-MM-DD",
    "verified_via": "yt-dlp-sub | yt-dlp-chapters | yt-dlp-frames | web-guide",
    "chapters": [{"t": "01:10", "title": "…"}],
    "explanation": {"hook_or_toy_example": "…", "analogies": ["…"], "misconceptions": ["…"], "order": "…"},
    "visual_patterns": [{"pattern": "…", "t": "29:02", "peripato_hint": "…",
      "motion": {"what": "…", "how": "…", "dur_s": 1.5, "beat": "…", "t_range": "29:02–29:06",
                 "rx": "data-move", "verified_via": "yt-dlp-frames | yt-dlp-sub | 추정"}}],
    "adopt": ["…"], "avoid": ["…"]
  }],
  "synthesis": {
    "toy_example": "…", "analogies": ["…"], "misconceptions_to_clarify": ["…"],
    "visual_patterns": ["…"], "order_suggestion": "…",
    "motions": [{"concept": "…", "rx": "…", "how": "…", "dur_s": 1.5, "from": "<영상 url>?t=<초>"}]
  }
}
```

## 5. 결과 쓰는 법 (생성용 Claude)

- `synthesis`를 `notes.md`의 "유튜브 참고" 절에 옮기고, 아웃라인을 짤 때 **도입 장면의 훅·장난감 반례**, **비유**, **오해 바로잡기 대사**, **시각화 패턴 선택**에 반영한다.
- `synthesis.motions`는 `outline.json` 장면의 `motion` 처방을 고를 때 본다. 받아들인 움직임은 그 장면에 `"motion_from": "<영상 url>?t=<초>"`를 적어 근거를 남긴다. 수치(`dur_s`)는 어림이므로 concept-viz 6.1의 범위 안에서만 따른다.
- 이미 조사가 있는 시리즈의 다음 편이면 처음부터 다시 하지 않는다. 움직임만 모자라면 움직임만 보는 짧은 조사(영상 2–3편)를 같은 스키마로 `sources/youtube_motion_epNN.json`에 받고, 그 `videos`와 `synthesis.motions`를 `youtube_research.json`에 덧붙인다(영상마다 `"episode": "NN"`).
- 받아들이지 않은 제안은 이유를 한 줄 적는다 (예: "유튜브 영상의 수치는 원문 표와 달라 쓰지 않음").
- 강의 화면·대사에 유튜브 영상의 문장·그림을 그대로 쓰지 않는다. 출처 탭에는 "설명 구성 참고: 채널명, 영상 제목"을 남긴다.
- 조사 근거: `/home/ian/work/Peripato/research/14_youtube_research_step.md` (이 단계의 설계와 시험 실행, 결과 예시 `data/_dryrun/diffusion-policy/sources/youtube_research.json`), `12_lecture_structure.md` (유형별 우수 사례에서 뽑은 구성·대본), `13_visualization_motion.md` (시각화 패턴과 움직임).
