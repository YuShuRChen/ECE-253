# finetune-a-v1: one shared YOLO fine-tuned on original frames (design A), 2026-12-05

Fixed before training and before any fine-tuned validation result was seen.

- **Model:** YOLO11n from the pinned COCO checkpoint, one class (`sports ball`),
  `imgsz` 1280, 60 epochs, batch 4, seed 0, deterministic, default Ultralytics
  augmentation, Apple MPS. Final weights = last epoch (no checkpoint selection).
- **Training data:** the 90 original (unprocessed) training frames with reviewed labels
  `seven100-v1-review1` (single reviewer). Validation frames/labels are not used in training.
- **Evaluation:** the same fine-tuned checkpoint on the 10 validation frames for four arms,
  each produced with the existing configs: original, CLAHE L+b\* (adapt-v1 selected),
  decorrelation (robust-v6 selected), CLAHE → decorrelation (combo-v1 selected).
  Detector settings as shared (`conf` 0.05, NMS IoU 0.7, max 100, `imgsz` 1280), class 0.
- **Metrics:** S, AP50, and balls found at a confidence threshold of **0.25** (Ultralytics'
  default, fixed in advance; the old 0.058 threshold was frozen for the pretrained model).
  Training-frame scores are reported only as a fit check, not as accuracy.
- **Limits:** 90 training frames from 4 clips; 10 validation frames from 3 new clips, so one
  ball = 10 %. Design A favours the original input because the model learns from it.
