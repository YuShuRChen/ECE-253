# Evaluation plan addendum 2 — best setting per method (fixed 2026-11-18, before any sweep is scored)

Applies to all four running methods. It **replaces the ranking rule** in
`workspaces/deblurring/experiments/train-sweep-v1/PLAN.md`; that sweep's 19 runs exist but
had not been scored when this was written. Uformer and decorrelation are not implemented
and are not swept.

## Selection score (training frames only)

For each training frame, take the prediction with the highest confidence among those with
IoU ≥ 0.5 to the reviewed ball. Its confidence is *c* and its IoU is *u*. If there is none,
the frame scores 0. The frame score is *c · u*, and the method score is

**S = mean over the 90 training frames of c · u**

This rewards finding the ball, finding it confidently and localising it well. It uses all
predictions the detector keeps (conf ≥ 0.05), so it does not depend on the frozen threshold.

**Rank** by S; ties → more balls matched at the frozen threshold → fewer parameters changed
from the default. The selected setting is marked ★.

## Settings

One knob at a time around the committed default, then one **combined** setting made of each
family's best value if it is not already among the runs.

| Method | Families (default in bold) |
|---|---|
| Wiener | PSF length 3 / **7** / 11 / 15; angle **0** / 45 / 90 / 135°; λ 0.001 / **0.01** / 0.1 (existing runs) |
| RL | PSF length 3 / **7** / 11 / 15; angle **0** / 45 / 90 / 135°; iterations 5 / 10 / **20** / 40 (existing runs) |
| MSR | σ ×0.5 / **{5, 15, 45}** / ×2; output percentiles (0.5, 99.5) / **(1, 99)** / (2, 98) |
| CLAHE | clip 1 / **2** / 4 / 8; tile grid 4 / **8** / 16 |

## Reporting

- Train scores of ★ are **selection-biased** and labelled "selected on train".
- Validation (10 frames) is run **once** with ★ only, then compared with identity and the default.
  Nothing is changed after seeing validation.
- **Every result is reported**, including settings and methods that do worse than identity.
  For each ★ on validation, report Δ recall and Δ S against identity, each with a 95% bootstrap CI
  (seed 253). The verdict is "worse", "better" or "no clear difference" depending on whether
  the CI excludes 0.
- Recall at the frozen threshold, precision lower bound and center error are still reported.

## Limits

The detector is zero-shot. A global setting cannot adapt to each ball. With 10 validation
frames, most verdicts will be "no clear difference".
