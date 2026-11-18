# Image Preprocessing for Robust Pickleball Detection

ECE 253 project by Yu-Shu Chen, Chi-Han Chiu, and Yuan Lin Huang.
We will compare YOLO detections on original and processed versions of identical
images, studying illumination/glare, motion blur, and similar-colored backgrounds.
The current repository contains the proposal and data preparation infrastructure;
the preprocessing algorithms, detector training, and evaluation are planned work.

## Repository layout

```text
proposal/                 Proposal LaTeX, bibliography, selected figures, audit
output/pdf/               Small, shareable report PDFs
templates/icassp2027/      Original supplied ICASSP template and examples
configs/storage.json      HF repository IDs/revisions; no tokens
scripts/                  Repository checks and local upload-bundle preparation
data/manifests/           Small capture inventory with SHA-256 checksums
data/raw/pilot/           Four original MOV recordings [local / Hugging Face]
data/frames/              Extracted dataset images [local / Hugging Face]
data/annotations/         Bulk labels and split assignments [local / Hugging Face]
data/processed/           Processed dataset variants [local / Hugging Face]
data/external/            Downloads of third-party datasets [local]
models/pretrained/        Upstream model downloads [local]
models/checkpoints/       Our trained checkpoints [local / HF model repo]
results/                  Curated small metrics tables and publication figures
docs/huggingface/         Dataset card and Hub setup instructions
tmp/                      Build intermediates and prepared upload bundles [local]
```

The local data/model directories are ignored by Git. Cloning GitHub does not
download the recordings. See [the data inventory](data/manifests/pilot-videos.csv)
and [HF download instructions below](#hf-resources-and-download) to restore them later.

## GitHub and Hugging Face

| GitHub | Hugging Face |
| --- | --- |
| Code, configurations, instructions, environment specifications | Raw recordings and extracted dataset frames |
| Proposal/report sources and small final PDFs | Annotation files, frozen dataset splits, bulk processed variants |
| Selected report figures and small metrics tables | Our trained model weights and large experiment outputs |
| Data manifests, checksums, source attribution | Dataset card; model card when a trained model exists |

All seven original recordings and the 100-frame annotation draft are stored in the private **dataset** repository
[`CourtRef/ece-253`](https://huggingface.co/datasets/CourtRef/ece-253), with the
verified revision pinned in `configs/storage.json`. Create a separate **model**
repository when we have a checkpoint to preserve. Third-party datasets and
pretrained models are downloaded from their original sources, with their own
attribution and terms; they are not part of the pilot upload bundle. No
project-wide or dataset license has been selected.

## HF resources and download

The current published batch is **seven100-v1**, pinned at
`1c45e18a486fd40770e54011b4af55fa37709a94`. The links below point to that immutable release;
access requires a Hugging Face account with permission to the private dataset.

| Resource | HF location | Contents |
| --- | --- | --- |
| Raw recordings | [raw/](https://huggingface.co/datasets/CourtRef/ece-253/tree/1c45e18a486fd40770e54011b4af55fa37709a94/raw) | Seven unchanged MOV files |
| Native frames | [frames/seven100-v1/](https://huggingface.co/datasets/CourtRef/ece-253/tree/1c45e18a486fd40770e54011b4af55fa37709a94/frames/seven100-v1) | 100 PNGs and frame/source manifest |
| Draft labels and splits | [annotations/seven100-v1/](https://huggingface.co/datasets/CourtRef/ece-253/tree/1c45e18a486fd40770e54011b4af55fa37709a94/annotations/seven100-v1) | Proposed objects, 90/10 split JSON and exclusions |
| Source/split metadata | [manifests/](https://huggingface.co/datasets/CourtRef/ece-253/tree/1c45e18a486fd40770e54011b4af55fa37709a94/manifests) | Capture inventory, selection index and SHA-256 ledger |
| Recipe snapshots | [recipes/seven100-v1/](https://huggingface.co/datasets/CourtRef/ece-253/tree/1c45e18a486fd40770e54011b4af55fa37709a94/recipes/seven100-v1) | HLG policy, code snapshots and locked environment |

The 100 native frames are grouped by recording session: orders 001–090 are
training from IMG_0416/0417/0419/0420 (29/21/30/10 frames), while orders 091–100
are validation from IMG_2041/2044/2045 (3/3/4 frames), a separate session. The
new clips use a fixed native-geometry HLG-to-SDR conversion documented in the
published recipe snapshots.

**Labels are AI visual proposals awaiting human confirmation.** Human `objects`
remain null; split names do not authorize training or accuracy scoring. Only ten
selected validation frames are available, and session, resolution and SDR/HLG
input domain differ together. No preprocessing improvement is claimed.

From the repository root, use [uv](https://docs.astral.sh/uv/getting-started/installation/)
to run the pinned HF CLI in an isolated environment. This works on `main` without
the development branch's project environment:

```sh
uvx --from huggingface-hub==1.33.0 hf auth login
uvx --from huggingface-hub==1.33.0 hf download CourtRef/ece-253 --repo-type dataset \
  --revision 1c45e18a486fd40770e54011b4af55fa37709a94 --local-dir data \
  --include "raw/**" --include "frames/seven100-v1/**" \
  --include "annotations/seven100-v1/**" --include "manifests/**" \
  --include "recipes/seven100-v1/**"
```

This restores seven MOVs, 100 PNGs, proposal/split JSON, source metadata and recipe
snapshots under `data/`. Keep that layout because frame/label records use
project-relative `data/...` paths. The SHA-256 ledger is downloaded as
`data/manifests/seven100-v1.sha256.json`. The published release was verified by
re-downloading all 117 released files and matching their byte sizes and hashes;
the existing seven raw recordings and private visibility were unchanged.

Useful local paths after download:

```text
data/raw/pilot/                         Original four recordings
data/raw/incoming/2026-11-17/           Additional three recordings
data/frames/seven100-v1/                Native PNGs and frame/source manifest
data/annotations/seven100-v1/           proposals/train/validation/rejected JSON
data/manifests/                        Source/split metadata and checksum ledger
data/recipes/seven100-v1/               Conversion policy and source snapshots
```

The HTML review/lab-book builders and shared uv project environment currently live
on [stage/update-baselines](https://github.com/YuShuRChen/ECE-253/tree/stage/update-baselines).
Use that branch's README for generating `output/html/index.html` and the annotation
review; the download command above does not require changing branches. Generated
HTML is local and is not part of the HF payload.

## Common commands

Python 3.9+ is sufficient for the repository scripts; they use the standard
library. Building the proposal requires LaTeX with the packages used in
`proposal/proposal.tex` and BibTeX. MacTeX is detected automatically on macOS;
otherwise the build uses `/usr/bin`. Set `TEXBIN=/path/to/tex/bin` if needed.

```sh
make check          # Check the files that GitHub would receive
make proposal       # Build output/pdf/project-proposal.pdf
make data-check     # Verify the original pilot files against their checksums
make hf-prepare     # Prepare a local, explicit upload bundle under tmp/
```

The proposal builds from its committed figure assets without raw video access.
Their provenance is recorded in [sources.csv](proposal/figures/sources.csv), using
paths relative to the repository root. The [requirements audit](proposal/requirements-audit.csv)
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
