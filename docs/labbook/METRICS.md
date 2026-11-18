---
title: "Metrics — Evaluation Plan"
lang: en
---

[Lab book](LABBOOK.md) · [Classical parameter tuning](CLASSICAL_METHODS.md).

Scoring of the current batch against the human-reviewed labels follows `results/seven100-v1-review1/EVALUATION_PLAN.md` and the definitions below; results will be written to that folder. FP/image is not reported there: frames are labelled positives only.

| Metric | Definition / direction | Required control or limitation |
|---|---|---|
| Precision, recall, AP50 | One-to-one matches against reviewed objects; higher is preferable | Frozen detector and common threshold/matching rule; report counts and uncertainty |
| FP/image | Unmatched detections per fully labeled image; lower is preferable | Add reviewed negatives and label all relevant scene objects; selected positives alone are insufficient |
| Box IoU | Intersection/union of matched boxes | Report matched count and missed targets; missing boxes are not confidence zero |
| Center error | Native-pixel distance to a reliable streak midpoint | Report coverage; separate axis-midpoint and approximate footprint references; exclude null centers |
| Box-area ratio | Predicted/reference box area | Interpret with IoU and visible-streak ambiguity |
| Synthetic RMSE / PSNR / SSIM | Compare with an aligned clean reference | Synthetic or genuinely paired data only; unavailable for unpaired real footage |
| Reblur RMSE | Compare documented forward-PSF convolution of restored RGB with observed RGB in a fixed ROI | Lower means model consistency, not necessarily better detection; state PSF and uint8/float domain |
| Luminance CNR | Absolute ROI/ring mean-gray difference divided by square root of summed variances | Near-zero variance is undefined; increased separation may reflect artifacts |
| Lab separation | Distance between regional mean Lab colors | State Lab conversion; increased distance alone does not establish benefit |
| ROI/ring gradient gain | Processed/raw squared Sobel energy | Fixed ROI, ring and derivative halo; noise/ringing can increase energy |
| Outside-box MAE | Mean absolute processed/raw RGB change outside the evaluation ROI | Preservation proxy, not clean-reference restoration quality |
| Endpoint occupancy | Fractions with any RGB channel exactly 0 or 255, before/after and their difference | Not a count of clipped intermediate floating-point values |
| Runtime / memory | Repeated preprocessing plus detector p50/p95 and peak memory | Fixed CPU, threads, warm-up, I/O and native resolution; report each input domain separately |

Evaluation ROIs come from reviewed labels and must never guide held-out processing. Use the same ROI and 16-native-pixel ring across paired settings, with a one-pixel derivative halo. Undefined values remain missing.

For parameter trajectories, follow **parameter → fixed controls → task outcome → damage/cost → decision**. Start with synthetic controls and a bounded training-data search. Freeze the chosen settings before the ten-frame validation partition. A proxy, confidence increase or lower residual alone cannot justify a winner.

Every result row should record dataset version, split/session, method/config hash, parameter tuple, detector checkpoint/config hash, label revision, counts, task metrics, localization coverage, image-effect metrics, cost, failures and decision. The existing metric helper functions have numerical tests; they are not completed experiments on the current batch.
