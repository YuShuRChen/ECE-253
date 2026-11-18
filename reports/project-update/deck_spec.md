# Deck: ece253-project-update
- audience: ECE 253 instructor and classmates; 8-minute project update by the CourtRef team (three presenters)
- purpose: Show where the preprocessing-before-detection study is heading, the shared data and scoring setup, and each method's first scores against human-reviewed labels.
- updated: 2026-11-17

## 1. Pickleball detection breaks under glare, motion blur and look-alike backgrounds.
- purpose: Problem — the three failure modes in our own footage (~35 s).
- evidence: three proposal example crops with a callout per failure, plus one card per failure mode
- source: reports/project-update/figures/failure-modes.png
- status: filled
- takeaway: A small, fast ball fails in three distinct ways, so each needs a different correction.
- presenter: unassigned
- title: Motivation: Three Failure Modes
- section: Problem and setup
- short: Three failure modes

## 2. Each teammate owns one failure mode and two methods, against one frozen detector.
- purpose: Design and division of work — paired comparison and which methods run today (~45 s).
- evidence: paired-pipeline sketch and an owner/method/status table derived from the workspace configs
- source: reports/project-update/data/method-status.csv
- status: filled
- takeaway: Three owners, two methods each: Wiener and RL both run; MSR and CLAHE run while Uformer and decorrelation are pending.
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

## 4. MSR finds fewer training balls than identity and adds unmatched boxes; Uformer is pending.
- purpose: Illumination — both methods (MSR, Uformer) and identity vs MSR scores (~60 s).
- evidence: comparison strips (original + three MSR sigma settings on the brightest-ring training frame; Uformer reserved), score table with a pending Uformer row, gained/lost chart
- source: results/seven100-v1-review1/summary.csv
- status: filled
- takeaway: Train: MSR finds {{m}} of {{n}} balls vs identity {{i}}, gaining {{g}} and losing {{l}}, while keeping {{mk}} boxes vs {{ik}}; validation {{mv}} vs {{iv}} of {{nv}}. Uformer, the second method, is not built yet.
- presenter: Yu-Shu Chen
- title: Illumination: MSR and Uformer
- section: Illumination
- short: MSR and Uformer

## 5. With the untuned default PSF, Wiener and RL find fewer training balls than identity.
- purpose: Deblurring — both methods and identity vs Wiener vs RL scores (~60 s).
- evidence: comparison strips (original | default | ★ selected on train | one extreme) for Wiener and RL, best-setting table on training frames, validation pending
- source: workspaces/deblurring/experiments/train-sweep-v1/rl-choice.json
- status: filled
- takeaway: On training frames the best settings close the gap: RL at 45° finds {{rm}} of {{n}} balls, like identity's {{im}}; Wiener at 11 px lifts S to {{ws}} vs {{is}} but keeps {{wk}} boxes vs {{ik}}. Validation pending.
- presenter: Chi-Han Chiu
- title: Deblurring: Wiener and Richardson–Lucy
- section: Deblurring
- short: Wiener and Richardson–Lucy

## 6. Only CLAHE keeps precision near identity, but it still finds fewer training balls.
- purpose: Contrast — both methods (CLAHE, decorrelation) and identity vs CLAHE scores (~60 s).
- evidence: comparison strips (original + three CLAHE clip limits (1, 2, 8) on the lowest ball/ring colour-distance training frame; decorrelation reserved), score table with a pending decorrelation row, gained/lost chart
- source: results/seven100-v1-review1/summary.csv
- status: filled
- takeaway: Train: CLAHE finds {{c}} vs identity {{i}} of {{n}} (gains {{g}}, loses {{l}}) at precision ≥ {{cp}} vs {{ip}}; the others drop to {{omax}} or lower. Validation {{cv}} vs {{iv}} of {{nv}}. Decorrelation is not built yet.
- presenter: Yuan Lin Huang
- title: Contrast: CLAHE and Decorrelation
- section: Contrast
- short: CLAHE and decorrelation

## 7. No running method finds more training balls than identity at the frozen threshold.
- purpose: All running methods side by side on recall, AP50 and localisation (~55 s).
- evidence: recall chart by method and split, AP50/IoU/center-error table for all methods
- source: results/seven100-v1-review1/summary.csv
- status: filled
- takeaway: Train recall: identity {{i}}, CLAHE {{c}}, RL {{r}}, MSR {{m}}, Wiener {{w}}. Validation spans {{vmin}} to {{vmax}} of {{nv}} balls, too few to rank methods; center errors stay near two pixels.
- presenter: unassigned
- title: Cross-Method Comparison
- section: Comparison and outlook
- short: Cross-method comparison

## 8. Small, domain-shifted validation means tuning stays on training and a test set comes next.
- purpose: Limits that bound every score, and the ordered next steps (~40 s).
- evidence: validation-limits sketch and limits/next-step cards
- source: reports/project-update/figures/validation-limits.png
- status: filled
- takeaway: Validation mixes method effect with session and domain shift; tuning stays on training frames and a second review plus a new session come before final claims.
- presenter: unassigned
- title: Limitations and Next Steps
- section: Comparison and outlook
- short: Limitations and next steps

## 9. Backup: the scoring run is reproducible from recorded hashes and counts.
- purpose: Backup for questions — threshold, run record and the counts behind every rate (0 s).
- evidence: run record and per-method counts table
- source: results/seven100-v1-review1/scoring-record.json
- status: filled
- takeaway: Threshold {{thr}} chosen on identity training frames; five arms share one code snapshot, model and detector settings, and an independent recount matched every count.
- presenter: backup
- title: Backup: Scoring Record
- section: Backup
- short: Scoring record
