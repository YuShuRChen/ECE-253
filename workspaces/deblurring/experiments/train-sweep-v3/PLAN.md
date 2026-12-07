# train-sweep-v3 — the locked v2 procedure on the expanded split (plan dated 2026-12-05, before any v3 run)

Owner workspace: deblurring (Chi-Han Chiu). This applies [train-sweep-v2/PLAN.md](../train-sweep-v2/PLAN.md)
unchanged to a larger training and validation set. The data plan is
`docs/plans/2026-12-05-expand-eleven-clips.md`. Any change after the first v3 run needs a new,
dated plan.

## Preconditions (nothing runs before all three hold)

1. ~~Chi-Han has reviewed the eleven-v1 AI drafts, and the decisions are in a tracked review record
   (`data/manifests/eleven-v1-review1.json`). Only frames with reviewed labels are scored (AI.md).~~
   Done 2026-12-05. An AI second pass prefilled suggestions; Chi-Han decided every frame:
   - 187 accepted unchanged and 4 corrected (orders 010, 012, 160, 193);
   - 2 excluded for a ball cut by the frame edge (orders 071, 114);
   - order 160's draft box was on the paddle grip and now marks the in-flight ball.

   `scripts/apply_eleven_review.py` builds `eleven-v1-review1` (191 frames: 156 training,
   35 validation). The labels' SHA-256 is in the record.
2. ~~The recording session of IMG_3783/3785/3787 is decided.~~ Decided 2026-12-05: the user
   confirmed they were recorded on the same visit as IMG_7807–7814, so all eleven are session-004.
   The new validation clips are not session-independent from the new training clips, and the report
   must say so.
3. ~~eleven-v1 is uploaded to `CourtRef/ece-253` and verified.~~ Done 2026-12-05: HF commit
   `3857027f9eb8691ca0507b86fbd8ef5e1050725f`, receipt `data/manifests/eleven-v1-release.json`.
   `configs/storage.json` is not moved yet, because the restore code still uses the raw paths from
   before sessions-v1. The run reads eleven-v1 at the receipt revision.

## Data

| Split | Source | Frames | Format |
|---|---|---:|---|
| Training | seven100-v1-review1, orders 001–090 | 90 | 3840×2160 SDR (session-001) |
| Training | eleven-v1-review1, IMG_7807–7814 | 156 (158 drafts; 2 excluded in review) | 1920×1080 HLG, fixed SDR conversion (session-004) |
| Validation | seven100-v1-review1, orders 091–100 | 10 | 1920×1080 HLG (session-002) |
| Validation | eleven-v1-review1, IMG_3783/3785/3787 | 35 (none excluded in review) | 1920×1080 HLG, fixed SDR conversion (session-004, shared with training) |

- Frames that the review rejects are dropped, and the count is reported.
- Boxes changed in review are used as reviewed.
- Every eleven-v1 frame has exactly one clearly identifiable ball. Frames with no ball, a possible
  second ball, a static ball, camera motion, or an unresolved target were excluded before drafting.
  `data/annotations/eleven-v1/excluded.json` lists each one with its reason.

## Data use and disclosure

- **Selection uses only the training frames** (90 + reviewed eleven-v1 training).
- **The 10 old validation frames have been scored twice already** (v1 and v2), and their outputs
  were inspected. Results on them are descriptive.
- **The new validation frames have not been scored by any method.** They are run once, after every
  v3 choice is frozen, and nothing changes after that.
- Validation is reported three ways: new frames alone (the first look), old 10 alone, and all
  frames combined.
- Labels never reach a preprocessing function. The elongated subset is defined from reviewed label
  boxes and is used for reporting only.

## Procedure (identical to v2)

- **Fixed settings:**
  - Detector: frozen YOLO11n, `configs/detector.yaml`.
  - Score threshold: frozen at 0.0582. It is not re-tuned on the new data.
  - Metric: S as defined in `EVALUATION_PLAN_ADDENDUM_2.md`.
- **Settings:** the same `train-sweep-v2/configs` files, copied unchanged.
  - Phase A: 12 settings.
  - References: identity, v1 `wiener-length11`, v1 `rl-angle45`.
  - Phase B: 4 ROI settings derived from the Phase-A ★s.
  - Phase C: fusion of original-frame and ★ detections. It is reported separately and cannot be ★.
- **Eligibility:** kept boxes at the frozen threshold ≤ 1.5 × identity's kept boxes on the v3
  training set.
- **Ranking:** eligible settings by S. Ties go to more balls matched, then fewer kept boxes, then
  closeness to the v1 default.
- **No-deblurring rule:** if no eligible setting has S above identity, that backend's decision is
  "no deblurring". Its ★ is still validated and reported.

## Reproduction check (before any v3 result is read)

`methods.py`, the configs and the detector are unchanged since v2. Every setting's metrics on the 90
seven100 training frames must therefore equal its row in `train-sweep-v2/train-results.csv`, and
identity and both v2 ★s must equal the v2 validation rows on the old 10 frames. On any mismatch,
stop and investigate.

## Code changes needed (after review, before any run)

- Load the reviewed eleven-v1 labels next to seven100-v1-review1 in the label loader used by
  `analysis.best_settings.labels_by_split`, keyed by frame_id.
- Copy `train-sweep-v2/sweep.py` to this folder and change only the paths and run prefixes. Keep
  the validation-once guard.
- Add a test that the loader returns 90 + reviewed eleven-v1 training frames, with no frame_id or
  video shared across splits. The only session shared across splits is session-004; the test
  asserts exactly that, so any other overlap fails.
- `workspaces/deblurring/methods.py` does not change.

**As implemented (2026-12-05, before any v3 run was scored).**

- The combined loader lives in this folder's `sweep.py`. The shared `analysis/best_settings.py`
  is not changed, because the other workspaces also use its `labels_by_split`.
- The loader refuses label files whose SHA-256 differs from their review record.
- `sweep.py prepare` writes the frame lists (`data/frames/train-sweep-v3/`, every reviewed frame,
  no label fields) and copies the v2 Phase A and reference configs byte for byte.
- Beyond paths and run prefixes, the copy has three changes:
  - the reproduction check reads the train-sweep-v2 tables;
  - the breakdown tables (`*-by-source.csv`, `validation-results-by-subset.csv`) are new;
  - `validate` also runs any v2 ★ that is not a v3 ★, for the old-10 reproduction check only. Its
    rows are labelled as such.
- `test_sweep_v3.py` holds the loader test and a frame-list test.

**Post-hoc amendment (2026-12-05, after the validation run was seen).** Chi-Han Chiu dropped three
new validation frames from the reported tables: orders 183–185, where the ball rolls on the court
and its box is at most 8×7 px. Details:

- The frames and the reason are in `posthoc-exclusions.json`.
- `posthoc.py` re-scores the stored validation detections without them and writes
  `validation-results*-posthoc.csv`.
- Unchanged: the labels, training, the frozen ★s and the locked validation tables.
- The README reports the 32-frame tables and states that the choice is post-hoc.

## Reporting

- **Per setting:** everything train-sweep-v2 reports, failures included. That is S, ΔS against
  identity with a paired 95 % bootstrap CI (seed 253), balls matched, kept boxes, detections at any
  confidence, mean confidence, mean IoU, frames better or worse, and preprocessing time.
- **Breakdowns:** the same numbers per source (seven100 training / eleven-v1 training; old / new
  validation) and per validation clip, because the sources differ in resolution and capture.
- **Elongated subset:** report it (long / short ≥ 1.5, counted after review).

## Runs and budget

- Run folders:
  - settings: `runs/deblurring/sweep-v3-<setting>`, with `-val` for validation;
  - identity: `runs/shared/deblur-v3-identity` (and `-val`).
- Budget: the expanded training set has 248 frames before review, against 90 in v2. The added frames
  are 1080p, so per-frame time should be lower than at 4K. `[UNVERIFIED estimate — not measured]`
- Do not edit any snapshot-hashed file while runs are in progress.

## Limits

- **Correlated frames.** One clip contributes many frames, and the bootstrap resamples frames, not
  clips. The new training and validation clips come from one recording visit (session-004,
  confirmed by the user on 2026-12-05).
- **Selection.**
  - The eleven-v1 frames were selected and drafted by AI visual inspection and reviewed by one
    person.
  - Single-ball frames with a moving, visible ball are over-represented by design.
- **No test set.** There is still no independent test set.
