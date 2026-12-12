# Common center-location comparison

This post-hoc analysis rescores the existing fine-tuned-YOLO predictions for
both external cohorts. No inference, processing, training, exclusions or
parameter changes were performed. The older IoU/AP results and Rochester point
records remain unchanged.

The same primary prediction is used in both datasets: the highest-confidence
ball box at confidence >= 0.25, selected without the reference. A hit places its
center within **0.75% of the distributed image diagonal** of the reference.
Roboflow uses each published box midpoint; Rochester supplies center/presence
labels. This gives 6.79-pixel and 16.52-pixel tolerances, respectively. It does
not reverse Roboflow's aspect-ratio stretching or equalize the source populations.

Center error is saved in pixels and percent of diagonal. The report uses the
**median over all visible frames with a primary prediction**, including wrong
locations, and gives that population size `n`. Means are also saved. An
abstention has no defined error and remains a recall miss; it is never assigned
zero error. Conditional error must be read with recall and prediction coverage.

| Cohort / input | Hits / visible | Center recall | Median error (% diagonal) | Error population n |
| --- | ---: | ---: | ---: | ---: |
| Roboflow / original | 17 / 83 | 20.5% | 0.104 | 18 |
| Roboflow / robust decorrelation | 18 / 83 | 21.7% | 0.145 | 23 |
| Rochester / original | 39 / 359 | 10.9% | 0.268 | 43 |
| Rochester / robust decorrelation | 50 / 359 | 13.9% | 0.292 | 55 |

Robust decorrelation retains every original center hit, adding one Roboflow
target and eleven Rochester targets. Its point precision changes from 94.4%
to 78.3% on Roboflow and 90.7% to 90.9% on Rochester. Higher conditional median
error accompanies those coverage changes. The method with highest recall,
standard decorrelation, also has much larger center errors and flags all 41
publisher-absent Rochester frames. These findings support dataset-dependent
tradeoffs, rather than a universal winner or a claim of improved physical
localization accuracy.

## Reproduce

`PLAN.md` states the post-hoc protocol. `run.py` applies one geometry-general
scorer to both cohorts and reuses the frozen Rochester summary-count function.
It checks saved prediction/model/configuration identities and reproduces all
6,000 historical Rochester frame scores and summaries exactly. It then writes
30 summary rows, 7,245 local per-frame scores and the common report table.

```sh
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/common-center-v1/run.py
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/common-center-v1/verify.py
```

This requires the saved prediction files and source manifests listed by checksum
in `record.json`, plus the same checkpoint for identity verification. It refuses
to overwrite an existing `runs/external/common-center-v1/`. Per-frame records
stay in that ignored folder; the compact `summary.csv` and `record.json` are
retained with the report. The common table can be regenerated from `summary.csv`
through its `table_lines` formatter without rescoring or inference.

The evaluation contains 83 Roboflow references and 359 visible Rochester
references in 400 uniformly sampled frames (41 publisher-absent). Adjacent/source
frames are correlated. The common metric is a retrospective comparison of fixed
predictions, not a new blind validation or an exhaustive full-scene annotation
audit. Counts are never pooled across datasets.
