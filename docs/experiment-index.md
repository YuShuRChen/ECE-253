# Experiment and evidence index

[Project overview](../README.md) · [Final report](../reports/final-report/final-project-report.pdf)
· [Reproduction guide](../reports/final-report/README.md)

The project is complete. Start with the final report for the consolidated
methods, results and limitations. Experiments below retain their original
plans, configurations and provenance; an earlier result is not automatically
an independent test or the final model choice.

## Suggested review path

1. Read the report abstract, evaluation protocol, results and discussion.
2. Inspect a method in `workspaces/<artifact>/methods.py` and follow its call
   through the [shared pipeline](../src/ece253/pipeline.py) and
   [detector](../src/ece253/detector.py).
3. Use the final-evidence links below to inspect the relevant PLAN, summary,
   configuration and record. Where available, `record.json` and `verification.json`
   pin the data, code, checkpoint and output identities.
4. Follow the reproduction guide if native inputs or complete saved runs are
   needed. Local run viewers require the corresponding restored payloads.

## Evidence used in the final report

| Area | Start here | Scope and reading notes |
| --- | --- | --- |
| Illumination: main comparison | [reviewed-72-finetuned-v1](../workspaces/illumination/experiments/reviewed-72-finetuned-v1/README.md) | Six fixed arms; 72 images, 78 confirmed targets. Crop review supports reference recall and precision lower bounds. |
| Illumination: verified false alarms | [reviewed-seven-finetuned-v1](../workspaces/illumination/experiments/reviewed-seven-finetuned-v1/README.md) | Separate seven-image exhaustive review. Do not pool its precision with the 72-image cohort. |
| Illumination: T08 presentation example | [reviewed-seven-pretrained-v1](../workspaces/illumination/experiments/reviewed-seven-pretrained-v1/README.md) | MSR removes five verified ground-object false alarms with pretrained YOLO; the fine-tuned model already removes them. |
| Uformer inference policy | [uformer-context-v1](../workspaces/illumination/experiments/uformer-context-v1/README.md) | Native tiles, upstream-large inference and resize control. Visual diagnostic; no isolated accuracy gain is established. |
| Deblurring: expanded comparison | [train-sweep-v3](../workspaces/deblurring/experiments/train-sweep-v3/README.md) | 246 training frames. The final report uses all 35 new validation frames; the presentation's 32-frame subset followed three post-hoc exclusions. |
| Contrast: channel/blend adaptation | [contrast-adapt-v1](../workspaces/contrast/experiments/contrast-adapt-v1/README.md) | Development sweep on the original 90 training frames. |
| Contrast: composition | [contrast-combo-v1](../workspaces/contrast/experiments/contrast-combo-v1/README.md) | Adapted CLAHE followed by restrained decorrelation. |
| Contrast: robust standalone | [contrast-robust-v6](../workspaces/contrast/experiments/contrast-robust-v6/README.md) | Gain floor/cap, clipped-pixel exclusion and blending; selected on training. |
| Shared fine-tuned YOLO | [finetune-a-v1](../workspaces/contrast/experiments/finetune-a-v1/README.md) | Original-image training, checkpoint identity and detector configuration. |
| Combined artifacts | [combined-artifacts-cases-v1](../workspaces/illumination/experiments/combined-artifacts-cases-v1/README.md) | Eleven fixed settings on two reviewed targets. Artifact co-occurrence is AI-proposed; this is exploratory evidence. |
| External box-IoU/AP comparison | [Roboflow comparison](../reports/final-report/external-evaluation/README.md) | Full 83-image public test split, fifteen fixed inputs and one fine-tuned detector. |
| External native-resolution cohort | [Rochester audit and setup](../reports/final-report/external-evaluation/rochester/README.md), [results](../reports/final-report/external-evaluation/rochester/RESULTS.md) | 400 fixed 1080p frames: 359 publisher-visible targets and 41 publisher-absent frames. |
| Equivalent external metrics | [common-center-v1](../reports/final-report/external-evaluation/common-center-v1/README.md) | Same center-location recall rule on both external cohorts; conditional median error and coverage; 7,245 saved scores. |

The [report evidence manifest](../reports/final-report/evidence-manifest.json)
records exact table/figure source hashes. The
[restore receipt](../reports/final-report/restore-verification.json) documents
remote content verification, cache-assisted restoration, saved-output regeneration
and rescoring. It does not attest a new environment install or inference replay.

## Earlier experiments and preparation

These records explain development choices and are preserved at their original
paths. Read their dates and detector/data settings before comparing numbers.
“Earlier” indicates chronology, not invalidation of the saved observation.

| Workspace | Earlier records | Role |
| --- | --- | --- |
| Shared evaluation | [default settings](../results/seven100-v1-review1/README.md), [best settings](../results/best-settings-v1/README.md) | Initial pretrained-detector comparisons and selection protocol. |
| Illumination | [seven100 evaluation](../workspaces/illumination/experiments/seven100-eval-v1/README.md), [MSR sweep](../workspaces/illumination/experiments/train-sweep-v1/) | Classical baseline and training-selected MSR parameters. |
| Illumination | [pretrained validation](../workspaces/illumination/experiments/pretrained-validation-v1/README.md), [fine-tuned validation](../workspaces/illumination/experiments/finetuned-validation-v1/README.md), [glare/control pair](../workspaces/illumination/experiments/glare-pair-v1/README.md) | Early integration and selected-image checks. |
| Illumination | [review targets](../workspaces/illumination/experiments/illumination-targets-v1/README.md), [review browser](../workspaces/illumination/experiments/illumination-review-v1/README.md), [seventeen-image check](../workspaces/illumination/experiments/reviewed-seventeen-finetuned-v1/README.md) | Smaller reviews preceding the larger comparison. |
| Illumination | [all-frame baseline](../workspaces/illumination/experiments/allframes-pretrained-v1/README.md), [artifact candidates](../workspaces/illumination/experiments/artifact-candidates-v1/README.md), [broader review](../workspaces/illumination/experiments/broader100-review-v1/README.md) | Prediction inspection, candidate preparation and human review. The 28 unresolved broader-review images remain unreviewed. |
| Deblurring | [unlabeled diagnostic](../workspaces/deblurring/experiments/seven100-diag-v1/README.md), [reviewed baseline](../workspaces/deblurring/experiments/seven100-eval-v1/README.md) | Initial method checks; unlabeled predictions are not accuracy results. |
| Deblurring | [first sweep](../workspaces/deblurring/experiments/train-sweep-v1/PLAN.md), [second sweep](../workspaces/deblurring/experiments/train-sweep-v2/README.md) | PSF selection, blending, ROI and fusion before the expanded dataset. |
| Contrast | [reviewed baseline](../workspaces/contrast/experiments/seven100-eval-v1/README.md), [CLAHE sweep](../workspaces/contrast/experiments/train-sweep-v1/) | Original lightness-only enhancement. |
| Contrast | [decorrelation v2](../workspaces/contrast/experiments/contrast-decorr-v2/), [v3](../workspaces/contrast/experiments/contrast-decorr-v3/README.md), [luma v4](../workspaces/contrast/experiments/contrast-luma-v4/README.md), [no-compression v5](../workspaces/contrast/experiments/contrast-nocompress-v5/) | Earlier color-transform experiments leading to the final robust configuration. |
| Presentation support | [contrast slide assets](../workspaces/contrast/experiments/slide-update/), [final slide sources](../reports/final-presentation/README.md) | Presentation generation and selected visual examples. |
| External detector diagnostic | [original-detector plan](../reports/final-report/external-evaluation/detector-diagnostic-v1/PLAN.md) | Separate detector diagnostic; do not mix it with the fifteen-arm fine-tuned comparison. |

## Deliverables and historical notes

- [Final report and reproduction instructions](../reports/final-report/README.md):
  consolidated results, including the later external comparisons.
- [Final presentation](../reports/final-presentation/README.md): the earlier talk
  and its assets; some cohorts and metrics differ from the report.
- [Project-update script](../reports/project-update/script.md) and
  [proposal](../reports/proposal/project-proposal.pdf): earlier project stages.
- [Lab book](labbook/LABBOOK.md) and [dated plans](plans/): historical research
  notes that may describe methods as pending at the time of writing.
