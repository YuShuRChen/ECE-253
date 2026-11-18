# First standard preprocessing baselines

## Scope

Identity, MSR, Wiener and luminance CLAHE operate on exactly the same 55 unlabeled
SDR pilot development frames, with one shared COCO-pretrained YOLO11n detector.
These frames belong to one pilot session; no held-out generalization is claimed.
The three new HLG HDR clips remain unassigned and outside this development run.

The three method owners retain responsibility for reviewing/extending the seed
implementations in their own directories. Uformer and decorrelation remain
pending. Standard Richardson–Lucy was implemented after this run (see
`workspaces/deblurring/README.md`) and is not included in its results. This experiment does not implement proposed adaptations or train a model.

## Predeclared parameters

See [the experiment plan](plans/2026-11-17-update-baselines.md) and the three
workspace YAMLs. MSR uses sigma 5/15/45 at native resolution and a common RGB
percentile output map; it is not MSRCR. Wiener uses a specified 7-pixel horizontal
PSF, regularization 0.01 and reflection padding. CLAHE changes only encoded uint8
Lab luminance with clip limit 2.0 and 8x8 tiles.

The parameters are deliberately explicit fixed diagnostics. No labeled validation
set exists yet, and no hyperparameter search is performed. The same resolution,
confidence, NMS, class mapping and checkpoint are used for every detector run.

MSR follows the multiscale log-ratio formulation described by Jobson et al. (1997)
in the proposal bibliography. OpenCV references:
[CLAHE](https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html),
[linear-motion Wiener restoration](https://docs.opencv.org/4.x/d1/dfd/tutorial_motion_deblur_filter.html).

## Reproduce

After `make bootstrap`, `make data-restore`, `make frames`, and `make model-prepare`:

```sh
uv run --frozen --extra detector python scripts/run_development_baselines.py \
  --batch my-new-development-batch
```

Use a fresh batch ID. No run directory is overwritten. Code/config/lockfile hashes
and copies are stored with each run. Changes while processing or between
processing and inference are rejected. Uncommitted source runs are flagged dirty;
the copied source files preserve their exact implementations.

The output report is `output/diagnostics/<batch>/index.html`, with a CSV summary,
all frame-paired prediction counts, diagnostic metadata and a preview sheet.
The paired-summary check rejects differing source frames, stale outputs,
checkpoint/settings mismatches and inconsistent source snapshots.

## Interpretation

- A prediction is not a true positive until checked against reviewed ground truth.
- More predictions may mean more false positives. Confidence is not task accuracy.
- Counts/confidence describe this unlabeled development run; do not call them AP,
  recall, precision or proof that enhancement helps.
- Preview representatives are selected by temporal middle sampled frame per
  source video, independent of detector results. Previews are resized only for
  display; processing/inference inputs preserve their documented geometry.
- Processing and library timing fields are single-pass observations, not a
  reproduced end-to-end speed benchmark or real-time performance claim.

Next, manually review annotations, quantify detector failures, and decide whether
one common detector needs fine-tuning before making standard/adapted comparisons.
