# Uformer inference-scale audit — 2026-12-06

The upstream-large inference policy produces a much larger visible reduction
in the selected broad spectral flare than our native-tile policy. Neither the
upstream-large output nor its existing highlight-blended version has a saved
prediction in the G1 flare region at the 0.05 floor. The control ball stays
detected. These are two selected development examples with unreviewed regions;
the audit does not establish accuracy improvement on a representative set.

| Inference arm | G1 flare-region confidence | E3 ball-region confidence | E3 boxes ≥ 0.25 |
|---|---:|---:|---:|
| Original | 0.4523 | 0.7660 | 1 |
| Existing native tiles | 0.2450 | 0.7634 | 1 |
| Resize only, no network | 0.3132 | 0.7517 | 1 |
| Upstream-large reference | No box ≥ 0.05 | 0.7490 | 1 |
| Upstream-large + existing blend | No box ≥ 0.05 | 0.7573 | 1 |

The operating threshold is 0.25. Confidence is the highest saved prediction
overlapping the fixed proposed inspection region, not a reviewed object match.
The broader flare remains partly visible in the blended output. The control
ball's confidence changes slightly; reliable ball preservation needs more
reviewed examples and localization analysis.

## What the audit found

Weight identity, architecture loading and the first-three-channel interpretation
match the pinned Flare7K++ release. Gamma 2.2 is used in the upstream optional
reconstruction diagnostic, not applied to the restored first three channels.
The --flare7kpp path does not use the legacy light-source blend.

The material departure is the large-image inference policy. The
[pinned authors' script](https://github.com/ykdai/Flare7K/blob/d1fb66ecb3c75fb3f4bfa715c49ef9265892d56f/test_large.py)
first shrinks the short side to 512 pixels. For these 4K frames, the network sees
a 910 × 512 image through overlapping 512-pixel segments at stride 256. Its
first-three-channel output is floored to RGB uint8. The script computes an
absolute difference against the resized input, resizes that residual bicubically
and takes an absolute difference against the original full-resolution input.
These two absolute differences are preserved literally in the reference arm;
they are not silently changed to signed subtraction.

Our existing native path processes 512-pixel tiles on the 3840 × 2160 raster
with overlap 64 and normalized overlap-add. It preserves native scale but gives
each model call less of the broad flare. The new reference arm changes scale,
stitching and reconstruction together, so this experiment cannot attribute the
improvement solely to spatial context. Resize-only leaves the G1 distraction
above threshold, which also shows that the reference result is not reproduced
by this simple smoothing control.

Mean full-image absolute encoded-RGB change in G1 is 0.243/255 for native tiles,
1.394 for resize-only, 14.156 for the reference path and 7.067 for its blended
version. The corresponding change inside the proposed G1 region rises from
2.011 for native tiles to 63.880 for the reference. Pixel change measures
modification, not restoration quality; the saved images provide the visual
evidence for flare reduction.

## Implementation and verification

The explicit `inference_policy: upstream_large` variant shares the canonical
checkpoint loader and tile predictor in `uformer_backend.py`. Its image
scale/stitching/reconstruction functions live in `uformer_context.py` and are
called through the normal workspace method/shared processing pipeline. Existing
default configs and their native output behavior remain unchanged. The audit
configs are saved under this experiment's `configs/` directory.

The original local upstream scripts match their recorded SHA-256 values at
revision `d1fb66ecb3c75fb3f4bfa715c49ef9265892d56f`. They are copied into the run
for inspection. Tests execute the original ImageProcessor class with a synthetic
tile-position-dependent model across square, landscape, portrait and irregular
final-overlap cases. NumPy float32 blending agrees with its Torch computation
within the declared floating tolerance.

With the actual learned model, both native-resolution reference outputs match
the original upstream-class/literal-PIL oracle **pixel for pixel**. Both default
native outputs are pixel-identical to the previous glare-pair run, and original
YOLO predictions reproduce it exactly. Input/output/model/source/native-geometry
checks pass for all ten outputs. The reference adaptation matches the declared
blend exactly and preserves the protected cores exactly.

Uformer ran on MPS. Detector weights, class 0, image size 1280, floor 0.05,
NMS IoU 0.7, max 100, CPU and operating threshold 0.25 are unchanged. Historical
runs retain their original source snapshots; this audit records a new source
identity and does not overwrite them.

## Inspect and reproduce

Open `runs/illumination/uformer-context-v1/index.html`. It contains all five
image versions, raw/overlaid/difference crops, native outputs, low-resolution
restored/residual intermediates, and the oracle/regression records. Full native
frames entered processing and detection; no target crop or label guided either.

See [the frozen plan](PLAN.md), [summary](summary.csv), [run record](record.json)
and [verification](verification.json). `run.py` refuses to overwrite a run.
`report.py` reads and verifies saved artifacts without running models:

```sh
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/uformer-context-v1/report.py
```

This audit supports broader examination of the upstream inference variant. It
does not promote a new default, tune blend parameters, change session splits or
compute AP/recall/precision/S from unreviewed regions. The next dataset step is
the separate 16-frame human-review batch, selected from original images.
