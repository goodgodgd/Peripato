# Peripato 심화 조사 02: 한국어+영어 혼합 대본의 사후 강제 정렬(Forced Alignment)

> 작성일 / 정보 확인 기준일: **2026-11-28**  
> 대상 환경: Linux 서버(`bear`), NVIDIA RTX 2080 Ti 11GB × 2 (GPU 0에 Murmur STT `faster-whisper large-v3-turbo`, VRAM 2.3GB, 포트 `8701` 상시 가동 중)

---

## 0. 결론: 핵심 판단 및 추천 파이프라인

### 핵심 판단 (4줄 요약)
1. **문장(발화) 단위 TTS 분할 생성 시, 문장 경계에는 강제 정렬이 필요 없다.** 개별 발화 오디오 길이(+의도적 무음 패딩)의 누적합으로 문장 시작·종료 시점을 샘플 단위(오차 0 ms)로 확정할 수 있으며, 강제 정렬은 **문장 내부의 키워드·수식·도표 하이라이트 큐(sub-sentence cue)**에만 한정해 적용하는 것이 정확도·안정성·캐시 재사용성 면에서 유리하다. `[추정/아키텍처 판단]`
2. **정렬 입력 텍스트는 원문이 아니라 "TTS에 실제로 들어간 발음 사전 치환 텍스트(한글 표기)"를 써야 한다.** TTS가 `"SLAM"`, `"PPO"`, `"KL 페널티"`를 `"슬램"`, `"피피오"`, `"케이엘 페널티"`로 발음했다면, 정렬기에도 치환된 한글 텍스트를 입력하고 사전 매핑 테이블(`원문 토큰 ↔ 치환 토큰`)로 큐 타임스탬프를 역매핑해야 영문 알파벳 OOV(사전 외 문자) 탈락과 음향 불일치를 원천 차단할 수 있다. `[사실 기반 추정]`
3. **도구 선택**:
   - **상업적 이용 가능성까지 고려한 실용 1순위**: **WhisperX의 정렬 모듈(`whisperx.align`) 단독 사용** (`kresnik/wav2vec2-large-xlsr-korean`, 모델 Apache 2.0 / 코드 BSD-4-Clause) + 발음 치환 한글 텍스트 입력. Whisper 추론을 생략하고 `wav2vec2` 정렬만 호출할 수 있다. `[사실]`
   - **비영리/개인 연구 한정 최강 다국어·한영 혼합 대안**: **`ctc-forced-aligner` + `MahmoudAshraf/mms-300m-1130-forced-aligner`** (`uroman` 기반 1,130개 언어 지원, 저메모리 CTC). 단, Meta MMS 가중치는 **`CC-BY-NC-4.0`(비상업적 전용)**이므로 상업적 배포 시 사용 불가하다. `[사실]`
   - **추가 설치/VRAM 0의 초경량 Phase 0 대안**: 이미 GPU 0에서 가동 중인 **Murmur(`faster-whisper large-v3-turbo`, 포트 8701)**의 `word_timestamps=True` 응답을 받아 대본과 퍼지 매칭(fuzzy alignment)하는 방식. 단, 진정한 강제 정렬(known transcript alignment)이 아니라 ASR 재인식 기반이므로 전문 용어 오인식 시 보간(fallback)이 필요하다. `[사실]`
4. **제외 권장**: **MFA(Montreal Forced Aligner)**는 Conda/Kaldi 의존성과 한영 혼합 OOV 처리 부담이 크고 CPU 위주여서 자동화 웹 파이프라인에 과중하며, **NVIDIA NeMo Forced Aligner(NFA)**는 NeMo 프레임워크 전체 설치 부담과 공식 한국어 CTC 모델 생태계 제약 대비 이점이 크지 않다. **`stable-ts`**는 `load_faster_whisper()`에서 `.align()` 메서드를 지원하지 않아 기존 `faster-whisper` 엔진과 직접 결합할 수 없다. `[사실 기반 판단]`

### 추천 파이프라인 요약

| 단계 | 구성 | 장점 | 한계 / 주의점 |
| :--- | :--- | :--- | :--- |
| **Phase 0 (단순 버전)** | **문장 단위 TTS 분할 생성** → 문장 경계는 오디오 길이 합산으로 확정 → 문장 내 큐가 있는 문장만 **Murmur(`faster-whisper`, 8701) `word_timestamps=True` + 대본 퍼지 매칭** (실패 시 글자 수 비례 보간) | 추가 모델 로딩·VRAM **0 GB**, 기존 서버 인프라 즉시 재사용, 구현 단순 | 진정한 강제 정렬이 아님(STT 오인식 시 타임스탬프 누락/드리프트 가능), 경계 정밀도 수백 ms 오차 가능 `[추정]` |
| **Phase 1+ (고도화 버전)** | **문장 단위 TTS 분할 생성** → 발음 치환 텍스트(한글) + `원문↔치환` 토큰 맵 생성 → 문장별 **WhisperX `whisperx.align()` 단독 호출** (`kresnik/wav2vec2-large-xlsr-korean`, Apache 2.0) 또는 비상업 환경 시 **`ctc-forced-aligner` (`mms-300m-1130-forced-aligner`)** → 실패 구간 음절 수 비례 보간 | Known transcript 기반 실제 CTC 강제 정렬, 문장별 독립 캐시/재생성, 드리프트 전파 차단, 상업 라이선스 안전(WhisperX 기준) | 정렬 전용 모델 별도 로드 필요(GPU 1 또는 온디맨드 로드), 숫자/기호/영문은 반드시 발음 치환 후 입력해야 함 |

---

## 1. 후보 도구 5종 심층 비교

### 1.1 한눈에 보는 비교표

> **표기 규칙**: `[사실]`은 공식 문서·논문·저장소에서 확인한 내용, `[추정]`은 모델 구조·파라미터 규모·동작 원리에 기반한 합리적 추정, **"확인 못함"**은 2026-11-28 웹 검색 기준으로 신뢰할 수 있는 출처에서 수치를 찾지 못한 항목을 의미한다.

| 항목 | WhisperX (`align` 단독) | `ctc-forced-aligner` (MMS-300M) | NVIDIA NeMo Forced Aligner (NFA) | Montreal Forced Aligner (MFA) | `faster-whisper` (`word_timestamps`) / `stable-ts` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **정렬 방식** | CTC (`wav2vec2`) 기반 강제 정렬 `[사실]` | CTC (`wav2vec2`/MMS/HuBERT) + $O(L)$ 메모리 최적화 `[사실]` | CTC Viterbi 디코딩 기반 강제 정렬 `[사실]` | Kaldi GMM-HMM 기반 강제 정렬 `[사실]` | `faster-whisper`: ASR + Cross-Attention DTW `[사실]`<br>`stable-ts`: Cross-Attention DTW + VAD 보정 `[사실]` |
| **Known Transcript 강제 정렬 지원** | **지원** (`whisperx.align()`에 커스텀 `segments` 직접 전달 가능) `[사실]` | **지원** (핵심 목적) `[사실]` | **지원** (`align.py` 매니페스트 입력) `[사실]` | **지원** (`.lab`/`.txt` + `.wav` 입력) `[사실]` | `faster-whisper`: **미지원** (내부 `find_alignment`는 자가 인식 토큰용) `[사실]`<br>`stable-ts`: PyTorch Whisper(`load_model`)만 `.align()` 지원, **`load_faster_whisper`는 미지원** `[사실]` |
| **한국어 모델 현황** | 기본값: `kresnik/wav2vec2-large-xlsr-korean` `[사실]` | 기본값: `MahmoudAshraf/mms-300m-1130-forced-aligner` (1,130개 언어, 한국어 포함) `[사실]` | NGC: RIVA Conformer-CTC KR, 다국어 Parakeet-CTC 등 / HF 커뮤니티: `SungBeom/stt_kr_conformer_ctc_medium` 등 `[사실]` | 공식 `korean_mfa` 음향모델·사전·G2P(Pynini) 제공 (v2.x/v3.x) `[사실]` | Whisper 다국어 모델 (`large-v3-turbo` 등) 한국어 기본 지원 `[사실]` |
| **정확도 (공식/논문 확인 수치)** | 영어(SWB/AMI): 기존 Whisper/wav2vec2 대비 단어 경계 정밀도 우수 (문서상 ±50 ms 수준 언급), **한국어 ms 오차: 확인 못함** `[사실]` | MMS-300M 파생 벤치마크: 50 ms 이내 ~86%, 100 ms 이내 ~97.5% 보고 `[사실]`, **한국어 단독 ms 오차: 확인 못함** | 비교 연구에서 한국어 CTC 정렬기(NFA 포함) 중앙값 오차 **10~20 ms** 수준 보고(장문 드리프트 주의) `[사실]` | 영어(Buckeye): 단어 경계 평균 절대 오차 **~24 ms**, 음소 **15~25 ms**, 50 ms 이내 ~90% (프레임 시프트 10 ms) `[사실]`, **한국어 ms 오차: 확인 못함** | 공식 ms 벤치마크: **확인 못함** (전용 CTC 정렬기 대비 경계 드리프트 발생 가능 보고) `[사실]` |
| **한영 혼합 / 영어 약어 처리** | `kresnik` 모델 사전에 없는 영문 알파벳·숫자 입력 시 탈락/경고 발생 → **한글 발음 치환 필수** `[사실]` | `uroman`이 한글·영문을 모두 라틴 문자로 통일하여 문자 탈락 없음 `[사실]`. 단, 실제 발음과 철자가 다른 약어는 치환 권장 `[추정]` | 단일 한국어 모델은 영문 처리 제한적, 다국어 Parakeet 등은 지원 가능 `[추정]` (한국어 혼합 벤치마크 **확인 못함**) | `korean_mfa`는 한국어 음소 집합 전용 → 영문 원문은 OOV 발생/실패 → **한글 음차 또는 커스텀 사전 필수** `[사실]` | Whisper 자체가 한영 코드스위칭 인식에 강함 `[사실]`. 단, 약어("PPO"↔"피피오") 표기 불일치 시 매칭 로직 필요 `[추정]` |
| **GPU / VRAM (RTX 2080 Ti 11GB 기준)** | 전체 파이프라인 권장 6~12GB `[사실]`. **`align` 단독(`wav2vec2-large`, ~300M) 실측 VRAM: 확인 못함** (FP16 기준 ~1~2GB 수준 `[추정]`) | TorchAudio 대비 저메모리 최적화 `[사실]`. **RTX 2080 Ti 실측 VRAM/속도: 확인 못함** (300M 모델 FP16 기준 ~1~2GB 수준 `[추정]`) | 모델 크기에 따라 상이 (Conformer-CTC ~120M ~ Parakeet 1.1B) `[사실]`. **RTX 2080 Ti 실측 VRAM/속도: 확인 못함** | **CPU(Kaldi 멀티스레드) 중심** (`--num_jobs`로 CPU 코어 활용, GPU 가속 제한적) `[사실]`. **실측 속도: 확인 못함** | Murmur 실측: `faster-whisper large-v3-turbo` **VRAM 2.3GB** (프로젝트 맥락). `stable-ts`(PyTorch Whisper)는 CTranslate2 대비 VRAM 더 소모 `[사실]` |
| **라이선스 (코드 / 모델)** | 코드: **BSD-4-Clause** `[사실]`<br>모델(`kresnik`): **Apache 2.0** `[사실]` | 코드: **BSD-2-Clause** `[사실]`<br>기본 모델(MMS): **CC-BY-NC-4.0 (상업 불가)** `[사실]` | 코드(NeMo): **Apache 2.0** `[사실]`<br>NGC 모델: 주로 CC-BY-4.0 등(체크포인트별 확인 필요, AI Hub 파인튜닝은 데이터셋 약관 종속) `[사실]` | 코드: **MIT** `[사실]`<br>`mfa-models`: **CC-BY-4.0** `[사실]` | `faster-whisper`: **MIT** `[사실]`<br>`stable-ts`: **MIT** `[사실]`<br>Whisper 모델: **MIT** `[사실]` |
| **설치/유지보수 난이도** | 중 (PyTorch/CUDA 버전 호환 주의) `[추정]` | **낮음** (경량 Python 패키지, ONNX 파생 옵션 존재) `[사실]` | **높음** (대형 NeMo 프레임워크 의존성) `[추정]` | **높음** (Conda 환경 + Kaldi + 사전/G2P 관리) `[사실]` | `faster-whisper`: **매우 낮음** (이미 서버에 설치·가동 중) `[사실]`<br>`stable-ts`: 낮음~중 (`pip install`) `[추정]` |

---

### 1.2 후보 도구별 상세 분석

#### ① WhisperX (`m-bain/whisperX`)
- **동작 원리 및 한국어 지원 `[사실]`**:
  - `whisperx/alignment.py`의 `DEFAULT_ALIGN_MODELS_HF`에 한국어(`"ko"`) 기본 정렬 모델로 `kresnik/wav2vec2-large-xlsr-korean`이 지정되어 있다.
    - 출처: [m-bain/whisperX GitHub](https://github.com/m-bain/whisperX) (확인일: 2026-11-28), [kresnik/wav2vec2-large-xlsr-korean Hugging Face](https://huggingface.co/kresnik/wav2vec2-large-xlsr-korean) (확인일: 2026-11-28).
  - 이미 대본을 알고 있는 경우 Whisper ASR 단계를 생략하고, 대본을 `segments` 딕셔너리 리스트로 구성해 `whisperx.align(segments, model_a, metadata, audio, device)`만 단독 호출할 수 있다.
    - 출처: [m-bain/whisperX GitHub](https://github.com/m-bain/whisperX) (확인일: 2026-11-28).
- **정확도 및 벤치마크 `[사실]`**:
  - 원 논문(Bain et al., Interspeech 2023)은 Switchboard(SWB)와 AMI 영어 장문 코퍼스에서 VAD + 강제 음소 정렬을 통해 기존 Whisper 및 기본 `wav2vec2` 대비 단어 경계 정밀도/재현율을 크게 향상시키고, 배치 추론으로 최대 12×~70× 실시간 속도를 달성함을 보고했다.
    - 출처: [WhisperX: Time-Accurate Speech Transcription of Long-Form Audio (arXiv:2303.00747)](https://arxiv.org/abs/2303.00747) (확인일: 2026-11-28).
  - **한국어 데이터셋에서의 정확한 ms 단위 오차 벤치마크: 확인 못함.**
- **한영 혼합 / 숫자 처리의 핵심 제약 `[사실]`**:
  - `kresnik/wav2vec2-large-xlsr-korean`은 한국어 음성 코퍼스 기반으로 학습되어 아라비아 숫자나 영문 알파벳이 모델 사전(`model_align["dictionary"]`)에 없을 경우 `"no characters in this segment found in model dictionary"` 경고와 함께 정렬을 건너뛰거나 원본 구간 타임스탬프로 폴백한다. 따라서 숫자와 영문은 반드시 한글 발음 형태로 전처리해야 한다.
    - 출처: [m-bain/whisperX GitHub Issues](https://github.com/m-bain/whisperX) (확인일: 2026-11-28).
- **라이선스 `[사실]`**:
  - WhisperX 코드: **BSD-4-Clause**, `kresnik/wav2vec2-large-xlsr-korean` 모델: **Apache 2.0**. (화자 분리용 Pyannote를 쓰지 않는 한 상업적 제약이 없다.)
    - 출처: [m-bain/whisperX GitHub](https://github.com/m-bain/whisperX), [kresnik/wav2vec2-large-xlsr-korean](https://huggingface.co/kresnik/wav2vec2-large-xlsr-korean) (확인일: 2026-11-28).

#### ② `ctc-forced-aligner` (`MahmoudAshraf97/ctc-forced-aligner`)
- **동작 원리 및 한국어·한영 혼합 지원 `[사실]`**:
  - Meta의 MMS-300M을 Hugging Face 포맷으로 변환한 `MahmoudAshraf/mms-300m-1130-forced-aligner`를 기본 백본으로 사용하며, `uroman`(Universal Romanizer)으로 한글·영문 등 다양한 문자를 공통 라틴 문자 공간으로 전처리(`preprocess_text(..., romanize=True)`)한 뒤 CTC 강제 정렬을 수행한다.
  - Pratap et al. (2023)이 제안한 GPU 최적화 CTC 정렬 알고리즘을 통해 장문 오디오(최대 43분 등) 정렬 시 메모리 복잡도를 $O(T \times L)$에서 $O(L)$로 줄였으며, TorchAudio 기본 정렬 API보다 적은 VRAM을 사용한다.
    - 출처: [MahmoudAshraf97/ctc-forced-aligner GitHub](https://github.com/MahmoudAshraf97/ctc-forced-aligner) (확인일: 2026-11-28), [MahmoudAshraf/mms-300m-1130-forced-aligner Hugging Face](https://huggingface.co/MahmoudAshraf/mms-300m-1130-forced-aligner) (확인일: 2026-11-28), [Pratap et al. 2023, Scaling Speech Technology to 1,000+ Languages (arXiv:2305.13516)](https://arxiv.org/abs/2305.13516) (확인일: 2026-11-28).
- **정확도 `[사실]`**:
  - `mms-300m-1130-forced-aligner` 파생 모델 벤치마크에서 50 ms 허용 오차 내 약 86%, 100 ms 허용 오차 내 약 97.5%의 경계 정확도가 보고되었다.
    - 출처: [Hugging Face MMS Forced Aligner 모델 카드/벤치마크](https://huggingface.co/MahmoudAshraf/mms-300m-1130-forced-aligner) (확인일: 2026-11-28).
  - **한국어 단독 및 한영 혼합 코퍼스에서의 정확한 ms 오차: 확인 못함.**
- **치명적 라이선스 주의점 `[사실]`**:
  - `ctc-forced-aligner` 패키지 코드는 **BSD-2-Clause**이지만, 기본 모델인 Meta MMS 가중치(`mms-300m-1130-forced-aligner`)는 **`CC-BY-NC-4.0`(비상업적 전용)**이다. 상업적 용도로 사용하려면 MIT/Apache 2.0 라이선스의 다른 CTC 모델(예: `kresnik/wav2vec2-large-xlsr-korean` 등)로 교체해야 한다.
    - 출처: [MahmoudAshraf97/ctc-forced-aligner GitHub](https://github.com/MahmoudAshraf97/ctc-forced-aligner), [arXiv:2305.13516](https://arxiv.org/abs/2305.13516) (확인일: 2026-11-28).
- **RTX 2080 Ti VRAM/속도 실측치**: **확인 못함.** (300M 파라미터 모델이므로 FP16 추론 시 1~2GB 내외 VRAM으로 충분히 동작할 것으로 `[추정]`.)

#### ③ NVIDIA NeMo Forced Aligner (NFA)
- **동작 원리 및 한국어 모델 현황 `[사실]`**:
  - NVIDIA NeMo 툴킷 내 `tools/nemo_forced_aligner/align.py`로 제공되며, CTC 기반 ASR 모델의 로그 확률에 Viterbi 디코딩을 적용해 토큰·단어·세그먼트 타임스탬프를 생성한다.
  - 한국어 모델로는 NGC의 RIVA Conformer-CTC Korean(~120M 파라미터)이나 한국어를 포함한 다국어 Parakeet-CTC 모델, 또는 Hugging Face 커뮤니티에서 KsponSpeech 등으로 파인튜닝한 `SungBeom/stt_kr_conformer_ctc_medium`, `cwwojin/stt_kr_conformer_ctc_medium` 등을 `model_path`로 지정해 사용할 수 있다.
    - 출처: [NVIDIA NeMo Forced Aligner 공식 문서](https://docs.nvidia.com/nemo-framework/user-guide/latest/speech-ai/tools/nemo_forced_aligner.html) (확인일: 2026-11-28), [NVIDIA/NeMo GitHub](https://github.com/NVIDIA/NeMo/tree/main/tools/nemo_forced_aligner) (확인일: 2026-11-28), [SungBeom/stt_kr_conformer_ctc_medium Hugging Face](https://huggingface.co/SungBeom/stt_kr_conformer_ctc_medium) (확인일: 2026-11-28).
- **정확도 `[사실]`**:
  - 한국어 음성 정렬 비교 연구에서 NFA 등 전통적 CTC 기반 강제 정렬기는 통상 **10~20 ms** 수준의 중앙값 경계 오차를 보이나, 장문 오디오나 발화 변이가 큰 경우 CTC 스파이크 특성에 따른 시간 지연(lag)이나 누적 드리프트가 발생할 수 있음이 보고되었다.
    - 출처: 한국어/다국어 강제 정렬 비교 논문(arXiv 검색 결과, 확인일: 2026-11-28).
- **라이선스 및 유지보수 `[사실]`**:
  - NeMo 툴킷 코드는 **Apache 2.0**, NGC 공식 체크포인트는 주로 **CC-BY-4.0** 등이다. 단, AI Hub(KsponSpeech) 데이터셋으로 파인튜닝된 커뮤니티 한국어 모델을 사용할 경우 원 데이터셋의 이용 약관(국내 연구/개발 제한 등)을 별도로 확인해야 한다.
  - 또한 단순 강제 정렬만을 위해 무거운 NeMo 프레임워크 전체를 설치·유지보수하는 것은 오버엔지니어링 소지가 크다. `[추정]`
- **RTX 2080 Ti VRAM/속도 실측치**: **확인 못함.**

#### ④ Montreal Forced Aligner (MFA)
- **동작 원리 및 한국어 모델 현황 `[사실]`**:
  - Kaldi 기반 GMM-HMM 강제 정렬기이며, MFCC 특징 추출 시 기본 **25 ms 윈도우 / 10 ms 프레임 시프트**를 사용한다.
  - 공식 `mfa-models`에서 `korean_mfa` 음향 모델(Zeroth Korean, Seoul Corpus, GlobalPhone Korean, Pansori TEDxKR 등 학습), 발음 사전(`korean_mfa`), Pynini 기반 G2P 모델을 제공한다.
    - 출처: [MontrealCorpusTools/Montreal-Forced-Aligner GitHub](https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner) (확인일: 2026-11-28), [MFA 공식 문서](https://montreal-forced-aligner.readthedocs.io/) (확인일: 2026-11-28), [MFA Models 문서](https://mfa-models.readthedocs.io/) (확인일: 2026-11-28).
- **정확도 `[사실]`**:
  - McAuliffe et al. (Interspeech 2017) 논문 기준, 영어 대화체 코퍼스(Buckeye)에서 단어 경계 평균 절대 오차 **~24 ms**(인간 전사자 간 차이 ~26 ms와 유사, 50 ms 이내 약 90%), 음소 경계 평균/중앙값 오차 **15~25 ms**를 기록했다.
    - 출처: McAuliffe et al. (Interspeech 2017), *Montreal Forced Aligner: Trainable Text-Speech Alignment Using Kaldi* (ISCA Archive, 확인일: 2026-11-28).
  - **한국어 `korean_mfa`에서의 공식 ms 단위 오차 수치: 확인 못함.** (공식 문서상 깨끗한 낭독체에서 높은 성능을 보이며, TTS 음성도 낭독체와 유사해 음향 조건 자체는 유리할 것으로 `[추정]`.)
- **한영 혼합 및 운영상의 제약 `[사실]`**:
  - `korean_mfa` 사전과 음향 모델은 한국어 음소 집합 전용이므로 영어 원문 단어가 들어가면 OOV로 처리되어 정렬 실패하거나 `spn`(잡음/무음)으로 묶인다. 영어를 한글로 음차하거나 커스텀 다국어 사전을 구축해야 한다.
  - Kaldi 백엔드는 기본적으로 **CPU 멀티스레드(`--num_jobs`) 중심**이며, Conda 환경 기반 설치 및 파일시스템 디렉터리 구조(`.wav` + `.lab`)를 요구해 API 서비스나 실시간 파이프라인에 내장하기 번거롭다.
- **라이선스 `[사실]`**:
  - MFA 소프트웨어: **MIT**, 공식 `mfa-models`: **CC-BY-4.0**.
    - 출처: [Montreal-Forced-Aligner GitHub](https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner), [MFA Models 문서](https://mfa-models.readthedocs.io/) (확인일: 2026-11-28).

#### ⑤ `faster-whisper` (`word_timestamps=True`) 및 `stable-ts`
- **`faster-whisper` 자체 `word_timestamps=True` `[사실]`**:
  - `SYSTRAN/faster-whisper`(CTranslate2 기반, **MIT 라이선스**)는 `transcribe(..., word_timestamps=True)` 호출 시 내부 `find_alignment` 메서드로 Cross-Attention 행렬에 DTW를 적용해 단어별 `start`/`end` 타임스탬프를 반환한다.
  - **핵심 한계**: 외부에서 주입한 *알려진 대본(known transcript)*을 강제 정렬하는 공개 API가 없다. 즉, TTS 오디오를 다시 STT로 인식시켜야 하므로 전문 용어나 약어가 오인식되면 타임스탬프 매칭이 깨질 수 있다.
  - **Peripato 서버 이점**: 이미 `bear` 서버 GPU 0에 Murmur STT(`faster-whisper large-v3-turbo`, VRAM 2.3GB, 포트 `8701`)가 떠 있으므로, 추가 VRAM이나 설치 없이 HTTP 호출만으로 단어 타임스탬프를 얻을 수 있다(단, Murmur 엔드포인트가 OpenAI 호환 `timestamp_granularities=["word"]` 파라미터를 전달하도록 되어 있는지 확인 필요).
    - 출처: [SYSTRAN/faster-whisper GitHub](https://github.com/SYSTRAN/faster-whisper) (확인일: 2026-11-28).
- **`stable-ts` (`jianfch/stable-ts`) `[사실]`**:
  - **MIT 라이선스**. PyTorch 원본 OpenAI Whisper 모델(`stable_whisper.load_model(...)`)에 대해서는 알려진 대본을 강제 정렬하는 `model.align(audio, known_text, language='ko')`을 지원하며, Silero VAD 등으로 무음 구간 침범을 억제해 경계를 안정화한다.
  - **결정적 제약**: `stable_whisper.load_faster_whisper(...)`로 로드한 `faster-whisper` 백엔드에서는 `.align()` 메서드를 **지원하지 않는다**(`AttributeError` 발생). 따라서 `stable-ts`의 강제 정렬을 쓰려면 CTranslate2/Murmur를 재활용하지 못하고 PyTorch Whisper 모델을 별도로 올려야 하므로 VRAM 효율이 떨어진다.
    - 출처: [jianfch/stable-ts GitHub](https://github.com/jianfch/stable-ts) (확인일: 2026-11-28).
- **정확도 벤치마크 (한국어 ms 오차)**: **확인 못함.** (전용 CTC 정렬기 대비 Whisper Cross-Attention 기반 타임스탬프는 수십~수백 ms 드리프트가 발생할 수 있음이 커뮤니티/문서에서 반복 보고됨 `[사실]`.)

---

## 2. 한국어+영어 혼합 및 영어 약어 처리 전략: 원문 vs 발음 사전 치환 텍스트

Peripato 대본의 대표 예시:
- 원문(화면 표시용): `"정책 경사(Policy Gradient)에서 PPO는 KL 페널티를 사용해 SLAM 환경의 안정성을 높입니다."`
- TTS 입력(발음 사전 치환): `"정책 경사 폴리시 그레이디언트에서 피피오는 케이엘 페널티를 사용해 슬램 환경의 안정성을 높입니다."`

### 왜 "발음 사전 치환 텍스트(한글)"를 정렬 입력으로 써야 하는가?

1. **음향 일치성 (Acoustic Match)**: 강제 정렬기는 오디오 파형의 실제 음소/자모 발음과 입력 텍스트의 문자 시퀀스를 맞춘다. TTS가 `"PPO"`를 `"피피오"`로, `"SLAM"`을 `"슬램"`으로 발음했다면, 오디오에 실제로 존재하는 소리는 한국어 음절 시퀀스(`/pʰi pʰi o/`, `/sɨl lɛm/`)이다. `[사실 기반 추론]`
2. **한국어 전용 모델의 OOV 회피**: `WhisperX`(`kresnik/wav2vec2-large-xlsr-korean`)와 `MFA`(`korean_mfa`)는 모델 사전에 영문 알파벳이나 숫자가 없거나 한국어 음소 체계와 충돌해 정렬이 실패/탈락한다. `[사실]` 발음 사전 치환 텍스트를 넣으면 100% 한글 음절로 구성되므로 OOV 탈락이 사라진다.
3. **다국어 모델(`MMS` + `uroman`)에서도 유리**: `uroman`은 `"PPO"`를 그대로 `"ppo"`로 두지만, `"피피오"`는 `"pipio"`로 로마자화한다. 실제 음성이 `"피피오"`라면 `"pipio"`가 음향 프레임과 훨씬 정확하게 정렬된다. `[추정]`
4. **괄호·기호·수식 처리**: 원문의 `(` `)` 같은 문장부호나 수식 기호(`∇`, `θ`, `KL`)는 발화되지 않거나 치환되어 읽히므로, 발화 텍스트 기준으로 정렬해야 무음/비발화 토큰에 의한 타임스탬프 왜곡을 막을 수 있다. `[사실 기반 추론]`

### 권장 토큰 역매핑 구조 (Token Alignment Map) `[설계 제안]`
발음 사전 치환 단계에서 단순 문자열 치환만 하지 말고, **원문 토큰(또는 큐 ID)과 치환된 한글 단어 범위의 매핑 테이블**을 함께 생성한다.

```text
원문 큐 마커:   [cue:ppo]PPO[/cue]  →  치환 단어 인덱스: [5] ("피피오는")
원문 큐 마커:   [cue:kl]KL 페널티[/cue] → 치환 단어 인덱스: [6, 7] ("케이엘", "페널티를")
```

정렬기가 치환 텍스트의 단어별 `(start, end)`를 반환하면, 매핑 테이블을 통해 원문 큐 ID의 시작/종료 시점을 즉시 계산해 `window.scene.seek(t)` 이벤트 타임라인으로 내보낸다.

---

## 3. 핵심 아키텍처 질문 검토: 문장 단위 TTS 분할 생성 시 강제 정렬의 실제 필요 범위

Peripato에서 TTS를 **문장(또는 발화) 단위로 나눠 생성한 뒤 이어 붙이는 구조**를 채택할 경우, 타임스탬프의 출처를 두 계층으로 분리할 수 있다.

### 계층 분리 분석
1. **문장(발화) 경계 타임스탬프 → 강제 정렬 불필요 (오차 0 ms)**
   - 각 문장 $i$의 오디오 파일 `utt_i.wav`의 정확한 재생 길이 $d_i$와 문장 사이 삽입 무음 $p_i$를 알고 있으므로, 문장 $i$의 전체 타임라인 내 시작 시각은 $T_i = \sum_{k=0}^{i-1} (d_k + p_k)$로 확정된다.
   - 주의: TTS 모델이 오디오 앞뒤에 미세한 무음(leading/trailing silence)을 붙이는 경우가 있으므로, 이어 붙이기 전에 에너지/VAD 기반 앞뒤 무음 트리밍(trimming)을 표준화하면 문장 전환 타이밍이 더 깔끔해진다. `[추정]`
2. **문장 내부 키워드·수식·도표 하이라이트 큐 → 강제 정렬 필요**
   - 한 문장이 5~10초 길이이고, 그 중간에 `"KL 페널티"`를 말할 때 수식 특정 항을 강조해야 한다면 문장 경계만으로는 시점을 알 수 없다. **바로 이 sub-sentence cue가 존재하는 문장**에 대해서만 강제 정렬이 필요하다.

### 문장별 개별 정렬 vs 전체 합본 오디오 일괄 정렬 비교

| 비교 기준 | 문장별 개별 정렬 (권장) | 전체 합본 오디오 일괄 정렬 |
| :--- | :--- | :--- |
| **오류/드리프트 전파** | 한 문장에서 정렬이 어긋나도 해당 문장 내부에만 국한됨. 문장 경계는 누적 길이 합산으로 항상 정확함 `[추정]` | 장문(10~30분)에서 한 구간이 어긋나면 뒤쪽 전체로 드리프트가 전파될 위험 존재(CTC/Whisper 계열 공통 주의점) `[사실]` |
| **필요 범위 최소화** | 내부 큐가 있는 문장만 선택적으로 정렬 가능 → 연산량 절감 `[추정]` | 큐가 없는 구간까지 전체 오디오를 모두 정렬해야 함 |
| **편집·재생성 캐시** | 대본 1문장 수정 시 해당 문장의 TTS + 정렬만 재실행(오프셋만 재합산) `[추정]` | 1문장만 고쳐도 전체 오디오 합본을 다시 정렬해야 함 |
| **메모리(VRAM) 피크** | 짧은 클립(3~15초) 단위 처리라 VRAM 피크가 극히 낮음 `[추정]` | 장문 처리 시 메모리 최적화(`O(L)` 알고리즘 등)나 VAD 청킹이 필수 `[사실]` |
| **단점 / 주의점** | 모델은 1회만 로드하고 문장 리스트를 순회(또는 배치)해야 오버헤드가 없음 (CLI를 문장마다 프로세스 재실행하면 느림) | 문장 경계와 실제 합본 오디오의 미세 오차가 발생할 수 있음 |

**결론**: **문장별 개별 정렬(단, 정렬 모델은 워커 프로세스에 1회 상주 로드 후 문장별 추론)**이 Peripato의 반복 편집·장면 동기화 워크플로우에 압도적으로 적합하다.

---

## 4. Peripato 추천 파이프라인 (단계별 로드맵)

### 4.1 Phase 0: 초경량 단순 버전 (추가 모델·VRAM 0 GB)
목표: 파이프라인 E2E(대본 → TTS → 타임라인 JSON → `window.scene.seek(t)`)를 가장 빠르게 검증.

1. **문장 분할 및 발음 사전 치환**: 원문 대본을 문장 단위로 나누고, 발음 사전으로 치환된 TTS 입력 텍스트와 `원문 큐 ↔ 치환 단어` 매핑을 생성.
2. **문장별 TTS 생성 + 무음 트리밍**: 각 문장 WAV 생성 후 길이를 측정해 문장 경계 오프셋 $T_i$ 확정.
3. **문장 내 큐 타임스탬프 추출 (선택적)**:
   - 내부 큐가 없는 문장: 정렬 생략.
   - 내부 큐가 있는 문장: 기존 **Murmur(`faster-whisper large-v3-turbo`, GPU 0, 포트 8701)**에 해당 문장 WAV를 보내 `word_timestamps=True` 결과를 수신 → 인식된 단어 열과 치환 텍스트(또는 원문)를 편집 거리(Levenshtein/SequenceMatcher)로 퍼지 매칭해 큐 시점 산출.
   - 매칭 실패 시 안전장치(Fallback): 문장 내 음절 수 비율로 선형 보간 (`t = T_i + d_i * (char_idx / total_chars)`).

### 4.2 Phase 1+: 고도화 버전 (전용 CTC 강제 정렬기 도입)
목표: STT 오인식 의존성 제거, 수십 ms 수준의 안정적인 문장 내 하이라이트 동기화.

1. **정렬 엔진 선택**:
   - **기본 추천 (상업적 이용 안전)**: **WhisperX의 `whisperx.align()` 단독 모듈** + `kresnik/wav2vec2-large-xlsr-korean` (Apache 2.0). Whisper ASR 모델은 로드하지 않고 `wav2vec2` 정렬 모델만 로드한다.
   - **비영리/개인 프로젝트 한정 대안**: **`ctc-forced-aligner` + `MahmoudAshraf/mms-300m-1130-forced-aligner`** (`uroman` 기반, 단 `CC-BY-NC-4.0` 라이선스 제한 인지).
2. **GPU 배치 (`bear` 서버 RTX 2080 Ti 11GB × 2)**:
   - GPU 0: Murmur STT (2.3GB 상시)
   - GPU 1: TTS 모델 + 정렬 모델(`wav2vec2-large` FP16, 약 1~2GB `[추정]`) 배치, 또는 TTS 완료 후 정렬 모델 온디맨드 로드.
3. **정렬 및 검증 흐름**:
   - 문장별 치환 한글 텍스트를 `whisperx.align()`에 입력 → 단어별 로컬 타임스탬프 `(local_start, local_end)` 획득.
   - 문장 오프셋 $T_i$를 더해 전역 타임스탬프로 변환하고, `원문 큐 ↔ 치환 단어` 매핑으로 최종 `cues.json` 생성.
   - 정렬 신뢰도(score)가 임계치 미만이거나 정렬 누락 단어 발생 시에만 음절 수 비례 보간(Fallback) 적용 및 경고 로그 기록.

---

## 5. 참고 출처 목록 (확인일: 2026-11-28)

1. **WhisperX GitHub 저장소**: https://github.com/m-bain/whisperX
2. **WhisperX 논문 (Bain et al., Interspeech 2023)**: https://arxiv.org/abs/2303.00747
3. **한국어 Wav2Vec2 정렬 모델 (`kresnik/wav2vec2-large-xlsr-korean`)**: https://huggingface.co/kresnik/wav2vec2-large-xlsr-korean
4. **`ctc-forced-aligner` GitHub 저장소**: https://github.com/MahmoudAshraf97/ctc-forced-aligner
5. **MMS-300M 강제 정렬 모델 카드 (`MahmoudAshraf/mms-300m-1130-forced-aligner`)**: https://huggingface.co/MahmoudAshraf/mms-300m-1130-forced-aligner
6. **Meta MMS 논문 (Pratap et al., 2023)**: https://arxiv.org/abs/2305.13516
7. **NVIDIA NeMo Forced Aligner 공식 문서**: https://docs.nvidia.com/nemo-framework/user-guide/latest/speech-ai/tools/nemo_forced_aligner.html
8. **NVIDIA NeMo GitHub (NFA 도구)**: https://github.com/NVIDIA/NeMo/tree/main/tools/nemo_forced_aligner
9. **NeMo 한국어 Conformer-CTC 커뮤니티 모델 (`SungBeom/stt_kr_conformer_ctc_medium`)**: https://huggingface.co/SungBeom/stt_kr_conformer_ctc_medium
10. **Montreal Forced Aligner GitHub 저장소**: https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner
11. **MFA 공식 문서 및 사전학습 모델 문서**: https://montreal-forced-aligner.readthedocs.io/ , https://mfa-models.readthedocs.io/
12. **`SYSTRAN/faster-whisper` GitHub 저장소**: https://github.com/SYSTRAN/faster-whisper
13. **`jianfch/stable-ts` GitHub 저장소**: https://github.com/jianfch/stable-ts
