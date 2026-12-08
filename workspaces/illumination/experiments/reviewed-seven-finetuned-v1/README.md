# Fine-tuned YOLO on the same seven reviewed frames — 2026-12-06

The fine-tuned checkpoint improves matching on this selected batch. With original
images it matches T02, T04 and T06: **3/7**, compared with pretrained YOLO's 1/7
at its recorded threshold. The models' operating thresholds differ (0.25 versus
0.058215562254190445). At the same numeric threshold 0.25 the comparison is 3/7
versus 0/7. Original-input AP50 using the same saved floor 0.05 increases from
0.0102 to 0.3679. These seven selected development examples do not establish
overall model superiority or generalization.

All 56 processed lossless PNGs are reused byte for byte from the preceding
pretrained experiment. Only the detector changes. No training, new restoration,
parameter tuning, label changes or split assignment occurs. The dated
[plan](PLAN.md) was frozen before fine-tuned inference on this batch.

## Preprocessing results with fine-tuned YOLO

All counts below use confidence >= 0.25 and IoU >= 0.5 against the user's complete-
frame labels. Unmatched counts describe these seven positive images, not a
general false-alarm rate on negative images.

| Input | Matched / 7 | Unmatched predictions | AP50 | Gained/lost vs original |
| --- | ---: | ---: | ---: | --- |
| Original | 3 | 6 | 0.3679 | 0/0 |
| MSR | 4 | 22 | 0.4728 | +T03 / none |
| Protected MSR | 4 | 10 | 0.4560 | +T03 / none |
| Native Uformer | 3 | 6 | 0.3679 | none / none |
| Protected native Uformer | 3 | 6 | 0.3619 | none / none |
| Large-image Uformer | 3 | 4 | 0.4286 | +T01 / -T06 |
| Protected large-image Uformer | 4 | 6 | 0.4626 | +T01 / none |
| Resize-only control | 3 | 5 | 0.3393 | none / none |

Protected large-image Uformer adds T01 while retaining the three original
matches and the original aggregate unmatched count. This is the most balanced
observed recall/unmatched-count tradeoff among these recorded arms, not a
validated method selection. Standard MSR has the highest AP50, while adding
substantially more unmatched detections at the fixed operating point. The
different metrics therefore do not identify one universal winner.

## Presentation examples and boundaries

**T01, ball beside a colored flare:** original best-overlap prediction has
confidence 0.0648 and IoU 0.310; native Uformer and resize-only also fail the
match. Large-image Uformer gives confidence 0.6617, IoU 0.566; its protected
variant gives 0.3301, IoU 0.550. Both become counted matches as the colored flare
is visibly reduced. The large policy changes scale, stitching and residual
reconstruction together, so this does not isolate flare removal as the cause.
The user's local-illumination flag is false on T01; describe it as a ball beside
flare, not a proven glare-caused failure.

**T03, a streak against building/fence detail:** MSR changes confidence from
0.0643 to 0.7951 at almost unchanged IoU (0.668); protected MSR gives 0.6435 and
IoU 0.708. This is a fixed-confidence-threshold recovery of an already localized
weak prediction. Local illumination impairment is not confirmed by the human;
blur and contrast coexist. Protected MSR reduces standard MSR's aggregate
unmatched detections from 22 to 10, still above original input's six.

**T06, streak overlapping a background light:** fine-tuned original input already
matches it at confidence 0.2966, IoU 0.765. Large-image Uformer retains good
overlap (0.764) but confidence falls to 0.2494, just below 0.25. The protected
version stays matched at 0.3091, IoU 0.767. This supports preservation under the
fixed threshold; it is a very small baseline threshold crossing, not disappearance
of the ball or proof that the highlight mask specifically caused the retention.

Use `runs/illumination/reviewed-seven-finetuned-v1/index.html` to inspect every
frame and arm with fine-tuned overlays. Native lossless inputs are in each arm
directory. Slide-ready raw crops with model-specific captions include:

- `T01-uformer-large-context.jpg` and `T01-uformer-large-ball.jpg`;
- `T03-msr-ball.jpg` and `T03-msr-context.jpg`;
- `T06-uformer-large-ball.jpg` for the preservation/threshold tradeoff.

No presentation file is edited. All frames and failed methods remain visible.

## Reproduction, provenance and limits

Use the verified `finetune-a-v1` checkpoint SHA-256
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`,
class 0 (`item`, the trained single pickleball class), image size 1280, saved
confidence floor 0.05, NMS IoU 0.7, max 100 and CPU. The threshold comes from
the existing fine-tuning plan and was not chosen here. Confidence/S are not
calibrated across checkpoints; compare matches/AP rather than confidence alone.

`summary.csv` gives fine-tuned metrics, `per-frame.csv` gives matches and
localization details, and `model-comparison.csv` includes both models at their
recorded thresholds, shared 0.25, and shared 0.05. `record.json` pins labels,
inputs, original processing/code, model/config and plan. `verification.json`
records identical PNG inodes/hashes, paired identities, native geometry and an
independent match recount.

```sh
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/reviewed-seven-finetuned-v1/run.py
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/reviewed-seven-finetuned-v1/report.py
```

The runner refuses an existing run version. The report consumes saved outputs
without model execution. Existing images/runs and user reviews remain unchanged.
Bulk assets and annotations remain ignored; no upload, commit or push occurs.
Seven references, five clips, two unassigned visits, one reviewer and correlated
pairs limit interpretation. Only T06 has human-confirmed local illumination
impairment. T04 was accepted from a pretrained proposal. There are no reviewed
negative images or clean restoration targets, and this is not an independent
final test.
