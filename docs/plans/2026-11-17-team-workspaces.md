# Team workspaces and shared preparation

Approved scope: one repository with three method directories and personal branches.

## Ownership and boundaries

- Yu-Shu Chen: `workspaces/illumination/` (MSR, pretrained Flare7K++ Uformer).
- Chi-Han Chiu: `workspaces/deblurring/` (Wiener, Richardson–Lucy).
- Yuan Lin Huang: `workspaces/contrast/` (CLAHE, decorrelation stretching).
- Shared: environment, source data, frame provenance, method contract, runner, detector configuration, and tests. Coordinate shared-file changes.
- Original recordings are immutable. No test labels enter preprocessing. Incoming clips retain unknown sessions and unassigned splits.
- Research implementations remain explicit pending entry points; identity is the only implemented preprocessing baseline in this setup task.

## Work sequence and acceptance

- [x] Create a Python 3.12 uv project with locked shared and detector dependencies.
- [x] Verify all capture manifests; restore missing files from the pinned HF revision; make the existing preparation command cover all seven recordings.
- [x] Add RGB uint8, same-shape preprocessing validation and isolated workspace entry points/configurations.
- [x] Add reproducible development-only extraction from pilot videos with frame IDs, decoded timestamps, dimensions, color/orientation metadata, and no inferred session/split assignment.
- [x] Prepare official YOLO11n weights with checksum metadata and run an unlabeled inference smoke test; provide one shared inference runner.
- [x] Document annotation schema, ownership, per-person startup commands, output isolation, and branch workflow.
- [x] Run integrity, path-safety, contract, provenance, and inference checks.
The shared local baseline commit and three personal branch refs are created after
this record is committed; their completion is verified from Git refs, not a
self-referential commit hash stored in this file.

No method gains, annotations, trained detector, or held-out metrics are claimed by this setup. Preserve the proposal and its PDF. Repository publication is a separate action.

## Verification record

Independent read-only review identified a fresh-clone model restoration defect.
A tracked checksum manifest plus absent ignored weights now triggers verified
download rather than rejection; a regression test covers restoration and a
changed upstream payload. Other approved bootstrap invariants were reviewed.

The initial source inventory found that the new three recordings are HLG HDR;
this bootstrap records the distinction and rejects implicit SDR extraction.
The default development set uses only the original SDR pilot session.
