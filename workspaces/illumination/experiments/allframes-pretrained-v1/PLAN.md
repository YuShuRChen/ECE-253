# All-frame pretrained YOLO baseline — 2026-12-06

Run COCO-pretrained YOLO11n on every original frame in the completed
`all-frames-v1` archive: 4,352 frames across 22 videos and four recorded visits.
The user explicitly requested the non-fine-tuned model first. Do not use or
retrain the fine-tuned checkpoint in this pass.

Freeze `configs/detector.yaml`: checkpoint SHA-256
`0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`,
COCO class 32 (sports ball), image size 1280, confidence floor 0.05, NMS IoU 0.7,
max 100 and CPU. Save every returned box/confidence at the floor. For continuity,
record the existing pretrained operating threshold 0.058215562254190445 from the
earlier identity/train calibration; do not reuse the fine-tuned 0.25 operating
threshold. A viewer's confidence filter does not change stored predictions.

Use the canonical processor/detector. Identity-only RGB PNG/WebP inputs may be
hardlinked into new immutable run directories to avoid copying the large archive.
Reject nonidentity or implicit-color-conversion linking. Before scanning, verify
one source frame per session: PIL/OpenCV RGB pixel equality and archive pixel
hashes, followed by paired WebP/PNG predictions with exactly matching boxes,
confidence, classes and native shapes. Preserve all input bytes and the existing
SDR/HLG conversion recipe; do not decode MOVs again or alter tone mapping.

Process every frame without temporal sampling, visibility filtering or artifact
selection. Save one checked run per source video and a merged native-coordinate
prediction index. Resume only matching code/model/config/input/protocol identities.
Never overwrite completed predictions. Independently check full frame coverage,
input/output/model/source hashes, splits and coordinate bounds before reporting
completion. Compare archived versions of the ten earlier validation frames with
the existing generic-model baseline predictions as a format/regression check.

After this baseline, human annotation should confirm balls/streak extents and
artifact flags, including misses, apparent distractions, easier controls,
ball-absent cases and ambiguous exclusions. Detector proposals are drafts and
empty predictions do not establish ball absence. Existing reviewed labels remain
separate. Choose task subsets using originals, labels and baseline difficulty
before inspecting preprocessing wins. Keep a representative comparison alongside
any deliberately hard subset; preserve whole-session split boundaries. New
sessions remain unassigned until their roles are confirmed.

Preprocessing is a later paired stage: process the chosen full frames and rerun
the exact same frozen checkpoint/settings, then compare using reviewed labels.
No accuracy, verified false-positive counts, model-generalization claims or new
human approvals are computed from this unlabeled archive run.
