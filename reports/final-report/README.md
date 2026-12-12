# Final project report

The editable report is `final-report.tex`; the built deliverable is
[`final-project-report.pdf`](final-project-report.pdf), beside the LaTeX source.
The supplied ICASSP 2027 template files remain unchanged. `Template.tex` remains
the original example, so it can be consulted without losing the template.

The report follows the December 4, 2026 Handout 7 (minimum eight double-column
pages). It combines the original saved results at base commit `42e1311` with the
separately frozen December 11 external comparisons and common-metric rescore. Typesetting reads saved
outputs and does not rerun models. `requirements-audit.csv`
maps the report to the handout. `evidence-manifest.json` pins the table and figure
sources. Numerical result tables are generated from experiment CSVs, not transcribed from
rounded slide numbers.

## Build

With a local TeX installation:

```sh
make -C reports/final-report
```

Override `TEXBIN` if TeX binaries are elsewhere. The committed figure/table
artifacts are sufficient for the PDF build; no model or dataset download is
needed for typesetting. LaTeX intermediates go to ignored `tmp/pdfs/final-report/`.

To regenerate the evidence figures/tables, install the project's detector and
illumination extras, which provide NumPy, Pillow and Matplotlib, and restore the
saved local run inputs referenced in `prepare_report.py`. Then run:

```sh
uv run --frozen --extra detector --extra illumination python reports/final-report/prepare_report.py
make -C reports/final-report
```

This script reads saved outputs. It does not perform training, detection or
preprocessing, and never writes source images or annotations. A full figure
regeneration needs `runs/illumination/uformer-context-v1/` images. These are
included in the published reproduction supplement below. Both packages have
verified remote content identities and immutable revision receipts.
Existing generated figures keep the ordinary PDF build independent of that access.

## Reproducing the underlying experiments

Code and configurations are in this repository. Raw/derived dataset payloads
and trained weights stay outside Git. Both CourtRef Hugging Face repositories
are public and support downloads without signing in. Authorized writes require
authentication; never record tokens in code or documentation.

1. Follow `docs/huggingface/README.md` for the main dataset release,
   `a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7`. Apply tracked review decisions
   using `scripts/apply_seven100_review.py`; released AI drafts alone are not
   reviewed ground truth.
2. For eleven-v1, use the separate verified receipt at
   `data/manifests/eleven-v1-release.json`, revision
   `3857027f9eb8691ca0507b86fbd8ef5e1050725f`. Restore its source frames/drafts
   and apply `scripts/apply_eleven_review.py`. This report does not change the
   main storage pin or the existing session/split records.
3. `models/README.md` gives the fine-tuned detector download at model revision
   `d8f147cdfb9c66092e9b39032519a8e86351b74c` and the released Uformer preparation
   command. Respect the recorded upstream license and checksum manifests.
4. Use each experiment's recorded PLAN, configuration and runner. Existing run
   IDs are immutable; inference runners deliberately refuse overwrites. The
   original pretrained threshold (0.0582) and fine-tuned threshold (0.25) belong
   to separate experiments.
5. Restore both published supplements at the immutable revisions below.
   The ordinary PDF build works directly from the tracked figures and tables.

### Published supplements

`reproduction.py` prepares the 109 source images needed by the broader review,
earlier seven-image review and Uformer diagnostic; both human-review files;
frame/source metadata; and the four complete saved illumination run folders.
The 28 deferred broader-review images stay unreviewed. Existing seven100,
eleven-v1 and model releases retain their separate pins above. No external
dataset or third-party model weights are redistributed in this supplement.

The illumination supplement has 2,827 payload files (3.22 GB logical size).
Every payload byte size and SHA-256 is in its manifest. Both release receipts
record `published_and_remote_content_verified`:

| Package prefix in `CourtRef/ece-253` | Immutable revision | Payload files |
| --- | --- | ---: |
| `releases/final-report-v1/` | `56f0abc6452d1096083eba4b6a41df1910eb3b5b` | 2,827 |
| `releases/external-predictions-v1/` | `bf501cd859b17758a5ab0a7a2a95006959fbc8d0` | 30 |

```sh
uv run --frozen python reports/final-report/reproduction.py verify
# After the active HF login has read/write access to CourtRef/ece-253:
uv run --frozen python reports/final-report/reproduction.py upload
uv run --frozen python reports/final-report/reproduction.py verify --release external-predictions
uv run --frozen python reports/final-report/reproduction.py upload --release external-predictions
```

The recorded upload added only the selected release prefix to the dataset. It
does not change visibility, raw files, previous releases or the main storage pin.
It verifies every remote file's LFS SHA-256 or Git blob identity and byte size,
then writes an immutable revision into the corresponding release receipt.
Restore the published packages on another computer with:

```sh
uv run --frozen python reports/final-report/reproduction.py restore \
  --revision 56f0abc6452d1096083eba4b6a41df1910eb3b5b
uv run --frozen python reports/final-report/reproduction.py restore \
  --release external-predictions --revision bf501cd859b17758a5ab0a7a2a95006959fbc8d0
```

Ordinary restoration downloads the pinned manifest and missing payloads directly
into a temporary local download directory, checks every byte size/SHA-256 and
moves each file into place without duplicating the full package in the global
HF cache. Existing files with different bytes are preserved and cause an error.
For a bandwidth-saving verification in a clean checkout, `--verified-cache-stage`
may point to the corresponding prepared package. This mode first checks every
remote file's LFS SHA-256 or Git blob identity and size against that cache, then
restores checksum-matched local files (copy-on-write copies on macOS). It
downloads only the manifest and records that it was a cache-assisted restore,
not a full network redownload. `--restore-receipt` saves the verification scope
and file counts. Neither mode changes reviewed labels or experiment settings.

The completed check used a clean GitHub clone at `cf351c6` and the pinned
remote revisions above. All 2,857 payloads were verified: 2,839 restored from
local cache and 18 already identical tracked files. Only two manifests were
downloaded. With checksum-verified cached publisher inputs and the recorded
checkpoint, the clean checkout rebuilt both source manifests, rescored all
7,245 predictions (including exact parity for 6,000 earlier Rochester scores),
regenerated all figures and nine byte-identical numerical tables, and built
the PDF. `restore-verification.json` records counts, pins and limitations.
The check used the existing project environment; it did not rerun training,
preprocessing or detector inference.

To repeat that cache-assisted check, pass each package's local stage with
`--verified-cache-stage` and a destination receipt with `--restore-receipt` to
the pinned restore commands above. After obtaining publisher inputs and the
recorded checkpoint at their documented paths, rebuild the publisher manifests
with the external audit and Rochester `prepare` commands, then run:

```sh
uv run --frozen --extra detector --extra illumination python reports/final-report/external-evaluation/common-center-v1/run.py
uv run --frozen --extra detector --extra illumination python reports/final-report/external-evaluation/common-center-v1/verify.py
uv run --frozen --extra detector --extra illumination python reports/final-report/prepare_report.py
make -B -C reports/final-report
```

Use a clean checkout: the source preparation and rescore runners preserve
existing completed experiment folders and refuse overwrites.


Restoration verifies every file and preserves existing files with different
bytes. Do not infer reviewed labels from the original AI drafts. For inference
replay of the collected-data experiments, use the recorded base code `42e1311`
(or the saved run source snapshots) and each experiment's PLAN. Later external
comparisons and common-center rescoring have separate code/configuration
records; the historical base alone does not contain all later report runners.
Historical source-hash checks intentionally reject a changed implementation.
The dataset, report supplements and fine-tuned checkpoint are publicly readable
without signing in.
The historical upload command retains its private-destination guard; public
restoration does not require that upload command.

### Uformer implementation reference

The report's large-image comparisons use `inference_policy: upstream_large`
with the released Flare7K++ weights pinned by `models/flare7kpp-uformer.json`.
The adapter reads the first three channels of the six-channel prediction as
restored RGB and clamps them to [0, 1]. It applies no additional gamma correction
to that restored output and does not use the legacy Flare7K light-source blend.

The native default uses 512-pixel tiles, 64-pixel overlap and normalized
overlap-add at the original raster. The upstream-large reference instead:

1. Uses the authors' PIL resize path to set the short side to 512 pixels.
2. Restores overlapping 512-pixel segments at stride 256, with the recorded
   sequential overlap blending.
3. Floors the restored RGB values to uint8, takes the absolute difference from
   the resized input, and resizes that residual bicubically to native size.
4. Takes the absolute difference between the native input and that residual.

These two absolute differences reproduce the pinned authors' implementation;
they are not replaced with signed residual subtraction. The canonical code is
`workspaces/illumination/uformer_backend.py` and `uformer_context.py`, based on
upstream revision `d1fb66ecb3c75fb3f4bfa715c49ef9265892d56f`. The protected arm
then applies the same input-derived mask and blend as MSR. The earlier
`uformer-context-v1` verification records pixel agreement with the upstream
reference on its two audited cases; it is not a representative accuracy test.

## External comparison and submission status

The user requested equal contributions: one third (33 1/3%) per member. The
report now records that split, retaining the existing task descriptions.

The [external comparison](external-evaluation/README.md) is complete: all 83
published test images from the originally proposed CC BY 4.0 Roboflow Pickleball
Detector v6 were audited and scored with 15 existing fixed inputs and one
fine-tuned detector. All 1,245 processing outputs and all reported metrics were
verified. No method exceeds original IoU-based recall of 15/83 (18.1%). This closes the
existing-dataset comparison gap, while retaining its processed-image and
correlated-frame limitations. The dataset source, immutable ZIP checksum,
protocol, runner, compact audit, metrics and verification are in that directory.
The source export currently requires Roboflow login. Both reproduction
supplements are publicly readable with verified content identities.

The report additionally includes the [Rochester sample](external-evaluation/rochester/README.md):
400 native 1080p frames, 359 publisher-visible targets and 41 publisher-absent
frames. The [common-center analysis](external-evaluation/common-center-v1/README.md)
rescores both datasets under one confidence-only primary-prediction rule and a
0.75%-of-diagonal tolerance. Roboflow's original center recall is 17/83 (20.5%),
distinct from its preserved IoU recall of 18.1%; Rochester's is 39/359 (10.9%).
Robust decorrelation reaches 18/83 and 50/359, retaining all original center hits,
but its conditional median center error increases. The new table reports
normalized median error and prediction coverage together with recall; CSVs also
retain mean/pixel errors and point precision. All 7,245 saved frame predictions
are rescored without inference, with exact parity against the earlier 6,000
Rochester scores. External cohorts remain separate and source-correlated.
The illumination supplement and external predictions use separate packages.
The latter contains 30 derived prediction JSON files (5,461,516 bytes), recorded
in `external-evaluation/prediction-release.json`. Publisher images, videos,
reference annotations and weights are excluded. Obtain source datasets from
their publishers. The immutable release pins above remain valid independently
of later GitHub or Hugging Face main-branch changes.

The RL equation now matches the implementation's denominator clamp
`max(prediction, epsilon)`. The earlier submitted PDF is preserved separately;
this revision has not been submitted to Canvas.

The principal blur table retains all 35 new reviewed validation frames. The
presentation's 32-frame view is explained as a post-hoc exclusion, with both
denominators stated. Precision bounds on selected-reference cohorts are kept
separate from the seven exhaustively reviewed images.
