# Seven reviewed illumination examples — 2026-12-06

This paired development experiment tests the user's seven exported human reviews
with the non-fine-tuned COCO YOLO11n. The fixed population is T01, T02, T03, T04,
T06, T08 and T29, from five clips and two visits. The user confirmed whole-frame
ball coverage, rejected the other AI proposals and accepted the T06 visible
streak boundary beside the stationary background light. No label was changed.

The strict shared importer records the human export at
`data/annotations/illumination-targets-v1/review-1.json`. The source selection and
all unreviewed rows remain unchanged. The [dated plan](PLAN.md) permits this
selected development comparison, while imported global scoring eligibility
stays false and source sessions/splits stay unassigned. This is not a new test
set or a parameter-selection run.

## Observed results

No processing arm recovers an additional reviewed ball. Original input matches
only T04. Protected MSR retains T04 and reduces unmatched predictions from 13
to 7; standard MSR loses T04. Large-image Uformer retains T04 and reduces
unmatched predictions to 10. These are counts across seven fully reviewed
selected positive images at the same frozen threshold.

| Input | Matched balls | Unmatched predictions | AP50 | S |
| --- | ---: | ---: | ---: | ---: |
| Original | 1/7 | 13 | 0.0102 | 0.0083 |
| MSR | 0/7 | 4 | 0.0000 | 0.0000 |
| Protected MSR | 1/7 | 7 | 0.0204 | 0.0095 |
| Native Uformer | 1/7 | 13 | 0.0102 | 0.0082 |
| Protected native Uformer | 0/7 | 14 | 0.0095 | 0.0080 |
| Large-image Uformer | 1/7 | 10 | 0.0130 | 0.0091 |
| Protected large-image Uformer | 1/7 | 12 | 0.0110 | 0.0086 |
| Resize-only control | 1/7 | 11 | 0.0119 | 0.0092 |

In T04, standard MSR visibly desaturates the yellow ball/background, and has no
saved box overlapping the reference. Protected MSR retains the ball prediction
at confidence 0.0728 and IoU 0.909 (original confidence 0.0584). The original
already detects this ball, so this demonstrates preservation relative to MSR,
not recovery relative to original input. Protected native Uformer's T04 box
remains at IoU 0.996 but confidence falls to 0.0564, just below the fixed 0.0582
threshold; the lost count is a small threshold crossing, not disappearance of
the localized box.

The T01/T02 context strips show reduced colored flare with large-image Uformer,
while the visible yellow ball remains. Broad haze remains partly visible and
neither ball receives an overlapping saved box from pretrained YOLO. The resize-
only control leaves the colored flare visible. Blending reduces the image
changes and returns some flare appearance. T06's light-overlapping ball is
missed by every arm; image changes around it are modest. These observations
support a presentation about visual suppression, preservation and detector
limitations. They do not support a claim of recovered glare-impaired balls.

Verification passed for all 56 processed outputs: original predictions exactly
reproduce the archive baseline, native geometry and source/model/config hashes
agree, the independent match recount agrees, all 21 protected blends have zero
maximum pixel discrepancy, and protected cores retain original pixels exactly.

## Inspect the comparison

After completion, open `runs/illumination/reviewed-seven-pretrained-v1/index.html`.
Every reviewed frame appears across original, MSR, protected MSR, native Uformer,
protected native Uformer, large-image Uformer, protected large-image Uformer,
and a resize-only control. No result is omitted. The report reads saved outputs;
opening it never runs a model. No presentation file is edited.

Each frame has magnified raw ball/context comparison strips for manual slide
insertion, such as `T01-uformer-large-context.jpg` and `T06-msr-ball.jpg`.
The original lossless full-frame PNGs remain in their arm directories. Overlay
crops link to complete detection overlays: cyan is the human reference, green a
matched prediction and red an unmatched prediction at the frozen threshold.
Crops and human boxes are used only after full-frame processing/inference.

The standard/adapted pairs share all baseline settings; protected variants add
only the existing input-derived highlight mask and strength-0.5 blend. Large-
image Uformer uses the previously audited upstream policy, changing scale,
stitching and residual reconstruction together. Default workspace methods and
configs are not changed.

## Metrics and limits

All arms share pretrained checkpoint
`0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`,
class 32, image size 1280, saved confidence floor 0.05, NMS IoU 0.7, max 100 and
CPU detector inference. Uformer uses the pinned Flare7K++ checkpoint and recorded
MPS runtime. The operating confidence **0.058215562254190445** was selected
earlier on identity/training data and remains fixed here. It is not the 0.25
threshold used with the different fine-tuned checkpoint in earlier examples.

`summary.csv` and `per-frame.csv` record matches at IoU >= 0.5, recall, AP50,
confidence x IoU score S, localization, gains/losses and retained/unmatched boxes.
AP50 and S use predictions saved at the inference floor; fixed-threshold counts
can rank methods differently. Human full-frame coverage supports precision
within these selected positive images. There are no reviewed negative images,
so these counts do not establish a general negative-image false-alarm rate.

Only T06 has human-confirmed local illumination impairment. All seven have
scene glare and ball blur; several are correlated positions within a rally.
These selected frames cannot establish general improvement, a glare-specific
recall estimate, or independent final-test performance. T04's box was explicitly
accepted from a pretrained proposal, so its exact original overlap is not an
independent localization-quality check. T06's right boundary remains soft near
the light; preserve the user's visible-footprint convention.

Visual flare/haze changes are qualitative. There are no paired clean target
images, and pixel-change magnitude is not restoration quality. The report saves
`image-changes.csv` as modification diagnostics, and checks the declared protected
blend and exact lamp-core retention for every standard/adapted pair. Report
both recovered and lost detections and inspect full-frame distractions.

## Reproduction and verification

```sh
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/reviewed-seven-pretrained-v1/run.py
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/reviewed-seven-pretrained-v1/report.py
```

`run.py` refuses an existing output version. It uses canonical processing and
detection and records frozen input/label/model/config/code/plan hashes. Fresh
original predictions must reproduce the saved exhaustive pretrained baseline.
`report.py` verifies all outputs/native dimensions and paired identities, uses
the shared evaluator, independently recounts the seven reference matches, checks
all protected blends and writes `verification.json`. Library/single-observation
timings are provenance diagnostics, not repeated latency benchmarks. Full run
artifacts and human labels remain ignored by Git; no commit, upload or push is
part of this experiment.
