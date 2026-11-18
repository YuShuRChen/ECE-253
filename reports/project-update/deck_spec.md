# Deck: ece253-project-update
- audience: ECE 253 instructor and classmates; 8-minute project update by three presenters
- purpose: Show where the preprocessing-before-detection study is heading, what infrastructure and data now exist, and which results are measured versus still pending.
- updated: 2026-11-17

## 1. Pickleball detection breaks under glare, motion blur and look-alike backgrounds.
- purpose: Problem — motivate the three failure modes with our own frames (Presenter A, ~40 s).
- evidence: three proposal example crops (glare, blur, background) with a hand-drawn arrow callout per failure
- source: proposal/figures/case_glare.png
- status: filled
- takeaway: A small, fast ball fails in three distinct ways, so each needs a different correction.
- presenter: Yu-Shu Chen
- figure: reports/project-update/figures/01-failure-modes.png

## 2. We test whether classical preprocessing helps one frozen detector on identical frames.
- purpose: Definition — the paired comparison design and the invariant it must keep (Presenter A, ~45 s).
- evidence: hand-drawn pipeline: same frame → method or identity → shared YOLO11n → paired comparison
- source: reports/project-update/figures/02-paired-pipeline.png
- status: filled
- takeaway: Only the preprocessing changes; frames, detector checkpoint and settings stay fixed, so any change in detections is attributable to the method.
- presenter: Yu-Shu Chen

## 3. Each teammate owns one failure mode with a standard method and an adaptation.
- purpose: Direction — division of work and method map (Presenter A, ~40 s).
- evidence: hand-drawn three-lane map: illumination (MSR, Uformer), deblurring (Wiener, RL), contrast (CLAHE, decorrelation)
- source: reports/project-update/figures/03-method-map.png
- status: filled
- takeaway: Three independent workspaces share one data release, one detector and one image contract, so their results stay comparable.
- presenter: Yu-Shu Chen

## 4. Our seven100-v1 release splits frames by recording session and is pinned on Hugging Face.
- purpose: Infrastructure — the dataset now exists and is reproducible (Presenter A, ~45 s).
- evidence: hand-drawn data flow: seven raw videos → native frames → train/validation by session; GitHub vs HF roles
- source: reports/project-update/figures/04-data-release.png
- status: filled
- takeaway: Training and validation come from different sessions, and every file is checksum-verified at a pinned revision.
- presenter: Yu-Shu Chen

## 5. Wiener and Richardson–Lucy invert an assumed linear-motion blur with bounded gain.
- purpose: Method — deblurring model and why regularization matters (Presenter B, ~50 s).
- evidence: hand-drawn blur model (sharp ball * PSF = streak) plus the analytical Wiener gain curve
- source: reports/project-update/figures/wiener-gain.png
- status: filled
- takeaway: A smaller regularization restores more detail but also amplifies noise and ringing, so the setting is a trade-off, not a free gain.
- presenter: Chi-Han Chiu
- figure: reports/project-update/figures/05-blur-model.png

## 6. Deblurring adds predicted boxes but lowers median confidence on seven100-v1.
- purpose: Evidence — paired diagnostic of identity vs Wiener vs RL on the current release (Presenter B, ~60 s).
- evidence: table of frames with predictions, total boxes and median confidence per method, split by train/validation; paired more/fewer/same counts
- source: workspaces/deblurring/experiments/seven100-diag-v1/summary.csv
- status: filled
- takeaway: Across {{n}} frames, Wiener ({{w}}) and RL ({{rl}}) raise predicted boxes over identity ({{id}}), while median confidence falls from {{cid}} to {{cw}} and {{crl}}; inputs, code and detector matched in all arms.
- presenter: Chi-Han Chiu

## 7. More predicted boxes do not mean better detection until labels are reviewed.
- purpose: Limits of slide 6 — prevent over-reading prediction counts (Presenter B, ~30 s).
- evidence: hand-drawn sketch: extra boxes can be false positives; AI-proposed labels await human review
- source: reports/project-update/figures/07-counts-not-accuracy.png
- status: filled
- takeaway: Counts describe behaviour only: the PSF is a fixed, untuned guess, and RL lowers validation boxes while raising training boxes, so accuracy needs human-reviewed labels.
- presenter: Chi-Han Chiu

## 8. MSR and CLAHE are implemented while Uformer and decorrelation remain pending.
- purpose: Status — honest progress board across all six methods (Presenter C, ~40 s).
- evidence: hand-drawn status board: implemented / pending per method and workspace
- source: reports/project-update/figures/08-status-board.png
- status: filled
- takeaway: Four standard methods run through the shared pipeline; pending methods raise errors instead of silently returning the input.
- presenter: Yuan Lin Huang

## 9. Only the older pilot run covers MSR and CLAHE, showing changed counts, not gains.
- purpose: Evidence — the one completed four-arm run (identity, MSR, Wiener, CLAHE) on pilot frames (Presenter C, ~50 s).
- evidence: summary table from the pilot diagnostic: frames with predictions, total boxes, median confidence per method
- source: output/diagnostics/update-2026-11-17-v1/summary.csv
- status: filled
- takeaway: On {{n}} unlabeled pilot frames, MSR ({{msr}}) and Wiener ({{wiener}}) raise predicted boxes over identity ({{identity}}) while CLAHE ({{clahe}}) lowers them; behaviour, not accuracy.
- presenter: Yuan Lin Huang

## 10. Our validation is small, single-session and shifts domain at once.
- purpose: Limits — what current results cannot claim (Presenter C, ~30 s).
- evidence: hand-drawn sketch: validation differs in session, resolution and SDR/HLG input simultaneously
- source: reports/project-update/figures/10-validation-limits.png
- status: filled
- takeaway: Any validation difference mixes method effect with session and domain shift, so a separate final test set is still required.
- presenter: Yuan Lin Huang

## 11. Next we review labels, tune on training frames, then freeze before validation.
- purpose: Next — the single ordered plan to reach accuracy results (Presenter C, ~40 s).
- evidence: hand-drawn timeline: label review → bounded training-set tuning → freeze → validation comparison → final test
- source: reports/project-update/figures/11-next-steps.png
- status: filled
- takeaway: Human label review is the gating step; after it, each owner tunes on training frames and reports frozen comparisons.
- presenter: Yuan Lin Huang
