# Glare example and control — 2026-12-05

Fixed before running these processing arms. Compare the previously proposed G1
(`IMG_0529_f000120`, apparent spectral-flare distraction) and E3
(`IMG_0530_f000030`, already detected ball in a hazy scene). Both are native
3840 × 2160 SDR frames from session 003; their split remains unassigned.

Run original identity, standard MSR, highlight-protected MSR, standard Flare7K++
Uformer and highlight-protected Uformer through the canonical shared pipeline.
Keep all current method configs unchanged. The adapted pairs add only the shared
input-only highlight blend: threshold 0.95, minimum area fraction 0.00005,
feather fraction 0.005, strength 0.5. Uformer retains native 512-pixel tiles and
64-pixel overlap, pinned weights and automatic device selection. Record the
actual resolved device. Process full frames; inspection regions/crops and YOLO
predictions never guide restoration.

Generate fresh fine-tuned YOLO predictions for all ten outputs with the existing
`finetune-a-v1` detector config: checkpoint SHA-256
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`,
class 0 (`item`), image size 1280, confidence floor 0.05, NMS IoU 0.7, max 100,
CPU. Display the previously fixed 0.25 operating threshold. Check whether the
new original-image predictions reproduce the discovery baseline.

Inspect the unchanged proposed G1 flare region and E3 ball region from
`artifact-candidates-v1/shortlist.json` only after inference. Display every
prediction in full-frame overlays so a box shifting outside a region is visible.
Report confidence/boxes in the proposed regions, total retained-box counts,
native image differences, input-derived protection masks and exact blend/core
retention checks. Pixel differences describe change, not restoration quality.
Keep lossless outputs and complete model/code/config/input/output provenance.

These two selected images have no new human-reviewed ball or artifact labels.
Compute no AP, recall, precision, S or verified false-positive counts. A lower
flare-region confidence is only a proposed distraction-suppression observation;
it does not by itself prove that glare was removed. Inspect ball shape, color,
visible extent and unwanted image changes alongside detector confidence.
Parameters are not tuned from the outcomes. This is a development diagnostic,
not independent evaluation, a runtime benchmark or a generalization claim.
