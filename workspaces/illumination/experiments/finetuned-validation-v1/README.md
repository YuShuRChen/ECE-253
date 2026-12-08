# Fine-tuned YOLO illumination comparison — 2026-12-05

Both MSR variants match six of the ten reviewed reference balls, one more than
the original input. Highlight-protected MSR has the highest mean confidence ×
IoU score S, while the original input has the highest AP50. Both Uformer variants
match the same five frames as the original. These observations describe a small,
previously used validation set; they do not establish a general improvement.

| Arm | Matched / references | Recall | AP50 | Mean score S | ΔS vs original | Kept boxes | Gained / lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 5 / 10 | 0.50 | 0.5703 | 0.3474 | 0.0000 | 11 | 0 / 0 |
| Standard MSR | 6 / 10 | 0.60 | 0.5500 | 0.3449 | −0.0025 | 17 | 1 / 0 |
| Highlight-protected MSR | 6 / 10 | 0.60 | 0.5462 | 0.3538 | +0.0064 | 17 | 1 / 0 |
| Standard Uformer | 5 / 10 | 0.50 | 0.5686 | 0.3498 | +0.0024 | 13 | 0 / 0 |
| Highlight-protected Uformer | 5 / 10 | 0.50 | 0.5686 | 0.3489 | +0.0015 | 12 | 0 / 0 |

Matches require confidence ≥ **0.25** and one-to-one IoU ≥ 0.5. The operating
threshold comes from the existing fine-tuning plan. AP50 uses predictions retained
at the 0.05 inference floor. S averages the highest-confidence reference match's
confidence × IoU across all ten frames, including predictions below the operating
threshold; a frame scores zero if no prediction has IoU ≥ 0.5 above the floor.
Consequently, S and AP50 can rank methods differently from thresholded recall.

## What changed in the detections

Both MSR variants gain `IMG_2045_f000144` and lose no operating-point matches.
The original already has an overlapping prediction (IoU 0.7955), but its confidence
is only 0.0665. Standard MSR raises confidence to 0.5723 at IoU 0.7688;
highlight-protected MSR gives confidence 0.3486 at IoU 0.7877. This gain crosses
the fixed confidence threshold; it is not a previously absent box becoming
localized. Both Uformer variants retain overlapping predictions below threshold
on this frame (confidence 0.0773 and 0.0698).

Highlight-protected MSR has a higher aggregate S than standard MSR, with the same
thresholded reference matches. Its AP50 is slightly lower. Both MSR variants keep
17 boxes across the ten frames, compared with 11 for original input. Since only
one reference ball is labeled per frame, additional unmatched boxes may include
real unlabeled balls; they are not all verified false positives. The precision
lower bounds are 0.4545 for original and 0.3529 for either MSR variant.

## Reproduction and inspection

- Detector: Yuan Lin's shared `finetune-a-v1` YOLO11n, class 0 (`item`), trained
  on the 90 original training images. Checkpoint SHA-256:
  `270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`.
- Model source: `CourtRef/ece-253-models` at revision
  `d8f147cdfb9c66092e9b39032519a8e86351b74c`.
- All arms use image size 1280, confidence floor 0.05, NMS IoU 0.7,
  max 100 predictions, CPU and Ultralytics 8.4.215.
- All 50 lossless processed PNGs are reused byte for byte from the earlier
  pretrained-model comparison, after verifying their input/config/code/output
  hashes. Every detector prediction is fresh. No processing parameter changed.
- The original-input baseline reproduces the previously recorded fine-tuned
  result: five matches, AP50 0.5703, S 0.3474. An independent recount using the
  shared evaluator agrees for all five arms; a separate S aggregation also agrees.

See [the frozen plan](PLAN.md), [aggregate metrics](summary.csv),
[per-frame metrics](per-frame.csv), [checksum record](record.json) and
[verification](verification.json). Full predictions, source snapshots, exact PNGs,
and post-inference reference crops/full-frame overlays are retained under
`runs/illumination/finetuned-validation-v1/`; open its `index.html` for inspection.
The crops and reference boxes are used only after inference, never as inputs to
restoration or detection. `render.py` reads saved results without running models.

`run.py` refuses to overwrite an existing experiment and requires the preserved
pretrained processing runs. `verify.py` recounts saved predictions. Run the latter
with the project environment, for example:

```sh
uv run --frozen --extra detector python workspaces/illumination/experiments/finetuned-validation-v1/verify.py
```

## Scope

The ten selected frames come from one visit and include neighboring frames. One
ball changes recall by ten percentage points. Labels have one reviewer, one
selected reference per image, no reviewed negatives and no reviewed artifact
flags. This validation set has already been used in development comparisons; it
is not an independent final test or an artifact-specific evaluation. The 4,352
unlabeled archived frames are not scored. No settings are selected or tuned from
these results, and earlier experiments and reviewed data are preserved.
