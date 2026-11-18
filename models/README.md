# Model artifacts

Keep model documentation and source references in GitHub. Downloaded weights go
in `pretrained/`; trained/fine-tuned outputs go in `checkpoints/`. Both directories
and common checkpoint extensions are ignored by Git. There is no task-trained model checkpoint in this project yet.
`make model-prepare` downloads official COCO-pretrained YOLO11n into the ignored
weights directory and records its source, size and SHA-256 in `yolo11n.json`.
That file is provenance, not evidence of pickleball accuracy.

The planned detector fallback is YOLO11n; the lighting comparison uses a pretrained
Flare7K++ Uformer. Recover and identify the earlier YOLO demo checkpoint if
available. Record the exact source, version/revision, checksum, class mapping,
and training configuration before using any checkpoint in an experiment.

Use a separate HF **model** repository for our trained detector when it exists.
Include a model card describing data/splits, detector settings, metrics, limits,
and the preprocessing assumptions. Fill in `hf_model_repo` and
`hf_model_revision` in `configs/storage.json` after publishing a version.

Existing weights should normally be obtained from their upstream source, rather
than copied into our repository. The proposal bibliography records the research
references; preserve applicable model/code licenses and attribution separately.
