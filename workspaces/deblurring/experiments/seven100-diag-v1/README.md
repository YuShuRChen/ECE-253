# seven100-diag-v1 — identity vs Wiener vs Richardson–Lucy

**Unlabeled diagnostic, not an accuracy result.** All seven100-v1 labels are AI
proposals pending human review; no label or box was used to process, select or
score anything here. Prediction counts and confidence describe detector behaviour.

## What was run

| Arm | Config | Parameters | Run directory (local, ignored) |
|---|---|---|---|
| identity | `configs/identity.yaml` | none | `runs/shared/seven100-diag-v1` |
| Wiener | `workspaces/deblurring/configs/wiener.yaml` | 7 px, 0°, λ = 0.01, pad 16 | `runs/deblurring/seven100-diag-v1-wiener` |
| RL | `workspaces/deblurring/configs/richardson_lucy.yaml` | 7 px, 0°, 20 iterations, ε = 1e-6, pad 16 | `runs/deblurring/seven100-diag-v1-rl` |

- Inputs: all 100 frames of `data/frames/seven100-v1/frames.json` (90 train, 10 validation).
  The frames, proposals and split are identical at HF revisions `1c45e18` and `77e5428`.
- Code: commit `ab59b41`; every arm's source snapshot matches it. Runs are flagged
  dirty only because the working tree had untracked files.
- Detector: shared pretrained YOLO11n, class 32 (sports ball), imgsz 1280, conf 0.05,
  IoU 0.7, CPU — identical in all arms. Parameters are the committed fixed
  diagnostics, not tuned values.
- `run-record.json` keeps per-arm config/run/prediction hashes and runtime versions.

## Result

`summary.csv` (per split and method) and `paired-counts.csv` (per frame). Both are
written by `pair_runs.py`, which first checks the paired invariants: identical inputs,
model, detector settings and code across arms, and fresh processed outputs.
Box totals were also recounted independently from `predictions.json` with `jq`
(60 / 98 / 100 for identity / Wiener / RL).

- Training (90 frames): Wiener and RL nearly double predicted boxes over identity,
  while median confidence drops from about 0.32 to about 0.09.
- Validation (10 frames, other session and domain): Wiener changes every frame's
  count; RL gives fewer boxes than identity — the opposite direction to training.
- Preprocessing time is a single-pass observation, not a benchmark.

These are observations only; extra boxes may be false positives.

## Reproduce

After `make bootstrap`, `make model-prepare` and the seven100-v1 download:

```sh
F=data/frames/seven100-v1/frames.json
uv run --frozen --extra detector ece253 process --config configs/identity.yaml --frames $F --run-id seven100-diag-v1
uv run --frozen --extra detector ece253 detect --run runs/shared/seven100-diag-v1
uv run --frozen --extra detector ece253 process --config workspaces/deblurring/configs/wiener.yaml --frames $F --run-id seven100-diag-v1-wiener
uv run --frozen --extra detector ece253 detect --run runs/deblurring/seven100-diag-v1-wiener
uv run --frozen --extra detector ece253 process --config workspaces/deblurring/configs/richardson_lucy.yaml --frames $F --run-id seven100-diag-v1-rl
uv run --frozen --extra detector ece253 detect --run runs/deblurring/seven100-diag-v1-rl
uv run --frozen python workspaces/deblurring/experiments/seven100-diag-v1/pair_runs.py
```

Use fresh run IDs for a new attempt; existing run directories are never overwritten.
