# One hundred additional original-image drafts — 2026-12-06

The user requested AI draft annotations followed by personal confirmation.
Prepare **100 additional images**, balanced 50 per new visit (sessions 003/004),
covering all 15 new clips. Within each visit, allocate at least two frames per
clip and distribute the remainder proportional to eligible clip length using
largest remainders. Select one frame from each equal-time clip bin with a fixed
seed (2531206). Sampling uses original frame metadata only, before inspecting
predictions or preprocessing results. Keep frames where the ball is absent,
occluded or ambiguous; do not replace inconvenient examples.

Exclude the previous 30-frame shortlist and 16-frame review selection plus two
neighbor frames on either side; these contain the seven approved new examples
and previously processed demonstrations. All older training/validation clips
are outside the sampling population. Preserve unknown source split roles as
unassigned. This is an equal-visit stratified development sample, not uniform
sampling of every archive frame or an independent unseen-session final test.
Record per-clip quotas, temporal bins, random seed, exclusions and source hashes.

AI will inspect original frames and neighboring originals and draft ball/streak
boxes in native coordinates, image glare, ball blur, background similarity and
local illumination impairment, with uncertainty notes. Fine-tuned original-image
YOLO proposals and simple color-component inspection aids may help locate
targets. They are proposals, not reference truth. No restoration output may
guide selection or annotation. Do not force uncertain lights/debris into balls
or turn ambiguous frames into negatives. Identify additional visible balls
where discernible; exhaustive coverage still requires explicit human confirmation.

The stored approved `objects`/issues remain null, review status stays unreviewed,
reviewer/date/attestation remain empty, and scoring eligibility stays false.
Draft values are separate proposal fields, prefilled in the review UI for human
correction. Only explicit human saving creates a reviewed row. All previous
reviews and browser storage keys stay unchanged. Export works for partial batches.

Use the existing canonical review template/importer. Provide source-linked
neighbor views, useful detail areas, clip/group navigation and exact proposal
provenance. Verify selection coverage/novelty, native geometry, source/output
hashes, no automatic approval, and the human export boundary. Do not score,
train, run restoration, modify the presentation, commit or upload these drafts.
