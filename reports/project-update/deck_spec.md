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
- presenter: Yu-Shu Chen
- section: Problem and setup
- short: Three ways detection fails

## 2. Each teammate owns one failure mode and two methods, against one frozen detector.
- purpose: Design and division of work — paired comparison and which methods run today (~45 s).
- evidence: paired-pipeline sketch and an owner/method/status table derived from the workspace configs
- source: reports/project-update/data/method-status.csv
- status: filled
- takeaway: Three owners, two methods each: Wiener and RL both run; MSR and CLAHE run while Uformer and decorrelation are pending.
- presenter: Yu-Shu Chen
- section: Problem and setup
- short: Three owners, two methods each

## 3. Scores use human-reviewed labels, a session split and a threshold frozen on training.
- purpose: Shared data and scoring rules every later number depends on (~50 s).
- evidence: data-release sketch, split table from the frame manifest, review record, frozen scoring rules
- source: data/manifests/seven100-v1-review1.json
- status: filled
- takeaway: Training and validation come from different sessions; every arm is scored with the same matching rule and threshold, chosen on identity training frames only.
- presenter: Yu-Shu Chen
- section: Problem and setup
- short: Data, review and scoring rules

## 4. MSR finds fewer training balls than identity and adds unmatched boxes; Uformer is pending.
- purpose: Illumination — both methods (MSR, Uformer) and identity vs MSR scores (~55 s).
- evidence: illumination method sketch and recall/AP50/precision/center-error table for identity and MSR, with a pending Uformer row
- source: results/seven100-v1-review1/summary.csv
- status: filled
- takeaway: Train: MSR finds {{m}} of {{n}} balls vs identity {{i}}, keeping {{mk}} boxes vs {{ik}}; validation {{mv}} vs {{iv}} of {{nv}}. Settings are untuned; Uformer is not implemented yet.
- presenter: Yu-Shu Chen
- section: Illumination
- short: MSR and Uformer

## 5. With the untuned default PSF, Wiener and RL find fewer training balls than identity.
- purpose: Deblurring — both methods and identity vs Wiener vs RL scores (~55 s).
- evidence: blur model and gain sketches with the recall/AP50/precision/center-error table for identity, Wiener and RL
- source: results/seven100-v1-review1/summary.csv
- status: filled
- takeaway: Train: Wiener {{w}} and RL {{r}} vs identity {{i}} of {{n}} balls; validation {{wv}}, {{rv}} vs {{iv}} of {{nv}}. The 7 px horizontal PSF is a guess; a bounded training-set sweep is running.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Wiener and Richardson–Lucy

## 6. Deblurring never recovers a training ball that identity misses, but loses several.
- purpose: Where deblurring gains and loses balls relative to identity, and where extra boxes go (~45 s).
- evidence: paired gained/lost-frame chart and kept-boxes vs matched table
- source: reports/project-update/data/paired-outcomes.csv
- status: filled
- takeaway: On training frames Wiener gains {{wg}} and loses {{wl}} balls, RL gains {{rg}} and loses {{rl}}; extra kept boxes do not turn into matches, so precision falls.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Balls gained and lost

## 7. CLAHE comes closest to identity on training balls; decorrelation is pending.
- purpose: Contrast — both methods (CLAHE, decorrelation) and identity vs CLAHE scores (~50 s).
- evidence: contrast method sketch and recall/AP50/precision/center-error table for identity and CLAHE, with a pending decorrelation row
- source: results/seven100-v1-review1/summary.csv
- status: filled
- takeaway: Train: CLAHE {{c}} vs identity {{i}} of {{n}} balls with similar kept boxes ({{ck}} vs {{ik}}); validation {{cv}} vs {{iv}} of {{nv}} is a one-ball difference. Decorrelation is not implemented yet.
- presenter: Yuan Lin Huang
- section: Contrast and outlook
- short: CLAHE and decorrelation

## 8. No running method finds more training balls than identity at the frozen threshold.
- purpose: All running methods side by side on recall, AP50 and localisation (~55 s).
- evidence: recall chart by method and split, AP50/IoU/center-error table for all methods
- source: results/seven100-v1-review1/summary.csv
- status: filled
- takeaway: Train recall: identity {{i}}, CLAHE {{c}}, RL {{r}}, MSR {{m}}, Wiener {{w}}. Validation spans {{vmin}} to {{vmax}} of {{nv}} balls, too few to rank methods; center errors stay near two pixels.
- presenter: Yuan Lin Huang
- section: Contrast and outlook
- short: Four running methods compared

## 9. Small, domain-shifted validation means tuning stays on training and a test set comes next.
- purpose: Limits that bound every score, and the ordered next steps (~40 s).
- evidence: validation-limits sketch and limits/next-step cards
- source: reports/project-update/figures/validation-limits.png
- status: filled
- takeaway: Validation mixes method effect with session and domain shift; tuning stays on training frames and a second review plus a new session come before final claims.
- presenter: Yuan Lin Huang
- section: Contrast and outlook
- short: Limits and next steps

## 10. Backup: the scoring run is reproducible from recorded hashes and counts.
- purpose: Backup for questions — threshold, run record and the counts behind every rate (0 s).
- evidence: run record and per-method counts table
- source: results/seven100-v1-review1/scoring-record.json
- status: filled
- takeaway: Threshold {{thr}} chosen on identity training frames; five arms share one code snapshot, model and detector settings, and an independent recount matched every count.
- presenter: backup
- section: Backup
- short: Scoring record and counts
