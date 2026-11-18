# Evaluation plan addendum 1 — secondary metrics (fixed 2026-11-17, before computing them)

Adds detector-sensitive and detector-independent metrics to
[EVALUATION_PLAN.md](EVALUATION_PLAN.md) for the same batch (`seven100-diag-v2`), labels
(`seven100-v1-review1`) and frozen threshold. Nothing in the original plan changes;
recall at the frozen threshold remains the primary metric. Definitions follow
`docs/labbook/METRICS.md`.

## 1. True-ball confidence (paired, detector-based)

- Per frame: `c` = the highest confidence among predictions with IoU ≥ 0.5 to the reviewed
  ball, over all predictions the detector kept (conf ≥ 0.05); `c = 0` if none.
- Per method × split: mean and median `c`; paired difference vs identity, Δ = mean(c_method − c_identity),
  with a 95% bootstrap CI (10,000 frame resamples, seed 253) and a two-sided paired
  sign-flip permutation p-value (10,000 permutations, seed 253).

## 2. Paired tests on the primary metric

- **McNemar exact test** (two-sided binomial on discordant frames) for balls gained vs lost
  relative to identity at the frozen threshold.
- **Recall difference** vs identity with a 95% bootstrap CI (same resampling and seed).
- Training p-values across the four methods are Holm-adjusted; validation (10 frames)
  is reported descriptively only.

## 3. Image effects in the reviewed ball box (detector-independent)

Use the tested `image_effects` helper (`scripts/build_labbook.py`) with the reviewed box as
the ROI and a 16-px ring, original frame vs processed frame:

- Δ luminance CNR (ROI vs ring) and Δ Lab colour distance (processed − original);
- ROI gradient-energy gain (processed / original);
- outside-box RGB MAE (how much the method changes the rest of the frame);
- ROI endpoint-fraction delta (pixels pushed to 0 or 255).

Report the median per method × split and the fraction of frames where CNR or Lab distance
increases. These are proxies and do not establish detection benefit by themselves.

## 4. Synthetic known-blur check (Wiener and RL only)

- 64 patches of 256 × 256 from training frames, positions drawn with seed 253, blurred with a
  known unit-sum linear PSF: lengths {7, 11, 15} × angles {0°, 45°, 90°}; no added noise.
- Restore with the committed default settings (7 px, 0°) and with the matched PSF.
- Report median PSNR gain over the blurred input; this tests the restoration itself, not
  detection, and uses no labels.

## Limits

Single reviewer, one labelled ball per frame, untuned settings, and a zero-shot COCO
detector; validation has 10 frames. Secondary metrics explain mechanisms and sensitivity;
they do not replace the primary comparison.
