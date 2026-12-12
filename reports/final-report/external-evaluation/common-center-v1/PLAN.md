# Common center-location rescoring

December 11, 2026. Post-hoc saved-prediction analysis requested by the user after
the separate box-IoU and Rochester point results were inspected. This is not a
new blind test or a change to the frozen inference experiments.

- Preserve all old results and all 15 fixed preprocessing/detector configurations.
  Run no inference, training, preprocessing, label editing or parameter search.
- Reuse all 83 Roboflow v6 test frames and the previously fixed 400 Rochester
  frames (`range(0,12000,30)`; 359 present, 41 absent). Never pool the cohorts.
- Use the identical fine-tuned checkpoint and saved predictions. Select one
  primary ball box per frame by highest confidence >= 0.25, breaking ties by
  saved order. Do not use references to select predictions.
- Roboflow reference centers are the midpoints of the one published box per
  frame. Rochester supplies normalized center/presence labels, already mapped
  to its downloaded raster. Box midpoints are center proxies, not a new manual
  ball-center annotation.
- Define normalized error as `100 * Euclidean_distance / hypot(width,height)`.
  A hit requires error <= 0.75% of image diagonal: 6.788225 pixels at 640 x 640,
  16.521804 pixels at 1920 x 1080. Use stored-raster coordinates in both cohorts;
  this does not undo Roboflow's aspect-ratio stretching.
- Location recall counts every publisher-visible reference, including wrong
  predictions and abstentions. Wrong locations are FP and FN in the single-point
  task. Publisher-absent Rochester frames contribute FP/TN, not center errors.
  Roboflow has no absent examples and no independently certified exhaustive
  scene annotations; point precision remains relative to its selected reference.
- Report median normalized center error over **all visible frames with a primary
  prediction**, including wrong locations, plus the number `n` of such frames.
  Save the mean and pixel errors too. Abstentions have undefined error, never
  zero error. Report recall and coverage beside conditional center error; lower
  conditional error alone cannot establish better performance.
- Reproduce every Rochester original point score and summary exactly, then add
  error summaries. Freeze the original scorer; use the new geometry-general
  scorer for both cohorts and reuse its existing summary-count implementation.
- Keep original IoU/AP tables. Add one common-metric table and explain changes
  in abstract, data, evaluation, results, discussion and summary. Identical metric
  formulas do not make image populations, label conventions or source independence
  equivalent. Make no pooled or frame-independent statistical superiority claim.
