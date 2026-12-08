# Proposed artifact targets — 2026-12-05

The new footage provides clearer development targets than selecting detector
misses without checking what caused them. The saved shortlist contains **eight
candidate frames, four detected controls and four rejected examples**, selected
using original images, neighboring frames and the frozen fine-tuned YOLO only.
No preprocessing outcome was used to admit an example. All ball regions and
artifact identities are AI proposals awaiting human review.

Open `runs/illumination/artifact-candidates-v1/index.html` for native-coordinate
context crops, optional prediction overlays, full frames and temporal strips.
Its `survey.html` links all 280 initial survey frames. Nine targeted neighbors
were subsequently checked with the same detector, for 289 baseline predictions
across all 15 new clips. The complete 4,352-frame archive is preserved.

## Shortlist and priority

| ID | Frame | Proposed use | Saved baseline evidence |
|---|---|---|---|
| G1 | IMG_0529_f000120 | First glare target: suppress an apparent flare distraction | Box on green spectral flare section, confidence 0.4523 |
| G2 | IMG_0531_f000090 | Similar glare distraction in another clip | Box on a similar flare section, confidence 0.4469 |
| B1 | IMG_7810_f000090 | First blur target: long horizontal ball streak | No prediction in the proposed target region at the 0.05 floor |
| B2 | IMG_0530_f000015 | Blur with possible veiling haze | Prediction on the streak, confidence 0.0669 |
| B3 | IMG_0528_f000240 | Oblique far-ball streak | Prediction on the streak, confidence 0.1450 |
| B4 | IMG_7812_f000165 | Lower-priority blur/possible occlusion case | Prediction near the streak, confidence 0.0849 |
| C1 | IMG_7814_f000195 | Provisional local-contrast/small-ball target | No prediction in the proposed region over the pale net apron |
| M1 | IMG_7810_f000091 | Mixed blur/glare; inspect localization | Short-section prediction, confidence 0.2966; not a thresholded miss |

The operating confidence threshold remains **0.25**. A box center inside a broad
inspection region is only a spatial diagnostic. It is not a reviewed match, and
an empty region is not a scored false negative. G1/G2 are proposed artifact
distractions, not reviewed false positives or ball-absent frames. Their similar
light/camera arrangement belongs to one visit. B1/M1 are neighboring frames of
one event and must not be counted as independent events.

C1 needs particular care: the ball moves across neighboring frames, but small
scale and net/background structure may explain its weak detection alongside
local contrast. It is not a clean example of underexposure. The discovery sample
does not yet establish a reviewed low-contrast-only subset.

## Controls and exclusions

The four controls deliberately include a clear nearby ball (E1, confidence
0.8055), an already detected long streak (E2, 0.5882), a detected ball in the hazy
scene (E3, 0.7660), and a pale detected streak against the bright court (E4,
0.7645). These show why visual artifact severity alone does not establish a
detector failure. Enhancement should preserve their useful ball information.

R1 rejects a stationary background light beside a paddle that resembles a white
ball in one frame. R2 leaves a ground sliver unidentified instead of assuming an
empty prediction list means a missed ball. R3 has camera shake without a reliable
ball target. R4 follows the B1/M1 streak into a bright background region where
its visible extent is ambiguous. None becomes a reviewed negative automatically.

## What makes a useful candidate

A person should be able to locate the visible ball or streak, ideally supported
by neighboring frames. The relevant degradation should affect its local region:
directional spread for blur, veiling/flare overlap for glare, or similarity to the
immediate background for contrast. Nighttime, a distant lamp or a low global
confidence score is insufficient. Record competing causes such as tiny size,
occlusion, saturation and shake, rather than attributing every failure to the
chosen method's task.

Choose targets before inspecting which processed version wins. Improvement is
the question to test, not an admission criterion. Keep failed processing cases,
easy controls and repeated-event identities. The current ten reviewed validation
frames remain useful for pipeline checks, but their issue fields are all
unreviewed, they come from one visit and they have already been used in
development comparisons. They do not form a reviewed three-artifact benchmark.

## Work on the image, then test the detector

Start illumination inspection with G1 and control E3. Check whether Uformer
actually reduces the spectral flare and whether MSR changes the surrounding
contrast while retaining the ball's color, edge and visible extent. Compare the
standard and highlight-protected outputs on the same full frames. The restoration
uses native 512-pixel tiles; if a broad flare barely changes, investigating its
available spatial context is a development hypothesis, not an established fix.
Do not supply the proposed inspection crops or boxes to preprocessing.

For blur, start with B1/B2 and detected control E2. Inspect whether a restoration
reduces directional spread without inventing edges or amplifying fence/net
texture. For contrast, first review C1 against E4 to determine whether local
separation or image scale is the more plausible limitation. These are proposed
next comparisons; no new method or parameter change is implemented here.

After human confirmation of ball extent and issue tags, compare the original and
processed full frames with the same detector/settings. Inspect correct ball
localization, artifact distractions and retention of existing detections, rather
than rewarding confidence alone. For blur, report center localization alongside
box overlap: a compact restored ball and its original streak can have different
box extents. Accuracy scoring requires a new reviewed label record and dated
evaluation plan.

## Provenance and reproduction

[PLAN.md](PLAN.md) records the discovery criteria. [additions.json](additions.json)
records the nine follow-up inputs and their reasons before inference.
[shortlist.json](shortlist.json) is the canonical, unreviewed curation record;
its broad regions are inspection aids, never ground-truth boxes.
[inspection-record.json](inspection-record.json) records successful checksum,
native-shape, paired-code/model/settings and split checks for all 289 frames.

The detector is the verified shared `finetune-a-v1` YOLO11n, checkpoint SHA-256
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`:
class 0, image size 1280, floor 0.05, NMS IoU 0.7, max 100, CPU. `scan.py` and
`followup.py` call the canonical shared identity processor and detector. Original
archive files and converted HLG RGB views are unchanged. Full predictions and
processing snapshots remain under the ignored `runs/` directory.

`survey.py` and `render.py` consume saved outputs without model execution. With
the project environment and detector dependencies installed, regenerate the
shortlist report using:

```sh
uv run --frozen --extra detector python workspaces/illumination/experiments/artifact-candidates-v1/render.py
```

Sessions 003/004 retain their unassigned split. This task records their exposure
to development discovery without choosing a final test split. Future final
evaluation should use a separately frozen whole-session population and must not
describe these inspected clips as completely unseen. No source video, frame,
existing label, detector checkpoint or prior experiment is modified.
