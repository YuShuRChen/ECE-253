# best-settings-v1 — best configuration per method

Produced under [EVALUATION_PLAN_ADDENDUM_2](../seven100-v1-review1/EVALUATION_PLAN_ADDENDUM_2.md),
which was fixed before any sweep was scored, by `analysis/best_settings.py`. Each run passed the
paired check against the identity run (same code snapshot, model and detector settings).

## Selection on the 90 training frames

**S** is the mean over the training frames of *conf × IoU* for the best detection overlapping the
reviewed ball (IoU ≥ 0.5), counting 0 when the ball is missed. The best config is the one with the
highest S; one combined setting per method was also run.

| Method | Configurations scored | Best config | S default → best (original 0.122) | Balls found default → best (original 43/90) |
|---|---|---|---|---|
| MSR | 5 + 1 combined | σ {10, 30, 90}, percentiles (0.5, 99.5) | 0.081 → 0.099 | 34 → 37 |
| CLAHE | 6 + 1 combined | clip 1, tiles 16×16 | 0.115 → 0.123 | 39 → 41 |
| Wiener | 9 + 1 combined | kernel 11 px | 0.108 → 0.130 | 32 → 40 (115 extra boxes) |
| RL | 10 + 1 combined | kernel angle 45° | 0.116 → 0.122 | 35 → 43 |

The training scores are **selection-biased**: they come from the frames the selection used. Per-setting
tables are in `workspaces/<workspace>/experiments/train-sweep-v1/<method>-train-results.csv`.

## Validation (10 frames, run once after selection)

| Method | Balls found (original 5/10) | ΔS vs original [95% CI] | Verdict |
|---|---|---|---|
| CLAHE | 5 | +0.006 [−0.006, 0.018] | no clear difference |
| MSR | 5 | −0.057 [−0.114, −0.010] | worse |
| RL | 5 | −0.101 [−0.193, −0.018] | worse |
| Wiener | 2 | −0.130 [−0.242, −0.034] | worse |

- Only CLAHE's best config holds up on validation.
- **Likely reason for the deblurring drop:** kernel lengths were tuned in pixels on 4K training frames,
  while validation frames are 1080p. A streak there spans about half as many pixels, so the tuned kernel
  is roughly twice too long. This is an explanation, not yet tested; a resolution-relative kernel is the
  next step.
- Validation also changes session and SDR/HLG input at the same time. Ten frames cannot separate these
  causes, and the CIs are wide.

Files: `summary.csv` (selection and validation), `validation.csv` (identity / default / best per method).
