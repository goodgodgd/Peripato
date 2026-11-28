# Peripato 심화 조사 6: Tailnet 웹 앱 아키텍처, 권한·기기 관리, 모바일 백그라운드 오디오, 유튜브형 UI

> 작성일: 2026-11-28  
> 조사 기준: Tailscale 공식 문서, MDN Web Docs, Chrome Developers / web.dev, 주요 오픈소스 공식 저장소

---

## 0. 결론: 권장 설계 및 주의할 기술 제약

### 권장 아키텍처 요약
1. **인증 및 접근 제어 (이중 계층 설계)**
   - **네트워크/서버 접근 계층 (Tailscale ACL/Grants)**: `tailscale serve`로 로컬 루프백(`127.0.0.1`)에만 바인딩된 Peripato 백엔드에 HTTPS 리버스 프록시를 연결한다. 같은 tailnet 사용자 및 외부 공유 사용자(`autogroup:shared`)의 서버 포트(443) 접근만 허용한다.
   - **재생목록 단위 공유 권한 계층 (앱 SQLite RBAC)**: Tailscale ACL/Grants로 동적 재생목록 권한을 관리하지 않고, `tailscale serve`가 주입하는 `Tailscale-User-Login` 헤더를 기준으로 앱 내 SQLite 테이블(`playlists`, `playlist_shares` 등)에서 재생목록별 접근 권한을 검사한다.
   - **보안 필수 조건**: 백엔드는 반드시 `127.0.0.1`(루프백)에만 바인딩하여 외부에서 `Tailscale-User-Login` 헤더를 스푸핑할 수 없게 차단해야 한다.
2. **기기별 시청 진도 관리 (하이브리드 기기 ID)**
   - **주 식별자(Primary Key)**: 클라이언트 브라우저의 `IndexedDB` + `localStorage`에 생성·보관하는 영구 UUID(`device_id`)를 사용한다. (오프라인 상태에서도 즉시 식별 가능하며, 동일 PC의 다중 브라우저/프로필 충돌을 방지한다.)
   - **보조 메타데이터**: 온라인 요청 시 서버가 `X-Forwarded-For`로 `/localapi/v0/whois`를 조회해 얻은 `Node.StableID` 및 `Node.Name`(기기명)을 `device_id`에 연결해 두면, UI에서 "Pixel 8 (Chrome)"처럼 사람이 알아보기 쉬운 기기명을 자동 제안할 수 있다.
3. **안드로이드 Chrome PWA 백그라운드 오디오 & 차량 블루투스 제어**
   - **오디오 재생 엔진**: Web Audio API 단독 재생 대신 반드시 **HTML `<audio>` 요소**를 사용하여 사용자 제스처(클릭/터치)로 재생을 시작한다.
   - **Wake Lock 불필요**: `Screen Wake Lock API`는 화면 꺼짐·백그라운드 전환 시 자동 해제되므로 백그라운드 오디오 유지에 사용하지 않는다.
   - **화면 복귀 재동기화**: `requestAnimationFrame`은 백그라운드에서 완전 정지되므로, `visibilitychange` 이벤트에서 `document.hidden === false`로 복귀할 때 즉시 `window.scene.seek(audio.currentTime)`를 호출하고 렌더링 루프를 재개한다.
   - **Media Session API**: `MediaMetadata`(강의명·재생목록명·아트워크), `setPositionState`(재생 시간·배속·위치), 그리고 `play`, `pause`, `previoustrack`, `nexttrack`, `seekbackward`, `seekforward`, `seekto` 핸들러를 모두 등록한다. 차량 핸들 리모컨(AVRCP)의 짧은 누름(`previoustrack`/`nexttrack`)은 **챕터 이동(또는 설정으로 10초 이동 전환)**, 길게 누름(`seekbackward`/`seekforward`)은 **10초 이동**으로 매핑하는 것을 권장한다.
4. **PWA 오프라인 캐시 저장 전략**
   - Chrome은 단일 오리진에 최대 **총 디스크 용량의 60%**(브라우저 전체 합산 80%)까지 할당하므로 오프라인 강의 캐싱에 충분하다.
   - 기본 저장소는 **Best-Effort(LRU 퇴거 대상)**이며 퇴거 시 오리진의 Cache Storage와 IndexedDB가 한꺼번에 삭제된다. 따라서 **PWA 홈 화면 설치를 유도**하고, 사용자가 오프라인 다운로드를 시작할 때 `navigator.storage.persist()`를 호출해 영구 저장소 승인을 확보해야 한다.
5. **유튜브형 UI 참고 및 컴포넌트 전략**
   - 전체 레이아웃(홈 피드, 시청 화면, 재생목록 사이드바, 챕터 목록)은 **Piped(Vue 3)** 및 **Invidious(경량 SSR)**의 화면 구조를 참고하되, Peripato는 `<audio>` + 캔버스/씬 동기화 구조이므로 무거운 비디오 플레이어 대신 **Media Chrome(Web Components, MIT)**의 컨트롤·타임라인 부품을 조합하거나 경량 커스텀 컨트롤 바를 직접 구현하는 것이 유리하다. (**Vidstack**은 현재 보안 패치 전용 유지보수 상태이므로 신규 핵심 의존성으로 비권장.)

### 반드시 주의할 기술 제약
- **OEM 배터리 최적화**: 안드로이드 제조사(삼성, 샤오미 등)의 공격적인 백그라운드 프로세스 종료 정책으로 인해 화면 꺼짐 후 수 분 뒤 오디오가 끊길 수 있으며, 이는 웹 표준 API로 우회할 수 없다. 사용자에게 Chrome/PWA의 배터리 설정을 **"제한 없음"**으로 변경하도록 안내해야 한다.
- **차량 AVRCP 편차**: 차량 헤드유닛 및 AVRCP 버전(1.3 vs 1.4/1.5)에 따라 핸들 버튼이 `previoustrack`만 보내거나 `seekbackward`를 무시하는 경우가 있어, 10초 이동과 챕터 이동을 모두 안정적으로 쓰려면 앱 내 설정으로 버튼 매핑을 바꿀 수 있게 해야 한다.
- **태그된 클라이언트 노드**: `tag:`가 부여된 Tailscale 노드에서 접속하면 사용자 신원(`Tailscale-User-Login`)이 비어 있을 수 있으므로, 백엔드는 `Tailscale-User-Login`이 없는 요청을 기본적으로 거부(401/403)해야 한다.
- **LocalAPI 안정성**: `/localapi/v0/whois`는 Tailscale 내부 API로 공식 문서상 변경 가능성이 있으므로, 인증의 주 수단은 `Tailscale-User-Login` 헤더로 두고 `whois`는 기기명 조회 등 보조 용도로만 사용하여 장애 전파를 차단한다.

---

## 1. Tailscale Serve 신원 헤더, `tailscale whois` 로컬 API, ACL/Grants 권한 설계

### 1.1 Tailscale Serve가 주입하는 HTTP 헤더와 보안 주의사항

#### 확인한 사실
- `tailscale serve`는 tailnet 내부 트래픽의 TLS를 종료하고 로컬 애플리케이션으로 전달하는 리버스 프록시로 동작하며, 인증된 사용자의 신원 정보를 HTTP 요청 헤더에 자동 주입한다. ([Tailscale Docs - Tailscale Serve](https://tailscale.com/kb/1312/serve), 확인일: 2026-11-28)
- 주입되는 주요 신원 및 전달 헤더:
  - `Tailscale-User-Login`: 사용자의 고유 로그인 식별자(예: `alice@example.com`).
  - `Tailscale-User-Name`: 사용자의 표시 이름(예: `Alice Smith`).
  - `Tailscale-User-Profile-Pic`: IdP에서 가져온 프로필 이미지 URL(IdP 설정에 따라 생략될 수 있음).
  - `Tailscale-App-Capabilities`: `tailscale serve --accept-app-caps=<cap>` 옵션 사용 시, Tailscale Grants에 정의된 앱 권한(JSON)을 직렬화하여 전달. ([Tailscale Docs - Grants](https://tailscale.com/kb/1324/grants), 확인일: 2026-11-28)
  - `X-Forwarded-For`: 접속한 클라이언트의 Tailscale IP 주소(`100.x.x.x` 등).
- **보안 주의사항**:
  - `tailscale serve` 자체는 외부 클라이언트가 위조해 보낸 `Tailscale-User-*` 헤더를 제거(strip)하고 검증된 값을 주입한다.
  - 그러나 백엔드 앱이 `0.0.0.0` 등 외부 인터페이스에 직접 열려 있거나, 앞단에 Nginx/Caddy 같은 별도 리버스 프록시가 잘못 구성되어 외부 요청을 그대로 통과시키면 공격자가 `Tailscale-User-Login` 헤더를 스푸핑할 수 있다.
  - 따라서 백엔드는 반드시 **로컬 루프백(`127.0.0.1`)에만 바인딩**하고, 별도 프록시를 경유할 경우 외부에서 유입된 `Tailscale-*` 헤더를 반드시 제거해야 한다. ([Tailscale Docs - Tailscale Serve](https://tailscale.com/kb/1312/serve), 확인일: 2026-11-28)

#### 추정 및 미확인 사항
- **확인 못함**: `tailscale serve`가 클라이언트의 `Node.StableID`나 기기명을 별도의 표준 HTTP 헤더(예: `Tailscale-Node-ID`)로 직접 주입하는지 여부는 공식 문서에서 확인되지 않았다. 기기 단위 식별이 필요하면 `X-Forwarded-For`의 IP를 기반으로 로컬 `tailscaled`의 `whois` API를 조회하는 패턴이 사용된다.

---

### 1.2 같은 tailnet 사용자 vs 외부 공유 노드(Node Sharing) vs 태그 노드에서의 동작

#### 확인한 사실
- **`/localapi/v0/whois` 로컬 API**: `tailscaled`가 리눅스의 Unix 도메인 소켓(`/run/tailscale/tailscaled.sock` 또는 `/var/run/tailscale/tailscaled.sock`)을 통해 노출하는 내부 HTTP API다. (`GET http://local-tailscaled.sock/localapi/v0/whois?addr=<IP:port>` 또는 CLI `tailscale whois --json <IP:port>`). ([Tailscale Docs - CLI](https://tailscale.com/kb/1080/cli), 확인일: 2026-11-28)
- **반환 구조**:
  - `Node`: 접속 기기 정보. `StableID`(IP가 바뀌어도 유지되는 영구 고유 ID), `ID`, 호스트명/MagicDNS 이름 등을 포함.
  - `UserProfile`: 해당 노드를 소유·로그인한 사용자 계정 정보(사용자 ID, 로그인 이메일, 표시 이름, 프로필 사진 URL 등).
  - `CapMap`: ACL/Grants로 부여된 앱 기능(capabilities) 맵.
  - *참고*: LocalAPI는 공식적으로 내부 구현 세부사항으로 분류되어 향후 변경될 수 있다.
- **같은 tailnet 사용자(학생)**:
  - 정상적으로 `Tailscale-User-Login`, `Tailscale-User-Name` 헤더가 주입되며, `whois`에서 `Node`와 `UserProfile`이 모두 반환된다.
- **외부 공유 노드(Node Sharing)**:
  - 다른 tailnet에 속한 외부 사용자에게 서버 머신을 공유(invite)한 경우, 해당 사용자가 공유 노드에 접속하면 `Tailscale-User-Login` 헤더 및 `whois`의 `UserProfile`에 접속한 외부 사용자의 Tailscale 로그인 신원이 반영된다. ([Tailscale Docs - Share nodes](https://tailscale.com/kb/1084/sharing), 확인일: 2026-11-28)
  - 공유된 머신은 받는 쪽 tailnet에서 내 tailnet의 내부 태그를 유지하지 않으며, 외부 공유 사용자가 내 tailnet의 다른 머신으로 임의 접근할 수 없다(공유된 해당 머신만 접근 가능). ([Tailscale Docs - Share nodes](https://tailscale.com/kb/1084/sharing), 확인일: 2026-11-28)
- **태그된 노드(Tagged Node, `tag:...`)**:
  - 머신에 태그가 부여되면 특정 개인 사용자 소유권이 제거되고 서비스 계정처럼 동작한다. 따라서 **클라이언트 측**이 태그된 노드일 경우 `Tailscale-User-Login` 같은 사용자 신원 헤더가 비어 있거나 생략된다. (반면 **서버 측**이 `tag:peripato`로 태그되어 있고, 인간 사용자가 본인 폰/노트북으로 접속하는 경우는 클라이언트의 `Tailscale-User-Login`이 정상 전달된다.) ([Tailscale Docs - Tailscale Serve](https://tailscale.com/kb/1312/serve), 확인일: 2026-11-28)

#### 추정 및 미확인 사항
- **확인 못함**: 외부 공유 사용자가 GitHub/Passkey 등 이메일 형식이 아닌 IdP를 쓸 때 `Tailscale-User-Login`의 정확한 포맷 변형 및 중복 충돌 가능성은 공식 문서의 상세 명세를 확인 못함. (단, Tailscale 로그인 식별자는 tailnet 내에서 고유한 문자열이므로 앱 DB에서 대소문자 정규화 후 고유 키로 취급하는 것이 안전하다고 추정된다.)

---

### 1.3 Tailscale ACL / Grants vs 앱(SQLite) 레벨 RBAC 역할 분담

#### 확인한 사실
- **Tailscale Grants**는 네트워크 계층(IP/포트) 접근 제어와 애플리케이션 계층(`app` capabilities) 권한 선언을 통합한 정책 문법이다. ([Tailscale Docs - Grants](https://tailscale.com/kb/1324/grants), 확인일: 2026-11-28)
- 외부 공유 사용자는 정책 파일에서 **`autogroup:shared`** 셀렉터로 일괄 지칭할 수 있으며, 이를 `src`로 지정해 공유 서버의 허용 포트(예: 443)만 제한하는 최소 권한 정책을 적용할 수 있다. ([Tailscale Docs - Share nodes](https://tailscale.com/kb/1084/sharing), [Tailscale Docs - Grants](https://tailscale.com/kb/1324/grants), 확인일: 2026-11-28)
- `autogroup:shared`는 `src`로는 사용할 수 있으나, 앱 capabilities의 `dst`로는 사용할 수 없다. ([Tailscale Docs - Grants](https://tailscale.com/kb/1324/grants), 확인일: 2026-11-28)

#### 권장 설계 (사실 기반 아키텍처 판단)
- **"재생목록 단위 공유 권한"은 Tailscale ACL/Grants가 아니라 앱(SQLite) 레벨에서 `Tailscale-User-Login` 기반 RBAC으로 처리해야 한다.**
  - **이유 1 (동적 리소스 관리)**: 강의 재생목록은 강사가 수시로 생성·수정·공유 대상을 변경하는 앱 도메인 데이터다. 매번 Tailscale Admin Console의 정책 JSON을 수정·배포하는 것은 비현실적이다.
  - **이유 2 (외부 공유 사용자 세분화 한계)**: 외부 공유 사용자는 정책 파일에서 `autogroup:shared`로 묶여 관리되므로, 특정 외부 학생 A에게만 "선형대수 재생목록"을 열고 학생 B에게는 "확률론 재생목록"만 여는 세밀한 권한을 ACL로 표현하기 어렵다.
- **권장 역할 분담**:
  - **Tailscale Grants**: "누가 Peripato 서버의 HTTPS(443) 포트에 접속할 수 있는가" + 선택적으로 `tailscale serve --accept-app-caps`를 통한 Coarse-grained 관리자(`admin: true`) 여부 전달.
  - **Peripato SQLite DB**: `users(login PRIMARY KEY, display_name, role)`, `playlists`, `playlist_members(playlist_id, user_login)` 테이블로 재생목록별 읽기/관리 권한을 제어.

---

## 2. 기기별 시청 진도 관리 방법 비교 및 권장 방식

Peripato는 같은 사용자라도 기기(안드로이드 폰, 윈도우 노트북 등)마다 시청 진도를 독립적으로 관리해야 한다.

| 비교 항목 | 방식 A: `tailscale whois`의 `Node.StableID` | 방식 B: 브라우저 `localStorage` / `IndexedDB` UUID |
|---|---|---|
| **식별 단위** | Tailscale 머신(OS 기기) 단위 | 브라우저 프로필(PWA 인스턴스) 단위 |
| **장점** | - 브라우저 캐시/데이터를 초기화해도 기기 ID가 유지됨.<br>- 서버가 `Node.Name`(기기명)을 자동 획득 가능. | - **오프라인 PWA**에서도 서버 통신 없이 즉시 기기 ID 생성·조회 가능.<br>- `tailscaled` LocalAPI 의존성 없음(구현 단순, 장애 격리).<br>- 동일 PC에서 다중 브라우저/프로필 사용 시 독립 진도 관리 가능. |
| **단점 / 제약** | - 오프라인 상태에서는 최초 기기 ID를 알 수 없음.<br>- 매 요청(또는 세션 시작 시) 서버가 `X-Forwarded-For`로 `/localapi/v0/whois`를 호출해야 함.<br>- LocalAPI는 내부 API로 변경 위험이 있음.<br>- 동일 PC에서 Chrome과 Edge를 번갈아 쓰면 같은 기기로 묶임.<br>- Tailscale 로그아웃 후 노드 재등록 시 새 `StableID`가 발급될 수 있음(추정). | - 사용자가 브라우저 사이트 데이터를 삭제하면 새 UUID가 발급되어 기존 기기 진도와 연결이 끊김.<br>- 기기 이름을 자동으로 알 수 없어 User-Agent 파싱이나 사용자 입력 필요. |

### 권장 방식: 하이브리드 (`IndexedDB`/`localStorage` UUID 주 키 + `whois` 보조 매핑)
- **설계(추정/권장)**:
  1. 클라이언트가 최초 실행 시 `crypto.randomUUID()`로 `device_id`를 생성해 `IndexedDB`(영구 저장소 보호 대상)와 `localStorage`에 동시 저장하고, 모든 진도 동기화 API 요청 헤더(`X-Peripato-Device-Id`)에 포함한다.
  2. 온라인 동기화 시 서버는 선택적으로 `X-Forwarded-For` → `/localapi/v0/whois`를 조회해 `Node.Name`(예: `ian-pixel8`)과 `Node.StableID`를 해당 `device_id` 레코드의 메타데이터로 저장한다.
  3. 브라우저 데이터가 초기화되어 새 `device_id`가 생성되더라도, UI의 "기기 관리" 화면에서 기존 기기 진도를 이어받거나(병합) 이전 기기를 정리할 수 있게 제공한다.

---

## 3. 안드로이드 Chrome 웹 앱(PWA) 백그라운드 오디오 & 오프라인

### 3.1 화면 꺼짐 상태에서 백그라운드 `<audio>` 재생 유지 조건 및 제약

#### 확인한 사실
- **HTML `<audio>` 요소 필수 (Web Audio API 함정)**:
  - Web Audio API(`AudioContext`)만으로 오디오를 재생하면 Android Chrome이 활성 미디어 재생으로 인식하지 못해, 화면이 꺼지거나 탭이 백그라운드로 이동한 뒤 네트워크가 차단되거나 프로세스가 중단될 수 있다.
  - 반면 HTML `<audio>`(또는 `<video>`) 요소로 재생하고 Media Session API를 연결하면 Chrome이 안드로이드 시스템 미디어 알림을 생성하여 백그라운드에서도 오디오 재생을 유지한다. ([Chrome Developers - Media Session](https://developer.chrome.com/blog/media-session), 확인일: 2026-11-28)
- **사용자 제스처 필수**:
  - 모바일 Chrome의 자동 재생 정책상 백그라운드 오디오 재생과 미디어 세션 활성화는 반드시 사용자의 직접적인 상호작용(`click`, `touchend` 등)에서 시작되어야 한다. ([Chrome Developers - Media Session](https://developer.chrome.com/blog/media-session), 확인일: 2026-11-28)
- **Screen Wake Lock API는 백그라운드 오디오에 불필요하며 작동하지 않음**:
  - MDN 공식 명세상 `navigator.wakeLock.request('screen')`은 **문서가 화면에 보이는(visible) 상태**에서만 유지된다.
  - 탭이 숨겨지거나 화면이 꺼지면(`document.visibilityState === 'hidden'`) 브라우저는 Wake Lock을 **자동 해제**하며, hidden 상태에서 요청하면 Promise가 거부(reject)된다.
  - 따라서 백그라운드 오디오 유지 목적이라면 Wake Lock을 쓰지 말고 `<audio>` + Media Session API에 맡겨야 한다. (단, 화면을 켜둔 채 강의를 시청할 때 화면 자동 꺼짐을 막는 용도로는 `visibilityState === 'visible'`일 때 선택적으로 Wake Lock을 쓸 수 있다.) ([MDN - Screen Wake Lock API](https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API), 확인일: 2026-11-28)
- **`requestAnimationFrame` 정지 및 화면 복귀 재동기화**:
  - 화면이 꺼지거나 PWA가 백그라운드로 가면 `requestAnimationFrame`(rAF)은 **완전히 멈추고**, `setTimeout`/`setInterval`도 분 단위로 강하게 스로틀링된다.
  - 따라서 오디오 재생 진행·다음 챕터/강의 전환 등의 핵심 로직은 rAF나 JS 타이머에 의존하지 말고 `<audio>` 요소의 네이티브 이벤트(`ended`, `timeupdate` 등)에 의존해야 한다.
  - **재동기화 구현 패턴**:
    ```javascript
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        // 백그라운드 진입: 캔버스/씬 rAF 루프 중단 (배터리 절약)
        cancelAnimationFrame(rafId);
      } else {
        // 포그라운드 복귀: 오디오 현재 시점으로 씬 즉시 재동기화 후 rAF 재개
        if (window.scene && audioEl) {
          window.scene.seek(audioEl.currentTime);
        }
        startRenderLoop();
      }
    });
    ```
- **OEM 배터리 최적화 제약**:
  - 표준 웹 API를 올바르게 구현하더라도 삼성(One UI), 샤오미(MIUI/HyperOS) 등 안드로이드 제조사의 OEM 배터리 관리 정책이 장시간(1~3분 이상) 백그라운드 실행 중인 Chrome 프로세스를 강제 종료할 수 있다. 웹 앱 코드로는 이를 우회할 수 없으며, 사용자가 안드로이드 설정에서 Chrome/PWA의 배터리 사용량을 **"제한 없음(Unrestricted)"**으로 변경해야 안정적으로 유지된다.

---

### 3.2 Media Session API: 잠금화면, 이어폰, 블루투스 차량 오디오(AVRCP)

#### 확인한 사실
- **메타데이터 및 재생 상태 동기화**:
  - `navigator.mediaSession.metadata = new MediaMetadata({ title, artist, album, artwork })`로 설정한 정보는 안드로이드 잠금화면, 알림창, 그리고 블루투스 AVRCP를 지원하는 차량 인포테인먼트 디스플레이에 표시된다. ([MDN - Media Session API](https://developer.mozilla.org/en-US/docs/Web/API/Media_Session_API), [Chrome Developers - Media Session](https://developer.chrome.com/blog/media-session), 확인일: 2026-11-28)
  - `navigator.mediaSession.playbackState`를 `'playing'` / `'paused'`로 명시적으로 동기화하고, `navigator.mediaSession.setPositionState({ duration, playbackRate, position })`를 주기적으로 갱신하면 차량 디스플레이 및 잠금화면의 진행률 바가 정확히 표시된다. ([MDN - Media Session API](https://developer.mozilla.org/en-US/docs/Web/API/Media_Session_API), 확인일: 2026-11-28)
- **액션 핸들러 및 블루투스 AVRCP 매핑**:
  - `navigator.mediaSession.setActionHandler()`로 `play`, `pause`, `previoustrack`, `nexttrack`, `seekbackward`, `seekforward`, `seekto`를 등록할 수 있다. ([MDN - Media Session API](https://developer.mozilla.org/en-US/docs/Web/API/Media_Session_API), 확인일: 2026-11-28)
  - 안드로이드 OS는 유선 이어폰 버튼 및 블루투스 기기(이어버드, 차량 핸들 리모컨)의 AVRCP 명령을 시스템 `MediaSession` 이벤트로 변환해 Chrome에 전달한다:
    - 일반적으로 차량 핸들 `<<` / `>>` **짧은 누름** → `previoustrack` / `nexttrack`
    - 차량 핸들 `<<` / `>>` **길게 누름** → `seekbackward` / `seekforward` (`details.seekOffset` 미제공 시 기본 10초 폴백 사용)
- **안드로이드 Chrome 및 차량 AVRCP 특이사항**:
  - **차량별 AVRCP 편차**: 차량 헤드유닛 펌웨어 및 AVRCP 버전(1.3 vs 1.4/1.5)에 따라 `previoustrack`과 `seekbackward`를 명확히 구분하지 못하거나, `seekbackward` 핸들러가 등록되지 않으면 버튼이 무반응일 수 있다.
  - **일시정지 후 세션 만료**: 네이티브 음악 앱과 달리 Chrome은 탭이 일시정지 상태로 장시간 깊은 절전에 들어가면 AVRCP 세션 연결이 끊겨 차량 핸들 재생 버튼이 동작하지 않을 수 있으며, 이 경우 폰에서 브라우저를 다시 포커스해야 한다.
  - **핸들러 해제**: 지원하지 않는 액션은 `setActionHandler(action, null)`로 명시 해제한다.

#### 추정 및 미확인 사항
- **확인 못함**: Android 13 이상 미디어 알림 UI에서 `previoustrack`/`nexttrack`과 `seekbackward`/`seekforward`를 **동시에 등록했을 때** 알림창의 5개 버튼 슬롯에 어떤 조합이 우선 노출되는지에 대한 Chrome 공식 문서의 확정된 규칙은 확인 못함. (실기기 안드로이드 Chrome에서 UI 확인이 필요하다.)
- **운전 중 UX 권장(추정)**:
  - 강의 청취 시 운전자는 "방금 놓친 10초 되감기"와 "다음 챕터/강의 넘기기"를 모두 자주 쓴다.
  - 기본값으로 `seekbackward`/`seekforward`에 **10초 이동**, `previoustrack`/`nexttrack`에 **이전/다음 챕터(첫 챕터면 이전 강의, 마지막 챕터면 다음 강의)**를 매핑하되, 길게 누르기가 안 되는 구형 차량을 위해 앱 설정에 **"차량 핸들 트랙 버튼 동작: [챕터 이동 / 10초 이동]"** 토글을 두는 것이 실용적이다.

---

### 3.3 PWA 오프라인 캐시 용량 한도, `persist()`, 퇴거 정책

#### 확인한 사실
- **Chrome / Chromium 저장 용량 한도(Quota)**:
  - **브라우저 전체 공유 풀 한도**: 기기 **총 디스크 용량의 최대 80%**.
  - **단일 오리진(Origin) 한도**: 기기 **총 디스크 용량의 최대 60%** (Cache Storage, IndexedDB, Origin Private File System 등 모든 웹 스토리지 합산 기준).
  - 단, 실제 사용 가능 용량은 남은 여유 디스크 공간과 브라우저 전체 한도 내에서 동적으로 제한된다. ([web.dev - Storage for the web](https://web.dev/articles/storage-for-the-web), [MDN - Storage quotas and eviction criteria](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria), 확인일: 2026-11-28)
- **용량 조회 API**:
  - `await navigator.storage.estimate()`를 호출하면 현재 오리진의 `usage`(사용 바이트)와 `quota`(할당 최대 바이트)를 확인할 수 있다. 한도 초과 시 `QuotaExceededError`가 발생한다. ([MDN - Storage quotas and eviction criteria](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria), 확인일: 2026-11-28)
- **퇴거(Eviction) 정책**:
  - **Best-Effort(기본값)**: 기기가 저장 공간 부족(storage pressure) 상태에 진입하면, Chrome은 **LRU(Least Recently Used, 가장 오래 사용하지 않은)** 오리진부터 자동 삭제한다.
  - **원자적 삭제(Atomic Eviction)**: 한 오리진이 퇴거 대상이 되면 데이터 정합성을 유지하기 위해 해당 오리진의 **모든 스토리지(Cache Storage, IndexedDB 등)가 한꺼번에 삭제**된다. (현재 열린 탭/활성 페이지가 있는 오리진은 퇴거에서 보호된다.) ([MDN - Storage quotas and eviction criteria](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria), [web.dev - Storage for the web](https://web.dev/articles/storage-for-the-web), 확인일: 2026-11-28)
- **영구 저장소(`navigator.storage.persist()`) 동작**:
  - `persist()`로 영구 저장소 권한을 획득하면, 사용자가 브라우저 설정에서 직접 사이트 데이터를 지우지 않는 한 디스크 공간 부족 시에도 **자동 퇴거되지 않는다**.
  - Chrome은 사용자에게 별도 권한 팝업을 띄우지 않고, 다음 **내부 휴리스틱**에 따라 자동으로 `true`/`false`를 결정한다:
    1. **PWA 설치(홈 화면 추가)** 또는 북마크 등록 여부
    2. 높은 **사이트 참여도(Site Engagement)** 점수
    3. 푸시 알림 권한 허용 여부
  - 페이지 최초 로드 시점에 무작정 호출하지 말고, 먼저 `navigator.storage.persisted()`로 상태를 확인한 뒤 사용자가 오프라인 다운로드를 시도하는 등 의미 있는 맥락에서 `persist()`를 요청하는 것이 공식 권장 패턴이다. ([web.dev - Persistent storage](https://web.dev/articles/persistent-storage), 확인일: 2026-11-28)
- **참고(Storage Buckets API)**:
  - 최신 Chromium에서는 하나의 오리진 안에서 데이터 중요도별로 여러 버킷을 나누어 만료·퇴거 우선순위를 달리 지정할 수 있는 Storage Buckets API도 제공된다. ([web.dev - Storage for the web](https://web.dev/articles/storage-for-the-web), 확인일: 2026-11-28)

---

## 4. 유튜브형 UI 오픈소스 참고 사례

Peripato의 요구사항(홈 피드, 시청 화면, 챕터 타임라인, 재생목록 사이드바, 이어보기)을 경량 웹 앱으로 구현할 때 참고할 만한 주요 오픈소스 프로젝트 비교다.

| 프로젝트 | 저장소 & 라이선스 | 프론트엔드 스택 | Peripato 참고 포인트 | 주의사항 |
|---|---|---|---|---|
| **Piped** | [TeamPiped/Piped](https://github.com/TeamPiped/Piped) | **Vue 3** SPA | 유튜브와 가장 유사한 경량 모던 UI. 홈 피드 카드 그리드, 시청 화면 우측 재생목록 패널, 챕터 타임라인/목록, 반응형 모바일 레이아웃 구조 참고에 최적. | 백엔드(Java/Micronaut)는 YouTube 프록시용이므로 프론트엔드 UI 구조만 참고. |
| **Invidious** | [iv-org/invidious](https://github.com/iv-org/invidious) | **SSR HTML** (Crystal/Kemal) + 경량 JS | 무거운 프론트엔드 프레임워크 없이도 깔끔한 유튜브형 레이아웃·재생목록·챕터를 초경량 마크업으로 구현한 좋은 본보기. | 오프라인 PWA 및 동적 `<audio>`+씬 인터랙션에는 SPA/클라이언트 상태 관리가 추가로 필요. |
| **PeerTube** | [Chocobozzz/PeerTube](https://github.com/Chocobozzz/PeerTube) | **Angular** (TypeScript) | 자체 호스팅 비디오 플랫폼의 채널/재생목록 관리, 접근 권한 UI, 플레이어-챕터 연동 설계 참고. | 연합(ActivityPub) 및 P2P(WebTorrent) 등 거대한 플랫폼이므로 코드 차용보다는 UX 패턴 참고용. |
| **Media Chrome** | [muxinc/media-chrome](https://github.com/muxinc/media-chrome) (MIT) | **Web Components** (프레임워크 무관) | `<media-controller>`, `<media-play-button>`, `<media-time-range>` 등 표준 커스텀 엘리먼트 부품 제공. 챕터 마커와 커스텀 컨트롤 바를 바닐라 JS나 React/Vue/Svelte 어디서나 가볍게 조합 가능. ([player.style](https://github.com/muxinc/player.style) 테마 참고 가능) | Peripato는 비디오 태그 대신 `<audio>` + 커스텀 씬 캔버스 구조이므로, `<audio>`를 미디어 소스로 연결하고 캔버스를 오버레이하는 어댑터 구성 필요. |
| **Vidstack** | [vidstack/player](https://github.com/vidstack/player) (MIT) | Web Components / React 등 | 챕터 타임라인, 썸네일 프리뷰, 메뉴 UI 완성도가 매우 높음. | **현재 보안 패치 전용 유지보수(security-only maintenance) 상태**([npm/GitHub 확인](https://github.com/vidstack/player), 확인일: 2026-11-28). 신규 프로젝트의 핵심 라이브러리로 채택하기보다는 UI/CSS 설계 참고용으로만 활용 권장. |

### Peripato UI 구현 권장 방향 (추정/권장)
- **화면 구조**: 데스크톱에서는 좌측 메인 뷰어(씬 캔버스 + 하단 커스텀 오디오/챕터 컨트롤 바) + 우측 **재생목록/챕터 탭 사이드바**(Piped/YouTube 스타일), 모바일에서는 상단 고정 씬 뷰어 + 하단 챕터/재생목록 스크롤 리스트 + 화면 최하단 미니 플레이어(다른 화면 탐색 중 백그라운드 재생 유지) 구성을 권장한다.
- **컨트롤 바**: Peripato는 `<audio>`와 `window.scene.seek()`를 동기화하는 특수 구조이므로, 거대한 비디오 플레이어 프레임워크를 억지로 얹기보다 **Media Chrome**의 타임라인/컨트롤 부품을 활용하거나 직접 경량 `<audio>` 컨트롤러를 작성하는 편이 백그라운드 오디오·Media Session API·챕터 세그먼트 제어를 깔끔하게 통제할 수 있다.

---

## 참고 출처 목록 (모두 2026-11-28 확인)
1. Tailscale Serve 공식 문서: https://tailscale.com/kb/1312/serve
2. Tailscale Node Sharing 공식 문서: https://tailscale.com/kb/1084/sharing
3. Tailscale Grants 공식 문서: https://tailscale.com/kb/1324/grants
4. Tailscale CLI (`whois` 포함) 공식 문서: https://tailscale.com/kb/1080/cli
5. MDN - Media Session API: https://developer.mozilla.org/en-US/docs/Web/API/Media_Session_API
6. Chrome Developers - Customize media notifications and handle playlists (Media Session API): https://developer.chrome.com/blog/media-session
7. MDN - Screen Wake Lock API: https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API
8. web.dev - Storage for the web: https://web.dev/articles/storage-for-the-web
9. web.dev - Persistent storage: https://web.dev/articles/persistent-storage
10. MDN - Storage quotas and eviction criteria: https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria
11. Piped GitHub: https://github.com/TeamPiped/Piped
12. Invidious GitHub: https://github.com/iv-org/invidious
13. PeerTube GitHub: https://github.com/Chocobozzz/PeerTube
14. Media Chrome GitHub: https://github.com/muxinc/media-chrome
15. Vidstack Player GitHub: https://github.com/vidstack/player
