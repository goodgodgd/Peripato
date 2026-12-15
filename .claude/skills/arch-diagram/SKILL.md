---
name: arch-diagram
description: 논문의 모델 구조도를 그릴 때 쓴다. 논문 그림을 옮기지 않고, 공식 코드·참조 논문·참조 코드까지 확인해 arch.json(노드·shape·간선·근거·논문과 코드의 차이)을 만든 뒤 그것으로 단계적으로 나타나는 SVG 장면을 그린다.
---

# 코드로 확인한 모델 구조도

논문 그림은 지면 때문에 정규화·잔차 연결·shape를 자주 생략하고, 코드와 다르기도 하다. 사용자는 **더 자세하고 정확한 그림**을 원한다.

## 1. 절차

1. **진입점**: 공식 저장소에서 `model*.py`, `modeling_*.py`, `*policy*.py`, `loss*.py`, `train*.py`, `configs/*.yaml`을 찾는다. 학습 스크립트 → 모델 생성 → `forward()` 순서로 따라간다. 기본 config 값(채널 수, 층 수, 시퀀스 길이)을 확인한다.
2. **참조 추적**: 외부 백본(timm, transformers, torchvision)이나 "Following [X]"로 생략된 모듈은 그 코드의 `forward()`까지 연다. 참조 논문의 해당 절도 읽는다.
3. **shape 추적**: 입력부터 출력까지 텐서 shape를 적는다 (`[B, To, C, H, W]` → …). 가능하면 `sources/run/`에서 더미 입력으로 실제 shape를 찍어 확인한다 (GPU 1, 짧게).
4. **대조**: 논문 Method·Appendix와 코드를 나란히 — 블록 순서, 정규화(BN/GN/LN/RMSNorm) 위치, skip, stop-gradient(`detach`), 조건 주입 방식(concat, FiLM, cross-attention), 손실의 가중치·reduction.
5. **arch.json** 작성 (아래 형식).
6. **그리기**: arch.json → 장면 SVG. 왼쪽→오른쪽(또는 위→아래) 데이터 흐름, 그룹은 옅은 상자, 조건 경로는 점선, skip은 곡선. 대사의 `cue`에 맞춰 블록이 순서대로 나타나고 화살표가 그려진다. 그림 아래에 근거 한 줄.

## 2. arch.json 형식

```json
{
  "model": "Diffusion Policy (CNN)",
  "source_refs": {"paper": "Sec 3.2–3.4, Fig 2", "code": "diffusion_policy/model/diffusion/conditional_unet1d.py@<commit>", "upstream": ["robomimic ResNet-18 encoder", "FiLM (Perez 2018)"]},
  "nodes": [
    {"id": "enc", "label": "ResNet-18", "detail": "GroupNorm, spatial softmax", "in": "[B,To,3,H,W]", "out": "[B,To,D]", "code": "file.py:L40-88", "group": "obs", "color": "#6ea8ff"}
  ],
  "edges": [
    {"from": "enc", "to": "cond", "label": "관측 특징", "kind": "main|cond|skip", "mode": "both|train|infer"}
  ],
  "legend": {"B": "배치", "To": "관측 길이 = 2", "D": "특징 차원"},
  "steps": [
    {"step": 1, "show": ["enc"], "say": "카메라 영상이 ResNet-18을 지나 특징이 됩니다"}
  ],
  "discrepancies": ["논문 Fig 2에는 없지만 코드는 BatchNorm을 GroupNorm으로 바꿈 (L52)"]
}
```

## 3. 규칙

- 모든 노드에 `code` 위치(파일:줄)가 있다. 코드에서 못 찾은 노드는 `"code": "확인 필요"`.
- 숫자(채널, 층 수, 길이)는 기본 config 값. 실험마다 다르면 "기본값"이라고 표시.
- `discrepancies`는 강의에서 한 번 이상 말한다.
- 노드는 한 화면에 12개 이하. 기본은 두 장면(`concept-viz` S1): [거시: 2–4블록 전체 흐름] → [미시: 핵심 블록 내부 확대].
- **모양 라벨 상시 범례** (`concept-viz` M2): `legend`를 무대 왼쪽 아래(y ≤ 620)에 고정하고, 화살표 위에 shape를 적는다.
- **학습/추론 분리**: `mode`가 train·infer로 갈리는 간선은 다른 단계(cue)에서 따로 보여 준다 (예: 학습은 잡음 하나 예측, 추론은 K번 반복).
- **색 매칭** (`concept-viz` E1): 노드 `color`를 손실·수식 장면의 같은 항 색과 맞춘다 (KaTeX `\textcolor{#6ea8ff}{…}`).
- 논문 원본 그림을 쓸 때는 "논문 Fig. n"이라고 밝히고, 새로 그린 그림과 나란히 둔다 (비교용).
