# Pure decorrelation, single detector pass: nocompress-v5 and robust-v6 (2026-12-04)

Goal set by the owner: a decorrelation-only setting (one YOLO pass, no fusion) that finds
at least the original's 43 training balls. Configs fixed before each batch was scored;
selection on training only; validation run once for the selected setting.

**Diagnosis.** With target σ = mean channel σ, the dominant (brightness-like) axis gets
gain ≈ 0.57 on these frames, so the standard stretch cuts luminance contrast by ~40 %.
Every earlier setting lost the same borderline balls (confidence 0.058–0.062, threshold
0.0582): IMG_0417_f000014/15 and IMG_0420_f000046.

**Changes** (all optional; defaults reproduce earlier results): `min_gain` (1.0 = never
compress an axis), `exclude_clipped` (statistics without near-black/saturated pixels such
as lamps and sky), `smooth_sigma` (Gaussian-smooth the output − input change).

All rows: RGB, δ = 0.05·λmax, gain ≤ 2, min_gain 1.

| Batch | Setting | S | ΔS [95 % CI] | Found / 90 | Kept |
| --- | --- | ---: | --- | ---: | ---: |
| both | Original | 0.1223 | — | 43 | 46 |
| v6 | **exclude clipped, strength 0.25 (selected)** | **0.1249** | +0.0026 [−0.0016, +0.0084] | **43** | 45 |
| v6 | smooth σ 3, strength 0.5 | 0.1252 | +0.0029 [−0.0036, +0.0107] | 41 | 43 |
| v6 | exclude clipped + smooth σ 3, strength 0.5 | 0.1250 | +0.0026 [−0.0038, +0.0104] | 41 | 43 |
| v5 | strength 0.25 | 0.1247 | +0.0023 [−0.0019, +0.0080] | 42 | 44 |
| v5 | strength 0.5 (= gain ≤ 1.5, strength 1) | 0.1248 | +0.0025 [−0.0037, +0.0100] | 41 | 42 |
| v6 | smooth σ 3, strength 0.25 | 0.1244 | +0.0021 [−0.0025, +0.0080] | 42 | 44 |
| v6 | exclude clipped, strength 0.5 | 0.1244 | +0.0020 [−0.0042, +0.0097] | 41 | 42 |
| v5 | gain ≤ 3, strength 0.5 | 0.1240 | +0.0017 [−0.0053, +0.0101] | 38 | 41 |
| v5 | strength 1 | 0.1244 | +0.0021 [−0.0068, +0.0124] | 37 | 39 |
| v6 | exclude clipped + smooth σ 3, strength 1 | 0.1239 | +0.0015 [−0.0081, +0.0127] | 39 | 42 |

Selection rule (owner's goal): found ≥ 43, then highest S. The selected setting loses
IMG_0417_f000014 and IMG_0420_f000046 and gains IMG_0419_f000054 (conf 0.37) and
IMG_0419_f000060 (conf 0.059, just above the threshold), so 43 is fragile.

## Validation (10 frames, run once)

| Setting | S | ΔS [95 % CI] | Found / 10 | Kept |
| --- | ---: | --- | ---: | ---: |
| Original | 0.1422 | — | 5 | 12 |
| Decorrelation, exclude clipped, strength 0.25 | 0.1911 | +0.0489 [+0.0006, +0.1291] | 6 | 12 |
