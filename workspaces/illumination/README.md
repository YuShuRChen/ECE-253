# Illumination workspace

Owner: **Yu-Shu Chen**. Personal branch: `member/yu-shu-illumination`.

MSR, pretrained Flare7K++ Uformer, and highlight-protected variants of both are
implemented. All four methods accept RGB uint8 and return RGB uint8 at the same
native dimensions. The existing standard MSR equations, settings and earlier
results are preserved. These implementations do not establish detection gains;
current adaptation defaults are initial diagnostic settings, not selected values.

## Latest completed comparisons

The [72-image fixed comparison](experiments/reviewed-72-finetuned-v1/README.md)
uses all 78 confirmed target boxes. Original input matches 46/78, standard and
protected large-policy Uformer each match 45/78, MSR matches 32/78 and protected
MSR 37/78. Precision on this crop-reviewed cohort is a lower bound. The separate
seven-frame exhaustive review shows Uformer reducing false-positive boxes from
6 to 4 at unchanged 3/7 recall. No method or threshold was retuned.

The [combined-artifact case comparison](experiments/combined-artifacts-cases-v1/README.md)
tests 11 fixed settings on both original-only AI all-three-artifact candidates,
with human-confirmed targets. Original input scores highest (S_ref 0.4036).
Most settings match 1/2 targets, none recover the second, and standard MSR loses
the first. This is a two-case development illustration with AI artifact tags,
not an independent combined-artifact benchmark.

## Components and ownership

| Component | Responsibility |
|---|---|
| `methods.py` | Public MSR/Uformer entry points and optional adaptation; lazy learned-backend import |
| `uformer_backend.py` | Strict checkpoint loading, cached evaluation model, resolved device and inference metadata |
| `tiling.py` | Native-resolution padded tiles and normalized overlap-add; independent of PyTorch |
| `highlights.py` | Input-only core mask, area gate, smooth feather and the shared blend |
| `checkpoints.py`, `prepare_uformer.py` | Explicit download/restore and checksum verification; inference never downloads |
| `inspection.py`, `inspect.py` | Shared-pipeline comparison and report rendering from saved outputs |
| `vendor/flare7k/` | Pinned author architecture, source manifest and S-Lab license |

The entry points compose these components. The model backend does not construct
highlight masks, the mask helper has no learned-model dependency, and the report
renderer reads saved outputs rather than reimplementing processing. No ball
boxes, labels or detector predictions enter either restoration method.

## Setup and weights

Run from the repository root:

```sh
uv sync --frozen --extra illumination
uv run --frozen --extra illumination python -m workspaces.illumination.prepare_uformer
```

Keep both optional extras when detector commands are also needed:
`uv sync --frozen --extra illumination --extra detector`.
MSR and its adaptation work without PyTorch. The shared dependency lock pins the
optional PyTorch/torchvision/timm/einops stack. A missing learned dependency or
checkpoint produces an explicit error; there is no identity placeholder fallback.

`models/flare7kpp-uformer.json` records the released checkpoint's download source,
archive/member hashes, weight hash, architecture and license. The checkpoint is
82,605,273 bytes with SHA-256
`75f0fc77ab43703c7a9c7876621f8a651d6ce3a0cfb7c6e2377b3c8e2331b0e2`.
These hashes were pinned after retrieving the file from the authors' official
HTTPS link and checking the ZIP member's CRC; no independent publisher checksum
was supplied. The `.pth` stays ignored under `models/pretrained/`. Existing files
with the wrong hash are rejected rather than overwritten. For an existing author
archive, pass `--archive <path>` to the preparation command.

## Uformer baseline

The author architecture is pinned at upstream revision
`d1fb66ecb3c75fb3f4bfa715c49ef9265892d56f`. Only the unused BasicSR registry
import/decorator and trailing whitespace were removed; an AST comparison verified
unchanged architecture operations after registry removal. Source/checksum details
and the retained license are in `vendor/flare7k/UPSTREAM.json` and `LICENSE`.

The network is instantiated with `img_size=512`, `img_ch=3`, `output_ch=6`; its
state dictionary is loaded strictly with `weights_only=True`. It runs in eval,
float32 and inference mode with gradients disabled. The first three sigmoid
channels are the restored RGB view, matching the authors' Flare7K++ flag behavior.
The additional legacy Flare7K light-source blend is not part of this baseline.
The model cache is keyed by checkpoint/manifest identity and resolved device;
checkpoint bytes are checked again on each public invocation.

The [official large-image script](https://github.com/ykdai/Flare7K/blob/d1fb66ecb3c75fb3f4bfa715c49ef9265892d56f/test_large.py)
resizes the short image side to 512. This implementation instead uses overlapping
native-resolution 512-pixel tiles with a 64-pixel overlap, reflected short-axis
padding (edge repetition for a one-pixel axis), normalized linear taper weights
and a final crop. It never rescales the image. Standard and adapted Uformer use
identical settings. This documented inference-policy departure preserves pixel
coordinates and ball size, but changes the model's image context; it is an
implementation setting, not an adaptation benefit. Tile assembly is tested with
identity predictions and known pixel locations.

`device: auto` resolves CUDA, then MPS, then CPU. Explicit unavailable devices
fail rather than silently switching. The actual device, package versions,
checkpoint identity, state-dictionary key, tiling and output policy are recorded
in each shared-pipeline run. No mixed-precision inference or automatic resizing
is introduced. A full 3840×2160 training-frame inference was verified on MPS.

## Shared highlight-protected blending

`highlights.py` derives a mask entirely from the original input. It thresholds
BT.709-weighted encoded RGB brightness, retains 8-connected components meeting a
relative-area gate, and feathers outward using a smoothstep of Euclidean distance.
Retained cores have protection exactly 1; far-away pixels have protection 0.
The component-size rule is intended to avoid classifying small bright features
as lamp cores; it does not guarantee correct ball/flare separation.

For input `I`, the standard method's RGB uint8 output `R`, protection mask `P`
and strength `a`, the shared helper computes:

```text
w = a * (1 - P)
output = round(clip((1 - w) * I + w * R, 0, 255))
```

The input is retained exactly inside protected cores. Outside those cores, blend
strength limits the baseline's changes. Blending uses float intermediates and one
final rounding step. Zero strength is exact identity. Baseline restoration still
runs and validates its dependencies; a zero blend is not a missing-model fallback.

Initial settings shared by both adaptations:

| Parameter | Default | Meaning |
|---|---:|---|
| `threshold` | 0.95 | Encoded-RGB brightness cutoff in [0,1] |
| `min_area_fraction` | 0.00005 | Minimum component area / native image area |
| `feather_fraction` | 0.005 | Outward transition radius / longest native image side |
| `strength` | 0.5 | Baseline contribution outside protected regions |

All values must be finite numeric values in [0,1]; feather fraction is limited to
[0,0.1]. Unknown keys are rejected. Any future tuning stays on training-side
examples under a recorded search plan, with easier controls as well as glare-heavy
cases. Lost saturated detail is not assumed recoverable.

## Configurations and inspection

| Arm | Config |
|---|---|
| Standard MSR | `configs/msr.yaml` |
| Adapted MSR | `configs/msr_adapted.yaml` |
| Standard Uformer | `configs/uformer.yaml` |
| Adapted Uformer | `configs/uformer_adapted.yaml` |

Within each pair, all baseline parameters or weights/tiling match exactly; the
adapted config adds only `highlight_blend`. View one training-side frame with:

```sh
uv run --frozen --extra illumination python -m workspaces.illumination.inspect \
  --input data/frames/seven100-v1/IMG_0416_f000011.png \
  --run-id illumination-check-v1
```

Open `runs/illumination/illumination-check-v1/index.html`. The report contains the
original image, mask, all four outputs, parameter/weight/runtime records and exact
blend/core-retention checks. Each arm runs through the canonical shared pipeline,
which now snapshots imported owner modules, vendored architecture/license,
checkpoint metadata and resolved learned-backend runtime. Existing run IDs are
never overwritten. The existing local integration report uses run ID
`implementation-smoke-v1`; it passed zero-difference blend checks for both methods.
Its one-frame elapsed times are diagnostics, not repeated runtime benchmarks.

For a selected reviewed frame manifest, use the existing shared processor:

```sh
uv run --frozen --extra illumination ece253 process \
  --config workspaces/illumination/configs/uformer_adapted.yaml \
  --frames <selected-frame-manifest.json> --run-id <new-run-id>
```

Use the already converted RGB inputs for HLG sources; the preprocessing methods
perform no additional HDR conversion. The `all-frames-v1` archive is available for
selection but has no new ball labels or artifact flags. Keep sessions 003/004
unassigned until their experimental roles are agreed.

## Verification and evaluation boundary

Tests cover native geometry, tile overlap/edges, input immutability, invalid
outputs, checkpoint tampering, exact core preservation, component-size gating,
smooth transitions, identity at zero blend, shared adaptation behavior and run
provenance. The standard MSR output was also compared with the pre-change function
on a native training frame and was pixel-identical. The learned baseline and both
adaptations were exercised on that full-resolution frame; no ground-truth labels
or detector predictions were read by the inspection command.

For detection scoring, use the verified Yuan Lin `finetune-a-v1` checkpoint,
and freeze that same model, class-0 mapping and inference/operating-threshold
settings for the original input and every preprocessing arm. It is a separate
model from the Uformer restoration checkpoint. The original seven100-v1 labels,
prior experiments and session boundaries are unchanged. The existing ten-frame
validation set remains exploratory. No detection improvement is claimed by these
implementation checks.

## Exploratory detection comparison

The first five-arm comparison with the configured COCO-pretrained YOLO11n is in
[`experiments/pretrained-validation-v1/`](experiments/pretrained-validation-v1/README.md).
On ten reviewed validation frames, original/MSR/adapted-MSR/Uformer/adapted-Uformer
match 5/4/5/5/5 reference balls at the previously frozen threshold. Adapted MSR
has the highest AP50 in that small set, while the original has the highest mean
confidence × IoU score. Uformer variants match the same frames as the original.
The per-frame gain/loss pair is close to matching/confidence cutoffs; no consistent
detection improvement is established. The plan, full metrics, independent recount
and saved overlays are retained. No processing parameters were changed after
seeing validation outcomes, and the fine-tuned checkpoint was not used.

The subsequent comparison with the verified shared fine-tuned model is in
[`experiments/finetuned-validation-v1/`](experiments/finetuned-validation-v1/README.md).
It reuses exactly the same processed PNGs and generates fresh predictions for
all five arms, with the fine-tuning plan's fixed confidence threshold of 0.25.
Original/MSR/adapted-MSR/Uformer/adapted-Uformer match 5/6/6/5/5 reference balls.
Adapted MSR has the highest S (0.3538); original input has the highest AP50
(0.5703). Both MSR gains come from the same frame crossing the confidence
threshold. The original-input metrics reproduce the earlier fine-tuned baseline,
and an independent recount agrees for every arm. These ten previously used
validation frames remain exploratory; no method settings changed.

New-frame target discovery is recorded in
[`experiments/artifact-candidates-v1/`](experiments/artifact-candidates-v1/README.md).
The frozen fine-tuned detector was run on 280 spaced frames from the 15 new
clips, followed by nine targeted neighbors. The unreviewed shortlist contains
eight candidate frames, four detected controls and four rejected examples, with
native crops, baseline overlays and temporal context. It includes apparent
flare distractions and visible weak/missed streaks; the local-contrast target
remains provisional because small scale and net structure also matter. No
preprocessing outcomes guided selection, no accuracy was scored, and sessions
003/004 retain their unassigned split.

The first full-frame comparison on the proposed glare example G1 and detected
control E3 is in
[`experiments/glare-pair-v1/`](experiments/glare-pair-v1/README.md).
With unchanged settings, standard Uformer lowers G1's flare-region confidence
from 0.4523 to 0.2450 while barely changing the control ball; visible broad flare
remains. MSR lowers G1's prediction to 0.1467, but in the control image raises
another flare prediction above threshold and adds boxes on small ground objects.
Both adapted versions make gentler changes and retain a G1 flare prediction
above threshold. All ten outputs and exact blend checks passed. These are
unreviewed two-image diagnostics, with no accuracy metrics or parameter tuning.

The subsequent [Uformer inference-scale audit](experiments/uformer-context-v1/README.md)
compares the existing native-tile policy with the pinned authors' large-image
scale/residual policy and a resize-only control. On G1 the reference path visibly
reduces the broad spectral flare and has no region prediction at the 0.05 floor;
the E3 ball remains detected at 0.749 (original 0.766). The protected reference
variant also stays below the G1 prediction floor. Both outputs match the upstream
oracle pixel for pixel. Default native outputs and original predictions reproduce
the prior run exactly; default configs are unchanged. The explicit backend option
is `inference_policy: upstream_large`; native tile parameters are omitted for
that policy because its short-side scale/segments are fixed by the reference.

The [16-frame illumination review batch](experiments/illumination-review-v1/README.md)
adds original examples from 16 clips across three visits, with a source-linked
review page, editable proposals and strict human-export validation. Two older
training-session examples are marked as development controls. New ball and issue
labels await human review; no reviewed negatives, evaluation split or accuracy
results are created by preparing the page.

The [all-frame pretrained baseline](experiments/allframes-pretrained-v1/README.md)
uses the non-fine-tuned COCO YOLO11n on every original archived frame before
labeling/task selection. It reuses the complete archive through verified
identity-only links, records a per-video prediction file, and prepares clip-sized
human-labeling packets. No fine-tuned checkpoint or restoration method is used
in that pass. Completion and exact coverage are recorded by its verifier.

The [30-frame illumination labeling shortlist](experiments/illumination-targets-v1/README.md)
provides a manageable next human-review batch from 14 clips in the two new visits.
It prioritizes actual ball targets near flare/haze or background lights, includes
mixed blur/contrast cases and retention controls, and separates four artifact
identity checks. The page opens original images with model proposals hidden and
links neighboring originals. No new human labels, session assignments or accuracy
claims are created; earlier per-video review drafts remain separate.

The subsequent [seven-reviewed-frame comparison](experiments/reviewed-seven-pretrained-v1/README.md)
imports the user's seven explicit reviews, with full-frame coverage confirmed,
and tests the same pretrained detector on original/MSR/native-Uformer/large-
Uformer inputs, protected variants and resize control. No arm recovers an
additional reference: original matches 1/7. Protected MSR retains that match
while reducing unmatched predictions from 13 to 7. Large-image Uformer reduces
colored flare in the selected context views but does not recover those balls.
All 56 outputs, baseline replay and 21 exact protected blends are verified.
These are selected development examples; unknown session roles stay unassigned.

The [same seven frames with fine-tuned YOLO](experiments/reviewed-seven-finetuned-v1/README.md)
reuse all 56 processed PNGs exactly and recompute only detector predictions.
Fine-tuned original input matches 3/7; protected large-image Uformer matches 4/7
with the same six unmatched detections, adding T01 without a lost match.
Both MSR versions add T03 but increase unmatched counts. Large-image Uformer
alone gains T01 and loses T06 at a small confidence-threshold crossing; blending
retains T06. The report preserves both models' different recorded thresholds and
also compares them at shared 0.25/0.05. These remain selected development results.

The [17-frame non-training comparison](experiments/reviewed-seventeen-finetuned-v1/README.md)
extends the large-image method to the ten earlier reviewed validation frames,
excluding all 90 fine-tuning training images. Protected large-image Uformer
matches 9/17 versus original input's 8/17; both match the same 5/10 in the older
cohort, so the net gain still comes only from T01. This selected three-visit set
does not establish broad improvement. Old labels lack exhaustive ball coverage,
so aggregate unmatched boxes cannot be treated as verified false positives.

The [100-frame AI review packet](experiments/broader100-review-v1/README.md)
adds originals from all 15 newer clips, with 50 frames per newer recording visit.
AI inspected the originals and drafted 78 ball boxes across 72 frames; 28 frames
remain ambiguous. The review order prioritizes 32 possible fine-tuned YOLO
failures, followed by 40 detected-ball controls and the ambiguity checks. These
are unconfirmed AI-reference diagnostics. Human approval and complete-frame
coverage remain explicit, earlier reviews are preserved, and no preprocessing or
accuracy evaluation has been run for this batch.

The user subsequently accepted all proposed ball boxes in those 72 images
unchanged and deferred the 28 uncertain originals. The packet's
`chat-confirmation.json` records that explicit approval; the separate reviewed
revision contains 78 selected-reference boxes. Artifact flags and complete-frame
ball coverage remain unconfirmed. The frozen preparation page and older reviews
are preserved, with no new session assignments or accuracy claims.
