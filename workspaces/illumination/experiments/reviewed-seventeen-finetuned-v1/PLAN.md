# Broader available reviewed data — 2026-12-06

The user asked for broader statistics than seven selected examples. Frozen before
new processing/scoring: use all **17 reviewed frames outside the fine-tuned
detector's training set** currently available: the ten original validation
frames from seven100-v1-review1 plus the user's seven illumination-targets-v1
reviews. Exclude all 90 detector-training frames. Retain source labels, session
identities and original validation/unassigned split roles. This is three visits,
eight clips, previously used development/validation examples; not an independent
final test. No training, tuning or new labels.

Compare original, large-image Uformer, protected large-image Uformer and the
existing resize-only control. These are the current method and its declared
baseline/control; no new method selection or parameter search. Use existing
configs exactly, including strength 0.5. Process full native RGB frames through
canonical implementations. The original HLG/SDR annotation views are unchanged.
No human boxes or crops enter processing or detection.

Use the fixed fine-tuned YOLO checkpoint
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`,
class 0, image size 1280, inference floor 0.05, NMS IoU 0.7, max 100, CPU.
Operating confidence stays 0.25 and match IoU >= 0.5. Primary metric is matched
reviewed references / 17. Report the old ten and new seven separately as well
as pooled, and per-frame gains/losses. AP50 uses the retained floor under the
same selected-reference annotation protocol. S is the existing mean reference-
match confidence x IoU proxy, with zero for misses.

The old ten label one reference per image without exhaustive all-ball coverage
or artifact review. Therefore aggregate precision is a lower bound, and
unmatched predictions across the 17 must not be called verified false positives.
Do not pool the seven-frame exhaustive false-positive counts into a claim about
all 17. No negative-image false-alarm rate or clean-reference restoration score.

Verify original replay against both earlier fine-tuned original runs, all input/
output/native geometry/model/config identities, and an independent match count.
Keep all cases and failures, including disagreement with the seven-frame result.
No confidence interval/significance claim at this selected, correlated sample.
The remaining archive cannot support accuracy estimates without additional
human labels. A genuinely broader evaluation should label a fixed representative
sample across the new clips before inspecting its preprocessing outcomes.
