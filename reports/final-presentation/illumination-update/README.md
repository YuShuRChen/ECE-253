# Illumination presentation update

Updated stored slide 7 and the illumination discussion on stored slide 11 (visible slide 10) on December 6, 2026. Both slides include revised speaker notes and source references. The existing template, hidden old contrast slide, and teammates' slides are preserved.

The seven-frame table comes from `workspaces/illumination/experiments/reviewed-seven-finetuned-v1/summary.csv`. It uses the fine-tuned YOLO11n checkpoint at input size 1280, confidence 0.25 and matching IoU 0.5. “Extra” counts unmatched predictions, including duplicates, in these seven fully reviewed positive images. It is not a negative-image false-positive rate. S is the existing experiment's mean confidence times IoU score, with zero for misses.

The broader comparison comes from `workspaces/illumination/experiments/reviewed-seventeen-finetuned-v1/summary.csv`: protected large-policy Uformer finds 9/17 reference balls, versus 8/17 on originals, with one gained match and none lost. Both find 5/10 in the earlier validation cohort. These selected, correlated development examples do not establish generalization or an isolated low-light benefit. Large-policy Uformer changes scaling, stitching and residual handling together; native-policy Uformer and resize-only do not add matches on the seven examples.

The 72 newly confirmed images contain 78 approved boxes, as recorded in `workspaces/illumination/experiments/broader100-review-v1/confirmation-record.json`. Their artifact flags, complete-frame coverage and preprocessing comparison remain pending. The other 28 frames are deferred, not negatives. No new preprocessing or detector experiment was run for this presentation update.

`assets/` contains byte-identical saved detection overlays from `runs/illumination/reviewed-seven-finetuned-v1/inspection/`. Cyan is the human reference, green a matched prediction and red an unmatched or duplicate prediction. Captions distinguish subthreshold original boxes from detections at the fixed threshold. T01 illustrates the Uformer recovery beside flare; T03 illustrates MSR raising a weak ball proposal above threshold. Both also have blur and contrast issues.

`slide-content.json` preserves the displayed table, example captions, notes and sources. The PNG previews show the final LibreOffice rendering. Package integrity, layout and Artifact Tool re-import checks passed. Existing geometry warnings on untouched slides 1, 8 and hidden slide 10 remain outside this edit.

## Rebuilding

Use the pre-update deck from commit `6f48a1d` as `source.pptx` inside a temporary workspace with a `build/` subdirectory. The local presentation runtime must provide `@oai/artifact-tool`; set `PRESENTATION_HELPERS` to its skill's `container_tools/artifact_tool_utils.mjs` module. Run `node build_slides.mjs <workspace>`, then `python preserve_package.py <workspace>` with `lxml` installed. The result is `<workspace>/build/candidate.pptx`. The packaging step installs Artifact Tool-authored slide edits while retaining unrelated source parts. Validate and render the candidate before replacing the main deck.
