# Hugging Face storage setup

The dataset destination is the existing **dataset** repository
[`CourtRef/ece-253`](https://huggingface.co/datasets/CourtRef/ece-253).
It is private for course/team work. `configs/storage.json` pins the verified
release **`77e5428dc5d56f31ffffe05d846b4fbf50225c12`** (seven100-v1), which contains:

- seven unmodified recordings: the four original pilot clips under `raw/pilot/`
  and three clips from the November 17, 2026 upload batch under
  `raw/incoming/2026-11-17/` (the directory date is the upload batch, not an
  asserted capture date);
- **seven100-v1**: 100 native PNGs (`frames/seven100-v1/`), AI-proposed labels and
  the 90/10 split (`annotations/seven100-v1/`), source/checksum metadata
  (`manifests/`) and recipe snapshots (`recipes/seven100-v1/`), plus a dataset card.

Orders 001–090 are training from the original four clips; 091–100 are validation
from the new three, which form a separate confirmed session. **All labels are
unreviewed AI proposals**; human review is required before training or accuracy
scoring. The 116-file release was verified at the pinned revision
(unchanged objects by remote blob identity, changed files by re-download and SHA-256);
the earlier `rejected.json` selection record was removed. A separate model repo can wait until there is a
trained checkpoint.

## Authenticate and prepare

Sign in through your own terminal; do not put a token in this repository or in
chat. A fine-grained token needs read access to `CourtRef/ece-253` (or the
`CourtRef` organization) to download, and write access to upload. Personal
repository permissions alone do not grant access to the organization's private
dataset. On `main`, run the pinned HF CLI through uv as in the top-level README:

```sh
uvx --from huggingface-hub==1.33.0 hf auth login
uvx --from huggingface-hub==1.33.0 hf auth whoami
```

Upload preparation (maintainers only):

```sh
make data-check
make hf-prepare
```

`make hf-prepare` prints a new `tmp/hf-dataset-...` directory each time. On `main`
it copies only the dataset card, pilot manifest, and the four checksum-verified
pilot recordings; it does not stage frames, labels or the three new recordings.
It never creates a remote repo or uploads anything. It excludes third-party data,
model weights, local environment files, and the rest of the working directory.

## Upload a later pilot revision

Use the exact prepared directory printed above, not the project root:

```sh
uvx --from huggingface-hub==1.33.0 hf upload CourtRef/ece-253 tmp/hf-dataset-REPLACE_WITH_ACTUAL_SUFFIX . \
  --repo-type dataset --private \
  --commit-message "Add ECE 253 pilot captures and manifest"
```

This command can create a private dataset repository if it does not exist.
`--private` does not change the visibility of an existing repository; check the
chosen destination's settings before using an existing repo. After each upload, record
the repo ID and full commit SHA in `configs/storage.json` as `hf_dataset_repo`
and `hf_dataset_revision`, update the restore command below, and commit the small
config/docs changes to GitHub. Keep the dataset private until the team selects
a sharing policy and dataset license.

## Restore on another computer

After cloning GitHub and authenticating for private data, download the recorded
dataset revision into `data/`. Include only the payload paths so the Hub card
does not replace the GitHub data-layout guide:

```sh
uvx --from huggingface-hub==1.33.0 hf download CourtRef/ece-253 --repo-type dataset \
  --revision 77e5428dc5d56f31ffffe05d846b4fbf50225c12 --local-dir data \
  --include "raw/**" --include "frames/seven100-v1/**" \
  --include "annotations/seven100-v1/**" --include "manifests/**" \
  --include "recipes/seven100-v1/**"
make data-check
```

The Hub's `raw/`, `frames/`, `annotations/`, `manifests/` and `recipes/` paths
match this local layout; keep it, because frame/label records use project-relative
`data/...` paths. Downloaded manifests that are also tracked in Git are identical
at this revision. The per-file SHA-256 ledger for the release is
`data/manifests/seven100-v1.sha256.json`.

On `main`, `make data-check` verifies only the four original pilot clips; the new
recordings are inventoried in `data/manifests/captures-2026-11-17.csv`. Frame,
label and split verification, the annotation review page and the shared uv
environment live on the `stage/update-baselines` branch (see its README).

## Storage roles

Raw/derived images, labels, splits, and large per-image outputs are dataset assets.
Our trained weights belong in a model repo with a model card. Upstream third-party
datasets/weights stay attributed to their original source and are not automatically
mirrored. Small capture manifests, processing configs, metrics, report figures,
and PDFs remain in GitHub.

References: [HF CLI](https://huggingface.co/docs/huggingface_hub/guides/cli),
[dataset cards](https://huggingface.co/docs/hub/datasets-cards).
