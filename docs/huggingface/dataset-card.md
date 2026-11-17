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

Seven original MOV recordings, totaling 102,823,346 bytes. The original four clips
come from one nighttime pilot session on November 3, 2026 and remain reserved for
proposal illustrations and pilot/development work. Three additional clips
(`IMG_2041.MOV`, `IMG_2044.MOV`, `IMG_2045.MOV`) were uploaded on November 17, 2026,
totaling 31,510,624 bytes. Their capture session, lighting conditions, annotations,
and train/validation/test roles have not yet been confirmed. The date in their
storage path identifies the upload batch, not the capture date.

These are unmodified source recordings, not a held-out benchmark or evidence of
measured preprocessing gains.

```text
README.md
manifests/pilot-videos.csv
manifests/captures-2026-11-17.csv
raw/pilot/IMG_0416.MOV
raw/pilot/IMG_0417.MOV
raw/pilot/IMG_0419.MOV
raw/pilot/IMG_0420.MOV
raw/incoming/2026-11-17/IMG_2041.MOV
raw/incoming/2026-11-17/IMG_2044.MOV
raw/incoming/2026-11-17/IMG_2045.MOV
```

The manifests record video ID, path, size in bytes, SHA-256 checksum, session ID,
split role, and purpose. New clips have an empty session ID and `unassigned` split
until confirmed; existing pilot roles are unchanged. Paths are relative to this dataset
repository. The original recordings are unmodified, including embedded metadata.

## Intended experiments

Compare a fixed YOLO detector on identical original/processed frames under glare
and uneven illumination, motion blur, and low ball-background color contrast.
Selected annotated crops in the GitHub proposal illustrate these conditions.
No dataset-wide ball boxes, issue labels, or train/validation/test splits have
been released. Future splits should group complete recording sessions and keep
processed derivatives with their source frames.

## Sources and limitations

This repository includes only the team's seven source recordings and their manifests. It does not
contain Roboflow data, upstream restoration datasets, pretrained model weights,
or prediction results. The external dataset candidate is documented in the
GitHub repository and must be downloaded/audited separately.

The four pilot clips represent one short nighttime session. Session independence
and conditions for the new clips have not yet been verified; broad coverage of
courts, lighting, camera settings, or ball appearances is not established. Blur, glare, background similarity, and
occlusion can co-occur; individual frames are not isolated controlled trials.

## Access and licensing

Initial intended visibility is private for course/team work. The team has not
selected a public distribution license; no license metadata is asserted here.
Changing visibility or licensing is a separate team decision.
