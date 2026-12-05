# train-sweep-v2 — artifact-limited Wiener / Richardson–Lucy (plan dated 2026-12-05, before any v2 run)

Owner workspace: deblurring (Chi-Han Chiu). Follows `results/seven100-v1-review1/EVALUATION_PLAN.md`
and the S-based selection of `EVALUATION_PLAN_ADDENDUM_2.md`, with the additions below. Any change
after the first v2 run needs a new, dated plan.

## Why a second sweep

train-sweep-v1 picked Wiener 11 px (training S 0.130, 40/90 balls, **155** kept boxes) and RL 45°
(S 0.1225, 43/90, 77 kept boxes); the original frames give S 0.1223, 43/90, 46 boxes. On the 10
validation frames both fell well below the original (Wiener S 0.012, 2/10; RL S 0.041, 5/10).
What we found afterwards:

- **Full-frame ringing.** Wiener with an 11 px horizontal PSF puts periodic vertical stripes over
  the whole background (court fence, poles, people), and RL doubles edges. Seen on ball crops of one
  training and two validation frames; the stripes are much stronger on the 1080p validation frames,
  which YOLO downsizes 1.5× instead of 3×. The ball streak itself is not visibly shortened.
- **Most balls are not strongly blurred.** Using the reviewed box shape as a proxy (long / short
  side), the median is 1.31 on training; only 22/90 training balls reach 1.5 and 4/90 reach 2.
  A global restoration therefore changes ~70 sharp balls and the sharp background.
- **Streaks are mostly horizontal and ~11 px long in both splits.** 75/90 training and 9/10
  validation boxes are wider than tall; the median |width − height| is 10.5 px (training) and
  11 px (validation). The v1 explanation "the kernel is twice too long at 1080p" is not supported
  by these boxes. RL's 45° pick was a tie with 135° (both S 0.1225, level with the original).

Box shape is a proxy, not a measured PSF (the lab book notes that streak width includes the ball
footprint). These observations shape the v2 settings; they are not results.

## Data use and disclosure

- **Selection uses only the 90 training frames** (labels `seven100-v1-review1`).
- The 10 validation frames were already scored for the v1 picks, and v1 validation outputs were
  inspected when this plan was written (the ringing observation above). **v2 validation is
  therefore a second look and is reported as descriptive, not confirmatory.** It is run once, after
  every v2 choice is frozen, and nothing changes after it.
- Labels never reach a preprocessing function. The "elongated" subset below is defined from label
  boxes and is used for reporting only, never for selection or as an input.

## Method changes (all optional; defaults reproduce v1 outputs exactly)

Both `wiener` and `richardson_lucy` gain:

1. **`strength`** *s* ∈ (0, 1], default 1: output = input + *s* · (restored − input), computed in
   floating point before the final rounding and clipping. (Same idea as the contrast workspace's
   blend.)
2. **`roi`**, default off. When on, the restoration is kept only near candidate ball regions:
   - Candidates come from the shared YOLO11n (`configs/detector.yaml` weights, `imgsz`, classes,
     NMS IoU) run on the **input frame** with a proposal confidence of 0.01, at most 20 boxes. This
     uses only the image, never labels.
   - Each candidate gives a square centred on the box, side = max(3 × the box's longer side,
     longer side + 8 × PSF length), clipped to the frame. The union of squares is the mask.
   - The mask is feathered with a Gaussian of σ = 8 px × (frame width / 3840), and the output is
     input + *s* · mask · (restored − input).
   - No candidate → output = input (identity fallback).
   - Cost: one extra YOLO pass per frame. Limitation: a ball with no candidate box at 0.01 cannot be
     changed, so ROI can raise confidence and IoU on candidates but cannot find a ball the
     detector does not propose at all.

Tests to add before any run: *s* = 1 and `roi` off give byte-identical output to the current code
on a real frame; *s* → 0 returns the input; `roi` with no candidates returns the input; shape,
dtype and input immutability.

## Settings

Everything not listed stays at the v1 default (angle 0°, pad 16, RL ε 1e-6). Angle is fixed at 0°
(horizontal) because of the box-shape statistics and v1's angle family.

### Phase A — strength, regularisation, iterations (training, 12 runs)

| Backend | Setting | Length | λ / iterations | *s* |
|---|---|---:|---:|---:|
| Wiener | wiener-l11-s0p5 | 11 | λ 0.01 | 0.5 |
| Wiener | wiener-l11-s0p25 | 11 | λ 0.01 | 0.25 |
| Wiener | wiener-l11-lam0p05 | 11 | λ 0.05 | 1 |
| Wiener | wiener-l11-lam0p05-s0p5 | 11 | λ 0.05 | 0.5 |
| Wiener | wiener-l11-lam0p1-s0p5 | 11 | λ 0.1 | 0.5 |
| Wiener | wiener-l7-s0p5 | 7 | λ 0.01 | 0.5 |
| RL | rl-l7-s0p5 | 7 | 20 it | 0.5 |
| RL | rl-l7-s0p25 | 7 | 20 it | 0.25 |
| RL | rl-l7-it10-s0p5 | 7 | 10 it | 0.5 |
| RL | rl-l11-s0p5 | 11 | 20 it | 0.5 |
| RL | rl-l11-it10-s0p5 | 11 | 10 it | 0.5 |
| RL | rl-l11-it10 | 11 | 10 it | 1 |

References rerun under the v2 code snapshot (all runs must share one code/model/detector
snapshot): identity, v1 ★ `wiener-length11`, v1 ★ `rl-angle45`. The two v1 picks must reproduce
their v1 training metrics exactly; if not, stop and investigate before scoring anything.

### Phase B — region-limited restoration (training, 4 runs)

For each backend, take the Phase-A ★ parameters and run them with `roi` on, at the ★'s strength
and at *s* = 1.

### Phase C — detection fusion (training, no new processing)

For each backend's final ★: union of the original-frame and ★ detections per frame, greedy NMS at
IoU 0.7 keeping the higher confidence (the rule used in the contrast workspace's
`contrast-combo-v1/fuse.py`). Detector outputs only. Reported **separately** as detection-level
fusion (YOLO runs twice); it is not a preprocessing setting and cannot be ★.

## Selection (training frames only)

- **Eligible:** kept boxes at the frozen threshold ≤ 1.5 × identity's (≤ 69 with identity at 46).
  This targets v1's false-alarm failure; ineligible settings are still reported.
- **Rank** eligible settings by S (Addendum 2); ties → more balls matched at the frozen threshold →
  fewer kept boxes → closer to the v1 default.
- Phase-A ★ per backend feeds Phase B; the **final ★** per backend is the best eligible setting
  over Phases A and B.
- If no eligible setting has S above identity, that backend's decision is "no deblurring"; its ★
  is still validated and reported.

## Validation (once, after all choices are frozen)

Run on the 10 validation frames: identity, the v1 default, each backend's final ★, and each
backend's fusion. Report against identity.

## Reporting

For every setting, including failures: S, ΔS vs identity with a paired 95 % bootstrap CI
(`analysis/secondary_metrics.bootstrap_mean_ci`, seed 253), balls matched at the frozen threshold,
kept boxes, detections at any confidence, mean confidence and mean IoU of detected balls, frames
better / worse than identity, and mean preprocessing time. Also report S and balls matched on the
**elongated subset** (box long / short ≥ 1.5: 22 training, 4 validation frames) for identity, the
v1 picks and the final ★s.

## Runs and budget

Runs land in `runs/deblurring/sweep-v2-<setting>` (`-val` for validation); the identity
reference in `runs/shared/deblur-v2-identity` (`-val`). 12 + 3 references in Phase A, 4 in
Phase B, 2 fusions, validation 1 + 1 + 2 runs plus 2 fusions. At v1's 1–2 s preprocessing per 4K
frame, Phase A is roughly 1–1.5 h on CPU `[UNVERIFIED estimate — detection time not measured]`.
Do not edit any snapshot-hashed file (methods, configs, scripts) while runs are in progress.

## Limits

Single training session; blurred and sharp balls are pooled for selection. A fixed PSF still cannot
adapt to each ball's streak; per-ball PSF estimation is a later step. Ten validation frames from one
session, already seen once, cannot establish a difference.
