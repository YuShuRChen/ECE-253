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
- evidence: comparison strips (original | default | best ★ | extreme) for MSR, Uformer reserved; default-vs-best table and S / confidence / IoU charts
- source: reports/project-update/data/kpi.csv
- status: filled
- takeaway: MSR's best config (larger scales, wider percentiles) lifts S from {{sd}} to {{sb}} and confidence from {{cd}} to {{cb}} at similar IoU ({{ub}}), but stays below the original frame's S ({{so}}). Uformer is not built yet.
- presenter: Yu-Shu Chen
- title: Illumination: MSR and Uformer
- section: Illumination
- short: MSR and Uformer

## 5. With the untuned default PSF, Wiener and RL find fewer training balls than identity.
- purpose: Deblurring — both methods and identity vs Wiener vs RL scores (~60 s).
- evidence: comparison strips (original | default | best ★ | extreme) for Wiener and RL; default-vs-best table and S / confidence / IoU charts
- source: reports/project-update/data/kpi.csv
- status: filled
- takeaway: Tuning the blur kernel lifts S for both methods, Wiener {{wsd}} → {{wsb}} and RL {{rsd}} → {{rsb}}, to the original frame's level ({{so}}) or above, while mean IoU stays at {{ru}}–{{wu}}.
- presenter: Chi-Han Chiu
- title: Deblurring: Wiener and Richardson–Lucy
- section: Deblurring
- short: Wiener and Richardson–Lucy

## 6. Only CLAHE keeps precision near identity, but it still finds fewer training balls.
- purpose: Contrast — both methods (CLAHE, decorrelation) and identity vs CLAHE scores (~60 s).
- evidence: comparison strips (original | default | best ★ | extreme) for CLAHE, decorrelation reserved; default-vs-best table and S / confidence / IoU charts
- source: reports/project-update/data/kpi.csv
- status: filled
- takeaway: CLAHE's best config (clip 1, tiles 16×16) lifts S from {{sd}} to {{sb}}, level with the original frame ({{so}}), at nearly the same confidence ({{cb}} vs {{co}}) and IoU ({{ub}} vs {{uo}}). Decorrelation is not built yet.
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
