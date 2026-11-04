# Data layout and provenance

GitHub stores `manifests/` and small source/configuration records. Raw videos,
extracted dataset frames, bulk annotations, third-party downloads, and processed
datasets are ignored by Git and stored locally or in the appropriate HF dataset.
The selected images in `proposal/figures/` are deliberately kept in GitHub so the
report builds without a dataset download.

The four original pilot files are in `raw/pilot/`. Their relative paths, file sizes,
SHA-256 checksums, session ID, and role are in `manifests/pilot-videos.csv`.
All belong to one nighttime pilot session and are reserved for proposal examples
and pilot/development work, not a held-out test set. They currently have no
dataset-wide ball annotations or formal train/validation/test splits.

Future layout:

```text
raw/<session-id>/...              Unmodified captures
frames/<session-id>/...           Extracted source frames
annotations/<dataset-version>/   Ball labels, issue labels, and split membership
processed/<experiment-id>/...     Reproducible processing outputs
external/<source>/<version>/...   Original third-party downloads
manifests/...                    Small, versioned inventories
```

Keep complete sessions in one split and assign processed derivatives the same
split as their source. Record the source video and frame index for each frame.
Log capture settings and method parameters when those experiments are implemented.
Put compact aggregate metrics in `results/`; bulk per-image outputs belong with
the experiment data rather than in Git history.

The current upload preparation script intentionally includes only the four pilot
MOV files listed in the manifest. Adding annotation/frame releases will require
an explicit manifest and an updated upload plan. It does not upload `external/`.
