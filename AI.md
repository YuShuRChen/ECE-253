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
  extract them as equivalent to SDR inputs. Use the configured SDR pilot for now.
- Methods accept RGB uint8 and return RGB uint8 of exactly the same shape.
- Never use held-out labels/boxes to guide processing or tune parameters.
- Identity and initial standard MSR/Wiener/CLAHE are implemented. Pending methods
  raise NotImplementedError;
  do not substitute identity or report placeholder outputs as algorithm results.
- Use one shared detector/checkpoint/configuration for paired comparisons.
- Diagnostics without reviewed labels are not accuracy measurements.

## Commands

Use uv for Python: `make bootstrap`, `make data-restore`, `make data-check`,
`make frames`, `make annotations`, `make workspace-check`, `make test`, `make check`.
Keep credentials out of source files and commands recorded in documentation.
Do not commit or push unless requested, except the initial shared
bootstrap commit needed by this workspace-setup task to create personal branches.
