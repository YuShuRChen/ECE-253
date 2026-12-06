"""Deblurring v3 slide: example crops, original vs full-strength vs ★ for both backends.

Columns: original | v1 full-strength setting (whole frame) | v3 ★ (blend + ROI), per backend.
Frame choice is a fixed rule, set before any crop was looked at: among the 246 v3 training frames,
per source (seven100 4K / eleven-v1 1080p), the frame whose reviewed ball box is most elongated
(long / short side); ties go to the larger box, then to the frame_id.

Images and detections come from the stored v3 runs (each image's SHA-256 is checked against the
run's predictions.json). Nothing is re-processed and no detector is run.

    uv run --frozen python reports/final-presentation/deblurring-v3/make_examples.py

Writes deblurring-v3-examples.png next to this file.
"""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

from ece253.evaluation import match_frame  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FRAMES = ROOT / 'data/frames/train-sweep-v3/frames-train.json'
LABELS = [ROOT / 'data/annotations/seven100-v1-review1/labels.json',
          ROOT / 'data/annotations/eleven-v1-review1/labels.json']
SCORING = ROOT / 'results/seven100-v1-review1/scoring-record.json'
BG, INK, GRAY, GOLD = '#F6F1E7', '#1F2A44', '#6B7280', '#B8860B'
# (column title, run folder or None for the original frame, is ★)
TILES = [('original', None, False),
         ('Wiener v1, s = 1', 'runs/deblurring/sweep-v3-v1-wiener-length11', False),
         ('Wiener ★, s = 0.5', 'runs/deblurring/sweep-v3-wiener-l11-lam0p1-s0p5-roi', True),
         ('RL v1, s = 1', 'runs/deblurring/sweep-v3-v1-rl-angle45', False),
         ('RL ★, s = 0.25', 'runs/deblurring/sweep-v3-rl-l7-s0p25-roi', True)]
IDENTITY = 'runs/shared/deblur-v3-identity'


def choose_frames():
    frames = json.loads(FRAMES.read_text())['frames']
    labels = {f['frame_id']: f for p in LABELS for f in json.loads(p.read_text())['frames']}
    best = {}
    for f in frames:
        lab = labels[f['frame_id']]
        assert lab['split'] == 'train' and len(lab['objects']) == 1
        x0, y0, x1, y1 = lab['objects'][0]['bbox_xyxy']
        w, h = x1 - x0, y1 - y0
        source = 'seven100' if 'seven100-v1' in f['path'] else 'eleven-v1'
        key = (max(w, h) / min(w, h), w * h, f['frame_id'])
        if source not in best or key > best[source][0]:
            best[source] = (key, f, lab)
    return [best['seven100'][1:], best['eleven-v1'][1:]]


def predictions(run):
    p = json.loads((ROOT / run / 'predictions.json').read_text())
    return {f['frame_id']: f for f in p['frames']}


def load_tile(run, frame, preds):
    fid = frame['frame_id']
    path = ROOT / (run or IDENTITY) / f'{fid}.png'
    if not path.exists() and run is None:
        path = ROOT / frame['path']
    data = path.read_bytes()
    if run is not None:
        assert hashlib.sha256(data).hexdigest() == preds[fid]['processed_sha256'], f'hash mismatch {path}'
    return np.asarray(Image.open(path).convert('RGB'))


def crop_box(shape, box):
    height, width = shape[:2]
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cw = max(4 * max(x1 - x0, y1 - y0), 64 * width / 1920)
    ch = cw * 3 / 4
    left = int(round(min(max(cx - cw / 2, 0), width - cw)))
    top = int(round(min(max(cy - ch / 2, 0), height - ch)))
    return left, top, int(round(cw)), int(round(ch))


def main():
    thr = json.loads(SCORING.read_text())['threshold']['value']
    chosen = choose_frames()
    runs = {run or IDENTITY: predictions(run or IDENTITY) for _, run, _ in TILES}
    fig, axes = plt.subplots(len(chosen), len(TILES), figsize=(7.0, 3.15), gridspec_kw={'hspace': 0.34, 'wspace': 0.05})
    fig.patch.set_facecolor(BG)
    report, drawn = [], set()
    for r, (frame, lab) in enumerate(chosen):
        fid, ref = frame['frame_id'], lab['objects'][0]['bbox_xyxy']
        base = load_tile(None, frame, runs[IDENTITY])
        left, top, cw, ch = crop_box(base.shape, ref)
        for c, (title, run, star) in enumerate(TILES):
            ax = axes[r, c]
            img = base if run is None else load_tile(run, frame, runs[run])
            pf = runs[run or IDENTITY][fid]
            boxes, conf = pf['boxes_xyxy'], pf['confidence']
            kept, matches = match_frame(boxes, conf, [ref], min_confidence=thr)
            ax.imshow(img[top:top + ch, left:left + cw], interpolation='bilinear')
            ax.add_patch(Rectangle((ref[0] - left, ref[1] - top), ref[2] - ref[0], ref[3] - ref[1],
                                   fill=False, ec='white', lw=1, ls=(0, (2, 2))))
            hit = {i for i, _, _ in matches}
            for i, (b, s) in enumerate(zip(boxes, conf)):
                if s >= thr and b[2] > left and b[0] < left + cw and b[3] > top and b[1] < top + ch:
                    drawn.add('hit' if i in hit else 'other')
                    ax.add_patch(Rectangle((b[0] - left, b[1] - top), b[2] - b[0], b[3] - b[1], fill=False,
                                           ec='#F2C14E' if i in hit else '#EF4444', lw=1.6))
            if matches:
                i, _, iou = matches[0]
                status = f'found · conf {conf[i]:.2f}'
            else:
                status = 'missed'
            diff = float(np.abs(img[top:top + ch, left:left + cw].astype(int)
                                - base[top:top + ch, left:left + cw].astype(int)).mean())
            report.append((fid, title, status, len(kept), round(diff, 2)))
            ax.set_xticks([]); ax.set_yticks([])
            for side in ax.spines.values():
                side.set_edgecolor(GOLD if star else '#D9D0BE'); side.set_linewidth(2.2 if star else 0.8)
            ax.set_xlabel(status, fontsize=7.5, color=INK, labelpad=2)
            if r == 0:  # column titles once, on the top row
                ax.set_title(title, fontsize=8.5, color=GOLD if star else GRAY, pad=3,
                             weight='bold' if star else 'normal')
        src = ('4K SDR · session-001' if 'seven100' in frame['path'] else '1080p HLG → SDR · session-004')
        x0, y0, x1, y1 = ref
        axes[r, 0].text(0, 1.27 if r == 0 else 1.04, f'{fid}  ({src}; ball box {x1 - x0}×{y1 - y0} px)',
                        transform=axes[r, 0].transAxes, fontsize=8, color=INK, weight='bold', ha='left', va='bottom')
    legend = ['dashed = reviewed ball box'] + (['gold box = detection on the ball'] if 'hit' in drawn else []) \
        + (['red = other detection'] if 'other' in drawn else []) \
        + ['frames: most elongated ball box per source (training)']
    fig.text(0.125, 0.02, ' · '.join(legend), fontsize=6.5, color=GRAY, ha='left', va='bottom')
    out = HERE / 'deblurring-v3-examples.png'
    fig.savefig(out, dpi=300, bbox_inches='tight', facecolor=BG)
    plt.close(fig)
    print('wrote', out.relative_to(ROOT))
    for row in report:
        print(*row, sep='  |  ')


if __name__ == '__main__':
    plt.rcParams['font.family'] = ['Helvetica', 'DejaVu Sans']
    main()
