# Rochester download and suitability audit

Checked December 11, 2026. Both public example files linked by
[TrackNet-Pickleball](https://github.com/AndrewDettor/TrackNet-Pickleball)
were downloaded successfully. The initial audit below preceded inference.
The subsequent sampled comparison is specified in [PLAN.md](PLAN.md); its
verified standalone results are written to `RESULTS.md` and `summary.csv`.
The later [common-center rescore](../common-center-v1/README.md) now appears in
the report PDF alongside the preserved Roboflow IoU/AP results. The frozen
standalone Rochester records below remain unchanged.

## Downloaded files

Original files remain in ignored `data/external/rochester-tracknet-v1/`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `InPlayBalls_54min_vid.mp4` | 437,921,818 | `4d7f11f63c98add307df1da88c5cca5d5b3df71e9c42cb290ea483a846c1431e` |
| `InPlayBalls_54min_vid_labels.csv` | 249,797 | `ce46dbf0ddb88e26edd06d766db3b2fc44fb1deb928bb84c2143c4663ddb93c2` |

Video: [publisher Drive link](https://drive.google.com/file/d/1_IttM4H7DOy-TL_xemQOnQhvGvwnt7TG/view).
Labels: [publisher Drive link](https://drive.google.com/file/d/198jLZ56IMKi0wlC45YRw_Suvx_nklPa9/view).
The normal Drive download flow worked for the CSV. The browser blocked the large
video download after Drive's size-based scan notice; a public, unauthenticated
download from the same file ID succeeded using the standard download endpoint.
No alternate credentials were used.

The downloaded video is 1920 x 1080, **30 fps**, 427.022 seconds, with exactly
12,810 decoded frames. Despite its filename, this is the trimmed seven-minute
sequence, not the complete 54-minute match. The university page's 60 fps
description does not describe this file's actual frame rate.

## Annotation contract and inspection

The CSV has exactly one row per frame, contiguous zero-based frame IDs, columns
`Frame,Ball,x,y`, normalized center coordinates for `Ball=1`, and `(-1,-1)` for
`Ball=0`. Coordinate and presence invariants passed for every row. There are no
bounding boxes. Convert centers using `(x * 1920, y * 1080)`; do not invent boxes
and report IoU or box AP against them.

Use only **frames 0 through 11,999**, matching the authors' evaluation notebook
at upstream revision `6c15f954df708d9f153abdc25a4a4ec34d3b5386`. This region has
10,463 rows marked present and 1,537 marked absent. Frame 12,000 is marked present;
all 809 later rows are marked absent, but the authors describe only the first
12,000 frames as labeled. The entire tail is excluded; it is not a set of
verified negative frames.

The audit decodes the complete video and saves 18 inspection frames selected
without model predictions: 12 marked present across the first 12,000 frames,
three marked absent, and three tail examples. Three contact sheets were visually
reviewed. Eleven of the 12 in-range present samples show a ball near the supplied
center; frame 1,000 is an ambiguous top-edge case (`y=0.001`). These checks support
the coordinate conversion and broad alignment, but do not certify all labels or
exhaustive full-frame coverage. The scenes show daylight, strong court shadows,
and some motion blur; they do not establish a nighttime glare/low-light test.

`audit.py` produces the ignored data-folder `audit.json`, sample PNGs and contact
sheets. `audit-record.json` retains compact file identities, counts, inspection
sample hashes and the manual inspection record in source control; coordinates
remain in the ignored data-folder audit. Repeat from the project root with the existing environment:

```sh
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/rochester/audit.py
```

## Suitability for a comparison

Technically suitable for a **separate center-location comparison**, retaining
the source resolution and fixed preprocessing/detector settings. A deterministic
uniform sample can limit computation; freeze its frame IDs and scoring contract
before inference. It should remain an additional cohort alongside the existing
Roboflow comparison, with no training or tuning on these frames.

The authors' notebook sets distance tolerance to `0.0075 * image_diagonal`, or
16.52 pixels here. This is a defensible published tolerance to specify before
running. Define in advance how YOLO's multiple boxes become a ball-location
prediction, how wrong locations count as misses, and how false alarms are
reported. Do not copy their recall formula unchanged: it excludes their
wrong-location `FP1` category from the recall denominator. For target recall,
every visible reference remains in the denominator, including wrong-location
predictions. No box IoU, AP50, or confidence-times-IoU score is available from
these point labels.

This is one match with many adjacent frames, not thousands of independent
recording sessions. Avoid frame-independent confidence claims or pooling these
numbers with our smartphone or Roboflow box metrics.

No explicit license file was present in the pinned upstream repository tree,
and no dataset reuse license was found in the inspected documentation. Public
access is verified; redistribution permission is not established. Keep the
payload local, cite the authors and link their download files; do not mirror it
to GitHub or Hugging Face without clarifying permission.

## Reproduce the sampled comparison

The frozen selection is one native frame per second: `range(0,12000,30)`,
400 frames containing 359 publisher-visible targets and 41 publisher-absent
frames. Every one of the 15 earlier method configurations uses the same
fine-tuned detector. The primary prediction is selected by confidence alone;
wrong locations remain misses. See the plan for the complete metric contract.

From the project root, with the pinned downloaded files and existing model
weights installed:

```sh
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/rochester/compare.py prepare
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/rochester/compare.py run
uv run --frozen --extra detector --extra illumination python \
  reports/final-report/external-evaluation/rochester/report.py
```

Preparation refuses an existing sample directory. The runner can resume batches
whose saved records match the same frozen source/configuration identities; it
refuses an incomplete batch or a completed experiment. It never overwrites an
earlier experiment. The final command recomputes the point scores and paired
changes from saved predictions, checks method/model identities and saved source
snapshots, and rehashes the retained example images, without inference.

All predictions and per-frame scores remain under
`runs/external/rochester-1fps-finetuned-v1/`. Generated non-example PNGs are
verified and then removed to control disk use. Their checksums and original
processing records remain saved; the post-hoc verifier cannot rehash images
that were pruned. Original video, labels and sampled input frames are preserved.
