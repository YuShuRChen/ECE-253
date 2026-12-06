# finetune-a-v1 results (2026-12-05)

Plan: [PLAN.md](PLAN.md). Checkpoint `models/checkpoints/finetune-a-v1/yolo11n-ball-original.pt`
(record in `checkpoint.json`; the pinned `models/pretrained/yolo11n.pt` is unchanged). Training
used only the 90 original training frames; Ultralytics names the single class `item`.

## Validation (10 frames, same fine-tuned model for every arm)

| Arm | S | ΔS vs original [95 % CI] | Found @ 0.25 | AP50 | Kept boxes | Mean conf | Mean IoU |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Original | 0.3474 | — | 5 / 10 | 0.570 | 11 | 0.60 | 0.81 |
| CLAHE L+b\* | 0.3442 | −0.0032 [−0.0176, +0.0128] | 5 / 10 | 0.567 | 14 | 0.61 | 0.80 |
| Decorrelation (robust-v6) | **0.3715** | +0.0241 [−0.0005, +0.0607] | **6 / 10** | 0.583 | 16 | 0.65 | 0.81 |
| CLAHE → decorrelation | 0.3659 | +0.0185 [−0.0339, +0.0799] | **6 / 10** | **0.585** | 18 | 0.67 | 0.77 |

Pretrained reference (same frames, threshold 0.058): original S 0.142, 5 / 10.

- Fine-tuning on 90 original frames raises S on validation from 0.14 to 0.35, mostly by
  raising confidence (0.45 → 0.60) and box fit (IoU 0.66 → 0.81).
- With the shared fine-tuned model, decorrelation and the combination find one more ball than
  the original and have the highest S and AP50, but every CI includes zero and they keep more
  boxes (16–18 vs 11), i.e. more false alarms. CLAHE alone shows no difference.
- Ten validation frames from one session; one ball = 10 %. Descriptive, not a confirmed gain.

## Training frames (fit check only: the model was trained on these 90 original frames)

| Arm | S | Found @ 0.25 | Wrong boxes @ 0.25 |
| --- | ---: | ---: | ---: |
| Original | 0.7299 | 90 / 90 | 0 |
| CLAHE L+b\* | 0.7169 | 90 / 90 | 0 |
| Decorrelation | 0.7303 | 90 / 90 | 0 |
| CLAHE → decorrelation | 0.7083 | 89 / 90 | 1 |

The model has memorized the training frames, so these numbers are not accuracy. Validation
wrong boxes @ 0.25 (kept − found): original 6, CLAHE 9, decorrelation 10, combination 12.
