# Hugging Face storage and restoration

The private dataset is [CourtRef/ece-253](https://huggingface.co/datasets/CourtRef/ece-253).
`configs/storage.json` pins the verified release **77e5428dc5d56f31ffffe05d846b4fbf50225c12**. Its small release
receipt is `data/manifests/seven100-v1-release.json`.

## Current published batch

The repository contains seven unmodified source recordings and **seven100-v1**:
100 native PNGs, AI-only proposed labels, separate split JSON and source/checksum
metadata. Frames 001–090 are training from the original four SDR clips; frames
091–100 are validation from the new three HLG clips, using one fixed HLG-to-SDR
annotation conversion at native geometry.

The user confirmed two recording sessions. `new-three-session-01` groups the three
new clips separately from the old four; it does not assert an exact capture date.
In this release every human `objects` field is null: it holds the AI drafts. Chi-Han Chiu reviewed all 100 frames on 2026-11-17 and accepted every proposal unchanged; no second review has been performed.
The reviewed revision `seven100-v1-review1` is recorded in GitHub
(`data/manifests/seven100-v1-review1.json`) and rebuilt locally from these drafts with
`scripts/apply_seven100_review.py`; it has not been uploaded to HF. The validation set has only ten selected frames
and its session/resolution/input domain differ together.

The release was verified by re-downloading all 117 allowlisted files at the
immutable commit and comparing byte sizes/SHA-256. All seven pre-existing raw
video tree entries and the repository's private visibility were unchanged.

## Authenticate

Authenticate in your own terminal; never put a token in source or chat. Use a
fine-grained token with access to the existing CourtRef organization dataset.

```sh
uv run --frozen hf auth login
uv run --frozen hf auth whoami
```

## Restore on another computer

Clone the GitHub code and run `make bootstrap`. Then restore the pinned data into
`data/` so project-relative `data/...` references in the frame/label JSON resolve:

```sh
uv run --frozen hf download CourtRef/ece-253 --repo-type dataset \
  --revision 77e5428dc5d56f31ffffe05d846b4fbf50225c12 --local-dir data \
  --include "raw/**" --include "frames/seven100-v1/**" \
  --include "annotations/seven100-v1/**" --include "manifests/**" \
  --include "recipes/seven100-v1/**"
make data-check
uv run --frozen python scripts/build_annotation_seven.py
uv run --frozen python scripts/build_labbook.py --record-date 2026-11-17
make html-index
```

Pandoc is required for the lab-book HTML. Local entries are
`output/html/index.html` (all reports),
`output/annotations/seven100-v1/index.html` and `output/labbook/index.html`.
`make data-check` verifies raw recordings; the annotation review builder verifies
100 native image hashes, dimensions, boxes and the session/video-separated split.
It does not launch model training or inference.

`make data-restore` currently restores only registered raw recordings. `make frames`
and `make annotations` create the generic SDR development template, not the curated
100-frame label batch. Use the explicit download above for that batch.

## Checksums and provenance

`manifests/seven100-v1.sha256.json` on HF records hashes and byte sizes for the
released batch, small metadata, recipe snapshots and dataset card; the ledger
excludes itself to avoid a circular checksum. Raw checksums are in the capture
manifests. Recipe files are source snapshots; execute the project scripts from
the GitHub checkout rather than running a downloaded recipe in place.

Older revision IDs inside extraction provenance refer to the original raw input
revision; the release pin above identifies the later commit publishing the derived
frames/labels. These are different provenance boundaries, not conflicting pins.

## Later uploads and storage roles

Raw/derived images, labels and frozen splits belong in the dataset repository.
Trained weights belong in a separate model repository. Code, small manifests,
method configs, research documents and selected report assets belong in GitHub.
Keep the existing dataset private; no public license has been selected.

`make hf-prepare` prepares only a raw-capture bundle under `tmp/` and never uploads.
For a later annotation version, explicitly select its payload, preserve raw files,
record label-review status, upload with a parent-revision guard, verify the returned
immutable revision, then update the storage pin and release receipt. Do not upload
the workspace root, exploratory candidates, local runs, weights or credentials.
