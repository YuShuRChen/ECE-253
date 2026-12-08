# Combined-artifact result slide

Inserted before the discussion as visible slide 10. The discussion becomes
visible slide 11. The old hidden contrast slide remains hidden. Existing slide
content is preserved, with page markers updated from /10 to /11.

The slide compares 11 frozen inputs on both original-only AI all-three-artifact
candidates with human-confirmed ball boxes. The original records the highest
S_ref (0.4036), most settings tie at one of two targets, and none recover B100.
It explicitly identifies this as a two-case development illustration, with AI
artifact selection and precision lower bounds. It does not claim an independent
all-artifact benchmark or a universal best method.

`prepare.py` derives every number and crop from
`workspaces/illumination/experiments/combined-artifacts-cases-v1/` and actual saved
predictions. `assets.json` records source hashes and native crop coordinates.
`build_slide.mjs` authors the editable slide through Artifact Tool.
`install_slide.py` installs it in the source package and proves that existing
slide XML changes only in page markers. `slide-content.json` preserves the copy,
table and speaker notes. The PNG preview shows the final LibreOffice rendering.

Use the project uv detector/illumination environment for `prepare.py`. For the
builder, set `PRESENTATION_HELPERS` to the presentation skill's
`container_tools/artifact_tool_utils.mjs` and `RUNTIME_NODE_MODULES` to its bundled
modules. Pass a temporary workspace with `source.pptx` and `build/` to
`node build_slide.mjs <workspace>`, then run
`python install_slide.py <workspace>` with lxml. Validate and render the staged
candidate before replacing the main deck.
