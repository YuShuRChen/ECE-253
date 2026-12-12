# Hugging Face storage and restoration

The public dataset is [CourtRef/ece-253](https://huggingface.co/datasets/CourtRef/ece-253).
`configs/storage.json` pins the verified release **a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7**. Its small release
receipt is `data/manifests/sessions-v1-release.json`. The historical seven100-v1
receipt is preserved separately.

The dataset became public on December 11, 2026. Anonymous downloads are
available; writes still require an authorized account. The separate
[model repository](https://huggingface.co/CourtRef/ece-253-models) is also public.
For later frame batches and report supplements, see the
[final-report reproduction guide](../../reports/final-report/README.md).

## Original pinned batch

The repository contains 22 unmodified source recordings in four `raw/session-NNN/`
folders and the unchanged **seven100-v1** annotation batch:
100 native PNGs, AI-only proposed labels, separate split JSON and source/checksum
metadata. Frames 001–090 are training from the original four SDR clips; frames
091–100 are validation from the new three HLG clips, using one fixed HLG-to-SDR
annotation conversion at native geometry.

The user confirmed four recording visits. Only `session-001` and `session-002`
contribute to seven100-v1; the 15 clips in sessions 003 and 004 remain unassigned
and have no released frames or labels. The session registry preserves the earlier
IDs and paths as aliases; no capture dates are inferred.
In this release every human `objects` field is null: it holds the AI drafts. Chi-Han Chiu reviewed all 100 frames on 2026-11-17 and accepted every proposal unchanged; no second review has been performed.
The reviewed revision `seven100-v1-review1` is recorded in GitHub
(`data/manifests/seven100-v1-review1.json`) and rebuilt locally from these drafts with
`scripts/apply_seven100_review.py`; it has not been uploaded to HF. The validation set has only ten selected frames
and its session/resolution/input domain differ together.

The release has 143 files. All 22 videos and all changed metadata (31 files in
total) were re-downloaded at the immutable commit and checked by size/SHA-256.
The remaining 112 files matched their pre-upload blob identities. All 104 frame
and annotation files are unchanged. The seven historical raw paths were replaced
by session paths without changing their video bytes. The repository was private
at publication and has since been made public.

## Authenticate

Authentication is optional for public dataset and model downloads. For authorized
writes, authenticate in your own terminal; never put a token in source or chat.
Use a fine-grained token scoped to the relevant CourtRef repository.

```sh
uv run --frozen hf auth login
uv run --frozen hf auth whoami
```

## Restore on another computer

Clone the GitHub code and run `make bootstrap`. Then restore the pinned data into
`data/` so project-relative `data/...` references in the frame/label JSON resolve:

```sh
uv run --frozen hf download CourtRef/ece-253 --repo-type dataset \
  --revision a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7 --local-dir data \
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

`manifests/sessions-v1.sha256.json` records hashes and byte sizes for every file
in the current release except itself. Raw checksums also appear in the capture
manifests. `seven100-v1.sha256.json` remains the historical ledger for revision
`77e5428dc5d56f31ffffe05d846b4fbf50225c12`; its card/source-manifest hashes refer to
that earlier snapshot. Recipe files are historical source snapshots; execute the
current GitHub scripts rather than running a downloaded recipe in place.

Older revision IDs inside extraction provenance refer to the original raw input
revision; the release pin above identifies the later commit publishing the derived
frames/labels. These are different provenance boundaries, not conflicting pins.

## Later uploads and storage roles

The December 5 release uses `raw/session-NNN/*.MOV` for four confirmed recording
visits (22 clips). `data/manifests/sessions.json` maps the earlier source paths and
session IDs to the current ones. `make data-restore` uses the current pin and
registered capture manifests to restore all 22 videos. Existing seven100-v1
label/frame files retain their historical provenance and checksums; the updated
annotation builder locates source videos through the current capture manifests
and verifies the original source hashes.

Raw/derived images, labels and frozen splits belong in the dataset repository.
Trained weights belong in a separate model repository. Code, small manifests,
method configs, research documents and selected report assets belong in GitHub.
The dataset is public; no project-wide or dataset license has been selected.

`make hf-prepare` prepares only a raw-capture bundle under `tmp/` and never uploads.
For a later annotation version, explicitly select its payload, preserve raw files,
record label-review status, upload with a parent-revision guard, verify the returned
immutable revision, then update the storage pin and release receipt. Do not upload
the workspace root, exploratory candidates, local runs, weights or credentials.
