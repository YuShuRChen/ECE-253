# Hugging Face storage setup

The dataset destination is the existing **dataset** repository
[`CourtRef/ece-253`](https://huggingface.co/datasets/CourtRef/ece-253).
It is private for course/team work and contains seven original recordings,
checksum manifests, and a dataset card. Four are the original pilot clips; three
were added in the November 17, 2026 upload batch under `raw/incoming/2026-11-17/`.
The new files were re-downloaded at the pinned revision and their byte sizes and
SHA-256 checksums matched the supplied originals. Their session IDs and split
roles remain unassigned; the upload date is not an asserted capture date. `configs/storage.json` pins the verified dataset revision
`4fa17a48233b7ef3f92518e7a9f1c3e6f20d006d`. A separate model repo can wait until
there is a trained checkpoint.

## Authenticate and prepare

Sign in through your own terminal; do not put a token in this repository or in
chat. A fine-grained token must include repository read/write permissions for
`CourtRef/ece-253` or the `CourtRef` organization. Personal `yctree` repository
permissions alone do not grant access to the organization's private dataset.

```sh
hf auth login --force
hf auth whoami
make data-check
make hf-prepare
```

`make hf-prepare` prints a new `tmp/hf-dataset-...` directory each time. It copies
only the dataset card, pilot manifest, and the four checksum-verified recordings.
It never creates a remote repo or uploads anything. It excludes third-party data,
model weights, local environment files, and the rest of the working directory.

## Upload a later pilot revision

Use the exact prepared directory printed above, not the project root:

```sh
hf upload CourtRef/ece-253 tmp/hf-dataset-REPLACE_WITH_ACTUAL_SUFFIX . \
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
hf download CourtRef/ece-253 --repo-type dataset \
  --revision 4fa17a48233b7ef3f92518e7a9f1c3e6f20d006d --local-dir data \
  --include "raw/pilot/*" --include "raw/incoming/*" --include "manifests/*.csv"
make data-check
```

The Hub's `raw/pilot/`, `raw/incoming/`, and `manifests/` paths match this local
layout. `make data-check` currently verifies only the four original pilot clips;
the new recordings are inventoried separately in
`data/manifests/captures-2026-11-17.csv`.

## Storage roles

Raw/derived images, labels, splits, and large per-image outputs are dataset assets.
Our trained weights belong in a model repo with a model card. Upstream third-party
datasets/weights stay attributed to their original source and are not automatically
mirrored. Small capture manifests, processing configs, metrics, report figures,
and PDFs remain in GitHub.

References: [HF CLI](https://huggingface.co/docs/huggingface_hub/guides/cli),
[dataset cards](https://huggingface.co/docs/hub/datasets-cards).
