"""Deblurring v3 slide: example crops, original vs full-strength vs ★ for both backends.

Columns: original | v1 full-strength setting (whole frame) | v3 ★ (blend + ROI), per backend.
The examples show where deblurring helped. They were picked after the results were known (2026-12-06,
replacing a "most elongated ball" rule whose two frames were missed by every setting), by this rule
over the 246 v3 training frames:
1. missed by the original frame, found by the most settings (ties: highest confidence, then frame_id);
2. on the other source, found by the original, the largest confidence gain of a ★ (ties: frame_id).
Because these frames are picked for gains, each column title also gives the setting's counts over all
246 frames: balls found that the original misses (+) and balls the original finds that it loses (−).

Images and detections come from the stored v3 runs (each image's SHA-256 is checked against the
run's predictions.json). Nothing is re-processed and no detector is run.

The runs are local only (not in Git or on HF), so the default mode also saves the ten crops and
everything drawn on them to example-crops/ (tracked, with SHA-256 values). --from-crops redraws the
same figure from those files alone, without the runs.

    uv run --frozen python reports/final-presentation/deblurring-v3/make_examples.py [--from-crops]

Writes deblurring-v3-examples.png next to this file (and, without --from-crops, example-crops/).
"""
import hashlib
import json
import sys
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
TONE = {'better': '#15803D', 'worse': '#B91C1C', 'same': INK}
# (column title, run folder or None for the original frame, is ★)
TILES = [('original', None, False),
         ('Wiener v1, s = 1', 'runs/deblurring/sweep-v3-v1-wiener-length11', False),
         ('Wiener ★, s = 0.5', 'runs/deblurring/sweep-v3-wiener-l11-lam0p1-s0p5-roi', True),
         ('RL v1, s = 1', 'runs/deblurring/sweep-v3-v1-rl-angle45', False),
         ('RL ★, s = 0.25', 'runs/deblurring/sweep-v3-rl-l7-s0p25-roi', True)]
IDENTITY = 'runs/shared/deblur-v3-identity'
CROPS = HERE / 'example-crops'
SOURCE_TEXT = {'seven100': '4K', 'eleven-v1': '1080p'}


def source(frame):
    return 'seven100' if 'seven100-v1' in frame['path'] else 'eleven-v1'


def predictions(run):
    p = json.loads((ROOT / run / 'predictions.json').read_text())
    return {f['frame_id']: f for f in p['frames']}


def ball_conf(pf, ref, thr):
    """Confidence of the detection matched to the reviewed ball, or None if the ball is missed."""
    _, matches = match_frame(pf['boxes_xyxy'], pf['confidence'], [ref], min_confidence=thr)
    return pf['confidence'][matches[0][0]] if matches else None


def outcomes(runs, thr):
    """[(frame, label, [ball confidence per tile])] for every training frame."""
    frames = json.loads(FRAMES.read_text())['frames']
    labels = {f['frame_id']: f for p in LABELS for f in json.loads(p.read_text())['frames']}
    out = []
    for f in frames:
        lab = labels[f['frame_id']]
        assert lab['split'] == 'train' and len(lab['objects']) == 1
        ref = lab['objects'][0]['bbox_xyxy']
        out.append((f, lab, [ball_conf(runs[run or IDENTITY][f['frame_id']], ref, thr) for _, run, _ in TILES]))
    return out


def choose_frames(rows):
    """The two example frames (rule in the module docstring), each with what it shows."""
    found = lambda cs: [c for c in cs if c is not None]  # noqa: E731
    missed = [r for r in rows if r[2][0] is None and found(r[2][1:])]
    first = max(missed, key=lambda r: (len(found(r[2][1:])), max(found(r[2][1:])), r[0]['frame_id']))
    stars = [i for i, t in enumerate(TILES) if t[2]]
    other = [r for r in rows if source(r[0]) != source(first[0]) and r[2][0] is not None
             and any(r[2][i] is not None for i in stars)]
    second = max(other, key=lambda r: (max(r[2][i] - r[2][0] for i in stars if r[2][i] is not None), r[0]['frame_id']))
    return [(*first, 'Missed by the original, found after deblurring'),
            (*second, 'Found by the original; a ★ raises the confidence')]


def status(conf, base, is_original):
    """Tile caption and whether it is better / worse / the same as the original frame."""
    if is_original:
        return (f'detected · conf {base:.2f}' if base is not None else 'not detected'), 'same'
    if conf is None:
        return ('not detected', 'same') if base is None else (f'lost (orig. {base:.2f})', 'worse')
    if base is None:
        return f'found · conf {conf:.2f}', 'better'
    d = round(conf - base, 2)
    return f'conf {conf:.2f} ({d:+.2f})'.replace('-', '−'), 'better' if d > 0 else 'worse' if d < 0 else 'same'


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


def collect():
    """Crops and overlays from the stored runs; saves them to example-crops/ and returns the metadata."""
    thr = json.loads(SCORING.read_text())['threshold']['value']
    runs = {run or IDENTITY: predictions(run or IDENTITY) for _, run, _ in TILES}
    rows = outcomes(runs, thr)
    counts = []
    for c in range(len(TILES)):
        if c == 0:
            counts.append(f'{sum(r[2][0] is not None for r in rows)} balls found')
        else:
            gained = sum(r[2][0] is None and r[2][c] is not None for r in rows)
            lost = sum(r[2][0] is not None and r[2][c] is None for r in rows)
            counts.append(f'+{gained} found / −{lost} lost')
    CROPS.mkdir(exist_ok=True)
    for old in CROPS.glob('*.png'):
        old.unlink()
    meta = {'threshold': thr, 'train_frames': len(rows), 'column_counts': counts, 'rows': []}
    for frame, lab, confs, shows in choose_frames(rows):
        fid, ref = frame['frame_id'], lab['objects'][0]['bbox_xyxy']
        base = load_tile(None, frame, runs[IDENTITY])
        left, top, cw, ch = crop_box(base.shape, ref)
        x0, y0, x1, y1 = ref
        row = {'frame_id': fid, 'shows': shows,
               'label': f'{shows}  ·  {fid}, {SOURCE_TEXT[source(frame)]}', 'tiles': []}
        for c, (title, run, star) in enumerate(TILES):
            img = base if run is None else load_tile(run, frame, runs[run])
            pf = runs[run or IDENTITY][fid]
            boxes, conf = pf['boxes_xyxy'], pf['confidence']
            kept, matches = match_frame(boxes, conf, [ref], min_confidence=thr)
            assert (conf[matches[0][0]] if matches else None) == confs[c]
            crop = np.ascontiguousarray(img[top:top + ch, left:left + cw])
            hit = {i for i, _, _ in matches}
            drawn = [[b[0] - left, b[1] - top, b[2] - b[0], b[3] - b[1], i in hit]
                     for i, (b, s) in enumerate(zip(boxes, conf))
                     if s >= thr and b[2] > left and b[0] < left + cw and b[3] > top and b[1] < top + ch]
            text, tone = status(confs[c], confs[0], c == 0)
            diff = float(np.abs(crop.astype(int) - base[top:top + ch, left:left + cw].astype(int)).mean())
            name = f'{fid}__{c}.png'
            Image.fromarray(crop).save(CROPS / name)
            row['tiles'].append({'title': title, 'star': star, 'file': name,
                                 'sha256': hashlib.sha256((CROPS / name).read_bytes()).hexdigest(),
                                 'ref': [ref[0] - left, ref[1] - top, ref[2] - ref[0], ref[3] - ref[1]],
                                 'boxes': drawn, 'status': text, 'tone': tone, 'ball_conf': confs[c],
                                 'kept': len(kept), 'mean_abs_diff': round(diff, 2)})
        meta['rows'].append(row)
    (CROPS / 'example-crops.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    return meta


def load_crops():
    meta = json.loads((CROPS / 'example-crops.json').read_text())
    for row in meta['rows']:
        for t in row['tiles']:
            assert hashlib.sha256((CROPS / t['file']).read_bytes()).hexdigest() == t['sha256'], f"hash mismatch {t['file']}"
    return meta


def draw(meta):
    rows = meta['rows']
    fig, axes = plt.subplots(len(rows), len(TILES), figsize=(7.0, 2.99), gridspec_kw={'hspace': 0.3, 'wspace': 0.05})
    fig.patch.set_facecolor(BG)
    drawn = set()
    for r, row in enumerate(rows):
        for c, t in enumerate(row['tiles']):
            ax = axes[r, c]
            ax.imshow(np.asarray(Image.open(CROPS / t['file']).convert('RGB')), interpolation='bilinear')
            ax.add_patch(Rectangle(tuple(t['ref'][:2]), t['ref'][2], t['ref'][3], fill=False, ec='white', lw=1,
                                   ls=(0, (2, 2))))
            for x, y, w, h, hit in t['boxes']:
                drawn.add('hit' if hit else 'other')
                ax.add_patch(Rectangle((x, y), w, h, fill=False, ec='#F2C14E' if hit else '#EF4444', lw=1.6))
            ax.set_xticks([]); ax.set_yticks([])
            for side in ax.spines.values():
                side.set_edgecolor(GOLD if t['star'] else '#D9D0BE'); side.set_linewidth(2.2 if t['star'] else 0.8)
            ax.set_xlabel(t['status'], fontsize=7.5, color=TONE[t['tone']], labelpad=2,
                          weight='normal' if t['tone'] == 'same' else 'bold')
            if r == 0:  # column titles and whole-set counts once, on the top row
                ax.set_title(t['title'], fontsize=8.5, color=GOLD if t['star'] else GRAY, pad=11,
                             weight='bold' if t['star'] else 'normal')
                ax.text(0.5, 1.03, meta['column_counts'][c], transform=ax.transAxes, fontsize=6.5, color=GRAY,
                        ha='center', va='bottom')
        axes[r, 0].text(0, 1.42 if r == 0 else 1.04, row['label'], transform=axes[r, 0].transAxes, fontsize=8,
                        color=INK, weight='bold', ha='left', va='bottom')
    legend = ['dashed = reviewed ball box'] + (['gold box = detection on the ball'] if 'hit' in drawn else []) \
        + (['red = other detection'] if 'other' in drawn else []) \
        + [f"counts under the titles: all {meta['train_frames']} training frames, vs the original"]
    fig.text(0.125, 0.02, ' · '.join(legend), fontsize=6.5, color=GRAY, ha='left', va='bottom')
    out = HERE / 'deblurring-v3-examples.png'
    fig.savefig(out, dpi=300, bbox_inches='tight', facecolor=BG)
    plt.close(fig)
    print('wrote', out.relative_to(ROOT))
    print('column counts:', ' | '.join(meta['column_counts']))
    for row in rows:
        for t in row['tiles']:
            print(row['frame_id'], t['title'], t['status'], t['kept'], t['mean_abs_diff'], sep='  |  ')


def main():
    draw(load_crops() if '--from-crops' in sys.argv else collect())


if __name__ == '__main__':
    plt.rcParams['font.family'] = ['Helvetica', 'DejaVu Sans']
    main()
