# Development annotation protocol

## Source of truth

`data/frames/pilot-v1/frames.json` records immutable extracted frame IDs, stored-raster
coordinates, source video SHA-256, decoded timestamps, session IDs, development role,
and extraction recipe. Do not annotate a separately resized screenshot.

`make annotations` creates `data/annotations/pilot-v1/annotations.json` from that
manifest. It is a starting template, not completed ground truth. Unreviewed frames
have `objects: null`; only a human-confirmed ball-absent frame has `objects: []`.
The command preserves an existing annotation file instead of overwriting edits.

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
- The new three clips retain unassigned sessions/splits. Upload batch dates do not
  establish capture dates or independent sessions.
- Do not move closely related clips or derivatives across train/validation/test.
- Annotation files belong with versioned data on HF when released, not bulk Git files.
- Do not give labels, ball boxes, or label-derived crops to a test-time method.
- Accuracy evaluation and a common fine-tuned detector remain subsequent work.
