# Deck: ece253-project-update
- audience: ECE 253 instructor and classmates; 8-minute project update by three presenters
- purpose: Show where the preprocessing-before-detection study is heading, what infrastructure and data now exist, and which results are measured versus still pending.
- updated: 2026-11-17

## 1. Pickleball detection breaks under glare, motion blur and look-alike backgrounds.
- purpose: Problem — motivate the three failure modes with our own frames (~35 s).
- evidence: three proposal example crops (glare, blur, background) with a hand-drawn callout per failure
- source: reports/project-update/figures/failure-modes.png
- status: filled
- takeaway: A small, fast ball fails in three distinct ways, so each needs a different correction.
- presenter: Yu-Shu Chen
- section: Shared setup
- short: Three ways detection fails

## 2. We test whether classical preprocessing helps one frozen detector on identical frames.
- purpose: Definition — the paired comparison design and the invariant it must keep (~35 s).
- evidence: hand-drawn pipeline: same frame → method or identity → shared YOLO11n → paired comparison
- source: reports/project-update/figures/paired-pipeline.png
- status: filled
- takeaway: Only the preprocessing changes; frames, detector checkpoint and settings stay fixed, so any change in detections is attributable to the method.
- presenter: Yu-Shu Chen
- section: Shared setup
- short: Paired design, frozen detector

## 3. Our seven100-v1 release splits frames by recording session and is pinned on Hugging Face.
- purpose: Infrastructure — the shared dataset every member uses (~30 s).
- evidence: hand-drawn data flow: seven raw videos → native frames → train/validation by session; GitHub vs HF roles
- source: reports/project-update/figures/data-release.png
- status: filled
- takeaway: Training and validation come from different sessions, and every file is checksum-verified at a pinned revision.
- presenter: Yu-Shu Chen
- section: Shared setup
- short: seven100-v1 data release

## 4. Each teammate owns one failure mode with a standard method and a second method.
- purpose: Direction — division of work; introduces the three method sections that follow (~25 s).
- evidence: hand-drawn three-lane map: illumination (MSR, Uformer), deblurring (Wiener, RL), contrast (CLAHE, decorrelation)
- source: reports/project-update/figures/method-map.png
- status: filled
- takeaway: Three independent workspaces share one data release, one detector and one image contract, so their results stay comparable.
- presenter: Yu-Shu Chen
- section: Shared setup
- short: Who owns which method

## 5. MSR and Uformer suppress glare by separating illumination from scene content.
- purpose: Illumination method (~30 s).
- evidence: hand-drawn illumination × reflectance model with MSR (standard) and Uformer (learned) boxes
- source: reports/project-update/figures/illumination-method.png
- status: filled
- takeaway: MSR removes smooth illumination at three fixed scales; Uformer is a pretrained flare remover under the same RGB-in, RGB-out contract.
- presenter: Yu-Shu Chen
- section: Illumination
- short: MSR and Uformer

## 6. Illumination results on seven100-v1 will use the same paired protocol as deblurring.
- purpose: Illumination evidence slot — reserved for Yu-Shu's identity vs MSR (and Uformer) run (~35 s).
- evidence: table per split and method: frames with predictions, predicted boxes, median confidence; paired more/fewer/same counts
- source: workspaces/illumination/experiments/seven100-diag-v1/summary.csv
- status: planned
- takeaway: Reserved: identity vs MSR, and Uformer once implemented, on all frames; acceptance requires identical inputs, code and detector across arms.
- presenter: Yu-Shu Chen
- section: Illumination
- short: Illumination results

## 7. Wiener and Richardson–Lucy invert an assumed linear-motion blur with bounded gain.
- purpose: Deblurring method and why regularization matters (~35 s).
- evidence: hand-drawn blur model (sharp ball * PSF = streak) plus the Wiener gain curve
- source: reports/project-update/figures/blur-model.png
- status: filled
- takeaway: A smaller regularization restores more detail but also amplifies noise and ringing, so the setting is a trade-off, not a free gain.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Wiener and Richardson–Lucy

## 8. Deblurring adds predicted boxes but lowers median confidence on seven100-v1.
- purpose: Deblurring evidence — paired diagnostic of identity vs Wiener vs RL on the current release (~45 s).
- evidence: table of frames with predictions, total boxes and median confidence per method, split by train/validation
- source: workspaces/deblurring/experiments/seven100-diag-v1/summary.csv
- status: filled
- takeaway: Across {{n}} frames, Wiener ({{w}}) and RL ({{rl}}) raise predicted boxes over identity ({{id}}), while median confidence falls from {{cid}} to {{cw}} and {{crl}}; inputs, code and detector matched in all arms.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Deblurring results

## 9. More predicted boxes do not mean better detection until labels are reviewed.
- purpose: Limits of the counts on slide 8 and every later results slot (~25 s).
- evidence: hand-drawn sketch: extra boxes can be false positives; AI-proposed labels await human review
- source: reports/project-update/figures/counts-not-accuracy.png
- status: filled
- takeaway: Counts describe behaviour only: the PSF is a fixed, untuned guess, and RL lowers validation boxes while raising training boxes, so accuracy needs human-reviewed labels.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Counts are not accuracy

## 10. Our validation is small, single-session and shifts domain at once.
- purpose: Limits that apply to every member's validation numbers (~30 s).
- evidence: hand-drawn sketch: validation differs in session, resolution and SDR/HLG input simultaneously
- source: reports/project-update/figures/validation-limits.png
- status: filled
- takeaway: Any validation difference mixes method effect with session and domain shift, so a separate final test set is still required.
- presenter: Chi-Han Chiu
- section: Deblurring
- short: Validation limits

## 11. CLAHE and decorrelation stretch widen the gap between ball and background.
- purpose: Contrast method (~30 s).
- evidence: hand-drawn tiles for CLAHE and overlapping colour clouds pulled apart by decorrelation stretch
- source: reports/project-update/figures/contrast-method.png
- status: filled
- takeaway: CLAHE equalizes lightness tile by tile with a clip limit; decorrelation stretch separates overlapping colours along their principal axes.
- presenter: Yuan Lin Huang
- section: Contrast
- short: CLAHE and decorrelation

## 12. Contrast results on seven100-v1 will use the same paired protocol as deblurring.
- purpose: Contrast evidence slot — reserved for Yuan Lin's identity vs CLAHE (and decorrelation) run (~35 s).
- evidence: table per split and method: frames with predictions, predicted boxes, median confidence; paired more/fewer/same counts
- source: workspaces/contrast/experiments/seven100-diag-v1/summary.csv
- status: planned
- takeaway: Reserved: identity vs CLAHE, and decorrelation once implemented, on all frames; acceptance requires identical inputs, code and detector across arms.
- presenter: Yuan Lin Huang
- section: Contrast
- short: Contrast results

## 13. Four of six methods run end to end while Uformer and decorrelation remain pending.
- purpose: Status board across all members (~25 s).
- evidence: hand-drawn status board: implemented / pending per method and workspace
- source: reports/project-update/figures/status-board.png
- status: filled
- takeaway: MSR, Wiener, RL and CLAHE run through the shared pipeline; pending methods raise errors instead of silently returning the input.
- presenter: Yuan Lin Huang
- section: Wrap-up
- short: Method status board

## 14. Next we review labels, tune on training frames, then freeze before validation.
- purpose: Next — the single ordered plan to reach accuracy results (~35 s).
- evidence: hand-drawn timeline: label review → bounded training-set tuning → freeze → validation comparison → final test
- source: reports/project-update/figures/next-steps.png
- status: filled
- takeaway: Human label review is the gating step; after it, each owner tunes on training frames and reports frozen comparisons.
- presenter: Yuan Lin Huang
- section: Wrap-up
- short: Next steps

## 15. Backup: only the older pilot run covers MSR and CLAHE so far.
- purpose: Backup for questions until slides 6 and 12 are filled; not presented (0 s).
- evidence: summary table from the pilot diagnostic: frames with predictions, total boxes, median confidence per method
- source: output/diagnostics/update-2026-11-17-v1/summary.csv
- status: filled
- takeaway: On {{n}} unlabeled pilot frames, MSR ({{msr}}) and Wiener ({{wiener}}) raise predicted boxes over identity ({{identity}}) while CLAHE ({{clahe}}) lowers them; behaviour, not accuracy.
- presenter: backup
- section: Backup
- short: Pilot MSR/CLAHE run
