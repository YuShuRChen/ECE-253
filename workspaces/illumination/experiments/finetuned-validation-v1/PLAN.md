# Fine-tuned YOLO illumination comparison — 2026-12-05

Fixed before generating this experiment's fine-tuned predictions. The user
requested rerunning the five-arm illumination comparison with Yuan Lin's
verified shared fine-tuned YOLO11n checkpoint. The earlier pretrained-model
experiment and all its outputs remain unchanged.

## Frozen inputs, processing and model

- Score the same ten validation frames of `seven100-v1-review1`: one reviewed
  reference ball per frame, one reviewer, one recording visit. Verify label,
  source-image and processed-image hashes and retain the existing split.
- Arms: original, standard MSR, highlight-protected MSR, standard Flare7K++ Uformer,
  highlight-protected Uformer. Use exactly the same existing method configs and
  processed PNGs as `pretrained-validation-v1`. No parameters are selected or
  changed after viewing either experiment's validation outcomes.
- Reuse processing only after checking its code snapshot, complete input coverage,
  method config, source snapshot and every output hash against the current code
  and inputs. Preserve exact image bytes in fresh run directories; generate new
  predictions for every arm. Reuse no detector predictions or scoring outputs.
- Detector: `workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml`;
  checkpoint SHA-256
  `270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`,
  5,572,954 bytes, single class 0 (`item`). The recorded training uses the 90
  original reviewed training frames, 60 epochs, and final-epoch weights.
- Keep detector inference settings identical across all arms: image size 1280,
  confidence floor 0.05, NMS IoU 0.7, max 100 predictions, CPU.
- Operating confidence threshold **0.25**, fixed in the existing fine-tuning
  experiment plan. Do not reuse or reselect the pretrained model's 0.0582
  threshold. Checkpoint, class mapping and threshold differences must be explicit
  in any cross-model discussion.

## Scoring and reporting

Use the same tested matching/scoring helpers as the prior experiment. Primary:
reference matches with one-to-one IoU >= 0.5 at the fixed operating threshold;
report counts and recall. Secondary: AP50 over the confidence-floor predictions;
mean best-reference confidence × IoU (S, zero for no eligible match); prediction
count, precision lower bound and matched center error. Report per-frame gains
and losses and delta S against the original-input arm. Independently recount
saved predictions before interpreting results. Check whether the original-input
baseline reproduces the previously recorded fine-tuned validation baseline.

The 4,352-frame archive is not scored because it has no new reviewed labels.
This experiment assigns no artifact tags and makes no issue-specific accuracy
claim. No retraining or threshold/preprocessing tuning is performed.

## Scope and persistence

Ten selected frames from one visit are exploratory, correlated observations;
one ball changes recall by ten percentage points. There is no second reviewer
or reviewed negative set, and only one selected reference is labeled per image.
Unmatched boxes are not automatically verified false positives. The same small
validation set has already been used in development comparisons, so this is not
an independent final test. Keep previous results, original videos, frame files
and labels intact. Store complete new predictions, processing-reuse provenance
and overlays under `runs/`; keep compact metrics and immutable references here.
