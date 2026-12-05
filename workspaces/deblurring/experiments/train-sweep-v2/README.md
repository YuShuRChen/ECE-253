# train-sweep-v2 — strength-blended and region-limited Wiener / Richardson–Lucy

Deblurring workspace (Chi-Han Chiu). Design: [PLAN.md](PLAN.md), dated 2026-12-05 and written before
any v2 run. Scoring follows `results/seven100-v1-review1/EVALUATION_PLAN.md` and the S rule of
`EVALUATION_PLAN_ADDENDUM_2.md` (frozen YOLO11n, frozen threshold 0.0582).

## Summary

- **Decision for both backends: no deblurring (keep the original frame).** No eligible setting
  beat the original frames on the 90 training frames (S 0.1223).
- **v2 fixes v1's validation collapse.** The v1 picks fell to S 0.012 (Wiener) and 0.041 (RL) on
  the 10 validation frames. The v2 picks reach 0.140 (Wiener) and 0.120 (RL), against 0.142 for
  the original frames. They are close to the original but never above it.
- **Detection fusion is the only arm above the original frames, and the gain is small.**
  Fusion merges the original-frame detections with the Wiener ★'s detections. Training ΔS is
  +0.0017 [+0.0006, +0.0030]; on validation it is +0.0079, from one improved frame. Fusion runs
  YOLO twice, so PLAN.md reports it separately and it cannot be ★.
- **Post-hoc analyses** (descriptive, not in PLAN.md) show why preprocessing has little room:
  - Wiener hurts round balls and barely helps elongated ones.
  - Even a label-oracle gate (restore only the elongated balls) adds at most ≈ +0.003 S.
  - On the original frames YOLO misses balls by producing *no box at all*, round and elongated
    alike.

## What changed from v1

Both `wiener` and `richardson_lucy` in `workspaces/deblurring/methods.py` gain two optional
parameters. With the defaults, the output is byte-identical to v1 (tested in
`workspaces/deblurring/tests/test_blend_roi.py`).

- **`strength`** *s* ∈ (0, 1], default 1: output = input + *s* · (restored − input).
- **`roi`**, default off. The restoration is kept only near candidate balls:
  - Candidates come from the shared YOLO11n run on the input frame (confidence 0.01, at most 20
    boxes).
  - Each candidate gets a square of side max(3 × longer side, longer side + 8 × PSF length).
  - The squares are feathered with a Gaussian of σ = 8 px × width / 3840.
  - With no candidate, the output is the input.

Selection uses the training frames only. A setting is eligible if its kept boxes are ≤ 1.5 × the
original's (≤ 69). Eligible settings are ranked by S, then balls matched, then fewer kept boxes,
then closeness to the v1 default.

## Reproduction checks

- **Training:** the v1 picks rerun under the v2 code reproduce their v1 metrics exactly.
  - `wiener-length11`: S 0.1300, 40 matched, 155 kept.
  - `rl-angle45`: S 0.1225, 43 matched, 77 kept.
- **Validation:** the original frames and both v1 defaults reproduce the v1 validation rows exactly.
  - Original: S 0.1422, 5 matched, 12 kept.
  - Wiener default: S 0.1175, 5 matched, 15 kept.
  - RL default: S 0.0955, 5 matched, 10 kept.
- v1 and v2 numbers are therefore directly comparable.

## Training results (90 frames)

ΔS is against the original frames, with a paired 95 % bootstrap CI (seed 253). "b/w" counts the
frames better / worse than the original. "Elong." is the elongated subset (label box long / short
≥ 1.5, 22 frames); it is used for reporting only. The original frames find 8 of those 22 balls.

| Setting | Phase | S | ΔS [95% CI] | Matched /90 | Kept | b/w | Eligible | Elong. S | Elong. found |
|---|---|---:|---|---:|---:|---:|:-:|---:|---:|
| original | — | 0.1223 | — | 43 | 46 | — | — | 0.1433 | 8 |
| v1 wiener-length11 | ref | 0.1300 | +0.0076 [−0.0133, +0.0279] | 40 | 155 | 29/21 | ✗ | 0.1556 | 8 |
| v1 rl-angle45 | ref | 0.1225 | +0.0002 [−0.0135, +0.0118] | 43 | 77 | 29/20 | ✗ | 0.1381 | 8 |
| wiener-l11-s0p5 | A | 0.1173 | −0.0050 [−0.0218, +0.0091] | 42 | 78 | 28/22 | ✗ | 0.1479 | 9 |
| wiener-l11-s0p25 | A | 0.1115 | −0.0109 [−0.0192, −0.0043] | 36 | 42 | 19/27 | ✓ | 0.1403 | 8 |
| wiener-l11-lam0p05 | A | 0.1070 | −0.0153 [−0.0291, −0.0034] | 38 | 50 | 17/31 | ✓ | 0.1347 | 8 |
| wiener-l11-lam0p05-s0p5 | A | 0.1098 | −0.0126 [−0.0206, −0.0062] | 36 | 40 | 14/31 | ✓ | 0.1384 | 8 |
| wiener-l11-lam0p1-s0p5 (Phase-A ★) | A | 0.1150 | −0.0073 [−0.0116, −0.0036] | 39 | 41 | 13/30 | ✓ | 0.1419 | 8 |
| wiener-l7-s0p5 | A | 0.1066 | −0.0157 [−0.0302, −0.0041] | 33 | 45 | 13/30 | ✓ | 0.1379 | 7 |
| rl-l7-s0p5 | A | 0.1159 | −0.0064 [−0.0180, +0.0025] | 37 | 48 | 21/22 | ✓ | 0.1430 | 8 |
| rl-l7-s0p25 | A | 0.1155 | −0.0068 [−0.0181, +0.0013] | 38 | 46 | 23/20 | ✓ | 0.1423 | 8 |
| **rl-l7-it10-s0p5 (RL ★)** | A | 0.1174 | −0.0049 [−0.0164, +0.0036] | 38 | 49 | 24/19 | ✓ | 0.1439 | 8 |
| rl-l11-s0p5 | A | 0.1125 | −0.0098 [−0.0182, −0.0026] | 40 | 50 | 17/29 | ✓ | 0.1381 | 8 |
| rl-l11-it10-s0p5 | A | 0.1150 | −0.0074 [−0.0178, +0.0001] | 38 | 44 | 22/24 | ✓ | 0.1431 | 8 |
| rl-l11-it10 | A | 0.1140 | −0.0084 [−0.0213, +0.0027] | 41 | 58 | 23/25 | ✓ | 0.1386 | 8 |
| **wiener-l11-lam0p1-s0p5-roi (Wiener ★)** | B | 0.1191 | −0.0032 [−0.0066, −0.0002] | 39 | 42 | 21/23 | ✓ | 0.1445 | 8 |
| wiener-l11-lam0p1-s1-roi | B | 0.1093 | −0.0131 [−0.0214, −0.0061] | 33 | 37 | 9/35 | ✓ | 0.1392 | 7 |
| rl-l7-it10-s0p5-roi | B | 0.1158 | −0.0065 [−0.0162, −0.0001] | 36 | 41 | 15/28 | ✓ | 0.1406 | 7 |
| rl-l7-it10-s1-roi | B | 0.1095 | −0.0128 [−0.0244, −0.0037] | 32 | 41 | 11/32 | ✓ | 0.1364 | 7 |

Readings:

- **Blending and stronger regularisation work on false alarms.** Phase A settings keep 40–58 boxes
  against v1's 155; `wiener-l11-s0p5` still keeps 78. But every Phase A setting also loses 1–10
  balls, and S falls below the original.
- **Small differences sit within noise.** Wiener 11 px at *s* = 0.5 (0.1173) is below both
  *s* = 1 (0.1300) and the original (0.1223), not between them. Most CIs span about ±0.01–0.02,
  and v1's 0.1300 CI includes zero.
- **ROI helps only at half strength.**
  - At *s* = 0.5 it raises the Wiener S (0.1150 → 0.1191).
  - At *s* = 1 it is clearly worse (32–33 balls matched).
  - The background is masked in these runs, so restoring the ball neighbourhood itself lowers
    detection. This reading rests on these four runs, without a per-ball image check
    `[UNVERIFIED]`.
- **Elongated balls are not recovered.** On the elongated subset every setting finds 7–9 of the 22
  balls, against 8 for the original frames.

## Phase C — detection fusion (training, no new processing)

Fusion takes, per frame, the union of the original-frame and ★ detections, then applies greedy NMS
at IoU 0.7, keeping the higher confidence. This is the rule of the contrast workspace's
`contrast-combo-v1/fuse.py`. As a check, fusing the original detections with themselves returns
them unchanged.

| Setting | S | ΔS [95% CI] | Matched /90 | Kept | b/w | Elong. S | Elong. found |
|---|---:|---|---:|---:|---:|---:|---:|
| original | 0.1223 | — | 43 | 46 | — | 0.1433 | 8 |
| original + Wiener ★ | **0.1241** | **+0.0017 [+0.0006, +0.0030]** | 43 | 46 | 15/4 | 0.1459 | 8 |
| original + RL ★ | 0.1193 | −0.0030 [−0.0145, +0.0052] | 40 | 51 | 24/8 | 0.1450 | 8 |

## Validation (10 frames, run once after every choice was frozen; descriptive)

The 10 validation frames had already been scored for the v1 picks. v1 validation outputs were also
inspected while PLAN.md was written. **This is a second look, so it is descriptive, not
confirmatory.** None of the original frames' 5 matches is among the 4 elongated balls.

| Setting | S | ΔS [95% CI] | Matched /10 | Kept | b/w | v1 counterpart |
|---|---:|---|---:|---:|---:|---|
| original | 0.1422 | — | 5 | 12 | — | 0.1422 (reproduced) |
| v1 default Wiener (7 px) | 0.1175 | −0.0247 [−0.1301, +0.0630] | 5 | 15 | 3/4 | 0.1175 (reproduced) |
| v1 default RL (7 px) | 0.0955 | −0.0467 [−0.1294, +0.0131] | 5 | 10 | 2/4 | 0.0955 (reproduced) |
| **Wiener ★** (λ 0.1, *s* 0.5, ROI) | 0.1401 | −0.0021 [−0.0664, +0.0743] | 5 | 9 | 2/4 | v1 pick 0.012 (2/10) |
| **RL ★** (10 it, *s* 0.5) | 0.1203 | −0.0219 [−0.0847, +0.0439] | 4 | 6 | 2/4 | v1 pick 0.041 (5/10) |
| original + Wiener ★ | 0.1501 | +0.0079 [+0.0000, +0.0238] | 5 | 14 | 1/0 | — |
| original + RL ★ | 0.1422 | 0.0000 | 5 | 12 | 0/0 | — |

## Post-hoc analyses (not in PLAN.md; written after all v2 results were seen)

These analyses were added after the results, to test two explanations raised in review:

1. some frames do not need deblurring, so restoring them hurts;
2. elongated (streaked) balls are hard for YOLO to recognise.

Ball shape uses the reviewed label box as a blur proxy. Box width includes the ball's own
footprint, so this is not a measured PSF. Both analyses are descriptive. Source:
[posthoc.py](posthoc.py) → `posthoc-dS-by-shape.csv`, `posthoc-miss-types.csv`.

### ΔS by ball shape (training)

ΔS against the original frames, with the change in balls matched in parentheses.

| Setting | < 1.2 (30 frames, 12 found) | 1.2–1.5 (38, 23 found) | ≥ 1.5 (22, 8 found) | Label-oracle gate, all 90 |
|---|---|---|---|---|
| v1 wiener-length11 | −0.0145 (−2) | +0.0224 (−1) | +0.0123 [−0.0002, +0.0265], 7/2 (±0) | +0.0030 [−0.0001, +0.0068] |
| v1 rl-angle45 | **+0.0153 [+0.0053, +0.0260]** (+2) | −0.0087 (−2) | −0.0051 (±0) | −0.0013 |
| wiener-l11-s0p5 | −0.0213 (−2) | +0.0022 (±0) | +0.0046 (+1) | +0.0011 |
| Wiener ★ | **−0.0050 [−0.0108, −0.0006]** (−2) | −0.0044 (−2) | +0.0013, 6/2 (±0) | +0.0003 |
| wiener-l11-lam0p1-s1-roi | −0.0193 (−5) | −0.0134 (−4) | −0.0040 (−1) | −0.0010 |
| RL ★ | +0.0011 (−1) | −0.0129 (−4) | +0.0007 (±0) | +0.0002 |
| rl-l7-it10-s1-roi | −0.0057 (−3) | −0.0219 (−7) | −0.0068 (−1) | −0.0017 |

The label-oracle gate applies the setting only to the ≥ 1.5 frames and keeps the original
elsewhere. It uses labels, so no image-only gate can reach it; it is an upper bound.

- **Partly consistent with explanation 1.** Wiener hurts the round balls (for the Wiener ★ the CI
  excludes zero) and is level or slightly positive on elongated balls.
- **The upside is small.** No setting finds more than one extra elongated ball. Even the
  label-oracle gate on v1's best Wiener adds ≈ +0.003 S, about the size of the fusion gain.
- **RL does not fit the pattern.** v1 RL 45° helps the round balls and not the elongated ones, and
  the middle group is mixed.

### Why balls are missed on the original frames

Each ball on the original frames falls into one of four types:

- **matched:** a box with IoU ≥ 0.5 at or above the threshold;
- **low conf.:** a box with IoU ≥ 0.5, but below the threshold;
- **bad box:** a box centred inside the label box, but with IoU < 0.5;
- **nothing:** no stored box (confidence ≥ 0.05) near the ball.

Sizes are medians at the detector input: frame width / imgsz 1280, i.e. ÷3 for training and ÷1.5
for validation.

| Split | Shape | Balls | Matched | Low conf. | Bad box | Nothing | Long × short (px) |
|---|---|---:|---:|---:|---:|---:|---|
| train | < 1.2 | 30 | 12 (40 %) | 0 | 1 | 17 | 20.2 × 17.3 |
| train | 1.2–1.5 | 38 | 23 (61 %) | 0 | 1 | 14 | 15.3 × 11.8 |
| train | 1.5–2 | 18 | 7 (39 %) | 0 | 0 | 11 | 17.3 × 10.0 |
| train | ≥ 2 | 4 | 1 (25 %) | 0 | 0 | 3 | 16.7 × 8.0 |
| validation | < 1.2 | 2 | 1 | 0 | 1 | 0 | 21.0 × 19.0 |
| validation | 1.2–1.5 | 4 | 4 | 0 | 0 | 0 | 23.0 × 16.0 |
| validation | 1.5–2 | 3 | 0 | 0 | 0 | 3 | 26.0 × 14.7 |
| validation | ≥ 2 | 1 | 0 | 0 | 0 | 1 | 42.7 × 12.0 |

- **Misses are recognition failures.** Almost every miss is "nothing": YOLO gives no box near the
  ball at all. There are 2 "bad box" cases on training, both at IoU 0.47–0.49, and no "low conf."
  cases. So the IoU ≥ 0.5 rule is not unfairly rejecting correct boxes on streaked balls.
- **Explanation 2 holds only for strongly streaked balls.** Those are missed more often: 1/4 at
  ≥ 2 on training, and 0/4 elongated on validation, where the 1.5× downscale keeps more of the
  streak. On training, round balls are missed as often as mildly elongated ones (40 % vs 39 %
  matched), so elongation is not the main cause of misses there. These groups are very small.
- **Deblurring does not recover the elongated misses** (±0 in every setting). Either the fixed
  horizontal PSF does not shorten the streak (ball crops inspected for PLAN.md showed no visible
  shortening), or the streak is not what blocks recognition.
- **A likely mechanism.** At the detector input, an 11 px streak on a 4K training frame shrinks to
  about 3.7 px. Restoration at full resolution therefore adds ringing and edge doubling for little
  sharpening that the detector can see. On the 1080p validation frames the streak stays at about
  7 px, which fits the stronger ringing seen there. This is arithmetic plus reasoning; blur was not
  measured at the detector input `[UNVERIFIED]`.

## Deviations from PLAN.md

- **v1 defaults on validation.** PLAN.md lists "the v1 default" and budgets one run. Both backends'
  v1 defaults were run, matching the v1 validation layout. No choice depends on them.
- **Post-hoc analyses.** The two analyses above are not in PLAN.md and are labelled as post-hoc.
- **v1 "kernel twice too long at 1080p" explanation.** PLAN.md already notes that the label boxes
  do not support it (median streak ≈ 11 px in both splits). It still appears in
  `results/best-settings-v1/README.md` and `reports/project-update/script_template.md`; those
  files are not changed here.

## Limits

- **Data:**
  - one training session;
  - blurred and sharp balls are pooled for selection;
  - 10 validation frames from one other session, already seen once.
- **Method:** a fixed PSF cannot adapt to each ball's streak.
- **Proxy:** the shape groups use label boxes as a blur proxy.
- **Timing:** mean preprocessing time per frame comes from each run's `run.json`, from single
  runs on a shared CPU, not benchmarked `[UNVERIFIED]`. It is 0.68 s for Wiener 11 px and 0.83 s
  with ROI (one extra YOLO pass).

## Files and commands

Run from the repository root, in order:

```bash
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py prepare
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py run reference
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py run phaseA
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py score
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py run phaseB
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py score
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py fuse
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py validate
uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/posthoc.py
```

- **Configs and results:**
  - `configs/`: Phase A, Phase B and reference configs.
  - `train-results.csv` and `choice.json`: Phases A/B and the frozen ★s.
  - `fusion-train-results.csv`: Phase C.
  - `validation-results.csv`: validation. `validate` refuses to run again once this file exists.
  - `posthoc-*.csv`: the post-hoc analyses.
- **Runs:**
  - `runs/deblurring/sweep-v2-<setting>[-val]`.
  - Original frames: `runs/shared/deblur-v2-identity[-val]`.
  - All runs share one code / model / detector snapshot. They were made before any commit, so
    they are recorded with `working_tree_dirty`; the source hashes are stored.
