# Final presentation

[Project overview](../../README.md) · [Final report](../final-report/final-project-report.pdf)
· [Experiment index](../../docs/experiment-index.md)

Open the [final presentation (PPTX)](ece253-project-final-present.pptx).
The editable deck and supporting slide assets are retained here. The local
Keynote copy is excluded from the repository to stay within its Git file-size
budget.

The presentation predates the report's external Roboflow/Rochester comparisons
and common-center analysis. Use the final report for the consolidated numerical
results and evaluation protocol. In particular, its main blur table retains all
35 new validation frames; the talk used a 32-frame subset after post-hoc exclusions.

## Slide evidence and generation

| Folder | Contents |
| --- | --- |
| [illumination-72-update](illumination-72-update/README.md) | Main illumination comparison and B090 recovery / T08 false-alarm examples |
| [combined-artifacts](combined-artifacts/README.md) | Two exploratory combined-artifact cases and saved overlays |
| [deblurring-v3](deblurring-v3/) | Expanded blur charts, examples, slide content and generators |
| [metric-scope-update](metric-scope-update/) | Objective/evaluation and discussion slide updates |
| [shared-slides](shared-slides/CHANGES.md) | Shared dataset slide and change notes |
| [illumination-update](illumination-update/README.md) | Earlier seven-image slide package, retained as development history |

These folders contain selected presentation assets, configuration/evidence
records and generation scripts. Native full-frame inference outputs remain
in their corresponding run packages; display crops are not detector inputs.
