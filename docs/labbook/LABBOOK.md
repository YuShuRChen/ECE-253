---
title: "Pickleball Preprocessing — Lab Book"
subtitle: "ECE 253 · Chi-Han Chiu, Yuan Lin Huang, Yu-Shu Chen"
lang: en
---

# 1. Research question

**Can preprocessing improve a fixed ball detector while controlling false responses, image damage and CPU cost?**

Develop a raw baseline, test classical parameter families, evaluate adaptations separately, then compare optional frozen ML preprocessing. Benefits remain hypotheses until measured on the current dataset.

| Owner / issue | Methods | Implementation status |
|---|---|---|
| Yu-Shu / glare | MSR; Flare7K++ Uformer | MSR implemented; Uformer pending |
| Chi-Han / blur | Wiener; Richardson–Lucy | Standard versions implemented |
| Yuan Lin / contrast | CLAHE; decorrelation | CLAHE implemented; decorrelation pending |

# 2. Current dataset and evidence

Use **seven100-v1: 100 native frames, first 90 training and final 10 validation**. The user confirmed two recording sessions; each session stays in one split.

<!-- BEGIN_GENERATED inventory -->

| Recording | Frames | Split |
| --- | --- | --- |
| IMG_0416 | 29 | train |
| IMG_0417 | 21 | train |
| IMG_0419 | 30 | train |
| IMG_0420 | 10 | train |
| IMG_2041 | 3 | validation |
| IMG_2044 | 3 | validation |
| IMG_2045 | 4 | validation |

<!-- END_GENERATED inventory -->

Labels began as AI visual proposals; Chi-Han Chiu reviewed and accepted all 100 unchanged on 2026-11-17 (`seven100-v1-review1`, no second review). Unidentifiable candidates are excluded, never treated as negatives. SDR inputs retain 3840×2160 geometry; the new HLG views use the fixed documented conversion at native 1920×1080. Session, resolution and input domain differ together, and validation contains only one session.

[Annotation protocol](../annotation-protocol.md) · [HLG policy](../annotation-hlg-policy.md).
Local review: `output/annotations/seven100-v1/index.html`; generated inventory:
`docs/labbook/generated/dataset-inventory.json`. These local outputs are not committed.

**No preprocessing/detector results for this batch are recorded.** Do not transfer conclusions or performance numbers from a different dataset version.

# 3. Implementation and tuning plan

Use the [classical tuning sheet](CLASSICAL_METHODS.md) and [metric definitions](METRICS.md). Record parameter values, fixed controls, failures and the reason for each selection.

1. Confirm labels and preserve the session split. Collect negatives and difficult scenes before interpreting false-positive or AP estimates.
2. Verify kernel centering, forward/adjoint consistency, synthetic reconstruction, constant/black inputs and boundaries.
3. Use training data for bounded one-family tuning: PSF length/angle, Wiener regularization, RL iteration count; MSR scales/output mapping; CLAHE grid/clip limit. Set task, damage and latency constraints before inspection.
4. Add input-only candidate selection, local processing, blending and identity fallback separately. Do not use annotation boxes to choose preprocessing regions or kernels.
5. Freeze settings and detector for full-frame paired validation. Report every retained frame, coverage and failure case. Any reuse of validation for tuning must be disclosed; obtain a separate final test set.

Optional ML feasibility remains CPU-first: frozen pretrained NAFNet for blur and Uformer for glare, with pinned weights, common input geometry and a time/memory cap. No ML experiments are completed by preparing this dataset.

# 4. Verification gates

| Gate | Required evidence |
|---|---|
| Reference quality | Human annotator, second review, visible-streak rules and uncertain centers |
| Numerical correctness | Synthetic reference checks and stable same-shape RGB uint8 output |
| Task benefit | Matched precision/recall/AP, FP/image, IoU/center error with coverage |
| Damage and cost | ROI/ring/outside changes, endpoint occupancy, repeated p50/p95 and memory |
| Final claim | Frozen settings, explicit denominators, paired outcomes and stated session/domain limitations |

Rebuild documentation: `uv run --frozen python scripts/build_labbook.py --record-date 2026-11-17`. This renders plans and verifies current inventory; it does not launch restoration, inference or training.
