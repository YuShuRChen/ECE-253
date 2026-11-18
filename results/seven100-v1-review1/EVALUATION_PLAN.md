# Evaluation plan — seven100-v1-review1 (fixed before scoring, 2026-11-17)

Follows `docs/labbook/METRICS.md` and `docs/labbook/CLASSICAL_METHODS.md`. Written
before any prediction was scored against the reviewed labels; changes after
scoring require a new, dated plan.

## Inputs

- Labels: `seven100-v1-review1` (`data/manifests/seven100-v1-review1.json`):
  100 frames, one reviewed ball object each (97 visible, 3 partial), reviewed by
  Chi-Han Chiu, accepted unchanged. No second review; no ball-absent frames.
- Predictions: one run per arm — identity, MSR, CLAHE, Wiener, RL — with the
  committed fixed configs, all at one code commit, shared YOLO11n (class 32,
  imgsz 1280, conf 0.05, IoU 0.7). Arms must pass the paired checks (identical
  inputs, model, detector settings and code snapshot) or nothing is scored.

## Matching and metrics

- One-to-one greedy matching per frame, predictions in descending confidence,
  a match needs IoU ≥ 0.5 with an unmatched reference box.
- **Operating threshold:** the confidence that maximises F1 for the identity arm on
  the 90 training frames (ties → higher threshold). Frozen and applied unchanged to
  every arm and to validation. Validation never selects anything.
- **Recall@thr** = matched references / references (primary).
- **AP50** (all-point interpolated, predictions pooled per split, all confidences).
- **Precision@thr** — reported as a **lower bound**: only one selected ball per
  frame is labelled, so other real balls or look-alikes count as false positives.
- **FP/image is not reported** (requires fully labelled frames and reviewed negatives).
- **Matched IoU** and **center error** (native px and ÷ image diagonal) over matched
  pairs at the threshold, with coverage = matched pairs with a non-null reference
  center / references. Null reference centers are excluded, never imputed.
- Counts (references, matches, predictions) are reported with every rate.

## Limits stated with every result

Single reviewer; 10 validation frames from one other session (session, resolution
and SDR/HLG domain change together); fixed untuned method parameters; no
uncertainty intervals at this sample size beyond counts. This is not a final test set.
