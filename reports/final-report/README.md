# Final project report

The editable report is `final-report.tex`; the built deliverable is
[`../../output/pdf/final-project-report.pdf`](../../output/pdf/final-project-report.pdf).
The supplied ICASSP 2027 template files remain unchanged. `Template.tex` remains
the original example, so it can be consulted without losing the template.

The report follows the December 4, 2026 Handout 7 (minimum eight double-column
pages). It uses saved repository results at base commit `42e1311`, rather than
re-running models or changing the evaluation protocol. `requirements-audit.csv`
maps the report to the handout. `evidence-manifest.json` pins the table and figure
sources. Report tables are generated from experiment CSVs, not transcribed from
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
preprocessing, and never writes source images or annotations. A full report
regeneration currently needs local `runs/illumination/uformer-context-v1/`
images; those are not part of the GitHub clone. Existing generated figures keep
the ordinary PDF build independent of that local asset availability.

## Reproducing the underlying experiments

Code and configurations are in this repository. Raw/derived dataset payloads
and trained weights stay outside Git. Access to the private CourtRef Hugging
Face repositories is required; authenticate separately without recording tokens.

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
5. The later 72-image human review and its full derived outputs have not been
   published as a verified dataset release. Its compact result tables/configs
   and provenance are tracked, but independently reproducing every inference
   still requires those local review assets. This is an explicit availability
   gap, not a claim that the whole experiment reproduces from Git alone.

## Submission details requiring human confirmation

- The team contribution percentages affect grades. No split was supplied, so
  the contribution section explicitly awaits team confirmation rather than
  inferring percentages from commits or ownership. Replace it before submission.
- The proposal's public-dataset evaluation was not completed. The report
  discloses this shortfall against Handout 2 instead of inventing results.
- Ensure the course staff can access the private dataset and model repositories
  if independent experiment reproduction is expected. This draft does not
  publish data, change repository visibility, submit to Canvas, commit, or push.

The principal blur table retains all 35 new reviewed validation frames. The
presentation's 32-frame view is explained as a post-hoc exclusion, with both
denominators stated. Precision bounds on selected-reference cohorts are kept
separate from the seven exhaustively reviewed images.
