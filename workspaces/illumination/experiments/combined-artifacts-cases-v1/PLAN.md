# Combined-artifact cases — December 6, 2026

Handout 6 requests a comparison when all artifacts occur in the input image,
not necessarily a chain of all preprocessors. Before running additional methods,
select every accepted target-box image whose original-only review packet had
all three proposed flags true: B053 (IMG_7807_f000096) and B100
(IMG_7814_f000198). The two cases show court-light glare, an elongated/faint ball
and low ball/background contrast. Those artifact assignments are AI visual
assessments from the frozen original-only packet, not human-confirmed tags or
evidence that glare caused the failure. Both targets have human-confirmed boxes.

Use both cases without replacing failures. This is a two-case development
illustration, one recording visit, not a general combined-artifact benchmark.
Some source visits/frames were available in team method development. Do not
claim an independent test or a statistically established winner.

Reuse original, MSR, protected MSR, large-policy Uformer, protected large-policy
Uformer and resize-only outputs from the completed 72-image experiment. Add the
existing selected Wiener and Richardson–Lucy ROI settings from train-sweep-v3,
and the existing CLAHE(L,b), decorrelation and CLAHE/decorrelation settings from
finetune-a-v1. Read other teammates' implementations without altering them.
The ROI variants retain their existing input-only pretrained proposal mechanism.
All final detections use the same pinned fine-tuned YOLO11n as the 72-image run,
size 1280, floor 0.05, NMS 0.7, operating confidence 0.25 and matching IoU 0.5.
No new parameter search or labels/crops in processing or detection.

Report matched approved targets / 2, reference recall, S_ref and precision lower
bound using the same evaluator as the 72-image comparison. Compare every tested
arm, including originals and the resize control. Describe a method as best only
under an explicit metric and on these cases; report ties and recall/score
tradeoffs rather than a universal ranking. Preserve full images and failures,
and show the original input and actual prediction overlays on the slide.
