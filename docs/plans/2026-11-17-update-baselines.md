# First development baseline experiment

## Approved scope

Proceed from the shared preparation to the November 18 update's minimal experiment:
identity, standard MSR, fixed-PSF Wiener, and luminance CLAHE on the identical 55
SDR pilot development frames. This seeds one conventional method per owner;
Uformer, Richardson–Lucy, decorrelation, adaptations and formal metrics remain
later work. The proposal/PDF and original videos are unchanged.

## Predeclared diagnostic settings

- MSR: three equally weighted Gaussian surrounds, sigma 5/15/45 native-frame
  pixels; log epsilon 1 intensity level (inputs 0–255); common 1st/99th percentile
  response mapping across RGB. Degenerate constant responses preserve the input.
  This is MSR plus a specified output mapping, not MSRCR or a published universal
  best setting. Spatial Gaussian filtering uses reflected boundaries.
- Wiener: unit-sum 7-pixel horizontal linear-motion PSF, scalar lambda 0.01,
  16-pixel reflection padding; explicit PSF-to-OTF origin centering and same-size
  crop. Settings are fixed diagnostic choices, not estimates from test/ball boxes.
- CLAHE: OpenCV RGB to uint8 Lab, clipLimit 2.0, 8x8 tile grid, modify L only,
  convert back to RGB. Record OpenCV version and numeric-range convention.
- Every arm uses shared configs/detector.yaml unchanged: official checksum-pinned
  YOLO11n COCO weights, sports-ball class, size/confidence/NMS/device held fixed.

## Outputs and evidence boundary

Generate unique runs with frame IDs, input/output checksums, exact configs,
source/decoder recipe, code revision and source-file hashes (dirty runs flagged).
Run identical shared detector settings for all 55 frames in all four arms.
Report prediction counts/confidence and paired changes ONLY as unlabeled
pipeline diagnostics; no AP, recall, true positives or accuracy gains without
human-reviewed labels. Single-run processing/library timings are observations,
not a repeated latency benchmark. Produce contact sheets/representative paired
images for inspection without interpreting attractive examples as evidence.

## Acceptance

- Test input immutability, dtype/shape, degenerate inputs and invalid parameters.
- Test PSF centering and known-kernel synthetic restoration independently of real
  footage, and test that CLAHE preserves neutral grayscale channels.
- Run all shared/workspace tests, data integrity and repository checks.
- Verify all four arms contain identical frame IDs, source hashes, checkpoint
  checksum and detector settings; keep all conditions including failures.
- No training, parameter search, annotation inference, commits or push.

## Completed development batch

Batch: `update-2026-11-17-v1`. All four arms contain 55 identical development frames; 220 diagnostic detector inferences completed. Original frame hashes, source snapshots, model checksum and detector settings match across conditions.

The report is `output/diagnostics/update-2026-11-17-v1/index.html`; counts and their evidence limitations are recorded in CSV/JSON. Independent code review found no actionable correctness defects; the final shared/workspace suite passed 51 tests.

Visual inspection of the deterministic preview shows dark-sky noise amplification by MSR. This is a qualitative failure observation, not a quantified detector-gain result. No labels, tuning, fine-tuning or accuracy metrics were produced.
