# External public-data comparison

Completed December 11, 2026, as an extension after the earlier PDF submission.
The pre-download `PLAN.md` remains frozen, including its historical pending
status. Its hash, the inference runner, model and exact method configurations
were recorded before processing. No external training or tuning was performed.

## Data

Source: [Roboflow Pickleball Detector v6](https://universe.roboflow.com/pickleball-ball-detection/pickleball-detector/dataset/6),
provided by `pickleball ball detection`, licensed CC BY 4.0.
The YOLOv11 export contains 2,736 training, 217 validation and 83 test images.
We use all 83 test images and their 83 published ball boxes. None met the
predeclared pixel-duplicate or original-file-stem exclusions. All 3,036 images
and annotation coordinates were checked, and all seven test audit sheets were
visually inspected. This is not an independent reannotation or a certification
of exhaustive full-frame ball coverage.

The original export is kept outside Git at
`data/external/pickleball-detector-v6.zip` (172,620,358 bytes), SHA-256:
`1fc9e6531dff49c9a3524dfc5adde1b5ff9338648cd1ab685102f661c8703eef`.
`data/external/roboflow-v6-test-v1/manifest.json` pins the decoded input views,
boxes, file identities and audit. `dataset-audit.json` retains the compact
audit, source-recording overlap and manifest checksum in Git.

Images are already stretched to 640 x 640, with median box dimensions 4.5 x 8
pixels. Many views are correlated daytime broadcast frames. Source recordings
cross the publisher's partitions, although we never use its train/validation
images for model fitting or parameter selection. Do not pool this cohort with
our native-resolution smartphone results or treat it as an artifact-stratified
or session-independent benchmark.

## Results and verification

The same original-image fine-tuned YOLO11n scores all 15 fixed input methods.
Original input finds 15/83 targets (18.1% recall), with 75.0% precision against
published annotations and AP50 0.1703. No method exceeds original recall.
Uformer retains the same 15 target matches, with AP50 0.1758. Robust decorrelation
also retains those 15 and raises S_ref from 0.0830 to 0.0940, while predictions
increase from 20 to 27 and annotation-based precision falls to 55.6%.

All methods, including failures, are in `summary.csv`; `per-reference.csv` and
`paired-changes.csv` preserve recoveries and losses. `record.json` pins source
code, exact configs, checkpoints and predictions. `verification.json` records
all 1,245 native outputs verified for input/output hashes and geometry, one
unchanged detector across arms, and every numerical metric recomputed from the
saved predictions. No statistical superiority is claimed from small AP changes.

## Reproduce

Download the licensed v6 YOLOv11 ZIP through the publisher's normal download
flow, which currently requires a free Roboflow login. Place it at the path
above and verify the recorded SHA-256. Keep the existing fine-tuned detector
and Uformer weights at their project locations; see `models/README.md`.
In a fresh checkout with the project environment and no existing output ID:

```sh
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/run.py audit \
  --archive data/external/pickleball-detector-v6.zip
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/run.py run
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/report.py
```

The inference runner refuses overwrites. The last command verifies saved runs
and generates the report table without inference. The ordinary PDF build uses
the tracked table and needs no dataset/model download. New runs record their
own source identities; compare source/config hashes with the recorded run rather
than assuming equal Git branch names imply the same implementation.

## Additional native-resolution cohort

The [Rochester comparison](rochester/RESULTS.md) evaluates the same 15 fixed
configurations and fine-tuned detector on 400 native 1080p frames, sampled at
one frame per second. Its published labels are centers and presence flags, so
it uses a separate point-location contract and is not pooled with this
box-IoU/AP comparison. The standalone results remain separately recorded. See
the [download audit and reproduction steps](rochester/README.md).

The later [common-center rescore](common-center-v1/README.md) applies the same
normalized location-recall rule to both saved cohorts and adds median/mean center
error with prediction coverage. Those results are now included alongside the
unchanged IoU/AP table in the report PDF.
