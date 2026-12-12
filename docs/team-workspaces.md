# Team workspaces and common preparation

The project is complete. For current results and deliverables, start with the
[project overview](../README.md) and [experiment index](experiment-index.md).
This guide retains setup and team-workflow instructions for reproducing the work.

## Ownership

| Member | Directory | Methods | Personal branch |
| --- | --- | --- | --- |
| Yu-Shu Chen | `workspaces/illumination/` | MSR; pretrained Flare7K++ Uformer | `member/yu-shu-illumination` |
| Chi-Han Chiu | `workspaces/deblurring/` | Wiener; Richardson–Lucy | `member/chi-han-deblurring` |
| Yuan Lin Huang | `workspaces/contrast/` | luminance CLAHE; decorrelation stretch | `member/yuan-lin-contrast` |

These are ownership boundaries in one repository, not OS permission sandboxes.
Everyone reads the shared data; each owner develops their methods/configs/tests in
their directory. Shared infrastructure changes require team coordination.

## First setup on each computer

From the repository root, with uv installed:

```sh
make bootstrap
uv run --frozen --extra detector hf auth login
make data-restore
make data-check
make data-inventory
make frames
make annotations
make model-prepare
make workspace-check
make test
make check
```

`make data-restore` restores only the seven raw recordings. To work with the
current **seven100-v1** batch (100 native frames, AI-proposed labels, 90/10 split),
also download it at the pinned revision into `data/`:

```sh
uv run --frozen --extra detector hf download CourtRef/ece-253 --repo-type dataset \
  --revision a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7 --local-dir data \
  --include "raw/**" --include "frames/seven100-v1/**" \
  --include "annotations/seven100-v1/**" --include "manifests/**" \
  --include "recipes/seven100-v1/**"
uv run --frozen python scripts/build_annotation_seven.py
```

The review builder verifies the 100 frame hashes, boxes and split. These are the
v1 AI drafts; build the human-reviewed revision and score against it:

```sh
uv run --frozen python scripts/apply_seven100_review.py
uv run --frozen python scripts/score_seven100.py --batch <your-batch-id>
```
See [the HF guide](huggingface/README.md) when the pin in `configs/storage.json` changes.

The token needs read access to `CourtRef/ece-253`; do not put it in the repo or chat.
`uv.lock` and `.python-version` pin the common environment (Python 3.12). The
`detector` extra installs Ultralytics/PyTorch; use `uv run --frozen --extra detector`
for detector commands. All Make targets and documented commands retain the same extra during sync. Uformer-specific dependencies
are left to its owner: validate an upstream-compatible isolated environment if they
conflict with the shared one, and integrate through the common image contract.

`make data-check` and the compatibility script now verify all registered capture
manifests. `make hf-prepare` stages all 22 recordings and capture manifests locally; it
never uploads. Original videos and weights are ignored by Git. Do not copy them
into workspace directories.

## Prepared development dataset

`configs/development.yaml` selects the original four SDR pilot clips, samples by
decoded timestamp at 0.25-second intervals, and caps each source at 24 frames. It
does not resize, interpolate time, auto-rotate, or infer capture sessions.

Generated assets:

- `data/frames/pilot-v1/frames.json`: source-to-frame provenance and extraction recipe;
- `data/frames/pilot-v1/*.png`: RGB uint8 stored-raster images;
- `data/manifests/video-metadata.json`: small source-format inventory;
- `data/annotations/pilot-v1/annotations.json`: unreviewed annotation template.

The three new clips are 10-bit HLG HDR (transfer characteristic 18), while the
pilot clips are SDR (transfer 1). Default HDR extraction remains rejected. The
explicit annotation-only conversion is documented in `docs/annotation-hlg-policy.md`.
For `seven100-v1`, the user confirmed separate old/new recording sessions: select
90 training frames from the old four and 10 validation frames from the new three.
The new session is `new-three-session-01`; its exact capture date is not inferred.
Keep all new-session derivatives in validation and apply the same conversion in
every paired comparison. Labels are human-reviewed (`seven100-v1-review1`, single reviewer).

`make frames` reuses an identical verified extraction. Changed recipes require a
new version. Annotation setup preserves existing human edits. See
[annotation protocol](annotation-protocol.md) before labeling.

## Exhaustive frames before labeling

For exhaustive extraction before selecting new labels or artifact subsets, use
`uv run --frozen ece253 archive-frames --config configs/all-frames-v1.yaml`.
This separate archive preserves every decoded frame from all four sessions as
lossless RGB WebP views; HLG conversion is explicitly selected in its config.
Build its saved-output browser with
`uv run --frozen python scripts/build_frame_archive_index.py`.
See [the complete frame archive](../data/README.md#complete-frame-archive) for
provenance, disk-reserve/resume behavior and source-session split constraints.
The existing 100-frame labels and default sampled SDR command are unchanged.

## Method interface

```python
def method(image, params):
    # image: H x W x 3 numpy array, RGB, uint8
    # return: same shape and dtype; no test annotations are provided
    ...
```

Implement the two functions in your `methods.py`; add parameters to your YAML and
set its status to `implemented` only when it works. Keep standard and adapted
variants as separately versioned configs; do not overwrite earlier run settings.
Place method-specific tests under your workspace's `tests/` directory.

```sh
uv run --frozen --extra detector ece253 process \
  --config workspaces/illumination/configs/msr.yaml --run-id msr-standard-v1
```

Each config selects its output namespace: `runs/<workspace>/<run-id>/`. Existing
run IDs are never overwritten. All six methods are implemented: MSR, Uformer, Wiener, Richardson–Lucy, CLAHE
and decorrelation. Standard and adapted settings are recorded separately. The runner records input/output
checksums, method config, data recipe and code revision. Dirty-tree runs are marked.

## Shared detector diagnostics

```sh
uv run --frozen --extra detector ece253 process --config configs/identity.yaml --run-id raw-v1
uv run --frozen --extra detector ece253 detect --run runs/shared/raw-v1 --limit 3
```

For a completed method run, use the same detect command with its run path. Shared
`configs/detector.yaml` fixes checkpoint, class mapping, size, confidence, NMS and
device. `models/yolo11n.json` records the official source asset/checksum; weights
are local. The initial model is COCO-pretrained, not pickleball-fine-tuned. Current
thresholds are diagnostic settings, not validation-selected final thresholds.

Predictions and library timings are diagnostics, not AP/recall evidence or a
repeated end-to-end benchmark. No reviewed annotations or evaluation metrics are
created automatically. Detector adaptation, formal evaluation, the remaining two methods and
standard/adapted comparisons remain next-stage work.

## Personal branch workflow

After the shared bootstrap is published, each person creates their branch from
that shared main commit (or checks out an already-published personal branch):

```sh
git fetch origin
git switch -c member/yu-shu-illumination origin/main
# edit only your workspace and agreed shared files
git add workspaces/illumination
git commit -m "Implement standard MSR preprocessing"
git push -u origin member/yu-shu-illumination
```

Use the corresponding branch/directory from the ownership table for the other
members. Merge shared-main updates into your branch regularly, and integrate via
reviewed PRs. A method change must pass its workspace tests, `make test`,
`make workspace-check` and `make check`. Keep dataset splits and the shared detector
fixed during a comparison; proposed changes go through team coordination.

For the first four-arm development experiment and its limitations, see
[development-baselines.md](development-baselines.md).
