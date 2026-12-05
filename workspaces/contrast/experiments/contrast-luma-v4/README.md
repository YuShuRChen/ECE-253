# contrast-luma-v4: luma-preserving decorrelation (2026-12-04)

`preserve_luma: true` shifts each stretched pixel equally in R, G, B so its Rec. 601 luma
matches the input; only chroma changes. Configs fixed before scoring; train only.

| Setting | S | ΔS [95 % CI] | Found / 90 |
| --- | ---: | --- | ---: |
| Original | 0.1223 | — | 43 |
| Combo CLAHE → luma decorrelation 0.25 | 0.1311 | +0.0088 [+0.0016, +0.0171] | 44 |
| Combo CLAHE → luma decorrelation 0.5 | 0.1293 | +0.0070 [−0.0012, +0.0163] | 41 |
| Luma decorrelation, gain ≤ 2, 0.25 | 0.1220 | −0.0003 [−0.0048, +0.0052] | 41 |
| Luma decorrelation, gain ≤ 2, 0.5 | 0.1196 | −0.0028 [−0.0091, +0.0049] | 41 |
| Luma decorrelation, gain ≤ 3, 0.5 | 0.1167 | −0.0057 [−0.0131, +0.0029] | 36 |
| Luma decorrelation, gain ≤ 2, 1.0 | 0.1167 | −0.0056 [−0.0151, +0.0045] | 34 |

Preserving luma does not help; the plain blends in decorr-v2/v3 and combo-v1 are better.
