# Fixed illumination comparison on 72 confirmed images

Completed December 6, 2026. All 72 accepted images and all 78 confirmed target
boxes were retained, across 15 clips in two development visits. The 28 unresolved
originals remain excluded and unreviewed. The user clarified that they inspected
target crops, not every visible ball in each full frame. The approved target
boxes, source images, artifact flags and split roles remain unchanged.

| Input | Matched / 78 | Reference recall | Precision lower bound | S_ref | Gained / lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 46 | 59.0% | 44.7% | 0.429 | 0 / 0 |
| MSR | 32 | 41.0% | 20.1% | 0.235 | 2 / 16 |
| Protected MSR | 37 | 47.4% | 30.6% | 0.302 | 1 / 10 |
| Large-policy Uformer | 45 | 57.7% | 48.4% | 0.370 | 0 / 1 |
| Protected large-policy Uformer | 45 | 57.7% | 45.9% | 0.396 | 0 / 1 |
| Resize-only control | 41 | 52.6% | 48.2% | 0.335 | 0 / 5 |

No preprocessing arm exceeds original reference recall on this batch. MSR
recovers some targets but loses more original matches. Uformer retains nearly
all reference matches while producing fewer predictions. Its precision against
known references is higher, but incomplete full-frame coverage prevents calling
all removed predictions wrong. Protection improves MSR relative to standard MSR
but does not outperform the original. Protected Uformer adds no matches here.

Precision lower bound means matched confirmed boxes divided by all predictions
retained at confidence 0.25. Unmatched predictions may be other real balls,
duplicates or errors. Reference recall covers the 78 approved targets rather
than every ball in each full frame. S_ref averages one-to-one matched confidence
times IoU per approved target at the saved 0.05 confidence floor. Subthreshold
boxes can contribute. These selected, correlated development images do not
establish an independent test or an isolated glare/low-light effect. Many boxes
were accepted unchanged from original-detector proposals, which can favor
original-box geometry.

The separate seven-image exhaustive review supports stricter precision:
original 3/7 matched with 6 false-positive boxes (33.3% precision), large-policy
Uformer 3/7 with 4 (42.9%), protected Uformer 4/7 with 6 (40.0%). These earlier
selected examples are not pooled with the 72-image precision lower bound.

See `PLAN.md`, `PRECISION_ADDENDUM.md` and `coverage-clarification.json` for the
scoring boundary and the user-requested precision addition during execution.
`summary.csv`, `per-reference.csv`, `groups.csv` and `matching-check.csv` retain
all outcomes. `earlier-seven-precision.csv` keeps the exhaustive cohort separate.
`record.json` and `verification.json` pin inputs, model, settings, code and
outputs. All 432 native processing outputs passed hash/geometry checks, fresh
original predictions exactly replay the saved 100-image baseline, and canonical
greedy counts agree with independent maximum-matching counts in every case.

Open `runs/illumination/reviewed-72-finetuned-v1/index.html` for paired crops and
links to every full processed image. Crops never enter preprocessing or detection.
Native-tile Uformer is not rerun: this comparison uses the large-policy version
shown in the presentation, with existing fixed settings and the same fine-tuned
YOLO11n at size 1280, confidence 0.25 and matching IoU 0.5. No training or tuning.

Run `run.py` only in a fresh checkout without this output ID. It refuses to
overwrite prior inference. Rebuild the report from saved outputs with `report.py`.
Use the project's uv detector/illumination environment. The original inference
snapshot retains its initial evaluator; `report-source/` records the final
evaluator and precision addendum actually used for reporting. Four offline
evaluation tests pass, and the extended evaluator reproduces the earlier
single-reference scores and match counts on all six shared arms.
