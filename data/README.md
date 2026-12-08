# Data layout and provenance

GitHub stores `manifests/` and small source/configuration records. Raw videos,
extracted dataset frames, bulk annotations, third-party downloads, and processed
datasets are ignored by Git and stored locally or in the appropriate HF dataset.
The selected images in `reports/proposal/figures/` are deliberately kept in GitHub so the
report builds without a dataset download.

The four original pilot files are now in `raw/session-001/` (formerly `raw/pilot/`). Their relative paths, file sizes,
SHA-256 checksums, session ID, and role are in `manifests/pilot-videos.csv`.
All belong to one nighttime pilot session and are reserved for proposal examples
and pilot/development work, not a held-out test set. In the **seven100-v1**
annotation draft they supply the 90 training frames (orders 001–090); they are
never a final test set.

Three additional original clips (`IMG_2041.MOV`, `IMG_2044.MOV`, `IMG_2045.MOV`)
were uploaded on November 17, 2026 under `raw/incoming/2026-11-17/` on the Hub.
Their current local directory is `raw/session-002/`. Their sizes and SHA-256 checksums are recorded in
`manifests/captures-2026-11-17.csv` and were verified by re-downloading each remote
file at the pinned revision. The directory date denotes the upload batch, not an
asserted capture date. The team confirmed these three clips form one session
(`session-002`, formerly `new-three-session-01`), separate from the pilot session; in seven100-v1 they
supply the 10 validation frames (orders 091–100) through the fixed HLG-to-SDR
conversion in `docs/annotation-hlg-policy.md`. Lighting conditions are not recorded.

All 22 recordings and the existing seven100-v1 (frames, AI-proposed labels, split JSON,
metadata) are on the Hub at the revision pinned in `configs/storage.json`; see
`docs/huggingface/README.md` for the download command. The HF labels are the v1 AI
drafts. Chi-Han Chiu reviewed all 100 frames on 2026-11-17 and accepted every proposal unchanged; no second review has been performed. Build the reviewed revision
`data/annotations/seven100-v1-review1/` from `manifests/seven100-v1-review1.json` with
`scripts/apply_seven100_review.py`; score only against that revision.

Data layout:

```text
raw/<session-id>/...              Unmodified captures
frames/<session-id>/...           Extracted source frames
annotations/<dataset-version>/   Ball labels, issue labels, and split membership
processed/<experiment-id>/...     Reproducible processing outputs
external/<source>/<version>/...   Original third-party downloads
manifests/...                    Small, versioned inventories
```

## Recording session convention

Store source recordings at `raw/session-NNN/<original-filename>.MOV`:

```text
raw/session-001/  # IMG_0416, IMG_0417, IMG_0419, IMG_0420 (4 clips)
raw/session-002/  # IMG_2041, IMG_2044, IMG_2045 (3 clips)
raw/session-003/  # IMG_0526 through IMG_0532 (7 clips)
raw/session-004/  # IMG_7807 through IMG_7814 (8 clips)
```

Assign sequential, project-wide IDs with at least three zero-padded digits.
Allocate `session-005` to the next confirmed visit; never renumber existing
sessions or reuse retired IDs. One session means one recording visit. A new clip,
phone, upload batch, format or lighting change does not itself create a session.
Keep dates, locations, contributors, source formats and split roles in metadata;
add confirmed details later without renaming the session. Preserve original
video basenames and bytes. Within one session, resolve any future basename
collision explicitly and record its original name rather than overwriting it.

`manifests/sessions.json` registers the session membership, legacy identifiers
and old-to-current path mapping. The owner confirmed on December 5 that each
supplied source folder represents one recording visit. The earlier
`2026-11-03-night-pilot` and `new-three-session-01` identifiers are aliases of
`session-001` and `session-002`, respectively. Historical seven100-v1 release
metadata and reviewed labels retain their original identifiers, paths and hashes.
The annotation builder resolves source video IDs through the current capture
manifests and checks the original source SHA-256 values.

The 15 newly added recordings are registered in
`manifests/captures-2026-12-05.csv`. Its companion
`captures-2026-12-05.metadata.json` records original local paths, source folder
labels and inspected media properties. December 5 is the intake/organization
date, not a confirmed capture date. Session 003 is 4K SDR; session 004 is 1080p
10-bit HLG HDR and requires an explicit conversion policy before frame extraction.
Both new sessions remain `unassigned` to train/validation/test; none is added to
seven100-v1. The existing 90/10 seven100-v1 split remains unchanged.

All 22 registered videos are published on Hugging Face in the session layout at
the revision pinned in `configs/storage.json`. `make data-restore` restores these
raw files. `manifests/sessions-v1-release.json` records verification of the new
release, while `seven100-v1-release.json` preserves the earlier release receipt.
The current full-release ledger is `manifests/sessions-v1.sha256.json`; the old
seven100-v1 ledger describes its historical snapshot.

Keep complete sessions in one split and assign processed derivatives the same
split as their source. Record the source video and frame index for each frame.
Log capture settings and method parameters when those experiments are implemented.
Put compact aggregate metrics in `results/`; bulk per-image outputs belong with
the experiment data rather than in Git history.

## Complete frame archive

`configs/all-frames-v1.yaml` selects every decoded frame of all 22 source clips,
without temporal sampling or filtering by ball visibility or image artifacts:

```sh
uv run --frozen ece253 archive-frames --config configs/all-frames-v1.yaml
uv run --frozen python scripts/build_frame_archive_index.py
```

Outputs use `frames/all-frames-v1/<session-id>/<video-id>/<frame-id>.webp`.
WebP encoding is lossless relative to the extracted RGB uint8 view; each saved
image is decoded and compared pixel-for-pixel before accepting it. Every frame
record includes the decoded index, PTS/time base, timestamp, native dimensions,
source hash, image hash, RGB-pixel hash, session and color conversion. SDR sources
keep RGB24 decoding; HLG sources use the explicit fixed conversion in
`docs/annotation-hlg-policy.md`. Original MOVs retain source precision, including
10-bit HLG. No image resizing, rotation or temporal interpolation is applied.

This batch has no new ball labels, artifact flags or negative labels. Session 001
remains on the training side, session 002 stays validation, and sessions 003/004
remain unassigned. The earlier seven100-v1 PNGs and reviewed labels are preserved
as a separate batch. Later selections must retain their source-session boundary.
Easy cases, ball-absent cases and overlapping artifact categories can be selected
after review; unreviewed images must not be treated as negative examples.

Each completed clip has its own `frames.json`; the final root `frames.json`
declares completion only after all selected videos finish. A repeated command
verifies/reuses completed clips and can resume matching partial images. Changed
recipes require a new version. The extractor reserves disk space and stops safely
if that reserve is reached. The generated `index.html` browser reads the saved
manifest and lets reviewers step through every frame. These derived outputs are
local until separately published to Hugging Face.

The verified local extraction contains 4,352 frames: 403 / 504 / 1,436 / 2,009
from sessions 001 / 002 / 003 / 004. The saved images occupy 12,133,799,972 bytes.
`manifests/all-frames-v1-extraction.json` records the completed counts, checksum
verification and source identities. All 100 earlier selected frames reproduce
pixel-identical RGB views in this archive; their original PNGs and reviewed
labels remain unchanged.

For baseline inference over the entire archive before new labeling, see
[`allframes-pretrained-v1`](../workspaces/illumination/experiments/allframes-pretrained-v1/README.md).
That experiment uses the non-fine-tuned COCO detector, preserves every source
frame and session split, and stores bulk predictions/labeling packets under
`runs/illumination/allframes-pretrained-v1/`. Detector proposals remain unreviewed;
they do not replace the existing reviewed labels or imply ball absence when empty.

## Planned annotation and evaluation protocol

These are proposed collection/evaluation rules, not completed annotations or
implemented processing. A session is one continuous capture visit; file boundaries
and brief recording pauses do not create independent sessions. Related clips and
repeated shots stay in one split. The approximate 60/20/20 split targets whole
sessions rather than exact frame counts. The four pilot clips are development/
training data (seven100-v1 orders 001–090) and never enter the final test set.

For each visible ball, annotate an axis-aligned box covering its visible extent,
including the entire discernible streak when blurred. The localization target is
the streak midpoint, not an inferred instantaneous physical position. Store blur
length and orientation separately. A second member reviews a sample, emphasizing
blurred examples. Mark ambiguous/fully occluded targets as ignore regions rather
than negative examples. Allow multiple issue labels per frame. Test annotations
never guide preprocessing.

Initial targets are 600–900 nonredundant annotated frames. Held-out coverage targets
are at least 30 interpretable frames per issue across at least two sessions per
issue, plus at least 20 easier frames and 20 ball-absent frames. Issue subsets may
overlap. Adjust collection based on pilot feasibility before locking the test
set; these targets have not been met. Report frame, target, and session counts
for every subset. Prioritize overall and issue-specific comparisons; secondary
severity/day/night/size analyses require adequate coverage.

Report center error in original-image pixels and normalized by image diagonal,
not streak length or an ambiguous ball diameter. For blurred targets, also use
one-to-one center-distance matching with a validation-fixed normalized tolerance;
report its precision/recall alongside matched center error. Keep the original
streak boxes for AP reporting and document the box-size mismatch after restoration.

## Public-data baseline

Roboflow Pickleball Detector v6 lists auto-orientation, stretching to 640×640,
and three training outputs per example with brightness/exposure augmentation
within ±5%. Its baseline means the downloaded version before our additional
processing, not camera-original imagery. Record this provenance, audit annotation
conventions, and keep source/augmentation families together. Evaluate public data
separately from our session-held-out benchmark. See `external-sources.json`.

The preparation script now verifies and stages all registered capture manifests
and their 22 locally registered original MOV files. It never uploads. Annotation/frame releases
still require an explicit release manifest and plan; `external/` is excluded.

Shared development setup is in `docs/team-workspaces.md`. `make data-inventory`
records media metadata, `make frames` extracts only the configured SDR pilot clips,
and `make annotations` creates an unreviewed template. Sources in sessions 002
and 004 are HLG HDR:
generic `make frames` still rejects direct SDR extraction, and the only approved
conversion is the annotation-only policy in `docs/annotation-hlg-policy.md`. No
accuracy metrics are produced.
