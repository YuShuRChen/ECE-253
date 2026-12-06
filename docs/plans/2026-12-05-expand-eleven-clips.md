# Expand the annotated set with eleven new clips (plan dated 2026-12-05, before any scoring)

Requested by Chi-Han Chiu on 2026-12-05. The research direction does not change. Two
requests follow from it:

1. The report says the evaluation is adapted from DeblurGAN's detection-based test and the
   UG² workshop benchmark.
2. The new clips are added with the original seven100-v1 method, uploaded to the private HF
   dataset, and the pipeline is run once.

## Sources and split (user decision, 2026-12-05)

| Clips | Role | Dataset path | Format |
|---|---|---|---|
| IMG_7807–IMG_7814 (8) | **training** | `raw/session-004/` | 1920×1080 HLG, ~30 fps, 2,009 frames |
| IMG_3783, IMG_3785, IMG_3787 (3) | **validation** | `raw/session-004/` | 1920×1080 HLG, ~30 fps, 519 frames |

- The existing **seven100-v1** split is unchanged: orders 001–090 training, 091–100
  validation.
- The new frames are **added** to it. Training becomes 90 + new; validation becomes 10 + new.

**Session (user confirmed 2026-12-05).** All eleven clips were recorded on the same visit,
so all are **session-004** under the HF convention (`manifests/sessions.json`: one session per
recording visit). Container metadata agrees: the validation clips were created on 2026-12-04 at
04:21:52–04:22:37 UTC and the training clips at 04:23:37–04:25:37 UTC. The camera position and
the main player differ, and the file-number series differ (IMG_37xx vs IMG_78xx). The new
validation clips are therefore **not session-independent** from the new training clips. The
source manifest is `data/manifests/eleven-v1-sources.csv`; it gives the dataset path
(`raw/session-004/…`) and the path of the same bytes in this checkout
(`raw/incoming/2026-12-05/…`).

## Frames and labels (original seven100-v1 method)

1. **Candidates.**
   - Take every sixth decoded frame of each new clip and apply the fixed HLG conversion
     `hlg1000-reinhard100-srgb-v1` (`docs/annotation-hlg-policy.md`, unchanged).
   - Store native 1920×1080 PNGs, frame index, timestamp and SHA-256 values.
2. **Selection.**
   - Keep frames with a clearly identifiable ball, judged by visual inspection of
     source-pixel crops.
   - Target about **200 training** frames (8 clips) and every identifiable validation candidate
     from the 3 clips, about 50.
   - If more than 200 training candidates qualify, subsample evenly in time within each clip.
   - Reject unresolved frames and severe player overlap, and log the reasons.
3. **AI drafts.**
   - Locate balls with source-colour and frame-difference candidate assistance and confirm them
     visually on zoomed native crops.
   - The box is the complete visible extent, including the streak.
   - **No YOLO or other detector output selects frames or defines boxes.**
   - Drafts keep `objects: null` and `human_review_required: true`.
4. **Human review (required before any scoring).**
   - Chi-Han reviews the drafts on the generated HTML review pages.
   - The decisions go into a tracked review record. Only reviewed labels are scored
     (AI.md invariant).

**Outcome (2026-12-05, AI drafts built; human review pending).**

- "About 200 points" is read as about 200 in total: **193 drafts, 158 training + 35 validation**.
  - Built from 426 candidates; 233 were excluded, each with its reason in
    `data/annotations/eleven-v1/excluded.json`.
  - All qualifying training candidates are kept, so no subsampling was needed.
- **Exclusions:**
  - no ball, or an unresolved target;
  - a possible second ball (the protocol has no multi-ball rule, so these frames are excluded
    conservatively);
  - a static ball, including ball-pickup pauses;
  - camera motion (most of IMG_7811);
  - a ball truncated at the frame edge;
  - the static yellow object beside the towel.
- **Inputs and builder:**
  - Every decision is in `data/manifests/eleven-v1-ai-selection.csv`.
  - `scripts/build_annotation_eleven.py` rebuilds the drafts and the review pages
    (`output/annotations/eleven-v1/index.html`).
- **Draft box:** a CIELAB half-contrast colour component around the visually chosen candidate,
  capped at 0.6× the candidate size per side. 24 frames use the candidate box itself, and 2 balls
  missed by the search aids were seeded visually.
- **HF layout found on 2026-12-05 (needs a decision before upload).**
  - A teammate reorganised the HF raw tree into `raw/session-NNN/` with
    `manifests/sessions.json`. A session there is one recording visit.
  - IMG_7807–7814 are already on HF as `raw/session-004`, byte-identical (same SHA-256), so they
    are not re-uploaded.
  - IMG_3783/3785/3787 are not on HF yet. The user confirmed they belong to session-004, and
    eleven-v1 was rebuilt with `session_id: session-004` and `raw/session-004/…` source paths.
  - Registering the three clips in session-004 means appending to the teammate's
    `manifests/sessions.json`, `captures-2026-12-05.csv`/`.metadata.json`, README table and
    `.gitattributes` (per-file LFS lines). These are the teammate's files, so that step waits for
    the user's go-ahead.

New version name: **eleven-v1** (frames `data/frames/eleven-v1/`, drafts
`data/annotations/eleven-v1/`). The combined scoring set is seven100-v1-review1 + the
reviewed eleven-v1 revision.

**Review (2026-12-05, done).**

- **Prefill.** An AI second pass prefilled one suggestion per frame. It flagged 11 frames and
  measured replacement boxes on native pixels.
- **Decisions.** Chi-Han Chiu decided all 193 frames:
  - 187 accepted unchanged;
  - 4 corrected (010 and 012 tightened, 193 extended across a court line, 160 moved from the
    paddle grip to the in-flight ball);
  - 2 excluded (071 and 114, ball cut by the frame edge).
- **Faint tails.** For 095 and 113, the reviewer judged the faint tails to be phone video
  processing, so the boxes stay as drafted.
- **Record and labels.**
  - Record: `data/manifests/eleven-v1-review1.json`. It keeps each AI suggestion next to the human
    decision.
  - Labels: `scripts/apply_eleven_review.py` builds `eleven-v1-review1`, 191 frames (156 training,
    35 validation).
- **Not done.** No second review was performed.

## Hugging Face

- Upload IMG_3783/3785/3787 to `raw/session-004/` (IMG_7807–7814 are already there,
  byte-identical), the eleven-v1 PNGs, the AI drafts, split JSON, recipe and an eleven-v1
  checksum ledger to the private `CourtRef/ece-253` dataset as one new commit on parent
  `a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7`.
- Verify by re-downloading at the new revision, record a release receipt, and update the pin
  only after verification.
- Pre-existing files are not modified, except the user-approved (2026-12-05) append-only edits
  that register IMG_3783/3785/3787 in session-004: `manifests/sessions.json`,
  `captures-2026-12-05.csv`/`.metadata.json`, the README session row plus an eleven-v1 section,
  and three `.gitattributes` LFS lines.
- **Published 2026-12-05** as HF commit `3857027f9eb8691ca0507b86fbd8ef5e1050725f` (parent
  `a10259f…`). Verification re-downloaded all 216 ledger files into an empty directory and checked
  their SHA-256. It also compared every parent file: only the five registry files changed and none
  was removed. Receipt: `data/manifests/eleven-v1-release.json`.
- **Pin held back.** `src/ece253/data.py` restores raw captures from the legacy paths in
  `pilot-videos.csv` / `captures-2026-11-17.csv` (`raw/pilot/…`, `raw/incoming/2026-11-17/…`).
  Those paths no longer exist after the teammate's sessions-v1 reorganisation (HF `5417fd47bb`),
  and `scripts/build_html_index.py` requires the pin to equal the seven100-v1 receipt. The pin
  moves once the sessions-v1 GitHub change (session-path manifests, builder lookup, receipt) is in
  the repository. Until then, eleven-v1 is fetched by its own receipt revision.

## Run once (after review)

- **Scope:** deblurring workspace only, plus the shared identity reference. The other members'
  workspaces are their own.
- **Procedure:** apply the locked train-sweep-v2 procedure unchanged (Phases A/B, eligibility,
  ranking, Phase C fusion, single validation run) to the expanded split. This is
  `train-sweep-v3`, a new folder with its own PLAN.md written before any v3 run, so v2 results
  stay intact.
- **Conditions:** the run depends on frozen thresholds (detector, threshold 0.0582 from the
  scoring record) and on the reviewed eleven-v1 labels.

## Report

- `reports/proposal/proposal.tex`: one paragraph in the evaluation section stating that the
  paired, frozen-detector evaluation follows two precedents:
  - DeblurGAN (Kupyn et al., CVPR 2018, §6.3), which runs YOLO on blurred and restored images;
  - UG² / UG²+ (CVPR workshop challenges), where restoration is a preprocessing step judged by
    a fixed recognizer.
- Add bib entries verified against the CVF / arXiv records.

## Not claimed

- Validation shares a recording session (session-004) with the new training clips.
- There is still no independent final test set.
