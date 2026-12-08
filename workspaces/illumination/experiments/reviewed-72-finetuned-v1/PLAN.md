# Confirmed 72-image comparison — December 6, 2026

The user requested preprocessing comparison on the 72 images whose proposed
ball boxes they confirmed in chat, followed by presentation updates. This new
dated protocol authorizes selected-reference scoring of those accepted boxes;
it does not change the source review's general scoring-eligibility field,
artifact flags, split assignments or complete-frame coverage.

Use all 72 accepted images and all 78 approved boxes from
`data/annotations/broader100-review-v1/review-1.json`, pinned by the confirmation
record. Keep the 28 deferred originals excluded and explicitly unreviewed, not
negatives. The original 100-image sample used metadata-only equal-visit sampling
before restoration, but the 72-image subset conditions on an annotatable ball.
Some boxes originated as detector proposals and were accepted unchanged.
These correlated frames cover 15 clips in two already-used development visits;
they are not an independent final test or an isolated glare/low-light subset.

Compare original, standard MSR, protected MSR, large-policy Uformer, protected
large-policy Uformer and resize-only. Use the exact configurations recorded in
`reviewed-seven-finetuned-v1/record.json`. Native-tile Uformer is not rerun: the
current presentation compares the large-policy version. No parameter search,
threshold selection, fine-tuning or label-derived processing crop. All methods
receive full native RGB images through the canonical processing runner. The
original arm may hardlink verified lossless RGB source images.

Keep the same fine-tuned YOLO11n, checkpoint SHA-256
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`,
class 0, input size 1280, saved floor 0.05, NMS IoU 0.7, max 100 boxes and CPU.
Operating confidence is 0.25; reference matching requires IoU >= 0.5. Use
canonical descending-confidence, one-to-one matching so one prediction cannot
count for two references. Primary outcome: matched approved boxes / 78. Also
report per-reference gains/losses, per-session and per-clip counts, and the
number of frames with all approved boxes matched. Preserve every result.

For multiple-ball images, define S_ref as mean confidence times IoU per approved
box after one-to-one matching at the saved 0.05 floor; unmatched references score
zero. It can be nonzero for boxes below the operating threshold. This extends
the earlier single-reference score without duplicating predictions. It is
reference-weighted, not the earlier per-image average. Keep this distinction
explicit. Mean IoU at the operating threshold is conditional on matched boxes.
Unmatched predictions and reference AP50 are diagnostics against incomplete
coverage, not verified false positives or full-scene precision/AP.

Recompute original predictions and require exact geometry/confidence/class
replay against the saved original-only batch. Verify label, input, output,
model, config and source identities and independently recount maximum possible
reference matches as a diagnostic of greedy matching. Inspect examples from
gains, losses and unchanged cases. Do not tune after inspecting outcomes or
discard unhelpful images. Report aggregate tradeoffs even if they disagree with
the earlier seven-frame examples. No image-level significance claim from these
correlated, selected development frames.
