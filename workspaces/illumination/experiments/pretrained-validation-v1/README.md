# Current-YOLO illumination comparison — 2026-12-05

On the ten reviewed validation frames, the original input has the highest mean
confidence × IoU score. Standard and adapted Uformer match exactly the same five
reference balls as the original. Highlight-protected MSR improves on standard MSR
and has the highest AP50 in this small set, but its recall matches the original
and its confidence × IoU score remains lower.

This run uses the configured **COCO-pretrained YOLO11n**, not Yuan Lin's unavailable
fine-tuned checkpoint. All five arms share the same ten input images, detector
weights/class mapping/settings and code snapshot. The frozen operating confidence
threshold is **0.058215562254190445**; predictions are retained from 0.05 for AP50
and S. Processing defaults were fixed before inference and were not changed after
viewing validation results. See [the dated plan](PLAN.md), [run record](record.json)
and [independent recount](verification.json).

| Arm | Matched / references | Recall | AP50 | Mean score S | ΔS vs original | Kept boxes | Gained / lost vs original |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 5 / 10 | 0.50 | 0.4333 | 0.1422 | — | 12 | 0 / 0 |
| Standard MSR | 4 / 10 | 0.40 | 0.3333 | 0.0793 | −0.0629 | 15 | 1 / 2 |
| Adapted MSR | 5 / 10 | 0.50 | 0.4929 | 0.1188 | −0.0234 | 11 | 1 / 1 |
| Standard Uformer | 5 / 10 | 0.50 | 0.4114 | 0.1406 | −0.0016 | 12 | 0 / 0 |
| Adapted Uformer | 5 / 10 | 0.50 | 0.4114 | 0.1419 | −0.0003 | 12 | 0 / 0 |

A match requires one-to-one IoU >= 0.5 and confidence at the frozen operating
threshold. S averages the highest-confidence reference match's confidence × IoU
over all ten frames, with zero when no reference match exists above the inference
floor. AP50 uses that full retained prediction list and therefore need not rank
methods the same way as recall at one operating threshold. Adapted MSR has six
reference matches above the 0.05 inference floor; one falls below the operating
threshold, leaving five at the reported operating point.

## The MSR gain/loss pair

Adapted MSR gains a thresholded match on `IMG_2045_f000036` and loses one on
`IMG_2041_f000000` relative to the original. The original already predicts the
ball in the gained frame with confidence 0.5911, but its box has IoU 0.4860 and
falls just below the matching cutoff. Adapted MSR changes it to confidence 0.3803
and IoU 0.5048. This gain is a small localization-threshold crossing, not evidence
that the model newly recognized an otherwise undetected ball.

In the lost frame, the original predicts confidence 0.2023 and IoU 0.7831. Adapted
MSR predicts a well-overlapping box (IoU 0.8240), but confidence drops to 0.0504,
below the frozen 0.0582 threshold. These examples explain why the higher AP50 does
not establish a consistent improvement over the original input.

## Reproducibility and inspection

- Model SHA-256:
  `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`.
- Ultralytics 8.4.215; sports-ball class 32; image size 1280; NMS IoU 0.7;
  confidence floor 0.05; max 100 boxes; detector CPU for every arm.
- Uformer restoration uses the pinned Flare7K++ weights and the same native tile
  settings for standard and adapted variants. Its actual MPS runtime is recorded.
- The original baseline reproduces the earlier original-input validation values:
  five matches, AP50 0.4333, S 0.1422. Standard MSR also reproduces its prior values.
- The independent evaluator recount agrees for matches, recall, AP50, kept-box
  count and precision lower bound. A separate S aggregation agrees as well.
- All processing outputs, predictions, code snapshots and runtime metadata are
  retained under `runs/illumination/pretrained-validation-v1/`. The offline
  `index.html` shows every frame across all five arms, with full-frame detection
  overlays and evaluation-only reference crops. The crop boxes are used only
  after inference for inspection; neither preprocessing nor YOLO receives them.

`summary.csv` contains aggregate metrics; `per-frame.csv` records reference-match
confidence, IoU, S and gained/lost operating-point matches. `run.py` reuses the
canonical shared processing/detection code and existing scoring helpers. The
record includes the frozen plan/runner/config/code/model/input/output hashes.
`verify.py` independently recounts saved predictions; `render.py` reads saved
results without running or modifying a model. Earlier experiments are preserved.

## Limits

These ten deliberately selected frames come from one recording visit; nearby
frames are correlated. One ball changes recall by ten percentage points. Labels
have one reviewer, no second review, no reviewed negative frames and one selected
reference ball per frame. Other real balls may be unlabelled, so unmatched boxes
are not automatically false positives and precision is a lower bound. Artifact
flags remain unreviewed; these are not glare-specific accuracy measurements.

The results describe this small exploratory set with a generic COCO detector.
They do not establish broad improvement, equivalence between methods, or results
with the fine-tuned model. No setting is selected or revised using these validation
outcomes. The unlabelled 4,352-frame archive and the frozen reviewed labels are
unchanged.
