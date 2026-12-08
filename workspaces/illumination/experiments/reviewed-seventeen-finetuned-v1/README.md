# All available reviewed non-training frames — 2026-12-06

Protected large-image Uformer matches **9/17** reviewed reference balls, compared
with original input's **8/17**. The extra match remains T01 from the seven-frame
development batch. On the additional ten earlier validation frames, both methods
match the same five references. This broader check does not provide a second
recovery or establish a general improvement.

| Input | Earlier validation | New reviewed examples | Pooled recall | Reference AP50 |
| --- | ---: | ---: | ---: | ---: |
| Original | 5/10 | 3/7 | 8/17 (47.1%) | 0.4825 |
| Large-image Uformer | 5/10 | 3/7 | 8/17 (47.1%) | 0.5091 |
| Protected large-image Uformer | 5/10 | 4/7 | 9/17 (52.9%) | 0.5181 |
| Resize-only control | 5/10 | 3/7 | 8/17 (47.1%) | 0.4600 |

The protected method gains one reference and loses none; the unprotected method
gains T01 and loses T06 at a near-threshold confidence change. Recall increases
by **5.9 percentage points** in the pooled set. The original seventeen-frame
predictions reproduce both earlier fine-tuned baselines exactly. All 68 newly
processed full-frame outputs passed input/output/model/config identity, native
geometry and independent reference-match recount checks.

## Why this is the available evaluation population

The project contains 107 reviewed frames: 100 in seven100-v1-review1 plus seven
new user reviews. Ninety of the original 100 trained the fine-tuned detector;
including them as new test images would mix training fit with evaluation. The
remaining 17 come from eight clips and three visits. The earlier ten remain
validation; the user's seven remain unassigned. No source session or label role
is changed. There is one human review per frame, with different reviewers for
the older and newer batches; no independent second review of this pooled set.

The ten older frames label one selected reference per image, without exhaustive
all-ball coverage or reviewed artifact flags. Thus reference recall/AP50 follow
the existing selected-reference protocol. Aggregate unmatched boxes are not
verified false positives, and precision is only a lower bound. Do not extend the
seven-frame whole-frame false-positive counts to all seventeen. Only T06 has a
human-confirmed local illumination issue; this is not a glare-only benchmark.

These cases were already used in validation/development and include correlated
neighbors. They are not an independent final test. The original archive contains
4,352 frames, but the unreviewed frames cannot support accuracy metrics simply
by counting model predictions. A broader study needs a fixed representative
human-reviewed sample from the new clips, including clear images and reviewed
ball-absent examples rather than only detector failures or method successes.
Sample and record clip/session grouping before inspecting processed outcomes.

## Protocol and inspection

The [dated plan](PLAN.md) preceded this new run. All arms use the same verified
fine-tuned YOLO11n, class 0, image size 1280, saved confidence floor 0.05,
NMS IoU 0.7, max 100 and CPU. Operating confidence stays 0.25; match IoU >= 0.5.
Methods/configs/weights are unchanged. Full native original RGB frames enter
processing and inference. Labels/crops never guide either operation. No training,
parameter search, new human approval or presentation edit occurs.

Open `runs/illumination/reviewed-seventeen-finetuned-v1/index.html` for pooled and
separate-cohort results. `summary.csv` includes all metrics under the reference
protocol; `per-frame.csv` contains gains/losses. `record.json` pins both human
label sources, code/config/model/plan and all processed outputs. `verification.json`
records the independent recount, original replay and training-frame exclusion.

```sh
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/reviewed-seventeen-finetuned-v1/run.py
```

The runner refuses existing output versions. Bulk images, merged human references
and saved predictions remain ignored under `runs/`; no upload, commit or push.
