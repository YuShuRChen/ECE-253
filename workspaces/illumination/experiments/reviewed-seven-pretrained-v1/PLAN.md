# Seven human-reviewed originals — paired development comparison, 2026-12-06

Frozen before processing or scoring this batch. The user requested testing these
seven reviewed examples for presentation, accepted the T06 visible-streak box,
and confirmed full-frame inspection and rejection of non-ball model proposals.

## Population and labels

Use exactly the seven explicitly reviewed rows from the exported
`illumination-targets-v1-human-review.json`: T01, T02, T03, T04, T06, T08, T29.
Import with the existing strict human-review importer and retain export/import
hashes. All have one visible reference and explicit whole-frame coverage; no
AI proposal is promoted automatically. T05/T07 and other untouched rows stay
unreviewed. The user labels remain unchanged, including local impairment = true
only for T06. Soft boundaries near the T06 background light remain a limitation.

These seven frames come from five clips and two visits, with correlated pairs.
All source splits stay **unassigned**. This dated protocol authorizes this
descriptive development comparison against the imported human review; it does
not enable general scoring eligibility, assign a train/test split, or change
the seven100 protocol. No training, parameter selection or independent test claim.

## Frozen conditions

Use the complete original archived RGB views, with the existing SDR/HLG policy
and native dimensions. Process full frames with canonical shared processing and
owner implementations. No labels, artifact boxes or inspection crops enter any
method or detector. Human crops are used only for post-inference inspection.

Arms: original, MSR, protected MSR, native-tile Uformer, protected native-tile
Uformer, upstream-large Uformer, protected upstream-large Uformer, and the prior
resize-roundtrip control. Use existing configs/defaults unchanged; the large
variant is the already audited upstream scale/stitch/residual policy, changing
those operations together. Protection uses the existing input-only mask and
strength 0.5. No new restoration weights or parameters.

All arms use **COCO-pretrained YOLO11n**, checkpoint SHA-256
`0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`,
class 32, image size 1280, confidence floor 0.05, NMS IoU 0.7, max 100, CPU.
Operating confidence remains **0.058215562254190445**, previously selected on
identity/training data. Never choose a threshold or method using this batch.
Check fresh original predictions against the saved full-archive pretrained run.

## Outcomes

Apply canonical greedy one-to-one matching at IoU >= 0.5. Primary result is
matched references / seven at the fixed operating threshold, including gains
and losses by frame. Report AP50 from all saved predictions, matched IoU,
reference-match confidence, and mean confidence x IoU S with misses scoring
zero (using the saved floor, as in earlier workspace experiments). Report full
frame prediction counts and unmatched predictions on these seven reviewed
positive images; there are no reviewed negative images, so no general negative-
image false-alarm rate is estimated. Full-coverage labels allow precision within
this selected positive-image batch only.

Inspect original/processed full frames, ball crops, relevant flare/light context
and exact protected-blend/core-retention checks. Visible artifact reduction is
a qualitative observation: without clean target images, pixel-change magnitude
does not measure restoration quality. Inspect whether ball/streak appearance
is altered and whether new detections fall on distractions. Keep every frame
and every failed method in the report. Do not require a success image.

Record input/model/config/code/label/plan identities, native outputs, predictions
and actual runtime. Independently recount matches from saved boxes and verify
all hashes, dimensions, paired conditions and baseline reproduction. Single-
observation processing times are diagnostics, not a latency benchmark. Export
comparison images for manual slide insertion; do not edit the presentation.
