# Model artifacts

Keep model documentation and source references in GitHub. Downloaded weights go
in `pretrained/`; trained/fine-tuned outputs go in `checkpoints/`. Both directories
and common checkpoint extensions are ignored by Git. The shared fine-tuned
detector is now available as described below.
`make model-prepare` downloads official COCO-pretrained YOLO11n into the ignored
weights directory and records its source, size and SHA-256 in `yolo11n.json`.
That file is provenance, not evidence of pickleball accuracy.

The planned detector fallback is YOLO11n; the lighting comparison uses a pretrained
Flare7K++ Uformer. Recover and identify the earlier YOLO demo checkpoint if
available. Record the exact source, version/revision, checksum, class mapping,
and training configuration before using any checkpoint in an experiment.

The trained detector is stored in the public HF **model** repository
[`CourtRef/ece-253-models`](https://huggingface.co/CourtRef/ece-253-models).
The pinned checkpoint can be downloaded without signing in. Its model card
records training/splits, settings, metrics and limits. `hf_model_repo` and `hf_model_revision` in
`configs/storage.json` pin the verified download.

Existing weights should normally be obtained from their upstream source, rather
than copied into our repository. The proposal bibliography records the research
references; preserve applicable model/code licenses and attribution separately.

## Shared fine-tuned YOLO detector

Yuan Lin's recorded `finetune-a-v1` checkpoint is available at
`models/checkpoints/finetune-a-v1/yolo11n-ball-original.pt`. The downloaded
5,572,954-byte file matches the existing experiment record exactly:
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`.
The immutable HF model revision is
`d8f147cdfb9c66092e9b39032519a8e86351b74c`.

```sh
uv run --frozen --extra detector hf download CourtRef/ece-253-models \
  finetune-a-v1/yolo11n-ball-original.pt \
  --revision d8f147cdfb9c66092e9b39032519a8e86351b74c \
  --local-dir models/checkpoints
```

The command writes the exact local path above without a separate move. If
downloading from the HF website instead, create `models/checkpoints/finetune-a-v1/`
and place `yolo11n-ball-original.pt` in it, keeping the filename unchanged.

Use `workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml`
for its class-0 mapping (`item`). Its existing plan fixes the operating threshold
at 0.25. The prior pretrained-detector comparison uses a different frozen
threshold and remains a separate experiment. Downloading this model does not
change the default pretrained detector config or the pinned dataset revision.

## Illumination restoration weights

`flare7kpp-uformer.json` pins the author-released Flare7K++ restoration checkpoint,
its official download archive, architecture revision and S-Lab license. Restore
it explicitly from the repository root:

```sh
uv run --frozen --extra illumination python -m workspaces.illumination.prepare_uformer
```

The weights stay ignored at `pretrained/flare7kpp-uformer.pth`; inference verifies
their size/SHA-256 and never downloads automatically. This is the image-restoration
model, separate from the shared YOLO ball detector. See the illumination workspace
README for native tiling, optional dependencies and standard/adapted comparisons.
