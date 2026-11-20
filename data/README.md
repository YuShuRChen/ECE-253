# Data layout and provenance

GitHub stores `manifests/` and small source/configuration records. Raw videos,
extracted dataset frames, bulk annotations, third-party downloads, and processed
datasets are ignored by Git and stored locally or in the appropriate HF dataset.
The selected images in `reports/proposal/figures/` are deliberately kept in GitHub so the
report builds without a dataset download.

The four original pilot files are in `raw/pilot/`. Their relative paths, file sizes,
SHA-256 checksums, session ID, and role are in `manifests/pilot-videos.csv`.
All belong to one nighttime pilot session and are reserved for proposal examples
and pilot/development work, not a held-out test set. In the **seven100-v1**
annotation draft they supply the 90 training frames (orders 001–090); they are
never a final test set.

Three additional original clips (`IMG_2041.MOV`, `IMG_2044.MOV`, `IMG_2045.MOV`)
were uploaded on November 17, 2026 and are preserved locally and on the Hub under
`raw/incoming/2026-11-17/`. Their sizes and SHA-256 checksums are recorded in
`manifests/captures-2026-11-17.csv` and were verified by re-downloading each remote
file at the pinned revision. The directory date denotes the upload batch, not an
asserted capture date. The team confirmed these three clips form one session
(`new-three-session-01`), separate from the pilot session; in seven100-v1 they
supply the 10 validation frames (orders 091–100) through the fixed HLG-to-SDR
conversion in `docs/annotation-hlg-policy.md`. Lighting conditions are not recorded.

All seven recordings and seven100-v1 (frames, AI-proposed labels, split JSON,
metadata) are on the Hub at the revision pinned in `configs/storage.json`; see
`docs/huggingface/README.md` for the download command. The HF labels are the v1 AI
drafts. Chi-Han Chiu reviewed all 100 frames on 2026-11-17 and accepted every proposal unchanged; no second review has been performed. Build the reviewed revision
`data/annotations/seven100-v1-review1/` from `manifests/seven100-v1-review1.json` with
`scripts/apply_seven100_review.py`; score only against that revision.

Future layout:

```text
raw/<session-id>/...              Unmodified captures
frames/<session-id>/...           Extracted source frames
annotations/<dataset-version>/   Ball labels, issue labels, and split membership
processed/<experiment-id>/...     Reproducible processing outputs
external/<source>/<version>/...   Original third-party downloads
manifests/...                    Small, versioned inventories
```

Keep complete sessions in one split and assign processed derivatives the same
split as their source. Record the source video and frame index for each frame.
Log capture settings and method parameters when those experiments are implemented.
Put compact aggregate metrics in `results/`; bulk per-image outputs belong with
the experiment data rather than in Git history.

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
and their seven original MOV files. It never uploads. Annotation/frame releases
still require an explicit release manifest and plan; `external/` is excluded.

Shared development setup is in `docs/team-workspaces.md`. `make data-inventory`
records media metadata, `make frames` extracts only the configured SDR pilot clips,
and `make annotations` creates an unreviewed template. The new clips are HLG HDR:
generic `make frames` still rejects direct SDR extraction, and the only approved
conversion is the annotation-only policy in `docs/annotation-hlg-policy.md`. No
accuracy metrics are produced.
