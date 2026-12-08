# Combined-artifact case comparison

Completed December 6, 2026 for the combined-artifact presentation requirement.
The frozen original-only review packet proposes all three artifact flags for
exactly two accepted target-box images: B053 (IMG_7807_f000096) and B100
(IMG_7814_f000198). Both show court-light glare, a faint/elongated ball and low
target contrast. The human approved target boxes; the artifact tags remain AI
visual assessments. Both cases are in session-004. No independent test claim.

All 11 inputs use the same final fine-tuned YOLO11n, size 1280, confidence 0.25
and matching IoU 0.5. Six inputs reuse verified outputs from the 72-image run.
Five new fixed settings reuse teammates' existing selected configurations for
Wiener ROI, RL ROI, CLAHE(L,b), decorrelation and CLAHE/decorrelation. Canonical
methods process the full native image. No teammate implementation, parameter,
model, label or source split was changed. The existing ROI variants retain
their input-only COCO-pretrained proposal stage; the final detector is common.

Original input has the highest recorded S_ref (0.4036), followed by resize-only
(0.4000). Ten inputs match B053 and miss B100 (1/2); standard MSR misses both.
No tested preprocessing recovers B100. This supports keeping the original on
these cases by the stated score, rather than a universal claim about combined
artifacts. Some visits/frames were available during method development.

`summary.csv` retains all arms, reference recall, S_ref and precision lower
bounds. `per-reference.csv` shows every target match. Precision bounds do not
establish verified false-positive counts because full-frame coverage is
unconfirmed. `record.json` and `verification.json` pin code, models, source
images, outputs, configs and labels. See `PLAN.md` for the original-only selection
and interpretation boundary. Bulk outputs live under
`runs/illumination/combined-artifacts-cases-v1/`; reused images remain in their
original immutable runs. `run.py` refuses to overwrite an existing run.
