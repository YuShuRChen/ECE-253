# Curated results

Keep small aggregate metrics tables, experiment summaries, and selected figures
here when experiments are complete. No reviewed-ground-truth accuracy or preprocessing-gain results exist yet.
Unlabeled first-baseline diagnostics (prediction counts, confidence observations
and paired previews) are generated under `output/diagnostics/`; they are not AP,
precision/recall or performance-improvement evidence. Store large per-frame predictions, processed images, and run logs with
the versioned data/experiment artifacts instead of GitHub.

Every reported experiment should identify its code commit, dataset revision,
split manifest, model checkpoint/checksum, preprocessing parameters, and detector
settings. Original and processed images must use the same held-out frames.
