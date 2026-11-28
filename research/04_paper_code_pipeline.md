# Peripato 심화 조사 04: 논문·코드 분석 및 시각화·계보 조사 파이프라인

> **조사 기준일**: 2026-11-28  
> **작성 원칙**: 본 문서는 **확인한 사실(Confirmed)**과 **추정/설계 제안(Inference/Recommendation)**을 명시적으로 구분하며, 확인되지 않은 스펙은 **"확인 못함"**으로 표기한다. 모든 주요 주장·API·도구 스펙에는 출처 URL과 확인 날짜(`2026-11-28`)를 병기한다.

---

## 0. 결론: 추천 파이프라인 및 도구 조합 (Executive Summary)

Peripato의 대상 사용자(LLM·RL·SLAM을 팔로우업하는 교수)와 출력 형식(실시간 HTML 패키지, `window.scene.seek(t)` 규약)을 기준으로, **가장 실용적이고 자동화·정밀도 균형이 높은 추천 조합**은 다음과 같다. *(이하 조합 선택은 확인된 사실에 기반한 **추정/설계 제안**이다.)*

### 0.1 단계별 추천 스택 요약

| 파이프라인 단계 | 1순위 추천 도구/경로 | 보조(Fallback) 경로 | 선택 근거 (요약) |
| :--- | :--- | :--- | :--- |
| **1. 논문 → 공식 GitHub 찾기** | **Hugging Face Papers API** (`/api/papers/{arxiv_id}`) + **신규 Papers with Code** (`paperswithcode.co/api/v1/`) | arXiv `.tex` 본문 URL 정규식 추출 → **GitHub Search API** (arXiv ID 검색) → CatalyzeX | Meta의 기존 `paperswithcode.com` 종료(2025.07) 이후, HF 생태계(`paperswithcode.co` 포함)가 가장 안정적인 메타데이터·코드 매핑 허브임. |
| **2. 논문 원문·수식·그림 추출** | **arXiv LaTeX 소스** (`arxiv.org/e-print/{id}` 또는 `/src/{id}`) 직접 파싱 (+ 필요 시 `LaTeXML`) | 비-arXiv 또는 소스 미제공 PDF: **Marker**(수식 중시, GPU) 또는 **IBM Docling**(구조화 JSON·MIT 라이선스, CPU 가능) | `.tex` 소스에는 수식 원문, 표, 벡터 그림(`.pdf`/`.eps`/TikZ)이 손실 없이 들어 있어 OCR/VLM 오류를 원천 차단. |
| **3. 코드·논문 대조 구조 추출** | **정적 코드 분석 + LLM 교차 검증 → Architecture IR (JSON)** (`forward()`, `config`, 참조 레포 추적) | **TorchView** (`device='meta'`) 보조 참조 (`torch.fx` / `torchviz`는 대형·동적 모델에서 실패/폭발 잦음) | 논문 그림의 생략(Norm 위치, Skip connection, 텐서 shape, 백본 내부)을 실제 코드와 대조해 구조화된 JSON IR로 확정. |
| **4. 모델 구조 시각화 (`seek(t)` 대응)** | **인라인 SVG 직접 생성 + GSAP (`timeline.seek(t)`) + KaTeX** *(핵심 아키텍처·단계별 데이터 흐름)* | **D2** (`ELK` 엔진 + `mathjax-go`, 빠른 초안/계보 DAG) / **TikZ→`dvisvgm`** *(복잡한 수학 도식)* | `window.scene.seek(t)` 기반 결정론적 스크러빙·텐서 흐름·노드 하이라이트는 DOM ID/클래스를 직접 통제하는 인라인 SVG + GSAP가 압도적으로 유리. |
| **5. 주제 조사 → 논문 계보 정렬** | **OpenAlex API** (무료 키, 1차 광범위 탐색·인용 그래프) + **Semantic Scholar Graph API** (`isInfluential`, `intents`, `contexts` 필터링) | 서베이 논문(Survey) `.tex`/참고문헌 시드 확장 | OpenAlex로 저비용·고속으로 후보군과 인용망을 수집하고, Semantic Scholar의 `intents: ["methodology"]`와 `isInfluential: true`로 핵심 발전 계보(DAG)만 정제. |
| **6. 강의 섹션 표준 구조** | **Peripato 6단계 표준 템플릿** (문제 정의 → Contribution → 구현 디테일[모델·데이터·손실·학습] → 실험/Ablation → 한계/후속 → 코드·계보 연결) | Keshav 3-Pass / NeurIPS-ICLR 리뷰 기준 / Distill.pub 시각적 설명 원칙 혼합 | 학술적 엄밀성(CS224N/NeurIPS)과 직관적 시각 설명(Distill.pub/Lil'Log)을 실시간 HTML 씬 타임라인에 결합. |

### 0.2 전체 End-to-End 파이프라인 흐름 (추정/설계 제안)

```text
[입력: arXiv ID 또는 연구 주제]
   │
   ├─ (주제형) OpenAlex API(광범위 탐색) + Survey 논문 시드
   │          → Semantic Scholar API(isInfluential & intents=methodology)
   │          → 시간순 핵심 계보 DAG 확정
   │
   ├─ (논문 수집) arXiv /e-print/{id} (3초 1회, User-Agent 준수)
   │             → .tex / 수식 / 원본 그림 추출 (폴백: Marker / Docling)
   │
   ├─ (코드 수집) HF /api/papers/{id} → paperswithcode.co/api/v1/ → .tex URL 추출 → GitHub Search API
   │             → 공식 레포 + 참조 논문(백본) 레포 클론/조회
   │
   ├─ (구조 검증) 논문 메서드 + 공식 코드(forward, loss, config) + 참조 코드 대조
   │             → Architecture IR (JSON: 노드, 텐서 shape, norm 위치, skip, 수식, 코드 라인 매핑)
   │
   └─ (HTML 씬 생성) Architecture IR → 인라인 SVG + KaTeX + GSAP Timeline(paused: true)
                    → window.scene.seek(t) 규약의 실시간 HTML 강의 패키지 출력
```

---

## 1. 논문 → 공식 GitHub 저장소 찾기 (Papers with Code 종료/변화 이후 대안)

### 1.1 Papers with Code의 현재 상태 (확인한 사실)

- **Meta의 기존 서비스 종료 (2025년 7월)**: Meta가 운영하던 기존 `paperswithcode.com`은 **2025년 7월 공식 종료**되었으며, 기존 도메인 접속 시 Hugging Face의 트렌딩/Daily Papers 페이지로 리다이렉트되거나 깨진 링크가 발생했다.
  - 출처: [Coursera 기사 (검색 경유)](https://www.coursera.org/), [GitHub 커뮤니티 논의](https://github.com/huggingface/paperswithcode) (확인 날짜: 2026-11-28)
- **Hugging Face의 오픈소스 부활 (`paperswithcode.co`, 2026년)**: Hugging Face 오픈소스 팀(Niels Rogge 등 참여)이 기존 PWC 공개 백업 데이터를 기반으로 **`https://paperswithcode.co`** 를 새로 구축해 공개했으며, 코드베이스를 [`https://github.com/huggingface/paperswithcode`](https://github.com/huggingface/paperswithcode) 에 오픈소스로 유지하고 있다.
  - FastAPI 백엔드 + PostgreSQL(`pgvector`, `pg_trgm`) 하이브리드 검색, 11만 건 이상의 논문 인덱싱, AI 에이전트 기반 태스크/메서드/평가 결과 자동 추출, SOTA 배지, 논문 계보(선행/후속), HF 모델·데이터셋·Spaces 연동을 지원한다.
  - 공개 REST API는 기존 PWC 클라이언트와 호환되도록 `/api/v1/` 경로(`/api/v1/papers/`, `/api/v1/tasks/`, `/api/v1/datasets/`, `/api/v1/evaluations/`) 및 `/docs`(OpenAPI/Swagger)를 제공하며, nginx 단에서 주요 카탈로그 GET 요청에 대해 분당 약 120회 수준(burst 허용)의 레이트 리밋을 적용한다.
  - 출처: [`huggingface/paperswithcode` GitHub](https://github.com/huggingface/paperswithcode), [`paperswithcode.co`](https://paperswithcode.co) (확인 날짜: 2026-11-28)

### 1.2 자동화 가능한 논문→코드 매핑 경로 비교

| 경로 / API | 엔드포인트 / 방식 | 확인된 스펙 및 레이트 리밋 | 장점 | 한계 / 주의점 |
| :--- | :--- | :--- | :--- | :--- |
| **Hugging Face Daily Papers API** | `GET https://huggingface.co/api/papers/{arxiv_id}`<br>`GET /api/papers/search?q={kw}`<br>`GET /api/daily_papers` | 읽기 전용 공개 엔드포인트 (비공식 문서: [`0x0is1/hf-papers-api-docs`](https://github.com/0x0is1/hf-papers-api-docs)). 정확한 공식 레이트 리밋 수치는 **확인 못함**. | arXiv ID 하나로 연결된 GitHub 레포, HF 모델·데이터셋·Spaces 메타데이터를 한 번에 조회 가능. | 최신 AI/ML·LLM 논문 커버리지는 높으나, SLAM/로보틱스나 오래된 논문은 누락 가능(추정). |
| **신규 Papers with Code API** | `GET https://paperswithcode.co/api/v1/papers/`<br>(Swagger: `/docs`) | 카탈로그 GET 약 **120 req/min** (burst 허용). 기존 PWC 아카이브 11만+ 논문 포함. | 과거 PWC 데이터 + 신규 AI 큐레이션 + 태스크/벤치마크/계보까지 통합 조회. | 2026년 재출범 프로젝트로, 엔드포인트 정책 변경 가능성 모니터링 필요(추정). |
| **arXiv 공식 메타데이터 및 본문 링크 추출** | `export.arxiv.org/api/query` (`comment` 필드) + `.tex` 소스 내 `github.com/` URL 정규식 추출 | API **3초당 1회**(단일 연결). 메타데이터는 CC0 1.0. | 저자가 초록·주석(`Code: https://...`)·각주에 직접 적은 **가장 확실한 공식 레포** 확보 가능. | 출판 후 뒤늦게 공개된 레포나 프로젝트 페이지(`*.github.io`)를 한 번 더 타고 가야 하는 경우 있음. |
| **Semantic Scholar Graph API** | `GET /graph/v1/paper/ARXIV:{id}?fields=externalIds,openAccessPdf,url` | 무료 API 키(`x-api-key`) 기준 초기 **1 RPS** (무키 공유 풀은 피크 시 429 빈발). | `externalIds`(DOI, ArXiv, ACL 등) 정규화 및 합법적 `openAccessPdf` URL 확보에 최적. | GitHub 코드 저장소 전용 필드는 기본 제공하지 않음(**확인 못함** — 코드 링크 직접 추출보다는 ID 정규화 용도). |
| **GitHub Search API** | `GET https://api.github.com/search/repositories?q={arxiv_id}`<br>`GET /search/code?q={arxiv_id}` | 인증 시 Repo 검색 **30 req/min**(무인증 10 req/min), Code 검색 **10 req/min**(인증 필수). 쿼리당 최대 1,000건. | README·설명에 arXiv ID가 언급된 공식/비공식 구현체를 전수 탐색 가능. | 레이트 리밋이 매우 엄격함. 공식 레포와 제3자 재구현(unofficial)을 star 수·저자 일치 여부로 판별 필요(추정). |
| **CatalyzeX** | `catalyzex.com` (웹/개발자 API) | AI/ML 논문-코드 자동 매핑 특화 서비스. **정확한 API 무료 티어 및 레이트 리밋 수치는 확인 못함**(플랫폼 등록 후 확인 필요). | 별도 정규식/스크래퍼 없이 arXiv ID 기반 코드 매핑 제공. | 서드파티 상용/특화 서비스 의존성. |

- 출처: [`0x0is1/hf-papers-api-docs`](https://github.com/0x0is1/hf-papers-api-docs), [`huggingface/paperswithcode`](https://github.com/huggingface/paperswithcode), [GitHub REST API Docs](https://docs.github.com/en/rest/search/search), [Semantic Scholar API](https://api.semanticscholar.org/), [CatalyzeX](https://www.catalyzex.com/) (확인 날짜: 2026-11-28)

### 1.3 실전 권장 폴백 체인 (추정/설계 제안)

1. **1차**: `GET https://huggingface.co/api/papers/{arxiv_id}` 및 `https://paperswithcode.co/api/v1/papers/` 조회.
2. **2차**: arXiv `.tex` 소스(및 `comment` 필드)에서 `github.com/`, `gitlab.com/`, `*.github.io` 링크를 추출(프로젝트 페이지인 경우 1-hop 크롤링으로 GitHub 링크 확보).
3. **3차**: `GitHub Search API`로 `"{arxiv_id}" in:readme,description` 검색 후, 저자명/소속/프로젝트명 일치 여부로 공식(Official) 여부를 태깅(미일치 시 "비공식 구현체" 명시).

---

## 2. arXiv LaTeX 소스 & 그림 추출 파이프라인

### 2.1 arXiv 접근 정책 및 다운로드 엔드포인트 (확인한 사실)

- **소스 다운로드 URL**:
  - `https://arxiv.org/e-print/{arxiv_id}` 또는 `https://arxiv.org/src/{arxiv_id}` (예: `2301.00001`).
  - 단일 gzipped `.tex` 파일 또는 다수의 `.tex`, 매크로(`.sty`), 참고문헌(`.bib`/`.bbl`), 그림(`.pdf`, `.eps`, `.png`, `.jpg`)이 담긴 **`.tar.gz` 아카이브**를 반환한다.
  - 출처: [arXiv Help / Source](https://info.arxiv.org/help/api/user-manual.html), [arXiv API Terms of Use](https://info.arxiv.org/help/api/tou.html) (확인 날짜: 2026-11-28)
- **Rate Limit (3초 규칙)**:
  - 표준 arXiv API(`export.arxiv.org/api/query`)는 **단일 연결 기준 3초당 1회 이하** 요청을 요구한다. 동시 다중 스레드 요청 시 HTTP `429 Too Many Requests` 또는 IP 차단이 발생한다.
  - 단일 쿼리 최대 결과는 30,000건(요청당 `max_results` 최대 2,000건).
  - 출처: [arXiv API User's Manual](https://info.arxiv.org/help/api/user-manual.html), [arXiv API TOU](https://info.arxiv.org/help/api/tou.html) (확인 날짜: 2026-11-28)
- **User-Agent 정책**:
  - `python-requests/x.xx` 같은 기본 헤더 대신, 애플리케이션 이름과 연락처를 포함한 명시적 `User-Agent` (예: `PeripatoResearch/1.0 (mailto:contact@example.com)`)를 설정해야 한다.
  - 출처: [arXiv API TOU](https://info.arxiv.org/help/api/tou.html) (확인 날짜: 2026-11-28)
- **저작권 및 대량 수집(Bulk Access) 주의**:
  - 메타데이터는 **CC0 1.0(퍼블릭 도메인)**이지만, **E-print(PDF/LaTeX 원문)는 퍼블릭 도메인이 아니며** 저자가 부여한 라이선스(arXiv 비독점 배포권 또는 CC BY 등)를 따른다. 대규모 재배포는 금지된다.
  - 대량 메타데이터 수집은 API 대신 **OAI-PMH**를, 대량 원문은 Amazon S3/Kaggle 공식 벌크 채널을 사용해야 한다. *(Peripato처럼 강의 1편당 1~20편의 논문을 온디맨드로 내려받아 분석하는 워크플로우는 3초 규칙과 로컬 캐싱만 지키면 정책에 부합한다 — 추정.)*

### 2.2 `.tex` 파싱 및 수식·표·그림 추출 방법

1. **아카이브 해제 및 메인 `.tex` 탐색 (확인한 사실 + 추정)**:
   - `tar -xzf` 또는 `gzip` 해제로 분기(매직 바이트로 tar.gz / 단일 gzip / 순수 PDF 여부 판별).
   - `\documentclass` 및 `\begin{document}`를 포함하는 최상위 `.tex` 파일을 찾고, `\input{...}`, `\include{...}`를 재귀적으로 전개(flatten)한다.
2. **구조적 변환 (`LaTeXML` / `ar5ivist`) (확인한 사실)**:
   - arXiv 공식 HTML(`arxiv.org/html/{id}`) 및 `ar5iv`의 기반 엔진인 **LaTeXML** (`latexmlc --destination=paper.html main.tex`)을 사용하면 LaTeX 소스를 **시맨틱 HTML5 + MathML**로 변환하고 그림 참조를 보존한다.
   - 환경 구축 부담을 줄이기 위해 arXiv 프로덕션 파이프라인을 본뜬 컨테이너 도구(`ar5ivist` / `latexml-lab`)나 Rust 기반 고속 재구현(`latexml-oxide`)도 활용 가능하다.
   - 출처: [arXiv HTML / LaTeXML 생태계](https://github.com/brucemiller/LaTeXML) (확인 날짜: 2026-11-28)
3. **수식·표·그림 직접 추출 (추정/설계 제안)**:
   - **수식**: `equation`, `align`, `gather`, `\[...\]`, `$...$` 블록 및 사용자 정의 `\newcommand`/`\DeclareMathOperator` 매크로를 함께 추출해 KaTeX/MathJax 렌더링 시 매크로 미정의 오류를 방지한다.
   - **표**: `\begin{table}` ~ `\begin{tabular}` 블록을 파싱해 벤치마크 수치(정확도, 지연시간, 파라미터 수)를 JSON/CSV로 구조화한다.
   - **그림**: `\includegraphics[...]{path}`로 참조된 원본 `.pdf`, `.eps`, `.png` 파일을 수집하고, 벡터 그림(`.pdf`, `.eps`)은 `pdf2svg` 또는 `dvisvgm`으로 웹용 SVG로 변환한다.
   - **TikZ 그림**: `\begin{tikzpicture}...\end{tikzpicture}` 블록은 별도 `standalone` 문서로 감싸 `latex` → `dvisvgm` 파이프라인으로 깨끗한 SVG를 추출한다.

### 2.3 PDF 보조(Fallback) 파싱 도구 비교 (확인한 사실)

비-arXiv 논문(IEEE/CVPR/ICRA PDF 등)이거나 저자가 LaTeX 소스를 올리지 않은 경우 PDF 파서가 필요하다.

| 항목 | **Marker** (DataLab / Vikhyat) | **IBM Docling** | **PyMuPDF / PyMuPDF4LLM** |
| :--- | :--- | :--- | :--- |
| **핵심 아키텍처** | Surya 레이아웃 엔진 + OCR/수식 특화 모델 (+ 선택적 LLM 패스) | 딥러닝 레이아웃 모델 + TableFormer (+ 선택적 VLM) | C 기반 MuPDF 코어 + 경량 ONNX 레이아웃 보조 |
| **LaTeX 수식 추출** | **매우 우수** (인라인/블록 수식을 깔끔한 `$...$`/`$$...$$` LaTeX로 변환) | 양호 (기업 문서 중심이라 고밀도 학술 수식은 간헐적 오류) | **취약** (글리프 추출 기반으로 수학 기호가 깨지기 쉬움) |
| **그림/캡션 추출** | 우수 (이미지 추출 및 Markdown 상대 경로 연결) | **매우 우수** (`DoclingDocument` JSON에 바운딩 박스·읽기 순서·캡션-그림 시맨틱 연결 보존) | 기본 (원시 이미지 스트림 덤프 가능하나 장식/도표 구분 불가) |
| **표 추출** | 우수 (Markdown 렌더링 최적화) | **매우 우수** (TableFormer 기반 구조 보존) | 보통/취약 (다단·무테두리 표에서 셀 밀림 발생) |
| **하드웨어 / 속도** | **GPU 강력 권장** (CPU에서는 Vision Transformer 추론이 매우 느림) | CPU 친화적 (초기 1~2GB 모델 다운로드, GPU 시 고속) | **순수 CPU 초고속** (~250MB, 모델 다운로드 불필요) |
| **라이선스** | GPL-3.0 (코드) + RAIL-M (가중치 상업 제한) | **MIT** (상업·배포 제약 없음) | AGPL-3.0 / 상업 듀얼 라이선스 |

- 출처: [Docling vs Marker vs PyMuPDF 비교 (PyMuPDF 공식/기술 벤치마크)](https://pymupdf.io/), [IBM Docling GitHub](https://github.com/docling-project/docling), [Marker GitHub](https://github.com/datalab-to/marker) (확인 날짜: 2026-11-28)
- **Peripato 적용 전략 (추정)**: 1순위 `arXiv .tex 소스` → 2순위(GPU 가용 + 수식 밀집 논문) `Marker` → 3순위(CPU 환경 / 상업 라이선스·구조화 JSON 중시) `IBM Docling` → 단순 텍스트/메타 빠른 스캔은 `PyMuPDF4LLM`.

---

## 3. 코드와 논문 대조로 모델 구조를 정확히 그리는 방법

### 3.1 논문 그림이 부정확하거나 모호한 대표적 이유 (추정/실무 패턴)

LLM·RL·SLAM 논문의 Figure 1/2는 지면 제약과 개념적 강조 때문에 실제 구현과 다음의 차이를 흔히 가진다.
1. **텐서 차원(Shape) 및 브로드캐스팅 생략**: `(B, T, D)`가 Multi-Head Attention/GQA에서 `(B, H_kv, G, T, d_k)`로 reshape·repeat되는 과정이나 SLAM의 포인트 클라우드/복셀 차원 변환이 생략됨.
2. **Normalization·Residual(Skip Connection) 위치 모호성**: Pre-LN vs Post-LN, RMSNorm vs LayerNorm, QK-Norm 유무, Residual 가산 직전/직후 Dropout·Scaling 위치.
3. **참조 논문(백본/모듈)의 블랙박스 처리**: "We use a standard ViT/DiT/ResNet/PPO Actor-Critic backbone"으로만 표기하고, 실제로는 **참조 레포의 특정 커밋/모듈**에서 일부 레이어(예: RoPE 적용 위치, SwiGLU hidden dim `8/3 * d`, Advantage normalization)를 가져다 쓰거나 미세 수정함.
4. **학습 시와 추론 시의 경로 분기**: KV-Cache, Teacher Forcing vs Autoregressive decoding, EMA Target Network(RL/SSL), Stop-gradient(`detach()`) 위치.

### 3.2 자동 그래프 추출 도구의 현실적 한계 (확인한 사실)

PyTorch 코드에서 곧바로 모델 그림을 뽑는 기존 도구들은 다음과 같은 한계가 확인되었다.

| 도구 | 동작 원리 | 확인된 한계 |
| :--- | :--- | :--- |
| **`torch.fx.symbolic_trace`** | 파이썬 바이트코드/Proxy 기반 심볼릭 실행 | **동적 제어 흐름**(`if x.sum() > 0:` 등 데이터 의존 분기)에서 즉시 실패. NumPy 등 외부 호출 및 `torch.nonzero` 같은 데이터 의존 shape 미지원. `torch.compile` 래핑 모듈과 충돌. |
| **`TorchView`** | Forward pass 추적 (`device='meta'`로 메모리 절감 가능) | 외부 **Graphviz(`dot`)** 바이너리 필수. 대형 LLM/트랜스포머에서 노드·shape가 과밀해져 겹침/클리핑/브라우저 렌더링 저하 발생. 커스텀 라우팅 시 그래프 단절 가능. |
| **`Torchviz`** | 실제 텐서 실행 후 Autograd `grad_fn` DAG 추출 | 모든 연산·기울기 노드가 노출되어 ResNet/LSTM만 되어도 **읽기 불가능한 그래프 폭발**. 실제 메모리(CPU/CUDA) 필요(대형 모델 OOM). in-place 연산(`add_()`) 시 추적 깨짐. |

- 출처: [PyTorch `torch.fx` 공식 문서](https://pytorch.org/docs/stable/fx.html), [TorchView GitHub](https://github.com/mert-kurttutan/torchview), [Torchviz GitHub](https://github.com/szagoruyko/pytorchviz) (확인 날짜: 2026-11-28)

### 3.3 추천 워크플로우: 코드·논문 교차 검증 → Architecture IR (JSON) (추정/설계 제안)

자동 트레이서에만 의존하지 않고, **정적 코드 분석 + 참조 레포 추적 + LLM 교차 검증**으로 **표준 중간 표현(Architecture IR JSON)**을 생성한 뒤 시각화 엔진에 넘기는 4단계 파이프라인을 권장한다.

1. **1단계: 진입점(Entrypoint) 및 설정(Config) 수집**
   - 공식 레포에서 `model*.py`, `modeling_*.py`, `loss*.py`, `train*.py`, `configs/*.yaml` (Hydra/JSON/dataclass)을 탐색한다.
   - `nn.Module` 클래스 계층과 `forward()` 호출 그래프를 AST(Python `ast` / `tree-sitter`)로 추출한다.
2. **2단계: 참조 논문·외부 백본 코드 추적**
   - `import timm`, `from transformers import ...`, 또는 서브모듈/복사된 백본 파일을 식별한다.
   - 논문에서 "Following [Ref X]"로 생략된 모듈은 해당 참조 레포(또는 `transformers`/`timm`의 동일 모델 클래스)의 `forward()`까지 열어 실제 연산 순서를 확보한다.
3. **3단계: 논문 vs 코드 불일치(Discrepancy) 체크리스트 대조**
   - LLM 에이전트가 논문 `.tex`의 Method/Appendix와 실제 `forward()`/`loss()`를 나란히 대조해 아래 5대 항목을 검증한다:
     - (a) 텐서 Shape 전파 (`[B, L, D]` → `[B, H, L, d]`)
     - (b) Norm/Activation/Skip 연결 순서 및 `detach()`(stop-gradient) 위치
     - (c) 손실 함수 수식 vs 실제 코드의 가중치·reduction(`mean` vs `sum`)·마스킹
     - (d) 학습 설정(Optimizer, LR schedule, Warmup, Batch size, Precision, Clip grad)
     - (e) 논문과 코드가 다른 경우 **`discrepancy_note`** 필드에 명시(교수 강의에서 매우 가치 높은 인사이트).
4. **4단계: Architecture IR (JSON) 출력 스키마 (예시)**

```json
{
  "model_name": "ExampleTransformerBlock",
  "source_refs": {
    "paper_section": "Section 3.2, Eq. (4)-(6)",
    "code_file": "models/modeling_example.py:L142-L198",
    "upstream_backbone": "huggingface/transformers:LlamaDecoderLayer"
  },
  "nodes": [
    {
      "id": "norm1",
      "label": "RMSNorm",
      "group": "attn_block",
      "latex": "\\text{RMSNorm}(x)",
      "in_shape": "[B, T, D]",
      "out_shape": "[B, T, D]",
      "code_ref": "L152"
    },
    {
      "id": "gqa",
      "label": "Grouped-Query Attention + RoPE",
      "group": "attn_block",
      "latex": "\\text{softmax}\\left(\\frac{Q_r K_r^T}{\\sqrt{d_k}}\\right)V",
      "in_shape": "[B, T, D]",
      "out_shape": "[B, T, D]",
      "params": {"n_heads": 32, "n_kv_heads": 8, "head_dim": 128},
      "code_ref": "L154-L168"
    }
  ],
  "edges": [
    {"id": "e1", "from": "input", "to": "norm1", "tensor": "x", "shape": "[B, T, D]", "kind": "main"},
    {"id": "e_res1", "from": "input", "to": "add1", "tensor": "residual", "shape": "[B, T, D]", "kind": "skip"}
  ],
  "animation_steps": [
    {"step": 1, "t_range": [0.0, 4.0], "highlight_nodes": ["norm1"], "highlight_edges": ["e1"], "caption": "Pre-LN 적용 (논문 그림엔 생략되었으나 코드 L152에 존재)"}
  ],
  "discrepancies": [
    "논문 Fig. 2는 Post-LN처럼 보이나 공식 코드 L152는 Pre-RMSNorm을 사용함."
  ]
}
```

---

## 4. 모델 구조 그림 그리는 도구 비교 (HTML + `window.scene.seek(t)` 애니메이션 기준)

Peripato는 실시간 HTML 패키지에서 **`window.scene.seek(t)`** 를 호출했을 때 임의의 시각 `t`의 화면 상태(노드 하이라이트, 텐서 데이터 흐름, 수식 등장, 줌/포커스)를 **결정론적(deterministic)으로 즉시 재현**해야 한다.

### 4.1 도구별 상세 비교표 (확인한 사실 + `seek(t)` 적합성 평가)

| 도구 | 레이아웃 방식 | 정밀 제어 (위치·간격·포트) | 수식(LaTeX) 지원 | `window.scene.seek(t)` 애니메이션 적합성 | 종합 평가 (Peripato 기준) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **인라인 SVG 직접 생성 + GSAP** | 수동/알고리즘(ELK.js 등으로 좌표 계산 후 SVG 출력) | **최상** (픽셀·베지어 곡선·포트·레이어 완전 통제) | **우수** (KaTeX HTML `<foreignObject>` 또는 MathJax `tex2svgPromise()` SVG 직접 삽입) | **최상** — `gsap.timeline({ paused: true })` + `tl.seek(t, true)`로 임의 시각 `t` 즉시 스크러빙, `strokeDashoffset` 데이터 흐름, 노드 강조, 카메라 `viewBox` 패닝 모두 완벽 지원. | **1순위 추천** (핵심 모델 구조·수식·데이터 흐름 강의 씬) |
| **D2 (`terrastruct/d2`)** | 자동 플러그인 엔진 (`dagre`, **`ELK`**, `TALA`) | 중상 (컨테이너·그리드·방향·테마·`sketch` 모드 지원) | **네이티브 지원** (Go 포팅 `mathjax-go` 내장, `\|tex ... \|` 블록 → SVG 변환) | **중** — 자체 멀티보드 애니메이션(`animate-interval`)은 시간 기반 자동 루프 SVG를 생성하므로 `seek(t)` 직접 제어는 불가. 단, 단일 SVG 출력 후 DOM 요소에 GSAP 바인딩은 가능(단, 자동 생성 ID/구조 파싱 필요). | **2순위 추천** (빠른 전체 시스템 개요, 논문 계보 DAG, 초안 생성) |
| **Mermaid.js** | 자동 (`dagre`, `elk` 일부) | 하 (복잡한 Skip connection·다중 포트·서브그래프 겹침 제어 어려움) | **지원** (KaTeX 활성화 시 `<foreignObject>` 내부 `.katex` 렌더링) | **중상** — `await mermaid.render()` 후 `.node`, `.edgePath`, `.katex`를 선택해 GSAP `tl.seek(t)` 연결 가능. 단, `<foreignObject>` 스케일 시 브라우저 흐림 주의. | 단순 플로우차트·시퀀스 다이어그램에 적합. 정밀 아키텍처 도식엔 한계. |
| **TikZ → SVG (`dvisvgm` / `pdf2svg`)** | 수동 좌표/상대 배치 (최고 수준의 조판 정밀도) | **최상** (학술 논문 수준) | **최상** (실제 TeX 엔진 조판 → WOFF2/벡터 변환) | **중** — `dvisvgm`은 `\special{dvisvgm:raw <g id="...">}`로 SVG에 HTML `id`/`class` 주입 가능하므로 인라인 삽입 후 GSAP `seek(t)` 연동 가능. 반면 `pdf2svg`는 구조적 ID가 소실되어 애니메이션 부적합. TikZ 3.1+ `animations` 라이브러리는 SMIL 기반이라 `seek(t)` 제어에 부적합. | **특수 용도 추천** (논문 원본 TikZ 재활용, 복잡한 기하/SLAM 좌표계 도식) |
| **Graphviz (`dot` / Viz.js WASM)** | 자동 (계층형 DAG `dot`, 힘기반 `neato` 등) | 하 (미세한 시각 디자인·정렬 통제 어려움) | 기본 미지원 (HTML-like 라벨만 지원, LaTeX은 외부 MathJax/KaTeX 후처리 필요) | **중** — SVG 출력에 `id` 속성 부여 가능해 GSAP 연동은 가능하나, 미적 완성도·수식 결합이 번거로움. | 레이아웃 좌표 계산기(백엔드)로는 유용하나 최종 렌더러로는 비추천. |
| **Excalidraw** | JSON 기반 수동 배치 (`roughjs` 손그림 스타일) | 중 (프로그래매틱 JSON 생성 가능) | 플러그인/통합 환경(Obsidian/Confluence 등)에서 LaTeX 지원. 독립 JS 엔진의 네이티브 수식 렌더링 범위는 **확인 못함**. | **하~중** — JSON→SVG 내보내기 후 DOM 애니메이션은 가능하나, 정밀한 수식+텐서 흐름+`seek(t)` 타임라인 제어용으로는 구조가 비효율적. | 화이트보드/개념 스케치 톤이 필요할 때 보조 활용. |

- 출처: [D2 공식 문서 (LaTeX & Animation)](https://d2lang.com/tour/latex/), [D2 GitHub](https://github.com/terrastruct/d2), [Mermaid.js 공식 문서](https://mermaid.js.org/), [GSAP Timeline `.seek()` 문서](https://gsap.com/docs/v3/GSAP/Timeline/seek()/), [TikZ Animations 문서](https://tikz.dev/tikz-animations), [`dvisvgm` + TikZ ID 주입 가이드](https://polbarrachina.com/), [MathJax `tex2svgPromise`](https://docs.mathjax.org/) (확인 날짜: 2026-11-28)

### 4.2 Peripato의 `window.scene.seek(t)` 구현 권장 패턴 (추정/설계 제안)

- **하이브리드 레이아웃 + 인라인 SVG + GSAP**:
  1. 복잡한 그래프의 초기 `(x, y)` 좌표 계산이 필요하면 **ELK (`elkjs`)** 또는 **D2 (`--layout=elk`)** 로 겹치지 않는 직교(orthogonal) 라우팅 좌표를 산출한다.
  2. 최종 HTML 씬에는 모든 노드(`id="node-norm1"`), 엣지(`id="edge-res1"`), 텐서 배지(`class="tensor-shape"`), 수식(`MathJax.tex2svgPromise()` 또는 KaTeX 오버레이)을 **의미 있는 ID가 부여된 인라인 SVG**로 생성한다.
  3. 모든 애니메이션은 `const tl = gsap.timeline({ paused: true })`에 등록하고, `window.scene = { seek(t) { tl.seek(t, true); } }`로 연결한다.
  4. **이 방식의 결정적 이점**: 슬라이더를 앞으로/뒤로 이동하거나 영상 캡처(프레임 단위 렌더링)를 할 때 CSS transition이나 SMIL처럼 상태가 어긋나지 않고, **임의의 시각 `t`에서 100% 동일한 화면**을 보장한다.

---

## 5. 주제 조사 → 논문 계보를 발전 순서로 정렬하는 방법

### 5.1 학술 그래프 API 비교: OpenAlex vs Semantic Scholar (확인한 사실)

| 항목 | **OpenAlex API** | **Semantic Scholar Academic Graph API** |
| :--- | :--- | :--- |
| **기본 URL** | `https://api.openalex.org` | `https://api.semanticscholar.org/graph/v1` |
| **가격 / 크레딧 정책 (2025~2026 기준)** | 데이터 스냅샷은 완전 무료. API는 크레딧 기반 프리티어:<br>• **무키**: 일 $0.10 한도 (10 RPS)<br>• **무료 API 키**: 일 **$1.00 한도** (30 RPS, 자정 UTC 리셋, 커서 페이지네이션 지원)<br>• 단건 조회(Singleton) **$0(무료)**, 리스트+필터 **$0.10/1,000건**, 전문/시맨틱 검색 **$1.00/1,000건** | 무료 API 키(`x-api-key` 헤더) 발급 가능:<br>• **무키**: 공용 풀(전체 약 1,000 RPS 공유) — 피크 시 429 빈발<br>• **무료 API 키**: 초기 **1 RPS** (용도에 따라 상향 신청 가능) |
| **인용 / 참고문헌 조회** | • `referenced_works`: 참고문헌 OpenAlex ID 배열 (파이프 배치 `filter=openalex:W1\|W2\|...` 권장)<br>• `cited_by_api_url` 또는 `?filter=cites:W12345678` | • `GET /paper/{id}/references` (최대 limit ~1,000)<br>• `GET /paper/{id}/citations` (최대 limit ~1,000)<br>• `POST /paper/batch` (1회 최대 **500건** 배치 조회) |
| **지원 ID 형식** | OpenAlex ID(`W...`), DOI, arXiv 등 | S2 Hash, `CorpusId:`, `DOI:`, `ARXIV:`, `PMID:`, `PMCID:`, `ACL:` |
| **분야 분류 체계** | **Topics 4계층** (`/domains` → `/fields` → `/subfields` → `/topics`, 구 `Concepts` 대체). 논문별 주/부 토픽과 관련도 점수 제공. | `fieldsOfStudy` 등 제공 |
| **계보 정제 특화 기능** | 대규모 인용망·연도별 피인용 추이·토픽 필터링에 압도적 속도(30 RPS) | • **`influentialCitationCount`**: 영향력 있는 피인용 수<br>• **`isInfluential`** (boolean): 단순 언급이 아닌 핵심 영향 여부<br>• **`intents`**: `["background", "methodology", "result"]` (SciCite 기반, 전문 보유 논문 한정)<br>• **`contexts`**: 실제 인용 문맥 원문 발췌 |

- 출처: [OpenAlex 공식 도움말/API 문서](https://help.openalex.org/), [OpenAlex Pricing & Rate Limits](https://openalex.org/), [Semantic Scholar API 공식 문서](https://api.semanticscholar.org/) (확인 날짜: 2026-11-28)

### 5.2 주제 조사 → 발전 순서 계보(Lineage) 구축 5단계 파이프라인 (추정/설계 제안)

특정 주제(예: "3D Gaussian Splatting SLAM", "RLHF → DPO → GRPO", "Long-Context Attention")를 입력받아 **발전 순서대로 정리된 계보 트리(DAG)**를 만드는 실전 절차다.

1. **1단계: 서베이(Survey) 및 고인용 시드 논문 확보 (OpenAlex)**
   - OpenAlex에서 `search="{주제}"` + `filter=topics.id:...` 로 최신 Survey 논문 2~3편과 연도별 고인용 논문 상위 20~30편을 고속 수집한다(30 RPS).
   - 최신 Survey 논문의 `.tex` 소스(또는 `referenced_works`)에서 분류 체계(Taxonomy)와 핵심 이정표(Milestone) 논문 목록을 시드 집합 $S_0$로 추출한다.
2. **2단계: 1-hop 양방향 인용망 확장 (OpenAlex + S2 Batch)**
   - 시드 집합 $S_0$의 `referenced_works`(선행 연구)와 `cites:`(후속 연구)를 수집해 후보 그래프 $G = (V, E)$를 만든다.
   - 후보 논문의 arXiv/DOI ID를 Semantic Scholar `POST /graph/v1/paper/batch` (500건 단위)로 정규화하고 `influentialCitationCount`, `citationCount`, `year`, `publicationDate`를 확보한다.
3. **3단계: "단순 배경 인용" 제거 및 "방법론 계승" 간선 추출 (Semantic Scholar)**
   - 상위 후보 논문들에 대해 `GET /paper/{id}/references?fields=isInfluential,intents,contexts,citedPaper`를 호출한다.
   - **계보 간선 필터 규칙**: `isInfluential == true` 이거나 `intents`에 `"methodology"` 또는 `"result"`가 포함된 간선만 유지한다. (단순 `"background"` 인용은 계보 트리에서 가지치기)
4. **4단계: 계보 DAG 구성 및 위상 정렬(Topological + Chronological Sort)**
   - 간선 방향을 `선행 논문(t_1) → 후속 논문(t_2)` ($t_1 \le t_2$)으로 정규화해 비순환 방향 그래프(DAG)를 구성한다.
   - `contexts` 텍스트(예: *"Unlike PPO, GRPO removes the value model by..."*)를 LLM으로 요약해 각 간선에 **"무엇을 극복/개선했는가(Delta)"** 라벨을 붙인다.
   - 시간순 + 분기(Branch)별 클러스터링으로 강의 챕터 순서를 확정한다.
5. **5단계: 계보 시각화**
   - 확정된 계보 DAG를 타임라인 축(X축: 연도/분기, Y축: 접근법 갈래)으로 배치하고, `window.scene.seek(t)`에 맞춰 시드 논문 → 한계 제기 → 후속 돌파구 순으로 간선과 Delta 라벨이 점등되도록 렌더링한다.

---

## 6. 논문 리뷰 표준 형식 사례 및 Peripato 강의 섹션 매핑

### 6.1 주요 학회·대학·커뮤니티의 표준 형식 (확인한 사실)

1. **NeurIPS / ICLR 공식 리뷰 가이드라인 (OpenReview)**:
   - 평가 5대 축: **Soundness(기술적 타당성)**, **Originality(독창성)**, **Significance(영향력)**, **Clarity(명확성)**, **Reproducibility(재현성 — 의사코드·하이퍼파라미터·데이터셋·코드)**.
   - 표준 양식: `Summary & Contributions` → `Strengths` → `Weaknesses` → `Questions` → `Limitations & Societal Impact`.
   - 출처: [NeurIPS Reviewer Guidelines](https://neurips.cc/), [ICLR Reviewer Guide](https://iclr.cc/), [OpenReview](https://openreview.net/) (확인 날짜: 2026-11-28)
2. **Stanford CS224N / CS231N 프로젝트 보고서 템플릿**:
   - 구조: `Abstract` → `Introduction(문제·동기)` → `Related Work` → `Dataset / Data Processing` → `Technical Approach(모델 구조·손실 함수·최적화)` → `Experiments(구현 디테일·지표·베이스라인·Ablation)` → `Conclusion & Future Work`.
   - 출처: [Stanford CS224N / CS231N](https://web.stanford.edu/class/cs224n/) (확인 날짜: 2026-11-28)
3. **S. Keshav, *How to Read a Paper* (3-Pass & 5 Cs)**:
   - Pass 1(**5 Cs**: Category, Context, Correctness, Contributions, Clarity) → Pass 2(그림·그래프·증거 정밀 검토 및 미지 용어/선행 연구 표시) → Pass 3(가정 비판·가상 재구현으로 방법론의 허점과 후속 아이디어 도출).
   - 출처: [ACM SIGCOMM CCR — S. Keshav](https://ccronline.sigcomm.org/) (확인 날짜: 2026-11-28)
4. **Distill.pub (Explorable Explanations)**:
   - 전통적 PDF의 밀도 높은 수식 나열 대신 **인간의 직관적 이해·시각적 명확성·인터랙티브 위젯**을 최우선 심사 기준으로 삼은 ML 학술 저널(현재 휴간 상태이나 인터랙티브 기술 문서의 표준으로 자리잡음).
   - 출처: [Distill.pub](https://distill.pub/) (확인 날짜: 2026-11-28)
5. **Lil'Log (Lilian Weng) & Papers We Love**:
   - **Papers We Love**: 역사적 맥락(Origin Story / "So What?")과 엔지니어링 관점의 공개 토론 강조.
   - **Lil'Log**: 선행 개념·기호 정의 → 시각 우선(Visual-first) 단계별 다이어그램(Progressive Disclosure) → 수식의 직관적 해석(각 항의 의미와 극한 거동) → 비판적 한계 분석.
   - 출처: [Lil'Log](https://lilianweng.github.io/), [Papers We Love](https://paperswelove.org/) (확인 날짜: 2026-11-28)

### 6.2 Peripato 강의 섹션 표준 매핑 제안 (추정/설계 제안)

위 5개 레퍼런스를 종합해, 교수의 깊은 기술 강의를 실시간 HTML(`window.scene.seek(t)`)로 구성할 때 사용할 **Peripato 6단계 표준 섹션 매핑**을 제안한다.

| Peripato 강의 섹션 | 차용한 표준 출처 | 필수 포함 콘텐츠 (논문 + 코드 대조) | HTML `seek(t)` 시각화 씬 유형 |
| :--- | :--- | :--- | :--- |
| **1. 문제 정의 & 역사적 맥락** | Papers We Love, Keshav(Context), CS224N | 기존 방법의 병목/한계, 이 논문이 계보에서 차지하는 위치("So What?") | 계보 미니맵에서 직전 선행 논문과 한계점(병목) 하이라이트 |
| **2. 핵심 Contribution** | NeurIPS/ICLR Summary, Keshav(5 Cs) | 3줄 이내 핵심 기여 요약 + 기존 대비 변경점(Delta) 한눈에 비교 | Before vs After 구조 비교 스플릿 뷰 |
| **3. 구현 방법 심층 해부** *(핵심)* | CS224N Technical Approach, Lil'Log, Distill.pub | • **3-1. 모델 구조**: 논문+코드+참조 백본 대조 완성도, 텐서 shape·Norm·Skip 명시, 논문-코드 불일치 노트<br>• **3-2. 데이터셋 & 전처리**: 데이터 규모, 파이프라인, 마스킹/토크나이징<br>• **3-3. 손실 함수**: 수식 각 항의 직관적 의미 + 실제 코드(`loss.py`) 매핑<br>• **3-4. 학습 설정**: Optimizer, LR/Warmup, 배치, 정밀도, 추론/학습 분기 | **인라인 SVG + GSAP `seek(t)`**: 텐서가 입력→블록→출력으로 흐르며 각 단계의 shape·수식·코드 라인이 순차 점등 (Progressive Disclosure) |
| **4. 실험 결과 & Ablation** | NeurIPS Soundness, Keshav Pass 2 | 메인 벤치마크 표/그래프, 핵심 Ablation Study(어느 모듈이 진짜 성능을 올렸는가), 계산 비용/지연시간 | 인터랙티브 차트/표 하이라이트 (베이스라인 대비 상승폭 및 Ablation 제거 시 하락폭 강조) |
| **5. 한계·비판적 검토 & 후속 연구** | NeurIPS Limitations, Keshav Pass 3, Lil'Log | 저자 명시 한계 + 코드/실험에서 드러난 숨은 제약(스케일링, 가정 위반 등) + 후속 논문(계보 연결) | 계보 트리에서 본 논문 이후 파생된 후속 돌파구 노드 점등 |
| **6. 코드·레퍼런스 부록** | NeurIPS Reproducibility | 공식/참조 GitHub 링크, 핵심 파일·라인 번호 인덱스, 재현 체크리스트 | 클릭 가능한 코드 스니펫 & 원본 arXiv/GitHub 링크 패널 |

> **참고 (강의 유형별 변형 — 추정)**:  
> - **단일 논문 강의**: 위 1~6단계를 그대로 적용하되 3단계(구현 방법)에 전체 시간의 45~55%를 배정한다.  
> - **계보 강의(주제 조사)**: 5장의 계보 DAG를 척추(Spine)로 삼아 각 이정표 논문마다 축약된 `문제(직전 한계) → 핵심 아이디어(Delta) → 구조 변화 SVG → 핵심 실험`을 연쇄적으로 전개한다.
