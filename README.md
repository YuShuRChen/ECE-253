# Image Processing for Robust Pickleball Detection

Can image preprocessing help a detector locate a small, fast-moving pickleball?
We compare original and processed smartphone frames under glare, motion blur,
and low ball–background contrast, keeping YOLO weights and inference settings
fixed within each experiment.

Completed ECE 253 team project at the University of California, San Diego, by
**Yu-Shu Chen, Chi-Han Chiu, and Yuan Lin Huang**.

**Start here:** [Final report (PDF)](reports/final-report/final-project-report.pdf)
· [Experiment index](docs/experiment-index.md)
· [Final presentation](reports/final-presentation/README.md)
· [Reproduction guide](reports/final-report/README.md)

![Glare, motion blur, and low contrast in the team's smartphone footage](reports/final-report/figures/artifacts.png)

*Motivating examples from our recordings. These crops illustrate the artifacts;
they are not a controlled degradation benchmark.*

## What we built

- Six preprocessing methods and restrained adaptations, executed through a
  shared full-frame RGB pipeline.
- COCO-pretrained and fine-tuned YOLO11n comparisons, with frozen detector
  settings within each experiment.
- Session-linked recordings, human-reviewed targets, input/output checksums,
  configuration records, and saved-output inspection tools.
- Comparisons on our collected footage and two external datasets, including
  a common center-location metric and localization error.

| Artifact / owner | Methods | Adaptations |
| --- | --- | --- |
| [Illumination — Yu-Shu Chen](workspaces/illumination/README.md) | Multiscale Retinex (MSR), pretrained Flare7K++ Uformer | Input-derived highlight protection and blending; inference-policy audit |
| [Motion blur — Chi-Han Chiu](workspaces/deblurring/README.md) | Wiener and Richardson–Lucy deconvolution | Restrained blending, input-derived regions of interest, detection fusion |
| [Color contrast — Yuan Lin Huang](workspaces/contrast/README.md) | CLAHE, color decorrelation | Lab channel selection, regularized/capped gains, robust statistics and blending |

## Main findings

Preprocessing helps individual cases, but a cleaner image does not consistently
produce better detections. The report includes unsuccessful settings and
explains the trade-offs.

| Comparison | Result | Interpretation |
| --- | --- | --- |
| Illumination, 72 images / 78 confirmed targets, fine-tuned YOLO | Original recall **59.0%**; Uformer **57.7%**; protected MSR **47.4%** versus standard MSR **41.0%** | Protection reduces MSR's damage; no illumination arm beats original recall. |
| Seven separate, exhaustively reviewed images, fine-tuned YOLO | Uformer reduces verified false-positive boxes **6 → 4**, with **3/7** targets found in both arms | A small selected example of a precision/recall trade-off. |
| Expanded blur comparison, pretrained YOLO | No selected deblurring setting beats original training selection score on **246** frames | The locked selection rule favors keeping original input; fusion recovers some validation targets while adding predictions. |
| External center-location recall, fine-tuned YOLO | Robust decorrelation: **20.5% → 21.7%** on 83 Roboflow targets; **10.9% → 13.9%** on 359 Rochester targets | Greater target coverage accompanies higher conditional median center error. |

The external center metric uses the same **0.75% of image diagonal** tolerance
and confidence 0.25 on both cohorts. Roboflow's separate IoU-based original
recall is **18.1%**, and no tested preprocessing exceeds it. These metrics answer
different questions; the report retains both.

Most in-house cohorts review selected targets rather than every visible ball,
so their precision is a lower bound. Frames are correlated, the combined-artifact
check has only two cases, and these results do not establish deployment or 3D
triangulation performance. See the [final report](reports/final-report/final-project-report.pdf)
for the full protocols and limitations.

## Review the code

| Entry point | What to inspect |
| --- | --- |
| [Shared processing](src/ece253/processing.py) and [pipeline](src/ece253/pipeline.py) | Same-shape RGB uint8 contract, method dispatch, immutable run IDs and source snapshots |
| [Detector](src/ece253/detector.py) and [evaluation](src/ece253/evaluation.py) | Recorded checkpoints/settings and shared box-matching metrics |
| [Illumination implementation](workspaces/illumination/methods.py) | MSR/Uformer entry points; mask, model backend and tiling are separate modules |
| [Deblurring implementation](workspaces/deblurring/methods.py) | PSF-based restoration and region-limited blending |
| [Contrast implementation](workspaces/contrast/methods.py) | CLAHE and regularized decorrelation |
| [Shared tests](tests/) and workspace `tests/` directories | Image contracts, geometry, integrity and method behavior |
| [Experiment index](docs/experiment-index.md) | Final evidence, development history, protocols and saved-result records |

## Reproduce or inspect

The report, tables, figures, source code and experiment records can be reviewed
on GitHub without downloading data or models. With a local TeX installation,
rebuild the PDF directly from the tracked artifacts:

```sh
make -C reports/final-report
```

For Python work, use Python 3.12 and [uv](https://docs.astral.sh/uv/).
`uv.lock` records the resolved environment:

```sh
make bootstrap
make workspace-check
make test
make check
```

Uformer and full report-asset generation additionally use the illumination extra:

```sh
uv sync --frozen --extra detector --extra illumination
```

The [reproduction guide](reports/final-report/README.md) documents pinned releases,
restoration, saved-output regeneration and inference replay prerequisites.
A clean GitHub checkout restored **2,857 supplement payloads** using local cache
files verified against remote identities, reproduced **7,245 external frame scores**,
regenerated nine identical numerical tables and rebuilt the PDF. This was a
cache-assisted check using the existing environment, not a fresh model-inference run.

### Data and models

We collected **25 recordings across four visits**. The original 22-video archive,
later validation clips, selected frame batches and report supplements have
separate provenance records. Do not pool overlapping reviewed cohorts.

Bulk payloads remain outside Git in the public Hugging Face
[dataset](https://huggingface.co/datasets/CourtRef/ece-253) and
[model repository](https://huggingface.co/CourtRef/ece-253-models). Both support
downloads without signing in.
See the [data guide](data/README.md), [storage instructions](docs/huggingface/README.md),
[model guide](models/README.md), and [published report releases](reports/final-report/README.md#published-supplements).
External source data come from their publishers. Downloading the repository
alone does not restore recordings, annotations or weights.

## Repository map

| Directory | Contents |
| --- | --- |
| `src/ece253/` | Shared data, frame, processing, detector and evaluation code |
| `workspaces/` | Three method implementations, configurations, tests and frozen experiments |
| `reports/` | Final report, final presentation, earlier update and proposal |
| `configs/`, `data/manifests/`, `models/` | Shared settings, provenance and model metadata |
| `tests/`, `scripts/`, `analysis/` | Shared tests, preparation/inspection tools and earlier analyses |
| `docs/` | Experiment index, annotation/storage guidance and historical lab notes |

Local `data/` payloads, downloaded weights, `runs/` and `tmp/` are ignored by Git.
The [team guide](docs/team-workspaces.md) retains the original setup workflow.
Earlier experiment notes and plans record what was known at the time; the final
report is the consolidated account of the completed study.

Third-party code and models retain their recorded licenses and attribution.
No project-wide or dataset license has been assigned.
