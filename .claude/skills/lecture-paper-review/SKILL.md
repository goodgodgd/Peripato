---
name: lecture-paper-review
description: 논문 한 편(arXiv 링크·ID, PDF, 논문 제목)으로 Peripato 리뷰 강의를 만들 때 쓴다. 자료조사(원문 PDF와 LaTeX, 공식 GitHub 코드와 참조 코드, 선행·후속 연구, Claude 유튜브 조사)와 강의 구현(고정 11장면 형식, 코드로 새로 그린 구조도, 시각화 패턴, 2인 대본)을 정한다.
---

# 논문 리뷰 강의

요청 예: "논문 리뷰 2303.04137", "이 PDF 리뷰해줘", "DINOv2 리뷰 15분".
기본 15–20분, 11장면. 구현 방법(구조·손실·데이터·학습)에 전체의 약 절반.

## 1. 자료조사 방법

### 1.1 1차 원천 (사실·수치·코드의 유일한 근거)
1. **원문 PDF**: 먼저 원문 PDF를 받아 `sources/pdf/{id}.pdf`에 둔다 (arXiv `https://arxiv.org/pdf/{id}`, 요청 간격 3초 이상, User-Agent에 `Peripato`). arXiv가 아니면 학회·저자 페이지의 PDF. **이 PDF가 작업의 기준이다**: 내용·쪽 번호·표 번호·그림 번호는 PDF로 확인하고 출처에도 PDF 쪽을 적는다. 선행·후속 연구(5번)와 참조 논문(3번)도 강의에 인용하면 PDF를 받는다.
   **LaTeX 소스는 보조**다: `https://arxiv.org/e-print/{id}`를 받아 tar.gz/gzip을 판별해 풀고 메인 `.tex`의 `\input`을 펼쳐 `sources/paper/`에. 수식을 정확히 옮기거나 그림 원본 파일이 필요할 때 쓰고, 내용이 PDF와 다르면 PDF(최신 판)를 따른다.
2. **공식 코드**: ① `https://huggingface.co/api/papers/{arxiv_id}`, `https://paperswithcode.co/api/v1/papers/?arxiv_id={id}` → ② LaTeX 본문·각주·arXiv comment의 `github.com`·`*.github.io` 링크 → ③ GitHub 검색 `"{arxiv_id}" in:readme,description` (저자·소속이 맞을 때만 "공식", 아니면 "비공식 구현"). `sources/code/`에 얕게 클론, 커밋 해시 기록. 없으면 "공식 코드 없음"을 강의에서 말한다.
3. **참조 추적**: "Following [X]"로 생략된 모듈은 참조 논문과 그 코드(timm·transformers의 같은 클래스 포함)까지 연다 → `arch-diagram` 스킬로 `arch.json`.
4. **논문–코드 대조**: shape, 정규화·활성화·skip 순서, stop-gradient, 손실 가중치·reduction·마스킹, 옵티마이저·학습률·배치·정밀도·스텝 수, **학습 경로와 추론 경로의 차이**(teacher forcing, EMA, DDIM 등). 다르면 `arch.json`의 `discrepancies`.
5. **맥락**: 직전 선행 연구 1–3편, 주요 후속 연구 2–4편 (Semantic Scholar/OpenAlex).

### 1.2 유튜브 조사 (새 지식이 필요할 때만, `youtube-research` 스킬)
- 사용자가 직접 만든 시스템을 설명하는 강의면 생략하고 그 사실을 `sources/index.json`에 남긴다(스킬 1절).
- 1.1과 병렬로 유튜브 조사 세션(`claude -p`)을 띄운다. 검색어: 논문명 + explained, 약칭 + architecture, 저자 발표 영상.
- 특히 받아 올 것: **20초 장난감 반례**(T5: 기존 방법이 왜 실패하나를 2D 점 몇 개로), 청취자가 가장 헷갈리는 수식 항, 구조를 거시 → 미시(S1)로 푸는 순서, 학습/추론 차이를 보여 주는 방법.

### 1.3 산출물
`sources/index.json`(URL·커밋·날짜·유튜브 조사 session_id), `sources/youtube_research.json`, `notes.md`(유튜브 참고 절 포함), `arch.json`, `glossary.json`.

## 2. 강의 구현 방법

### 2.1 장면 순서 (고정 11장면)

| # | 장면 | 반드시 담을 것 | 패턴 · 움직임 |
|---|---|---|---|
| 0 | 한눈에 | 세 줄 요약, 리뷰 순서, 계보 속 위치 한 줄 | N1 표지·목차 칩 · (정지). 칩은 중간 요약(N2)과 10번에 다시 쓴다 |
| 1 | 문제 정의 | **장난감 반례 먼저**, 그다음 기술적 정의 | T5 장난감 반례 · instead-of |
| 2 | Contribution | 3–4개, before → after | C1 좌우 대조 · instead-of |
| 3 | 모델 구조 ① 거시 | 2–4블록 전체 흐름, 입력·출력 | S1 거시 → 미시 줌(A 장면, F1 흐름선·M2 모양 라벨 곁들임) · growing-pipeline + data-move |
| 4 | 모델 구조 ② 미시 | 핵심 블록 내부, 조건 주입 방식, **논문과 코드가 다른 점**, 학습/추론 경로 분리 | S1 거시 → 미시 줌(B 장면) · pass-through, 학습/추론 갈림은 step-aside |
| 5 | 손실 함수 | 수식(KaTeX) + 각 항을 말로 + 코드 위치(`파일:줄`) | E1 기호 색 = 도형 색 · highlighter(읽는 항), 가중치가 뜻이면 param-motion |
| 6 | 데이터셋 · 학습 설정 | 과제·규모·전처리·지표 + 옵티마이저·학습률·배치·정밀도·학습 vs 추론 | N5 설정 목록(카드 2장, 숫자는 화면에만) · (정지) |
| 7 | 핵심 코드 | 10줄 안팎 의사코드, 실제 코드 위치 | K1 코드 덩어리 강조 · highlighter, 줄이 그림 요소를 만들면 code-to-figure |
| 8 | 실험 결과 | 주 결과, ablation(무엇이 진짜 효과였나), 비용. **수치는 원문 표에서만**, 표 번호 | C2 표는 한 행씩 켜기 · bars-plateau 또는 one-side-grows, 뜻밖의 값은 flash-value |
| 9 | 한계 · 후속 | 저자가 밝힌 한계 + 코드에서 드러난 제약 + 후속 논문 | T6 시간축 계보(작게) · fan-out |
| 10 | 정리 · 복습 | 세 문장 정리, "내 연구에 쓴다면?" (운전 중 청취자를 위해 마지막 정리는 따로 둔다) | N3 정리·복습(0번 칩을 모두 체크) · (정지) |

`outline.json` 장면마다 이 칸을 `"pattern": "<번호> <이름>"`과 `"motion": "<처방 id>"`(둘 이상이면 `["growing-pipeline", "data-move"]` 목록)로 옮긴다. 개념 장면(번호 글자 S F M P T C A E)에 움직임 처방이 없거나 `focus-shift`뿐이면 `lesson.py lint`가 실패한다. N·K 장면은 움직임이 강제가 아니다. "(정지)"면 `motion`을 적지 않는다. 처방의 뜻과 수치는 `concept-viz` 6절.

### 2.2 대본 포인트 (`dialogue-script` 규칙 위에)
- 전문 용어는 한글로 옮기지 않고 영어 그대로 쓴다(attention, backbone, loss function, reward, policy …). 문장 뼈대는 한국어 (`dialogue-script` 2.1절).
- 첫 줄은 장난감 반례에서 나온 질문 ("정답 행동이 둘이면 평균은 어디로 갈까요?").
- 저자 주장 / 코드로 확인한 것 / 해설자의 해석을 말로 구분한다.
- 장면 4에서 `discrepancies`를 한 번은 말한다. 교수에게 가장 값진 정보다.
- 실험은 숫자를 줄줄 읽지 않는다. 요점 한 줄 + 표 번호.
- 파토: "그럼 결국 ○○랑 뭐가 달라요?"(비교), 헷갈리는 표기 짚기.
- 장면 5 뒤(약 8–10분 지점)에 15초 중간 요약 (N2 진행 체크포인트, 0번 칩 재사용).

### 2.3 검수
- [ ] 모든 수치에 표·절 번호. 확인 못 한 것은 "확인 필요".
- [ ] 구조도 노드마다 `파일:줄` 근거, `discrepancies`를 말했다.
- [ ] 유튜브 참고는 구조·비유만, 문장·그림 복제 없음. 출처 탭에 "설명 구성 참고" 표기.
- [ ] `scene-author`의 자동 레이아웃 검사 통과.
- [ ] `reading.json`이 있고 `lesson.py check`가 경고 없이 CLEAN (`reading-notes`).
- 화면 예시: `/home/ian/work/Peripato/design/paper-review.html`
- 테마와 템플릿: `theme-templates` 스킬. 템플릿은 모든 유형이 같이 쓰는 목록 하나다(`/home/ian/work/Peripato/design/themes/TEMPLATES.md`). 장면마다 정보의 모양으로 고르고, 맞는 것이 없으면 새 템플릿을 만들어 네 테마 모두에 더한다. 이 유형에서 자주 쓰는 순서: 표지 · 한눈에 · 문제 정의 · 이전과 이후 · 블록 흐름 · 블록 확대 · 수식 항 읽기 · 두 묶음 · 코드와 설명 · 막대 비교 · 한계 · 후속 · 정리 · 복습.

## 터치 퀴즈와 한 줄 요약

페이지 끝 "기억할 한 줄"(`takeaway`)과 개념 2–4페이지마다의 터치 객관식(`quiz`)은 `recall-aids` 스킬로 정한다. 꼭 기억할 내용이 있는 페이지에만 넣고, 위 장면 표에 따로 "퀴즈 장면"을 만들지 않는다.

## 읽기 자료

대본이 승인되면 포장 전에 편마다 `reading.json`(장면마다 요약과 상세 해설)을 `reading-notes` 스킬로 쓴다. 따로 부탁받지 않아도 만들고, 승인을 따로 받지 않는다. 손실 함수의 유도, 구조도의 shape, 실험 조건, 논문과 코드의 차이가 상세 해설의 중심이다.
