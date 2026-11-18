# seven100-v1-review1 — first scores against human-reviewed labels

Scored under the [evaluation plan](EVALUATION_PLAN.md), which was fixed before scoring.
Labels: `seven100-v1-review1`, i.e. Chi-Han Chiu's single-reviewer acceptance of all
100 AI proposals, with no second review. Batch `seven100-diag-v2`: identity, MSR, CLAHE,
Wiener and RL with the committed fixed configs, all at code commit `b95dd64`, using the
shared YOLO11n.

| File | Content |
|---|---|
| `summary.csv` | per method × split: balls, kept boxes, matched, recall, precision lower bound, AP50, matched IoU, center coverage and error |
| `per-frame.csv` | per method × frame: matched, kept boxes, center error |
| `scoring-record.json` | threshold, label/run/prediction hashes, detector settings, commit |

## Checks

- All five arms passed the paired checks: identical inputs, model, detector
  settings and code snapshot, plus fresh outputs. A failing check stops scoring.
- **Independent recount:** a separate script with its own IoU and matching code
  reproduced every matched and kept-box count in `summary.csv` (10 of 10 method × split
  cells agree).

## Result

The threshold frozen on identity training frames is conf ≥ 0.058 (train F1 0.63).

| Method | Train balls found (of 90) | Train kept boxes | Validation balls found (of 10) |
|---|---:|---:|---:|
| identity | 43 | 46 | 5 |
| CLAHE | 39 | 43 | 6 |
| RL | 35 | 80 | 5 |
| MSR | 34 | 72 | 4 |
| Wiener | 32 | 69 | 5 |

- With the current untuned settings, **no method finds more training balls than
  identity**. MSR, Wiener and RL add many boxes that match no labelled ball, so their
  precision lower bound roughly halves.
- Deblurring gains 0 training balls that identity missed; it loses 11 (Wiener) and 8 (RL).
- Validation has 10 balls from one other session, so these counts span only 4–6 and
  cannot rank methods.
- Matched center errors stay around 2 native pixels for every method.

## Limits

Single reviewer, with no second review. One labelled ball per frame, so precision is a
lower bound and FP/image is not reported. Method parameters are untuned defaults. The
validation set is small and changes session, resolution and SDR/HLG domain together.
This is not a final test set.
