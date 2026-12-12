# External comparison: Roboflow Pickleball Detector v6

Protocol recorded December 11, 2026, before downloading/scoring external images.
Status: awaiting the licensed dataset export; no external results exist yet.

## Data and scope

Use the exact dataset proposed in the project: Pickleball Detector v6 by
`pickleball ball detection`, generated May 17, 2025, CC BY 4.0:
https://universe.roboflow.com/pickleball-ball-detection/pickleball-detector/dataset/6

The source page lists 2,736 training, 217 validation and 83 test images. It
auto-orients and stretches images to 640 x 640, and applies brightness/exposure
augmentation to training examples. Download the YOLO-format export through the
publisher's normal authenticated download. Never store download keys in Git.
Keep the export locally under ignored `data/external/` and pin its SHA-256.

Use the full provided test split, with no selection using predictions or
preprocessing outcomes. Before inference, exclude test images whose decoded RGB
is identical to train/validation or to an earlier test image, or whose Roboflow
original-file stem also occurs in train/validation. Record every exclusion.
Check all box coordinates and classes, file/pixel hashes and dimensions. Keep
near-duplicate/adjacent-frame dependence as a limitation; do not claim a new
session-independent test. Inspect the generated full-frame/box audit images.

Use the publisher's ball annotations without silently relabeling them. Report
precision/AP against published annotations, not verified full-frame false-alarm
rates. This is an external processed-pickleball transfer check; it does not
isolate glare, low light, motion blur, or native-resolution performance.

## Frozen comparison

Primary detector: the existing original-image fine-tuned YOLO11n, checkpoint
SHA-256 `270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`.
Keep input size 1280, saved confidence floor 0.05, operating confidence 0.25,
NMS IoU 0.7, at most 100 predictions and matching IoU 0.5. No training,
threshold selection, kernel selection, or tuning on external labels.

Run all 15 fixed inputs: original, standard/protected MSR, large-policy
standard/protected Uformer, resize-only control, standard/ROI Wiener,
standard/ROI RL, standard/adapted CLAHE, standard/robust decorrelation, and the
existing CLAHE-then-decorrelation composition. Use existing canonical methods,
configs and the same input-only pretrained ROI proposer. The source raster
remains 640 x 640; native-pixel scales are not retuned to this resolution.

Reuse canonical one-to-one matching and the 72-image multi-reference evaluator.
Report reference count, matches/recall, annotation-based precision, prediction
count, reference-dependent AP50 and S_ref. S_ref is not a false-alarm penalty.
Retain every method, including failures. Keep these results separate from our
collected-data cohorts and mark this as a post-submission report extension.

## Commands

```sh
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/run.py audit \
  --archive data/external/pickleball-detector-v6.zip
# Inspect data/external/roboflow-v6-test-v1/audit-*.jpg before running.
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/run.py run
```

`audit` refuses malformed labels, unexpected class names, a non-83-image test
export, or an existing output directory. `run` requires the audited manifest,
freezes its hash/configs/evaluator before inference, records per-image outputs,
and refuses to overwrite an earlier run. Results are only added to the report
after completing and verifying the comparison.
