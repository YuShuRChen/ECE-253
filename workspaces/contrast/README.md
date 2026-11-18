# Contrast workspace

Owner: **Yuan Lin Huang**. Methods: luminance CLAHE and color decorrelation.
Personal branch: `member/yuan-lin-contrast`.

## Own here

- `methods.py`: implement the two supplied RGB uint8, same-shape method entry points.
- `configs/`: concrete standard/adapted parameters; pending configs currently raise an error.
- `tests/`: method-specific correctness/behavior tests.

## Shared prerequisites

Follow [team onboarding](../../docs/team-workspaces.md). Use the same
`data/frames/pilot-v1/frames.json`, annotation protocol and shared detector.
Write outputs under `runs/contrast/<unique-run-id>/` through the common runner.
Never copy/relabel the raw dataset here or change another owner's files.

## First deliverable

Implement a standard version and verify output shape/dtype, original-input
immutability, edge cases and a small real-image example. Record upstream code,
licenses and parameters. Then implement the separately configured adaptation and
compare against the standard version using the shared pipeline. Do not tune on
held-out labels or present illustrative images as measured gains.

## Method-specific preparation

- CLAHE: change only luminance; document the chosen RGB/Lab conversion, channel
  numeric ranges, tile size and clipping convention.
- Decorrelation: document covariance estimation, gain and output-range mapping;
  handle singular/near-uniform inputs explicitly.
- Later adaptations: gain/eigenvalue limits, color-shift limits and noise-aware
  blending. Compare each adaptation with a documented standard configuration.
- Similar hue is not proof of low luminance contrast; label the actual failure
  mechanism and report cases that enhancement cannot separate.

## Current seed implementation

Standard CLAHE is implemented and covered by shared/owner tests.
decorrelation remains pending. Diagnostic settings are fixed examples, not tuned
parameters or evidence of detection gains. See
[the baseline experiment](../../docs/development-baselines.md).
