# Peripato 심화 조사 3: 구독(Max/Ultra) 계정으로 `claude -p` (Headless CLI) 자동 실행

> **조사 기준일**: 2026-11-28  
> **조사 범위**: Anthropic 공식 문서(`code.claude.com`, `support.claude.com`, `anthropic.com/legal`) 기준  
> **표기 원칙**: 공식 문서에서 직접 확인한 **확인한 사실**과 설계상 해석·권장인 **추정**을 명시적으로 구분하며, 공식 문서에 공개되지 않은 수치는 **확인 못함**으로 표기합니다.

---

## 0. 결론: 정책 리스크 및 권장 실행 패턴 요약

### 0-1. 정책(ToS) 리스크 판정 (가장 중요)

| 사용 시나리오 | 정책 리스크 | 근거 요약 (확인일: 2026-11-28) |
| :--- | :--- | :--- |
| **1인 본인 전용** — 본인 서버에서 미수정 공식 `claude -p` 실행 (본인 학습용 강의 생성·Q&A) | **중간 (조건부 허용 / 경계선)** | 공식 문서는 Pro/Max/Ultra OAuth가 공식 Claude Code의 "통상적 개인 사용(ordinary, individual usage)"용이라고 명시. 단, 웹 앱·서버 백그라운드 래핑은 자동화 정책 강화 시 제한될 수 있는 회색지대. |
| **본인이 생성한 정적 강의 결과물**을 tailnet 내 학생/연구실과 **열람만 공유** | **낮음** | 타인이 구독 계정 백엔드를 호출하지 않고 생성된 정적 파일(HTML/JSON/오디오 등)만 열람하는 구조. |
| **타인(tailnet 내 학생/연구실 소수)이** 웹 UI를 통해 **구독 계정 백엔드의 강의 생성·Q&A를 직접 트리거** | **매우 높음 (약관 위반 소지 명확)** | Consumer Terms는 타인에게 계정을 제공·공유하는 행위를 명시적으로 금지하며, Claude Code Legal 문서도 **제3자 앱·서비스가 최종 사용자 대신 구독 OAuth 자격 증명으로 요청을 라우팅·중개하는 행위를 금지**함. 계정 정지(ban) 위험. |

* **핵심 권고**:
  1. **1인 본인 전용 워크플로**에서는 구독 계정(특히 5시간 제한이 없는 **Ultra** 권장) + 공식 미수정 `claude` CLI로 운용하되, 서버 백그라운드 자동화가 언제든 정책상 막힐 수 있으므로 **`ANTHROPIC_API_KEY`로 즉시 전환 가능한 추상화 계층**을 처음부터 두어야 합니다.
  2. **학생/연구실 소수 공유**를 허용한다면, **(a) 정적 강의 열람만 공유**하거나, **(b) 타인이 트리거하는 Q&A/강의 생성 요청은 반드시 `ANTHROPIC_API_KEY`(API 과금)** 또는 **각 사용자가 본인 API 키/구독으로 인증**하도록 분리해야 합니다.

### 0-2. Peripato 권장 실행 패턴 요약

1. **인증 및 모드**:
   * 구독 계정 사용 시 **`--bare` 플래그 사용 금지** (`--bare`는 OAuth 자격 증명·키체인을 아예 읽지 않음).
   * Headless Linux 서버 인증은 로컬 브라우저에서 `claude setup-token`으로 장기 토큰(`CLAUDE_CODE_OAUTH_TOKEN`)을 발급하거나 `claude auth login` 원격 브라우저 흐름을 사용.
2. **장시간 강의 생성 (수~수십 분)**:
   * 단일 거대 `claude -p` 호출 대신 **외부 오케스트레이터(Python/Node) + 파일시스템 체크포인트**로 파이프라인을 분할(개요 `--json-schema` → 씬별 생성 → 검증).
   * 각 강의/씬은 **독립 작업 디렉터리**로 격리(Claude Code는 파일시스템 잠금을 제공하지 않음).
   * 실시간 진행률은 `--output-format stream-json --verbose --include-partial-messages --forward-subagent-text`로 파싱.
   * 안전장치로 `--max-turns`, `--permission-prompts none`, `--allowedTools` 조합, 필요 시 `--fallback-model` 설정.
3. **Q&A 및 "깊게 파기(Deep Dive)"**:
   * **기본 Q&A**: 매 질문마다 새 호출 + `--no-session-persistence`로 디스크 세션 누적 방지, 강의 컨텍스트 요약만 프롬프트로 주입.
   * **깊게 파기(Deep Dive)**: 강의 생성 또는 이전 Q&A의 `session_id`를 기반으로 **`--resume <session_id> --fork-session`**을 사용해 원본 세션을 오염시키지 않고 분기 세션에서 심화 대화 진행.
   * **동시 실행 서버에서는 `--continue` 사용 금지** (같은 디렉터리 최근 세션을 암묵적으로 잡아 충돌 위험) → 반드시 명시적 `--session-id` / `--resume <id>` 사용.

---

## 1. 구독 계정(Pro/Max/Ultra) 사용 한도 및 이용 정책(ToS)

### 1-1. 공식 문서상 사용량 제한 구조

#### 확인한 사실
* **통합 사용량 풀(Shared Pool)**: Claude Code는 별도의 토큰 풀이 없으며, `claude.ai`, Claude Desktop, 모바일 앱, Claude Code(터미널·IDE)가 **동일한 계정 사용량 풀**을 공유합니다. ([Claude Help Center — Use Claude Code with your Pro, Max, or Ultra plan](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan), 확인일: 2026-11-28)
* **이중 한도 구조**:
  1. **5시간 롤링 세션 한도 (5-hour rolling session limit)**: 첫 메시지 전송 시점부터 5시간 단위로 측정·리셋되는 단기 한도.
  2. **주간 한도 (Weekly limit)**: 계정에 지정된 요일·시각에 리셋되는 장기 총량 한도. ([Usage limit best practices](https://support.claude.com/en/articles/9797557-usage-limit-best-practices), 확인일: 2026-11-28)
* **요금제별 구조**:
  * **Pro ($20/월)**: 기본 유료 한도 (5시간 + 주간 한도 모두 적용).
  * **Max ($100/월, 구 Max 5x)**: Pro 대비 **5배** 사용량 (5시간 + 주간 한도 모두 적용).
  * **Ultra ($200/월, 구 Max 20x 개편)**: Pro 대비 **주간 10배** 사용량. **인증된(verified) Ultra 계정은 5시간 롤링 세션 한도가 완전히 제거**되어 주간 한도 내에서 연속 장시간 작업이 가능. ([Use Claude Code with your Pro, Max, or Ultra plan](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan), 확인일: 2026-11-28)
* **한도 확인 및 초과 시 옵션**:
  * 터미널에서 `/usage` (또는 `/cost`, `/stats`), 웹에서 **Settings > Usage**로 실시간 소진율과 리셋 시각 확인 가능.
  * 한도 소진 시 리셋까지 대기하거나, 추가 사용 크레딧(usage credits / pay-as-you-go)을 옵트인해 API 종량제 단가로 계속 실행 가능. ([Use Claude Code with your Pro, Max, or Ultra plan](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan), 확인일: 2026-11-28)
* **정확한 메시지 수 / 토큰 수 한도**: **확인 못함** — 공식 문서는 컨텍스트 길이, 파일 크기, 도구 호출 횟수, 사용 모델(Opus/Sonnet 등)에 따라 동적으로 소진된다고만 설명하며 고정 토큰·메시지 수치를 공개하지 않습니다. ([Usage limit best practices](https://support.claude.com/en/articles/9797557-usage-limit-best-practices), 확인일: 2026-11-28)

#### 추정
* Peripato처럼 강의 1편 생성에 수~수십 분 동안 다수의 도구 호출과 긴 컨텍스트가 누적되는 작업에서는, **Max 요금제의 5시간 세션 한도**가 강의 생성 도중(또는 연속 2~3편 생성 시) 걸릴 가능성이 높습니다. 장시간 배치 생성이 잦다면 5시간 한도가 없는 **Ultra 요금제**가 중단 빈도를 크게 줄여줄 것으로 추정됩니다.

---

### 1-2. 구독 OAuth 토큰 자동화·래핑 및 계정 공유에 대한 공식 정책 (2025~2026)

#### 확인한 사실
1. **구독 OAuth의 공식 허용 범위** ([Claude Code Docs — Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), 확인일: 2026-11-28):
   * *"Advertised usage limits for Pro, Max, and Ultra plans assume ordinary, individual usage of Claude Code and the Agent SDK."* (Pro/Max/Ultra의 안내 한도는 Claude Code 및 Agent SDK의 **통상적 개인 사용**을 전제함)
   * *"OAuth authentication is intended exclusively for purchasers of Claude Free, Pro, Max, Ultra, Team, and Enterprise subscription plans and is designed to support ordinary use of Claude Code and other native Anthropic applications."*
2. **제3자 앱·서비스·Agent SDK 래핑 금지** ([Claude Code Docs — Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), 확인일: 2026-11-28):
   * *"Developers building products or services that interact with Claude's capabilities, including those using the Agent SDK, should use API key authentication through Claude Console or a supported cloud provider."*
   * *"Anthropic does not permit third-party developers to offer Claude.ai login into their own applications, or to route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users. Moreover, developers may not collect, store, or intermediate Claude.ai credentials or session tokens — sign-in to a Claude account must complete through Anthropic's own flow."*
   * *"The Claude Code binary must not be modified... Customers may not pay for, resell, or intermediate Claude usage on their end users' behalf."*
3. **Consumer Terms of Service — 계정 공유 및 비인간 자동화 금지** ([Anthropic Consumer Terms of Service](https://www.anthropic.com/legal/consumer-terms), 확인일: 2026-11-28):
   * 계정 공유 금지: *"You may not share your Account login information, Anthropic API key, or Account credentials with anyone else. You also may not make your Account available to anyone else."*
   * 비인간/자동화 접근 제한: 공식 API 키나 Anthropic이 명시적으로 허용한 수단 외의 봇·스크립트 등 자동화된 수단으로 소비자 서비스에 접근하는 행위를 제한함.
4. **기술적 단속(2025~2026 강화 추세)**:
   * 구독 OAuth 토큰을 추출해 비공식 제3자 하네스/래퍼에 주입하는 행위는 서버 측 검증으로 차단(400/401 에러)되거나 계정 제재 대상이 됨. ([Claude Code Docs — Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), 확인일: 2026-11-28)

#### 추정 (Peripato 적용 시 리스크 분석)
* **1인 본인 전용 개인 서버**: 본인이 직접 설치한 **미수정 공식 `claude` 바이너리**로 본인만 접속하는 개인 도구에서 `claude -p`를 호출하는 것은 "통상적 개인 사용"에 가깝습니다. 다만 상시 구동 백그라운드 데몬이 대량의 무인 배치를 돌릴 경우 "ordinary, individual usage" 범위를 벗어난 것으로 감지될 위험은 완전히 0이 아닙니다.
* **tailnet 내 학생/연구실 소수 공유**: 소수·비상업적·사설망(tailnet)이라 하더라도, **타인이 웹 UI 버튼을 눌러 본인 구독 계정의 `claude -p`를 실행**하게 만들면 Consumer Terms의 **"make your Account available to anyone else"**와 Legal 문서의 **"route requests through ... plan credentials on behalf of their users"**에 정면으로 저촉될 위험이 매우 높습니다.
  * **안전한 분리 전략**:
    * 본인이 생성한 **정적 강의 산출물**(HTML, 슬라이드, 스크립트, 오디오 등)을 tailnet 구성원에게 읽기 전용으로 제공하는 것은 문제 소지가 낮음.
    * tailnet 구성원이 직접 트리거하는 **실시간 Q&A / 새 강의 생성**은 `ANTHROPIC_API_KEY` 기반 백엔드(또는 사용자별 자체 인증)로 라우팅하는 것을 강력히 권장합니다.

---

### 1-3. Headless Linux 서버에서의 구독 인증 방식

#### 확인한 사실
* **방법 A (`claude setup-token` + `CLAUDE_CODE_OAUTH_TOKEN`)**: 브라우저가 있는 로컬 머신에서 `claude setup-token`을 실행해 장기 OAuth 토큰(유효기간 1년, `sk-ant-oat01-...`)을 발급받은 뒤, Linux 서버 환경 변수 `CLAUDE_CODE_OAUTH_TOKEN`으로 설정. ([Claude Code Docs — Authentication](https://code.claude.com/docs/en/authentication), 확인일: 2026-11-28)
* **방법 B (`claude auth login` 원격 브라우저 흐름)**: 서버에서 `claude auth login` 실행 시 출력되는 OAuth URL을 로컬 브라우저에서 열어 로그인한 뒤 발급된 인증 코드를 서버 터미널에 붙여넣기. ([Claude Code Docs — Authentication](https://code.claude.com/docs/en/authentication), 확인일: 2026-11-28)
* **환경 변수 우선순위**: `ANTHROPIC_API_KEY`가 설정되어 있으면 구독 OAuth 로그인보다 **API 키가 우선 적용**됨. ([Claude Code Docs — Authentication](https://code.claude.com/docs/en/authentication), 확인일: 2026-11-28)
* **Linux 키링 주의**: GUI 키링 데몬(`gnome-keyring-daemon`, `kwalletd6` 등)이 없는 최소 Linux 서버에서는 자격 증명 저장 파일(`~/.claude/.credentials.json`) 권한(`chmod 600`) 관리 또는 `CLAUDE_CODE_OAUTH_TOKEN` 환경 변수 방식이 안정적임.

---

## 2. 동시 실행(Concurrency) 및 세션 관리

### 2-1. 같은 계정에서 여러 `claude -p` 병렬 실행

#### 확인한 사실
* **공식 동시 실행 프로세스 수 상한**: **확인 못함** — 공식 문서(`code.claude.com`, `support.claude.com`)에 구독 계정의 최대 동시 `claude -p` 프로세스 수 상한은 명시되어 있지 않습니다. (확인일: 2026-11-28)
* **독립 프로세스 + 공유 쿼터**: 여러 `claude -p` 프로세스를 동시에 실행하면 각각 독립된 OS 프로세스·컨텍스트로 동작하지만, **동일 계정의 5시간/주간 사용량 풀을 함께 소진**합니다. ([Use Claude Code with your Pro, Max, or Ultra plan](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan), 확인일: 2026-11-28)
* **파일시스템 동시성 잠금(Lock) 미제공**: Claude Code는 로컬 파일시스템에 대한 내장 동시성 락을 제공하지 않으므로, 동일 작업 디렉터리에서 두 프로세스가 동시에 파일을 수정하면 충돌할 수 있습니다. 격리가 필요할 경우 별도 작업 디렉터리 또는 `--worktree` (`-w`)를 사용해야 합니다. ([Claude Code Docs — CLI reference](https://code.claude.com/docs/en/cli-reference), 확인일: 2026-11-28)
* **다중 계정 격리**: 한 서버에서 별도 설정·인증 디렉터리를 분리할 때는 `CLAUDE_CONFIG_DIR` 환경 변수로 `~/.claude` 경로를 분리할 수 있습니다.

#### 추정 (Peripato 동시성 설계)
* "강의 생성(장시간 쓰기 작업) + Q&A(단시간 읽기/질의 작업)"를 동시에 실행할 때는:
  1. **작업 디렉터리 분리**: 강의 생성은 `lectures/<lecture_id>/`, Q&A는 읽기 전용 권한(`--allowedTools "Read"` 또는 도구 비활성 `--tools ""`)으로 실행해 파일 충돌을 원천 차단.
  2. **서버 측 동시성 큐(Semaphore)**: 강의 생성 워커는 **동시 1~2개**로 제한하고 Q&A는 별도 경량 슬롯으로 두어 5시간 한도 급소진 및 서버 스로틀링을 방지.

---

### 2-2. 세션 ID 확인 및 재개(`--resume`, `--continue`, `--session-id`, `--fork-session`)

#### 확인한 사실 ([Claude Code Docs — Headless](https://code.claude.com/docs/en/headless) & [CLI reference](https://code.claude.com/docs/en/cli-reference), 확인일: 2026-11-28)

| 플래그 | 동작 및 공식 문서상 세부 규칙 | Peripato 활용 |
| :--- | :--- | :--- |
| `--session-id <UUID>` | 새 세션에 사용할 유효한 UUID를 호출자가 직접 지정. | 오케스트레이터가 DB의 `job_id`/`scene_id`와 매핑된 UUID를 미리 생성해 전달. |
| `--resume <id\|name\|path>`, `-r` | 세션 ID, 세션 이름, 또는 `.jsonl` 트랜스크립트 절대 경로로 특정 세션 재개. (v2.1.223 이후 현재 프로젝트·워크트리뿐 아니라 머신 전체 프로젝트에서 ID 검색). | 실패한 강의 생성 단계 재개 및 Q&A "깊게 파기" 재개. |
| `--fork-session` | `--resume` 또는 `--continue`와 함께 사용 시, **원본 세션 기록을 보존하면서 새 세션 ID로 분기**. | **핵심**: 강의 생성 세션(또는 Q&A 세션)에서 "깊게 파기"를 분기해 원본 컨텍스트 오염 방지. |
| `--continue`, `-c` | 현재 디렉터리의 가장 최근 세션을 재개. (`claude -p --continue`는 `-p`/SDK 세션 포함; 대화형 `claude --continue`는 `-p` 세션 제외). | **서버 자동화에서는 사용 비권장** (동시 요청 시 다른 작업 세션을 잘못 이어받을 위험). |
| `--no-session-persistence` | Print 모드 전용. 세션을 디스크에 저장하지 않음(재개 불가). | 1회성 일반 Q&A에서 디스크 `.jsonl` 누적 방지. |
| `--name <name>`, `-n` | 세션 표시 이름 지정 (`--resume <name>`으로 재개 가능). | 디버깅·관리용 강의 식별자 태깅. |

* **세션 ID 획득 방법**: `--output-format json` 또는 `--output-format stream-json` 출력의 `result` (및 초기 `system`) JSON 객체에서 `.session_id` 필드를 추출합니다. ([Claude Code Docs — Headless](https://code.claude.com/docs/en/headless), 확인일: 2026-11-28)

---

## 3. 주요 CLI 플래그 및 Headless(`-p`) 기능 동작

### 3-1. 핵심 CLI 플래그 정리 (공식 문서 기준)

> 출처: [Claude Code Docs — Run Claude Code programmatically](https://code.claude.com/docs/en/headless), [CLI reference](https://code.claude.com/docs/en/cli-reference) (확인일: 2026-11-28)

#### 실행 및 출력/스트리밍
* **`-p`, `--print`**: 비대화형(Headless) 실행. 프롬프트 처리 후 결과를 `stdout`에 출력하고 종료(성공 `0`, 실패 non-zero). 잘못된 플래그는 실행 전 `stderr`에 출력, 실행 중 실패(인증 누락 등)는 `stdout` 결과로 출력. `--bg`와 병용 불가.
* **`--output-format <text|json|stream-json>`**:
  * `text`: 기본 원시 텍스트.
  * `json`: 최종 텍스트(`result`), `session_id`, 비용(`total_cost_usd`), `subtype` 등을 담은 단일 JSON 객체.
  * `stream-json`: 줄바꿈 구분 JSON(NDJSON) 이벤트 스트림(`system`, `assistant`, `user`, `stream_event`, `result`).
    * 주의: 작업 알림 등으로 `result` 이후 추가 턴이 발생할 수 있으므로 `type == "result"`로 결과를 식별해야 함.
    * 소비자가 느리게 읽을 경우, Claude Code는 종료 전 출력 버퍼 드레인을 위해 **최대 30초**까지 대기.
* **`--verbose`**: `stream-json`과 함께 사용하여 턴별 전체 이벤트 스트림을 출력.
* **`--include-partial-messages`**: `-p` + `--output-format stream-json` 전용. 토큰 단위 `stream_event`(`delta.type == "text_delta"`)를 실시간 출력.
* **`--forward-subagent-text`** *(v2.1.211+)*: `-p` + `stream-json` 전용. 포그라운드 서브에이전트의 텍스트·thinking 블록을 `parent_tool_use_id`와 함께 스트림에 전달(미지정 시 포그라운드 서브에이전트 텍스트는 생략됨).
* **`--include-hook-events`**: `stream-json`에 훅 라이프사이클 이벤트 포함(`SessionStart`, `Setup`은 기본 포함).

#### 구조화된 출력
* **`--json-schema '<JSON Schema>'`**: Print 모드 전용. 워크플로 완료 후 스키마에 맞게 검증된 JSON 객체를 최종 응답의 **`structured_output`** 필드로 반환. 스키마 자체가 유효하지 않으면 시작 시 즉시 에러 종료(`format` 키워드는 클라이언트 검증 없이 어노테이션으로만 허용).

#### 권한 및 도구 제어
* **`--allowedTools <rules>`** (`--allowed-tools`): 권한 확인 프롬프트 없이 자동 실행할 도구 및 패턴 지정 (예: `"Read,Edit,Bash(python3 *)"`).
* **`--disallowedTools <rules>`** (`--disallowed-tools`): 도구 차단 규칙. 도구 이름만 쓰면 컨텍스트에서 제거(`"Edit"`, `"mcp__*"`), 스코프 규칙(`"Bash(rm *)"`)은 일치 호출만 차단.
* **`--tools <list>`**: 내장 도구 자체를 제한(`""`는 전체 비활성, `"default"`는 기본 세트). MCP 도구에는 영향 없으므로 MCP 차단은 `--disallowedTools "mcp__*"` 사용.
* **`--permission-mode <mode>`**: `default` (별칭 `manual`, v2.1.200+), `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions` (`--dangerously-skip-permissions`와 동일; 격리 컨테이너/VM 외 비권장).
* **`--permission-prompts <host|none>`** *(v2.1.259+)*: Print 모드 전용. `none` 지정 시 응답자가 없는 무인 실행에서 사전 미승인 권한 요청을 즉시 거부(무한 대기 방지).

#### 안전장치 및 모델 제어
* **`--max-turns <N>`**: Print 모드 전용. 최대 에이전트 턴 수 제한(기본 무제한). 초과 시 `subtype: "error_max_turns"`와 non-zero 종료 코드 반환.
* **`--max-budget-usd <amount>`**: Print 모드 전용. **클라이언트 측 API 추정 비용**이 상한에 도달하면 실행 중단(서브에이전트 비용 포함).
  * **구독 계정 주의점**: 구독 요금제는 실제 종량제 과금이 아니지만, `--max-budget-usd`는 클라이언트 측 추정 비용 기준으로 상한을 강제함. 호출 완료 후 정산되므로 마지막 턴에서 상한을 소폭 초과할 수 있어 여유분(headroom) 설정 권장. `--resume`/`--continue` 시 이전 실행의 누적 비용은 합산되지 않음. 상한 도달 시 새 서브에이전트 생성은 `Budget limit reached`로 실패하고 실행 중인 백그라운드 서브에이전트는 중단됨 *(v2.1.217+)*.
* **`--fallback-model <list>`**: 주 모델 과부하/장애 시 자동 폴백 모델 체인 (예: `--fallback-model sonnet,haiku`).
* **`--effort <low|medium|high|xhigh|max|ultracode>`**: 세션 추론 강도 제어.

---

### 3-2. Headless(`-p`) 모드에서 확장 기능 로드·동작 방식

#### 확인한 사실 ([Headless](https://code.claude.com/docs/en/headless), [CLI reference](https://code.claude.com/docs/en/cli-reference), [Sub-agents](https://code.claude.com/docs/en/sub-agents), [Skills](https://code.claude.com/docs/en/skills), [Hooks](https://code.claude.com/docs/en/hooks), [MCP](https://code.claude.com/docs/en/mcp), 확인일: 2026-11-28)

**핵심 전제**: `--bare`를 붙이지 않은 **표준 `claude -p`**는 대화형 세션과 동일하게 현재 작업 디렉터리 및 `~/.claude`의 확장 기능을 **모두 자동 발견·로드**합니다. 단, `-p` 모드는 **워크스페이스 신뢰(trust) 대화상자나 MCP 서버별 승인 프롬프트를 띄우지 않고 즉시 실행**하므로 신뢰된 디렉터리에서만 실행해야 합니다.

| 확장 기능 | 표준 `claude -p` 동작 | `--bare` 사용 시 | 관련 제어 플래그 |
| :--- | :--- | :--- | :--- |
| **`CLAUDE.md`** | 프로젝트·사용자 `CLAUDE.md` 자동 로드. | **건너뜀** | `--setting-sources user,project,local`, `--append-system-prompt-file` |
| **스킬 (`.claude/skills/`)** | `.claude/skills/` 및 `~/.claude/skills/` 자동 발견·로드. | 기본 건너뜀 (단, `--add-dir` 경로의 `.claude/skills/`는 로드) | `--disable-slash-commands`, `--add-dir` |
| **서브에이전트 (`.claude/agents/`)** | `.claude/agents/` 정의 자동 로드 및 실행 가능. 백그라운드 서브에이전트 완료까지 **최대 10분** 대기. | **건너뜀** | `--agents <json\|file>` *(파일 경로는 v2.1.281+)*, `--append-subagent-system-prompt`, `--forward-subagent-text` |
| **MCP 서버 (`.mcp.json`)** | `.mcp.json` 및 설정된 MCP 서버 자동 연결(승인 프롬프트 없음). `--mcp-config` 사용 시 첫 턴 전 연결 대기(기본 `MCP_TIMEOUT` 30초). **단, 백그라운드 MCP 작업은 `-p` 종료 시 기다리지 않고 결과가 유실될 수 있음.** | **건너뜀** | `--mcp-config`, `--strict-mcp-config` (지정 파일 외 MCP 차단) |
| **Hooks (`.claude/settings.json`)** | `PreToolUse`, `PostToolUse`, `SessionStart`, `SessionEnd`, `Stop` 등 정상 실행. `SIGTERM` 종료 시에는 `SessionEnd` 훅만 실행. | **건너뜀** | `--include-hook-events`, `--init`, `--setting-sources` |
| **구독 OAuth 인증** | 정상 로드 (`~/.claude` 키체인/파일 또는 `CLAUDE_CODE_OAUTH_TOKEN`). | **로드 안 함 (`ANTHROPIC_API_KEY` 필수!)** | — |

* **대안 모드 참고 (`--safe-mode`)**: 커스터마이징(`CLAUDE.md`, 스킬, 훅, MCP 등)만 끄고 **구독 OAuth 인증은 유지**하고 싶을 때는 `--bare` 대신 `--safe-mode`를 사용할 수 있습니다. ([CLI reference](https://code.claude.com/docs/en/cli-reference), 확인일: 2026-11-28)

---

## 4. 장시간 생성 작업(수~수십 분)의 실패 복구 패턴

### 4-1. 공식 문서상 실패·종료 메커니즘

#### 확인한 사실 ([Headless](https://code.claude.com/docs/en/headless), [CLI reference](https://code.claude.com/docs/en/cli-reference), 확인일: 2026-11-28)
1. **타임아웃 & 백그라운드 서브에이전트 종료**:
   * `-p` 모드는 백그라운드 서브에이전트·워크플로우 완료를 **최대 10분**까지 대기합니다.
   * 서브에이전트가 실행하는 긴 Bash 명령이 기본 타임아웃을 넘겨 백그라운드로 이동하면 `claude -p`가 명령 완료 전에 exit code `0`으로 먼저 종료될 수 있습니다. 이를 방지하려면 **`BASH_DEFAULT_TIMEOUT_MS`** (예: `300000` = 5분)를 명령 실행 시간보다 높게 설정해야 합니다.
2. **시그널 종료 (`SIGTERM` vs `SIGINT`)**:
   * `SIGTERM` 수신 시 exit code **`143`**으로 종료하며, 실행 중인 Bash 프로세스 트리를 정리하고 `SessionEnd` 훅만 실행한 뒤 **진행 중이던 턴을 미완료(결과 미기록) 상태**로 남깁니다.
   * 현재 턴을 깔끔하게 마무리하려면 `SIGTERM` 전에 **`SIGINT`**를 먼저 보내는 것이 공식 권장입니다.
   * 중단된 세션을 `--resume`할 때 기본값은 중단된 턴을 그대로 두고 새 프롬프트로 진행하지만, 환경 변수 **`CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1`**을 설정하면 중단된 턴을 이어서 재개합니다.
3. **JSON 결과 `subtype` 분기**:
   * `success`: 정상 완료.
   * `error_max_turns`: `--max-turns` 도달 (non-zero exit).
   * `error_max_budget_usd`: `--max-budget-usd` 도달 (non-zero exit).
   * `error_during_execution`: 실행 중 런타임/API 오류.
4. **Rate Limit (429 / 구독 한도 소진)**:
   * 일시적 서버 스로틀링(`Server is temporarily limiting requests`)은 Claude Code CLI가 내부적으로 백오프·재시도를 수행합니다.
   * 반면 **구독 5시간 롤링 한도 또는 주간 한도 소진** 시에는 실행이 중단되며, 리셋 시각 전까지 재시도해도 실패합니다.

---

### 4-2. Peripato 권장 장애 복구 및 체크포인트 아키텍처 (추정·설계 권장)

단일 `claude -p` 프로세스에 20~30분짜리 전체 강의 생성을 통째로 맡기면 한도 도달·크래시·컨텍스트 팽창 시 복구 비용이 큽니다. 아래와 같이 **외부 오케스트레이터 기반 장면(Scene) 단위 상태 머신**으로 설계하는 것을 권장합니다.

#### 1) 단계별 분할 + 파일시스템 체크포인트
```text
lectures/<lecture_id>/
  ├── state.json              # 오케스트레이터 상태 (stage, scene별 status/session_id/retries)
  ├── 01_outline.json         # Stage 1: --json-schema로 검증된 강의 개요·씬 목록
  ├── scenes/
  │   ├── scene_01/           # Stage 2: 씬별 격리 작업 디렉터리 (파일 충돌 방지)
  │   │   ├── output.json
  │   │   └── stream.ndjson   # stream-json 원본 로그 (진행률/디버깅용)
  │   └── scene_02/
  └── final_lecture.html      # Stage 3: 통합·검증 산출물
```

* **Stage 1 (개요 생성)**: `--output-format json --json-schema <outline_schema> --max-turns 10`으로 씬 목록을 구조화해 `01_outline.json`에 원자적 저장(임시 파일 작성 후 `rename`).
* **Stage 2 (씬 단위 생성)**: 각 씬마다 고정 UUID(`--session-id <uuid>`)와 전용 작업 디렉터리(`scenes/scene_XX/`)를 할당해 `claude -p` 실행.
  * 완료된 씬은 `state.json`에 `completed`로 마킹 → 프로세스 크래시·서버 재시작 시 미완료 씬부터 재개.
* **Stage 3 (통합/검증)**: 모든 씬 산출물을 모아 최종 조립.

#### 2) 실패 유형별 자동 복구 분기

| 실패 유형 | 감지 방법 | 권장 복구 전략 |
| :--- | :--- | :--- |
| **`--max-turns` 도달** | exit non-zero + `result.subtype == "error_max_turns"` | 최대 1~2회 한도로 `--resume <session_id> --max-turns 15 "이전 작업을 이어서 마무리하고 결과 파일을 저장하세요"` 실행. |
| **프로세스 크래시 / `SIGTERM(143)` / 타임아웃** | exit `143` 또는 비정상 종료, 기대 산출물 파일 미생성 | `CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1`과 함께 `--resume <session_id>`로 1회 재개 시도; 재실패 시 해당 씬 디렉터리 초기화 후 새 `--session-id`로 재시작. |
| **일시적 API 429 / 529 과부하** | CLI 자동 재시도 실패 또는 stderr/result에 overloaded/429 메시지 | `--fallback-model sonnet,haiku` 사전 설정 + 오케스트레이터 지수 백오프(30s → 60s → 120s, 최대 3회). |
| **구독 5시간·주간 한도 소진** | result/stderr에 plan usage limit / reset time 메시지 | **즉시 재시도 금지** → `state.json`을 `paused_rate_limit`로 저장하고 리셋 시각까지 큐 일시정지(또는 설정 시 `ANTHROPIC_API_KEY`로 폴백 전환). |

#### 3) 권장 실행 커맨드 예시 (씬 생성 + 진행률 스트리밍)
```bash
BASH_DEFAULT_TIMEOUT_MS=300000 \
claude -p "scene_03의 강의 스크립트와 시각화 코드를 작성해 output.json에 저장하세요." \
  --session-id "$SCENE_UUID" \
  --output-format stream-json \
  --verbose \
  --include-partial-messages \
  --forward-subagent-text \
  --permission-mode acceptEdits \
  --permission-prompts none \
  --allowedTools "Read,Edit,Write,Bash(python3 *)" \
  --max-turns 25 \
  --fallback-model sonnet \
  2> "scenes/scene_03/stderr.log" \
  | tee "scenes/scene_03/stream.ndjson"
```

#### 4) 권장 Q&A 커맨드 예시
```bash
# 기본 Q&A (단발성, 디스크 세션 미저장, 읽기 전용)
claude -p "$USER_QUESTION" \
  --no-session-persistence \
  --output-format stream-json \
  --verbose \
  --include-partial-messages \
  --permission-prompts none \
  --allowedTools "Read" \
  --max-turns 5

# "깊게 파기(Deep Dive)" (원본 세션 보존 + 분기 세션 생성)
claude -p "$DEEP_DIVE_QUESTION" \
  --resume "$LECTURE_OR_QA_SESSION_ID" \
  --fork-session \
  --output-format stream-json \
  --verbose \
  --include-partial-messages \
  --permission-prompts none \
  --allowedTools "Read" \
  --max-turns 10
```

---

## 5. 참고 출처 목록 (모두 2026-11-28 확인)

1. Claude Code — Run Claude Code programmatically (Headless): https://code.claude.com/docs/en/headless
2. Claude Code — CLI reference: https://code.claude.com/docs/en/cli-reference
3. Claude Code — Legal and compliance (Authentication and credential use): https://code.claude.com/docs/en/legal-and-compliance
4. Claude Code — Authentication: https://code.claude.com/docs/en/authentication
5. Claude Code — Sub-agents: https://code.claude.com/docs/en/sub-agents
6. Claude Code — Skills: https://code.claude.com/docs/en/skills
7. Claude Code — Hooks: https://code.claude.com/docs/en/hooks
8. Claude Code — MCP: https://code.claude.com/docs/en/mcp
9. Anthropic — Consumer Terms of Service: https://www.anthropic.com/legal/consumer-terms
10. Anthropic — Commercial Terms of Service: https://www.anthropic.com/legal/commercial-terms
11. Claude Help Center — Use Claude Code with your Pro, Max, or Ultra plan: https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan
12. Claude Help Center — Usage limit best practices: https://support.claude.com/en/articles/9797557-usage-limit-best-practices
