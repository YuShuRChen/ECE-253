# Image Preprocessing for Robust Pickleball Detection

ECE 253 project by Yu-Shu Chen, Chi-Han Chiu, and Yuan Lin Huang.
We will compare YOLO detections on original and processed versions of identical
images, studying illumination/glare, motion blur, and similar-colored backgrounds.
The repository includes a shared uv environment, provenance-aware development
preparation, a common method runner, and pretrained YOLO11n diagnostic inference.
Standard MSR, Wiener, Richardson–Lucy and luminance CLAHE are implemented; Uformer and
decorrelation are not yet.

**Current results** (labels `seven100-v1-review1`, single human reviewer; zero-shot COCO YOLO11n):

- **Default settings** — no method finds more of the 90 training balls than the original frames
  ([scores](results/seven100-v1-review1/README.md), [secondary metrics](results/seven100-v1-review1/secondary/README.md)).
- **Best config per method**, chosen on the training frames by mean confidence × IoU (S) under a
  [rule fixed before scoring](results/seven100-v1-review1/EVALUATION_PLAN_ADDENDUM_2.md):
  Wiener, RL and CLAHE reach the original frames' S on training; MSR improves but stays below.
- **Validation** (10 frames, run once after selection): only CLAHE shows no clear difference from the
  original; MSR, RL and Wiener score lower, likely because kernel sizes were tuned in 4K pixels and
  validation is 1080p ([best-settings results](results/best-settings-v1/README.md)). For Wiener and
  RL this reason is not supported: deblurring train-sweep-v2 found ball streaks of similar pixel
  length in both splits (box-shape proxy).
- **Deblurring, final** ([train-sweep-v3](workspaces/deblurring/experiments/train-sweep-v3/README.md),
  246 training frames including eleven-v1): strength blending and ROI restoration were added.
  - No Wiener/RL setting beats the original frames; all 18 training CIs are below zero.
  - The 32 new validation frames agree.
  - Decision: no deblurring.

Planned: scale-aware tuning, Uformer, decorrelation, per-method adaptations, detector fine-tuning,
a second label review and a new held-out test session. Start with [team onboarding](docs/team-workspaces.md).
The project-update deck, script and PDF are in [`reports/project-update/`](reports/project-update/script.md).

## Repository layout

```text
reports/proposal/         Proposal LaTeX, bibliography, figures, audit and project-proposal.pdf
reports/final-report/     Final-report LaTeX, figures, tables and final-project-report.pdf
templates/icassp2027/      Original supplied ICASSP template and examples
workspaces/               Three human-owned method/config/test directories; experiments/ per owner
src/ece253/               Shared data, frame, preprocessing and detector tools
tests/                    Shared integrity and interface checks
configs/                  Pinned storage and shared development/detector settings
scripts/                  Repository checks, review/scoring scripts, upload-bundle preparation
analysis/                 Secondary metrics and best-config selection (outside the run snapshot)
reports/project-update/   Project-update deck: spec, figures, renderer, PPTX/PDF and script
data/manifests/           Small capture inventory with SHA-256 checksums
data/raw/session-NNN/     Original MOV recordings grouped by recording visit [local / Hugging Face]
data/frames/              Extracted dataset images [local / Hugging Face]
data/annotations/         Bulk labels and split assignments [local / Hugging Face]
data/processed/           Processed dataset variants [local / Hugging Face]
data/external/            Downloads of third-party datasets [local]
models/pretrained/        Upstream model downloads [local]
models/checkpoints/       Our trained checkpoints [local / HF model repo]
results/                  Evaluation plans, scored tables and best-config summaries
docs/huggingface/         Dataset card and Hub setup instructions
docs/labbook/             English research plan, parameter trials and metric definitions
output/annotations/       Annotation review pages; seven100-v1 is tracked (text predates the review)
output/labbook/           Generated lab-book HTML and inventory [local]
output/html/              Generated HTML navigation index [local]
tmp/                      Build intermediates and prepared upload bundles [local]
```

The local data/model directories are ignored by Git. Cloning GitHub does not
download the recordings. See the [original capture inventory](data/manifests/pilot-videos.csv),
[additional capture inventory](data/manifests/captures-2026-11-17.csv) and
[storage instructions](docs/huggingface/README.md) to restore them later.

## GitHub and Hugging Face

| GitHub | Hugging Face |
| --- | --- |
| Code, configurations, instructions, environment specifications | Raw recordings and extracted dataset frames |
| Proposal/report sources and small final PDFs | Annotation files, frozen dataset splits, bulk processed variants |
| Selected report figures and small metrics tables | Our trained model weights and large experiment outputs |
| Data manifests, checksums, source attribution | Dataset card; model card when a trained model exists |

All 22 original recordings are stored in the private **dataset** repository
[`CourtRef/ece-253`](https://huggingface.co/datasets/CourtRef/ece-253), with the
verified revision pinned in `configs/storage.json`. See `data/README.md` and
`data/manifests/sessions.json` for the four recording visits and stable session IDs.
The shared fine-tuned detector is stored separately in the private **model**
repository [`CourtRef/ece-253-models`](https://huggingface.co/CourtRef/ece-253-models).
Its verified revision is also pinned in `configs/storage.json`. Third-party datasets and
pretrained models are downloaded from their original sources, with their own
attribution and terms; they are not part of the pilot upload bundle. No
project-wide or dataset license has been selected.

### Published HF resources and download

Pinned release: **`a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7`**.
These private links require dataset access:

| Resource | HF location | Contents |
| --- | --- | --- |
| Raw recordings | [raw/](https://huggingface.co/datasets/CourtRef/ece-253/tree/a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7/raw) | 22 original MOV files in four session folders |
| Native frames | [frames/seven100-v1/](https://huggingface.co/datasets/CourtRef/ece-253/tree/a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7/frames/seven100-v1) | 100 PNGs and frame/source manifest |
| Draft labels and splits | [annotations/seven100-v1/](https://huggingface.co/datasets/CourtRef/ece-253/tree/a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7/annotations/seven100-v1) | Proposed objects and 90/10 split JSON |
| Source/split metadata | [manifests/](https://huggingface.co/datasets/CourtRef/ece-253/tree/a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7/manifests) | Capture inventory, selection index and SHA-256 ledger |
| Recipe snapshots | [recipes/seven100-v1/](https://huggingface.co/datasets/CourtRef/ece-253/tree/a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7/recipes/seven100-v1) | HLG policy, code snapshots and locked environment |

From the repository root, authenticate and restore the pinned payload into
`data/`. Use the project environment's HF CLI; no separate global install is needed:

```sh
make bootstrap
uv run --frozen hf auth login
uv run --frozen hf download CourtRef/ece-253 --repo-type dataset \
  --revision a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7 --local-dir data \
  --include "raw/**" --include "frames/seven100-v1/**" \
  --include "annotations/seven100-v1/**" --include "manifests/**" \
  --include "recipes/seven100-v1/**"
make data-check
```

The frame/label JSON uses project-relative `data/...` paths, so retain this layout.
Then rebuild local reports using the commands below. See the
[detailed restore guide](docs/huggingface/README.md) for checksum/provenance rules.

### Fine-tuned YOLO model download

Keep the trained weights at the path expected by the existing detector config:

```text
models/checkpoints/finetune-a-v1/yolo11n-ball-original.pt
```

From the repository root, after authenticating with access to the private model
repo, download directly into the correct layout:

```sh
uv run --frozen --extra detector hf download CourtRef/ece-253-models \
  finetune-a-v1/yolo11n-ball-original.pt \
  --revision d8f147cdfb9c66092e9b39032519a8e86351b74c \
  --local-dir models/checkpoints
```

The command retains the remote `finetune-a-v1/` directory, so no manual move is
needed. If downloading through the HF website, create
`models/checkpoints/finetune-a-v1/` and put `yolo11n-ball-original.pt` there.
The weight file stays ignored by Git; its config and checksum record are tracked.
See [model details and verification](models/README.md#shared-fine-tuned-yolo-detector)
and the [fine-tuned detector config](workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml).

## Current annotation batch

**seven100-v1 contains 100 native frames: orders 001–090 training and 091–100
validation.** The recording sessions stay in separate splits.

| Split | Recording | Frames | Input |
| --- | --- | ---: | --- |
| Training | IMG_0416 | 29 | SDR, 3840×2160 |
| Training | IMG_0417 | 21 | SDR, 3840×2160 |
| Training | IMG_0419 | 30 | SDR, 3840×2160 |
| Training | IMG_0420 | 10 | SDR, 3840×2160 |
| Validation | IMG_2041 | 3 | HLG converted to SDR, 1920×1080 |
| Validation | IMG_2044 | 3 | HLG converted to SDR, 1920×1080 |
| Validation | IMG_2045 | 4 | HLG converted to SDR, 1920×1080 |

The [selection/split index](data/manifests/annotation-seven100-v1.csv) is tracked
in Git. Native PNGs, proposed labels and split JSON are published in the private
HF dataset at the verified revision pinned in `configs/storage.json`. The
[release receipt](data/manifests/seven100-v1-release.json) records verification of
all 117 uploaded files, including all 100 PNGs. Follow the
[batch restoration guide](docs/huggingface/README.md) to download them; generated
review pages remain local. `make data-restore` alone restores only raw recordings.

The 100 labels began as AI visual proposals (including three partially visible
balls); unidentifiable candidates were excluded, never made negative labels.
Chi-Han Chiu reviewed all 100 frames on 2026-11-17 and accepted every proposal unchanged; no second review has been performed. The reviewed revision `seven100-v1-review1` is built from the
[review record](data/manifests/seven100-v1-review1.json) with
`uv run --frozen python scripts/apply_seven100_review.py` and is the only label set
used for scoring. The HF release still holds the v1 drafts.
Validation has only ten selected frames from one session, and session, resolution
and SDR/HLG input domain differ together; keep a separate final test set.

Current assets and local entry points:

- Native frames/manifest: `data/frames/seven100-v1/`.
- Proposed labels and split JSON: `data/annotations/seven100-v1/`.
- Annotation review: `output/annotations/seven100-v1/index.html` (tracked; its text still calls the
  labels drafts awaiting review — rebuild with `scripts/build_annotation_seven.py` to refresh).
- Scores and best configs: [`results/`](results/), per-owner runs in `workspaces/*/experiments/`.
- All local HTML reports: `output/html/index.html` (build with `make html-index`).
- Lab book: [research plan](docs/labbook/LABBOOK.md),
  [classical parameter tuning](docs/labbook/CLASSICAL_METHODS.md) and
  [metric definitions](docs/labbook/METRICS.md).

Follow the [annotation protocol](docs/annotation-protocol.md) and
[fixed HLG conversion policy](docs/annotation-hlg-policy.md). The superseded
small-pilot experimental results were removed. Results for this batch are in
[`results/`](results/) and summarised at the top of this README.

## Common commands

Use uv and Python 3.12; `uv.lock` fixes the resolved dependencies. Each member
uses their own checkout, environment, and personal branch, with shared data
revision and detector settings. Building the proposal separately requires LaTeX
and BibTeX; research setup does not rebuild or modify the proposal.

```sh
make bootstrap        # Sync locked shared + detector environment
make data-restore     # Authenticate to HF first; restore the pinned recordings
make data-check       # Verify every registered capture (currently seven)
make data-inventory   # Record source formats; no session inference
make frames           # Extract SDR pilot development frames with provenance
make annotations      # Create an unreviewed template; preserve existing edits
make model-prepare    # Official YOLO11n asset + checksum metadata
make workspace-check # Validate ownership and the six method entries/statuses
make test             # Shared and workspace tests
make check            # Reject bulk data, weights and oversized Git files
make hf-prepare       # Stage a local dataset bundle; no upload
make html-index       # Build a local navigation page; leave report assets in place
```

`make frames` and `make annotations` prepare the generic SDR development template,
not the curated seven100-v1 batch. Once its native frames and proposal JSON are
available locally, rebuild the review and lab-book HTML with:

```sh
uv run --frozen python scripts/build_annotation_seven.py
uv run --frozen python scripts/build_labbook.py --record-date 2026-11-17
make html-index
```

The lab-book renderer also requires Pandoc. `scripts/prepare_annotation_seven.py`
prepares HLG candidate views for inspection; it does not create the final manual
selection or approved labels. None of these commands launches model training.

## Local HTML report area

Open **`output/html/index.html`** as the single entry point for annotation review,
the lab book, parameter/metric pages and available development diagnostics.
`make html-index` refreshes the navigation and marks reports that are not built yet.

Keep each report package intact:

```text
output/
  html/index.html                    Shared navigation entry
  annotations/seven100-v1/            Review HTML + crop/context images
  labbook/                           Lab-book HTML + generated inventory
  diagnostics/<run-id>/               Run-specific HTML + supporting assets
```

The HTML area is a local report collection, not an upload destination or a place
to copy isolated HTML files. Existing report folders stay in place because their
relative links reference images, JSON and native data. Generated navigation,
annotation review and lab-book outputs are ignored by Git; their builders and
source documents are committed. There is no public hosting configured here.

The proposal builds from its committed figure assets without raw video access.
Their provenance is recorded in [sources.csv](reports/proposal/figures/sources.csv), using
paths relative to the repository root. The [requirements audit](reports/proposal/requirements-audit.csv)
maps the proposal to Handout 3.
The repository check rejects bulk data, model payloads, local environment files,
and files larger than this project's 10 MiB per-file Git budget.

## Experiment ownership

| Member | Issue | Selected methods |
| --- | --- | --- |
| Yu-Shu Chen | Illumination/glare | Multiscale Retinex; pretrained Flare7K++ Uformer |
| Chi-Han Chiu | Motion blur | Wiener; Richardson–Lucy deconvolution |
| Yuan Lin Huang | Background color similarity | Luminance CLAHE; regularized color decorrelation |

Fine-tune one detector if needed, then freeze its weights and settings for the
paired preprocessing comparisons. Group recording sessions across splits;
original frames and every processed derivative stay in the same split.

Ownership, API contracts, annotation rules, branch commands and setup limitations
are documented in [team-workspaces.md](docs/team-workspaces.md).

The four-arm unlabeled development experiment is described in
[development-baselines.md](docs/development-baselines.md). Its diagnostic report
contains predictions and previews, not accuracy claims.
