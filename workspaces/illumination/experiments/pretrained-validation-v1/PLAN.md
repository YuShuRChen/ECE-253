# Pretrained YOLO illumination comparison — 2026-12-05

Fixed before generating this experiment's predictions. The user requested a
comparison using the current detector. The configured COCO-pretrained YOLO11n is
restored from its pinned official asset; Yuan Lin's fine-tuned checkpoint is not
present locally and is not substituted or retrained in this experiment.

## Inputs and paired arms

- Score only the 10 validation frames of `seven100-v1-review1`, with one reviewed
  reference ball per frame. Verify the reviewed-label hash against the review
  record and every input PNG hash against the frozen frame manifest.
- Arms: identity, standard MSR, highlight-protected MSR, standard Flare7K++ Uformer,
  highlight-protected Uformer. Use the existing four illumination YAML configs
  without tuning any processing or model parameters after seeing these results.
- Every arm uses the exact same native RGB inputs, original stored dimensions,
  fixed HLG annotation conversion, detector checkpoint, class mapping, inference
  settings and source-code snapshot. Keep the old results separate.
- The 4,352-frame archive is not scored because it has no new reviewed labels.
  This experiment does not assign issue tags or claim issue-specific accuracy.

## Model, threshold and metrics

- `configs/detector.yaml`: YOLO11n, SHA-256
  `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`,
  class 32 (`sports ball`), image size 1280, inference confidence floor 0.05,
  NMS IoU 0.7, max 100 predictions, detector device CPU for all arms.
- Reuse the already frozen operating confidence threshold
  **0.058215562254190445** from the original-input training comparison in
  `results/seven100-v1-review1/scoring-record.json`. Do not choose a threshold on
  the ten validation frames. Verify the old threshold record's model/settings
  match this detector.
- Primary: reference balls found at the operating threshold with one-to-one
  IoU >= 0.5 matching; report counts and recall.
- Secondary: AP50 over all predictions retained above the inference floor;
  mean best-matched confidence × IoU over all frames (S, zero for a miss);
  predicted-box count, precision lower bound and matched center error.
- Report per-frame gains/losses and paired differences in S versus identity.
  No parameter selection or method revision is performed in this experiment.
- Use the existing tested matching/AP/scoring helpers. Check paired input,
  output, model, detector and code hashes before scoring.

## Scope and persistence

These ten selected frames come from one validation recording visit; neighboring
frames are correlated. One reference ball changes recall by ten percentage
points. There is one reviewer, no second review, no reviewed ball-absent frames,
and potentially other unlabeled balls. Precision is a lower bound; unmatched
boxes are not automatically verified false positives. This is a small exploratory
comparison using a generic COCO detector, not a final benchmark or confirmation
of performance with the missing fine-tuned model.

Keep full processed images, predictions, code snapshots and detection overlays
under the ignored run directory. Keep the dated plan, compact aggregate/per-frame
metrics and run/checkpoint references in this experiment directory. Never
replace source frames, reviewed labels, original evaluation plans or earlier runs.
