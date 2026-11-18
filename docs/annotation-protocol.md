# Development annotation protocol

## Source of truth

`data/frames/seven100-v1/frames.json` records the current 100 immutable native frame
IDs, coordinates, source hashes, timestamps and session-grouped train/validation
assignments. All selected PNGs live in that same directory. Do not annotate a
separately resized screenshot.

`make annotations` uses the generic `data/frames/pilot-v1/frames.json` to create
`data/annotations/pilot-v1/annotations.json`; it does not create or replace the
curated batch above. It is a starting template, not completed ground truth. Unreviewed frames
have `objects: null`; only a human-confirmed ball-absent frame has `objects: []`.
The command preserves an existing annotation file instead of overwriting edits.

### Current seven-video batch: seven100-v1

The user selected **100 total: orders 001–090 train, 091–100 validation**. The
original four clips supply 29/21/30/10 training frames; IMG_2041/2044/2045 supply
3/3/4 validation frames. The user confirmed that the new three clips share a
session distinct from the old four; no clip or recording session crosses the split.
The new session ID `new-three-session-01` records that grouping, not a capture date.

- Frame/source manifest: `data/frames/seven100-v1/frames.json`.
- Tracked selection and split index: `data/manifests/annotation-seven100-v1.csv`.
- Proposed labels: `data/annotations/seven100-v1/proposals.json`, with separate
  `train.json` and `validation.json` views of the same drafts.
- Review entry: `output/annotations/seven100-v1/index.html` (pages 1–9 train,
  page 10 validation).

Every selected frame has an AI visually identified ball proposal; in the v1 drafts
human `objects` remain null. Chi-Han Chiu reviewed all 100 frames on 2026-11-17 and accepted every proposal unchanged; no second review has been performed. The reviewed revision
`seven100-v1-review1` (`data/manifests/seven100-v1-review1.json`, built by
`scripts/apply_seven100_review.py`) copies each accepted proposal into `objects` and
makes all 100 frames scoring-eligible. Issue tags remain unreviewed (`null`), and a
second-member sample review is still owed.
The current proposed objects are preserved during asset consolidation. Native coordinates are
3840×2160 for SDR and 1920×1080 for the new HLG annotation views. Apply the fixed
conversion in `docs/annotation-hlg-policy.md` identically in future paired arms.
No boxes guide that conversion. Build review artifacts with
`uv run --frozen python scripts/build_annotation_seven.py` from the current labels
and native frame files; the script refuses to overwrite human
annotations. Bulk data remain ignored by Git. The current batch is published in
private HF storage; `data/manifests/seven100-v1-release.json` records the verified
revision. Follow `docs/huggingface/README.md` to restore it.

Only two sessions and ten selected validation frames are available. Resolution
and SDR/HLG domain also differ with the split. This is a small validation set,
not a final independent test set or a basis for a generalization claim.

## Object labels

Use original extracted-image pixel coordinates, with origin at the upper left.
Each visible ball object should have:

- `bbox_xyxy`: `[left, top, right, bottom]`, enclosing all discernible visible extent;
- `center_xy`: `[x, y]`, the midpoint of the visible streak when blurred;
- `blur_length_px` and `blur_angle_degrees` when reliably measurable (otherwise null);
- `visibility`: `visible` or `partial`.

A streak midpoint is an image annotation target, not instantaneous physical ball
position. For ambiguous/fully occluded targets, mark an ignore region where reliable,
otherwise exclude the frame from primary scoring and record the reason. Do not turn
these into negative examples. For frame-level issue flags, `null` means unreviewed;
`true` or `false` must follow a human review. Issues may co-occur.

Set `annotation_status` to `reviewed`, record `annotator`, and have another member
review a sample, emphasizing blur. Mark `second_review` independently. No automatic
bounding boxes or detector outputs count as verified ground truth.

## Example reviewed object

```json
{
  "bbox_xyxy": [100, 200, 140, 214],
  "center_xy": [120, 207],
  "blur_length_px": 26,
  "blur_angle_degrees": 0,
  "visibility": "visible"
}
```

The coordinates above are a format example, not an annotation of any supplied frame.

## Leakage and provenance

- The original four clips are development-only and share one session.
- The new three clips are grouped as `new-three-session-01` and reserved for
  validation based on explicit user confirmation, not upload/container dates.
- Do not move closely related clips or derivatives across train/validation/test.
- Annotation files belong with versioned data on HF when released, not bulk Git files.
- Do not give labels, ball boxes, or label-derived crops to a test-time method.
- Accuracy is scored only against `seven100-v1-review1` under
  `results/seven100-v1-review1/EVALUATION_PLAN.md`; a common fine-tuned detector remains subsequent work.
