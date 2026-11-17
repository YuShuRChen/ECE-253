# Image Preprocessing for Robust Pickleball Detection

ECE 253 project by Yu-Shu Chen, Chi-Han Chiu, and Yuan Lin Huang.
We will compare YOLO detections on original and processed versions of identical
images, studying illumination/glare, motion blur, and similar-colored backgrounds.
The repository includes a shared uv environment, provenance-aware development
preparation, a common method runner, and pretrained YOLO11n diagnostic inference.
Initial standard MSR, Wiener and luminance CLAHE implementations are available.
Uformer, Richardson–Lucy, decorrelation, adaptations, reviewed labels, detector
fine-tuning and accuracy evaluation remain planned work. Start with [team onboarding](docs/team-workspaces.md).

## Repository layout

```text
proposal/                 Proposal LaTeX, bibliography, selected figures, audit
output/pdf/               Small, shareable report PDFs
templates/icassp2027/      Original supplied ICASSP template and examples
workspaces/               Three human-owned method/config/test directories
src/ece253/               Shared data, frame, preprocessing and detector tools
tests/                    Shared integrity and interface checks
configs/                  Pinned storage and shared development/detector settings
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

All seven original recordings are stored in the private **dataset** repository
[`CourtRef/ece-253`](https://huggingface.co/datasets/CourtRef/ece-253), with the
verified revision pinned in `configs/storage.json`. Create a separate **model**
repository when we have a checkpoint to preserve. Third-party datasets and
pretrained models are downloaded from their original sources, with their own
attribution and terms; they are not part of the pilot upload bundle. No
project-wide or dataset license has been selected.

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
make workspace-check # Validate ownership and the six pending method entries
make test             # Shared and workspace tests
make check            # Reject bulk data, weights and oversized Git files
make hf-prepare       # Stage a local dataset bundle; no upload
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

Ownership, API contracts, annotation rules, branch commands and setup limitations
are documented in [team-workspaces.md](docs/team-workspaces.md).

The four-arm unlabeled development experiment is described in
[development-baselines.md](docs/development-baselines.md). Its diagnostic report
contains predictions and previews, not accuracy claims.
