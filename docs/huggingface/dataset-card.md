---
pretty_name: ECE 253 Pickleball Captures
language:
- en
task_categories:
- object-detection
tags:
- pickleball
- image-processing
- glare
- motion-blur
- low-contrast
- pilot-data
---

# ECE 253 Pickleball Captures

Self-collected smartphone recordings supporting the ECE 253 project
**Image Preprocessing for Robust Pickleball Detection** by Yu-Shu Chen,
Chi-Han Chiu, and Yuan Lin Huang.

Code and report: [GitHub repository](https://github.com/YuShuRChen/ECE-253).

## Current contents

Seven original MOV recordings (102,823,346 bytes) and the **seven100-v1**
annotation draft: 100 native PNGs with proposed ball objects, source hashes and
recording-session split assignments.

| Split | Recording | Frames | Native stored geometry |
|---|---|---:|---|
| train | IMG_0416 | 29 | 3840×2160 SDR |
| train | IMG_0417 | 21 | 3840×2160 SDR |
| train | IMG_0419 | 30 | 3840×2160 SDR |
| train | IMG_0420 | 10 | 3840×2160 SDR |
| validation | IMG_2041 | 3 | 1920×1080, fixed HLG-to-SDR view |
| validation | IMG_2044 | 3 | 1920×1080, fixed HLG-to-SDR view |
| validation | IMG_2045 | 4 | 1920×1080, fixed HLG-to-SDR view |

Orders 001–090 are training and 091–100 validation. The team confirmed that the
original four recordings share one session and the new three share a different
session (`new-three-session-01`). Exact capture dates for the new clips are not
asserted; dates in `raw/incoming/` identify an upload batch.

## Annotation status

**These are AI visual annotation proposals, not human-approved ground truth.**
All 100 frames have `objects: null`, `annotation_status: unreviewed`, human review
required, and training/scoring eligibility disabled. Proposed boxes are stored
separately in `proposed_objects`; 97 objects are visible and three are partial.
A proposed center is the visible-streak/footprint midpoint when available, not
instantaneous physical ball position. PSF lengths are not inferred from boxes.

Source context and native crops were visually inspected by AI with source-color
candidate assistance. YOLO predictions did not define reference boxes.
Unidentifiable or severely obscured selection candidates were excluded and are
recorded in `rejected.json`; exclusions are never negative labels.

Human annotation review, second review and a new approved label version are
required before training or accuracy scoring. No detector has been trained or
evaluated as part of this release; no preprocessing improvement is claimed.

## Layout and restoration

```text
README.md
raw/pilot/*.MOV
raw/incoming/2026-11-17/*.MOV
frames/seven100-v1/*.png
frames/seven100-v1/frames.json
annotations/seven100-v1/proposals.json
annotations/seven100-v1/train.json
annotations/seven100-v1/validation.json
annotations/seven100-v1/rejected.json
manifests/pilot-videos.csv
manifests/captures-2026-11-17.csv
manifests/video-metadata.json
manifests/annotation-seven100-v1.csv
manifests/seven100-v1.sha256.json
recipes/seven100-v1/
```

Frame/label records retain project-relative `data/...` paths. Restore payloads
into the GitHub checkout's `data/` directory so those paths resolve. Source video
paths such as `raw/pilot/...` are relative to this dataset repository. Pin the
immutable commit SHA of this release when downloading.

```sh
hf download CourtRef/ece-253 --repo-type dataset \
  --revision RELEASE_COMMIT_SHA --local-dir data \
  --include "raw/**" --include "frames/seven100-v1/**" \
  --include "annotations/seven100-v1/**" --include "manifests/**" \
  --include "recipes/seven100-v1/**"
```

The SHA-256 ledger covers the released batch files, small source/split manifests,
recipe files and this card; it excludes itself to avoid a circular checksum.
Raw recording checksums remain in the capture manifests. Source-video revision
IDs inside extraction provenance identify the original raw input revision, not
necessarily the later commit that first publishes these derived frames.

## Input processing and limitations

The original SDR frames retain their RGB24 extraction. New 10-bit HLG sources use
one fixed native-geometry annotation conversion:
`hlg1000-reinhard100-srgb-v1`. The recipe, implementation and locked environment
are included under `recipes/seven100-v1/`. Native images are not resized or
rotated; cropped/magnified review images and detector outputs are not included.
Use identical converted inputs in every future paired preprocessing arm.

There are only two recording sessions and ten deliberately selected validation
frames. Session, resolution and SDR/HLG input domain differ together. Closely
spaced frames are correlated, and broad court/lighting/camera coverage is not
established. This is a small development/validation draft, not a final held-out
benchmark. Add reviewed negative cases and complete scene labels before
interpreting false positives or AP. Keep all derivatives within their source split.

No external datasets, pretrained weights, training runs, predicted boxes or
retired experimental results are mirrored in this release.

## Access and licensing

Initial intended visibility is private for course/team work. The team has not
selected a public distribution license; no license metadata is asserted here.
Changing visibility or licensing is a separate team decision.
