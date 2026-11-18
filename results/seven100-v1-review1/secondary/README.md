# Secondary metrics — seven100-diag-v2 vs seven100-v1-review1

Computed under [EVALUATION_PLAN_ADDENDUM_1](../EVALUATION_PLAN_ADDENDUM_1.md), which was fixed
before computing, by `analysis/secondary_metrics.py` (tests: `tests/test_secondary_metrics.py`).
Seed 253, 10,000 resamples. Recall at the frozen threshold remains the primary metric.

**Cross-checks:**
- The McNemar gained and lost counts equal `reports/project-update/data/paired-outcomes.csv`.
- The frames where identity's ball is detected at any confidence equal its matched count.
- The synthetic default and matched rows are identical where the default PSF is the true one.

## Paired tests on training frames (90; Holm-adjusted over four methods)

| Method | Δ true-ball confidence [95% CI] | perm. p (Holm) | gained / lost | McNemar p (Holm) |
|---|---|---|---|---|
| MSR | −0.064 [−0.098, −0.033] | 0.0004 | 3 / 12 | 0.070 |
| CLAHE | −0.020 [−0.035, −0.006] | 0.018 | 1 / 5 | 0.22 |
| Wiener | −0.024 [−0.054, 0.000] | 0.19 | 0 / 11 | **0.004** |
| RL | −0.014 [−0.040, 0.008] | 0.30 | 0 / 8 | **0.023** |

- Wiener and RL lose balls significantly (no ball is ever gained). MSR clearly lowers the
  detector's confidence on the true ball. CLAHE's losses are small and not significant on the primary metric.
- Validation (10 frames) is descriptive only: no difference there is distinguishable.

## Image effects inside the reviewed ball box (16-px ring)

| Method (train) | ball/ring CNR up | Lab separation up | median outside-box change (RGB MAE) |
|---|---|---|---|
| MSR | 4 / 90 | 54 / 90 | 67.1 |
| CLAHE | **70 / 90** | **87 / 90** | 17.2 |
| Wiener | 0 / 90 | 9 / 90 | 4.3 |
| RL | 0 / 90 | 47 / 90 | 2.4 |

- **CLAHE does what it is designed to do:** the ball stands out more from its surroundings in most
  frames. Yet the zero-shot detector still finds slightly fewer balls. The contrast gain
  does not reach a detector that was never trained on pickleballs.
- **MSR rewrites the whole frame** (median outside-box change of 67 grey levels) and lowers ball
  contrast in 86 of 90 frames. That fits its drop in confidence.
- **Wiener and RL never raise ball contrast** with the default 7 px horizontal PSF.

## Synthetic known blur (64 training patches, no labels)

- **RL with the matched PSF** improves every patch: median +2.2 to +3.8 dB.
- **Wiener with the matched PSF** gains less (−0.8 to +2.3 dB) at λ = 0.01.
- **With the default 7 px horizontal PSF**, any other true blur direction or length makes both
  methods worse: down to −8.6 dB for Wiener and −4.8 dB for RL at 90°.
- The implementation can restore. **A single global PSF guess is what fails**, which supports the
  planned per-ball PSF selection (the adaptation) and the running sweep.

## Limits

Single reviewer and one labelled ball per frame. Untuned settings and a zero-shot COCO detector.
Image metrics are proxies, and the synthetic test has no noise or real ball streaks.
