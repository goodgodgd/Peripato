# Peripato 심화 조사 1: 2인 대화형 장편 한국어 로컬 TTS

- **작성일 / 최종 확인 날짜**: 2026-11-28
- **대상 환경**: `bear` 서버 (RTX 2080 Ti 11GB × 2, 추후 RTX 3090 24GB 이전 가능), 같은 tailnet 내 연구실·학생 비상업적 내부 공유
- **핵심 요구사항**: 비동기 장편 강의(10~20분, 장면당 30~90초), 화자 2명(주 강의자 + 맞장구·유머·감초 학생/사회자), 만 4·6세 아이용 밝은 목소리

---

## 0. 결론 (최종 추천 및 핵심 판단)

### 최종 추천 (2-Track 전략)

1. **1순위 (주력 제작 엔진): Fish Audio S2 Pro (`ggml-org/s2-pro-GGUF` Q8_0, `llama.cpp`)**
   - **[확인한 사실]** `bear` 서버 GPU 1(RTX 2080 Ti 11GB)에서 VRAM 7.6GB, 1초 음성 생성에 약 0.8초(RTF ≈ 0.8)로 이미 구동 검증되어 포트 `8716`으로 올라가 있음 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).
   - **[확인한 사실]** 단일 모델에서 한국어 포함 80개 이상 언어, `<|speaker:0|>`, `<|speaker:1|>` 다화자 태그, `[laughing]`·`[giggles]`·`[excited]`·`[whisper]`·`[웃음]` 등 15,000개 이상의 자유 형식 인라인 감정/비언어 태그, 5~30초 참조 음성 기반 제로샷 보이스 클로닝을 모두 지원함 (출처: https://fish.audio , https://huggingface.co/ggml-org/s2-pro-GGUF , 확인일: 2026-11-28).
   - **[확인한 사실]** 라이선스는 Fish Audio Research License로 비상업·연구용 무료 사용이 가능하며 상업적 이용은 제한됨 (출처: https://huggingface.co/fishaudio/s2-pro , https://huggingface.co/ggml-org/s2-pro-GGUF , 확인일: 2026-11-28).
   - **[추정]** Peripato는 실시간 대화가 아닌 비동기 장편(장면당 30~90초) 생성이므로 RTF ~0.8(15분 강의 기준 약 12분 렌더링)은 실용적으로 충분함. 또한 참조 음성을 3종(주 강의자 / 감초 학생 / 아이용 밝은 화자)으로 고정하면 장면별 생성 시 화자 일관성과 아이용 톤 요구를 동시에 만족할 가능성이 가장 높음. 단, 현재 Murmur가 쓰는 KSS 참조 음성(CC BY-NC-SA 4.0) 외에 2인 대화 및 아이용에 맞는 비상업적/동의된 한국어 참조 음성 2~3종을 별도 확보해야 함.

2. **2순위 (고속 초안·대조군·폴백 엔진): Supertonic 3 (`Supertone/supertonic-3`, CPU ONNX)**
   - **[확인한 사실]** `bear` 서버 CPU(RAM 0.6GB, 포트 `8713`)에서 GPU 점유 없이 운영 중이며, 99M 파라미터 ONNX 기반으로 한국어 포함 31개 언어, 내장 10화자(`F1~F5`, `M1~M5`), `<laugh>`·`<breath>`·`<sigh>`·`<surprise>` 등 10개 인라인 표현 태그를 지원함 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, https://huggingface.co/Supertone/supertonic-3 , https://github.com/supertone-inc/supertonic , 확인일: 2026-11-28).
   - **[확인한 사실]** Murmur가 이미 구축한 숫자·단위·연구실 영어 용어 약 100개 한글 전처리 스크립트를 그대로 재활용할 수 있음. 라이선스는 가중치 OpenRAIL-M(AI 생성 고지 및 사칭 금지 의무), 코드 MIT이며 원 프로젝트는 보관(archived) 상태임 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, https://github.com/supertone-inc/supertonic , 확인일: 2026-11-28).
   - **[추정]** 제로샷 보이스 클로닝이 없어 아이용 밝은 목소리 확보와 감정 표현 폭에 한계가 있으나, 대본 검수용 초고속 프리뷰 생성 및 Phase 0 블라인드 비교의 기준선(Baseline)으로 활용 가치가 높음.

### 핵심 판단 요약

- **[확인한 사실]** 다화자 대화 특화 모델 중 **Dia / Dia2(Nari Labs)**는 영어 전용(한국어 미지원)이고, **VibeVoice(Microsoft)**는 1.5B 모델이 영어 중심·일부 공식 코드 제한 이력이 있으며 0.5B 실시간 모델의 한국어만 실험적(Experimental) 단계임 (출처: https://github.com/nari-labs/dia , https://github.com/microsoft/VibeVoice , 확인일: 2026-11-28).
- **[확인한 사실]** 한국어를 지원하는 최신 대화형 대형 모델인 **MOSS-TTSD v1.0(8B, 최소 ~18GB+ VRAM 권장)**과 **Higgs Audio v3(4B, BF16 ~16GB VRAM)**, **ZONOS3-Mini(네이티브 PyTorch ~25GB VRAM)**는 RTX 2080 Ti 11GB(Turing, `bfloat16` 하드웨어 미지원)에서 원본(BF16/FP16) 구동이 어렵거나 양자화 포트가 필요함 (출처: https://huggingface.co/OpenMOSS-Team/MOSS-TTSD-v1.0 , https://huggingface.co/bosonai/higgs-audio-v3-tts-4b , https://huggingface.co/Zyphra/ZONOS3-Mini , 확인일: 2026-11-28).
- **[추정]** **RTX 2080 Ti 11GB 단계(현재)**에서는 이미 검증된 **Fish Audio S2 Pro(GGUF Q8_0)**와 **Supertonic 3(CPU)**를 축으로 Phase 0 블라인드 테스트를 즉시 진행하고, 필요 시 **Higgs Audio v3 GGUF(8GB+ 티어)** 또는 **CosyVoice 3(한국어 참조 음성 적용)**를 3번째 비교군으로 추가하는 것이 가장 효율적임. 추후 **RTX 3090 24GB로 이전**하면 장편 턴테이킹 특화 모델인 **MOSS-TTSD v1.0(Apache 2.0)**과 **Higgs Audio v3(BF16)**를 최우선 재평가 대상으로 올릴 것.

---

## 1. 후보 모델별 상세 조사 (RTX 2080 Ti 11GB 구동 가능 여부 포함)

> **하드웨어 전제 [확인한 사실]**: `bear` 서버의 RTX 2080 Ti(11GB × 2)는 Turing 아키텍처(`sm_75`)로, Ampere(`sm_80`) 이상에서 지원하는 네이티브 `bfloat16` 가속이 없고 GPU당 VRAM 상한이 11GB임. 현재 GPU 0은 Whisper large-v3 turbo(VRAM 2.3GB), GPU 1은 Fish S2 Pro GGUF(VRAM 7.6GB)가 사용 중임 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).

### 1.1 Supertonic 3 (Supertone) — 기존 Murmur 서비스 재활용
- **RTX 2080 Ti 11GB 구동 여부**: **가능 (GPU 불필요, CPU ONNX 구동)**.
- **[확인한 사실]**
  - 99M 파라미터 초경량 ONNX Runtime 기반 TTS로 한국어 포함 31개 언어를 지원함 (출처: https://huggingface.co/Supertone/supertonic-3 , 확인일: 2026-11-28).
  - 로컬 `bear` 서버에서 포트 `8713`, RAM 0.6GB로 운영 중이며 첫 소리까지 약 0.8초(초기 로드 약 1.3초) 소요됨 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).
  - 제로샷 보이스 클로닝은 미지원이며 내장 10개 화자 스타일(`F1~F5`, `M1~M5`)을 사용함. Murmur에서는 남성 음성을 배제하고 `F1`, `F2`만 노출 중이나 `hub.toml` 설정이나 직접 API 호출로 `F3~F5`, `M1~M5` 재활성화 가능 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, https://github.com/supertone-inc/supertonic , 확인일: 2026-11-28).
  - 인라인 표현 태그 10종(`<laugh>`, `<breath>`, `<sigh>`, `<surprise>`, `<sad>`, `<angry>`, `<scream>`, `<throatclear>`, `<cough>`, `<yawn>`) 지원. 문장 앞/뒤 배치 시 인식률이 높으며 무시될 경우 2~3회 반복 팁이 보고됨 (출처: https://github.com/supertone-inc/supertonic , 확인일: 2026-11-28).
  - 원 저장소(`supertone-inc/supertonic`)는 개발 중단 및 보관(`supertone-oss-archive`) 상태이나 가중치(383MB)가 서버에 이미 로컬 보관됨. 가중치 라이선스는 OpenRAIL-M(상업·비상업 허용, 사칭 금지·AI 생성 고지 의무), SDK 코드는 MIT (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, https://github.com/supertone-inc/supertonic , 확인일: 2026-11-28).
- **[추정]**
  - 2인 대화는 단일 패스 대화 합성이 아니라 발화 단위로 `F1`/`F2`(또는 `M1`)를 번갈아 호출해 이어 붙이는(turn-by-turn stitching) 방식으로 구현해야 함. 맞장구·감정 기복의 자연스러움은 대형 AR 모델 대비 평탄할 가능성이 높음.

### 1.2 Fish Audio S2 Pro (Fish Audio / `llama.cpp` GGUF) — 기존 Murmur 후보 재활용
- **RTX 2080 Ti 11GB 구동 여부**: **PyTorch 원본 불가, `llama.cpp` 8-bit GGUF(`Q8_0`)로 구동 검증 완료 (VRAM 7.6GB)**.
- **[확인한 사실]**
  - 4B Slow AR + 400M Fast AR의 Dual-AR 아키텍처로 80개 이상 언어(한국어 포함)와 1,000만 시간 이상 데이터로 학습됨 (출처: https://fish.audio , https://huggingface.co/fishaudio/s2-pro , 확인일: 2026-11-28).
  - 원본 PyTorch/BF16 로컬 추론은 24GB 이상 VRAM이 권장되어 11GB GPU에 올라가지 않으나, `ggml-org/s2-pro-GGUF`(Q8_0 파일 크기 약 4.29GB, BF16 약 8.07GB)를 `llama.cpp`로 구동하면 `bear` GPU 1에서 VRAM 7.6GB로 동작함 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, https://huggingface.co/ggml-org/s2-pro-GGUF , 확인일: 2026-11-28).
  - `bear` 실측 속도: 첫 소리 약 0.5초(초기 로드 약 5초), **1초 분량 생성에 약 0.8초(RTF ≈ 0.8)** (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).
  - **다화자 지원**: 프롬프트 내 `<|speaker:0|>`, `<|speaker:1|>` 태그로 단일 세션 내 다화자 전환 가능. 참조 음성 클로닝(`--tts-speaker-file`, `--tts-speaker-text`) 지원 (출처: https://huggingface.co/ggml-org/s2-pro-GGUF , https://fish.audio , 확인일: 2026-11-28).
  - **감정/비언어 태그**: `[laughing]`, `[giggles]`, `[whisper]`, `[excited]`, `[professional broadcast tone]`, `[웃음]` 등 15,000개 이상의 자유 형식 자연어 인라인 태그 지원 (출처: https://fish.audio , https://huggingface.co/ggml-org/s2-pro-GGUF , 확인일: 2026-11-28).
  - **라이선스**: Fish Audio Research License (비상업·연구용 무료, 상업 배포 불가). 현재 Murmur가 쓰는 KSS 참조 음성은 CC BY-NC-SA 4.0 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, https://huggingface.co/ggml-org/s2-pro-GGUF , 확인일: 2026-11-28).
  - Murmur의 숫자·단위·영어 용어 전처리 스크립트를 그대로 적용 중이며 말 빠르기 직접 조절 옵션은 없음 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).
- **[추정]**
  - `llama.cpp` CLI/서버에서 복수 화자 각각에 서로 다른 참조 음성(`speaker:0`, `speaker:1`)을 단일 패스에 동시 매핑하는 안정성은 Phase 0에서 직접 검증 필요. 만약 단일 패스 2인 참조 매핑이 불안정하더라도, 화자별 참조 음성으로 턴 단위(또는 2~3턴 단위) 생성 후 짧은 크로스페이드/간격으로 이어 붙이면 장편 화자 일관성을 100% 확보할 수 있음.

### 1.3 VibeVoice (Microsoft)
- **RTX 2080 Ti 11GB 구동 여부**: `VibeVoice-Realtime-0.5B`는 가능(경량), `VibeVoice-1.5B`는 권장 12~16GB VRAM으로 11GB에서는 4/8-bit 양자화 없이는 아슬아슬하거나 OOM 위험(정확한 11GB 실측치 확인 못함).
- **[확인한 사실]**
  - `VibeVoice-1.5B`는 Qwen2.5-1.5B 백본 + 7.5Hz 초저 프레임 레이트 토크나이저 + Diffusion 헤드로 단일 패스 최대 90분, 최대 4화자 대화 생성을 지원함 (출처: https://huggingface.co/microsoft/VibeVoice-1.5B , https://github.com/microsoft/VibeVoice , 확인일: 2026-11-28).
  - 그러나 `VibeVoice-1.5B` 공식 메인 모델은 **영어 중심**이며, 딥페이크/오남용 우려(Responsible AI 검토)로 Microsoft 공식 저장소의 일부 TTS 소스코드가 제한된 이력이 있음 (출처: https://github.com/microsoft/VibeVoice , 확인일: 2026-11-28).
  - 경량 스트리밍 모델인 `VibeVoice-Realtime-0.5B`(첫 토큰 지연 ~300ms 이하)에서 한국어를 포함한 9개 언어를 **실험적(Experimental)**으로 제공하나, 공식 문서에서 비영어권 언어의 발음·억양 불안정 가능성을 명시함 (출처: https://huggingface.co/microsoft/VibeVoice-Realtime-0.5B , https://github.com/microsoft/VibeVoice , 확인일: 2026-11-28).
  - 라이선스: MIT 기반(단, 기반 모델 및 Microsoft Responsible AI 가이드라인 준수 필요) (출처: https://huggingface.co/microsoft/VibeVoice-1.5B , 확인일: 2026-11-28).
- **[추정]**
  - 장편 다화자 아키텍처 자체는 Peripato 이상형에 가까우나, 한국어 정식 지원 부재 및 공식 코드 접근성 이슈로 현재 단계 주력 채택은 부적합함.

### 1.4 MOSS-TTSD v1.0 (OpenMOSS)
- **RTX 2080 Ti 11GB 구동 여부**: **원본(8B) 구동 불가 (최소 ~18GB+ VRAM 권장)**. 추후 RTX 3090 24GB 이전 시 유력 후보.
- **[확인한 사실]**
  - OpenMOSS 팀(푸단대 NLP Lab 등)의 다화자 장편 대화 생성 특화 모델(`MOSS-TTSD-v1.0`, 8B 파라미터). 1~5명 화자(`[S1]`, `[S2]` 등), 자연스러운 턴테이킹·겹침 발화, 최대 60분 단일 패스 생성, 제로샷 보이스 클로닝을 지원함 (출처: https://github.com/OpenMOSS/MOSS-TTS , https://huggingface.co/OpenMOSS-Team/MOSS-TTSD-v1.0 , 확인일: 2026-11-28).
  - MOSS-TTS 패밀리 기준 한국어(`ko`) 포함 20개 언어 및 코드 스위칭 지원 (출처: https://huggingface.co/OpenMOSS-Team/MOSS-TTS , 확인일: 2026-11-28).
  - vLLM-Omni 등 최적화 서빙 기준 8B 대화 모델 구동에 최소 약 18GB 이상 VRAM이 권장됨 (출처: https://huggingface.co/OpenMOSS-Team/MOSS-TTSD-v1.0 , 확인일: 2026-11-28). (경량 MOSS-TTS 1.7B/Nano 100M 모델도 있으나 8B 대화 특화 엔진인 TTSD v1.0과는 별개.)
  - 라이선스: **Apache License 2.0** (상업·연구 모두 자유로움) (출처: https://github.com/OpenMOSS/MOSS-TTS , 확인일: 2026-11-28).
- **[추정]**
  - 2인 대화 장편 강의의 기술적 요구사항과 라이선스(Apache 2.0)에 가장 이상적으로 부합하는 모델 중 하나이나, 현재 RTX 2080 Ti 11GB에서는 VRAM 부족으로 직접 운용하기 어려움. RTX 3090 24GB 확보 시 최우선 도입 검토 대상.

### 1.5 Higgs Audio v3 / v2 (Boson AI)
- **RTX 2080 Ti 11GB 구동 여부**: **BF16 원본 불가(~16GB VRAM 필요), 커뮤니티 GGUF 양자화(`q4_k_m`~`q8_0`) 사용 시 ~8GB+ VRAM으로 구동 가능**.
- **[확인한 사실]**
  - 최신 `bosonai/higgs-audio-v3-tts-4b`는 Qwen3 백본(~4B 파라미터), 24kHz 출력, 한국어 포함 100개 이상 언어를 지원함 (출처: https://github.com/boson-ai/higgs-audio , https://huggingface.co/bosonai/higgs-audio-v3-tts-4b , 확인일: 2026-11-28).
  - 제로샷 보이스 클로닝, 대화형 다화자 턴테이킹, `<|emotion:anger|>` 등 인라인 감정·운율·효과음(웃음 등) 제어 토큰을 지원함 (출처: https://huggingface.co/bosonai/higgs-audio-v3-tts-4b , 확인일: 2026-11-28).
  - BF16 원본은 약 16GB VRAM이 필요하나, 커뮤니티 GGUF 양자화 티어에서 약 8GB VRAM부터 구동 가능한 것으로 보고됨 (출처: https://github.com/boson-ai/higgs-audio , 확인일: 2026-11-28). (RTX 2080 Ti 실측 RTF는 확인 못함.)
  - 라이선스: **Boson Higgs Audio v3 Research and Non-Commercial License** — 연구·비상업 무료이며, 유튜브·팟캐스트 등 크리에이터 콘텐츠는 출처 표기 조건으로 수익화까지 허용하는 Creator Use Grant 포함 (출처: https://huggingface.co/bosonai/higgs-audio-v3-tts-4b , 확인일: 2026-11-28).
- **[추정]**
  - 기능 면에서 Fish Audio S2 Pro와 가장 직접적인 경쟁 모델. 다만 `bear`에 이미 Fish S2 Pro GGUF가 구축되어 있으므로, Fish S2 Pro의 한국어 품질이나 다화자 제어에 불만이 생길 경우 1순위 대체 후보로 GGUF 테스트를 진행하는 것이 합리적임.

### 1.6 Dia / Dia2 (Nari Labs)
- **RTX 2080 Ti 11GB 구동 여부**: 가능 (FP16 기준 8~10GB VRAM). **단, 한국어 미지원으로 탈락**.
- **[확인한 사실]**
  - Nari Labs의 1.6B(`Dia-1.6B`) 및 후속 1B/2B(`Dia2-1B`) 대화형 TTS. `[S1]`, `[S2]` 태그와 `(laughs)`, `(sighs)`, `(coughs)` 등 비언어 표현, Apache 2.0 라이선스를 지원함 (출처: https://github.com/nari-labs/dia , https://huggingface.co/nari-labs/Dia-1.6B , https://huggingface.co/nari-labs/Dia2-1B , 확인일: 2026-11-28).
  - **영어 전용(English only)**이며 한국어를 공식 지원하지 않음 (출처: https://github.com/nari-labs/dia , 확인일: 2026-11-28).

### 1.7 CosyVoice 2 / Fun-CosyVoice 3.0 (FunAudioLLM / Alibaba)
- **RTX 2080 Ti 11GB 구동 여부**: **가능 (0.5B, Murmur 실측 VRAM 3.7GB)**.
- **[확인한 사실]**
  - `Fun-CosyVoice3-0.5B-2512`는 ~0.5B LLM 기반, Apache 2.0 라이선스, 한국어 포함 9개 언어 및 3초 참조 음성 기반 교차언어(cross-lingual) 제로샷 클로닝 지원 (출처: https://github.com/QwenAudio/CosyVoice , https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512 , 확인일: 2026-11-28).
  - 자연어 지시(Instruct)를 통한 감정(`happy`, `sad`, `angry`, `surprised` 등)·속도·톤 제어 및 `[laughter]`, `[breath]` 같은 비언어 태그 지원 (출처: https://github.com/QwenAudio/CosyVoice , 확인일: 2026-11-28).
  - Murmur에서 과거 테스트(VRAM 3.7GB, 첫 소리 약 1.1초, 초기 로드 15초) 후 **"기본 목소리가 중국어 화자에서 만든 것이었다"**는 이유로 제거됨 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).
- **[추정]**
  - 한국어 원어민 참조 음성을 넣는 제로샷 클로닝 모드에서는 중국어 억양 문제가 완화될 수 있으나, 단일 패스 다화자 대화 모델은 아니므로 턴별 호출이 필요함. Apache 2.0 라이선스와 11GB GPU 여유가 필요할 때 재테스트할 수 있는 예비 후보.

### 1.8 Zonos / ZONOS2 / ZONOS3-Mini (Zyphra)
- **RTX 2080 Ti 11GB 구동 여부**: `Zonos-v0.1`(최소 6GB, 권장 10~24GB)은 가능. 최신 `ZONOS3-Mini`는 네이티브 PyTorch 비양자화 시 ~25GB VRAM(불가)이나 GGUF/양자화·WebGPU 런타임에서는 경량 구동 가능(RTX 2080 Ti 실측치 확인 못함).
- **[확인한 사실]**
  - **Apache 2.0 라이선스**, 44.1kHz 고음질 출력, 제로샷 보이스 클로닝(5~60초 참조 음성), 감정(기쁨·슬픔·분노·놀람 등)·속도·피치 변동·음량 세밀 제어 지원 (출처: https://github.com/Zyphra/Zonos , https://huggingface.co/Zyphra/ZONOS3-Mini , 확인일: 2026-11-28).
  - 최신 **ZONOS3-Mini**(2026년 11월 공개)는 총 886M(토큰당 100M 활성) Latent MoE + ZAC-1 코덱(15Hz, 44.1kHz)으로 한국어 포함 43개 이상 언어를 지원하며, 초기 Zonos(eSpeak G2P 의존)와 달리 텍스트 정규화(NeMo 등) + SuperBPE 토크나이저를 사용함 (출처: https://huggingface.co/Zyphra/ZONOS3-Mini , 확인일: 2026-11-28).
  - 단, ZONOS3-Mini는 전체 Expert 가중치와 보조 인코더를 비양자화 PyTorch로 올리면 ~25GB VRAM이 필요해 24GB+ GPU가 권장되며, 저사양 로컬에서는 GGUF/WebGPU 등 경량 런타임을 사용함 (출처: https://huggingface.co/Zyphra/ZONOS3-Mini , 확인일: 2026-11-28).
- **[추정]**
  - 피치 변동과 기쁨 감정 벡터를 세밀하게 조절할 수 있어 **아이용 밝은 목소리**나 44.1kHz 고음질 내레이션에 잠재력이 큼. 다만 단일 패스 2인 대화 특화 모델은 아니며 RTX 2080 Ti에서 ZONOS3-Mini GGUF/경량 런타임의 한국어 품질은 별도 검증 필요.

### 1.9 2025~2026년 기타 주목받는 한국어 로컬 TTS 검토
- **Qwen3-TTS 1.7B (Alibaba Tongyi Lab)**: **[확인한 사실]** Apache 2.0, 한국어 포함 10개 언어, 3초 제로샷 클로닝 및 감정/스타일 제어 지원. 그러나 `bear` 서버에서 이미 테스트(VRAM 4.8GB, 첫 소리 0.3초) 후 2026-11-23에 제거됨 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).
- **Chatterbox / Chatterbox Multilingual (Resemble AI)**: **[확인한 사실]** MIT 라이선스, 한국어 포함 23개 언어, `[laugh]`/`[sigh]` 태그 지원(최소 6~10GB VRAM). 그러나 `bear` 서버에서 이미 테스트(VRAM 3.6GB, 첫 소리 2~4초) 후 **"느리고 숫자 발음이 약했다"**는 이유로 제거됨 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, https://github.com/resemble-ai/chatterbox , 확인일: 2026-11-28).
- **IndexTTS-2 / 2.5 (Bilibili IndexTeam)**: **[확인한 사실]** 음색-감정 분리 제어가 강점(VRAM 6~12GB, bilibili Model Use License Agreement)이나, 공식 지원 언어는 중국어·영어·일본어·스페인어 등이며 한국어는 공식 미지원(커뮤니티 포크 수준)으로 제외 (출처: https://github.com/index-tts/index-tts , https://huggingface.co/IndexTeam/IndexTTS-2.5 , 확인일: 2026-11-28).

---

## 2. 후보 모델 종합 비교표

> 모든 항목의 확인 날짜: **2026-11-28**. 웹 검색 및 로컬 `SPEC.html`에서 객관적 수치·근거를 찾지 못한 항목은 **"확인 못함"**으로 표기하고, 추정은 `[추정]`으로 구분함.

| 모델 | 2080 Ti (11GB) 구동 | 한국어 품질 | 한영 혼용(영어 용어) | 감정·비언어 표현 | 2인 장편 화자 일관성 | VRAM / 속도(RTF) | 라이선스 (연구실 내부 공유) | 발음 사전(G2P/전처리/SSML) | 아이용 밝은 목소리 |
|---|---|---|---|---|---|---|---|---|---|
| **Fish Audio S2 Pro** (`llama.cpp` Q8_0 GGUF) | **가능 (검증됨)** | 높음 (80+언어, KSS 참조 실측 후보) | **[추정]** 다국어 단일 가중치로 양호 + Murmur 전처리 적용 중 | **최상**: `[laughing]`, `[giggles]`, `[excited]` 등 15,000+ 인라인 태그 | **높음**: `<\|speaker:0\|>`/`1` 네이티브 + 참조 음성 고정 | **VRAM 7.6GB** / **RTF ~0.8** (`bear` 실측) | Fish Audio Research License (**비상업 내부 공유 가능**, 상업 불가; KSS는 CC BY-NC-SA 4.0) | 텍스트 전처리(Murmur 100용어 스크립트 재활용), SSML 공식 지원 확인 못함 | **가능** (밝은 한국어 참조 음성 클로닝) |
| **Supertonic 3** (CPU ONNX) | **가능 (CPU, 검증됨)** | 안정적 (표준어 낭독 강점, Murmur 운영 중) | 약함→**전처리 보완** (Murmur 100용어 스크립트, `1e-4` 등 취약) | **중**: `<laugh>`, `<breath>`, `<sigh>`, `<surprise>` 등 10개 태그 | **중**: 턴별 `F1~F5`/`M1~M5` 고정 호출 시 일관성 높으나 대화 호흡은 인위적 `[추정]` | **RAM 0.6GB (GPU 0)** / 첫 소리 0.8초 (`bear` 실측), 정확 RTF 확인 못함(실시간 이상) | OpenRAIL-M(가중치)·MIT(코드) (**내부 공유 가능**, AI 생성 고지 의무) | 텍스트 전처리(Murmur 스크립트 보유), 내장 숫자/날짜 정규화, SSML 미지원 | **제한적** (내장 10화자 한정, 클로닝 불가) |
| **Higgs Audio v3** (`4B`, GGUF 양자화) | BF16 불가 / **GGUF 가능(~8GB+)** | 높음 (100+언어, 낮은 CER/WER 보고) | **[추정]** 100+언어 Qwen3 백본으로 우수 | **최상**: `<\|emotion:...\|>`, 운율·SFX(웃음 등) 인라인 태그 | **높음**: 대화형 다화자 턴테이킹 + 제로샷 클로닝 | BF16 ~16GB / GGUF ~8GB+, 2080 Ti RTF **확인 못함** | Boson Research & Non-Commercial (+Creator Grant) (**비상업 내부 공유 가능**) | 프롬프트/인라인 태그 제어, 외부 발음사전/SSML 확인 못함 | **가능** (제로샷 클로닝 + 감정 태그) |
| **MOSS-TTSD v1.0** (`8B`) | **불가** (원본 18GB+ 권장, 3090 24GB용) | 높음 (20개 언어 정식 지원) | 코드 스위칭 지원 명시 | **높음**: 대화 맥락·겹침 발화·감정 자연스러움 | **최상**: 최대 5화자·60분 단일 패스 장편 특화 | **18GB+ VRAM 권장**, 2080 Ti RTF **확인 못함** | **Apache 2.0** (**내부·상업 모두 가능**) | `[S1]`/`[S2]` 스크립트 기반, SSML/커스텀 G2P 확인 못함 | **가능** (제로샷 클로닝) |
| **ZONOS3-Mini** (`886M MoE`) / **Zonos v0.1** | v0.1 가능(6~10GB+) / 3-Mini 네이티브 불가(~25GB), GGUF·WebGPU 가능 | 양호~높음 (3-Mini 43+언어, 44.1kHz) | 한국어-영어 혼용 실측 **확인 못함** | **높음**: 감정 벡터(기쁨·놀람 등), 피치 변동·속도·속삭임 세밀 제어 | **중**: 단일 패스 다화자 대화 특화 아님, 턴별 참조 음성 고정 필요 `[추정]` | v0.1 6GB+(4090 ~2x 실시간) / 3-Mini 네이티브 ~25GB, 2080 Ti RTF **확인 못함** | **Apache 2.0** (**내부·상업 모두 가능**) | v0.1: eSpeak G2P / 3-Mini: NeMo 정규화 + SuperBPE | **매우 유리 `[추정]`** (클로닝 + 피치·기쁨 벡터 제어) |
| **CosyVoice 3** (`0.5B`) | **가능 (검증됨)** | 조건부 (기본 화자 중국어 억양으로 Murmur 제거; 한국어 참조 시 개선 `[추정]`) | 교차언어(cross-lingual) 지원 | **중~상**: 자연어 감정 지시 + `[laughter]`/`[breath]` 태그 | **중**: 턴별 참조 음성 고정 호출 필요 | **VRAM 3.7GB** / 첫 소리 1.1초 (`bear` 실측), 정확 RTF 확인 못함 | **Apache 2.0** (**내부·상업 모두 가능**) | 텍스트 전처리 + 자연어 프롬프트 지시, SSML 확인 못함 | **가능 `[추정]`** (3초 한국어 참조 + `happy` 지시) |
| **VibeVoice** (`1.5B` / `0.5B`) | 0.5B 가능 / 1.5B 12~16GB 권장(양자화 필요) | **불안정** (1.5B 영어 중심, 0.5B 한국어 실험적) | **확인 못함** | 대화 맥락 기반 자연스러운 억양 (영어 중심) | 최대 4화자·90분(영어), 한국어 장편 일관성 **확인 못함** | 1.5B 12~16GB+ / 0.5B 경량, 2080 Ti RTF **확인 못함** | MIT 기반 (+Responsible AI 제한) | 스크립트 기반, SSML/발음사전 확인 못함 | **비추천** (한국어 불안정) |
| **Dia / Dia2** (`1.6B` / `1B·2B`) | 가능 (8~10GB) | **미지원 (영어 전용)** | 불가 | `(laughs)`, `(sighs)` 등 우수 (영어 전용) | `[S1]`/`[S2]` 우수 (영어 전용) | 8~10GB VRAM, 한국어 해당 없음 | Apache 2.0 | 영어 텍스트 전용 | **불가** (한국어 미지원) |

### 발음 사전 / 한영 혼용 전처리 전략 (공통)
- **[확인한 사실]** Murmur는 Supertonic 3와 Fish Audio S2 Pro 모두에 동일한 **숫자·단위·연구실 영어 용어 약 100개 한글 풀어쓰기 전처리**를 적용 중이나, `1e-4` 같은 과학 표기법은 여전히 오독이 발생함 (출처: 로컬 `/home/ian/.murmur/repo/SPEC.html` 9절, 확인일: 2026-11-28).
- **[추정]** 최신 LLM 기반 TTS(Fish S2 Pro, Higgs Audio v3, CosyVoice 3 등)는 SSML보다 **사전 텍스트 정규화(발음 사전 치환) + 인라인 표현 태그** 방식이 훨씬 확실함. Peripato에서는 Murmur의 전처리 스크립트를 확장해 ① 수학/과학 기호(`1e-4` → `일 곱하기 십의 마이너스 사승`, `O(N log N)` → `오 엔 로그 엔`), ② 논문 영어 약어(`RLHF` → `알엘에이치에프`, `LoRA` → `로라`), ③ 아이용 의성어/의태어 띄어쓰기 규칙을 별도 `pronunciation_dict.json`으로 관리하는 구조가 모델 교체에도 독립적임.

---

## 3. 직접 들어볼 수 있는 공식 샘플 / 데모 링크

> 모두 2026-11-28 웹 검색으로 존재를 확인한 Hugging Face Space 및 공식 저장소 링크임. (무료 GPU Space는 대기열이나 일시적 런타임 슬립이 발생할 수 있음.)

| 모델 | 공식 / 커뮤니티 웹 데모 (직접 청취·테스트) | 공식 모델 / 코드 저장소 | 비고 |
|---|---|---|---|
| **Supertonic 3** | https://huggingface.co/spaces/Supertone/supertonic-3 | https://huggingface.co/Supertone/supertonic-3 | 공식 데모 (`F1~F5`, `M1~M5`, `ko`, `<laugh>` 테스트 가능) |
| **Fish Audio S2 Pro** | https://huggingface.co/spaces/fishaudio/fish-audio-api-demo (공식 API 데모)<br>https://huggingface.co/spaces/artificialguybr/fish-s2-pro-zero (커뮤니티 S2 Pro)<br>https://huggingface.co/spaces/aberbossio/fishaudios2-pro (커뮤니티 S2 Pro) | https://huggingface.co/fishaudio/s2-pro<br>https://huggingface.co/ggml-org/s2-pro-GGUF | 로컬 `bear` 포트 `8716`에서도 즉시 생성·청취 가능 |
| **Higgs Audio v3** | https://huggingface.co/spaces/multimodalart/higgs-audio-v3-tts (커뮤니티 v3)<br>https://huggingface.co/spaces/patriotyk/higgs-audio-v3-tts (커뮤니티 v3) | https://github.com/boson-ai/higgs-audio<br>https://huggingface.co/bosonai/higgs-audio-v3-tts-4b | 한국어 텍스트 + 제로샷 클로닝 테스트 가능 |
| **MOSS-TTSD v1.0** | https://huggingface.co/spaces/OpenMOSS-Team/MOSS-TTSD-v1.0 | https://github.com/OpenMOSS/MOSS-TTS<br>https://huggingface.co/OpenMOSS-Team/MOSS-TTSD-v1.0 | 공식 2인 대화 데모 (트래픽에 따라 일시 오류 가능) |
| **ZONOS3-Mini / ZONOS2** | https://huggingface.co/spaces/Zyphra/ZONOS3-Mini (공식 3-Mini)<br>https://huggingface.co/spaces/multimodalart/ZONOS2 (커뮤니티 v2) | https://github.com/Zyphra/Zonos<br>https://huggingface.co/Zyphra/ZONOS3-Mini | 공식 3-Mini 데모에서 한국어 + 감정 제어 테스트 가능 |
| **CosyVoice 3** | https://huggingface.co/spaces/FunAudioLLM/Fun-CosyVoice3-0.5B | https://github.com/QwenAudio/CosyVoice<br>https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512 | 공식 데모 (한국어 3초 음성 업로드 후 테스트 권장) |
| **VibeVoice** | 공식 Colab 퀵스타트 안내: https://github.com/microsoft/VibeVoice | https://huggingface.co/microsoft/VibeVoice-Realtime-0.5B | 한국어는 0.5B 실험적 보이스만 제공 |

---

## 4. Phase 0 블라인드 비교 실험 설계

Peripato의 실제 사용 시나리오(비동기 장편 2인 강의 + 아이용 강의)에 맞춰, **로컬에 이미 설치된 2개 모델(Fish Audio S2 Pro GGUF, Supertonic 3)**을 필수 대상으로 하고, 필요 시 **웹 데모(Higgs Audio v3 또는 ZONOS3-Mini)**를 3번째 비교군으로 포함해 블라인드 청취 평가를 수행한다.

### 4.1 실험 구성
- **비교 대상 (블라인드 라벨 `A`, `B`, `C`로 무작위 배정 후 파일명 숨김)**:
  - 후보 1: **Fish Audio S2 Pro (`bear:8716`)** — 2인 참조 음성(주 강의자 + 밝은 학생) 및 아이용 참조 음성 적용, 인라인 태그(`[laughing]`, `[excited]` 등) 활성화.
  - 후보 2: **Supertonic 3 (`bear:8713`)** — 내장 화자 2종(예: `F1` + `F2` 또는 `F3`) 턴별 생성 후 0.3초 무음으로 결합, `<laugh>`·`<surprise>` 태그 적용.
  - 후보 3 (선택, 웹 Space 이용): **Higgs Audio v3** 또는 **ZONOS3-Mini** — Fish S2 Pro 대비 교체할 만한 품질 격차가 있는지 확인.
- **오디오 정규화**: 음량 차이로 인한 편향을 막기 위해 Murmur의 `loudness.py`와 동일하게 모든 샘플을 **-14 dBFS**로 맞춘 뒤 청취.

### 4.2 표준 테스트 대본 3종 (각 40~60초 분량)

#### 대본 1: 논문 개념 설명 (단독/전달력·한영 혼용·수치 검증)
> "오늘 살펴볼 논문은 Transformer의 KV Cache 병목을 줄이는 Multi-Head Latent Attention, 줄여서 MLA입니다. 기존 방식에서는 시퀀스 길이가 32K를 넘어가면 GPU 메모리 사용량이 1e-4 수준의 오차도 허용하지 않으면서 기하급수적으로 늘어나죠. 그런데 MLA는 Key와 Value를 저차원 latent vector로 압축해서, 품질 손실은 0.5% 이내로 막으면서 추론 속도를 최대 3.2배까지 끌어올렸습니다."

- **검증 포인트**: 영어 용어(`Transformer`, `KV Cache`, `MLA`, `latent vector`) 자연스러움, `32K`·`1e-4`·`0.5%`·`3.2배` 전처리/읽기 정확도, 60초 분량 억양 피로도.

#### 대본 2: 2인 맞장구·유머 대화 (턴테이킹·비언어 표현·화자 구분 검증)
> - **[화자 A · 주 강의자]**: "자, 여기서 질문! 모델 크기를 절반으로 줄이면 정확도가 반 토막 날까요?"
> - **[화자 B · 감초 학생]**: "[놀람] 에이, 설마요! 반 토막 나면 논문이 통과를 못 했겠죠? [웃음] 한 2~3퍼센트만 떨어지지 않았을까요?"
> - **[화자 A · 주 강의자]**: "[웃음] 오, 눈치가 아주 빠른데요? 놀랍게도 정확도는 거의 그대로고, 오히려 메모리 여유가 생겨서 배치 크기를 4배나 늘릴 수 있었습니다."
> - **[화자 B · 감초 학생]**: "와, 진짜요? 그럼 우리 연구실 2080 Ti 두 장으로도 돌려볼 만하겠네요!"

- **검증 포인트**: 화자 A/B 음색 구분 명확성, `[웃음]`/`[놀람]` 태그가 어색한 기계음이 아닌 자연스러운 리액션으로 들리는지, 화자 전환 시 호흡·템포 자연스러움.

#### 대본 3: 만 4·6세 아이용 강의 (밝은 톤·의성어·속도/친근함 검증)
> "[밝게] 안녕, 친구들! 오늘은 공룡들이 왜 갑자기 사라졌는지 비밀을 찾아 떠나볼까요? [신나게] 쿵! 쿵! 쿵! 저기 아주 큰 티라노사우루스가 걸어오고 있어요. 어? 그런데 하늘에서 반짝반짝 빛나는 아주 큰 돌멩이가 슝~ 하고 떨어졌대요! [속삭이듯] 우와, 그때 지구에 무슨 일이 벌어졌을까요? 같이 알아봐요!"

- **검증 포인트**: 만 4·6세가 거부감 없이 집중할 밝고 따뜻한 음색, 의성어(`쿵! 쿵! 쿵!`, `반짝반짝`, `슝~`) 및 속삭임 톤 변화 표현력, 과도하게 빠르지 않은 발화 속도.

### 4.3 평가 체크리스트 (5점 척도 + 치명 결함 여부)

| 평가 항목 | 가중치 | 1점 (부적합) ~ 5점 (즉시 채택) | 비고 / 치명 결함(Fail) 기준 |
|---|---:|---|---|
| 1. 한국어 발음·억양 자연스러움 | 25% | 기계적 끊어읽기(1) ~ 사람 팟캐스트 수준(5) | 문장 끝 억양 붕괴·외국인 억양 시 Fail |
| 2. 한영 혼용 및 숫자/기호 정확도 | 20% | 영어·숫자 오독 다수(1) ~ 전처리 포함 완벽(5) | 핵심 기술 용어 알아듣기 불가 시 Fail |
| 3. 웃음·맞장구·감정 표현 자연스러움 | 20% | 태그 무시·괴음(1) ~ 자연스러운 웃음·강조(5) | 태그 텍스트를 그대로 읽어버리면 감점 |
| 4. 2인 화자 구분 및 장편 일관성 | 15% | 화자 혼동·음색 흔들림(1) ~ 명확·일관(5) | 중간에 화자 음색이 뒤바뀌면 Fail |
| 5. 아이용 밝은 목소리 적합성 | 15% | 딱딱한 뉴스 톤(1) ~ 동화 구연 수준 친근함(5) | 4·6세 청취 테스트(가능 시) 병행 권장 |
| 6. 운영 편의성(속도·VRAM·라이선스) | 5% | 별도 구축 부담(1) ~ 즉시 연동 가능(5) | 연구실 tailnet 비상업 공유 위반 시 Fail |

### 4.4 의사결정 기준 (Go / Pivot)
- **Fish Audio S2 Pro**가 총점 4.0/5.0 이상이고 치명 결함(Fail)이 없으면 → **Fish Audio S2 Pro 주력 채택 + Supertonic 3 초안/폴백 병행**으로 Phase 1 진입.
- 만약 Fish S2 Pro에서 ① 2인 참조 음성 전환 오류, ② 한국어 억양 깨짐, ③ 아이용 톤 부적합 중 하나가 발생하면 → **Higgs Audio v3 GGUF**를 `bear` GPU 1에 임시 비교 설치하거나, **ZONOS3-Mini**(아이용 전용)와의 하이브리드 구성을 검토.
