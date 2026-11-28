# Peripato 심화 조사 07: 유튜브 강의·설명·시각화 사례 및 공통 시각화 문법

> **조사·확인일**: 2026-11-28  
> **조사 방법**: `yt-dlp` (`2026.10.21`, `/home/ian/.pyenv/versions/3.12.8/bin/yt-dlp`)로 유튜브 실제 영상 메타데이터·챕터·자막(`.json3`)을 직접 추출해 분석하고, 유튜브 COPPA(아동용) 정책으로 비인증 `yt-dlp` 추출이 차단된 아이 강의 4개 채널은 공식 교육기관(NCETM·BBC·EBS) 및 아동발달 비평 웹 문서를 교차 검증했다.  
> **표기 원칙**: 모든 항목에서 **`[확인]`**(yt-dlp 메타·챕터·자막 또는 공식 웹 문서에서 직접 확인한 사실)과 **`[추정]`**(자막·챕터로부터 추론한 화면 연출 또는 Peripato 적용 제안)을 명시적으로 구분한다.

---

## 0. 결론 먼저 (Executive Summary)

1. **우수 유튜브 강의의 공통 공식은 "동기(작은 반례) → 전체 지도 → 메커니즘(작은 숫자/도형) → 수식/코드 → 한계·비교"다.**
   - 논문 리뷰(Umar Jamil, Outlier, AI Coffee Break, Jia-Bin Huang)는 **논문 순서대로 읽지 않고**, 먼저 *기존 방법이 왜 깨지는지*를 2D 점군이나 3노드 계산 그래프 같은 **장난감 예시(toy example)**로 보여 준 뒤 본론에 들어간다.
   - 원천 이론(3Blue1Brown, StatQuest, Steve Brunton, Cyrill Stachniss)은 **2-Pass 구조("큰 아이디어 먼저 → 세부 수학은 나중에")**와 **실패 사례(`What Went Wrong?`)**를 반드시 둔다.
2. **2인 대화에서 감초(파토)의 황금 모델은 *NotebookLM*이 아니라 *Computerphile*(Brady Haran + Mike Pound)이다.**
   - NotebookLM(실제 자막 확인)은 50:50 핑퐁·빈 감탄(`"Exactly"`, `"shook the foundations"`)으로 밀도가 떨어지고, 한국 과학 팟캐스트(*과학하고 앉아있네*)·*All-In*은 사적 농담과 탈선이 길어 15분 집중 학습에 치명적이다.
   - 반면 *Computerphile*과 *StatQuest*(Statsquatch)의 감초는 **발화 비중 15~25%**, 역할은 딱 셋—**(1) 청취자 오개념 대변, (2) 전문 용어를 일상 비유로 재진술("포토샵 플러그인 같은 거네요"), (3) '그래서 왜 쓰나' 전환 질문**—으로 제한한다.
3. **유튜브 시각화의 핵심 14개 패턴은 모두 Peripato의 `1280×720 인라인 SVG + data-in/data-hl + GSAP seek(t)`로 구현 가능하다.**
   - 특히 Peripato 현재 시안에 빠져 있는 **① 수식-도형 색 매칭(Color-Coded Equation Sync)**, **② 행렬/텐서 차원 범례 고정(Persistent Shape Legend)**, **③ 좌우 병렬 구조 대조(Side-by-Side Structural Parallel)**, **④ 의도적 버그→수정 2단 코드(Bug-to-Fix Diff)**, **⑤ 유아용 Ten-Frame 배열 & 음소 합체(Blending)** 5가지는 즉시 도입할 가치가 크다.
4. **중요한 기술적 발견(아이 강의)**: 2026-11-28 기준 유튜브의 COPPA(아동용) 지정 채널(*Numberblocks, Alphablocks, Blippi, SciShow Kids, Ms. Rachel, EBS 키즈*)은 비인증 `yt-dlp` 요청에 일괄 `This video is not available`을 반환한다. 따라서 아이 강의의 자료조사는 `yt-dlp` 단독 의존이 아니라 **교육과정·NCETM/EBS 가이드·비-COPPA 교육자 해설 영상**을 결합해야 한다(상세 설계는 `08_review_and_youtube_step.md` E절).

---

## A. 강의 유형별 유튜브 우수 사례

### A.1 유형 1: 논문 리뷰 (단일 논문, 고정 형식, 코드·구조도 대조)

#### ① Umar Jamil — *Attention is all you need (Transformer) - Model explanation (including math), Inference and Training*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=bCz4OMemCcA | 길이 `58:04` | 조회수 `819,106` | 게시일 `2023-05-28` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 챕터 15개]`**:
  - `[00:00]` Intro → `[01:10]` RNN and their problems → `[08:04]` Transformer Model → `[09:02]` Maths background and notations → `[12:20]` Encoder (overview) → `[12:31]` Input Embeddings → `[15:04]` Positional Encoding → `[20:08]` Single Head Self-Attention → `[28:30]` Multi-Head Attention → `[35:39]` Query, Key, Value → `[37:55]` Layer Normalization → `[40:13]` Decoder (overview) → `[42:24]` Masked Multi-Head Attention → `[44:59]` **Training** → `[52:09]` **Inference**
- **(2) 설명 기법 `[확인: 자막]`**:
  - **최소 장난감 반례 선행**: `[03:36]` RNN 기울기 소실을 설명하기 위해 신경망과 무관한 단순 계산 그래프(`X, Y`)를 먼저 그리고, `[05:14]` `0.5`를 100번 곱하는 구체적 수치로 직관을 심는다.
  - **거시→미시 줌인**: `[08:07]` 먼저 전체를 Encoder/Decoder 2개 매크로 블록으로 쪼갠 뒤 내부로 들어간다.
  - **학습 vs 추론 명시적 분리**: `[44:59]` Training과 `[52:09]` Inference를 별도 챕터로 분리해 teacher forcing과 autoregressive 루프 차이를 혼동하지 않게 한다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[29:02]` 슬라이드 왼쪽 하단에 **상시 차원 범례(legend: `Seq × d_model = 512`)**를 고정해 두고 모든 행렬 곱셈마다 텐서 shape를 따라가게 한다 `[확인]`.
  - `[43:39]` Masked Attention에서 주대각선 위 영역을 `-∞`로 덮고 Softmax 후 `0`이 되는 행렬 변환을 단계적으로 보여 준다 `[확인]`.
- **(4) Peripato 적용**:
  - **가져올 것**: ① 거시(2블록)→미시(서브블록) 2장면 분리, ② 화면 구석 상시 텐서 shape 범례, ③ 학습 vs 추론을 반드시 별도 시각 흐름으로 분리.
  - **피할 것**: 58분 단일 호흡(Peripato는 15~20분), `[29:02]` `"just like the picture shows"` 같은 시각 의존 지시어.

#### ② Outlier — *Diffusion Models | Paper Explanation | Math Explained*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=HoKDTa5jHvg | 길이 `33:26` | 조회수 `326,974` | 게시일 `2022-06-06` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 챕터 8개]`**:
  - `[00:00]` Introduction → `[02:48]` Idea & Theory → `[07:06]` Architecture → `[09:33]` Math Derivation → `[26:59]` Algorithms → `[28:22]` Improvements → `[29:43]` Results → `[31:34]` Summary
- **(2) 설명 기법 `[확인: 자막]`**:
  - **결과물 선제시 훅**: `[00:18]–[00:38]` 수식 전에 DALL-E 2/인페인팅 생성 결과를 먼저 보여 주며 "이 모델이 무엇을 할 수 있는지" 동기를 만든다.
  - **구현 디테일 비교 서술**: `[08:17]–[08:36]` "기존 대비 깊이를 늘리고 폭을 줄였으며, BigGAN의 Residual block을 가져와 첫 Conv 뒤 GroupNorm을 적용하고 timestep의 선형 투영을 곱하고 더한다"처럼 **논문-후속판 구조 차이**를 블록 단위로 짚는다.
  - **수식 소거 하이라이트**: `[16:37]` `"these two terms just cancel each other"` — 전개 중 항이 상쇄되는 순간을 "마법(magic)"으로 표시해 인지 부담을 낮춘다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[06:43]` Linear vs Cosine noise schedule 비교 곡선을 나란히 배치해 정보 파괴 속도 차이를 시각화 `[확인]`.
  - 수식 전개 중 소거되는 항을 색/취소선으로 강조 `[추정]`.
- **(4) Peripato 적용**:
  - **가져올 것**: `Idea → Architecture → Math → Algorithm → Improvements → Results → Summary`의 명확한 챕터 분리, 수식 전개 중 **항 소거/치환 애니메이션**, 백본 블록의 세부 Norm/주입 위치 명시.
  - **피할 것**: Math Derivation에 17분(`[09:33]–[26:59]`)을 연속 배정하는 불균형(운전 중 청취 이탈 유발).

#### ③ AI Coffee Break with Letitia — *How does Stable Diffusion work? – Latent Diffusion Models EXPLAINED*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=J87hffSMB60 | 길이 `13:16` | 조회수 `103,475` | 게시일 `2022-08-31` | 자막: 영어 수동자막 확인
- **(1) 구성 순서 `[확인: 챕터 7개]`**:
  - `[00:00]` Stable Diffusion is a Latent Diffusion Model → `[01:15]` Sponsor → `[02:38]` Diffusion models: What do they really do? → `[06:33]` Injecting text → `[06:55]` Latent Diffusion Model → `[10:28]` Training data → `[12:06]` How to use
- **(2) 설명 기법 `[확인: 자막]`**:
  - **13분 압축 + 포지셔닝 먼저**: `[00:19]` DALL-E 2(비공개 API) vs Stable Diffusion(오픈소스 가중치) 대비로 30초 안에 논문 위상을 잡는다.
  - **경쟁 대안과의 1:1 대조**: `[09:45]` GLIDE(픽셀 공간 다운샘플링 → 확산 → 업샘플링)와 LDM(VAE 잠재 공간 압축 → 확산)을 직접 비교해 "왜 잠재 공간인가"를 선명히 한다.
  - **짧은 용어 사이드노트**: `[03:51]` `"short side note on U-Net: a U-Net is a convolution-based neural network"` — 흐름을 깨지 않는 1문장 정의 삽입.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[03:51]` 추상 변수 $x_t \to x_{t-1}$ 대신 "잡음 낀 강아지 → 덜 잡음 낀 강아지" 구체 이미지로 스텝 전환을 시각화 `[확인]`.
  - 텍스트 조건 주입 경로(Cross-Attention vs Concat)를 파이프라인 다이어그램 위에서 분기 강조 `[추정]`.
- **(4) Peripato 적용**:
  - **가져올 것**: 13~15분 압축 호흡, 경쟁 논문(GLIDE 등)과 **동일 축 구조 대조**, 1문장 용어 사이드노트.
  - **피할 것**: 중간 1분 20초 스폰서 삽입, 학습 설정·하이퍼파라미터·ablation 생략(Peripato는 교수 대상이므로 구현·ablation 유지 필수).

#### ④ Jia-Bin Huang — *How AI Taught Itself to See [DINOv3]*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=oGTasd3cliM | 길이 `15:57` | 조회수 `92,706` | 게시일 `2025-09-08` | 자막: 영어 수동자막 확인
- **(1) 구성 순서 `[확인: 챕터 9개]`**:
  - `[00:00]` Intro → `[00:33]` Why do features matter? → `[01:11]` Classification → `[02:14]` CLIP → `[04:09]` Self-supervised pretask → `[05:20]` SimCLR → `[06:36]` DINOv1 (self-distillation) → `[12:18]` DINOv2 → `[13:54]` DINOv3
- **(2) 설명 기법 `[확인: 자막]`**:
  - **기하학적 장난감 비유로 '왜 필요한가' 증명**: `[00:38]–[00:58]` 파란/주황 동심원 점군을 직선으로 못 나누지만, **극좌표(radial coordinates)로 변환하면 직선 하나로 갈린다**는 20초 예시로 "좋은 표현(feature)이란 무엇인가"를 완벽히 납득시킨다.
  - **계보적 사다리 타기**: 단일 논문(DINOv3)을 설명하기 위해 앞 6분을 `Supervised → CLIP → SimCLR → DINOv1` 사다리로 쌓아 올린다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[00:38]` 2D 점군 좌표 변환 애니메이션(직교→극좌표→선형 경계) `[확인]`.
  - `[11:56]`, `[15:28]` Supervised vs DINOv1 vs DINOv3의 **Attention map 나란히 비교** `[확인]`.
- **(4) Peripato 적용**:
  - **가져올 것**: 논문 리뷰 1장(문제 정의)에 **20초짜리 기하·시각 장난감 예시**를 넣는 기법, 결과 장면에 **표 숫자 나열 대신 대표 시각화(Attention map/실패 vs 성공 사례) 대조**.
  - **피할 것**: 최신 논문(DINOv3) 본체 설명이 뒤쪽 2분(`[13:54]–[15:57]`)으로 밀리는 배분(단일 논문 리뷰에서는 계보 사다리를 1~2분으로 제한).

*(참고: Yannic Kilcher의 `DDPM - Diffusion Models Beat GANs` [`W-O7AZNzbzQ`, 54:33, 169,399회, 2021-05-15, 9챕터]도 `[확인]`했으나 자막이 미추출되어 챕터 구조만 참고한다: `[00:00]` Overview → `[04:10]` DDPM → `[11:30]` Loss 유도 → `[23:00]` Training in practice → `[27:55]~[40:35]` 4개 개선점 순차 해부 → `[52:50]` Results. "개선점마다 1장면씩 쪼개어 실험과 연결"하는 구조가 논문 리뷰에 유효하다.)*

---

### A.2 유형 2: 논문 계보 (주제 조사 → 발전 순서, 타임라인, 비교)

#### ① Welch Labs — *How DeepSeek Rewrote the Transformer [MLA]*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=0VLAoVGf_74 | 길이 `18:09` | 조회수 `1,022,291` | 게시일 `2025-03-05` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 챕터 8개]`**:
  - `[00:00]` Impact of DeepSeek R1 → `[00:36]` MLA 예고 → `[01:08]` Standard Attention (GPT-2 vs DeepSeek R1 차원 비교) → `[07:11]` KV Caching 병목 → `[10:46]` Sponsor → `[12:21]` Reducing KV cache (MQA/GQA) → `[13:36]` DeepSeek's MLA → `[16:15]` Conclusion & takeaways
- **(2) 설명 기법 `[확인: 자막]`**:
  - **단일 병목 축 고정**: 계보 전체를 "KV 캐시 메모리 크기"라는 하나의 병목 축으로 꿰어 `MHA → GQA (8배 축소, 성능 저하 트레이드오프, [13:25]) → MLA (저랭크 잠재 압축)`의 필연성을 만든다.
  - **실제 모델 숫자로 스케일 체감**: `[03:31]` GPT-2 small `d=768` vs DeepSeek R1 `d=7168`을 나란히 불러 규모 차이를 귀로 체감시킨다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[17:34]` **실제 공개 가중치(DeepSeek V3 1층 가중치 행렬)**를 히트맵으로 렌더링해 개념도를 현실 데이터에 접지시킨다 `[확인]`.
  - `[08:58]` 행렬의 마지막 쿼리 행과 캐시된 키 열이 곱해지는 영역을 색으로 분리 강조 `[확인]`.
- **(4) Peripato 적용**:
  - **가져올 것**: 계보 전체를 관통하는 **단일 병목 지표(예: KV 캐시 크기, 추론 스텝 수)** 설정 + 각 전환점마다 `Before(한계) → Trade-off → After(해결)` 구도.
  - **피할 것**: 10분 이상을 배경 복습(Standard Attention)에 쓰는 비중(교수 대상 계보 강의에서는 배경 2~3분으로 압축).

#### ② AI Coffee Break with Letitia — *Flow-Matching vs Diffusion Models explained side by side*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=firXjwZ_6KI | 길이 `16:08` | 조회수 `63,940` | 게시일 `2025-10-19` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 챕터 6개]`**:
  - `[00:00]` Why shifting from Diffusion to Flow Matching? → `[01:07]` Training Diffusion → `[05:45]` Inference Diffusion → `[09:03]` Training Flow-Matching → `[11:55]` Inference Flow-Matching → `[14:02]` **Side-by-Side Comparison**
- **(2) 설명 기법 `[확인: 자막]`**:
  - **복선(Foreshadowing) 설계**: `[03:53]` `"Just mentioning SDE because it will make it easier to see the parallel to flow matching later"` — 앞 논문을 설명할 때 뒤 논문과 연결될 고리를 미리 심어 둔다.
  - **대칭 구조 반복(Parallel Mirroring)**: 두 패러다임을 모두 똑같이 `[학습 루프 → 추론 루프]` 2단으로 설명한 뒤 `[05:09]`, `[08:00]` 중간 요약을 넣고 마지막 `[14:02]`에 좌우 대조표로 수렴시킨다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[14:02]` 화면을 좌(Diffusion/SDE)·우(Flow Matching/ODE)로 2분할해 동일 단계(학습 입력, 예측 대상, 추론 적분 경로)를 나란히 대응 `[확인]`.
- **(4) Peripato 적용**:
  - **가져올 것**: **대칭 구조(A의 학습/추론 ↔ B의 학습/추론)**와 **복선 멘트**, 마지막 1장면 **좌우 병렬 대조**. Peripato `lineage.html`의 전환점 장면에 바로 이식 가능하다.
  - **피할 것**: 2개 패러다임 비교에 한정된 구조(3~8편 계보에서는 타임라인 척추 위에 전환점 2~3곳만 이 대칭 대조를 적용).

#### ③ Andrej Karpathy — *[1hr Talk] Intro to Large Language Models*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=zjkBMFhNj_g | 길이 `59:48` | 조회수 `4,432,384` | 게시일 `2023-11-23` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 챕터 21개]`**:
  - `[00:00]` Intro → `[00:20]` Inference("just two files") → `[04:17]` Training → `[14:14]` Finetuning → `[17:52]` **Summary so far** → `[25:43]` Scaling Laws → `[27:43]` Tool Use → `[35:00]` System 1/2 → `[42:15]` LLM OS → `[45:43]` Security (Jailbreaks/Injection)
- **(2) 설명 기법 `[확인: 자막]`**:
  - **파격적 단순화 훅**: `[00:19]` `"a large language model is just two files"` (파라미터 파일 + C 실행 파일)로 30초 만에 심리적 장벽을 허문다.
  - **명시적 중간 요약 챕터**: `[17:52]` `Summary so far`를 아예 독립 챕터로 배치한다.
  - **시스템 유추(OS Analogy)**: `[42:15]–[45:00]` LLM을 운영체제(독점 OS vs Linux 오픈소스 생태계)에 빗대어 전체 지형도를 한 번에 각인시킨다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[01:35]` 파일시스템 2개 아이콘(`weights.bin`, `run.c`), `[42:15]` LLM을 커널로 둔 OS 블록 다이어그램, `[59:23]` 전체 강의를 한 슬라이드에 모은 **최종 종합 지도(Master Summary Slide)** `[확인]`.
- **(4) Peripato 적용**:
  - **가져올 것**: ① 첫 30초의 "결국 N개의 부품" 단순화 훅, ② 15분 강의 중간의 명시적 `Summary so far` 체크포인트, ③ 마지막 장면의 **1장짜리 전체 계보 종합 지도**.
  - **피할 것**: 60분 원테이크 + 보안·도구·스케일링 등 주제 발산(Peripato는 한 편 15~20분, 단일 질문 축 유지).

#### ④ Two Minute Papers — *Stable Diffusion Version 2: Power To The People… For Free!* (반면교사 포함)
- **메타 `[확인]`**: https://www.youtube.com/watch?v=HytucGhwTRs | 길이 `7:21` | 조회수 `210,818` | 게시일 `2022-12-11` | 자막: 영어 수동자막 확인
- **(1) 구성 순서 `[확인: 챕터 11개]`**: `[00:00]` What is SD? → `[00:27]–[04:05]` 9개 기능 데모 나열 → `[04:22]` Try it → `[05:37]` Video 예고
- **(2) 설명 기법 `[확인: 자막]`**:
  - `[00:44]` `"Just look at how much better this is. So good."`, `[03:55]` `"What a time to be alive!"` — 전형적인 과장 감탄·리스티클(10 things) 구성.
- **(3) 시각화 기법 `[확인]`**: 이전 버전 vs 새 버전 결과물 Before/After 슬라이더·나란히 비교.
- **(4) Peripato 적용**:
  - **가져올 것**: 결과의 **Before/After 직관적 대비**와 7분대의 경쾌한 전환 리듬.
  - **피할 것**: `"Just look at this"` 같은 화면 의존 표현, 과장된 감탄(`So good`, `Incredible`), 방법론·수식 부재.

---

### A.3 유형 3: 원천 이론 (강화학습·SLAM·딥러닝 기초, 시리즈)

#### ① 3Blue1Brown — *Attention in transformers, step-by-step | Deep Learning Chapter 6*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=eMlx5fFNoYc | 길이 `26:09` | 조회수 `5,005,374` | 게시일 `2024-04-07` | 자막: 영어·한국어 수동자막 확인
- **(1) 구성 순서 `[확인: 챕터 12개]`**:
  - `[00:00]` **Recap on embeddings** → `[01:39]` Motivating examples → `[04:29]` The attention pattern → `[11:08]` Masking → `[12:42]` Context size → `[13:10]` Values → `[15:44]` **Counting parameters** → `[18:21]` Cross-attention → `[19:19]` Multiple heads → `[22:16]` Output matrix → `[23:19]` Going deeper → `[24:54]` Ending
- **(2) 설명 기법 `[확인: 자막]`**:
  - **지난 편 90초 연결 + 난이도 정상화**: `[00:00]` 이전 챕터의 임베딩 방향성(성별 벡터)을 1분 반 복습하고, `[01:36]` `"a lot of people find attention very confusing, so don't worry"`로 청취자 불안을 먼저 낮춘다.
  - **의도적 단순화 선언**: `[00:38]` `"let's simplify by pretending that tokens are always just words"`, `[13:02]` `"staying focused on the basics"` — 예외를 나중에 다루겠다고 명시해 인지부하를 통제한다.
  - **구체적 다의어 동기**: `[02:16]` `"mole"`(두더지/점/몰) 3문장으로 "왜 고정 임베딩이 부족한가"를 증명하고, `[06:23]` Query/Key를 *"나 앞에 형용사 있어?" / "응, 나 형용사야"*라는 **질문-응답 대사**로 의인화한다.
  - **파라미터 수 직접 세기**: `[15:44]` 추상 행렬을 GPT-3 실제 차원으로 곱해 파라미터 개수를 검산함으로써 이론과 구현 규모를 연결한다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - 임베딩 벡터 공간의 방향 화살표 이동, 어텐션 가중치 행렬의 밝기/선 굵기 변화, 행렬 차원 블록의 색 코딩(Query=파랑, Key=노랑, Value=초록) `[추정: 3B1B 시그니처 + 자막 검증]`.
- **(4) Peripato 적용**:
  - **가져올 것**: ① **"단순화 선언"** 멘트("지금은 토큰=단어로 가정합니다"), ② **의인화 Q&A 비유**로 수식 기호의 역할 번역, ③ **실제 모델 파라미터 수 검산** 1분 코너.
  - **피할 것**: 26분 단일 길이와 Manim식 3D 카메라 비행(Peripato HTML/SVG에서는 2D 단계 애니메이션으로 단순화).

#### ② StatQuest with Josh Starmer — *Transformer Neural Networks, ChatGPT's foundation, Clearly Explained!!!*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=zxQyTK8quyY | 길이 `36:15` | 조회수 `1,231,860` | 게시일 `2023-07-24` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 챕터 13개]`**:
  - `[00:00]` Song & Intro → `[01:26]` Word Embedding → `[07:30]` Positional Encoding → `[12:53]` Self-Attention → `[23:37]` Encoder/Decoder → `[25:50]` Parallel computing → `[27:13]` Decoder Self-Attention → `[27:59]` Encoder-Decoder Attention → `[31:19]` Decoding token 1 → `[32:23]` Decoding token 2 → `[34:13]` Extra stuff
- **(2) 설명 기법 `[확인: 자막]`**:
  - **내장 감초 캐릭터(Statsquatch)**: `[02:17]` `"Hey Josh, where do these numbers come from? Great question, Statsquatch!"` — 1인 채널인데도 가상의 감초를 띄워 청취자가 막힐 질문을 정확히 대변한다.
  - **2-Pass 전개(Main Ideas → Details)**: `[14:22]` `"Bam! And now that we know the main ideas of how self-attention works, let's look at the details"` — 직관을 끝낸 뒤 신호어(`Bam!`)로 경계를 긋고 숫자 계산으로 들어간다.
  - **극소 예시 끝까지 관통**: `[18:13]` `"Let's go"` 2단어짜리 문장 하나로 임베딩→PE→QKV→디코딩까지 끝까지 숫자를 대입해 추적한다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - `[09:10]` 사인/코사인 파형 위에 단어 위치 점을 찍어 `green squiggle`의 y값을 임베딩에 더하는 색 매칭 `[확인]`.
  - 숫자 박스가 화살표를 따라 곱해지고 더해지는 **수치 트레이스(Numeric Trace)** `[확인]`.
- **(4) Peripato 적용**:
  - **가져올 것**: ① **1개의 극소 예시(예: 2단어, 3상태 MDP)**를 편 전체 끝까지 끌고 가는 일관성, ② `큰 그림 → 신호어 → 수식/수치 세부` 2-Pass 전환.
  - **피할 것**: 오프닝 노래·과도한 반복(`Double Bam`)·36분 길이(교수 대상에는 템포가 너무 느림).

#### ③ Steve Brunton — *Reinforcement Learning Series: Overview of Methods*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=i7q8bISGwMQ | 길이 `21:37` | 조회수 `178,229` | 게시일 `2022-01-03` | 자막: 영어 수동자막 확인
- **(1) 구성 순서 `[확인: 챕터 5개]`**:
  - `[00:00]` Intro & 시리즈 연결 → `[02:36]` RL Problem Recap → `[07:37]` Model-based RL → `[12:08]` Model-free RL → `[18:01]` Deep RL
- **(2) 설명 기법 `[확인: 자막]`**:
  - **분야 전체 지도(Taxonomy) 먼저 그리기**: `[00:48]` 신경과학·최적제어(Bellman/LQR/Kalman)·동적계획법·딥러닝을 **100년 학문 지도**로 묶어 "지금 배우는 게 전체에서 어디인가"를 잡는다.
  - **교재·타 챕터 교차 링크**: `[10:23]` `"linear optimal control that we studied in chapter 8 of the book"` — 기존 지식(칼만 필터·LQR)과 새 개념(RL)을 연결한다.
  - **다음 편 예고 로드맵**: `[21:13]` 다음 영상에서 다룰 HJB·Policy Gradient 순서를 20초 요약한다.
- **(3) 시각화 기법 `[추정 + 자막 확인]`**:
  - 아이패드 손글씨 분기 트리(`Model-based` vs `Model-free` → `Value` vs `Policy`)를 실시간으로 채워 나가는 누적 개념 지도.
- **(4) Peripato 적용**:
  - **가져올 것**: 원천 이론 시리즈 1편의 **분야 전체 분류 트리(Taxonomy Map)**와, 사용자의 기존 전공(로봇·제어·SLAM)과 연결하는 **지식 브릿지 멘트**.
  - **피할 것**: 21분 동안 화면 변화가 적은 칠판 필기 스타일(Peripato는 분기 트리가 단계별로 켜지고 줌인되게 구현).

#### ④ Cyrill Stachniss — *Graph-based SLAM using Pose Graphs*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=uHbRKvD8TWg | 길이 `1:11:55` | 조회수 `70,243` | 게시일 `2020-04-03` | 자막: 미추출(챕터 18개 확인)
- **(1) 구성 순서 `[확인: 챕터 18개]`**:
  - `[02:01]` Traditional SLAM Paradigms → `[07:41]` Idea → `[10:07]` **In a Nutshell** → `[14:25]` Graph & Edges → `[19:31]` Transformations → `[28:54]` Pose Graph → `[38:26]` Linearizing Error → `[42:36]` Jacobians & Sparsity → `[48:51]` **Sparsity Summary** → `[51:34]` Algorithm → `[53:11]` **Trivial 1D Example** → `[57:09]` **What Went Wrong?**
- **(2) 설명·시각화 핵심 `[확인: 챕터 구조]`**:
  - 본 수학(`Linearizing`, `Jacobians`)에 들어가기 전에 반드시 `In a Nutshell`(`10:07`)을 두고, 수학 직후 `Sparsity Summary`(`48:51`)로 묶고, 알고리즘 직후 **`Trivial 1D Example`(`53:11`) → `What Went Wrong?`(`57:09`, 실패 원인 해부)**으로 마무리하는 교과서적 완결 구조.
- **(3) Peripato 적용**:
  - **가져올 것**: 알고리즘 장면 뒤에 **"1D/최소 손계산 예시 + 실패 사례(`What Went Wrong?`)"**를 고정 배치.
  - **피할 것**: 71분 대학원 강의 길이(Peripato에서는 15분 × 4편 시리즈로 분할).

---

### A.4 유형 4: 기술 스택 (AI에게 지시·검토할 수 있을 만큼)

#### ① Raymond Andrade — *What Is ROS2? - Framework Overview*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=7TVWlADXwRw | 길이 `8:22` | 조회수 `193,581` | 게시일 `2021-06-18` | 자막: 영어 수동자막 확인
- **(1) 구성 순서 `[확인: 챕터 11개]`**:
  - `[00:00]` ROS1→ROS2 왜 필요한가 → `[00:52]` **Reference robot** → `[01:30]` DDS & Nodes → `[02:13]` Pub/Sub Topics → `[03:17]` Services → `[03:48]` Actions → `[04:39]` Node Parameters → `[05:20]` Bag Recording → `[05:46]` Packages → `[06:09]` Cross-platform → `[06:41]` Summary
- **(2) 설명 기법 `[확인: 자막]`**:
  - **참조 시스템 1개 고정**: `[00:52]` 이동 로봇 1대(카메라·바퀴·목표 이동)를 기준 예시로 고정하고, 모든 개념(Topic=`front_camera` 이미지, Action=목표 이동 피드백, Parameter=바퀴 크기 변경 `[04:46]`)을 그 로봇에 붙인다.
  - **일상 서비스 비유**: `[02:51]` Pub/Sub을 유튜브/스트리밍 채널 구독에 빗대어 1:N 확장성을 한 문장에 끝낸다.
  - **설계 이유(Why) 명시**: `[04:46]` "바퀴 크기가 바뀌었을 때 코드를 고쳐 재컴파일하지 않으려고 Parameter를 쓴다".
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - 로봇 센서 블록에서 메시지 패킷이 토픽 파이프를 따라 여러 노드로 복제되는 흐름도, Action의 Goal→Feedback(반복)→Result 시퀀스 `[확인]`.
- **(4) Peripato 적용**:
  - **가져올 것**: **8~15분 길이**, **단일 참조 시스템(예: 연구실 로봇/위성 파이프라인)**에 모든 부품을 매핑, 코드 문법보다 **통신 패턴(Topic vs Service vs Action) 선택 기준** 중심 설명.
  - **피할 것**: 코드 예제가 아예 없어 AI 검토 기준(실제 메시지 타입·실행 명령)이 빠지는 점.

#### ② Andrej Karpathy — *The spelled-out intro to neural networks and backpropagation: building micrograd*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=VMj-3S1tku0 | 길이 `2:25:52` | 조회수 `4,551,407` | 게시일 `2022-08-16` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 챕터 22개 중 핵심]`**:
  - `[00:25]` Overview("literally 100 lines") → `[19:09]` Core `Value` + graph visualization → `[32:10]` Manual backprop → `[1:09:02]` `backward()` 구현 → `[1:22:28]` **Fixing a backprop bug** → `[1:39:31]` **Same thing in PyTorch comparison** → `[2:01:12]` Training loop → `[2:14:03]` Summary
- **(2) 설명 기법 `[확인: 자막]`**:
  - **규모 탈신비화**: `[07:17]` `"literally 100 lines of Python... everything else is just efficiency"` — 핵심 원리와 최적화 껍데기를 분리해 준다.
  - **의도적 버그 경험 → 수정**: `[1:22:28]` 한 노드가 여러 번 쓰일 때 기울기가 덮어써지는 버그(`=` vs `+=`)를 직접 터뜨리고 고친다.
  - **원리 코드 ↔ 프레임워크 1:1 대조**: `[1:39:31]` 방금 짠 코드를 PyTorch API와 나란히 대조해 "PyTorch가 내부에서 무엇을 숨겨 주는지" 보여 준다.
- **(3) 시각화 기법 `[확인: 자막 + 추정]`**:
  - 계산 그래프 노드에 순전파 값(`data`)과 역전파 기울기(`grad`)를 위아래로 병기 `[확인: 36:21]`.
- **(4) Peripato 적용**:
  - **가져올 것**: **의도적 버그 1건의 Before/After 코드 대조**(예: `zero_grad()` 누락, `eval()` 누락), "핵심 15줄 vs 실전 효율화" 분리.
  - **피할 것**: 2시간 25분 라이브 코딩(Peripato는 20줄 이하 완성 코드의 덩어리 해설만).

#### ③ TechWorld with Nana — *Docker Tutorial for Beginners [FULL COURSE]*
- **메타 `[확인]`**: https://www.youtube.com/watch?v=3c-iBn73dDE | 길이 `2:46:15` | 조회수 `6,606,745` | 게시일 `2020-10-21` | 자막: 영어 수동자막 확인
- **(1) 구성 순서 `[확인: 챕터 16개 중 전반부]`**: `[00:00]` Overview → `[01:58]` What is Docker? → `[10:56]` What is a Container? → `[19:40]` **Docker vs VM** → `[42:02]` Main Commands → `[57:15]` **Debugging** → `[1:29:49]` Compose → `[1:42:02]` Dockerfile → `[2:27:26]` Volumes → `[2:45:13]` Next Step (Kubernetes)
- **(2) 설명·시각화 기법 `[확인: 자막 + 추정]`**: `[00:38]` "무슨 문제를 푸는가"와 `[19:40]` "기존 대안(VM)과 층 구조가 어떻게 다른가"를 아키텍처 계층 비교도로 먼저 해결하고, `[57:15]` 디버깅 명령을 초반에 독립 배치한다.
- **(3) Peripato 적용**:
  - **가져올 것**: 기술 스택 1~2장면에 **기존 도구 대비 계층 비교도(Docker vs VM, uv vs conda, Hydra vs argparse)**와 **디버깅/검증 명령 3종** 포함.
  - **피할 것**: 설치·CLI 옵션 장시간 시연(AI에게 맡길 영역).

#### ④ Fireship — *PyTorch in 100 Seconds* (대조군)
- **메타 `[확인]`**: https://www.youtube.com/watch?v=ORMx45xqWkA | 길이 `2:42` | 조회수 `1,443,234` | 게시일 `2023-03-20` | 자막: 영어 자동자막 확인
- **(1) 구성 순서 `[확인: 자막]`**: `[00:00]` 기원·역할 → `[00:39]` 핵심 차별점(Dynamic DAG) → `[01:17]` Tensor → `[01:37]` `nn.Module` + `forward()` → `[02:33]` 마무리
- **(2) Peripato 적용**:
  - **가져올 것**: 0장(왜 필요한가)에서 **90초 안에 도구의 본질 한 줄(PyTorch = GPU 텐서 + 동적 계산 그래프)**을 박아 넣는 압축력.
  - **피할 것**: 분당 200단어 이상 속사포 나레이션, 1~2초 컷 전환, 밈 삽입(운전 청취·이론 깊이 모두에 부적합).

*(참고: Patrick Loeber의 `PyTorch Tutorial 06 - Training Pipeline` [`VVDHU_TWwUg`, 14:15, 137,966회, 2019-12-28, 4챕터 확인]도 `Pipeline Overview → Loss & Optimizer → Model → Custom Model` 4단계 점진적 추상화 구조를 취한다.)*

---

### A.5 유형 5: 아이 강의 (만 4·6세, 한글·수학·영어·과학, 탈것 캐릭터)

> **수집 한계 명시 `[확인]`**: 2026-11-28 `yt-dlp` 실행 결과, YouTube Kids / COPPA 아동용 지정 채널(*Numberblocks, Alphablocks, Blippi, SciShow Kids, Ms. Rachel, 깨비키즈, EBS 키즈*)은 비인증 요청에 일괄 `This video is not available`을 반환했다(비-COPPA 유아 모음 노래 `KMS Korean class` `NRLPj4EMPqI`, 2:45, 16,461회만 메타 조회 성공, 자막 없음). 따라서 아래 4개 사례는 **공식 교육 가이드(NCETM, BBC BlocksUniverse, EBS 교재·구성) 및 아동발달·언어치료 분석 문서**에서 확인한 사실(`[웹 확인]`)과 Peripato 적용 설계(`[추정]`)를 구분해 정리한다.

#### ① Numberblocks (BBC CBeebies) — *Series 2 Ep. 5 "Ten"* & *S3 Ep. 15 "Ten Again!"*
- **출처 `[웹 확인]`**: 공식 채널 https://www.youtube.com/@Numberblocks | NCETM 공식 교사 가이드(https://www.ncetm.org.uk) | TVOKids/Fandom 에피소드 대본 요약 (확인일: 2026-11-28) | 에피소드 표준 길이: 약 5분 `[웹 확인]`
- **(1) 구성 순서 `[웹 확인: S2E5 "Ten"]`**:
  1. 문제/결핍 제시(9가 재채기하며 1칸이 빠져 "항상 1 작다"고 한탄) → 2. 결합 변신(`9 + 1 = 10`, One이 Nine 위로 점프) → 3. 정체성 선언(`"I'm 10 ones, which means I'm 1 ten!"`) → 4. 배열 변형(10×1 막대 → **2×5 Ten-Frame 배열**로 변신해 직관적 묶음 인식) → 5. 가역성 확인(`10 - 1 = 9`).
- **(2) 설명 기법 `[웹 확인]`**:
  - **정확한 수학 문장 틀(Stem Sentence) 반복**: `"3 and 2 is equal to 5"`, `"10 is made of 10 ones and one 10"`.
  - **직관적 수 인식(Subitising)**: 하나씩 세지 않고도 2×5(Ten-Frame)나 2×2 배열 모양만으로 수를 한눈에 알아보게 유도.
- **(3) 시각화 기법 `[웹 확인]`**: 캐릭터 자체가 단위 블록으로 구성되어 **분해(partitioning)·합체(composition)·배열 변환(1×10 ↔ 2×5)**이 물리적으로 일어남.
- **(4) Peripato 적용**:
  - **가져올 것**: 칙칙이 기차 10칸을 1줄로만 길게 두지 말고 **5칸+5칸(2행 Ten-Frame / 상하 2선로)**으로 재배열해 둘째(4세, 5까지)와 첫째(6세, 10의 보수)가 한눈에 구조를 보게 함 + 역연산(`10 - 1 = 9`) 1장면 추가.
  - **피할 것**: 캐릭터 노래·뮤지컬 과다(로컬 TTS에서 노래 구현 불가 → 리듬감 있는 구호/챈트로 대체).

#### ② Alphablocks (BBC CBeebies) — *Phonics Blending Episodes (Level 1–3)*
- **출처 `[웹 확인]`**: BlocksUniverse 공식 커리큘럼(https://www.blocksuniverse.tv) & BBC CBeebies SSP 가이드 (확인일: 2026-11-28) | 표준 길이: 약 3~5분 `[웹 확인]`
- **(1) 구성 순서 `[웹 확인]`**:
  1. 목표 음소 캐릭터 등장 → 2. **순수 음소 발음(Isolating)**(`"tuh"`가 아닌 순수 `/t/`) → 3. **손잡고 합체(Physical Blending)**(캐릭터들이 손을 잡으며 `c-a-t → cat`) → 4. **단어 마법 보상(Word Magic)**(글자가 완성되면 실제 사물 등장) → 5. **1글자 교체(Manipulation)**(`cat → hat → mat`) → 6. 구호 반복.
- **(2) 설명·시각화 기법 `[웹 확인]`**: 글자 합체를 **"손잡기/기차 연결"**이라는 물리적 동작으로 번역하고, 완성 즉시 그림 보상을 터뜨려 해독(decoding)이 의미로 이어짐을 각인.
- **(3) Peripato 적용**:
  - **가져올 것**: 한글(`기`+`차`, `누`+`ㄴ`=`눈`)과 영어 파닉스(`b`+`u`+`s`=`bus`)에서 **자음 객차 + 모음 객차 + 받침 객차가 딸깍 결합 → 실제 사물 그림 등장 → 1칸만 갈아 끼우기(`눈 → 논 → 문`)** 애니메이션.
  - **피할 것**: 알파벳 26개를 캐릭터 26명으로 늘리는 방식(Peripato는 방글이·칙칙이·찌릿이 3캐릭터 세계관 유지, 글자 블록은 객차 화물로 표현).

#### ③ Blippi (반면교사) vs Ms. Rachel (*Songs for Littles*) — 페이싱과 멈춤의 대비
- **출처 `[웹 확인]`**: 아동발달·언어치료(SLP) 비교 분석(WeeSpeech, LittleWatchlist, AusomeKidsTV, 확인일: 2026-11-28)
- **(1) 대비 요약 `[웹 확인]`**:
  - **Blippi (탈것/기차 소재는 우수, 편집은 반면교사)**: 실제 기차·기관차에 타며 호기심을 자극하는 소재 선택은 좋으나, **1~2초 빠른 컷 전환·과도한 슬랩스틱·일방적 독백**으로 유아의 정향 반응(orienting response)을 과자극해 주의 분산·집행기능 저하 우려가 지적됨.
  - **Ms. Rachel (페이싱·상호작용 모범)**: 카메라 고정·느린 컷 전환·느리고 과장된 억양(Parentese)·**기대 멈춤(Expectant Pause: 질문 후 카메라를 보며 수 초간 침묵)**으로 아이의 발화 턴테이킹(turn-taking)을 이끌어 냄.
- **(2) Peripato 적용**:
  - **가져올 것**: Blippi의 **실생활 탈것 호기심 소재(바퀴·신호등·전철 팬터그래프)** + Ms. Rachel의 **고정 화면·느린 컷(20초+)·질문 후 4~5초 멈춤·즉각 칭찬**.
  - **피할 것**: Blippi식 1~2초 컷 전환, 과장된 효과음 남발, 멈춤 없는 일방 진행.

#### ④ EBS 《한글이 야호 2》 & 《최고다 호기심딱지》 (한국 유아 교육 표준)
- **출처 `[웹 확인]`**: EBS 공식 안내(ebs.co.kr), 교보문고 커리큘럼 구성, 나무위키 프로그램 포맷 정리 (확인일: 2026-11-28)
- **(1) 구성 순서 `[웹 확인]`**:
  - **한글이 야호 2**: 1단계(기본 모음 → 자음+모음 결합, 친숙한 낱말 `아이·고기·누나`) → 2단계(받침 글자 `ㄴ·ㅁ·ㅇ·ㄹ`) → 3단계(쌍자음·이중모음). 영상 시청 → **워크북/글자 딱지 연계**.
  - **최고다 호기심딱지**: ① 일상 호기심 발생("전철은 왜 전깃줄에 닿아 있을까?") → ② 연극/실험으로 원리 해결 → ③ **'호기심딱지' 획득 보상**으로 성취감 마무리.
- **(2) Peripato 적용**:
  - **가져올 것**: ① 《한글이 야호》의 **자모 결합 순서(모음→기본음절→받침→이중모음)** + steward 학습지 연계, ② 《호기심딱지》의 **매 편 끝 '배지/딱지 획득' 보상 루프**(예: "오늘의 10 만들기 기차 딱지 획득!").
  - **피할 것**: 실사 연극·뮤지컬·빠른 개그 편집.

---

## B. 2인 대화형 설명 영상·팟캐스트 사례 (감초가 잘 된 것 vs 과한 것)

### B.1 감초 역할이 잘 된 사례 (Peripato 벤치마크)

| 사례 | URL · 길이 · 조회수 `[확인]` | 화자 구조 & 발화 비율 | 자막에서 확인한 감초의 핵심 기능 `[확인]` | Peripato가 가져올 규칙 |
| :--- | :--- | :--- | :--- | :--- |
| **Computerphile** — *How AI Image Generators Work* | https://www.youtube.com/watch?v=1CIpzeNxIhU \| `17:50` \| `1,077,611회` \| `2022-10-04` | 전문가(Mike Pound ~82%) + 카메라 밖 질문자(Brady Haran ~18% `[추정]`) | • `[00:00]` 청취자 대신 주제 오프닝 질문(`"generating images using diffusion, what is that?"`)<br>• `[08:46]` 기술 설명을 **일상 제품 비유로 번역**(`"so it sounds like a really good kind of plug-in for Photoshop?"`)<br>• 흐름을 끊지 않고 1문장으로 개입 | **최우선 벤치마크.** 파토는 20% 내외로 유지하며 "즉, ~같은 거네요?"라는 **생활 비유 번역**을 전담 |
| **Acquired** — *Nvidia: The GPU Company (1993-2006)* | https://www.youtube.com/watch?v=wYUTMgGxZzc \| `2:04:08` \| `56,218회` \| `2022-03-28` | 공동 호스트 2인 (Ben & David), 서사 주도 + 보강 교대 | • `[03:12]` 에피소드 전체 범위 명시<br>• `[30:50]` 맥락 규모 상기(`"eighth most valuable company... started at $6M"`)<br>• 20개 챕터로 철저한 서사 이정표 | **계보 강의 벤치마크.** 전환점마다 한 화자가 "지금 우리가 어느 지점에 와 있는지" 맥락·규모를 짚어 줌 *(단, 2시간 길이·스폰서·잡담 인트로는 제거)* |
| **안될과학** — *테넷 속 과학 2/3화* | https://www.youtube.com/watch?v=JEFsmlVUFvQ \| `32:15` \| `143,269회` \| `2022-11-08` | 물리학자 주 설명 + 감초 리액션 | • `[15:58]` **청취자 멘탈 이탈 지점을 정확히 대변**(`"저도 저기서 완전히 놔버렸어요. 여기서부터 멘탈이 나가기 시작해요"`) → 직후 핵심 도식 정리 유도 | **한국어 톤 참고.** 어려운 수식·전환점 직후 파토가 "잠깐, 여기서 머리 아파지는데요"라고 브레이크를 걸어 요약을 끌어냄 *(단, `[00:30]` 배우 잡담·`[11:18]` "오른쪽 화살표" 시각 의존은 금지)* |

### B.2 감초 역할이 과하거나 학습을 방해한 사례 (피해야 할 패턴)

| 사례 | URL · 길이 · 조회수 `[확인]` | 무엇이 문제인가 `[확인: 자막 근거]` | Peripato 금지 규칙으로 변환 |
| :--- | :--- | :--- | :--- |
| **NotebookLM Audio Overview** — *Attention Is All You Need* | https://www.youtube.com/watch?v=XPONb6IEUg4 \| `20:23` \| `7회` \| `2025-04-24` | • `[00:00]` 상투적 라디오 오프닝(`"Ever feel like..."`, `"Welcome to the deep dive"`)<br>• `[00:21]` 근거 없는 과장(`"shook the foundations"`, `"powerhouse"`, `"some serious players"`)<br>• `[01:36]`, `[10:08]` 50:50 핑퐁 + 빈 추임새(`"Exactly."`, `"Precisely."`, `"That sounds pretty compelling."`) 남발, 실제 수식·코드 깊이 부재 | ① 라디오 인사 생략(콜드 오픈)<br>② 빈 감탄·동의어(`"정확해요!"`, `"대단하네요!"`) 단독 발화 금지<br>③ 50:50 핑퐁 금지(75~80 : 20~25 비대칭 고정) |
| **과학하고 앉아있네** — *삼테성즈 11월호* | https://www.youtube.com/watch?v=3C62ucUjsU8 \| `1:42:28` \| `7,648회` \| `2026-11-21` | • `[00:01]–[00:55]` 시작 1분간 사적 농담(마라톤·직원 갈아넣기)<br>• `[13:09]` `"진짜 약 파는 거 같다"` 놀림 핑퐁<br>• `[33:20]` 프랑스 노래 가사 문법으로 탈선<br>• `[1:41:54]` 소수 말장난으로 마무리 (예능 팟캐스트로는 재밌으나 15분 집중 강의에서는 `seductive details`, $g=-0.33$) | ① 주제 밖 사적 일화·신변잡기·인신 농담 전면 금지<br>② 유머는 반드시 **직전 개념을 비유로 비트는 1문장**에 한정(예: `"평균을 내면 벽에 박는 우유부단함"`) |
| **All-In Podcast** — *AI Kills Everybody...* | https://www.youtube.com/watch?v=cvxjqbfLVk0 \| `1:35:56` \| `794,751회` \| `2026-09-12` | • `[00:00]–[00:40]` 출연자끼리 내부 농담·티격태격(`"couldn't take the smoke"`, `"Rainman David"`)<br>• `[1:35:21]` 본 주제와 무관한 저속 농담으로 종료 | ① 3인 이상 다자 난상토론 금지(2인 고정)<br>② 감정적 논쟁·내부자 농담 금지 |

---

## C. 유형 공통의 시각화 문법 (14개 핵심 패턴)

유튜브 우수 사례 20편에서 반복적으로 검증된 시각 패턴 14개를 정리한다. 모든 패턴은 Peripato의 **`1280×720` HTML/SVG + `data-in` / `data-out` / `data-dim` / `data-hl` + `class="draw"` + GSAP `tl.seek(t, true)`** 규약 안에서 구현할 수 있도록 힌트를 붙였다.

| # | 패턴 이름 | 주 용도 (유형) | 유튜브 출처 사례 | HTML/SVG 단계 애니메이션 구현 힌트 |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **거시→미시 줌인 (Macro-to-Micro Zoom)** | 복잡한 모델·시스템 구조 (논문 리뷰, 기술 스택) | Umar Jamil `[08:07]`, Karpathy `[00:19]` | 1장면: 2~4개 매크로 박스만 표시 → 2장면: 선택 박스 테두리 강조(`data-hl`) 후 SVG `viewBox` 또는 별도 장면으로 내부 서브블록(12개 이하) 전개 |
| 2 | **상시 텐서 Shape 범례 (Persistent Shape Legend)** | 신경망 차원 추적 (논문 리뷰, 이론, 스택) | Umar Jamil `[29:02]` | 무대 좌하단(`y=585~620`, 자막 영역 위)에 고정 `<g class="legend">` 배치, 화살표 위 `<text class="shape">`에 `[B, To, D]` 병기 |
| 3 | **데이터 패킷 흐름선 (Animated Flow Path)** | 순전파/역전파, ROS 통신, 파이프라인 (전체 성인) | Welch Labs `[08:58]`, Raymond Andrade `[02:32]` | `<path class="draw" pathLength="1" data-in="k">`로 경로가 그려지고, 조건/스킵 경로는 `stroke-dasharray="6 5"` + 별도 색으로 구분 |
| 4 | **수식-도형 색 매칭 (Color-Coded Equation Sync)** | 수식 각 항의 의미 연결 (논문 리뷰, 원천 이론) | 3Blue1Brown, StatQuest `[09:10]` | KaTeX `\textcolor{#6ea8ff}{Q}`와 SVG 도형 `stroke="#6ea8ff"`를 **동일 헥스코드**로 묶고, 같은 `data-hl="k"`로 동시에 점등 |
| 5 | **수식 1줄 전개 & 항 소거 (Stepwise Derivation + Cancel)** | 증명·유도·로그 미분 트릭 (원천 이론, 논문 리뷰) | Outlier `[16:37]`, Peripato `theory.html` | `.drow` 행마다 `data-in="k" data-hl="k"`, 소거되는 항은 다음 단계(`data-in="k+1"`)에 빨간 대각선 `<line class="draw">` 또는 `.dim`으로 흐림 |
| 6 | **2D 장난감 반례 (Toy 2D Counterexample)** | 기존 방법의 실패 원인 직관화 (논문 리뷰, 이론) | Jia-Bin Huang `[00:38]`(극좌표 변환), `paper-review.html` s01 | 520×380 SVG 캔버스에 점/궤적 3~5개만 배치, `onStep(step)`에서 좌표 변환(`transform`)이나 평균선 충돌 애니메이션 실행 |
| 7 | **좌우 병렬 대조 (Side-by-Side Structural Parallel)** | 두 방법·세대 비교 (논문 계보, 기술 스택) | AI Coffee Break `[14:02]`(Diffusion vs FM), Nana `[19:40]`(Docker vs VM) | 2열 그리드(`left:60px;w:560px` / `left:660px;w:560px`)에서 동일 행 높이에 `Before/After` 또는 `A/B`를 맞춰 배치하고 `data-in`으로 1행씩 동시 점등 |
| 8 | **시간축 계보 DAG (Chronological Lineage DAG)** | 논문 발전사·시리즈 지도 (논문 계보, 원천 이론) | Welch Labs, Brunton `[00:48]`, `lineage.html` | 가로=연도, 세로=갈래. 간선은 3종(`계승`=실선, `대안`=점선+주황, `결합`=초록)으로 고정, 새 노드 등장 시 이전 노드는 `data-dim`으로 살짝 낮춤 |
| 9 | **실시간 분포/막대 변화 (Dynamic Bar/Curve Update)** | 정책 확률 변화, 노이즈 스케줄, 분산 비교 (이론, 리뷰) | Outlier `[06:43]`, `theory.html` s03 | `onStep(step, el)` 콜백에서 CSS `transition: height .8s` 막대 높이 또는 SVG `<path d="...">` 곡선 보간(GSAP `seek(t)` 시 결정론적 상태 보장) |
| 10 | **덩어리 코드 하이라이트 + 옆 설명 (Chunked Code Focus)** | 10~20줄 최소 코드·의사코드 (기술 스택, 리뷰, 이론) | Karpathy, `stack.html` s05 | `.code.focus`에서 현재 `data-hl="k"` 줄만 `opacity:1`+배경 tint, 나머지 줄 `opacity:.4`. 오른쪽에 해당 덩어리의 "무엇을 하는가" 카드 1장만 `data-in="k" data-out="k+1"`로 교체 |
| 11 | **의도적 버그→수정 Diff (Bug-to-Fix Split)** | 흔한 실수·AI 검토 포인트 (기술 스택, 이론) | Karpathy `[1:22:28]`, Stachniss `[57:09]` | 빨간 테두리 카드(버그 코드+증상 그래프 발산) → `data-in="k+1"` 초록 테두리 카드(1줄 수정+정상 곡선) 나란히 대조 |
| 12 | **누적 진행 체크포인트 (Summary-So-Far Map)** | 3~5분 주기 중간 요약 (전 성인 유형) | Karpathy `[17:52]`, AI Coffee Break `[08:00]` | 0장 목차 칩(`.toc`)을 중간 장면에 재등장시켜 완료 구간=초록 체크, 현재 구간=유형색 강조, 남은 구간=흐림 처리 |
| 13 | **Ten-Frame & 블록 분해·합체 (Subitising Array)** | 유아 수 감각·짝꿍 수 (아이 강의 수학) | Numberblocks S2E5 (NCETM) | 10칸을 1×10 선형 외에 **2×5 격자(Ten-Frame)**로 CSS `translate` 재배열. 원래 칸=빨강, 추가 칸=파랑, 빈칸=점선으로 의미 색 고정 |
| 14 | **물리적 합체 → 사물 보상 (Blending + Payoff Pop)** | 유아 한글 자모·영어 파닉스·과학 원리 (아이 강의) | Alphablocks, EBS 한글이 야호 / 호기심딱지 | 두 블록(`ㄱ`+`ㅏ` 또는 `b`+`u`+`s`)이 좌우에서 중앙으로 슬라이드 결합 → 완성 순간 `.pop`으로 실제 그림 + 배지/딱지 아이콘 출현 |

---

## 확인 날짜 및 출처 요약

- **확인 날짜**: `2026-11-28`
- **직접 `yt-dlp` 메타·챕터·자막 확인 영상(20+편)**: Umar Jamil(`bCz4OMemCcA`), Yannic Kilcher(`W-O7AZNzbzQ`), AI Coffee Break(`J87hffSMB60`, `firXjwZ_6KI`), Jia-Bin Huang(`oGTasd3cliM`), Outlier(`HoKDTa5jHvg`), Welch Labs(`0VLAoVGf_74`), Andrej Karpathy(`zjkBMFhNj_g`, `VMj-3S1tku0`), Two Minute Papers(`HytucGhwTRs`), 3Blue1Brown(`eMlx5fFNoYc`), StatQuest(`zxQyTK8quyY`), Cyrill Stachniss(`uHbRKvD8TWg`), Steve Brunton(`i7q8bISGwMQ`), Raymond Andrade(`7TVWlADXwRw`), Patrick Loeber(`VVDHU_TWwUg`), TechWorld with Nana(`3c-iBn73dDE`), Fireship(`ORMx45xqWkA`), KMS Korean class(`NRLPj4EMPqI`), Computerphile(`1CIpzeNxIhU`), Acquired(`wYUTMgGxZzc`), 과학하고 앉아있네(`3C62ucUjsU8`), 안될과학(`JEFsmlVUFvQ`), NotebookLM Podcasts(`XPONb6IEUg4`), All-In Podcast(`cvxjqbfLVk0`).
- **웹 문서 교차 확인(COPPA 차단 아이 채널)**: NCETM Numberblocks Support Materials(`ncetm.org.uk`), BlocksUniverse Alphablocks Curriculum(`blocksuniverse.tv`), EBS 《한글이 야호 2》·《최고다 호기심딱지》 구성(`ebs.co.kr`, `kyobobook.co.kr`), 아동발달·SLP 페이싱 비교(`weespeech.com`, `littlewatchlist.com`).
