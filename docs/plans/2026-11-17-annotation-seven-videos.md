# Prepare 100 annotation frames across all seven recordings (90 train / 10 validation)

Authorized by the request to sample all seven clips and discard frames where the
ball cannot be found. Final user clarification: 100 total, first 90 training and
last 10 validation. The user confirmed the three new clips share one recording
session that differs from the original four. Assign the original four to train
and the new three to validation. The current 100-frame labels and pixels must
remain unchanged when superseded assets are removed. Do not split adjacent
frames across partitions. No generalization claim
follows from this two-session split, especially with SDR/HDR domain differences.

1. Define and record one fixed HLG-to-SDR annotation input conversion. Preserve
   native geometry, decode timestamps and source hashes; record the user-confirmed
   new session and validation role without inferring an exact capture date.
2. Inspect the three new clips and select clearly identifiable ball frames.
   Prepare the 100-frame batch across all seven clips. Reject unresolved samples
   and replace them with visible ones.
3. Inspect native source crops and context, adjust box proposals, document partial
   visibility and uncertain centers. No detector predictions define reference
   boxes; all human annotation fields stay pending until a team member confirms.
4. Deliver a new versioned 100-frame review package, proposed JSON, tracked source
   index and rejection log. Validate hashes, coordinate bounds, seven-clip coverage,
   exact count and current label/pixel preservation. No training, upload or Git publication.

## Completed batch: seven100-v1

- Training orders 001–090: IMG_0416/0417/0419/0420 = 29/21/30/10.
- Validation orders 091–100: IMG_2041/2044/2045 = 3/3/4.
- Removed the seven unresolved old candidates and three severe player-overlap
  drafts. Retained 100 identifiable-ball proposals (97 visible, 3 partial), with
  all human review fields pending.
- Fixed native-geometry HLG annotation conversion documented in
  `docs/annotation-hlg-policy.md`; numerical conversion tests and the default HDR
  extraction rejection both pass. This input conversion is not a restoration arm.
- Current review: `output/annotations/seven100-v1/index.html`; proposed labels and
  split JSON: `data/annotations/seven100-v1/`; tracked selection index:
  `data/manifests/annotation-seven100-v1.csv`. Package validation is recorded in
  `output/annotations/seven100-v1/validation.json`.
- Verified 100 unique frame hashes, seven source video hashes, native dimensions,
  box/center bounds, session/video separation, HTML links and annotation
  preservation. Repository suite: 82 tests passed. No model training/evaluation,
  data upload, commit or push performed.
- Validation is only ten selected frames from one new session. Session, resolution
  and SDR/HLG domain differ together, so this is not a final generalization test.
- Current native assets are consolidated in `data/frames/seven100-v1/`; current
  review generation uses only this batch. Superseded experimental assets and
  their empirical document sections were removed at the user's request.
