# Deck: ece253-project-update
- audience: ECE 253 instructor and classmates; 8-minute project update by the CourtRef team (three presenters)
- purpose: Show where the preprocessing-before-detection study is heading, the shared data and scoring setup, and each method's first scores against human-reviewed labels.
- updated: 2026-11-17

## 1. Pickleball detection breaks under glare, motion blur and look-alike backgrounds.
- purpose: Problem — the three failure modes in our own footage (~35 s).
- evidence: three proposal example crops with a callout per failure, plus one card per failure mode
- source: reports/project-update/figures/failure-modes.png
- status: filled
- takeaway: A small, fast ball fails in three distinct ways; even on the original frames, the off-the-shelf detector finds only {{o}} of {{n}} training balls.
- presenter: unassigned
- title: Motivation: Three Failure Modes
- section: Problem and setup
- short: Three failure modes

## 2. Each teammate owns one failure mode and two methods, against one frozen detector.
- purpose: Design and division of work — paired comparison and which methods run today (~45 s).
- evidence: paired-pipeline sketch and an owner/method/status table derived from the workspace configs
- source: reports/project-update/data/method-status.csv
- status: filled
- takeaway: Three owners, two methods each: MSR, Wiener, RL and CLAHE run end to end, and Uformer and decorrelation are in progress.
- presenter: unassigned
- title: Study Design and Team
- section: Problem and setup
- short: Study design and team

## 3. Scores use human-reviewed labels, a session split and a threshold frozen on training.
- purpose: Shared data and scoring rules every later number depends on (~50 s).
- evidence: data-release sketch, split table from the frame manifest, review record, frozen scoring rules
- source: data/manifests/seven100-v1-review1.json
- status: filled
- takeaway: Training and validation come from different sessions; every arm is scored with the same matching rule and threshold, chosen on identity training frames only.
- presenter: unassigned
- title: Data, Labels and Scoring Protocol
- section: Problem and setup
- short: Data, labels and scoring

## 4. MSR's best config lifts score S but stays below the original frame.
- purpose: Illumination — both methods (MSR, Uformer) and identity vs MSR scores (~60 s).
- evidence: comparison strips (original | default | best ★ | extreme) for MSR, Uformer reserved; default-vs-best table and S / confidence / IoU charts
- source: reports/project-update/data/kpi.csv
- status: filled
- takeaway: MSR's best config (larger scales, wider percentiles) lifts S from {{sd}} to {{sb}} and confidence from {{cd}} to {{cb}} at similar IoU ({{ub}}), but stays below the original frame's S ({{so}}). Uformer is in progress.
- presenter: Yu-Shu Chen
- title: Illumination: MSR and Uformer
- section: Illumination
- short: MSR and Uformer

## 5. Tuning the blur kernel lifts S to the original frame's level or above.
- purpose: Deblurring — both methods and identity vs Wiener vs RL scores (~60 s).
- evidence: comparison strips (original | default | best ★ | extreme) for Wiener and RL; default-vs-best table and S / confidence / IoU charts
- source: reports/project-update/data/kpi.csv
- status: filled
- takeaway: Tuning the blur kernel lifts S to the original frame's level ({{so}}) or above: Wiener {{wsd}} → {{wsb}}, though with {{wx}} extra boxes, and RL {{rsd}} → {{rsb}}, with IoU at {{ru}}–{{wu}}.
- presenter: Chi-Han Chiu
- title: Deblurring: Wiener and Richardson–Lucy
- section: Deblurring
- short: Wiener and Richardson–Lucy

## 6. CLAHE's best config matches the original frame's S with as few extra boxes.
- purpose: Contrast — both methods (CLAHE, decorrelation) and identity vs CLAHE scores (~60 s).
- evidence: comparison strips (original | default | best ★ | extreme) for CLAHE, decorrelation reserved; default-vs-best table and S / confidence / IoU charts
- source: reports/project-update/data/kpi.csv
- status: filled
- takeaway: CLAHE's best config (clip 1, tiles 16×16) lifts S from {{sd}} to {{sb}}, level with the original frame ({{so}}), at nearly the same confidence ({{cb}} vs {{co}}) and IoU ({{ub}} vs {{uo}}). Decorrelation is in progress.
- presenter: Yuan Lin Huang
- title: Contrast: CLAHE and Decorrelation
- section: Contrast
- short: CLAHE and decorrelation

## 7. Tuning recovers lost detections, but the detector appears to set the ceiling.
- purpose: Cross-method synthesis — where the best configs gain, and what limits them (~55 s).
- evidence: S decomposition chart (detection rate × quality per detected ball, default → best per method), best-config table with validation outcome, two insight cards
- source: reports/project-update/data/s-decomposition.csv
- status: filled
- takeaway: Best configs recover detections that preprocessing lost ({{dr}} of 90 vs the original's {{do}}) while quality per detected ball stays at {{qr}}; only CLAHE also holds up on validation.
- presenter: unassigned
- title: Cross-Method Comparison
- section: Comparison and outlook
- short: Cross-method comparison

## 8. Preprocessing alone does not reliably beat the original frames; next we adapt detector and data.
- purpose: What we learned with all methods in place, and the next steps (~55 s).
- evidence: 'What we learned' and 'Next steps' cards
- source: results/best-settings-v1/README.md
- status: filled
- takeaway: With the four implemented methods tuned, preprocessing alone does not reliably beat the original frames; next we finish the two in-progress methods, fine-tune YOLO and grow a more carefully labelled dataset.
- presenter: unassigned
- title: Limitations and Next Steps
- section: Comparison and outlook
- short: Lessons and next steps

## 9. Backup: best configs were scored once on validation, after selection on training frames.
- purpose: Backup for questions — threshold, run record and the counts behind every rate (0 s).
- evidence: run record and per-method counts table
- source: results/best-settings-v1/summary.csv
- status: filled
- takeaway: Best configs were chosen on training frames and run once on validation: CLAHE shows no clear difference from the original, while MSR, RL and Wiener score lower there.
- presenter: backup
- title: Backup: Scoring Record and Validation
- section: Backup
- short: Scoring record and validation
