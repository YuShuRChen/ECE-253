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

## 2. Each teammate tests one failure mode against the same frozen detector.
- purpose: Design and division of work — paired comparison and which methods run today (~45 s).
- evidence: paired-pipeline sketch and an owner/method/status table derived from the workspace configs
- source: reports/project-update/data/method-status.csv
- status: filled
- takeaway: Only the preprocessing changes between arms; four of six methods run end to end, and pending ones raise errors instead of copying the input.
- presenter: Yu-Shu Chen
- section: Problem and setup
- short: Design and who owns what

## 3. Scores use human-reviewed labels, a session split and a threshold frozen on training.
- purpose: Shared data and scoring rules every later number depends on (~50 s).
- evidence: data-release sketch, split table from the frame manifest, review record, frozen scoring rules
- source: data/manifests/seven100-v1-review1.json
- status: filled
- takeaway: Training and validation come from different sessions; every arm is scored with the same matching rule and threshold, chosen on identity training frames only.
- presenter: Yu-Shu Chen
- section: Problem and setup
- short: Data, review and scoring rules

## 4. Illumination scores are pending the five-arm run.
- purpose: Illumination method and identity vs MSR scores (~55 s).
- evidence: illumination method sketch and recall/AP50/precision/center-error table for identity and MSR, train and validation
- source: results/seven100-v1-review1/summary.csv
- status: planned
- takeaway: Pending: identity vs MSR on all frames under the frozen threshold.
- presenter: Yu-Shu Chen
- section: Illumination
- short: MSR: method and scores

## 5. Deblurring scores are pending the five-arm run.
- purpose: Deblurring method and identity vs Wiener vs RL scores (~55 s).
- evidence: blur model and gain sketches with the recall/AP50/precision/center-error table for identity, Wiener and RL
- source: results/seven100-v1-review1/summary.csv
- status: planned
- takeaway: Pending: identity vs Wiener and RL on all frames under the frozen threshold.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Wiener and RL: method and scores

## 6. Per-frame deblurring outcomes are pending the five-arm run.
- purpose: Where deblurring gains and loses balls, and where extra boxes go (~45 s).
- evidence: paired gained/lost-frame chart and kept-boxes vs matched table
- source: results/seven100-v1-review1/per-frame.csv
- status: planned
- takeaway: Pending: frames where deblurring finds or loses the ball relative to identity.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Balls gained and lost

## 7. Contrast scores are pending the five-arm run.
- purpose: Contrast method and identity vs CLAHE scores (~50 s).
- evidence: contrast method sketch and recall/AP50/precision/center-error table for identity and CLAHE
- source: results/seven100-v1-review1/summary.csv
- status: planned
- takeaway: Pending: identity vs CLAHE on all frames under the frozen threshold.
- presenter: Yuan Lin Huang
- section: Contrast and outlook
- short: CLAHE: method and scores

## 8. The cross-method comparison is pending the five-arm run.
- purpose: All methods side by side on recall, AP50 and localisation (~55 s).
- evidence: recall chart by method and split, AP50/IoU/center-error table for all methods
- source: results/seven100-v1-review1/summary.csv
- status: planned
- takeaway: Pending: all four methods and identity under one detector and threshold.
- presenter: Yuan Lin Huang
- section: Contrast and outlook
- short: All methods compared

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
- status: planned
- takeaway: Pending: threshold, commit and counts from the scoring record.
- presenter: backup
- section: Backup
- short: Scoring record and counts
