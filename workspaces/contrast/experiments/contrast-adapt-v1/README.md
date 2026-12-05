# contrast-adapt-v1 results (2026-12-04)

Configs and rule: [PLAN.md](PLAN.md). Runner: `run.py`. Identity was rerun under the
same code snapshot (training S 0.1223, identical to the committed baseline); every arm
passed the paired code/model/detector check. Labels `seven100-v1-review1`, frozen
threshold 0.0582, shared YOLO11n at 1280. ΔS is paired against identity with a 95 %
bootstrap CI (`analysis/secondary_metrics.bootstrap_mean_ci`).

## Training (90 frames, used for selection)

| Setting | S | ΔS [95 % CI] | Found / 90 | Kept boxes | Frames better / worse |
| --- | ---: | --- | ---: | ---: | ---: |
| Original (identity) | 0.1223 | — | 43 | 46 | — |
| **CLAHE L+b\*, clip 1, 16×16, strength 0.5** | **0.1322** | +0.0099 [+0.0034, +0.0179] | 43 | 46 | 31 / 15 |
| CLAHE b\* only, clip 1, 16×16 | 0.1309 | +0.0086 [+0.0020, +0.0166] | 40 | 43 | 30 / 16 |
| CLAHE L, clip 0.5, 16×16 | 0.1258 | +0.0034 [−0.0018, +0.0096] | 42 | 43 | 30 / 15 |
| CLAHE L, clip 1, 16×16, strength 0.5 | 0.1251 | +0.0028 [−0.0021, +0.0084] | 42 | 45 | 30 / 15 |
| **Decorrelation δ 0.05, gain ≤ 3, strength 0.25** | **0.1229** | +0.0005 [−0.0048, +0.0069] | 41 | 42 | 16 / 29 |
| Decorrelation δ 0.05, gain ≤ 3, strength 0.5 | 0.1200 | −0.0024 [−0.0104, +0.0067] | 37 | 38 | 13 / 32 |
| Decorrelation standard | 0.0882 | −0.0341 [−0.0529, −0.0168] | 30 | 34 | 11 / 36 |

Training scores are selection-biased. CLAHE on Lab b\* is the first contrast setting whose
training CI excludes zero. Standard decorrelation clearly hurts; heavy blending brings it
back to the original level only.

## Validation (10 frames, run once for the two selected settings)

| Setting | S | ΔS [95 % CI] | Found / 10 | Kept boxes | Frames better / worse |
| --- | ---: | --- | ---: | ---: | ---: |
| Original | 0.1422 | — | 5 | 12 | — |
| CLAHE L+b\*, strength 0.5 | 0.1820 | +0.0398 [−0.0045, +0.1088] | 6 | 8 | 3 / 3 |
| Decorrelation δ 0.05, gain ≤ 3, strength 0.25 | 0.2109 | +0.0687 [+0.0083, +0.1574] | 6 | 13 | 5 / 1 |

Both selected settings find one more validation ball than the original. Ten frames from
one session give wide intervals, and session, resolution and SDR/HLG input change together,
so this is descriptive, not a confirmed gain. The settings were written after earlier
validation results had been inspected. A new held-out session is needed for a claim.
