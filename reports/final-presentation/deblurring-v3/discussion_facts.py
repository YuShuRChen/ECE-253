"""Facts for the Discussion page (deck page 10/10) on the 246 v3 training frames.

Uses only the stored v3 runs. Labels locate the ball for measurement; they never select a setting.

Per source:
  - YOLO input downscale (longer side / 1280; Ultralytics LetterBox, cv2.INTER_LINEAR);
  - ball long side and streak excess (label box long - short side), in source px and at YOLO input;
  - share of balls the original frame finds, by box aspect;
  - ball sharpness, restored / original, in the ball box +-50 %, measured two ways:
      1. mean Sobel gradient magnitude (3x3), at source resolution and after YOLO's input resize;
      2. variance of the Laplacian (3x3), at source resolution.

Run from the repository root:
    uv run --frozen python reports/final-presentation/deblurring-v3/discussion_facts.py
Writes discussion-facts.txt next to this file.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_examples as mx  # noqa: E402

IMGSZ = 1280
OUT = HERE / 'discussion-facts.txt'
BINS = ('<1.2', '1.2-1.5', '1.5-2', '>=2')


def region(shape, box, k):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    return (int(max(0, x0 - k * w)), int(max(0, y0 - k * h)),
            int(min(shape[1], x1 + k * w)), int(min(shape[0], y1 + k * h)))


def gray(img, r):
    x0, y0, x1, y1 = r
    return cv2.cvtColor(np.ascontiguousarray(img[y0:y1, x0:x1]), cv2.COLOR_RGB2GRAY).astype(np.float64)


def sobel(g):
    return float(np.hypot(cv2.Sobel(g, cv2.CV_64F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_64F, 0, 1, ksize=3)).mean())


def sobel_native(img, box):
    return sobel(gray(img, region(img.shape, box, 0.5)))


def lapvar_native(img, box):
    return float(cv2.Laplacian(gray(img, region(img.shape, box, 0.5)), cv2.CV_64F, ksize=3).var())


def sobel_at_input(img, box, scale):
    r = region(img.shape, box, 2.0)
    g = gray(img, r)
    small = cv2.resize(g, (max(1, round(g.shape[1] / scale)), max(1, round(g.shape[0] / scale))),
                       interpolation=cv2.INTER_LINEAR)
    x0, y0, x1, y1 = [(v - o) / scale for v, o in zip(box, (r[0], r[1], r[0], r[1]))]
    w, h = x1 - x0, y1 - y0
    c = small[int(max(0, y0 - h / 2)):int(min(small.shape[0], np.ceil(y1 + h / 2))),
              int(max(0, x0 - w / 2)):int(min(small.shape[1], np.ceil(x1 + w / 2)))]
    return sobel(c)


def summary(values):
    r = np.array(values, dtype=float)
    return (f'median {np.nanmedian(r):.2f}, IQR {np.nanpercentile(r, 25):.2f}-{np.nanpercentile(r, 75):.2f}, '
            f'>1 in {np.nanmean(r > 1):.0%}')


def main():
    thr = json.loads(mx.SCORING.read_text())['threshold']['value']
    runs = {t: mx.predictions(r or mx.IDENTITY) for t, r, _ in mx.TILES}
    rows = mx.outcomes({r or mx.IDENTITY: runs[t] for t, r, _ in mx.TILES}, thr)
    settings = [t for t, _, _ in mx.TILES[1:]]
    measures = {'Sobel, source resolution': sobel_native, 'Laplacian variance, source resolution': lapvar_native,
                'Sobel, YOLO input': None}
    stats = {}
    for frame, label, confs in rows:
        st = stats.setdefault(mx.source(frame), {
            'aspect': [], 'long': [], 'streak': [], 'found': {b: [] for b in BINS},
            'ratio': {m: {t: [] for t in settings} for m in measures}})
        box = label['objects'][0]['bbox_xyxy']
        w, h = box[2] - box[0], box[3] - box[1]
        base = mx.load_tile(None, frame, runs['original'])
        st['scale'] = scale = max(base.shape[:2]) / IMGSZ
        aspect = max(w, h) / min(w, h)
        st['aspect'].append(aspect)
        st['long'].append(max(w, h))
        st['streak'].append(max(w, h) - min(w, h))
        st['found'][BINS[int(aspect >= 1.2) + int(aspect >= 1.5) + int(aspect >= 2)]].append(confs[0] is not None)

        def measure(img, m):
            return sobel_at_input(img, box, scale) if measures[m] is None else measures[m](img, box)

        reference = {m: measure(base, m) for m in measures}
        for t, run, _ in mx.TILES[1:]:
            img = mx.load_tile(run, frame, runs[t])
            for m in measures:
                st['ratio'][m][t].append(measure(img, m) / reference[m] if reference[m] > 0 else np.nan)
    lines = []
    for src, st in stats.items():
        s = st['scale']
        lines += [f'== {src} ({mx.SOURCE_TEXT[src]}): {len(st["aspect"])} frames, YOLO input = source / {s:.2f}',
                  f'   ball long side: median {np.median(st["long"]):.1f} px source, '
                  f'{np.median(st["long"]) / s:.1f} px at YOLO input',
                  f'   streak excess (long - short): median {np.median(st["streak"]):.1f} px source, '
                  f'{np.median(st["streak"]) / s:.1f} px at YOLO input',
                  f'   box aspect: median {np.median(st["aspect"]):.2f}']
        for b in BINS:
            f = st['found'][b]
            if f:
                lines.append(f'   found by the original, aspect {b:7s}: {sum(f)}/{len(f)} ({np.mean(f):.0%})')
        for m in measures:
            for t in settings:
                lines.append(f'   restored / original, {m:37s}, {t:18s}: {summary(st["ratio"][m][t])}')
    text = '\n'.join(lines) + '\n'
    OUT.write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()
