# Illumination workspace

Owner: **Yu-Shu Chen**. Methods: MSR and pretrained Flare7K++ Uformer.
Personal branch: `member/yu-shu-illumination`.

## Own here

- `methods.py`: implement the two supplied RGB uint8, same-shape method entry points.
- `configs/`: concrete standard/adapted parameters; pending configs currently raise an error.
- `tests/`: method-specific correctness/behavior tests.

## Shared prerequisites

Follow [team onboarding](../../docs/team-workspaces.md). Use the same
`data/frames/pilot-v1/frames.json`, annotation protocol and shared detector.
Write outputs under `runs/illumination/<unique-run-id>/` through the common runner.
Never copy/relabel the raw dataset here or change another owner's files.

## First deliverable

Implement a standard version and verify output shape/dtype, original-input
immutability, edge cases and a small real-image example. Record upstream code,
licenses and parameters. Then implement the separately configured adaptation and
compare against the standard version using the shared pipeline. Do not tune on
held-out labels or present illustrative images as measured gains.

## Method-specific preparation

- MSR: document scales/weights, input normalization and log-response-to-RGB mapping.
- Uformer: use released Flare7K++ weights, record their revision/checksum/license,
  and test one frame before a full run. The shared detector environment is not
  an assertion that upstream Uformer dependencies are compatible.
- Later adaptations: highlight-core protection and original/output blending.
- Shared HDR sources are gated; do not compare an untreated HDR decode with SDR
  while attributing differences to illumination enhancement.

## Current seed implementation

Standard MSR is implemented and covered by shared/owner tests.
Uformer remains pending. Diagnostic settings are fixed examples, not tuned
parameters or evidence of detection gains. See
[the baseline experiment](../../docs/development-baselines.md).
