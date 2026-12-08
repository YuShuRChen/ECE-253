# All original frames with pretrained YOLO — 2026-12-06

This experiment runs the **non-fine-tuned COCO YOLO11n** on the complete
4,352-frame archive: 22 videos from four recording visits. No frame is sampled
out because of ball visibility, image quality, confidence or artifact category.
The completion/coverage claim is recorded in `record.json` and independently
checked in `verification.json` after all videos finish.

The workflow is original-image inference → human labels → task-subset selection
→ paired full-frame preprocessing → inference with the same frozen detector.
Selecting a hard subset from baseline failures is useful for development but
does not replace a representative evaluation with easier controls and appropriate
whole-session boundaries. Keep failed preprocessing examples in the comparison.

## Detector choice

The user requested the non-fine-tuned version first. The fixed checkpoint is
`models/pretrained/yolo11n.pt`, SHA-256
`0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`:
class 32 (`sports ball`), image size 1280, confidence floor 0.05, NMS IoU 0.7,
max 100 and CPU. Every returned box/confidence is saved at the floor.

The recorded pretrained operating threshold remains **0.058215562254190445**,
previously selected on identity/training frames. This is distinct from the
fine-tuned model's 0.25 operating threshold. The browser's display filter does
not alter stored predictions or select a new evaluation threshold.

[model-choice-audit.json](model-choice-audit.json) records the separate fine-tuning
check. Its script builds the 90 reviewed original training frames, excludes the
ten held-out frames from that training dataset, and exports last-epoch weights.
The checkpoint's embedded record contains 60 training epochs. Internal validation
points to training images and is a fit diagnostic, not independent validation.
The earlier held-out AP50 is higher for fine-tuning (0.5703 vs 0.4333), while both
models find five of ten reference balls at their different recorded operating
thresholds. Those ten frames come from one visit; training uses one other visit,
with one reviewed reference per image and no reviewed negatives. These results
do not establish superiority on the new sessions. Compare both models on the
same newly reviewed labels later rather than judging confidence totals alone.

## Storage, provenance and continuation

`run.py` calls the canonical `process_frames` and `detect_processed_run` functions.
The new optional processor policy `identity_storage='hardlink'` accepts only pure
identity with native RGB PNG/WebP files, checks that processing leaves the pixels
unchanged, and creates links to the original bytes. It cannot be used for a
restoration method or an implicit color conversion. Linked archive/run images
must remain immutable; processed methods continue to write fresh PNGs.

One frame from each source session is checked before the main scan: PIL/OpenCV
RGB arrays and the archive pixel hash agree, and direct WebP inference matches
PNG inference exactly in boxes, confidences, classes and native shapes. The run
also checks that all ten prior generic-model validation predictions reproduce
from the corresponding archived frames. Inputs retain their existing native
resolution and fixed SDR/HLG conversion; original MOVs are not decoded again.

Each video has its own immutable prediction file and complete code snapshot.
Progress is saved in `runs/illumination/allframes-pretrained-v1/record.json`.
A repeated command resumes only matching model/config/code/archive/plan identities;
completed prediction files are verified, not overwritten. An incomplete processing
directory is preserved before restarting that clip. The completed merged index
contains every original frame and its full prediction record.

```sh
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/allframes-pretrained-v1/run.py
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/allframes-pretrained-v1/verify.py
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/allframes-pretrained-v1/build.py
```

No restoration model is called by this baseline. The illumination extra merely
keeps the already provisioned project environment consistent. The complete
archive is reused without another full image copy. Bulk outputs remain ignored
by Git; no data/model upload, training, commit or push occurs in this task.

## Inspect and label

After completion, open `runs/illumination/allframes-pretrained-v1/index.html`.
It browses every frame by clip, decoded index and timestamp, with optional native
coordinate YOLO overlays. Its no-proposal filter is a display aid, never a
ball-absence label. The clip table links 22 labeling packets, each containing
all frames of one video. Every merged prediction and labeling input keeps its
original source session/split.

The labeling pages reuse the canonical review interface from
`illumination-review-v1/build.py`. They start with original images and proposals
hidden. Proposals can be shown or copied into an editable draft, but may include
glare/debris and may miss real balls. An empty proposal list stays unreviewed.
Use “Choose detail area” to zoom into any missed target, then draw/edit its full
visible ball/streak extent in native coordinates. Review glare, blur, background
similarity and local illumination impairment. Mark ambiguous targets as excluded
rather than treating them as negatives. Explicitly confirm a whole-frame check
before declaring ball absence.

Export each clip's human-review JSON. Validate it against that clip's selection,
not against the earlier 16-frame selection:

```sh
uv run --frozen python workspaces/illumination/experiments/illumination-review-v1/import_review.py \
  --selection runs/illumination/allframes-pretrained-v1/labeling/IMG_0529/selection.json \
  --review <human-export.json> \
  --output data/annotations/allframes-pretrained-v1/IMG_0529-review-1.json
```

The importer requires explicit reviewer identity/attestation and validates source
hashes, native geometry, coverage and unchanged splits. Artifact-only review
keeps ball labels null. Drafts cannot become approved labels automatically. A
selected reference does not label every other ball; full-frame precision/false
positive claims require appropriate complete annotations. Browser preview of
local files is unavailable to the agent; JavaScript/data rules are checked
offline, and manual UI confirmation remains relevant.

`annotation-drafts.json` is the complete unreviewed proposal packet. Existing
reviewed labels are preserved separately and are not silently merged into this
batch. No AP, recall, S, precision, verified false positives, new split assignments
or human approvals are computed by this baseline. Preprocessing and scoring are
later steps using reviewed labels and a separately frozen evaluation plan.
