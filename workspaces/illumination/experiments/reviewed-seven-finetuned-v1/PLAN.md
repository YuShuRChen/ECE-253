# Fine-tuned detector on the same seven reviewed frames — 2026-12-06

Frozen before fine-tuned inference/scoring on this batch. The user requested
checking whether the fine-tuned YOLO improves matching. Use all seven imported
reviews and all eight full-frame processing arms from reviewed-seven-pretrained-v1,
including failed methods and the resize-only control. No new selection, labels,
processing parameters or training. Sessions/splits remain unassigned. This is a
selected development comparison from five clips and two visits, not a final test.

Reuse all 56 processed lossless PNGs byte for byte after verifying source,
processing config/code/input/output hashes. Use canonical detector inference
with the recorded checkpoint
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`,
class 0 (`item`, the single-class pickleball label), image size 1280, confidence
floor 0.05, NMS IoU 0.7, max 100 and CPU. Record checkpoint manifest and detector
config identities. No model is downloaded or retrained.

Primary fine-tuned operating confidence is the pre-existing **0.25**, fixed in
the fine-tuning plan. Apply IoU >= 0.5 and canonical greedy one-to-one matching.
Report matches/reference count, unmatched predictions on these human-confirmed
fully labeled positive images, AP50 at the saved floor, matched IoU and S using
the same definitions as the pretrained comparison. Preserve per-frame gains and
losses relative to fine-tuned original input.

For pretrained-versus-fine-tuned comparison, report each recorded operating
threshold explicitly (pretrained 0.058215562254190445, fine-tuned 0.25). Also
recount both at confidence 0.25 and the shared 0.05 saved floor. AP50 uses that
same saved floor for both models. Confidence scores/S are not calibrated across
checkpoints; do not interpret higher confidence alone as improved accuracy.
No threshold is selected from these results.

Use the unchanged human boxes, including T06's discernible visible streak and
the user's full-frame confirmations. T04 was human-accepted from a pretrained
proposal; its original exact overlap is not an independent localization check.
Only T06 has human-confirmed local illumination impairment. Nearby frames are
correlated and this batch was selected for development difficulty. Retain these
limits beside presentation claims; no generalization or overall model-ranking
claim is established from seven examples.

Render raw images and new model-specific overlays/comparison strips from saved
outputs, without editing the presentation. Verify native geometry, paired
identities, exact prior PNG reuse, and independently recount matches. Record
run/plan/code/model/label/prediction identities. Keep earlier runs unchanged.
