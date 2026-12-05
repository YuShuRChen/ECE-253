"""Post-hoc, descriptive analyses of train-sweep-v2 (NOT in PLAN.md; written after every v2 result was seen).

Ball shape uses the reviewed label box (long / short side) as a blur proxy; it is never a method input.

1. posthoc-dS-by-shape.csv  — per-frame ΔS vs identity on the training frames, split by shape
   (< 1.2, 1.2–1.5, >= 1.5; the last is PLAN.md's elongated subset), plus a label-oracle gate:
   the setting applied only to the >= 1.5 frames and identity elsewhere (an upper bound that no
   image-only gate can reach, since it uses labels).
2. posthoc-miss-types.csv   — on the original frames, why each ball is or is not matched:
   matched (IoU >= 0.5, conf >= frozen threshold), low_conf (IoU >= 0.5 box below the threshold),
   bad_box (a box centred inside the label box but IoU < 0.5), nothing (no stored box near the ball;
   stored detections have conf >= 0.05). Sizes are at the detector input (frame width / imgsz).

    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/posthoc.py
"""
import csv
import json
import statistics

import yaml

import sweep
from analysis.best_settings import frame_scores
from analysis.secondary_metrics import bootstrap_mean_ci
from ece253.evaluation import box_iou

SETTINGS = ['v1-wiener-length11', 'v1-rl-angle45', 'wiener-l11-s0p5', 'wiener-l11-lam0p1-s0p5',
            'wiener-l11-lam0p1-s0p5-roi', 'wiener-l11-lam0p1-s1-roi', 'rl-l7-it10-s0p5', 'rl-l7-it10-s1-roi']
DS_BINS = [('<1.2', 0, 1.2), ('1.2-1.5', 1.2, 1.5), ('>=1.5', 1.5, float('inf'))]
MISS_BINS = [('<1.2', 0, 1.2), ('1.2-1.5', 1.2, 1.5), ('1.5-2', 1.5, 2.0), ('>=2', 2.0, float('inf'))]
IMGSZ = yaml.safe_load((sweep.ROOT / 'configs/detector.yaml').read_text())['imgsz']


def shape(lab, k):
    b = lab[k]['objects'][0]['bbox_xyxy']
    w, h = b[2] - b[0], b[3] - b[1]
    return b, w, h, max(w, h) / min(w, h)


def write(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print('wrote', path.relative_to(sweep.ROOT))


def ds_by_shape():
    lab, ids, thr, _, ident, ref, base_s, _ = sweep.baseline('train', sweep.IDENTITY)
    _, base_hit = frame_scores(lab, ident, ids, thr)
    ratio = [shape(lab, k)[3] for k in ids]
    rows = [{'setting': 'identity', 'group': name, 'frames': sum(lo <= r < hi for r in ratio),
             'found': sum(h for h, r in zip(base_hit, ratio) if lo <= r < hi), 'dS': '', 'dS_ci95': '',
             'better': '', 'worse': '', 'found_change': ''} for name, lo, hi in DS_BINS]
    for setting in SETTINGS:
        preds, _ = sweep.load(f'runs/deblurring/sweep-v2-{setting}', set(ids), ref)
        s, hit = frame_scores(lab, preds, ids, thr)
        groups = [(name, [i for i, r in enumerate(ratio) if lo <= r < hi]) for name, lo, hi in DS_BINS]
        gated = [i for i, r in enumerate(ratio) if r >= sweep.ELONGATION]
        oracle = [s[i] - base_s[i] if i in gated else 0.0 for i in range(len(ids))]
        for name, g in groups + [('oracle-gate-all', list(range(len(ids))))]:
            d = oracle if name == 'oracle-gate-all' else [s[i] - base_s[i] for i in g]
            h = [hit[i] if (name != 'oracle-gate-all' or i in gated) else base_hit[i] for i in g]
            lo, hi = bootstrap_mean_ci(d)
            rows.append({'setting': setting, 'group': name, 'frames': len(g), 'found': sum(h),
                         'dS': round(statistics.mean(d), 4), 'dS_ci95': f'[{lo:+.4f}, {hi:+.4f}]',
                         'better': sum(x > 1e-9 for x in d), 'worse': sum(x < -1e-9 for x in d),
                         'found_change': sum(h) - sum(base_hit[i] for i in g)})
    write(sweep.HERE / 'posthoc-dS-by-shape.csv', rows)


def miss_types():
    rows = []
    for split, identity_dir in (('train', sweep.IDENTITY), ('validation', sweep.IDENTITY + '-val')):
        lab, ids, thr, _, ident, _, _, _ = sweep.baseline(split, identity_dir)
        table = {name: {'n': 0, 'matched': 0, 'low_conf': 0, 'bad_box': 0, 'nothing': 0, 'long': [], 'short': []}
                 for name, _, _ in MISS_BINS}
        for k in ids:
            b, w, h, r = shape(lab, k)
            name = next(n for n, lo, hi in MISS_BINS if lo <= r < hi)
            dets = [(box_iou(d, b), c, d) for d, c in zip(ident[k]['boxes_xyxy'], ident[k]['confidence'])]
            good = [c for u, c, _ in dets if u >= 0.5]
            near = [d for _, _, d in dets if b[0] <= (d[0] + d[2]) / 2 <= b[2] and b[1] <= (d[1] + d[3]) / 2 <= b[3]]
            kind = ('matched' if max(good) >= thr else 'low_conf') if good else ('bad_box' if near else 'nothing')
            scale = lab[k]['width'] / IMGSZ
            e = table[name]; e['n'] += 1; e[kind] += 1
            e['long'].append(max(w, h) / scale); e['short'].append(min(w, h) / scale)
        for name, _, _ in MISS_BINS:
            e = table[name]
            if e['n']:
                rows.append({'split': split, 'shape': name, 'balls': e['n'], 'matched': e['matched'],
                             'low_conf': e['low_conf'], 'bad_box': e['bad_box'], 'nothing': e['nothing'],
                             'median_long_px_at_detector': round(statistics.median(e['long']), 1),
                             'median_short_px_at_detector': round(statistics.median(e['short']), 1)})
    write(sweep.HERE / 'posthoc-miss-types.csv', rows)


if __name__ == '__main__':
    ds_by_shape()
    miss_types()
