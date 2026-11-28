# Peripato 심화 조사 09: 유튜브 조사 단계 드라이런 결과 및 최종 프롬프트 템플릿

> **실행일**: 2026-11-28 | **대상**: `paper-review` — *Diffusion Policy* (`arXiv:2303.04137`) | **결과물**: [youtube_research.json](file:///home/ian/work/Peripato/data/_dryrun/diffusion-policy/sources/youtube_research.json)

---

## 1. 드라이런 소요 시간 및 결과 요약

| 단계 | 실제 소요 | 결과 |
| :--- | :---: | :--- |
| 1. 바이너리 확인 + 3개 쿼리 후보 탐색 (`--flat-playlist`) | **3.8초** | 고유 후보 12편 확보 |
| 2. 메타·챕터·자막 추출 (1차 3편 + 429 대응 재시도·백업 2편) | **14.1초** | 최종 3편 확정 (`yt-dlp-sub` 2편 + `yt-dlp-chapters` 1편) |
| 3. 자막 파싱·임시 파일 삭제 + JSON 작성 | **~15초** | `yt_tmp/` 삭제 확인, 스키마 준수 저장 완료 |
| **합계** | **~33초** | 15분(900초) 예산 대비 여유 충분 |

---

## 2. 드라이런에서 잡힌 4가지 실전 문제와 템플릿 수정 사항

1. **`command -v yt-dlp` pyenv 심(shim) 함정**: `command -v yt-dlp`가 `/home/ian/.pyenv/shims/yt-dlp`를 반환했으나, 현재 활성 파이썬에 미설치 상태라 `--version` 실행이 실패했다. → **`command -v yt-dlp` 실행 가능 여부를 `--version`으로 검증하고, 실패 시 `~/.pyenv/versions/*/bin/yt-dlp` 폴백**하도록 템플릿에 명시.
2. **자막 병렬 요청 시 HTTP 429**: 3편을 병렬로 `--sub-lang "en-orig,en"`(영상당 2파일) 요청하자 YouTube timedtext에서 `HTTP Error 429`가 발생해 `.info.json`까지 함께 누락됐다. → **자막 다운로드는 순차 실행 + 단일 언어(`en-orig` 또는 `ko-orig`) + `--sleep-subtitles 2` + `--ignore-errors`**로 변경(429 시에도 챕터 메타만은 확보해 `yt-dlp-chapters`로 폴백).
3. **YouTube 내 NotebookLM AI 팟캐스트 혼입**: 후보 `NjeOF1Yq0Ms`(13분, 조회수 5천, 10챕터)의 자막을 열어 보니 NotebookLM 자동 생성 팟캐스트였다. → **선정 기준에 "AI 자동 생성 팟캐스트 의심 영상 제외, 실제 연구자·교육자·저자 발표 우선"** 규칙 추가.
4. **신규 고품질 저조회수 영상 구제**: `Hidden State`(`SChZJ8FwKF8`, 6일 전 게시, 112회)는 조회수는 낮으나 "에너지 골짜기 비유"·"Octo/π0 계보 연결" 등 설명 품질이 탁월했다. → 조회수 하한을 경직 적용하지 않고 **챕터·자막 품질 및 최근 게시(30일 이내) 예외**를 허용.

---

## 3. Claude 결정에 대한 의견

- **부분 보완 의견 (결정 #3 `command -v yt-dlp`만, 나머지 전면 동의)**:
  1. 드라이런에서 `command -v yt-dlp`가 pyenv shim을 반환해 실행 실패(`pyenv: yt-dlp: command not found`)하는 문제가 실제로 재현되었습니다.
  2. 따라서 `yt-dlp` 탐색 규칙은 `"command -v yt-dlp 확인 후 --version 실패 시 ~/.pyenv/versions/*/bin/yt-dlp 폴백"`으로 한 줄 보강하는 것을 제안합니다.
  3. 그 외 결정(15분 예산, 1회 재시도+실패 시 아웃라인 승인 화면 표시, `studio/CLAUDE.md` 청취자 정보 일원화, `gemini-4-neon-medium`)은 모두 **동의**합니다.

---

## 4. 최종 프롬프트 템플릿 (생성용 Claude → `agy -p` 호출용)

```text
[Peripato 유튜브 자료조사 요청]
- 강의 유형: {lecture_type}   # paper-review | lineage | theory | stack | kids
- 주제 / 논문: {topic_or_paper_title} (arXiv: {arxiv_id_or_none})
- 청취자: {audience}          # studio/CLAUDE.md 청취자 정보 전달
- 출력 파일: {lesson_dir}/sources/youtube_research.json

규칙:
1. 도구 탐색 (신규 프로그램 설치 금지):
   - yt-dlp: `YTDLP=$(command -v yt-dlp)` 후 `$YTDLP --version`이 실패하면 `~/.pyenv/versions/*/bin/yt-dlp` 중 최신을 사용한다.
   - node: `NODE=$(command -v node)` (있으면 `--js-runtimes node:$NODE` 전달).
2. 유형별 조사 전략:
   - 성인 유형(paper-review, lineage, theory, stack): 검색어 2~3개로 `--flat-playlist --dump-json "ytsearch5:<쿼리>"` 후보를 모은 뒤, **저자 발표·연구자·신뢰 교육 채널** 중심으로 2~3편(최대 4편)을 선정한다. **NotebookLM 등 AI 자동 생성 팟캐스트 업로드 영상은 제외**한다.
   - 아이 강의(kids): 유튜브 COPPA 차단으로 `yt-dlp`가 `This video is not available`을 반환하면 즉시 웹 검색(NCETM, BBC BlocksUniverse, EBS 한글이야호/호기심딱지, 언어치료 SLP 가이드, 비-COPPA 교사 해설)으로 전환한다.
3. 메타·자막 추출 (429 방지):
   - 선정 영상은 **순차 실행**하며 `--skip-download --no-playlist --ignore-errors --sleep-subtitles 2 --write-info-json --write-sub --write-auto-sub --sub-lang "{primary_lang}" --sub-format json3`로 임시 폴더(`sources/yt_tmp/`)에 받는다(영상 다운로드·Whisper 전사 금지).
   - 자막이 429 또는 미제공이면 `.info.json` 챕터·설명만 활용해 `verified_via: "yt-dlp-chapters"`로 기록한다.
   - 파싱이 끝나면 **`sources/yt_tmp/` 임시 파일은 반드시 삭제**한다.
4. 저작권·사실 구분:
   - 자막 문장·유행어·슬라이드 그림 복제 금지. 설명 순서(타임스탬프), 비유/장난감 반례, 오개념 포인트, HTML/SVG로 새로 구현할 시각화 패턴 아이디어만 추상화한다.
   - `verified_via`(`yt-dlp-sub` | `yt-dlp-chapters` | `web-guide`)로 확인 수준을 명시한다.
5. 실패·시간 예산 (총 900초):
   - 전체 실패 시 1회 재시도하고, 그래도 실패하면 `{"status": "failed", "reason": "..."}`를 출력 파일에 저장해 아웃라인 승인 화면에 표시되도록 한다.
6. 결과는 지정 JSON 스키마(`schema_version: "1.0"`)로 `{lesson_dir}/sources/youtube_research.json`에 저장하고, 응답 본문에는 파일 경로·소요 시간·핵심 인사이트 3줄만 출력한다.
```
