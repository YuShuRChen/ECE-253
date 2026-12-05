# contrast-combo-v1: CLAHE L+b\* combined with light decorrelation (2026-12-04)

New entry point `clahe_decorrelation` calls the unchanged `clahe` and `decorrelation`
in sequence. CLAHE is always clip 1, 16×16 tiles, channels L+b\*, strength 0.5;
decorrelation is RGB, δ = 0.05·λmax, gain ≤ 2. Configs were fixed before scoring.
The two standalone settings were rerun under the same code snapshot as references.
Scoring as in [contrast-adapt-v1](../contrast-adapt-v1/README.md).

## Training (90 frames, used for selection)

| Setting | S | ΔS [95 % CI] | Found / 90 | Kept boxes | Better / worse |
| --- | ---: | --- | ---: | ---: | ---: |
| Original | 0.1223 | — | 43 | 46 | — |
| **CLAHE → decorrelation, strength 0.25** | **0.1333** | +0.0109 [+0.0038, +0.0196] | **44** | 45 | 30 / 17 |
| CLAHE → decorrelation, strength 0.15 | 0.1328 | +0.0104 [+0.0033, +0.0188] | 44 | 46 | 32 / 14 |
| CLAHE alone (reference) | 0.1322 | +0.0099 [+0.0034, +0.0179] | 43 | 46 | 31 / 15 |
| CLAHE → decorrelation, strength 0.5 | 0.1311 | +0.0087 [−0.0001, +0.0192] | 41 | 42 | 25 / 21 |
| Decorrelation → CLAHE, strength 0.25 | 0.1309 | +0.0085 [+0.0023, +0.0166] | 44 | 46 | 28 / 17 |
| CLAHE → tiled 8×8 decorrelation, strength 0.25 | 0.1307 | +0.0084 [+0.0009, +0.0172] | 44 | 45 | 28 / 18 |
| Decorrelation alone (reference) | 0.1240 | +0.0017 [−0.0032, +0.0079] | 42 | 44 | 17 / 28 |

## Validation (10 frames, run once)

| Setting | S | ΔS [95 % CI] | Found / 10 | Kept boxes |
| --- | ---: | --- | ---: | ---: |
| Original | 0.1422 | — | 5 | 12 |
| CLAHE → decorrelation, strength 0.25 | 0.2060 | +0.0638 [+0.0078, +0.1501] | 6 | 9 |
| CLAHE alone | 0.1820 | +0.0398 [−0.0045, +0.1088] | 6 | 8 |
| Decorrelation alone | 0.2017 | +0.0595 [+0.0044, +0.1436] | 6 | 14 |

The combination has the highest S on both splits and is the only setting that finds a
44th training ball while keeping fewer boxes than the original. Its margin over CLAHE
alone (+0.001 train S, one ball) is small and within the noise; the gain over the
original comes mainly from CLAHE on b\*. Validation is ten frames from one session, so
it is descriptive only.

## Detection fusion with the original (`fuse.py`, added after the runs above)

Rule fixed before scoring: union of original and processed boxes per frame, greedy NMS at
IoU 0.7, higher confidence kept. Detector outputs only. YOLO runs twice per frame.

| Setting | Train S | Train found / 90 | Train kept | Val S | Val found / 10 | Val kept |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 0.1223 | 43 | 46 | 0.1422 | 5 | 12 |
| Original ∪ decorrelation (gain ≤ 2, 0.25) | 0.1284 | **45** | 48 | 0.2013 | 6 | 14 |
| Original ∪ combo (CLAHE → decorrelation 0.25) | **0.1352** | **45** | 48 | **0.2086** | 6 | 11 |
| Original ∪ CLAHE L+b\* (train only) | 0.1329 | 45 | 49 | — | — | — |

Train ΔS vs original: decorrelation fusion +0.0060 [+0.0022, +0.0116]; combo fusion
+0.0129 [+0.0063, +0.0214]. Fusion recovers the original's borderline balls (confidence
near the 0.058 threshold) that single-arm processing drops. Validation was run once for
the two selected fusions and was not used for selection.
