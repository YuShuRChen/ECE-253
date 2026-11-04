# Hugging Face storage setup

The local repository is ready before creating a remote HF repository. Use one
private **dataset** repo initially, for example `YOUR_ACCOUNT/ece253-pickleball`.
A separate model repo can wait until there is a trained checkpoint.

## Authenticate and prepare

The installed CLI's saved credential failed verification during setup. Sign in
through your own terminal; do not put a token in this repository or in chat.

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

## Upload when the destination is chosen

Use the exact prepared directory printed above, not the project root:

```sh
hf upload YOUR_ACCOUNT/ece253-pickleball tmp/hf-dataset-REPLACE_WITH_ACTUAL_SUFFIX . \
  --repo-type dataset --private \
  --commit-message "Add ECE 253 pilot captures and manifest"
```

This command can create a private dataset repository if it does not exist.
`--private` does not change the visibility of an existing repository; check the
chosen destination's settings before using an existing repo. After upload, record
the repo ID and full commit SHA in `configs/storage.json` as `hf_dataset_repo`
and `hf_dataset_revision` and commit that small config to GitHub. Keep the dataset
private until the team selects a sharing policy and dataset license.

## Restore on another computer

After cloning GitHub and authenticating for private data, download the recorded
dataset revision into `data/`. Include only the payload paths so the Hub card
does not replace the GitHub data-layout guide:

```sh
hf download YOUR_ACCOUNT/ece253-pickleball --repo-type dataset \
  --revision FULL_DATASET_COMMIT_SHA --local-dir data \
  --include "raw/pilot/*" --include "manifests/pilot-videos.csv"
make data-check
```

The Hub's `raw/pilot/` and `manifests/` paths match this local layout.

## Storage roles

Raw/derived images, labels, splits, and large per-image outputs are dataset assets.
Our trained weights belong in a model repo with a model card. Upstream third-party
datasets/weights stay attributed to their original source and are not automatically
mirrored. Small capture manifests, processing configs, metrics, report figures,
and PDFs remain in GitHub.

References: [HF CLI](https://huggingface.co/docs/huggingface_hub/guides/cli),
[dataset cards](https://huggingface.co/docs/hub/datasets-cards).
