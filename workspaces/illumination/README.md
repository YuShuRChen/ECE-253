# Illumination workspace

Owner: **Yu-Shu Chen**. Methods: MSR and pretrained Flare7K++ Uformer.
Personal branch: `member/yu-shu-illumination`.

## Own here

- `methods.py`: implement the two supplied RGB uint8, same-shape method entry points.
- `configs/`: concrete standard/adapted parameters; pending configs currently raise an error.
- `tests/`: method-specific correctness/behavior tests.

## Shared prerequisites

Follow [team onboarding](../../docs/team-workspaces.md). Use the same
`data/frames/seven100-v1/frames.json`, annotation protocol and shared detector.
The complete `all-frames-v1` archive is available for later sample selection;
it has no new ball labels or artifact tags. Keep sessions 003/004 unassigned until
their experimental roles are agreed.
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

## Current implementation

Standard MSR is implemented and covered by shared/owner tests. The bounded
training-parameter sweep and saved validation comparison are under
`experiments/train-sweep-v1/`; the selected MSR setting did not improve the saved
original-input comparison. Uformer remains pending. See
[the baseline experiment](../../docs/development-baselines.md).

## Planned implementation after branch integration

The illumination comparison will contain five arms: original input, standard
MSR, adapted MSR, standard pretrained Flare7K++ Uformer, and adapted Uformer.
This section describes planned work; it does not mark either adaptation or
Uformer as implemented.

### Standard Uformer

Use the authors' released Flare7K++ checkpoint with its matching architecture
and six-channel output interpretation. Record the upstream revision, checkpoint
SHA-256, download source and S-Lab license. Load the model lazily through an
illumination-owned backend, cache it for repeated frames, disable gradients and
training behavior, and fail explicitly when weights or dependencies are missing.
The public method contract stays RGB uint8 in and RGB uint8 of the same shape out.
Check one native frame before running a larger experiment; use an isolated
environment if the upstream stack conflicts with the shared detector environment.

The [official large-image script](https://github.com/ykdai/Flare7K/blob/main/test_large.py)
resizes the shorter image side to 512 before inference and reconstructs a
full-sized result. Our proposed adapter instead uses overlapping native-resolution
512-pixel tiles with reflected edge padding, normalized overlap weights and a
final crop to the original geometry. This is a documented departure from that
script, chosen to retain the ball's pixel size. Use identical tile settings for
standard and adapted Uformer; tiling is an implementation setting, not the
adaptation. Start with float32, verify the backend on the available device, and
test the tile assembly with an identity model and known pixel locations.

For Flare7K++ inference, preserve the upstream flag/output behavior and keep
our optional protection separate. The upstream
[inference helpers](https://github.com/ykdai/Flare7K/blob/main/basicsr/utils/flare_util.py)
contain CUDA-specific calls; device portability needs validation rather than
assuming the command-line script runs unchanged on this Mac.

### Shared highlight-protected blending

Keep the existing MSR baseline unchanged. Both adapted methods will apply one
shared, illumination-owned blending helper to their respective baseline output.
Derive the protection mask only from the input image: find near-saturated bright
components, retain components above a relative-area threshold, and feather their
boundaries. The component-size rule is intended to distinguish large lamp cores
from small bright targets; this is a hypothesis to inspect and test, not a
guarantee that the ball will be preserved.

For input `I`, restored output `R`, soft protection mask `P` in [0,1], and strength
`a` in [0,1], use `w = a * (1 - P)` and `output = (1 - w) * I + w * R`.
This retains the original inside protected cores and limits processing elsewhere
through the blend strength. Clamp and quantize once to RGB uint8. Save the mask
and intermediate output as optional diagnostics; neither ball boxes nor detector
predictions enter the restoration function.

Configure brightness threshold, minimum component area, feather width and strength
separately from the baseline method parameters. Compare each standard/adapted
pair with the same underlying MSR parameters or Uformer weights/tile settings.
Use training-side examples for development and record a bounded parameter search
before evaluation. Include easier controls to check noise, halos, color shifts
and unintended changes as well as flare-heavy examples. Saturated detail is not
assumed recoverable.

### Verification and shared detector

Test shape/dtype, input immutability, invalid parameters, identity at zero blend,
full protection, small versus large bright components, smooth transitions, and
tile reconstruction without coordinate drift. Use real-frame comparisons for
inspection; accuracy metrics require reviewed labels.

Yuan Lin's `finetune-a-v1` training/evaluation code is merged into this branch.
Before detection scoring, obtain the checkpoint recorded in its `checkpoint.json`
and verify its checksum. Use that same frozen detector, class-0 mapping and
inference/operating-threshold settings for every arm, including the original
input. Preserve the older pretrained-detector results as a separate experiment.
The existing 10-frame validation set remains exploratory; it does not establish
general improvement across the newly captured sessions.
