# Glare example and detected-ball control — 2026-12-05

Standard Uformer lowers the selected flare-region prediction below the operating
threshold while preserving the control-ball prediction, but the broad visible
flare remains. Standard MSR lowers that selected prediction further and changes
the image much more strongly. In the control image, however, MSR raises a similar
flare prediction above threshold and adds boxes on small ground objects. Both
adapted methods retain more original appearance and leave the selected G1 flare
prediction above threshold. These are observations on two unreviewed development
images, not detection-accuracy or restoration-quality measurements.

| Arm | G1 flare-region confidence | G1 region box ≥ 0.25 | E3 ball-region confidence | E3 flare-region confidence, post hoc | E3 full-frame boxes ≥ 0.25 |
|---|---:|---|---:|---:|---:|
| Original | 0.4523 | Yes | 0.7660 | 0.0625 | 1 |
| MSR | 0.1467 | No | 0.8012 | 0.4322 | 5 |
| Adapted MSR | 0.3744 | Yes | 0.7809 | 0.2015 | 1 |
| Uformer | 0.2450 | No | 0.7634 | No box ≥ 0.05 | 1 |
| Adapted Uformer | 0.3788 | Yes | 0.7648 | No box ≥ 0.05 | 1 |

Confidence is the highest saved prediction overlapping the proposed inspection
region; spatial overlap is not a reviewed object match. G1 is
`IMG_0529_f000120` (4.0 s); E3 is `IMG_0530_f000030` (1.0 s). Both are native
3840 × 2160 SDR views from session 003, whose split remains unassigned. The G1
flare and E3 ball regions were fixed in the preceding candidate shortlist. The
additional E3 flare region was inspected after observing MSR's extra boxes and
is explicitly recorded as post hoc. No parameter changed from those observations.

## Image changes and interpretation

MSR visibly strengthens edges, changes tones/colors, and amplifies texture/noise.
Its mean absolute encoded-RGB change across the full image is 73.632/255 for G1
and 59.035/255 for E3. Adapted MSR roughly halves those changes to 36.797 and
29.492. Its gentler control output retains the original number of boxes above
threshold, while its selected G1 flare prediction persists.

Uformer produces subtle changes: full-image mean absolute RGB differences are
0.243/255 and 0.372/255; in the proposed G1 flare region the difference is
2.011/255. Its flare prediction is 0.244965, only 0.005035 below the 0.25
threshold. The broad colored ray/haze is still visible. This threshold crossing
therefore does not establish successful or robust flare removal. The control
ball's color/visible extent looks similar, and its confidence changes little.

The input-derived protection mask is zero throughout both main inspection
regions. The adapted variants therefore use a 50/50 original/baseline blend
there. Both preserve the protected lamp cores exactly, and their outputs match
the declared blend with zero maximum pixel difference. Their higher G1 flare
confidence accompanies the return toward the original image appearance. This
adaptation limits a baseline's changes; it does not add a separate flare-removal
operation.

Following the extra MSR boxes in E3 reveals a flare-ray prediction and small
ground objects in the source images. These identities remain visual proposals,
not reviewed false-positive labels. Their appearance explains why retaining the
control ball alone is insufficient to judge a preprocessing method.

## Inspect the saved outputs

Open `runs/illumination/glare-pair-v1/index.html`. It contains all five outputs
for each image, selectable native-coordinate crops, recorded-box overlays,
absolute-difference views × 8, full-frame previews/native PNGs and protection
masks. It also includes the follow-up comparison of E3's flare region. Reference
crops/regions are used only after full-frame processing and detector inference.

[summary.csv](summary.csv) contains the main region/pixel diagnostics;
[measurements.json](measurements.json) includes all region-associated boxes,
runtime records and blend checks. [posthoc-inspection.json](posthoc-inspection.json)
records the additional control-flare region and its predictions across arms.
The exported `G1-comparison.jpg` and `E3-comparison.jpg` strips are in the run root.

## Verification and scope

The [plan](PLAN.md) preceded processing. The [run record](record.json) captures
input/recipe/code/config/model/output identities. All ten outputs passed checksum,
native-shape and shared-code/model/settings checks. Both freshly generated
original-image predictions reproduce the discovery baseline exactly, including
processed-image hashes, boxes, confidence values and class IDs. No method setting
or input split changed.

Uformer used the pinned Flare7K++ weights, native 512-pixel tiles with 64-pixel
overlap and actual MPS execution. Each standard/adapted pair shares its baseline
settings and weights. The fine-tuned YOLO checkpoint SHA-256 remains
`270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51`;
all arms use class 0, image size 1280, confidence floor 0.05, NMS IoU 0.7,
max 100 predictions and CPU detection. Single observed processing times are saved
for provenance and are not a repeated benchmark.

`run.py` uses the canonical processor/detector and refuses to overwrite an
experiment. `analyze.py` verifies outputs and computes diagnostics; `render.py`
reads saved results without running models. Regenerate the analysis/report with
the project environment and detector/illumination extras installed:

```sh
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/glare-pair-v1/analyze.py
uv run --frozen --extra detector --extra illumination python workspaces/illumination/experiments/glare-pair-v1/render.py
```

These selected frames have no new human-reviewed labels. No AP, recall,
precision, S, verified false-positive counts or generalization claims are
reported. The small visual differences from Uformer suggest investigating its
available context for this broad flare as a future development experiment;
these results do not identify a validated fix. Human review and separate frozen
whole-session data are still needed for accuracy evaluation.
