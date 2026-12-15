# Peripato 심화 조사 종합 정리

> **조사일**: 2026-11-28  
> **조사 대상**: 사용자가 확정한 8가지 아키텍처 결정(Headless `claude -p` 구독 계정, 로컬 오픈소스 TTS, 사후 강제 정렬, 실시간 HTML 패키지 `window.scene.seek(t)`, Tailnet 웹 앱, 강의 폴더+SQLite, arXiv LaTeX/코드 대조, 맥락 패키지+`--resume` Q&A) 및 서버 환경(`bear`, RTX 2080 Ti 11GB × 2) 기준 심화 조사.  
> **원칙**: 각 세부 문서는 **결론 선배치**, **출처 URL·확인 날짜(2026-11-28)**, **확인한 사실 vs 추정 구분**, 미확인 사항 **"확인 못함"** 표기를 준수했습니다.

---

## 목차

| 파일 | 주제 |
| :--- | :--- |
| [00_broad_survey.md](00_broad_survey.md) | 1차 광범위 조사 (유튜브 기반 AI 강의 영상 제작 전반) |
| [01_tts.md](01_tts.md) | 2인 대화형 장편 한국어 로컬 TTS (RTX 2080 Ti 11GB 기준) |
| [02_forced_alignment.md](02_forced_alignment.md) | 한국어+영어 혼합 대본 사후 강제 정렬 |
| [03_claude_headless.md](03_claude_headless.md) | 구독 계정(Ultra/Max) `claude -p` 자동화·약관·실패 복구 |
| [04_paper_code_pipeline.md](04_paper_code_pipeline.md) | 논문→코드 추적, 모델 구조도, 계보 조사, 리뷰 형식 |
| [05_lecture_formats.md](05_lecture_formats.md) | 2인 교육 오디오 대본 설계 & 만 4·6세 교육 영상 설계 |
| [06_web_app.md](06_web_app.md) | Tailnet 웹 앱, 신원/기기 식별, 모바일 백그라운드 오디오·PWA, 유튜브형 UI |
| [12_lecture_structure.md](12_lecture_structure.md) | 강의 구성 순서, 유형별 대표 기법, 감초 파토의 역할, 귀로만 들어도 이해되는 대본 (2026-12-16 정리) |
| [13_visualization_motion.md](13_visualization_motion.md) | 개념 그림 패턴, 움직임 처방과 수치, 도구 비교, 예시 영상 재현 절차, 앞으로 할 세 단계 (2026-12-16 정리) |
| [14_youtube_research_step.md](14_youtube_research_step.md) | 강의 자료조사의 유튜브 조사 단계: 누가·언제·무엇을, 운영 규칙, 저작권 (2026-12-16 정리) |

- 07–11(2026-11-28 ~ 12-15의 날짜별 조사 기록)은 12–14로 주제별로 다시 쓰고 지웠다. 옛 내용은 git 기록에 있다.
- 12–14는 문서마다 맨 앞에 "지금 유효한 결정", 맨 끝에 "바뀐 결정"이 있다.

---

## 주제별 결론 (각 3줄 요약)

### 1. 로컬 한국어 TTS — [01_tts.md](01_tts.md)
1. **주력 1순위는 이미 `bear` GPU 1(VRAM 7.6GB, RTF ≈ 0.8)에서 구동 검증된 Fish Audio S2 Pro(GGUF Q8_0)**이며, 네이티브 다화자 태그·감정/비언어 태그·제로샷 클로닝(강의자·감초 학생·아이용 밝은 목소리)을 모두 만족하고 tailnet 비상업 공유 라이선스에 부합한다.
2. **2순위(초안·폴백·대조군)는 CPU로 도는 Supertonic 3(RAM 0.6GB, 포트 8713)**이며, Murmur의 숫자·단위·연구실 영어 용어 100개 전처리 스크립트를 그대로 재활용하되 아이용 클로닝 한계를 감안해 Phase 0 블라인드 청취 테스트로 최종 확정한다.
3. Dia/VibeVoice는 한국어 미지원·실험 단계로 탈락이며, 장편 대화 특화 오픈소스(MOSS-TTSD v1.0, Higgs Audio v3, ZONOS3-Mini)는 11GB VRAM 제약이 있어 추후 RTX 3090(24GB) 이전 시 재평가 대상으로 둔다.

### 2. 한영 혼합 사후 강제 정렬 — [02_forced_alignment.md](02_forced_alignment.md)
1. **문장(발화) 단위로 TTS를 분할 생성하면 문장 경계는 WAV 길이(+패딩) 누적합으로 오차 0ms 확정**되므로, 강제 정렬은 문장 내부 키워드·수식 하이라이트 큐가 있는 문장에 한해 문장별로 개별 실행하는 것이 드리프트 방지와 캐시 재사용에 가장 유리하다.
2. 정렬 입력에는 원문이 아니라 **TTS에 실제로 넘긴 발음 사전 치환 텍스트(한글 표기)**를 넣고 `원문 큐 ↔ 치환 단어` 매핑 테이블로 역매핑해야 영문·약어 OOV 탈락(`PPO` vs `피피오`)을 원천 차단할 수 있다.
3. **Phase 0는 추가 VRAM 0GB로 기존 Murmur STT(`faster-whisper large-v3-turbo`, 포트 8701)의 `word_timestamps=True` + 퍼지 매칭**으로 시작하고, 고도화 단계에서 **WhisperX `whisperx.align()` 단독 모듈(`kresnik/wav2vec2-large-xlsr-korean`, Apache 2.0)**(또는 비영리 한정 `ctc-forced-aligner` MMS)로 전환한다.

### 3. 구독 계정 `claude -p` 자동화 — [03_claude_headless.md](03_claude_headless.md)
1. **가장 중요한 정책 경계**: 본인이 생성한 **정적 강의 산출물을 tailnet 학생/연구실에 열람 공유**하는 것은 리스크가 낮으나, **타인이 웹 UI로 본인 구독 계정의 생성·Q&A를 직접 호출**하면 Anthropic Consumer Terms 및 Claude Code 약관(계정 공유·대리 라우팅 금지) 위반 위험이 매우 높으므로 타인용 동적 호출은 반드시 `ANTHROPIC_API_KEY`로 분리해야 한다.
2. 구독 계정으로 Headless 실행 시 **`--bare` 플래그는 OAuth를 무시하므로 절대 사용 금지**이며, 표준 `claude -p`에 `--output-format stream-json --verbose --include-partial-messages`, `--json-schema`, `--permission-prompts none`, `--allowedTools`, `--max-turns`, `--max-budget-usd`를 조합하고 Q&A "깊게 파기"는 `--resume <id> --fork-session`으로 원본 세션을 보존한다.
3. Claude Code는 파일시스템 잠금이 없으므로 강의·장면별 **독립 작업 디렉터리 격리**와 **외부 오케스트레이터 기반 파일 체크포인트(개요→장면별 생성→통합)**가 필수이며, 구독 한도 도달 시 즉시 재시도 대신 리셋 시각까지 큐를 일시 정지한다.

### 4. 논문·코드 분석, 구조도, 계보, 리뷰 형식 — [04_paper_code_pipeline.md](04_paper_code_pipeline.md)
1. **공식 GitHub 탐색**은 `paperswithcode.com` 종료(2025-07) 이후 HF 팀이 부활시킨 **`paperswithcode.co` API + HF Daily Papers API → arXiv `.tex`/comment 링크 추출 → GitHub Search API** 3단 폴백으로 자동화하고, 논문 원문은 `arxiv.org/e-print/{id}`(3초/1회 준수) LaTeX 우선 + 비-arXiv PDF는 Marker/IBM Docling을 쓴다.
2. **정확한 모델 구조도**는 논문 그림·공식 코드(AST 정적 분석)·참조 백본 레포를 교차 검증해 텐서 shape와 논문-코드 불일치까지 담은 **Architecture IR(JSON)**을 먼저 생성한 뒤, `window.scene.seek(t)`와 완벽히 맞물리는 **인라인 SVG + GSAP (`paused: true` → `tl.seek(t, true)`) + KaTeX/MathJax**로 렌더링한다(개요/계보 DAG는 D2 보조).
3. **논문 계보 조사**는 **OpenAlex API**(무료 키 30 RPS)로 서베이 시드와 1-hop 인용망을 수집하고 **Semantic Scholar Graph API**의 `isInfluential`·`intents(methodology/result)`로 핵심 계보만 추려 시간순 DAG를 구성하며, 리뷰는 표준 6단계(문제 정의→Contribution→구현[모델·데이터·손실·학습]→실험/Ablation→한계→코드/레퍼런스)로 고정한다.

### 5. 2인 교육 오디오 & 만 4·6세 아이용 영상 — [05_lecture_formats.md](05_lecture_formats.md)
1. **성인 2인 오디오**는 시각 의존 표현("이 그림에서 보듯이")을 금지하고 신호어·3~5분 주기 요약·청각적 심상으로 오디오 단독 완결성을 확보하며, 보조 화자(추정 비율 20~25%)는 오개념 대변·비유 번역·주제 직결 유머만 담당하고 주제 무관 잡담(유혹적 세부사항, $g=-0.33$)을 금지한다.
2. **아이용 영상(만 4·6세)**은 WHO/AAP 권고(4세 하루 1시간 이내·동반 시청)와 Lillard & Peterson(2011) 근거에 따라 **컷 전환 최소 20~34초 이상**(빠른 편집 금지), 1편 길이 4세 3~6분 / 6세 6~10분, *Blue's Clues* 연구 기반 **질문 후 4~5초 멈춤(pause-and-wait)**과 주 3~5회 반복 시청 구조를 적용한다.
3. **누리과정 ↔ 2022 개정 초1 교육과정**을 기존 오리지널 캐릭터(**방글이·칙칙이·찌릿이**)에 매핑하고, 형제 동시 시청 시 **2단 구조(공통 4~5분 + 첫째 심화 2.5~3분)**로 연령 차이를 흡수한다.

### 6. Tailnet 웹 앱, 권한·기기 관리, 모바일 오디오·UI — [06_web_app.md](06_web_app.md)
1. `tailscale serve`는 같은 tailnet 사용자와 외부 공유 노드 모두에 `Tailscale-User-Login`을 주입하므로 백엔드는 **루프백(`127.0.0.1`) 전용 바인딩**이 필수이며, 포트 접근 제어는 **Tailscale Grants**, 동적인 **재생목록 단위 공유 권한은 SQLite 앱 레벨 RBAC**으로 분리한다.
2. **기기별 시청 진도**는 오프라인 PWA 및 다중 프로필 대응을 위해 클라이언트 `IndexedDB`+`localStorage`의 **영구 UUID(`device_id`)를 주 키**로 쓰고, 온라인 시 `/localapi/v0/whois`의 `Node.Name`/`StableID`를 기기 별칭 메타데이터로 보조 매핑한다.
3. 안드로이드 Chrome 백그라운드 오디오는 **HTML `<audio>` + Media Session API**(차량 블루투스 AVRCP 버튼 매핑·잠금화면 제어)를 쓰며, Wake Lock은 불필요하고 `visibilitychange` 복귀 시 `window.scene.seek(audio.currentTime)`로 재동기화하며, 오프라인 캐시(오리진 최대 디스크 60%)는 **PWA 설치 + `navigator.storage.persist()`**로 퇴거를 방지한다. UI는 Piped/Invidious 레이아웃 + **Media Chrome(MIT)** 조합을 권장한다.


### 7. 강의 구성과 2인 대본 — [12_lecture_structure.md](12_lecture_structure.md)
1. 한 편은 깨지는 작은 예 → 전체 지도 → 작은 숫자로 원리 → 수식·코드 → 한계 순서로 간다.
2. 유형마다 대표 기법이 있다: 계보는 지표 하나로 꿰고, 이론은 작은 예 하나로 끝까지 가고, 스택은 버그 하나를 한 줄로 고친다.
3. 감초 파토는 20–25%이고, 오해 대신 말하기·비유로 바꿔 말하기·흐름 넘기기만 한다. 빈 맞장구와 사적 농담은 쓰지 않는다.

### 8. 장면의 그림과 움직임 — [13_visualization_motion.md](13_visualization_motion.md)
1. 엔진은 그대로 두고(HTML 장면 + 오디오 시계), 움직임 처방·박자·카메라를 더한다.
2. 움직임은 문장 시작 뒤 0.2–0.3초에 시작하고, 강의 하나에 빠르기 곡선 한 계열을 쓴다.
3. 예전 조사가 화면에 반영되지 않은 것은 이름이 두 벌이고 템플릿·검사가 움직임을 요구하지 않아서다. 다음 1단계에서 처방·이름 통일·검사·움직이는 템플릿을 함께 넣는다.

### 9. 유튜브 조사 단계 — [14_youtube_research_step.md](14_youtube_research_step.md)
1. 자료조사 때 따로 띄운 Claude 헤드리스 세션(sonnet)이 원문 조사와 동시에 돈다.
2. 설명 순서·비유·오해 지점·시각화 아이디어만 가져오고, 사실·수치는 원문에서만 가져온다.
3. 자막은 한 편씩 2초 간격, AI 자동 팟캐스트 제외, 시간 상한 20분, 실패하면 승인 화면에 경고.

---

## Peripato에 바로 반영할 결정 후보

### A. Phase 0 착수 전 즉시 반영 (아키텍처·정책 핵심)
1. **구독 계정 vs API 키 경계 명문화**:
   - 본인(오너)의 강의 생성·Q&A는 구독 `claude -p`로 실행하되, **학생·연구실(tailnet 공유 사용자)에게는 생성된 정적 강의·재생목록 열람만 기본 허용**하고, 향후 타인용 Q&A를 열 경우 `ANTHROPIC_API_KEY` 백엔드로 라우팅하도록 인터페이스 분리.
2. **TTS 2-Track + Phase 0 블라인드 청취 테스트**:
   - Murmur의 `Supertonic 3(8713)`과 `Fish Audio S2 Pro(8716)`를 모두 OpenAI 호환 엔드포인트로 연결해 두고, [01_tts.md](01_tts.md)의 표준 대본 3종(논문 개념·2인 맞장구·아이용)을 생성해 직접 청취 후 주력 엔진 확정.
3. **문장 분할 TTS + 발음 치환 텍스트 기반 정렬 파이프라인**:
   - 문장 경계는 WAV 길이 합산(오차 0ms)으로 확정하고, 문장 내부 큐가 있는 문장만 **발음 치환 텍스트**로 Phase 0(`faster-whisper` 8701) → 고도화(`whisperx.align()` `kresnik`) 정렬 적용.
4. **Tailscale Serve 보안 + 권한 이중 계층 + 하이브리드 `device_id`**:
   - FastAPI 서버 `127.0.0.1` 전용 바인딩, 태그된 클라이언트 차단, SQLite에 `playlists`, `playlist_shares(user_login, role)`, `watch_progress(user_login, device_id, lecture_id, position_sec)` 테이블 설계.
5. **모바일 백그라운드 재동기화 & 차량 블루투스 매핑 규약**:
   - `window.scene.seek(audio.currentTime)`를 `visibilitychange` 이벤트에 강제 연결, Media Session API 액션 핸들러 구현(차량별 `nexttrack` = 챕터 이동 vs 10초 이동 토글 옵션 포함), 다운로드 시 `navigator.storage.persist()` 호출.

### B. `studio/CLAUDE.md` 및 스킬에 바로 반영할 콘텐츠 규칙
6. **`claude -p` 실행 규약**:
   - `--bare` 금지, 강의/장면별 격리 디렉터리 실행, 개요(`--json-schema`) → 장면별 체크포인트 분할 생성, Q&A 기본 `--no-session-persistence` / "깊게 파기" `--resume <id> --fork-session`.
7. **논문·코드 분석 IR 및 시각화 규칙**:
   - `paperswithcode.co` + HF Daily Papers → arXiv `.tex` → GitHub 폴백으로 코드 확보 → **Architecture IR(JSON)** 생성(논문-코드 불일치 명시) → **인라인 SVG + GSAP(`paused: true`) + KaTeX**로 `seek(t)` 구현.
8. **대본 작성 가드레일 (성인 2인 / 아이용 분리)**:
   - 성인: 시각 의존 표현 금지, 보조 화자 20~25% 이내·주제 직결 개입만 허용, 3~5분 단위 요약.
   - 아이(만 4·6세): 컷 전환 최소 20~34초 이상, 질문 후 4~5초 멈춤(pause-and-wait), 방글이·칙칙이·찌릿이 캐릭터 + 형제 동시 시청 2단 구조(공통 4~5분 + 첫째 심화 2.5~3분).

### C. 추후 고도화 / RTX 3090 이전 시 검토 후보
9. **RTX 3090(24GB) 이전 시 TTS 업그레이드**: 장편 2인 대화 네이티브 모델인 **MOSS-TTSD v1.0(Apache 2.0)** 또는 **Higgs Audio v3** 벤치마크.
10. **정렬 정밀도 업그레이드**: Phase 0 `faster-whisper`에서 `whisperx.align()` (`kresnik/wav2vec2-large-xlsr-korean`) 단독 모듈로 교체.
