# Speaker script — Keynote deck (project_update.pdf / project_update.pptx)

One section per slide of Yu-Shu's Keynote revision. Each header line is
`## N — Title | presenter | seconds`. Numbers are {{placeholders}} that
`make_keynote_pptx.py` fills from the result files; edit wording here only.

## 1 — Image Processing for Robust Pickleball Detection | to be assigned | 15
Hi, we're CourtRef: Yu-Shu, Chi-Han and Yuan Lin. Our project asks whether classical image processing can make a pickleball detector more robust on difficult night-time footage like this.

## 2 — Objective and Evaluation | to be assigned | 45
Our objective is to improve pickleball detection under glare, motion blur and low contrast. The design is a paired comparison: the same frame is either left unchanged or processed by one method, and both go through the same frozen YOLO detector, so any difference belongs to the method. We use three measures. Recall is the fraction of labelled balls detected. Mean IoU is how well the box overlaps the ball when it is found. And our selection score S is the mean of confidence times IoU across all frames, where a missed ball contributes zero.

## 3 — Artifact 1: glare and low light | to be assigned | 35
The first artifact is glare. Court lights create halos and uneven illumination, which lower the contrast between the ball and its background, can hide the ball, and add bright structures that distract the detector. We address it with two methods: multiscale Retinex, which normalises illumination over several spatial scales and is implemented, and Flare7K++ Uformer, a pretrained network that suppresses optical flare, which is in progress.

## 4 — Artifact 2: motion blur | to be assigned | 35
The second artifact is motion blur. A fast ball moves during the exposure and spreads into a streak, which weakens its boundary and changes its apparent shape, so the detector can miss it or draw a poor box. We test Wiener deconvolution, which reverses an assumed motion-blur kernel with regularisation to limit noise, and Richardson–Lucy deconvolution, which restores the image iteratively, where stopping early limits artifacts.

## 5 — Artifact 3: look-alike background | to be assigned | 35
The third artifact is a look-alike background. The yellow-green ball can blend into grass, court surfaces or clothing of a similar colour, and the weak contrast makes its boundary hard to find. We address it with luminance CLAHE, which raises local lightness contrast with a clip limit to restrain noise and is implemented, and regularised colour decorrelation, which expands weak colour differences while limiting extreme channel gain and colour shifts, and is in progress.

## 6 — Dataset | to be assigned | 40
Our dataset has one hundred frames from seven videos: ninety training frames from our four original recordings and ten validation frames from three newer clips in a separate session. All one hundred ball annotations were AI-assisted and reviewed by Chi-Han. Next, we plan to collect more independent day and night sessions, add difficult examples and ball-absent frames, keep a separate final test session, and consider the public Roboflow pickleball dataset.

## 7 — Preliminary Results: Glare/Low Light | Yu-Shu Chen | 60
For glare, MSR removes smooth, bright illumination at three Gaussian scales; Uformer is in progress. The strips show the original, the default, the best configuration with a star, and one extreme: MSR visibly softens the floodlight halo but adds noise in the dark sky. I tried five MSR configurations plus one combination on the training frames and kept the one with the highest S. The best uses larger scales and wider output percentiles: it lifts S from {{msd}} to {{msb}} and recovers {{mg}} balls, from {{md}} to {{mb}} of {{n}}, while cutting extra boxes from {{mx0}} to {{mx1}}. It still stays below the original frame's S of {{so}}.

## 8 — Preliminary Results: Motion Blur | Chi-Han Chiu | 60
For motion blur, we model the streak as the sharp ball convolved with a linear-motion kernel and undo it, with Wiener in one step and Richardson–Lucy iteratively. Our first guess, a seven-pixel horizontal kernel, lost balls, so I swept kernel length, angle, lambda and iterations on the training frames and kept the highest S. Tuning the kernel lifts S for both methods: Wiener from {{wsd}} to {{wsb}}, though with {{wx}} extra boxes, and Richardson–Lucy from {{rsd}} to {{rsb}}, the original frame's level, recovering {{rg}} balls to match the original's {{o}}. The next step is choosing the kernel for each ball instead of one global guess.

## 9 — Preliminary Results: Look-alike Background | Yuan Lin Huang | 60
For look-alike backgrounds, CLAHE equalises lightness tile by tile with a clip limit; colour decorrelation is in progress. Across six CLAHE configurations plus one combination, the pattern is clear: the stronger the CLAHE, the more balls the detector misses, so the best configuration is the gentlest, clip one with sixteen-by-sixteen tiles. It lifts S from {{csd}} to {{csb}}, level with the original frame's {{so}}, with as few extra boxes, {{cx}} against {{xo}}, and finds {{cb}} of {{n}} balls against {{o}}. It is also the only method whose best configuration holds up on the validation frames.

## 10 — Limitations and Next Steps | to be assigned | 55
To wrap up: with the four implemented methods tuned, current preprocessing has not shown a consistent improvement. The best configurations roughly match the original frames on training, and most fall behind on validation; the zero-shot detector does not appear to reward cleaner images. Our data can also improve: the labels were made in-house without a rigorous protocol, and one hundred frames from two sessions is small. So our next steps are three. First, a small-scale YOLO fine-tune, to see whether preprocessing helps a detector that knows the target. Second, finishing the two methods in progress, Uformer and colour decorrelation, and then trying further learning-based methods. Third, more and better-labelled data, with a new held-out test session. Thank you, we're happy to take questions.
