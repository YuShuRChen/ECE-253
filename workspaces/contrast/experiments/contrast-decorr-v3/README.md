# Decorrelation follow-ups: decorr-v2 (chroma-only) and decorr-v3 (tiled), 2026-12-04

Goal: a decorrelation setting that beats the original frames. Same scoring as
[contrast-adapt-v1](../contrast-adapt-v1/README.md): reviewed labels, frozen threshold,
shared YOLO11n, S on the 90 training frames with paired 95 % bootstrap CI against an
identity run under the same code snapshot (S 0.1223 in every batch). Configs were fixed
before each batch was scored. All runs use δ = 0.05·λmax.

## decorr-v2: global stretch, RGB vs Lab a\*/b\* only (`../contrast-decorr-v2/`)

| Setting | S | ΔS [95 % CI] | Found / 90 |
| --- | ---: | --- | ---: |
| RGB, gain ≤ 2, strength 0.25 | 0.1240 | +0.0017 [−0.0032, +0.0079] | 42 |
| RGB, gain ≤ 3, strength 0.15 | 0.1239 | +0.0016 [−0.0023, +0.0068] | 42 |
| RGB, gain ≤ 3, strength 0.25 | 0.1229 | +0.0005 [−0.0048, +0.0069] | 41 |
| a\*/b\* only, strength 0.5 (gain ≤ 3 or 5) | 0.1034 | −0.0189 [−0.0271, −0.0118] | 31 |
| a\*/b\* only, strength 1 (gain ≤ 2 or 3) | 0.0806 | −0.0417 [−0.0563, −0.0293] | 25 |

Chroma-only stretching clearly hurts (the gain cap never bound, hence identical rows).

## decorr-v3: tiled stretch, interpolated between tile centres

| Setting | S | ΔS [95 % CI] | Found / 90 |
| --- | ---: | --- | ---: |
| Global, gain ≤ 2, strength 0.25 (reference) | 0.1240 | +0.0017 [−0.0032, +0.0079] | 42 |
| 8×8 tiles, strength 0.25 | 0.1226 | +0.0003 [−0.0049, +0.0063] | 42 |
| 4×4 tiles, strength 0.5 | 0.1202 | −0.0021 [−0.0096, +0.0063] | 37 |
| 8×8 tiles, strength 0.5 | 0.1193 | −0.0031 [−0.0104, +0.0050] | 37 |
| 16×16 tiles, strength 0.5 | 0.1152 | −0.0071 [−0.0150, +0.0018] | 36 |
| 8×8 tiles, strength 1 | 0.1121 | −0.0102 [−0.0220, +0.0022] | 36 |

## Validation (10 frames, run once): selected global RGB, gain ≤ 2, strength 0.25

| Setting | S | ΔS [95 % CI] | Found / 10 | Kept boxes |
| --- | ---: | --- | ---: | ---: |
| Original | 0.1422 | — | 5 | 12 |
| Decorrelation | 0.2017 | +0.0595 [+0.0044, +0.1436] | 6 | 14 |

## Conclusion

On training no decorrelation setting is distinguishable from the original; stronger
stretching (more strength, local tiles, chroma-only) consistently loses balls. The
selected light blend ties on training and finds one more validation ball, but ten frames
from one session (with resolution and SDR/HLG also changing) cannot confirm a gain.
