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
and [storage instructions](docs/huggingface/README.md) to restore them later.

## GitHub and Hugging Face

| GitHub | Hugging Face |
| --- | --- |
| Code, configurations, instructions, environment specifications | Raw recordings and extracted dataset frames |
| Proposal/report sources and small final PDFs | Annotation files, frozen dataset splits, bulk processed variants |
| Selected report figures and small metrics tables | Our trained model weights and large experiment outputs |
| Data manifests, checksums, source attribution | Dataset card; model card when a trained model exists |

The four pilot recordings are stored in the private **dataset** repository
[`CourtRef/ece-253`](https://huggingface.co/datasets/CourtRef/ece-253), with the
verified revision pinned in `configs/storage.json`. Create a separate **model**
repository when we have a checkpoint to preserve. Third-party datasets and
pretrained models are downloaded from their original sources, with their own
attribution and terms; they are not part of the pilot upload bundle. No
project-wide or dataset license has been selected.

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
