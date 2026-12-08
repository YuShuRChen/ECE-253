# Precision reporting addition — December 6, 2026

During the fixed-method run, the user requested recall and precision because
removing wrong detections can also be useful. This adds reporting only. No
processing parameters, detector settings, operating threshold, approved boxes,
sample members or primary reference-matching rules change. The original plan
and its recorded hash remain unchanged.

For every arm, report matched approved references divided by all predictions
retained at confidence 0.25 as **precision against known references**. With the
currently recorded selected-reference coverage, this is a lower bound on
precision under the same box-matching convention. Unmatched predictions can
include real unannotated balls as well as background errors and duplicates.
Do not label their entire count verified false positives. Complete-frame
coverage requires a separate explicit human confirmation; no such confirmation
is inferred from the user's general interest in precision.

If the user confirms exhaustive coverage, record that confirmation separately
and distinguish the resulting precision claim from the earlier box-only review.
Artifact flags remain unreviewed unless separately confirmed. Precision on the
seven earlier exhaustive positive images is available as a separate cohort and
must not be pooled silently with the 72-frame selected-reference lower bound.
