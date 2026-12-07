# Deblurring workspace

Owner: **Chi-Han Chiu**. Methods: Wiener and Richardson–Lucy.
Personal branch: `member/chi-han-deblurring`.

## Own here

- `methods.py`: implement the two supplied RGB uint8, same-shape method entry points.
- `configs/`: concrete standard/adapted parameters; pending configs currently raise an error.
- `tests/`: method-specific correctness/behavior tests.

## Shared prerequisites

Follow [team onboarding](../../docs/team-workspaces.md). Use the shared reviewed frame
lists, the annotation protocol and the shared detector. Through train-sweep-v2 that is
`data/frames/seven100-v1/frames.json`. train-sweep-v3 adds the reviewed eleven-v1 frames
(`data/frames/train-sweep-v3/`).
Write outputs under `runs/deblurring/<unique-run-id>/` through the common runner.
Never copy/relabel the raw dataset here or change another owner's files.

## First deliverable

Implement a standard version and verify output shape/dtype, original-input
immutability, edge cases and a small real-image example. Record upstream code,
licenses and parameters. Then implement the separately configured adaptation and
compare against the standard version using the shared pipeline. Do not tune on
held-out labels or present illustrative images as measured gains.

## Method-specific preparation

- Start with a specified, unit-sum linear-motion PSF and fixed Wiener/RL settings.
- Validate on synthetic known-kernel blur before testing real moving balls.
- Document PSF centering, convolution boundaries, noise regularization, RL
  initialization and iteration cap; preserve RGB channels and geometry.
- Add candidate-region selection, blending and identity fallback incrementally.
- The sharp background can dominate edge scores. Test annotations/streak labels
  are never supplied to the preprocessing function.

## Current implementation

Since train-sweep-v2, both methods take two optional parameters. With the defaults the output is
byte-identical to the standard versions below (`tests/test_blend_roi.py`).

- **`strength`** *s* ∈ (0, 1], default 1: output = input + *s* · (restored − input).
- **`roi`**, default off: the restoration is kept only near candidate boxes.
  - The candidates come from the shared YOLO11n run on the input frame: confidence 0.01, at most 20
    boxes, never labels.
  - The kept regions are feathered squares around the candidates.
  - With no candidate, the input is returned unchanged.

Standard Wiener is implemented and covered by shared/owner tests.
Standard RL is implemented with a 7-pixel horizontal PSF, 20 iterations,
epsilon 1e-6 on RGB/255, and positive-floor observed-image initialization.
Both methods reflect-pad by 16 pixels, convolve periodically on the padded
domain and crop to the original geometry. RL uses spatial wrap filtering with
the PSF adjoint; Wiener uses the equivalent centered frequency-domain model.
Synthetic update/restoration and boundary/constant-input tests cover RL.
Diagnostic settings are fixed examples, not tuned
parameters or evidence of detection gains. See the
[classical tuning sheet](../../docs/labbook/CLASSICAL_METHODS.md).

## Experiments

- [seven100-diag-v1](experiments/seven100-diag-v1/README.md): identity vs fixed
  Wiener/RL on all 100 seven100-v1 frames with the shared YOLO11n. Unlabeled
  diagnostic only — prediction counts and confidence, no accuracy metrics.
  Superseded for accuracy by seven100-eval-v1.
- [seven100-eval-v1](experiments/seven100-eval-v1/README.md): identity vs Wiener/RL
  scored against the human-reviewed labels; neither beats identity on training balls
  with the default PSF.
- [train-sweep-v1](experiments/train-sweep-v1/PLAN.md): bounded PSF/λ/iteration sweep
  on training frames under a plan fixed before running.
- [train-sweep-v2](experiments/train-sweep-v2/README.md): strength blending, ROI restoration and
  detection fusion on the 90 training frames.
  - No setting beats the original frames; the decision is no deblurring.
  - The v2 picks fix v1's validation collapse but stay below the original.
- [train-sweep-v3](experiments/train-sweep-v3/README.md): the locked v2 procedure on 246 training
  frames (90 seven100 + 156 eleven-v1) and 32 new + 10 old validation frames.
  - No setting beats the original frames: Wiener ★ ΔS −0.0098 and RL ★ −0.0082, and all 18 training
    CIs are below zero.
  - The new validation frames agree. Post-hoc standard metrics and an AP50 selection check are
    included.

**Current decision (train-sweep-v3): no deblurring; keep the original frame.** It holds for a
single fixed linear-motion PSF, even when blended and region-limited. See the v3 README's Limits
and slide 8 of the final deck.
