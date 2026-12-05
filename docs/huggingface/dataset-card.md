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

The dataset contains 22 original MOV recordings (475,197,654 bytes) from four
confirmed recording visits, organized as `raw/session-NNN/*.MOV`. Original video
filenames and bytes are preserved. Session IDs are stable sequential identifiers;
capture dates and input formats are separate metadata.

| Session | Recordings | Clips | Source format | Current role |
|---|---|---:|---|---|
| session-001 | IMG_0416, IMG_0417, IMG_0419, IMG_0420 | 4 | 3840×2160 SDR | Pilot/development; seven100-v1 training sources |
| session-002 | IMG_2041, IMG_2044, IMG_2045 | 3 | 1920×1080 HLG HDR | seven100-v1 validation sources |
| session-003 | IMG_0526–IMG_0532 | 7 | 3840×2160 SDR | Unassigned |
| session-004 | IMG_7807–IMG_7814 | 8 | 1920×1080 HLG HDR | Unassigned |

The December 5 additions contribute 15 raw clips. The owner confirmed that each
supplied folder represents one recording visit. These additions have no released
frames, labels or train/validation/test assignments. December 5 is the intake
date, not an asserted capture date.

The existing **seven100-v1** annotation draft is unchanged: 100 native PNGs with
proposed ball objects, source hashes and recording-session split assignments.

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
session. Their current IDs are `session-001` and `session-002`; the historical
IDs `2026-11-03-night-pilot` and `new-three-session-01` remain in the frozen
annotation metadata. `manifests/sessions.json` records aliases and path migration.

## Annotation status

**The files in this release are the AI visual annotation proposals.**
All 100 frames have `objects: null` and `annotation_status: unreviewed` here.
Chi-Han Chiu reviewed all 100 frames on 2026-11-17 and accepted every proposal unchanged; no second review has been performed. That review (`seven100-v1-review1`) is recorded in the GitHub
repository, which rebuilds the reviewed labels from these drafts. Proposed boxes are stored
separately in `proposed_objects`; 97 objects are visible and three are partial.
A proposed center is the visible-streak/footprint midpoint when available, not
instantaneous physical ball position. PSF lengths are not inferred from boxes.

Source context and native crops were visually inspected by AI with source-color
candidate assistance. YOLO predictions did not define reference boxes.
Unidentifiable or severely obscured selection candidates were excluded; they are
not negative labels.

Use the reviewed revision, not these drafts, for training or scoring. A second
review has not been performed. No detector has been trained as part of this
release; no preprocessing improvement is claimed here.

## Layout and restoration

```text
README.md
raw/session-001/*.MOV
raw/session-002/*.MOV
raw/session-003/*.MOV
raw/session-004/*.MOV
frames/seven100-v1/*.png
frames/seven100-v1/frames.json
annotations/seven100-v1/proposals.json
annotations/seven100-v1/train.json
annotations/seven100-v1/validation.json
manifests/pilot-videos.csv
manifests/captures-2026-11-17.csv
manifests/captures-2026-12-05.csv
manifests/captures-2026-12-05.metadata.json
manifests/sessions.json
manifests/video-metadata.json
manifests/annotation-seven100-v1.csv
manifests/seven100-v1.sha256.json
manifests/sessions-v1.sha256.json
recipes/seven100-v1/
```

Frame/label records retain project-relative `data/...` paths. Restore payloads
into the GitHub checkout's `data/` directory so those paths resolve. Source video
paths are relative to this dataset repository. Frozen seven100-v1 records retain
their historical source paths and checksums. Use the current capture manifests
and session registry to locate the same source bytes; the updated GitHub
annotation builder performs this lookup. Recipe snapshots under
`recipes/seven100-v1/` describe the historical release and are not updated code.
Pin the immutable commit SHA of this release when downloading.

```sh
hf download CourtRef/ece-253 --repo-type dataset \
  --revision RELEASE_COMMIT_SHA --local-dir data \
  --include "raw/**" --include "frames/seven100-v1/**" \
  --include "annotations/seven100-v1/**" --include "manifests/**" \
  --include "recipes/seven100-v1/**"
```

`manifests/sessions-v1.sha256.json` covers every file in this release except
itself, including all 22 recordings and this card. Raw checksums also appear in
the capture manifests. The unchanged `seven100-v1.sha256.json` is a historical
ledger for revision `77e5428dc5d56f31ffffe05d846b4fbf50225c12`; its source
manifest/card hashes describe that earlier revision. Source-video revision IDs
inside extraction provenance also identify earlier source snapshots.

## Input processing and limitations

The original SDR frames retain their RGB24 extraction. The seven100-v1 HLG views use
one fixed native-geometry annotation conversion:
`hlg1000-reinhard100-srgb-v1`. The recipe, implementation and locked environment
are included under `recipes/seven100-v1/`. Native images are not resized or
rotated; cropped/magnified review images and detector outputs are not included.
Use identical converted inputs in every future paired preprocessing arm.

The annotated batch still covers only two recording sessions and ten deliberately selected validation
frames. Session, resolution and SDR/HLG input domain differ together. Closely
spaced frames are correlated, and broad court/lighting/camera coverage is not
established. This is a small development/validation draft, not a final held-out
benchmark. Add reviewed negative cases and complete scene labels before
interpreting false positives or AP. Keep all derivatives within their source split.
Raw session-004 recordings remain HLG HDR; no conversion or annotation of the new
sessions is included in this release.

No external datasets, pretrained weights, training runs, predicted boxes or
retired experimental results are mirrored in this release.

## Access and licensing

Initial intended visibility is private for course/team work. The team has not
selected a public distribution license; no license metadata is asserted here.
Changing visibility or licensing is a separate team decision.
