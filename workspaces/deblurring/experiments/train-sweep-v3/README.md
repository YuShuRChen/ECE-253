# train-sweep-v3 — the locked v2 procedure on the expanded split

Deblurring workspace (Chi-Han Chiu). Design: [PLAN.md](PLAN.md), dated 2026-12-05 and written before
any v3 run. The data plan is `docs/plans/2026-12-05-expand-eleven-clips.md`. The procedure is
[train-sweep-v2](../train-sweep-v2/README.md) unchanged:

- frozen YOLO11n, frozen threshold 0.0582, the S rule of `EVALUATION_PLAN_ADDENDUM_2.md`;
- the same Phase A settings, Phase B ROI settings, eligibility, ranking and Phase C fusion;
- one validation run after every choice was frozen.

Only the data grew. v3 adds the reviewed eleven-v1 frames (session-004, 1920×1080 HLG with the fixed
SDR conversion) to seven100-v1-review1.

## Summary

- **Decision for both backends: no deblurring (keep the original frame).** No eligible setting
  beat the original frames on the 246 training frames (S 0.0753).
  - Wiener ★: ΔS −0.0098 [−0.0152, −0.0051].
  - RL ★: ΔS −0.0082 [−0.0131, −0.0043].
- **The new validation frames agree.** Neither ★ beats the original frames on the 32 new
  validation frames:
  - Wiener ★ −0.0270 [−0.0491, −0.0079];
  - RL ★ −0.0065 [−0.0277, +0.0104].
  - Three frames were dropped after the validation run was seen; see the next section.
- **Fusion stays small and inconsistent.** Fusion merges the original and ★ detections.
  - On training, original + Wiener ★ is +0.0013 [+0.0006, +0.0022] and original + RL ★ is −0.0009.
  - On the new validation frames the order flips: original + RL ★ is +0.0100 [+0.0023, +0.0193]
    and original + Wiener ★ +0.0032 [+0.0000, +0.0097].
  - Fusion runs YOLO twice, cannot be ★ (PLAN.md), and adds boxes that S does not penalise.
  - On the standard metrics (below), original + Wiener ★ is significantly *worse* than the
    original frames on training: precision, F1, AP50 and AP50:95 all fall.
- **The detector is weak on the new footage.** On the original frames it finds 33 of 156 new
  training balls and 11 of 32 new validation balls. Two validation clips give 1/12 and 1/8.
- **Two post-hoc checks agree with the decision** (written after every result was seen):
  - **Standard metrics.** On training, no setting improves F1 or AP with a CI that excludes zero.
  - **AP50 as the selection metric.** Ranking by training AP50 picks two other settings and would
    flip both decisions to "use" on point estimates. Both picks are significantly worse than the
    original frames on validation AP50. On the new validation frames they find 4–6 balls, against
    11 for the original frames.

## Post-hoc exclusion of three validation frames (after validation was seen)

Decided by Chi-Han Chiu on 2026-12-05, after the single validation run. **This is not in PLAN.md.**

- **Frames:** orders 183–185 (`IMG_3787_f000036`, `_f000042`, `_f000048`).
- **Reason:** the ball rolls on the court, not in flight, and the reviewed box is 8×6 to 8×7 px.
  - The reason comes from the label boxes and the images, not from detector output.
  - An AI visual pass over all 35 new validation frames proposed these three.
- **What it changes:**
  - Every setting, the original frames included, scores 0 on these frames. The per-frame differences
    are unchanged; only the frame count, and so the averages and CIs, changes.
  - The original frames also lose 18 kept boxes (6 per frame).
- **What it leaves alone:**
  - The eleven-v1-review1 labels, which keep the three frames as reviewed.
  - Training and the frozen ★s.
  - The locked tables `validation-results.csv` and `validation-results-by-subset.csv`, which keep all
    35 new frames.
- **Not excluded:** IMG_3783 and IMG_3787 as whole clips. Most of their balls are clearly visible
  and as large as the training balls (median box area 329 and 456 px² over their 12 and 11 reviewed
  frames, vs 304 px² on the new training frames). The misses there are the detector's, not the
  data's; this is an AI visual judgement, not a measurement.
- **Source:** [posthoc-exclusions.json](posthoc-exclusions.json) and [posthoc.py](posthoc.py) →
  `validation-results-posthoc.csv`, `validation-results-by-subset-posthoc.csv`.
  - `posthoc.py` first re-scores all 45 frames and checks that it reproduces
    `validation-results.csv` exactly.

The validation tables below use the 32 remaining new frames. The numbers on all 35 are given after
the new-frame table.

## Reproduction checks

- **Training:** 17 settings reproduce their train-sweep-v2 rows (S, matched, kept) on the 90
  seven100 training frames. These are identity, both v1 references, all 12 Phase A settings, and both
  Wiener Phase B settings. The two RL Phase B settings are new in v3, because the RL Phase-A ★
  changed.
- **Validation:** 5 settings reproduce their v2 rows on the 10 old validation frames:
  - identity and both v1 defaults;
  - the Wiener ★, the same setting as in v2;
  - the v2 RL ★ `rl-l7-it10-s0p5`, run for this check only.
- v2 and v3 numbers on the old frames are therefore directly comparable.

## Data

| Split | Source | Frames | Elongated (≥ 1.5) |
|---|---|---:|---:|
| Training | seven100-v1-review1, orders 001–090 (session-001, 4K SDR) | 90 | 22 |
| Training | eleven-v1-review1, IMG_7807–7814 (session-004, 1080p HLG) | 156 | 67 |
| Validation | seven100-v1-review1, orders 091–100 (session-002) | 10 | 4 |
| Validation | eleven-v1-review1, IMG_3783/3785/3787 (session-004) | 32 (35 reviewed; 3 dropped post hoc) | 22 |

The eligibility limit is 1.5 × the original frames' 249 kept boxes, i.e. ≤ 373.5. The v1 references
are never eligible (as in v2); they are reported for comparison only.

## Training results (246 frames)

ΔS is against the original frames, with a paired 95 % bootstrap CI (seed 253). "b/w" counts frames
better / worse than the original. "Elong." is the elongated subset (89 frames), used for reporting
only. Time is the mean preprocessing time per frame from single runs `[UNVERIFIED — not benchmarked]`.

| Setting | Phase | S | ΔS [95% CI] | Matched /246 | Kept | b/w | Eligible | Elong. S | Elong. found | Time (s) |
|---|---|---:|---|---:|---:|---:|:-:|---:|---:|---:|
| original | — | 0.0753 | — | 76 | 249 | — | — | 0.0634 | 20 | — |
| v1 rl-angle45 | ref | 0.0544 | −0.0209 [−0.0310, −0.0118] | 53 | 90 | 29/54 | ✗ | 0.0410 | 11 | 0.32 |
| v1 wiener-length11 | ref | 0.0498 | −0.0255 [−0.0400, −0.0123] | 43 | 158 | 29/55 | ✗ | 0.0390 | 9 | 0.33 |
| wiener-l11-s0p5 | A | 0.0487 | −0.0266 [−0.0389, −0.0158] | 49 | 88 | 29/56 | ✓ | 0.0397 | 12 | 0.45 |
| wiener-l11-s0p25 | A | 0.0502 | −0.0251 [−0.0343, −0.0169] | 46 | 62 | 20/61 | ✓ | 0.0407 | 11 | 0.43 |
| wiener-l11-lam0p05 | A | 0.0454 | −0.0299 [−0.0414, −0.0197] | 44 | 59 | 18/65 | ✓ | 0.0365 | 10 | 0.40 |
| wiener-l11-lam0p05-s0p5 | A | 0.0506 | −0.0247 [−0.0334, −0.0167] | 46 | 61 | 15/65 | ✓ | 0.0405 | 10 | 0.42 |
| wiener-l11-lam0p1-s0p5 (Phase-A ★) | A | 0.0552 | −0.0202 [−0.0277, −0.0132] | 51 | 74 | 14/64 | ✓ | 0.0443 | 12 | 0.43 |
| wiener-l7-s0p5 | A | 0.0501 | −0.0253 [−0.0351, −0.0165] | 47 | 122 | 17/61 | ✓ | 0.0408 | 10 | 0.44 |
| rl-l7-s0p5 | A | 0.0554 | −0.0199 [−0.0279, −0.0128] | 53 | 84 | 21/56 | ✓ | 0.0455 | 13 | 0.50 |
| rl-l7-s0p25 (Phase-A ★) | A | 0.0608 | −0.0145 [−0.0208, −0.0091] | 60 | 146 | 24/53 | ✓ | 0.0501 | 15 | 0.48 |
| rl-l7-it10-s0p5 (v2 RL ★) | A | 0.0602 | −0.0151 [−0.0220, −0.0092] | 57 | 129 | 25/52 | ✓ | 0.0487 | 14 | 0.23 |
| rl-l11-s0p5 | A | 0.0508 | −0.0246 [−0.0341, −0.0161] | 51 | 67 | 18/63 | ✓ | 0.0400 | 10 | 5.38 |
| rl-l11-it10-s0p5 | A | 0.0557 | −0.0196 [−0.0277, −0.0124] | 54 | 68 | 22/58 | ✓ | 0.0452 | 13 | 2.38 |
| rl-l11-it10 | A | 0.0511 | −0.0242 [−0.0346, −0.0149] | 52 | 77 | 26/58 | ✓ | 0.0406 | 11 | 2.70 |
| **wiener-l11-lam0p1-s0p5-roi (Wiener ★)** | B | 0.0656 | −0.0098 [−0.0152, −0.0051] | 64 | 183 | 29/50 | ✓ | 0.0561 | 18 | 0.53 |
| wiener-l11-lam0p1-s1-roi | B | 0.0551 | −0.0203 [−0.0279, −0.0135] | 53 | 127 | 14/65 | ✓ | 0.0484 | 16 | 0.55 |
| **rl-l7-s0p25-roi (RL ★)** | B | 0.0671 | −0.0082 [−0.0131, −0.0043] | 63 | 208 | 22/55 | ✓ | 0.0580 | 17 | 0.78 |
| rl-l7-s1-roi | B | 0.0527 | −0.0227 [−0.0311, −0.0151] | 45 | 105 | 12/66 | ✓ | 0.0464 | 10 | 0.71 |

Readings:

- **Every setting is below the original frames, and every CI excludes zero.** In v2 several CIs
  included zero.
- **The new frames drive the losses** (`train-results-by-source.csv`).
  - On the 90 seven100 frames every setting that v2 also ran equals its v2 row.
  - On the 156 eleven-v1 frames the original finds 33 balls (S 0.0482). Every setting is worse there,
    all CIs below zero, from −0.0092 (RL ★) to −0.0446 (v1 Wiener).
  - No setting improves more than 8 of the 156 new frames.
- **ROI again works best at low strength.** Both ★s are Phase B ROI settings at *s* ≤ 0.5. At *s* = 1
  the ROI versions match 11 (Wiener) and 18 (RL) fewer balls than at low strength.
- **The RL Phase-A ★ changed from v2.** It is now `rl-l7-s0p25` instead of `rl-l7-it10-s0p5`. The two
  are 0.0006 apart in S, well inside the CI.

## Phase C — detection fusion (training, no new processing)

Union of the original and ★ detections per frame, then greedy NMS at IoU 0.7, keeping the higher
confidence. This is the rule of v2 and of the contrast workspace's `contrast-combo-v1/fuse.py`.

| Setting | S | ΔS [95% CI] | Matched /246 | Kept | b/w | Elong. S | Elong. found |
|---|---:|---|---:|---:|---:|---:|---:|
| original | 0.0753 | — | 76 | 249 | — | 0.0634 | 20 |
| original + Wiener ★ | **0.0766** | **+0.0013 [+0.0006, +0.0022]** | 76 | 311 | 21/4 | 0.0643 | 20 |
| original + RL ★ | 0.0744 | −0.0009 [−0.0044, +0.0011] | 74 | 253 | 17/5 | 0.0640 | 20 |

- Fusion keeps an original box unless a higher-confidence ★ box overlaps it at IoU ≥ 0.7, so few
  frames get worse (4 and 5 of 246). Its cost is extra boxes: original + Wiener ★ keeps 311 boxes
  against 249.

## Validation (run once after every choice was frozen)

### New frames (eleven-v1, 32 frames after the post-hoc exclusion)

These frames had not been scored by any method before this run. Elongated subset: 22 frames.

| Setting | S | ΔS [95% CI] | Matched /32 | Kept | b/w | Elong. S | Elong. found |
|---|---:|---|---:|---:|---:|---:|---:|
| original | 0.0764 | — | 11 | 131 | — | 0.0592 | 6 |
| v1 default Wiener (7 px) | 0.0091 | −0.0673 [−0.1137, −0.0287] | 4 | 32 | 0/11 | 0.0047 | 2 |
| v1 default RL (7 px) | 0.0116 | −0.0648 [−0.1075, −0.0295] | 3 | 31 | 0/11 | 0.0115 | 2 |
| **Wiener ★** | 0.0494 | −0.0270 [−0.0491, −0.0079] | 10 | 117 | 1/11 | 0.0455 | 6 |
| **RL ★** | 0.0699 | −0.0065 [−0.0277, +0.0104] | 13 | 121 | 5/9 | 0.0620 | 9 |
| original + Wiener ★ | 0.0796 | +0.0032 [+0.0000, +0.0097] | 12 | 189 | 1/0 | 0.0639 | 7 |
| original + RL ★ | 0.0863 | +0.0100 [+0.0023, +0.0193] | 14 | 148 | 5/0 | 0.0689 | 9 |
| v2 RL ★ (check only) | 0.0382 | −0.0382 [−0.0679, −0.0150] | 9 | 72 | 1/11 | 0.0352 | 5 |

**All 35 new frames (locked run, `validation-results-by-subset.csv`).** Original S 0.0698, 11
matched, 149 kept. Wiener ★ −0.0247 [−0.0448, −0.0072]; RL ★ −0.0059 [−0.0248, +0.0098];
original + Wiener ★ +0.0029 [+0.0000, +0.0088]; original + RL ★ +0.0091 [+0.0021, +0.0177].
Every sign and every better/worse count is the same as on 32 frames.

### Per clip (new frames)

ΔS against the original frames.

| Clip | Frames | Original found | Original S | Wiener ★ ΔS | RL ★ ΔS | Orig. + Wiener ★ | Orig. + RL ★ |
|---|---:|---:|---:|---:|---:|---:|---:|
| IMG_3783 | 12 | 1 | 0.0155 | −0.0003 | +0.0009 | +0.0086 | +0.0047 |
| IMG_3785 | 12 | 9 | 0.1802 | −0.0636 [−0.1055, −0.0313] (0/9) | −0.0184 (3/7) | 0.0000 | +0.0135 |
| IMG_3787 | 8 (11 reviewed) | 1 | 0.0121 | −0.0121 | +0.0005 | 0.0000 | +0.0126 |

- **The Wiener loss comes from IMG_3785**, the clip where the original frames work best (9/12). The
  Wiener ★ makes 9 of its 12 frames worse and none better.
- **On IMG_3783 and IMG_3787 the original frames find 1 ball each.** Deblurring finds at most one
  more there, so these two clips say little about deblurring.

### Old frames (seven100, 10 frames; seen in v1 and v2, descriptive)

| Setting | S | ΔS [95% CI] | Matched /10 | Kept | b/w |
|---|---:|---|---:|---:|---:|
| original | 0.1422 | — | 5 | 12 | — |
| v1 default Wiener | 0.1175 | −0.0247 [−0.1301, +0.0630] | 5 | 15 | 3/4 |
| v1 default RL | 0.0955 | −0.0467 [−0.1294, +0.0131] | 5 | 10 | 2/4 |
| **Wiener ★** (same as v2) | 0.1401 | −0.0021 [−0.0664, +0.0743] | 5 | 9 | 2/4 |
| **RL ★** | 0.1419 | −0.0003 [−0.0672, +0.0834] | 5 | 11 | 2/4 |
| original + Wiener ★ | 0.1501 | +0.0079 [+0.0000, +0.0238] | 5 | 14 | 1/0 |
| original + RL ★ | 0.1422 | 0.0000 | 5 | 13 | 0/0 |
| v2 RL ★ (check only) | 0.1203 | −0.0219 [−0.0847, +0.0439] | 4 | 6 | 2/4 |

### All validation frames (42)

| Setting | S | ΔS [95% CI] | Matched /42 | Kept | b/w |
|---|---:|---|---:|---:|---:|
| original | 0.0921 | — | 16 | 143 | — |
| Wiener ★ | 0.0710 | −0.0211 [−0.0439, +0.0021] | 15 | 126 | 3/15 |
| RL ★ | 0.0871 | −0.0050 [−0.0279, +0.0186] | 18 | 132 | 7/13 |
| original + Wiener ★ | 0.0964 | +0.0043 [+0.0000, +0.0111] | 17 | 203 | 2/0 |
| original + RL ★ | 0.0996 | +0.0076 [+0.0015, +0.0150] | 19 | 161 | 5/0 |

With all 45 frames (locked run): original + RL ★ +0.0071 [+0.0014, +0.0139], original + Wiener ★
+0.0040 [+0.0000, +0.0104].

Readings:

- **The decision holds on new data.** The ★s do not beat the original frames on the new validation
  frames. The RL ★ CI includes zero, the Wiener ★ CI does not.
- **Fusion is positive on validation but should not be read as a confirmed gain.**
  - Its ΔS is nearly non-negative by construction: no fusion row has a worse frame.
  - Its cost, the extra boxes, is not in S. Original + Wiener ★ adds 58 boxes on the new frames.
  - Training preferred Wiener fusion and validation prefers RL fusion.
  - The RL fusion gain comes from 5 frames.
- **The v1 defaults collapse on the new frames** (ΔS ≈ −0.065, 0 better / 11 worse). On the old 10
  frames they were −0.025 and −0.047.

## Post-hoc: standard detection metrics (not in PLAN.md; written 2026-12-06)

S is this project's selection score, fixed on 2026-11-18 before any sweep was scored
(`EVALUATION_PLAN_ADDENDUM_2.md`). It is not a standard detection metric:

- it does not penalise extra boxes;
- it depends on how the detector's confidence shifts after preprocessing.

This section reports the usual metrics for the same stored detections. Source:
[posthoc_metrics.py](posthoc_metrics.py) → `posthoc-standard-metrics.csv`.

- **Recall, precision and F1** are taken at the frozen threshold 0.0582 with IoU ≥ 0.5.
  - Precision counts every kept box that is not on the labelled ball as a false positive.
  - Some of those boxes may be real but unlabelled balls, so precision is a lower bound.
- **AP50 and AP50:95** are the all-point interpolated AP, pooled over frames, using every stored
  detection (confidence ≥ 0.05). AP50:95 averages IoU thresholds 0.50:0.05:0.95. It follows the COCO
  IoU averaging but not COCO's 101-point interpolation. AP50 and recall equal the `ap50` and
  `recall` columns of the result CSVs.
- **Differences** are against the original frames, with a paired bootstrap over frames (2000
  resamples, seed 253). `*` marks a 95 % CI that excludes zero.

### Training (246 frames)

| Setting | Recall | Precision | F1 | AP50 | AP50:95 |
|---|---:|---:|---:|---:|---:|
| original | 0.309 | 0.305 | 0.307 | 0.189 | 0.064 |
| v1 wiener-length11 | −0.134* | −0.033 | −0.094* | −0.057* | −0.019* |
| v1 rl-angle45 | −0.093* | +0.284* | +0.008 | +0.010 | −0.001 |
| Wiener ★ | −0.049* | +0.044* | −0.009 | +0.004 | +0.001 |
| RL ★ | −0.053* | −0.002 | −0.029* | −0.015 | −0.004 |
| original + Wiener ★ | 0.000 | −0.061* | −0.034* | −0.007* | −0.003* |
| original + RL ★ | −0.008 | −0.013* | −0.011* | −0.010 | −0.001 |

### New validation frames (32)

| Setting | Recall | Precision | F1 | AP50 | AP50:95 |
|---|---:|---:|---:|---:|---:|
| original | 0.344 | 0.084 | 0.135 | 0.057 | 0.028 |
| v1 default Wiener | −0.219* | +0.041 | −0.010 | −0.031 | −0.016 |
| v1 default RL | −0.250* | +0.013 | −0.040 | −0.037* | −0.017* |
| Wiener ★ | −0.031 | +0.002 | −0.001 | −0.017 | −0.010 |
| RL ★ | +0.062 | +0.024 | +0.035 | +0.016 | +0.005 |
| original + Wiener ★ | +0.031 | −0.021* | −0.026* | −0.014 | −0.007 |
| original + RL ★ | +0.094 | +0.011 | +0.021 | +0.013 | +0.005 |

On the old 10 validation frames no difference has a CI that excludes zero. On all 42 validation
frames, original + Wiener ★ is significantly worse in precision, F1 and AP50, and nothing is
significantly better.

Readings:

- **No setting improves F1 or AP on training with a CI that excludes zero.**
- **The significant gains are in precision only.** They come from settings that keep fewer boxes,
  and recall falls with them: v1 rl-angle45 (+0.284) and the Wiener ★ (+0.044).
- **Fusion is worse on standard metrics.**
  - On training, original + Wiener ★ finds the same 76 balls, but precision, F1, AP50 and AP50:95
    all fall significantly. Its S gain (+0.0013) comes from confidence and localisation, not from
    new balls.
  - Original + RL ★ is significantly lower in precision and F1.
- **The RL ★ is not consistent across splits.** On the new validation frames every metric is
  positive, but no CI excludes zero. On training, the same setting has significantly lower recall and
  F1.
- **AP75 is low everywhere** (≤ 0.07), because the ball boxes are small. It is in the CSV.
- **Many comparisons.** These tables hold six metrics, several settings and four frame sets, so a
  few "significant" cells are expected by chance.

## Post-hoc: AP50 as the selection metric (not in PLAN.md; run 2026-12-06)

This asks whether the choice would change if AP50 had been the selection metric. It was requested
after every v3 result, validation included, had been seen. It does not replace the locked choice.

- **Procedure.** Everything is the v3 procedure except the metric. Eligibility, Phase A → Phase B,
  the tie-breaks and the decision rule ("use" if the final ★'s AP50 is above the original's) are
  unchanged.
- **Freezing.** The choice was frozen in `posthoc-ap50/choice.json` before its validation run.
- **Source:** [posthoc-ap50/ap50.py](posthoc-ap50/ap50.py) → `posthoc-ap50/train-results.csv`,
  `validation-results.csv`, `validation-results-by-subset.csv`.
- **New runs** are `runs/deblurring/sweep-v3-ap50-*`. Locked runs are reused where the config is
  the same.

**Training (246 frames).**

- **Wiener.** The Phase-A ★ is the same as under S (`wiener-l11-lam0p1-s0p5`), so its Phase B
  reuses the locked runs.
- **RL.** The Phase-A ★ is `rl-l11-it10-s0p5`. Its two new Phase B ROI runs score lower:
  - AP50 0.1939 at *s* = 0.5;
  - AP50 0.1859 at *s* = 1.
- **Final ★s.** Both final ★s are Phase A settings without ROI.

| | AP50 | ΔAP50 [95% CI] | F1 | ΔF1 [95% CI] | S | Matched /246 | Kept |
|---|---:|---|---:|---|---:|---:|---:|
| original | 0.1891 | — | 0.3071 | — | 0.0753 | 76 | 249 |
| AP50 Wiener ★ `wiener-l11-lam0p1-s0p5` | 0.2014 | +0.0123 [−0.0170, +0.0412] | 0.3188 | +0.0117 [−0.0310, +0.0538] | 0.0552 | 51 | 74 |
| AP50 RL ★ `rl-l11-it10-s0p5` | 0.2155 | +0.0264 [−0.0133, +0.0614] | 0.3439 | +0.0369 [−0.0074, +0.0780] | 0.0557 | 54 | 68 |

Under the decision rule both backends would become "use", although neither CI excludes zero. Both
picks find 22–25 fewer balls than the original frames and keep 27–30 % of its boxes.

**Validation, new frames (32).**

| | AP50 | ΔAP50 [95% CI] | F1 | ΔF1 [95% CI] | Matched /32 | Kept |
|---|---:|---|---:|---|---:|---:|
| original | 0.0570 | — | 0.1350 | — | 11 | 131 |
| AP50 Wiener ★ | 0.0242 | −0.0327 [−0.1027, −0.0081] | 0.1446 | +0.0096 [−0.0605, +0.0742] | 6 | 51 |
| original + AP50 Wiener ★ | 0.0500 | −0.0069 [−0.0174, −0.0018] | 0.1176 | −0.0173 [−0.0285, −0.0085] | 11 | 155 |
| AP50 RL ★ | 0.0174 | −0.0395 [−0.1134, −0.0108] | 0.1127 | −0.0223 [−0.1104, +0.0670] | 4 | 39 |
| original + AP50 RL ★ | 0.0491 | −0.0079 [−0.0218, −0.0022] | 0.1236 | −0.0114 [−0.0181, −0.0052] | 11 | 146 |
| S Wiener ★ (locked) | 0.0399 | −0.0170 [−0.0695, +0.0097] | 0.1342 | −0.0007 [−0.0419, +0.0376] | 10 | 117 |
| S RL ★ (locked) | 0.0726 | +0.0156 [−0.0278, +0.0512] | 0.1699 | +0.0350 [−0.0133, +0.0894] | 13 | 121 |

- **All 42 validation frames.** The AP50 ★s are also significantly worse:
  - Wiener: ΔAP50 −0.0411 [−0.1102, −0.0014], 9 of 16 balls found;
  - RL: ΔAP50 −0.0476 [−0.1202, −0.0130], 7 of 16 balls found.
- **Old 10 frames.** The AP50 ★s find 3 balls each, against 5 for the original frames.
- **IMG_3785**, the clip where the original frames work best, is where they lose most: AP50 drops by
  0.29 and 0.32.

Readings:

- **The "no deblurring" conclusion holds under both metrics.** The AP50 picks flip the decision on
  training point estimates. On validation, though, they are significantly worse than the original
  frames, and so are their fusions.
- **The AP50 picks remove most detections, the ball included.** They keep 68–74 boxes on training
  against 249. This raises precision but loses balls, and on the new footage they lose more.
- **The training AP50 gain did not carry over.** The final ★ is the best of 12 Phase A settings,
  none of which has a CI above zero, so its training gain is optimistic.
- **This is a second look at validation**, and the metric was changed after the results were seen.
  It is a sensitivity analysis only.

## Deviations from PLAN.md

- **Post-hoc exclusion of three validation frames** (orders 183–185), decided after validation was
  seen. The tables above use 32 new frames; the locked 35-frame tables are kept. No sign, no
  better/worse count and no conclusion changes with or without the three frames.
- **v2 RL ★ on validation.** It is not a v3 ★. It was run only for the old-10 reproduction check,
  as PLAN.md's "As implemented" section states; its new-frame row is descriptive.
- **v1 defaults on validation.** As in v2, both backends' v1 defaults were run; no choice depends on
  them.
- **Standard detection metrics** (2026-12-06). These are post-hoc and descriptive. No choice
  depends on them.
- **AP50 counterfactual** (2026-12-06).
  - It adds two training runs, two validation runs and a second look at validation.
  - The locked choice, `choice.json`, is unchanged.

## Limits

- **Shared session.** The new validation clips and the new training clips were all recorded in
  session-004. They are not independent, and the bootstrap resamples frames, not clips, so the CIs
  are too narrow.
- **Post-hoc choice.** The exclusion was made after seeing the results. Its stated reason does not
  use detector output, but the timing makes it a post-hoc analysis. The criterion was not applied
  to training. The standard-metric tables and the AP50 counterfactual were also chosen after the
  results were seen.
- **Small, uneven counts.** 32 new validation frames; 9 of the 11 balls found on the original new
  frames come from one clip (IMG_3785).
- **Selection.** eleven-v1 frames were selected and drafted by AI visual inspection and reviewed by
  one person; single, moving, visible balls are over-represented by design.
- **No test set.** There is still no independent test set.
- **One fixed PSF for every frame and ball** (added 2026-12-06, after review).
  - **What was tested.** Each setting applies a single linear-motion PSF to the whole training set:
    - 7 or 11 px long, measured in source pixels;
    - 0° in 17 of the 18 settings (45° in v1 rl-angle45);
    - the same kernel on 4K and 1080p frames.
  - **What was not tested.** Per-ball or per-frame PSF estimation, blind deconvolution, and
    resolution-normalised kernels. The conclusion is about a fixed global PSF, even when blended and
    region-limited. It is not about motion deblurring in general.
  - **The two resolutions behave differently** (`train-results-by-source.csv`).
    - Full-strength v1 Wiener on the 90 seven100 frames (4K): ΔS +0.0076 [−0.0133, +0.0279], 40 of
      43 balls.
    - The same setting on the 156 eleven-v1 frames (1080p): ΔS −0.0446 [−0.0629, −0.0286], 3 of 33
      balls.
    - The ★s are slightly below the original on both sources: Wiener ★ −0.0032 and −0.0135, RL ★
      −0.0065 and −0.0092.
    - The 1080p frames are 63 % of training and dominate the pooled ΔS.
  - **Possible cause.** This fits v2's observation that the ringing is stronger on 1080p frames,
    which YOLO downsizes 1.5× instead of 3×. It cannot be attributed to resolution alone: resolution
    changes together with the session, the HLG conversion and the content.

## Files and commands

Run from the repository root, in order:

```bash
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py prepare
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py run reference
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py run phaseA
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py score
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py run phaseB
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py score
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py fuse
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py validate
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc.py
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc_metrics.py
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc-ap50/ap50.py train
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc-ap50/ap50.py validate
```

- **Inputs:** reviewed labels `data/annotations/seven100-v1-review1/` and
  `data/annotations/eleven-v1-review1/`. They are local and rebuilt from the HF drafts with the
  tracked review records. `sweep.py` refuses label files whose SHA-256 differs from the record.
- **Configs and results:**
  - `configs/`: Phase A and reference configs (copied byte for byte from v2) and the Phase B
    configs written by `score`.
  - `train-results.csv`, `train-results-by-source.csv`, `choice.json`: Phases A/B and the frozen ★s.
  - `fusion-train-results.csv`, `fusion-train-results-by-source.csv`: Phase C.
  - `validation-results.csv`, `validation-results-by-subset.csv`: the locked validation run, all 45
    frames. `validate` refuses to run again once the first file exists.
  - `validation-results-posthoc.csv`, `validation-results-by-subset-posthoc.csv`: the same
    detections re-scored without the frames in `posthoc-exclusions.json`.
  - `posthoc-standard-metrics.csv`: recall, precision, F1, AP50, AP75 and AP50:95 with bootstrap CIs.
  - `posthoc-ap50/`: the AP50 counterfactual, with its Phase B configs, `choice.json`, training and
    validation tables. Its `validate` refuses to run again once its `validation-results.csv` exists.
- **Runs:**
  - `runs/deblurring/sweep-v3-<setting>[-val]`.
  - AP50 counterfactual: `runs/deblurring/sweep-v3-ap50-<setting>[-val]` (four runs).
  - Original frames: `runs/shared/deblur-v3-identity[-val]`.
  - The runs record `working_tree_dirty` and the source hashes.
- **Tests:** `test_sweep_v3.py` checks the label loader and the frame lists.
- **Code edits after the runs** (2026-12-06, after review; no result changes):
  - `sweep.py score` stops if a config has no run, instead of leaving it out of the selection. The
    one exception is the first pass, before any Phase B config has been run.
  - `strength_stem()` builds the Phase B *s* = 1 name in `sweep.py` and `posthoc-ap50/ap50.py`. It
    replaces a split on `-s0p` and fails if a name does not end with its own strength.
  - `sweep.py validate` writes both CSVs before it prints any validation number. The locked run
    printed first; it was not rerun.
  - `methods.py`: the Wiener λ variable is renamed from `strength` to `lam`, because `strength` is
    the blending parameter. A fingerprint over test inputs is byte-identical before and after.
    Because `methods.py` changed, its hash in new runs will differ from the one recorded in these runs.
  - **Check:** after the edits, `score`, `fuse` and `posthoc-ap50/ap50.py train` were rerun on the
    stored runs. They rewrote every tracked CSV, both `choice.json` files and the Phase B configs
    byte for byte, and started no new run.
