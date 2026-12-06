# contrast-adapt-v1: CLAHE adaptations and decorrelation stretch (2026-12-04)

Status: run and scored on 2026-12-04; see [README.md](README.md). Configs were fixed before scoring.

## Why CLAHE has not beaten the original

The train sweep (`../train-sweep-v1/clahe-train-results.csv`) is monotonic: the
weaker the CLAHE, the closer S gets to the original (clip 8 → 0.083, clip 4 → 0.102,
clip 2 → 0.115, clip 1 + 16×16 tiles → 0.123 vs original 0.122). The pretrained COCO
YOLO11n is tuned to natural photographs, so stronger equalization moves frames away
from its training distribution and mainly lowers confidence. Luminance-only CLAHE also
cannot separate a yellow ball from a background of similar lightness: the look-alike
difference is in chroma (Lab b*), not L.

## Configurations (in `configs/`)

| Name | Idea |
| --- | --- |
| `clahe-clip0p5-tile16_16` | Continue the trend to an even milder clip limit |
| `clahe-clip1-tile16_16-s0p5` | Blend best CLAHE 50/50 with the original L |
| `clahe-Lb-clip1-tile16_16-s0p5` | Also equalize Lab b* (blue–yellow) at half strength |
| `clahe-b-clip1-tile16_16` | Equalize only b*: chroma separation, lightness unchanged |
| `decorrelation-standard` | Fixed-gain stretch, target σ = mean RGB σ, δ = 0.001·λmax |
| `decorrelation-reg0p05-gain3-s0p5` | δ = 0.05·λmax, gain ≤ 3, 50 % blend |
| `decorrelation-reg0p05-gain3-s0p25` | Same, 25 % blend |

## Rule

Same as EVALUATION_PLAN_ADDENDUM_2: score every config on the 90 training frames,
pick the highest S per method, then run the 10 validation frames once. These settings
were chosen after earlier validation results were seen, so validation is descriptive.
Covariance and CLAHE statistics come from the input frame only, never from labels.

## Detection-level alternative (not a preprocessing change)

Original-first fallback (`../clahe-fallback-v1/`) added no balls because the two
CLAHE-only finds already had a (wrong) original box. A union of original and CLAHE
detections with NMS would keep those finds, at the cost of running YOLO twice and
possibly more extra boxes. It needs saved per-box predictions for both arms.
