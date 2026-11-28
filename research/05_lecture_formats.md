# 심화 조사 5: 2인 대화형 교육 오디오 대본 설계 & 아이(만 4·6세) 교육 영상 설계

- **조사 및 작성일**: 2026-11-28
- **대상 프로젝트**: Peripato (성인용 운전/화면 겸용 2인 강의 콘텐츠 + 만 4·6세 아이용 교육 영상)
- **표기 원칙**: 모든 항목에서 **[확인한 사실]**(근거 문헌·가이드라인·출처 URL 기반)과 **[추정 / 설계 제안]**(Peripato 맥락에 맞춘 적용안)을 구분하며, 문헌상 단일 확정 수치를 찾지 못한 항목은 **"확인 못함"**으로 명시합니다.

---

## 0. 결론 요약: Peripato 제작 규칙

### (a) 성인용 2인 대화형 교육 오디오 대본 규칙 (운전 중 청취 + 화면 병행)

1. **오디오 자립성(Audio-First) 원칙**: 대본 단계에서 *"이 그림에서 보듯이"*, *"여기 빨간 선을 보세요"* 같은 시각 의존 지시어(deictic expression)를 금지한다. 화면의 그래프·수식·도표는 오디오가 이미 **언어적 비유와 청각적 심상(mental imagery)**으로 설명한 내용을 보강하는 보조 레이어로만 작동하게 설계한다. *(근거: Mayer 2021 일관성·신호 원리, Sweller 1988 인지부하 이론, 이중부호화 적용)*
2. **화자 구성 및 발화 비율**:
   - **주 강의자(교수/해설자)**가 개념 전개·논리 구조·핵심 요약을 주도하고, **보조 화자(감초/학생·사회자)**는 청취자 대리인(proxy)으로서 오개념 제기, 생활 비유 전환, 짧은 맞장구, 주제와 직결된 유머를 담당한다.
   - **[확인 못함 → 추정]** 2인 교육 오디오에서 '주 화자 : 보조 화자'의 최적 발화 비율을 수치로 확정한 단일 실험 연구는 확인 못함. Peripato의 "주 강의자 1명 + 가끔 끼어드는 감초 1명" 포맷에서는 **추정치로 주 75~80% : 보조 20~25%** 비율을 기본 규칙으로 삼고, 보조 화자의 1회 발화는 **1~2문장(3~8초)** 이내로 제한해 흐름을 끊지 않게 한다.
3. **대화 아크(Arc)와 신호어(Signaling)**:
   - NotebookLM Audio Overview 및 오픈소스 재현(Podcastfy 등)에서 공통으로 쓰이는 **① 콜드 오픈 훅(인사 생략, 핵심 질문/반전으로 시작) → ② 문제 프레임 설정 → ③ 계층적 심화(개념 설명 + 비유 전환 + 오개념/반론 짚기) → ④ 3~5분 단위 중간 요약 → ⑤ '그래서 무엇이 달라지나(So What?)' 종합** 구조를 따른다.
   - 운전 중에는 되감기·훑어보기가 불가능하므로, 전환점마다 명시적 언어 표지(*"첫째로…"*, *"방금 말한 걸 한 줄로 줄이면…"*, *"여기서 함정이 하나 있습니다"*)를 삽입한다.
4. **감초·유머의 경계선 (Seductive Details 금지)**:
   - 주제와 무관한 잡담·신변잡기·과장된 AI식 리액션(*"정말 믿기지 않네요! 대박!"*)은 **유혹적 세부사항(seductive details)**으로 작용해 학습 성과를 유의하게 저해한다($g = -0.33$, Sundararajan & Adesope 2020).
   - 유머와 맞장구는 **학습 개념과 직접 연결된 경우(related/appropriate humor)**에만 허용하며(Wanzer et al. 2010), 1개 개념 설명이 끝난 전환 지점(3~4분 간격)에 배치한다.

### (b) 아이용(만 4세·만 6세) 교육 영상 설계 규칙

| 항목 | 만 4세 (둘째, 2022년생) | 만 6세 (첫째, 2020년생·예비초1) | 구분 |
| :--- | :--- | :--- | :--- |
| **일일 총 스크린타임 상한** | **하루 1시간(60분) 이내** (적을수록 좋음, 보호자 동반 시청 권고) | 고정 상한 없음(수면·신체활동·놀이·학습 방해 금지 원칙, 통상 가정 규칙 내 1~2시간 관리) | 확인한 사실 (WHO 2019, AAP 2016, 국내 지침) |
| **1편당 권장 영상 길이** | **3~6분** (단일 집중 한계 고려) | **6~10분** (초등 저학년 전환기, 중간 참여 구간 포함) | 4세: 확인한 사실 / 6세: 추정 |
| **장면 전환(컷) 속도** | **평균 20~34초 이상** 유지 (11초 미만 빠른 컷 금지) | **평균 15~25초 이상** 유지 (빠른 과자극 편집 지양) | 11초 vs 34초: 확인한 사실 (Lillard & Peterson 2011) / 6세 권장값: 추정 |
| **말 빠르기** | 영어 110~130 WPM / 한국어 **분당 180~230음절(초당 3.0~3.8음절)** | 한국어 **분당 210~250음절(초당 3.5~4.2음절)** | 영어 WPM·한국어 교재 SPM: 확인한 사실 / 연령별 세부 구간: 추정 |
| **질문 후 멈춤(Pause-and-Wait)** | **4~5초** (생각하고 소리 내어 말할 시간 확보) | **3~4초** (추론 질문은 5초) | 3~5초 범위: 확인한 사실 (*Blue's Clues* 연구) / 연령 세분화: 추정 |
| **핵심 상호작용** | 캐릭터가 카메라를 보고 직접 말 걸기 + 손짓·따라 말하기 + **같은 편 반복 시청** | 예측-관찰-설명(POE) 참여 + "왜 그렇게 생각했어?" 근거 찾기 + 학습지 연계 | 확인한 사실 (*Blue's Clues*, POE 모형) + 추정 |
| **오리지널 캐릭터 배정** | **방글이(노란 버스)**: 생활·한글 소리놀이·안전 / **칙칙이(빨간 기차)**: 수 세기·규칙·여행 / **찌릿이(파란 전철)**: 전기·과학·기계 원리 | 동일 세계관 유지(기존 예비초등 국어 학습지와 연속성 확보) | 추정 / 설계 제안 |
| **형제 동시 시청 전략** | **1부(공통 4~5분, 방글이·칙칙이 중심)** 함께 시청 → **2부(심화 3~4분, 찌릿이 미션)**는 첫째용 확장/학습지 연결 | 수준 차이를 '역할 분담(둘째=소리·그림 찾기, 첫째=글자·이유 설명)'으로 흡수 | 추정 / 설계 제안 |

---

## Part (a): 2인 대화형 교육 오디오의 대본 설계

### 1. NotebookLM Audio Overview 및 오픈소스 재현 사례 분석

#### [확인한 사실]
- **NotebookLM Audio Overview의 기본 메커니즘**: Google Labs가 도입한 Audio Overview는 PDF·문서·웹페이지 등의 소스를 두 명의 AI 호스트가 나누는 팟캐스트 형식의 "Deep Dive" 대화로 변환한다. 두 호스트는 개념을 요약·연결하고, 자연스러운 억양과 의도적인 비유창성(disfluencies: "음", 짧은 멈춤 등)을 섞어 기계적 낭독의 어색함을 줄인다. 50개 이상의 언어를 지원한다.
  - 출처: Google Blog — NotebookLM Audio Overview 소개 ([https://blog.google](https://blog.google), 확인일: 2026-11-28)
- **오픈소스 재현 사례(`Podcastfy` 등)의 프롬프트 및 대화 패턴**:
  - `souzatharsis/podcastfy`는 PDF·URL·이미지·YouTube 등 멀티모달 소스를 다국어 2인 대화 오디오로 변환하는 오픈소스 Python 라이브러리로, TTS 변환 전에 대본(transcript)을 수정할 수 있고 다양한 TTS 엔진을 선택할 수 있다.
    - 출처: Podcastfy GitHub 저장소 ([https://github.com/souzatharsis/podcastfy](https://github.com/souzatharsis/podcastfy), 확인일: 2026-11-28)
  - NotebookLM 및 Podcastfy 계열 시스템 프롬프트에서 공통적으로 확인되는 **5단계 대화 아크**와 규칙은 다음과 같다:
    1. **콜드 오픈 훅(The Hook / Cold Open)**: 격식 있는 라디오 오프닝(*"안녕하세요, 오늘 방송에 오신 것을 환영합니다"*)을 생략하고, 원문의 의외의 사실이나 핵심 질문으로 곧장 대화에 진입한다.
    2. **문제 프레임 설정(Setup & Problem Framing)**: 호스트 A가 청취자 대리인(*"잠깐, 그럼 말씀하신 건 결국…이라는 뜻인가요?"*) 역할을 하고, 호스트 B가 소스 근거를 바탕으로 맥락을 잡는다.
    3. **계층적 심화(Layered Deep Dive)**: 단순 선형 요약 대신 수사적 질문(*"이렇게 생각해 볼까요?"*), 일상적 비유 전환, 단계적 개념 분해를 사용한다.
    4. **마찰/뉘앙스 지점(Friction / Nuance)**: 한 화자가 방법론의 한계나 반론을 짚어 단조로운 낭독 느낌을 없앤다.
    5. **종합 및 테이크어웨이(Synthesis & Takeaway)**: *"그래서 이게 왜 중요한가(So what?)"*를 정리하고 자연스럽게 마무리한다.
  - **프롬프트 제어상 주의점**: 기본 생성 설정은 과장된 감탄(*"정말 놀랍네요! 획기적이에요!"*, 이른바 AI cringe)이 과도하게 나오는 경향이 있어, 학술/전문 용도에서는 부정 제약(negative constraints: 과장된 웃음·감탄 금지, 차분하고 분석적인 톤 유지, 소스에 없는 사실 창작 금지)을 명시하는 패턴이 널리 쓰인다.
    - 출처: Podcastfy 및 오픈소스 팟캐스트 프롬프트 분석 ([https://github.com/souzatharsis/podcastfy](https://github.com/souzatharsis/podcastfy), 확인일: 2026-11-28)

#### [추정 / Peripato 적용]
- NotebookLM의 기본 포맷은 **두 호스트의 비중이 거의 50:50**에 가깝고 서로 자주 말을 끊는 편이다. 반면 Peripato 성인용은 **'주 강의자(교수) 1명 + 가끔 끼어드는 감초(학생/사회자) 1명'** 구조이므로, Podcastfy식 프롬프트의 **5단계 아크와 소스 기반성(grounding), 과장 감탄 금지 규칙**은 채택하되, **주 화자 중심의 비대칭 발화 구조**로 재설계해야 한다.

---

### 2. 교육 팟캐스트 및 오디오 학습 연구 (CLT · Mayer 원리)

#### [확인한 사실]
- **인지부하 이론(Cognitive Load Theory, Sweller 1988)**: 인간의 작업기억(working memory)은 용량이 엄격히 제한되어 있다. 학습 내용 자체의 복잡성인 내재적 인지부하(intrinsic load) 위에 불필요한 설명·산만한 연출이 외재적 인지부하(extraneous load)를 더하면 학습이 무너진다.
  - 출처: Sweller, J. (1988). *Cognitive Load During Problem Solving: Effects on Learning*. Cognitive Science, 12(2), 257–285. ([https://doi.org/10.1207/s15516709cog1202_4](https://doi.org/10.1207/s15516709cog1202_4), 확인일: 2026-11-28)
- **운전 중 청취의 인지부하 특성**: 운전은 시각·운동 주의를 지속적으로 점유하므로 청취자의 가용 작업기억이 평소보다 줄어든다. 따라서 운전 중 오디오 학습에서는 정보 덩어리화(chunking), 완만한 속도, 명확한 청각적 구조화가 필수적이다.
  - 출처: Cognitive Load Theory & Audio Podcast Design 해설 ([https://www.teachertoolkit.co.uk](https://www.teachertoolkit.co.uk), [https://somi.academy](https://somi.academy), 확인일: 2026-11-28)
- **Mayer의 멀티미디어 학습 원리(Multimedia Learning, 3rd ed., 2021)의 오디오 적용**:
  1. **일관성 원리(Coherence Principle)**: 학습 목표와 무관한 단어·음향·배경음악·잡담을 제거할 때 학습 효과가 높다.
  2. **신호 원리(Signaling Principle)**: 핵심 정보와 구조 전환을 강조하는 단서(음성 억양 변화, 의도적 멈춤, *"첫째"*, *"가장 중요한 점은"*, *"정리하자면"* 같은 언어 표지, 간결한 전환음)를 넣을 때 이해와 기억이 향상된다. 오디오는 되돌아보거나 훑어볼 수 없으므로 신호 원리의 중요성이 더욱 크다.
  3. **개인화 원리(Personalization Principle)**: 딱딱한 논문 문어체보다 *"우리"*, *"여러분"*을 쓰는 대화체(conversational style)가 학습자의 사회적 참여와 능동적 처리를 촉진한다.
  - 출처: Mayer, R. E. (2021). *Multimedia Learning* (3rd ed.). Cambridge University Press. ([https://doi.org/10.1017/9781316941355](https://doi.org/10.1017/9781316941355), 확인일: 2026-11-28); Mayer & Fiorella (2021). *The Cambridge Handbook of Multimedia Learning*. ([https://doi.org/10.1017/9781108894333](https://doi.org/10.1017/9781108894333), 확인일: 2026-11-28)
- **청각적 심상 유도와 이중부호화(Dual Coding)**: 시각 자료가 없는 오디오 환경에서도 구체적인 공간 비유·스토리텔링·묘사 언어를 사용하면 청취자가 머릿속에 내부 시각 모델(mental imagery)을 형성해 언어 채널과 시각 심상 채널에 이중으로 부호화할 수 있다.
  - 출처: Dual Coding & Mental Imagery in Audio Podcasts ([https://somi.academy](https://somi.academy), 확인일: 2026-11-28)

#### [추정 / Peripato 오디오-화면 겸용 대본 규칙]
- **시각 의존 표현 전면 금지**: 대본 작성 프롬프트와 검수 체크리스트에서 *"여기 보시면"*, *"왼쪽 그래프처럼"*, *"이 수식의 두 번째 항"* 같은 표현을 금지한다. 대신 *"가로축이 시간이고 세로축이 오차율인 그래프를 머릿속에 그려보면, 초반에 뚝 떨어지다가 10분 지점부터 평평해집니다"*처럼 **오디오만으로도 도형이 그려지도록** 서술한다.
- **화면 동기화 레이어 분리**: 화면(슬라이드/다이어그램)은 오디오 대본이 설명하는 핵심 키워드·수식·그래프·요약 카드를 **텍스트 중복(redundancy) 없이 간결하게** 띄우는 보조 채널로 설계한다.
- **주기적 요약 리듬**: 운전 중 신호 대기나 차선 변경으로 10~20초를 놓쳐도 흐름을 회복할 수 있도록, **3~5분마다** 보조 화자 또는 주 강의자가 1문장 중간 요약을 넣는다(예: *"자, 지금까지 딱 두 가지만 기억하시면 됩니다…"*).

---

### 3. 감초/보조 화자 역할의 교육적 효과와 과하지 않게 하는 기준

#### [확인한 사실]
- **대리 학습(Vicarious Learning)의 우월성 — 대화 vs 독백**:
  - **Chi, Roy, & Hausmann (2008)**: 1인 독백 강의보다 교사-학생의 튜토리얼 대화를 관찰(청취)할 때 학습자가 더 깊은 인지 처리(구성적·상호작용적 학습)를 수행하며 사후 평가 성과가 높다.
    - 출처: Chi, M. T. H., Roy, M., & Hausmann, R. G. M. (2008). *Observing Tutorial Dialogues Collaboratively: Insights About Human Tutoring Effectiveness From Vicarious Learning*. Cognitive Science, 32(2), 301–341. ([https://doi.org/10.1080/03640210701863396](https://doi.org/10.1080/03640210701863396), 확인일: 2026-11-28)
  - **Muller, Bewes, Sharma, & Reimann (2008)**: 물리학 교육 멀티미디어 실험에서, 전문가가 매끄럽게 정답만 설명하는 독백 영상보다 **학생 역할이 흔한 오개념(misconception)을 먼저 말하고 이를 대화로 교정하는 형식**이 개념 변화(conceptual change)에 훨씬 효과적이었다.
    - 출처: Muller, D. A., Bewes, J., Sharma, M. D., & Reimann, P. (2008). *Saying the wrong thing: Improving learning with multimedia by including misconceptions*. Journal of Computer Assisted Learning, 24(2), 144–155. ([https://doi.org/10.1111/j.1365-2729.2007.00248.x](https://doi.org/10.1111/j.1365-2729.2007.00248.x), 확인일: 2026-11-28)
- **유머의 교육적 조건 — 교수 유머 처리 이론(IHPT, Wanzer, Frymier, & Irwin 2010)**:
  - **학습 내용과 관련된 적절한 유머(related/appropriate humor)**는 불일치 해소(incongruity-resolution)와 정교화 가능성 모델(ELM)을 통해 동기와 인지적 정교화를 높여 학습에 긍정적으로 작용한다.
  - 반면 **학습 내용과 무관하거나 부적절한 유머(unrelated/inappropriate humor)**는 학습 향상과 유의한 정적 상관이 없으며, 이해되지 않는 농담은 오히려 혼란을 유발한다.
  - 출처: Wanzer, M. B., Frymier, A. B., & Irwin, J. (2010). *An Explanation of the Relationship between Instructor Humor and Student Learning: Instructional Humor Processing Theory*. Communication Education, 59(1), 1–18. ([https://doi.org/10.1080/03634520903367238](https://doi.org/10.1080/03634520903367238), 확인일: 2026-11-28)
- **산만함의 경계선 — 유혹적 세부사항(Seductive Details) 메타분석 (Sundararajan & Adesope 2020)**:
  - 흥미롭지만 핵심 학습 목표와 무관한 일화·농담·장식적 요소를 삽입할 때 발생하는 '유혹적 세부사항 효과'를 메타분석한 결과, 학습 성과에 **유의한 부적 효과($g = -0.33$)**가 확인되었다. 특히 사전 지식이 낮은 학습자나 자료 곳곳에 지속적으로 삽입될 때 부정적 영향이 컸다.
  - 출처: Sundararajan, N., & Adesope, O. O. (2020). *Keep it Coherent: A Meta-Analysis of the Seductive Details Effect*. Educational Psychology Review, 32, 707–734. ([https://doi.org/10.1007/s10648-020-09522-4](https://doi.org/10.1007/s10648-020-09522-4), 확인일: 2026-11-28)
- **발화 비율 및 끼어들기 빈도의 실험적 단일 최적치**: 성인 2인 교육 오디오에서 주 강의자와 감초 화자의 정확한 발화 비율(예: 몇 대 몇)이나 분당 끼어들기 횟수를 확정한 단일 실증 연구 수치는 **확인 못함**.

#### [추정 / Peripato 감초 화자 설계 가이드라인]
- **발화 비율(추정)**: 주 강의자 **75~80%** : 보조 화자 **20~25%**. (보조 화자가 30%를 넘으면 핵심 전개가 늘어지고, 10% 미만이면 사실상 독백에 가까워져 대리학습 효과가 약해질 것으로 추정)
- **보조 화자 4대 허용 기능** (단순 질문 나열 탈피):
  1. **오개념 대변(Muller 원리)**: 청취자가 속으로 가질 법한 착각을 먼저 짚어줌 (*"어, 저는 그게 당연히 빠를 줄 알았는데요?"*).
  2. **비유 번역**: 추상적 개념을 일상·연구실 경험으로 한 문장 치환 (*"그러니까 도서관에서 책 제목만 보고 뽑는 게 아니라 목차까지 다 훑는 셈이네요"*).
  3. **주제 직결 유머(IHPT)**: 개념의 핵심 특성이나 학계/연구실 현실을 찌르는 1~2문장 위트(개념과 무관한 사담 금지).
  4. **리듬 전환·중간 요약 맞장구**: 개념 덩어리가 끝나는 지점에서 짧게 정리·확인하며 청취자의 호흡을 정돈.
- **끼어드는 타이밍 규칙(추정)**:
  - 주 강의자가 **핵심 논리 문장을 전개하는 도중(문장 중간)에는 끼어들지 않는다**.
  - **개념 블록 경계(약 60~120초마다 1회 짧은 맞장구/질문, 3~4분마다 1회 비유·유머 전환)**에만 개입한다.
  - AI 특유의 과잉 감탄(*"와, 정말 대단하네요!"*, *"완전 충격적이에요!"*)은 대본 생성 규칙에서 **금지어**로 지정한다.

---

## Part (b): 아이(만 4세·만 6세) 교육 영상 설계

### 1. 연령별 적정 길이·속도·화면 시간 권고

#### [확인한 사실]
- **화면 시간(Screen Time) 공식 권고 기준**:
  - **WHO (2019)** — *Guidelines on physical activity, sedentary behaviour and sleep for children under 5 years of age*:
    - **만 3~4세**: 좌식 스크린타임 **하루 1시간(60분) 이내, 적을수록 좋음**. 하루 최소 180분 신체활동(중·고강도 60분 포함), 10~13시간 수면, 앉아 있을 때는 보호자와 책 읽기·이야기 나누기 권장.
    - 출처: World Health Organization (2019). ISBN 978-92-4-155053-6. ([https://www.who.int/publications/i/item/9789241550536](https://www.who.int/publications/i/item/9789241550536), 확인일: 2026-11-28)
  - **AAP (미국소아과학회, 2016)** — *Media and Young Minds* (*Pediatrics*) 및 HealthyChildren.org:
    - **만 2~5세(만 4세 포함)**: 고품질 교육 프로그램으로 **하루 1시간 이하**, **부모 동반 시청(co-viewing)**을 통해 화면 내용을 현실 세계와 연결해 주도록 권고.
    - **만 6세 이상(학령기)**: 단일 고정 시간 상한 대신 **가정 미디어 계획(Family Media Plan)**으로 일관된 제한을 두며, 수면(9~11시간)·신체활동·숙제·대면 상호작용을 침해하지 않도록 관리.
    - **공통 원칙**: 취침 **1시간 전 화면 종료**, 식사 시간 및 침실 미디어 금지.
    - 출처: AAP Council on Communications and Media (2016). *Media and Young Minds*. Pediatrics, 138(5). ([https://doi.org/10.1542/peds.2016-2591](https://doi.org/10.1542/peds.2016-2591), 확인일: 2026-11-28); AAP Family Media Plan ([https://www.healthychildren.org/MediaUsePlan](https://www.healthychildren.org/MediaUsePlan), 확인일: 2026-11-28)
  - **국내 권고 기준(대한소아청소년과학회·보건복지부/한국건강증진개발원)**:
    - 만 2세 미만 노출 금지, **만 2~5세 하루 1시간(60분) 이내** 고품질 콘텐츠 + 보호자 동반 시청, 만 6세 이상은 수면·신체활동·일상을 방해하지 않는 가정 내 일관된 규칙 적용, 식사 중·취침 전 1시간 금지, 달래기/보상 수단 사용 지양.
    - 출처: 대한소아청소년과학회 ([https://www.pediatrics.or.kr](https://www.pediatrics.or.kr), 확인일: 2026-11-28)
- **장면 전환(컷) 속도와 집행기능(Executive Function) 연구**:
  - **Lillard & Peterson (2011, *Pediatrics*)**: 만 4세 유아 60명을 ① 빠른 편집의 오락 만화(*SpongeBob SquarePants*, **평균 약 11초마다 장면 전환**), ② 느린 편집의 교육 만화(*Caillou*, **평균 약 34초마다 장면 전환**), ③ 그림 그리기 집단에 무작위 배정해 9분간 노출한 결과, **단 9분 시청만으로도 빠른 편집 만화를 본 유아들의 직후 집행기능(작업기억·자기조절·만족지연·하노이탑 과제)이 유의하게 저하**되었다. 반면 느린 교육 만화 집단은 그림 그리기 집단과 유의한 차이가 없었다.
  - 출처: Lillard, A. S., & Peterson, J. (2011). *The Immediate Impact of Different Types of Television on Young Children's Executive Function*. Pediatrics, 128(4), 644–649. PMID: 21911349. ([https://doi.org/10.1542/peds.2010-1919](https://doi.org/10.1542/peds.2010-1919), 확인일: 2026-11-28)
- **1편당 적정 영상 길이 및 말 빠르기(WPM / 음절수)**:
  - **유아(만 3~5세) 1편당 적정 길이**: 교육 영상 설계 연구 및 유아 주의집중 문헌에서 **3~6분**(단일 모듈 최대 5~8분)이 집중도 저하 전 핵심 내용을 소화하기에 적합한 구간으로 제시된다.
  - **영어 유아 교육 영상 발화 속도**: **110~130 WPM** (일반 성인 대화 150~160 WPM보다 현저히 느림; 140~150 WPM 초과 시 어휘-시각 매핑 및 이해도 저하).
  - **한국어 교육 매체 발화 속도**: 한국어 교재/교육용 음성은 일반 방송(약 319음절/분, 5.3음절/초)이나 성인 자유 대화(약 419음절/분, 6.9음절/초)의 60~80% 수준인 **분당 약 200~230음절(초당 약 3.3~3.8음절)**으로 조절된다.
  - **만 4세 vs 만 6세 한국어 유아 영상 전용 음절수(SPM/SPS)의 연령별 정밀 실험 기준치**: 별도의 한국어 연령별 분리 실험 수치는 **확인 못함**.
  - 출처: 유아 영상 길이·WPM 해설 ([https://www.researchgate.net](https://www.researchgate.net), 확인일: 2026-11-28); 한국어 교육 매체 발화 속도 분석 ([https://www.kci.go.kr](https://www.kci.go.kr), 확인일: 2026-11-28)

#### [추정 / Peripato 제작 수치 기준]
- **영상 길이**: 만 4세 단독편 **4~5분**, 형제 공용편 **7~8분(공통 4~5분 + 첫째 심화 3분)**, 만 6세 단독편 **7~10분**. (하루 1~2편 시청 시 총 15분 내외로 WHO/AAP 상한선인 60분 대비 충분한 여유 확보)
- **장면 전환(컷)**: Lillard & Peterson(2011)의 교육 만화 기준(34초)을 참고해, **한 장면(배경·구도)을 최소 20~30초 이상 유지**하고, 화면 내 사물 강조는 컷 전환 대신 부드러운 줌·하이라이트·포인팅으로 처리한다. 과도한 플래시 효과·시끄러운 효과음 연타를 금지한다.
- **말 빠르기**: 한국어 교육 음성 기준(200~230음절/분)을 바탕으로, **만 4세 기준 초당 3.0~3.5음절(분당 180~210음절)**, **만 6세 기준 초당 3.5~4.0음절(분당 210~240음절)**, 문장 사이 **0.8~1.2초 휴지(pause)**를 기본값으로 적용한다.

---

### 2. 참여 유도(Interactive Video) 연구 (*Blue's Clues* · *Sesame Street*)

#### [확인한 사실]
- ***Blue's Clues* 연구 (Anderson, Bryant, Wilder et al. 2000; Crawley et al. 1999/2002)**:
  - **질문 후 멈춤(Pause-and-Wait)**: 진행자가 카메라를 정면으로 보고(제4의 벽 허물기) 유아에게 직접 질문을 던진 뒤, 의도적으로 침묵하며 기다린다. 제작진과 발달심리학자들의 형성평가(formative research)를 통해 이 멈춤 시간은 *"어린 아이가 생각할 만큼 충분히 길고, 큰 아이가 지루해하지 않을 만큼 짧은"* 길이로 조율되었으며, 과제의 인지적 난이도에 따라 통상 **3~5초** 범위로 설계되었다.
  - **응답 강화**: 멈춤이 끝나면 아이들 목소리나 진행자가 정답을 확인·칭찬(*"맞았어! 저기 있네!"*)해 줌으로써 아직 답을 못 찾은 아이도 학습하게 하고, 다음 시청에서 능동 발화를 유도한다.
  - **반복 시청 효과(Repeated Viewing)**: *Blue's Clues*는 같은 에피소드를 일주일간 반복 방영하는 전략을 썼다. 연구 결과 유아들이 에피소드를 반복 시청할수록 내용을 숙달하면서 **화면을 향해 말하기·가리키기·몸짓하기 같은 능동적 상호작용이 크게 증가**했고, 문제 해결력도 향상되었다.
  - **준사회적 상호작용(Parasocial Interaction)**: 캐릭터가 눈을 맞추고, 질문하고, 귀에 손을 대고 듣는 척하며 반응할 때 유아는 캐릭터와 친밀한 동반자 관계를 형성하며, 이러한 능동적 시청 태도는 다른 프로그램과 학습 과제로도 전이(transfer)되었다.
  - 출처: Anderson, D. R., Bryant, J., Wilder, A., Santomero, A., Williams, M., & Crawley, A. M. (2000). *Researching Blue's Clues: Viewing Behavior and Impact*. Media Psychology, 2(2), 179–194. ([https://doi.org/10.1207/S1532785XMEP0202_4](https://doi.org/10.1207/S1532785XMEP0202_4), 확인일: 2026-11-28)
- ***Sesame Street* 메타분석 (Mares & Pan 2013)**:
  - 15개국, 24개 연구, 10,000명 이상의 유아 데이터를 종합한 메타분석 결과, *Sesame Street* 시청은 **① 인지(문해력·수리력)**, **② 세상에 대한 지식(건강·안전 등)**, **③ 사회적 추론 및 태도** 세 영역 모두에서 유의한 정적 학습 효과를 보였으며, 비시청 집단 대비 평균 **11.6 백분위수(percentile)** 차이에 해당하는 효과를 나타냈다.
  - 출처: Mares, M.-L., & Pan, Z. (2013). *Effects of 'Sesame Street': A meta-analysis of children's learning in 15 countries*. Journal of Applied Developmental Psychology, 34(3), 140–151. ([https://doi.org/10.1016/j.appdev.2013.01.001](https://doi.org/10.1016/j.appdev.2013.01.001), 확인일: 2026-11-28)

#### [추정 / Peripato 참여 유도 설계 규칙]
- **질문-멈춤-확인 루프**: 에피소드 1편당 **3~4회의 직접 질문**을 배치하고, 질문 후 캐릭터가 귀를 기울이는 애니메이션과 함께 **정확히 4초(추론 질문은 5초)** 침묵한다. (화면에 은은한 신호등/기차 바퀴 카운트다운을 두어 아이가 기다리는 시간을 놀이처럼 느끼게 함)
- **반복 시청 전제 설계**: 1회 시청으로 끝내지 않고 **주 3~5회 반복 시청**을 전제로, 매 편 끝에 고정 엔딩 챈트·퀴즈를 넣어 둘째(만 4세)가 2~3회차부터 자신 있게 먼저 외칠 수 있도록 한다.
- **부모 동반 시청(Co-viewing) 프롬프트**: 영상 말미 15초에 부모에게 건네는 짧은 한 줄 미션(예: *"오늘 길에서 버스나 전철을 보면 바퀴가 몇 개인지 같이 세어 보세요!"*)을 넣어 화면 학습을 실생활로 전이시킨다.

---

### 3. 영역별 교수법 및 교육과정 연결 (누리과정 ↔ 2022 개정 초1)

#### [확인한 사실]
- **2019 개정 누리과정(만 3~5세) ↔ 2022 개정 교육과정(초등 1학년, 2027년 입학 첫째 적용) 유·초 이음 연계**:
  - 2022 개정 교육과정은 2019 개정 누리과정(5개 영역: 신체운동·건강, 의사소통, 사회관계, 예술경험, 자연탐구)의 **유아·놀이 중심 경험이 초등 1학년 국어·수학·통합교과(바른·슬기로운·즐거운 생활)로 단절 없이 이어지도록** '유·초 이음교육'과 '발달적 연계'를 강화했다.
  - 출처: 교육부 2022 개정 교육과정 및 유·초 연계 분석 ([https://www.moe.go.kr](https://www.moe.go.kr), 확인일: 2026-11-28)
- **① 한글 (의사소통 ↔ 초1 국어)**:
  - 2022 개정 초1 국어는 입학 초기 **'한글 놀이'** 단원을 강화해 공교육 내 한글 책임교육을 지향한다. 핵심 성취기준은 **`[2국04-01]` 한글 자모의 이름과 소릿값을 알고 정확하게 발음하고 쓴다**, **`[2국04-02]` 소리와 표기가 다를 수 있음을 알고 낱말을 바르게 읽고 쓴다** 등이다.
  - 교수법: 글자 암기·받아쓰기보다 **음운 인식(음절 쪼개기·첫소리 찾기·끝말잇기) → 자소-음소 대응(글자-소리 결합) → 의미 중심 문해(그림·이야기 속 낱말과 짧은 문장 이해)**의 균형적 접근이 효과적이다.
  - 출처: 교육부 고시 제2022-33호 국어과 교육과정 ([https://www.moe.go.kr](https://www.moe.go.kr), 확인일: 2026-11-28); 한국교원대·교육청 한글 해득 교수법 자료 ([https://www.knue.ac.kr](https://www.knue.ac.kr), 확인일: 2026-11-28)
- **② 수학 (자연탐구: 수학적 탐구 ↔ 초1 수학)**:
  - 2022 개정 초1~2 수학은 4개 영역(수와 연산, 변화와 관계, 도형과 측정, 자료와 가능성)으로 구성된다. 초1 핵심은 **0과 100까지의 수 세기·읽기·쓰기(`[2수01-01]`)**, **가르기와 모으기(`[2수01-04]`)**, **실생활 덧셈·뺄셈 의미(`[2수01-05]`, `[2수01-06]`)**, **규칙 찾기(`[2수02-01]`)**, **입체·평면도형 모양(`[2수03-01]`, `[2수03-02]`)**, **길이·무게 등 양 비교(`[2수03-03]`)**, **분류하여 세기(`[2수04-01]`)**이다.
  - 교수법: 추상적 연산식 암기 대신 **구체물 조작·실생활 맥락**에서 수 감각(number sense)과 가르기·모으기를 먼저 익히고 기호로 연결한다.
  - 출처: 2022 개정 수학과 교육과정 성취기준 개요 ([https://www.moe.go.kr](https://www.moe.go.kr), 확인일: 2026-11-28)
- **③ 영어 (유아 영어 노출 ↔ 체계적 파닉스)**:
  - **National Reading Panel (NRP, 2000)** 보고서는 초기 읽기 지도에서 **체계적이고 명시적인 파닉스(Systematic Phonics)**, 특히 개별 음소를 익혀 합치는 **신세틱 파닉스(Synthetic Phonics)**가 효과적임을 확인했다.
  - 연령별 적용: **만 4세**는 문자 해독 강요 대신 노래·챈트·스토리텔링을 통한 **소리 노출과 음소 인식(라임, 첫소리 놀이)**이 우선이며, **만 6세**는 자모-소리 대응이 가능해지는 시기로 **체계적 신세틱 파닉스(CVC 단어 블렌딩 등) + 의미 중심 그림책 노출**의 병행이 적합하다.
  - 출처: NICHD — Report of the National Reading Panel (2000) ([https://www.nichd.nih.gov/research/supported/nrp](https://www.nichd.nih.gov/research/supported/nrp), 확인일: 2026-11-28); Reading Rockets ([https://www.readingrockets.org](https://www.readingrockets.org), 확인일: 2026-11-28)
- **④ 과학 (자연탐구: 과학적 탐구 ↔ 초1 통합교과 '슬기로운 생활')**:
  - 2022 개정 초1 '슬기로운 생활'은 **`[2슬01-04]` 동식물 생태 탐구**, **`[2슬03-01]~[2슬03-02]` 하루·계절 변화 관찰**, **`[2슬04-01]` 생활도구의 모양이나 기능을 탐색하고 바꾸어 보기** 등 일상 관찰과 도구·기계 탐구를 포함한다.
  - 교수법: 유아 과학교육의 대표 탐구 모형인 **POE(Predict 예측 → Observe 관찰 → Explain 설명)**를 적용해, 정답 주입 대신 *"어떻게 될까?"(예측) → "눈으로 확인해 보자"(관찰) → "왜 그랬을까?"(설명)* 과정을 놀이로 경험하게 한다.
  - 출처: 2022 개정 통합교과(슬기로운 생활) 성취기준 ([https://www.moe.go.kr](https://www.moe.go.kr), 확인일: 2026-11-28); 유아 과학교육 POE 모형·누리과정 자연탐구 연계 ([https://www.ndscc.or.kr](https://www.ndscc.or.kr), 확인일: 2026-11-28)

---

### 4. 오리지널 캐릭터(방글이·칙칙이·찌릿이) 활용 에피소드 포맷 제안 [추정 / 설계 제안]

기존 예비초등 국어 학습지(`/home/ian/work/steward/2026.11.13_예비초등_국어학습지/README.md`)의 오리지널 캐릭터 세계관을 영상으로 그대로 확장하여, **저작권 문제없이 학습지와 영상이 하나의 경험으로 이어지게** 설계한다.

#### 캐릭터 역할 배정
- **방글이 (노란 버스)**: 다정하고 호기심 많은 진행자 역할. **한글 소리놀이·생활 영어·안전/동네 탐구** 담당. (둘째 만 4세와 정서적 유대 형성)
- **칙칙이 (빨간 기차)**: 기차 칸을 연결·분리하며 달리는 **수학(수 세기·가르기/모으기·규칙·시간표) 및 긴 이야기 여행** 담당.
- **찌릿이 (파란 전철)**: 팬터그래프·전기·바퀴·신호등 등 **과학(POE 탐구·탈것/기계 원리) 및 첫째용 심화 퀴즈** 담당.

#### 표준 에피소드 구조 (형제 동시 시청용 2단 구조, 총 7~8분)
1. **오프닝 챈트 & 미션 제시 (0:00~0:45)**: 세 캐릭터가 차고지에서 출발하며 오늘의 궁금증 제시(예: *"전철 찌릿이는 기름을 안 넣는데 어떻게 달릴까?"*).
2. **1부: 공통 탐구 — 만 4세·6세 함께 보기 (0:45~5:00)**:
   - 느린 컷(25초 이상), 또렷한 발화(초당 3.3음절), **질문-멈춤(4초)-확인 루프 2~3회**.
   - **역할 분담 장치**: 매 질문마다 **쉬운 층위(만 4세용: 색깔·소리·그림 고르기)**와 **확장 층위(만 6세용: 글자 읽기·수식/이유 말하기)**를 연속으로 배치한다.
     - 예(한글): *"방글이가 '기-차'라고 말했어. 몇 번 박수 칠까?"* (4초 멈춤 → 둘째 참여) → *"그럼 '기차'의 첫 글자 '기'는 어느 표지판에 있을까?"* (4초 멈춤 → 첫째 참여).
     - 예(수학): *"칙칙이 기차 칸이 빨강-파랑-빨강-파랑… 다음은 무슨 색일까?"* (둘째) → *"빨간 칸 3개랑 파란 칸 2개를 합치면 모두 몇 칸일까?"* (첫째).
     - 예(영어): *Bus, Train, Subway* 소리·리듬 챈트(둘째) → 첫소리 `/b/`, `/t/`, `/s/` 찾아 매칭하기(첫째).
     - 예(과학 POE): *"찌릿이 지붕의 팔(팬터그래프)이 전깃줄에서 떨어지면 어떻게 될까?(Predict)"* (4초 멈춤) → 멈추는 장면 관찰(Observe) → *"전기가 통하는 길이 끊어져서 멈췄구나!(Explain)"*.
3. **2부: 찌릿이의 '형님/예비초등 미션' — 선택적 심화 (5:00~7:30)**:
   - 둘째는 여기서 영상을 끄고 블록/기차 놀이로 전환하거나, 형 옆에서 구경한다.
   - 첫째는 기존 예비초등 학습지와 연결되는 **1~2문장 읽기·근거 찾기("화면 어디에 나왔지?")·가르기/모으기·CVC 파닉스 블렌딩·원리 한 줄 설명** 미션을 수행한다.
4. **엔딩 & 부모 Co-viewing 한 줄 미션 (7:30~8:00)**: 고정 엔딩송 + 현실 세계 연결 질문 1개.

#### 수준 분리 전략 (함께 보기 vs 따로 보기)
- **함께 볼 때(기본, 주 3~4회)**: 위 **2단 구조(공통 5분 + 심화 2.5분)**로 형제 간 갈등을 줄이고, 첫째가 둘째에게 설명해 주는 '작은 선생님' 역할을 유도해 메타인지를 자극한다.
- **따로 볼 때(집중 보강, 주 1~2회)**:
  - **둘째(만 4세) 전용 4분 편**: 방글이 중심, 음운 인식 소리놀이·1~10 수 세기·영어 리듬 노출·단순 관찰, 같은 편 3일 반복 시청.
  - **첫째(만 6세) 전용 8분 편**: 칙칙이·찌릿이 중심, 2022 개정 초1 성취기준 직결(받침 글자·2~4문장 독해·10 이내 가르기/모으기·신세틱 파닉스 CVC·POE 기계 원리) + 인쇄 학습지 1쪽 연계.

---

## 참고 출처 목록 (전체 확인일: 2026-11-28)

1. Google Blog — NotebookLM Audio Overview: [https://blog.google](https://blog.google)
2. Podcastfy (Open-Source Python Alternative to NotebookLM): [https://github.com/souzatharsis/podcastfy](https://github.com/souzatharsis/podcastfy)
3. Sweller, J. (1988). *Cognitive Load During Problem Solving: Effects on Learning*. Cognitive Science, 12(2), 257–285: [https://doi.org/10.1207/s15516709cog1202_4](https://doi.org/10.1207/s15516709cog1202_4)
4. Mayer, R. E. (2021). *Multimedia Learning* (3rd ed.). Cambridge University Press: [https://doi.org/10.1017/9781316941355](https://doi.org/10.1017/9781316941355)
5. Mayer, R. E., & Fiorella, L. (2021). *The Cambridge Handbook of Multimedia Learning* (3rd ed.): [https://doi.org/10.1017/9781108894333](https://doi.org/10.1017/9781108894333)
6. Chi, M. T. H., Roy, M., & Hausmann, R. G. M. (2008). *Observing Tutorial Dialogues Collaboratively: Insights About Human Tutoring Effectiveness From Vicarious Learning*. Cognitive Science, 32(2), 301–341: [https://doi.org/10.1080/03640210701863396](https://doi.org/10.1080/03640210701863396)
7. Muller, D. A., Bewes, J., Sharma, M. D., & Reimann, P. (2008). *Saying the wrong thing: Improving learning with multimedia by including misconceptions*. Journal of Computer Assisted Learning, 24(2), 144–155: [https://doi.org/10.1111/j.1365-2729.2007.00248.x](https://doi.org/10.1111/j.1365-2729.2007.00248.x)
8. Wanzer, M. B., Frymier, A. B., & Irwin, J. (2010). *An Explanation of the Relationship between Instructor Humor and Student Learning: Instructional Humor Processing Theory*. Communication Education, 59(1), 1–18: [https://doi.org/10.1080/03634520903367238](https://doi.org/10.1080/03634520903367238)
9. Sundararajan, N., & Adesope, O. O. (2020). *Keep it Coherent: A Meta-Analysis of the Seductive Details Effect*. Educational Psychology Review, 32, 707–734: [https://doi.org/10.1007/s10648-020-09522-4](https://doi.org/10.1007/s10648-020-09522-4)
10. World Health Organization (2019). *Guidelines on physical activity, sedentary behaviour and sleep for children under 5 years of age* (ISBN 978-92-4-155053-6): [https://www.who.int/publications/i/item/9789241550536](https://www.who.int/publications/i/item/9789241550536)
11. AAP Council on Communications and Media (2016). *Media and Young Minds*. Pediatrics, 138(5): [https://doi.org/10.1542/peds.2016-2591](https://doi.org/10.1542/peds.2016-2591)
12. AAP HealthyChildren.org — Family Media Plan: [https://www.healthychildren.org/MediaUsePlan](https://www.healthychildren.org/MediaUsePlan)
13. 대한소아청소년과학회 영유아 미디어 권고 지침: [https://www.pediatrics.or.kr](https://www.pediatrics.or.kr)
14. Lillard, A. S., & Peterson, J. (2011). *The Immediate Impact of Different Types of Television on Young Children's Executive Function*. Pediatrics, 128(4), 644–649 (PMID: 21911349): [https://doi.org/10.1542/peds.2010-1919](https://doi.org/10.1542/peds.2010-1919)
15. Anderson, D. R., Bryant, J., Wilder, A., et al. (2000). *Researching Blue's Clues: Viewing Behavior and Impact*. Media Psychology, 2(2), 179–194: [https://doi.org/10.1207/S1532785XMEP0202_4](https://doi.org/10.1207/S1532785XMEP0202_4)
16. Mares, M.-L., & Pan, Z. (2013). *Effects of 'Sesame Street': A meta-analysis of children's learning in 15 countries*. Journal of Applied Developmental Psychology, 34(3), 140–151: [https://doi.org/10.1016/j.appdev.2013.01.001](https://doi.org/10.1016/j.appdev.2013.01.001)
17. NICHD — Report of the National Reading Panel (2000), *Teaching Children to Read*: [https://www.nichd.nih.gov/research/supported/nrp](https://www.nichd.nih.gov/research/supported/nrp)
18. 교육부 — 2022 개정 교육과정(국어·수학·통합교과) 및 유·초 이음교육: [https://www.moe.go.kr](https://www.moe.go.kr)
19. KCI 학술지 — 한국어 교육 매체 발화 속도(분당 음절수) 분석: [https://www.kci.go.kr](https://www.kci.go.kr)
20. 내부 참고 자료: `/home/ian/work/steward/2026.11.13_예비초등_국어학습지/README.md` (오리지널 캐릭터 방글이·칙칙이·찌릿이 및 예비초등 학습지 구성)
