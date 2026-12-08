# Illumination labeling shortlist — 2026-12-06

Open `runs/illumination/illumination-targets-v1/index.html` for the overview, or
`review.html` to begin labeling. The fixed packet contains 30 original frames
from 14 clips and two new recording visits: eight priority targets, twelve mixed
contrast/blur/scale examples, six retention controls and four artifact/ambiguity
checks. Start with **T01–T08**, then export a partial review for inspection before
continuing. There are no newly approved labels or accuracy measurements.

The priority targets include a ball moving beside a spectral flare, a ball over
a hazy building/fence, a streak crossing a background light, and smaller moving
balls in hazy scenes. The illumination contribution is a question for review;
several examples are dominated by blur or scale. Original-image inspection did
not establish a distinct collection of purely underexposed balls. Do not label
every nighttime image as locally illumination-impaired.

`candidates.json` records the proposed inspection areas, reasons and event
groups. These areas guide human viewing only; they are not object annotations
and must never enter preprocessing or detection. Selected originals were visually
inspected; neighboring originals are supplied for identity checks. `selection.json`
records exact native geometry, source hashes, unchanged splits and optional raw
COCO-pretrained YOLO11n proposals. Native ball labels remain `objects: null`;
all issue flags remain null and scoring eligibility remains false. Empty model
proposals do not create a negative example.

## Review workflow

The review page reuses the maintained UI from
`../illumination-review-v1/build.py` through its existing all-frame template
adapter. It adds source-linked neighboring-original inspection crops. Click a
neighbor thumbnail to see its complete native original, but draw only on the
currently selected frame. Crops are derived viewing assets, not model inputs.
Optional detector proposals start hidden. Draw/correct the visible ball or its
complete streak, review glare, blur, background similarity and local illumination
impairment, and explicitly save as reviewed. If local darkness is relevant,
record `low_light` in the note; there is no separate low-light flag in this UI.

The four distractor entries are not presumed whole-frame negatives. Use
artifact-only review if only artifact identity was checked, ambiguous if the
ball cannot be localized reliably, or visible if you separately locate a real
ball in the frame. Ball absence requires an explicit complete-frame check.
Reference-only annotations do not establish exhaustive false-positive counts.

Earlier per-video review drafts and their browser-storage keys are untouched.
The new packet has its own selection digest and export filename. Partial exports
retain all 30 selection rows with untouched rows unreviewed; the shared importer
accepts only the explicitly reviewed subset. Export JSON regularly, then validate:

```sh
uv run --frozen python workspaces/illumination/experiments/illumination-review-v1/import_review.py \
  --selection workspaces/illumination/experiments/illumination-targets-v1/selection.json \
  --review <illumination-targets-v1-human-review.json> \
  --output data/annotations/illumination-targets-v1/review-1.json
```

## Selection limits and provenance

This is a development shortlist, not a random or independent final test. It
uses original archive views and saved pretrained-model predictions. Some targets
carry over from the earlier shortlist, which was inspected using fine-tuned
YOLO. **T23/E3 and T27/G1** were previously processed and discussed; both are
explicitly flagged as familiar diagnostics, not fresh validation evidence.
No new preprocessing result or model inference was used to select this batch.

Nearby positions in a rally are correlated. The manifest records both proposed
event groups and conservative clip-level analysis groups; these are descriptive,
not verified independent events. Visits 003/004 remain **unassigned**. Before
accuracy evaluation or tuning, record a dated protocol and session roles; keep
the same frozen detector/settings across all original and processed inputs and
retain processing failures. Do not choose the evaluated subset because its
processed images improve.

`build.py` verifies the completed baseline identity and original/neighbor hashes,
preserves the fixed selection, and generates only review assets. It neither
runs models nor imports human labels. `record.json` records model, baseline,
selection, builder, UI and output hashes. Rebuild using the project environment:

```sh
uv run --frozen python workspaces/illumination/experiments/illumination-targets-v1/build.py
```

The local-file page cannot be visually driven through the agent browser tool;
the image crops were inspected directly and the emitted JavaScript and data
contracts are checked offline. Bulk previews and pages remain ignored under
`runs/`; source videos/archive pixels and existing reviews remain unchanged.
