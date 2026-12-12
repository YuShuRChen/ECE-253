# Rochester sampled paired comparison v1

Frozen December 11, 2026, before detector inference on this source.

- Dataset: downloaded video SHA-256
  `4d7f11f63c98add307df1da88c5cca5d5b3df71e9c42cb290ea483a846c1431e`
  and CSV `ce46dbf0ddb88e26edd06d766db3b2fc44fb1deb928bb84c2143c4663ddb93c2`.
- Select frame IDs `range(0,12000,30)`: 400 frames, one per second at the
  downloaded 30 fps. Preserve native 1920 x 1080 RGB. No content-, annotation-,
  artifact-, or detector-based sampling or frame exclusions. The unlabeled tail
  remains excluded. This is a sampled single-match cohort, not all 12,000 frames.
- Evaluate all 15 fixed configurations from the completed Roboflow experiment's
  `record.json`; copy their values, with no parameter changes. No training.
- Use its same fine-tuned YOLO11n SHA-256
  `270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`,
  `imgsz=1280`, saved confidence floor .05, operating confidence .25, NMS .7,
  maximum detections 100, CPU. Method backends remain as previously configured.
- Each frame has one primary predicted ball location: center of the
  highest-confidence ball box at confidence >= .25. Ties use saved prediction
  order. Select using confidence only, never the ground-truth location.
- A visible target is a hit if Euclidean center error <=
  `.0075 * hypot(1920,1080)` = 16.521803775617236 pixels. Every visible reference
  remains in the location-recall denominator. A wrong-location prediction is
  both one false positive and one missed visible target. A prediction on a
  publisher-absent frame is one false positive; abstention there is one true
  negative. Absence labels describe the in-play ball, not exhaustive object
  annotations of the entire scene.
- Report primary top-one location recall, point precision, F1, frame correctness,
  wrong locations, visible abstentions, and absent-frame false alarms. These are
  point/task metrics, not box IoU, box AP, or exhaustive multi-object precision.
- Separately report any-box target recall (any retained box center near the
  reference), total retained boxes, and extra boxes beyond the primary box.
  These reveal the cost of multiple detections without treating them as reviewed
  full-frame negatives. Fixed half/double-radius top-one recall is a secondary
  sensitivity check, never a criterion for changing the primary radius.
- Pair each method against original on identical IDs; report recoveries and
  losses. No frame-independent significance claims: all frames come from one
  correlated source match. Keep the existing external results and PDF unchanged.
- Use the canonical processing and detection runners in batches of 25 frames.
  Verify input/output hashes, native output geometry, and model/config identity
  before scoring. Retain all predictions, per-frame scores, run manifests,
  source snapshots, and checksums. Because local free disk is limited, remove
  only generated batch PNGs after verification; preserve fixed example frames
  0, 3000, 6000, 9000, plus at most the first two examples of each paired hit
  recovery/loss and absent-frame false-alarm recovery/loss per method. This
  example selection affects display only, never metrics or processing.
