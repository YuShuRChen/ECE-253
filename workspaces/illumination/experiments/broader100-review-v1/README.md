# 100 additional originals for human confirmation

**Review update, December 6, 2026:** the user confirmed the proposed ball boxes
unchanged for the 72 labeled images and deferred the 28 uncertain originals.
This explicit chat confirmation is recorded in `chat-confirmation.json`; the
resulting 78 human-confirmed boxes are in
`data/annotations/broader100-review-v1/review-1.json`.
`confirmation-record.json` records verification and checksums. Approval covers
the proposed ball boxes only. Artifact suggestions and exhaustive all-ball
coverage remain unconfirmed, and the 28 deferred frames remain unreviewed with
null objects. No negative examples, evaluation assignment or scores are created.

The original preparation packet below remains frozen as **AI drafts**; its
review page does not rewrite browser-local state from a chat confirmation.
Use `apply_chat_confirmation.py` to reproduce the separate reviewed revision.
It verifies source hashes, native geometry, exact accepted IDs and the fixed
proposal digest, and refuses to overwrite a different annotation revision.

Prepared December 6, 2026.
Open `runs/illumination/broader100-review-v1/index.html` for the overview or
`runs/illumination/broader100-review-v1/review.html` to start reviewing.

## What is ready

The fixed sample contains 100 original frames from all 15 clips in the two newer
recording visits: 50 from session-003 and 50 from session-004. AI visually
inspected all 100 originals, using enlarged candidate patches and selected
neighboring originals to help distinguish balls from paddles, lights and gear.
Only original images are shown; no restoration method has been run on this batch.

| Draft group | Frames | Meaning |
| --- | ---: | --- |
| Likely moving-ball misses | 17 | A proposed moving ball lacks a matching fine-tuned detection at the fixed threshold. |
| Other weak/missed balls | 15 | Includes held balls before serves and secondary-court balls. |
| Detected-ball controls | 40 | The detector matches the proposed reference boxes. |
| Unresolved originals | 28 | No reliable ball box was placed; these are not confirmed negatives. |

There are 78 proposed boxes across 72 frames. Some frames contain multiple balls.
The other 28 have explicit uncertainty notes instead of guessed boxes. All boxes,
glare/blur/background suggestions and identity decisions require human review.
The review page opens on the likely failures, retaining stable B001–B100 IDs.

Useful moving-ball checks include B004, B009, B030, B073, B074, B090, B091,
B093 and B100. B090/B091 show a moving yellow streak near hanging equipment that
YOLO proposes instead. B091's neighboring originals establish that the yellow
patch crosses the blue bin; it is separate from the bin's fixed details.

## Confirm the drafts

1. Enter your name and inspect the full original and native-coordinate detail.
   Green boxes are editable AI drafts. Adjust soft edges and the full visible
   motion streak; remove incorrect boxes and add missed balls.
2. Review the glare, reference-ball blur, background similarity and local
   illumination fields. Glare somewhere in the image does not establish that it
   caused a missed ball. Held balls and tiny targets are not automatically glare
   examples.
3. Inspect other courts before checking complete-frame coverage. Leave that box
   unchecked if you reviewed only the proposed references. An ambiguous image
   remains excluded; use confirmed absence only after a complete-frame check.
4. Check personal attestation and save the frame as reviewed. Work in groups of
   10–20, exporting `broader100-review-v1-human-review.json` after each sitting.
   The page can restore that export; the importer accepts partial progress.

Preparing, viewing, navigating or exporting the page creates no human approvals.
Existing review packets, the user's seven approved frames and browser-local
drafts have separate selection identities and remain unchanged. The canonical
review UI and strict importer are reused, with this packet's prefill and context
adapter in `build.py`. No shared method or teammate implementation was changed.

After the user supplies an export, validate/import it with the maintained importer
and this packet's **review selection**, not the metadata sampling manifest:

```sh
UV_PROJECT_ENVIRONMENT=tmp/uformer-env UV_NO_SYNC=1 uv run --frozen --extra detector --extra illumination python \
  workspaces/illumination/experiments/illumination-review-v1/import_review.py \
  --selection workspaces/illumination/experiments/broader100-review-v1/review-selection.json \
  --review /path/to/broader100-review-v1-human-review.json \
  --output data/annotations/broader100-review-v1/review-1.json
```

Never overwrite an earlier import. Human approval alone does not assign a test
split or authorize scoring; those require a separate recorded protocol.

## Selection and interpretation

`PLAN.md` and `selection.json` freeze the metadata-only sample before prediction
or preprocessing. Seed 2531206 chooses one original uniformly within each
temporal bin. Each visit contributes 50 frames; clips receive at least two frames
plus a proportional share of the remaining quota. Earlier review candidates and
their ±2 frame neighbors are excluded. The older training/validation visits are
excluded. Source splits remain unassigned; raw video and archive images are
unchanged.

After sampling, the frozen fine-tuned YOLO11n was run on all 100 original RGB
archive views: class 0, image size 1280, confidence floor 0.05, NMS IoU 0.7,
CPU. The checkpoint SHA-256 is
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`.
Review ordering uses confidence 0.25 and one-to-one IoU 0.5 matching against the
AI draft boxes. A draft box can therefore be below threshold or have no aligned
saved prediction. Those are provisional diagnostics, not measured recall or
verified detector errors. Many seed boxes came from the detector itself; their
overlap is not an independent localization assessment. Human correction matters.

This is a sample of the two newer visits, with equal visit weighting. It does
not represent every archive condition or provide 100 independent recording
events. Frames within a clip share camera position and rallies; B001/B002 and
B043/B044 are particularly close neighbors. Keep the failure-focused review
group separate from whole-sample statistics, and do not discard unresolved or
unhelpful frames based on preprocessing outcomes. Future comparisons should
report confirmed usable/excluded counts, session/clip coverage, controls,
held-versus-moving targets and the full paired results. No accuracy statistics
have been computed for this unconfirmed batch.

## Reproduce and verify

Run from the project root, using the existing detector/illumination environment:

```sh
UV_PROJECT_ENVIRONMENT=tmp/uformer-env UV_NO_SYNC=1 uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/broader100-review-v1/prepare.py
UV_PROJECT_ENVIRONMENT=tmp/uformer-env UV_NO_SYNC=1 uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/broader100-review-v1/build.py
UV_PROJECT_ENVIRONMENT=tmp/uformer-env UV_NO_SYNC=1 uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/broader100-review-v1/verify.py
```

Preparation reuses saved identity inputs/predictions; it does not rerun an
existing detector result. The hand-inspected AI decisions in `ai-decisions.json`
are explicit inputs to the builder. A changed sampling or review selection
requires a new packet revision. Bulk images and predictions stay under ignored
`runs/`; tracked records preserve source, checkpoint, decision, HTML and preview
hashes. `verify.py` checks source/neighbor integrity, exactly 100 unique frames,
50/50 visit allocation, training exclusion, identity-image bytes, native box
geometry, asset links, draft rejection and synthetic partial human import.
`check-review.cjs` exercises the actual generated JavaScript without browser
access, including prefill, attestation, full-frame absence and ambiguity handling.
