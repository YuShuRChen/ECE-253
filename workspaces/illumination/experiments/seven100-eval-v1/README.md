# seven100-eval-v1 — MSR vs identity on reviewed labels

Owner: Yu-Shu Chen. `summary.csv` holds this workspace's rows (plus identity), copied
from the shared scoring in [`results/seven100-v1-review1/`](../../../../results/seven100-v1-review1/README.md),
whose README describes the labels, the frozen threshold, the paired checks and the
independent recount. Written by `scripts/score_seven100.py --batch seven100-diag-v2`.

Settings are the committed fixed defaults, untuned. Validation has 10 balls and
cannot rank methods. Uformer, this workspaces second method, is not implemented yet and has no scores.
