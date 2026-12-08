# Illumination review batch — 2026-12-06

This batch prepares **16 original frames from 16 clips across three recording
visits** for human review. It includes recurring spectral flare, broad vertical
light streaks, balls near bright backgrounds, and easier/blur/contrast controls.
Selection used original images, baseline diagnostics and temporal inspection,
not the new Uformer reference outputs. G1/E3 were already used in development
comparisons and are explicitly marked as exposed.

There are nine native 4K SDR examples (two session-001 and seven session-003)
and seven native 1080p HLG-derived RGB views (session-004, using the existing
fixed conversion). Session 001 stays on the training side; its two examples
already have prior reviewed reference-ball labels and come from detector
training footage. They are retention/development controls, not independent
evaluation. Sessions 003/004 remain unassigned. All three visits may contain
correlated lighting/camera conditions; 16 clips are not 16 independent sessions.

No human review is created by preparation. All new objects/issues initially
remain unreviewed, including issue tags for the two older reference examples.
An empty AI proposal list means no proposed reference was supplied, never a
confirmed negative image. The existing 100-frame reviewed labels are unchanged.

## Review the originals

Open `runs/illumination/illumination-review-v1/index.html`. Its `overview.jpg`
shows all 16 selected originals. The page provides the full image and a native
coordinate detail view, cyan proposed ball/streak boxes and optional proposed
artifact regions. Restored images and detector boxes are not shown in this
annotation interface. Baseline predictions remain saved separately for later
diagnostic comparisons.

1. Enter your reviewer name and choose an image.
2. Inspect the original and its full-resolution source. Copy proposals into an
   editable draft only when useful, then correct them by drawing on the full or
   detail canvas or editing native-coordinate JSON. Include the complete visible
   streak extent; the center is its image midpoint, not inferred physical motion.
3. Review glare/haze, ball blur and ball/background similarity. The separate local
   illumination field distinguishes an affected ball from a lamp elsewhere.
4. Choose visible reference, ambiguous/excluded, confirmed whole-frame absence,
   or artifact-only. Artifact-only review keeps ball objects null. Whole-frame
   absence requires an explicit full-frame check. Selected-reference labels do
   not imply every other ball is labeled.
5. Confirm personal inspection and save the reviewed frame. Export the review
   JSON before closing. Drafts remain unreviewed. Browser local storage, when
   available, preserves draft work; the exported JSON is the portable record.

The page itself can be opened by the user locally. Automated browser preview
was blocked for file URLs, so interactive rendering was not browser-tested.
JavaScript syntax and synthetic review-rule tests passed offline. Source images,
link targets and native geometry were checked. The synthetic tests create no
real human approvals.

## Validate a human export

`import_review.py` rejects another selection, changed source splits, changed
frame hashes/dimensions, duplicate/missing records, invalid boxes/centers,
unattested approvals and negatives without explicit complete-frame confirmation.
Artifact-only review cannot become a reviewed ball-absent frame. The importer
requires at least one explicit human review and refuses to overwrite an output.

After a human has exported a review, import to a new ignored data file:

```sh
uv run --frozen python workspaces/illumination/experiments/illumination-review-v1/import_review.py \
  --review <human-export.json> \
  --output data/annotations/illumination-review-v1/human-review-1.json
```

Human annotation does not itself authorize scoring or allocate a test split.
Imported rows retain `eligible_for_scoring: false` pending a separate dated
evaluation protocol and whole-session assignment. Artifact identity, ball extent
and local impairment should be checked before choosing method settings. Keep
unsuccessful/ambiguous cases and controls, and freeze the method before independent
evaluation.

[selection.json](selection.json) is the immutable source/proposal index;
[record.json](record.json) records the canonical identity/detector preparation;
[page-record.json](page-record.json) records the review builder and page identity.
`prepare.py` refuses to overwrite a batch, and `build.py` rebuilds its saved-output
review page without model inference or human approvals. All original videos,
archive frames and previous labels/runs are preserved.
