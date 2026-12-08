# Uformer inference-scale audit — 2026-12-06

Before inference, freeze G1 (`IMG_0529_f000120`) and E3
(`IMG_0530_f000030`) from the earlier shortlist. Use full native RGB inputs,
the same pinned Flare7K++ weights and frozen fine-tuned YOLO configuration.
The two source frames remain unassigned session-003 development discoveries.

Five arms: original, existing native-tile Uformer (512 pixels, overlap 64),
resize-only control (short side 512 then bicubic return to native size),
upstream-large Uformer, and upstream-large with the existing highlight-protected
blend. Do not change any default configs or select parameters from these outcomes.

The pinned upstream test_large.py differs in both scale and reconstruction:
resize the short side to 512 with PIL's RGB default interpolation, process
512-pixel segments at stride 256 with sequential linear overlap blending, take
the first three output channels, floor to RGB uint8, form an absolute difference
against the resized input, bicubic-resize that residual, and take an absolute
difference against the native input. Preserve the authors' two absolute
differences rather than silently replacing them with signed subtraction.
NumPy float32 blending and MPS support are explicit platform departures; validate
against the original pinned ImageProcessor class and literal PIL reconstruction.
No gamma correction or legacy light-source blend applies with --flare7kpp.

Verify upstream local source bytes against UPSTREAM.json, the model checksum,
native output geometry, identical input coverage and paired detector settings.
Compare the fresh default-native output and original predictions with the prior
glare-pair run to check for regressions. Validate learned reference output against
the upstream-class oracle within one uint8 level. The independent synthetic
segment oracle covers landscape/portrait/square and irregular final overlaps.

After inference inspect the predeclared G1 flare/E3 ball regions and the already
recorded follow-up E3 flare region. Report native pixel changes and spatially
associated prediction confidence; these are not restoration-quality or accuracy
scores. Inspect resize-only outputs to identify smoothing effects. Save both
low-resolution network/reference intermediates and native outputs for audit.
These two examples have pending human review; do not score AP, recall, S,
precision, or verified false positives. Prepare a larger review set separately,
selecting its original images without using these processing outcomes.
