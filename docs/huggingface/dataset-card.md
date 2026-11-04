---
pretty_name: ECE 253 Pickleball Pilot Captures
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

# ECE 253 Pickleball Pilot Captures

Self-collected nighttime smartphone recordings supporting the ECE 253 project
**Image Preprocessing for Robust Pickleball Detection** by Yu-Shu Chen,
Chi-Han Chiu, and Yuan Lin Huang.

Code and report: [GitHub repository](https://github.com/YuShuRChen/ECE-253).

## Current contents

Four original MOV recordings, totaling 71,312,722 bytes, from one nighttime pilot
session on November 3, 2026. The clips show pickleball play under court lighting.
They currently support proposal illustrations and pilot/development work; they
are not a held-out benchmark, an annotated object-detection dataset, or evidence
of measured preprocessing gains. Daytime footage and larger-scale data collection
are planned and are not included in this initial bundle.

```text
README.md
manifests/pilot-videos.csv
raw/pilot/IMG_0416.MOV
raw/pilot/IMG_0417.MOV
raw/pilot/IMG_0419.MOV
raw/pilot/IMG_0420.MOV
```

The manifest records the video ID, path, size in bytes, SHA-256 checksum,
session ID, split role (`pilot`), and purpose. Paths are relative to this dataset
repository. The original recordings are unmodified, including embedded metadata.

## Intended experiments

Compare a fixed YOLO detector on identical original/processed frames under glare
and uneven illumination, motion blur, and low ball-background color contrast.
Selected annotated crops in the GitHub proposal illustrate these conditions.
No dataset-wide ball boxes, issue labels, or train/validation/test splits have
been released. Future splits should group complete recording sessions and keep
processed derivatives with their source frames.

## Sources and limitations

This initial bundle includes only the team's four pilot recordings. It does not
contain Roboflow data, upstream restoration datasets, pretrained model weights,
or prediction results. The external dataset candidate is documented in the
GitHub repository and must be downloaded/audited separately.

One short nighttime session cannot establish coverage of other courts, lighting,
camera settings, or ball appearances. Blur, glare, background similarity, and
occlusion can co-occur; individual frames are not isolated controlled trials.

## Access and licensing

Initial intended visibility is private for course/team work. The team has not
selected a public distribution license; no license metadata is asserted here.
Changing visibility or licensing is a separate team decision.
