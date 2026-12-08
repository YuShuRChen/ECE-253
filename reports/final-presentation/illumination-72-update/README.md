# Illumination results on the confirmed 72-image batch

Updated visible slide 7 and the discussion (now visible slide 11), including speaker notes, from the completed
`workspaces/illumination/experiments/reviewed-72-finetuned-v1` comparison. The
native table contains all six arms, recall, precision lower bounds and S_ref.
The source dataset has 72 images and 78 approved target boxes. It has no
confirmed exhaustive full-frame coverage or artifact-specific subgroup.

The top image row shows B090, where MSR and protected MSR recover a missed
target with fine-tuned YOLO. The lower row uses T08 (IMG_0530_f000015), the user's
requested ground false-alarm case. The same wide ground area shows original
versus MSR with the COCO-pretrained YOLO at its fixed 0.0582 threshold. Numbered
red callouts correspond to actual retained predictions. MSR reduces five false
alarms to zero, but both versions still miss the reviewed real ball. The
fine-tuned YOLO already has zero false alarms on this frame. The slide explicitly
separates this pretrained illustration from the fine-tuned statistics.

The right table reports recall percentages and retains all gains and losses,
including the one original match lost by both Uformer versions on the 72-image
batch. The separate seven
fully reviewed images illustrate a verified precision benefit from reducing
false-positive boxes. That cohort is not pooled with the 72-image lower bound.

`slide-content.json` records the displayed copy and values. `assets.json` traces
the six actual prediction overlays to native saved outputs and crop coordinates.
`prepare_slides.py` reads the completed CSV and source predictions, then calls
`prepare_ground_example.py` for the wide original-only T08 display and explicit
model/threshold qualification. `build_slides.mjs` uses Artifact Tool and preserves the
template. `preserve_package.py` installs those authored edits while preserving
unrelated source parts. Preview PNGs show the final LibreOffice rendering.

For rebuilding, place the pre-update PPTX in a temporary workspace as
`source.pptx`, with a `build/` subdirectory. Its SHA-256 was
`6980c7ea24a8ce40d5d4e2ebc8fde0b81563f02e9b82c80ba90548dcea731c08`.
Run `prepare_slides.py` with the project uv environment. Set `PRESENTATION_HELPERS`
to the installed presentation skill's `container_tools/artifact_tool_utils.mjs`
and `RUNTIME_NODE_MODULES` to its runtime modules. Run
`node build_slides.mjs <workspace>`, then
`python preserve_package.py <workspace>` with lxml available. Validate and render
the resulting `<workspace>/build/candidate.pptx` before replacing the main deck.
