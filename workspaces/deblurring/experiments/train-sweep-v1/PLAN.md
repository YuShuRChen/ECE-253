# train-sweep-v1 — bounded Wiener / Richardson–Lucy sweep (plan fixed 2026-11-17, before any sweep run)

Owner workspace: deblurring (Chi-Han Chiu). Follows the bounded recipe in
`docs/labbook/CLASSICAL_METHODS.md` §3 and the scoring rules in
`results/seven100-v1-review1/EVALUATION_PLAN.md`. Any change after the first sweep
run needs a new, dated plan.

## Data use

- **Tuning uses only the 90 training frames** of seven100-v1 (labels `seven100-v1-review1`).
- **Validation (10 frames) is touched once**, after the choice is frozen, with exactly
  the chosen setting per backend. Nothing is changed after seeing validation.
- Labels never reach the preprocessing function; they are used only for scoring.

## Settings (one-family trajectories around the current default)

Default for both backends: PSF length 7 px, angle 0°, pad 16.

| Backend | Family | Values tried (default in bold) | New runs |
|---|---|---|---|
| Wiener | PSF length (angle 0°) | 3, **7**, 11, 15 | 3 |
| Wiener | PSF angle (length 7) | **0°**, 45°, 90°, 135° | 3 |
| Wiener | λ | 0.001, **0.01**, 0.1 | 2 |
| RL | PSF length (angle 0°) | 3, **7**, 11, 15 | 3 |
| RL | PSF angle (length 7) | **0°**, 45°, 90°, 135° | 3 |
| RL | iterations | 5, 10, **20**, 40 | 3 |

Then one **combined** setting per backend: the best value of each family (by the rule
below) together, if it differs from every setting already run. Budget: Wiener ≤ 10,
RL ≤ 11 settings including the default — within the lab book's 12 per backend. ε and
padding stay at their defaults.

## Scoring and choice (training frames only)

- Detector, matching (one-to-one, IoU ≥ 0.5) and the **confidence threshold frozen in
  `results/seven100-v1-review1/scoring-record.json`** (chosen on identity/train) are
  unchanged.
- Identity reference: the identity arm of the scored `seven100-diag-v2` batch on the
  same 90 frames. Every sweep run must have the same code snapshot, model and
  detector settings as that batch or it is not scored.
- **Rank** by matched balls at the frozen threshold (recall); ties → higher train AP50 →
  lower mean preprocessing time → closer to the default.
- **Keep-identity rule:** if the best setting does not match more training balls than
  identity, the decision for that backend is "no deblurring"; its validation run is
  still reported for completeness.
- Report every setting's recall, AP50, precision (lower bound), median center error
  and mean preprocessing time, including failures.

## Limits

Single-session training data; frame-level blur tags are not labelled, so blurred and
sharp balls are pooled; 10 validation frames cannot establish a difference by
themselves. This sweep selects fixed global settings — it is not the adaptation.
