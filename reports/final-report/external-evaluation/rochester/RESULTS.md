# Rochester sampled comparison results

The highest observed location recall is 23.4% (84/359), achieved by decorrelation_standard (decorrelation_standard: 21.1% point precision and 41/41 absent frames flagged). Original images locate 39/359 (10.9%), with 90.7% point precision and 0/41 absent frames flagged. This is a descriptive difference within one source match, not a claim of statistical superiority.

By the separately reported point F1 metric, decorrelation_robust has the highest observed value (0.242, versus 0.194 for original images), with 13.9% recall and 90.9% point precision. All configurations are reported below; this comparison does not select parameters or fit a method to these frames.

All 15 fixed input configurations completed on 400 native 1080p frames (one per second): 359 publisher-visible targets and 41 publisher-absent frames. The same fine-tuned YOLO11n checkpoint and detector settings were used for every method. No parameters were tuned.

The primary prediction is the highest-confidence retained ball box center. A hit lies within 16.52 pixels of the published center. Recall counts every visible reference, including wrong locations and abstentions. Precision below is single-point precision for the in-play-ball task, not exhaustive multi-object box precision. Wrong locations count as both FP and FN.

| Input method | Hits | Location recall | Point precision | Point F1 | Wrong location | Absent-frame alarms | Recovered / lost vs original |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| original | 39 | 10.9% | 90.7% | 0.194 | 4 | 0 | 0 / 0 |
| msr | 6 | 1.7% | 2.8% | 0.021 | 191 | 18 | 0 / 33 |
| msr_adapted | 20 | 5.6% | 35.7% | 0.096 | 32 | 4 | 1 / 20 |
| uformer_large | 37 | 10.3% | 90.2% | 0.185 | 4 | 0 | 0 / 2 |
| uformer_large_adapted | 38 | 10.6% | 90.5% | 0.190 | 4 | 0 | 0 / 1 |
| resize_only | 38 | 10.6% | 90.5% | 0.190 | 4 | 0 | 4 / 5 |
| wiener_standard | 11 | 3.1% | 91.7% | 0.059 | 1 | 0 | 1 / 29 |
| wiener_roi | 34 | 9.5% | 89.5% | 0.171 | 4 | 0 | 2 / 7 |
| rl_standard | 22 | 6.1% | 91.7% | 0.115 | 2 | 0 | 2 / 19 |
| rl_roi | 33 | 9.2% | 89.2% | 0.167 | 4 | 0 | 0 / 6 |
| clahe_standard | 37 | 10.3% | 92.5% | 0.185 | 3 | 0 | 6 / 8 |
| clahe_Lb | 31 | 8.6% | 91.2% | 0.158 | 3 | 0 | 2 / 10 |
| decorrelation_standard | 84 | 23.4% | 21.1% | 0.222 | 274 | 41 | 47 / 2 |
| decorrelation_robust | 50 | 13.9% | 90.9% | 0.242 | 5 | 0 | 11 / 0 |
| clahe_decorrelation | 45 | 12.5% | 90.0% | 0.220 | 5 | 0 | 11 / 5 |

One visually checked example, **ROC_f00960**, is recovered by protected MSR at 45.9% confidence with 2.66-pixel center error. The original run has no saved prediction even at the .05 confidence floor. Across the full cohort, this method recovers 1 target and loses 20; the example does not establish an overall benefit. [Original frame](../../../../data/external/rochester-tracknet-v1/sample-1fps-v1/ROC_f00960.png) and [processed frame](../../../../runs/external/rochester-1fps-finetuned-v1/msr_adapted/01/ROC_f00960.png) are retained locally; [inspection notes](inspection-notes.json) record the visual check.

The full [summary](summary.csv) also reports any-box target recall, extra detections, frame correctness, F1, and fixed half/double-radius sensitivities. All per-frame predictions and scores are saved under `runs/external/rochester-1fps-finetuned-v1/`.

This is a deterministic sample from one correlated daylight match, using publisher annotations with spot checks. It does not establish nighttime glare performance or session-independent statistical superiority. These center-based results remain separate from our box-IoU/AP results. The existing report PDF and earlier external cohort are unchanged.
