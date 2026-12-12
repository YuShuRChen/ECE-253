# ECE 253 project guidance

This repository studies preprocessing before one shared pickleball detector.
Read `docs/team-workspaces.md` for the team workflow and `docs/annotation-protocol.md`
for labels. The proposal remains the research specification.

## Ownership

- Yu-Shu Chen owns `workspaces/illumination/` (MSR and Uformer).
- Chi-Han Chiu owns `workspaces/deblurring/` (Wiener and RL).
- Yuan Lin Huang owns `workspaces/contrast/` (CLAHE and decorrelation).
- Coordinate changes to `src/ece253/`, shared `configs/`, data manifests, the lockfile,
  and proposal/report sources. Do not modify another member's work as a side effect.

## Invariants

- `data/raw/` is immutable. Use pinned HF revisions and verify SHA-256 checksums.
- Bulk data, local runs, annotations and model weights stay ignored by Git.
- Unknown sessions and splits remain unknown/unassigned until confirmed.
- HDR PQ/HLG sources require an explicit shared tone-mapping policy; do not silently
  extract them as equivalent to SDR inputs. Default extraction uses the SDR pilot;
  the explicit annotation-only HLG policy is `docs/annotation-hlg-policy.md`.
- For `seven100-v1`, orders 1–90 are training from the original four clips;
  91–100 are validation from the new three. The user confirmed distinct old/new
  sessions. Never move a clip or its derivatives across this split. AI label
  drafts require human review before training or accuracy scoring; for seven100-v1
  that review is recorded as `seven100-v1-review1`
  (`data/manifests/seven100-v1-review1.json`; single reviewer, no second review).
  Score only against labels built from a review record.
- Methods accept RGB uint8 and return RGB uint8 of exactly the same shape.
- Never use held-out labels/boxes to guide processing or tune parameters.
- Identity and initial standard MSR/Wiener/RL/CLAHE are implemented. Pending methods
  raise NotImplementedError;
  do not substitute identity or report placeholder outputs as algorithm results.
- Use one shared detector/checkpoint/configuration for paired comparisons.
- Diagnostics without reviewed labels are not accuracy measurements. Follow
  `results/seven100-v1-review1/EVALUATION_PLAN.md`; change it only with a new dated plan.

## Commands

Keep each deliverable PDF beside its LaTeX source under `reports/<document>/`
(for example, `reports/proposal/project-proposal.pdf` and
`reports/final-report/final-project-report.pdf`). Do not put report PDFs in
`output/pdf/`. Keep LaTeX build intermediates in ignored `tmp/pdfs/`.

Use uv for Python: `make bootstrap`, `make data-restore`, `make data-check`,
`make frames`, `make annotations`, `make workspace-check`, `make test`, `make check`.
Keep credentials out of source files and commands recorded in documentation.
Do not commit or push unless requested, except the initial shared
bootstrap commit needed by this workspace-setup task to create personal branches.
