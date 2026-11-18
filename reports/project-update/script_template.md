# Speaker script — template

Numbers are {{placeholders}}; `add_notes.py` fills them from the same files as the
slides (evidence_manifest.json values for that slide) and writes `script.md` plus the
speaker notes. Edit the wording here, never the numbers in script.md.

## 0 — Cover
Hi, we're CourtRef: Yu-Shu, Chi-Han and Yuan Lin. Our project asks a simple question: can classical image preprocessing make a pickleball detector more robust when the footage is hard?

## 1 — Motivation: Three Failure Modes
These three frames come from our own night-time footage. On the left, floodlight glare washes the ball out. In the middle, a fast ball smears into a streak that no longer looks round. On the right, the ball's colour sits close to the court and the fence behind it. These are three different ways a small, fast ball disappears, so we don't expect one fix to cover all of them. Each failure mode needs its own correction.

## 2 — Study Design and Team
Our design is a paired comparison. We take exactly the same frame and either leave it unchanged, which we call identity, or run one preprocessing method. Both versions then go through the same frozen YOLO11n detector, with the same weights and settings. Because only the preprocessing changes, any difference in detections belongs to the method. Each of us owns one failure mode and two methods. Yu-Shu has MSR and Uformer for glare, Chi-Han has Wiener and Richardson–Lucy for blur, and Yuan Lin has CLAHE and decorrelation stretch for low contrast. Four of the six run today; Uformer and decorrelation are still being built.

## 3 — Data, Labels and Scoring Protocol
Our dataset, seven100-v1, has one hundred frames from seven videos. The ninety training frames come from our four original night recordings. The ten validation frames come from three newer clips in a separate session, so no session crosses the split. Chi-Han reviewed all one hundred labels and accepted them; a second review is still owed. We fixed the scoring rules before looking at any result. A detection counts if it overlaps a ball with an IoU of at least 0.5, one detection per ball. One confidence threshold, {{thr}}, was chosen on the unprocessed training frames and then frozen for every method. Because only one ball per frame is labelled, our precision is a lower bound.

## 4 — Illumination: MSR and Uformer
For glare I have two methods. MSR, multi-scale Retinex, treats the image as illumination times reflectance and removes the smooth, bright illumination at three fixed scales. My second method, Uformer, is a pretrained flare-removal network; it isn't implemented yet, so it has no scores. On the {{n}} training balls, MSR finds {{m}}, against {{i}} for the unprocessed frames. The chart shows why: it recovers {{g}} balls that identity missed, but loses {{l}}. It also keeps {{mk}} boxes instead of {{ik}}, so many of its extra boxes match no ball. On validation it finds {{mv}} of {{nv}}. These are untuned default settings, so tuning on the training frames comes next.

## 5 — Deblurring: Wiener and Richardson–Lucy
For motion blur, we model the streak as the sharp ball convolved with a linear-motion blur kernel, and we try to undo it: Wiener in one step, Richardson–Lucy iteratively. Our first default guessed a seven-pixel horizontal kernel, and both methods lost balls. So I ran a bounded sweep over kernel length, angle, lambda and iterations, on the training frames only, and picked the setting with the highest confidence times IoU, a rule we fixed before scoring. The strips show the original, the default, the selected setting with a star, and one extreme. With the best settings the gap closes on training frames: RL at forty-five degrees finds {{rm}} of {{n}} balls, the same as identity's {{im}}. Wiener's best, an eleven-pixel kernel, raises the score to {{ws}} against {{is}}, but it keeps {{wk}} boxes instead of {{ik}}, so it also adds false alarms. Each selected setting now runs once on the validation frames.

## 6 — Contrast: CLAHE and Decorrelation
For look-alike backgrounds, the goal is a bigger gap between the ball and what's behind it. CLAHE equalises lightness tile by tile, with a clip limit so it doesn't boost noise. My second method, decorrelation stretch, rotates the colours onto their principal axes, stretches them and rotates back; it isn't built yet. CLAHE turns out to be the gentlest method. Its precision stays at {{cp}}, close to identity's {{ip}}, while every other method drops to {{omax}} or lower. But it still finds fewer training balls, {{c}} against {{i}}, gaining {{g}} and losing {{l}}. On validation it finds {{cv}} against {{iv}}, a one-ball difference we can't read much into.

## 7 — Cross-Method Comparison
Putting the four running methods side by side: at the frozen threshold, none of them finds more training balls than the unprocessed frames. Identity's training recall is {{i}}, followed by CLAHE at {{c}}, RL at {{r}}, MSR at {{m}} and Wiener at {{w}}. When a method does find the ball, localisation is very good: the center error stays around two pixels. On validation the counts only range from {{vmin}} to {{vmax}} out of {{nv}} balls, which is too few to rank methods. So the honest summary is that, with default settings, preprocessing has not helped this detector yet.

## 8 — Limitations and Next Steps
A few limits apply to every number we showed. The labels have a single reviewer. Validation is only ten frames, and it changes the session, the resolution and the SDR-versus-HLG input all at once. Precision is a lower bound, and every parameter is still a default. Next, each owner runs a bounded parameter sweep on the training frames and freezes the choice before validation. Uformer and decorrelation get finished, then each method's adaptation. Finally, we add a second label review and a new held-out session as a real test set. Thank you, we're happy to take questions.

## 9 — Backup: Scoring Record
Only if asked: the threshold {{thr}} was chosen on the unprocessed training frames, where it gives an F1 of {{f1}}. All five runs share one code commit, model and detector settings, and an independent recount reproduced every count on the slide.
