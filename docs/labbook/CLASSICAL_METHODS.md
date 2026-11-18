---
title: "Classical Methods — Metric-Driven Tuning Sheet"
lang: en
---

# 1. Parameters and decision metrics

**Status:** the values below are implementation defaults and proposed tuning trials, not measured winners. Use the current 90-training/10-validation batch with the human-reviewed labels (`seven100-v1-review1`). All lengths/scales are native pixels; method input/output remains full-size RGB uint8.

| Method / parameter | Baseline → proposed trial | Hold fixed | Metrics to plot against parameter | Reject / investigate when |
|---|---|---|---|---|
| Wiener PSF length | 7 → {3,7,11,15} | Angle, λ, padding | Synthetic RMSE/PSNR; reblur RMSE; recall; center error; ring gain | Synthetic alignment fails, target splitting, or lower residual without task gain |
| Wiener PSF angle | 0° → {0°,45°,90°,135°} | Length, λ | True/assumed angle-mismatch curve; coverage; center error; ring gain | Kernel follows background edges; hard cases disappear |
| Wiener λ | 0.01 → {0.001,0.01,0.1} | PSF, geometry | Task PR/FP-image; reblur RMSE; ROI/ring gain; endpoint delta | Ring amplification/clipping grows without acceptable task benefit |
| Wiener padding | 16 → {8,16,32} | PSF, λ | Edge-near synthetic RMSE; border change; time | Wrap/border artifacts or cost with no quality gain |
| RL iterations | 20 → {5,10,20,40} | PSF, ε, initialization | Error vs iteration; task outcomes; ring gain; p95 time | Residual keeps falling while error/false alarms rise; stop before this region |
| RL ε | 1e-6 on RGB/255 → {1e-7,1e-6,1e-5} | PSF, iterations | Finite/black-input tests; dark-region changes; endpoint delta | Instability or dark-region damage; ε is not a physical noise estimate |
| RL initialization | Positive-floor observed → positive constant control | PSF, iteration cap | Synthetic convergence; task/cost trajectories | Apparent gain depends on an unreported initialization change |
| MSR σ scales | {5,15,45} → ×{0.5,1,2} | Log floor, mapping | Luminance CNR; Lab separation; dark-ring gain; recall/FP-image | More texture/halo with no detection benefit |
| MSR log ε | 1 in RGB 0–255 → {0.5,1,2} | Scales, mapping | Near-black stability; CNR; endpoint occupancy | Noise amplification; do not reuse RL's differently scaled ε |
| MSR output percentiles | (1,99) → {(0.5,99.5),(1,99),(2,98)} | Gaussian/log settings | Endpoint delta; CNR/Lab distance; recall and FP-image | Contrast score rises through clipping/color damage |
| CLAHE tile grid | 8×8 → {4×4,8×8,16×16} tiles | Clip limit, Lab L-only | CNR/Lab separation; tile-boundary continuity; recall; ring gain | Noise/seams grow or small-target detection deteriorates |
| CLAHE clip limit | 2 → {1,2,4} | Grid, color conversion | CNR; endpoint delta; extra responses; task PR | Local contrast rises but false alarms or saturated pixels increase |
| Decorrelation covariance/floor/gain | Not implemented; specify support, eigenvalue regularization and gain cap first | RGB convention, region policy | Near-singular-color stability; Lab separation; endpoint delta; task outcomes | Weak covariance directions explode, color shifts create false targets |

**Primary task metrics require reviewed validation data.** Until then, numerical tests can identify instability but cannot establish a detector improvement. No empirical preprocessing results for the current batch are recorded here. Use training frames for development and bounded tuning; keep validation for frozen comparisons and clearly mark any later reuse for parameter selection.

# 2. Metric definitions and traps

| Metric | Calculation / preferred direction | Limit |
|---|---|---|
| Reconstruction RMSE, PSNR/SSIM | Compare restored with known aligned clean image; error down, PSNR/SSIM up | Synthetic or genuinely paired data only |
| Reblur residual | RMSE(k * saved uint8 output − observed), target ROI | Fixed documented PSF; lower can mean noise overfit or the wrong model, not task benefit |
| Luminance CNR | Absolute ROI/ring mean-gray difference / √(sum of variances) | Larger is only a separation proxy; zero variance is undefined |
| Lab separation | Norm of mean Lab(ROI) − mean Lab(ring) | Larger can also reflect artificial color changes |
| ROI/ring gradient gain | Processed/raw squared Sobel energy | No universal optimum; ringing and texture can raise it |
| Outside-box MAE | Mean absolute RGB processed−raw change outside ROI | Preservation proxy; not reconstruction quality |
| Endpoint delta | Change in pixels with any channel exactly 0/255 | Net occupancy, not measured floating-point clipping events |
| Center error / box IoU | Native-pixel and diagonal-normalized center distance; box intersection/union | Always report matched count and detection coverage; compact streaks complicate IoU |
| Recall / FP-image / AP50 | Frozen detector, reviewed labels, one-to-one matching | Main selection criteria; score only against reviewed labels |
| CPU cost | Repeated p50/p95 preprocessing+YOLO and peak memory | Fix resolution, threads, warm-up and I/O policy |

For evaluation, use the same reference ROI and 16-pixel ring across every candidate setting. Derivative computation needs a one-pixel halo outside that ring. These evaluation regions must never guide held-out preprocessing. Record the endpoint fractions **before and after**, not only their difference, when diagnosing clipping.

# 3. Bounded experiment and selection recipe

1. **Correctness:** verify unit-sum/centered PSF, angle sign, forward/adjoint, constants, black inputs, boundaries and input immutability. Use independent synthetic blur; inspect padding separately.
2. **One-family trajectories:** first PSF mismatch, then λ or RL iteration count. For contrast methods, vary scales/grid before output mapping/clip limit. Do not launch the complete Cartesian product immediately.
3. **Budget:** propose no more than 12 full-frame settings per standard backend in the first training-data development stage; give adapted variants a comparable budget. Log failures. Freeze the actual budget and constraints before running.
4. **Screen damage/cost:** record CNR, residual, ring/outside changes, endpoint occupancy and CPU time. Reject numerical failures and limit violations; proxy improvement alone is insufficient.
5. **Select on the task:** compare precision/recall/AP50 and FP-image on reviewed training data at a common training-selected detector threshold, plus center error with coverage. Prefer the least costly setting among statistically/descriptively comparable feasible choices; retain raw if no setting meets the predefined task/damage/cost requirements. Freeze the choice before the current validation comparison.
6. **Lock and test:** independent held-out sessions once; report gains, unchanged cases and losses. A setting chosen after inspecting test results is exploratory and needs new confirmation data.

**Per-trial record:** ID; split/sessions; parameter tuple; fixed controls; target/negative counts; task metrics; center error+count; residual; CNR/Lab separation; ROI/ring gain; outside MAE; endpoint fractions; p50/p95 time; peak memory; decision and reason. No ad-hoc weighted sum after seeing results.

# 4. Implementation notes

- **Wiener:** W=H*/(|H|²+λ). For 0<λ≤1 and |H|≤1, gain ≤1/(2√λ); the current λ=0.01 permits 5× gain. The current DC gain is 1/1.01. Smaller λ is not automatically better. Visible streak width includes the ball footprint and is not a measured PSF length.
- **RL:** observed-image positive initialization, float32 updates, periodic forward/adjoint on a reflect-padded domain, final uint8 clipping only. More iterations can fit noise; low reblur residual is not enough.
- **MSR:** shared-channel percentile mapping, equal-weight scales, reflected Gaussian filtering. This is not MSRCR. Output mapping is part of the method and must be logged.
- **CLAHE:** uint8 Lab L only; retained a/b does not guarantee unchanged RGB chroma after conversion. At 4K, 8×8 tiles means 480×270-pixel tiles. OpenCV clipLimit is normalized, not a literal maximum histogram count of two.

Sources: [OpenCV motion deblurring](https://docs.opencv.org/4.x/d1/dfd/tutorial_motion_deblur_filter.html), [CLAHE tutorial](https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html), [CLAHE implementation](https://github.com/opencv/opencv/blob/4.x/modules/imgproc/src/clahe.cpp). Repository configs and per-run source snapshots define the actual implementation.
