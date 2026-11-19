# Speaker script — template

Numbers are {{placeholders}}; `add_notes.py` fills them from the same files as the
slides (evidence_manifest.json values for that slide) and writes `script.md` plus the
speaker notes. Edit the wording here, never the numbers in script.md.

## 0 — Cover
Hi, we're CourtRef: Yu-Shu, Chi-Han and Yuan Lin. Our project asks a simple question: can classical image preprocessing make a pickleball detector more robust when the footage is hard?

## 1 — Motivation: Three Failure Modes
These three frames come from our own night-time footage. On the left, floodlight glare washes the ball out. In the middle, a fast ball smears into a streak that no longer looks round. On the right, the ball's colour sits close to the court and the fence behind it. These are three different ways a small, fast ball disappears, so we don't expect one fix to cover all of them. Each failure mode needs its own correction. And the problem is real: even on these original frames, the off-the-shelf detector finds only {{o}} of {{n}} training balls.

## 2 — Study Design and Team
Our design is a paired comparison. We take exactly the same frame and either leave it unchanged, which we call identity, or run one preprocessing method. Both versions then go through the same frozen YOLO11n detector, with the same weights and settings. Because only the preprocessing changes, any difference in detections belongs to the method. Each of us owns one failure mode and two methods. Yu-Shu has MSR and Uformer for glare, Chi-Han has Wiener and Richardson–Lucy for blur, and Yuan Lin has CLAHE and decorrelation stretch for low contrast. MSR, Wiener, Richardson–Lucy and CLAHE run end to end; Uformer and decorrelation are in progress.

## 3 — Data, Labels and Scoring Protocol
Our dataset, seven100-v1, has one hundred frames from seven videos. The ninety training frames come from our four original night recordings. The ten validation frames come from three newer clips in a separate session, so no session crosses the split. Chi-Han reviewed all one hundred labels and accepted them; a second review is still owed. We fixed the scoring rules before looking at any result. A detection counts if it overlaps a ball with an IoU of at least 0.5, one detection per ball. One confidence threshold, {{thr}}, was chosen on the unprocessed training frames and then frozen for every method. Because only one ball per frame is labelled, our precision is a lower bound.

## 4 — Illumination: MSR and Uformer
For glare I have two methods. MSR, multi-scale Retinex, removes the smooth, bright illumination at three fixed scales; Uformer, a pretrained flare-removal network, is in progress. The strips show the original, the default, the best configuration with a star, and one extreme. I tried five MSR configurations plus one combination on the training frames and picked the one with the highest confidence times IoU. The best combines larger Gaussian scales with wider output percentiles: it recovers {{g}} balls, from {{d}} to {{b}} out of {{n}}, and cut the extra boxes from {{x0}} to {{x1}}. MSR still finds fewer balls than the original frame's {{o}}, so for glare the next step is Uformer and an adaptation that only touches the bright region.

## 5 — Deblurring: Wiener and Richardson–Lucy
For motion blur, we model the streak as the sharp ball convolved with a linear-motion blur kernel, and undo it: Wiener in one step, Richardson–Lucy iteratively. Our first default guessed a seven-pixel horizontal kernel, and both methods lost balls. So I swept kernel length, angle, lambda and iterations on the training frames and picked the configuration with the highest confidence times IoU. The strips show the original, the default, the best with a star, and one extreme. Tuning the kernel recovers {{rg}} balls for RL, from {{rd}} to {{rb}}, matching the original frame's {{o}}, and {{wg}} balls for Wiener, from {{wd}} to {{wb}}. RL's best also cuts the extra boxes from {{rx0}} to {{rx1}}. The next step is choosing the kernel per ball instead of one global guess.

## 6 — Contrast: CLAHE and Decorrelation
For look-alike backgrounds, the goal is a bigger gap between the ball and what's behind it. CLAHE equalises lightness tile by tile, with a clip limit so it doesn't boost noise; my second method, decorrelation stretch, is in progress. I tried six CLAHE configurations plus one combination on the training frames. The pattern is clear: the stronger the CLAHE, the more balls the detector misses, so the best configuration is the gentlest one, clip one with sixteen-by-sixteen tiles. It reaches the original frame's score, {{s}} against {{so}}, with as few extra boxes, {{x}} against {{xo}}, and finds {{b}} of {{n}} balls against {{o}}. It is also the only method whose best configuration holds up on the validation frames.

## 7 — Cross-Method Comparison
Putting all four running methods together tells one story. This chart splits our score into two parts: how many balls the detector finds, on the horizontal axis, and how good each detection is, on the vertical axis; the grey curves are equal scores. Each arrow goes from a method's default to its best configuration. Every arrow points right: tuning mainly recovers detections that preprocessing had lost, ending at {{dr}} of 90 balls, close to the original detector's {{do}}. Meanwhile, quality per detected ball barely moves, staying at {{qr}}. CLAHE's best lands almost exactly on the original frame. So the detector, not the image, appears to set the ceiling, and only CLAHE also holds up on the validation frames.

## 8 — Limitations and Next Steps
To wrap up: with the four implemented methods tuned, preprocessing alone does not reliably beat the original frames. The best configurations roughly match the original on the training frames, and most fall behind on validation. Our data also has room to improve: our labels were made in-house without a rigorous protocol, and one hundred frames from two sessions is a small dataset. So our next steps are three. First, a small-scale fine-tune of YOLO, to see whether preprocessing helps a detector that knows what a pickleball looks like. Second, finishing the two methods in progress, Uformer and colour decorrelation, and then trying further learning-based methods. Third, more data: more sessions, including daytime, labelled more carefully, with a new held-out test session. Thank you, we're happy to take questions.

## 9 — Backup: Scoring Record and Validation
Only if asked: the threshold {{thr}} was chosen on the unprocessed training frames, where it gives an F1 of {{f1}}. Each best configuration was chosen on the training frames and then run once on the ten validation frames. There, CLAHE shows no clear difference from the original, while MSR, RL and Wiener score lower; the deblurring kernels were tuned in 4K pixels, and validation is 1080p.
