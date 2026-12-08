# Artifact candidate discovery — 2026-12-05

Identify development examples where a visible ball and a plausible image-quality
problem coincide with difficulty for the frozen fine-tuned detector. Select
candidates before running restoration on them. Success after preprocessing is an
outcome to test, not a requirement for admitting an example.

## Discovery pool

Use the completed `all-frames-v1` archive. Inspect sessions 003/004, preserving
their existing unassigned split and original image bytes. The first diagnostic
pass selects the nearest decoded frame to each 0.5-second timestamp, plus the
three clip-overview frames at one-eighth, one-half and seven-eighths of each clip.
Deduplicate frame IDs. This is a discovery sample, not a replacement extraction;
retain every archived frame. Targeted neighboring-frame inspection may follow,
but record additions and their reasons. No frames from existing validation are
reassigned, and no new session is assigned to a split in this discovery task.

Process identity through the canonical shared pipeline and run the verified
fine-tuned `finetune-a-v1` detector: class 0 (`item`), image size 1280, confidence
floor 0.05, NMS IoU 0.7, max 100, CPU. Inspect predictions at the previously fixed
0.25 operating threshold. Checkpoint SHA-256:
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`.
No detector or preprocessing setting changes during selection.

## Candidate criteria

- The ball or its streak is identifiable at native resolution, preferably with
  neighboring frames supporting identity. A low-confidence box elsewhere in the
  image does not establish a ball detection, and an empty prediction list does
  not establish ball absence.
- Glare: haze, flare, a ghost or a bright-source veil affects the ball's local
  neighborhood. A distant lamp without local impairment is weak evidence.
- Motion blur: the ball has discernible directional spread or a streak, with a
  credible visible extent/midpoint. Separate ball motion from whole-frame shake.
- Low contrast: the ball blends with the local court, fence, clothing or shadow;
  record local appearance rather than assuming nighttime means low contrast.
- Baseline difficulty: no apparent overlapping ball prediction at 0.25, a
  low-confidence overlapping prediction, or visibly poor localization. Any
  visually proposed reference region is explicitly AI-proposed and unreviewed.
- Include easier detected controls and ambiguous/rejected examples. Avoid filling
  the shortlist with neighboring copies of a single event. Categories may overlap.
  Record recoverability concerns: saturation, occlusion, tiny scale and severe
  ambiguity can dominate the problem even when an artifact is present.

## Output and evaluation boundary

Save source IDs/timestamps/image hashes, complete baseline predictions, proposed
regions and issue descriptions, difficulty rationale, uncertainty and human-review
status. Build a report from those saved outputs with full frames, native crops
and baseline overlays. Proposed regions are inspection aids only and never enter
preprocessing or detector inference.

Do not create human-reviewed labels, calculate accuracy on AI proposals, or call
these cases established preprocessing improvements. Human review should confirm
ball boxes and issue flags before accuracy scoring under a separate dated plan.
Sessions 003/004 remain unassigned; inspected clips are recorded as exposed to
development discovery and cannot later be described as completely unseen.

For method development, compare original/standard/adapted processing on the same
reviewed targets and easy controls. Freeze settings before evaluation on separate
whole-session data. Keep unsuccessful cases in the comparison. In blur examples,
remember that restoring a streak to a compact ball can change box IoU even if the
center estimate improves; the existing protocol calls for center-based analysis
alongside the original streak-box metrics.
