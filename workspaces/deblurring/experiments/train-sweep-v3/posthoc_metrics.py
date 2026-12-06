"""Post-hoc standard detection metrics for train-sweep-v3 (NOT in PLAN.md; written 2026-12-06, after
every v3 result was seen). The locked selection score is S; this reports the usual detection metrics
for the same stored detections so that S-based conclusions can be checked against them.

Per arm: recall / precision / F1 at the frozen threshold (IoU >= 0.5), AP50, AP75 and AP50:95
(all-point interpolated AP pooled over frames, IoU thresholds .50:.05:.95, every stored detection,
conf >= 0.05). Paired bootstrap over frames (2000 resamples, seed 253) for the difference to identity.
Precision counts every kept box not on the labelled ball as a false positive, so it is a lower bound.

Validation is scored without the frames in posthoc-exclusions.json, as in the README.

    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc_metrics.py
"""
import csv
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sweep  # noqa: E402
import posthoc  # noqa: E402
from ece253.evaluation import average_precision, match_frame  # noqa: E402

IOUS = [0.5 + 0.05 * i for i in range(10)]
N_BOOT, SEED = 2000, 253


def frame_parts(lab, preds, ids, thr):
    out = []
    for k in ids:
        ref = [lab[k]['objects'][0]['bbox_xyxy']]
        b, c = preds[k]['boxes_xyxy'], preds[k]['confidence']
        items = [match_frame(b, c, ref, iou_threshold=t)[0] for t in IOUS]
        q, m = match_frame(b, c, ref, min_confidence=thr)
        out.append({'items': items, 'tp': len(m), 'kept': len(q)})
    return out


def summary(parts, idx):
    n = len(idx)
    tp = sum(parts[i]['tp'] for i in idx); kept = sum(parts[i]['kept'] for i in idx)
    r = tp / n; p = tp / kept if kept else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    aps = [average_precision([x for i in idx for x in parts[i]['items'][j]], n) for j in range(len(IOUS))]
    return {'recall': r, 'precision': p, 'F1': f1, 'AP50': aps[0], 'AP75': aps[5], 'AP50:95': sum(aps) / len(aps),
            'TP': tp, 'kept': kept}


KEYS = ['recall', 'precision', 'F1', 'AP50', 'AP75', 'AP50:95']


def evaluate(set_name, lab, ids, thr, arms):
    parts = {a: frame_parts(lab, p, ids, thr) for a, p in arms.items()}
    full = list(range(len(ids)))
    point = {a: summary(parts[a], full) for a in arms}
    rng = random.Random(SEED)
    boots = {a: {k: [] for k in KEYS} for a in arms if a != 'identity'}
    for _ in range(N_BOOT):
        idx = [rng.randrange(len(ids)) for _ in ids]
        base = summary(parts['identity'], idx)
        for a in boots:
            s = summary(parts[a], idx)
            for k in KEYS:
                boots[a][k].append(s[k] - base[k])
    rows = []
    for a in arms:
        row = {'set': set_name, 'frames': len(ids), 'arm': a, 'TP': point[a]['TP'], 'kept': point[a]['kept']}
        for k in KEYS:
            row[k] = round(point[a][k], 4)
            if a != 'identity':
                d = sorted(boots[a][k])
                row[f'd_{k}'] = round(point[a][k] - point['identity'][k], 4)
                row[f'ci_{k}'] = f'[{d[int(0.025 * N_BOOT)]:+.4f}, {d[int(0.975 * N_BOOT) - 1]:+.4f}]'
        rows.append(row)
    return rows


def excludes_zero(ci):
    lo, hi = (float(x) for x in ci.strip('[]').split(','))
    return lo > 0 or hi < 0


def short(name):
    return (name.replace('fuse-identity+', 'fuse+').replace('wiener-l11-lam0p1-s0p5-roi', 'Wiener★')
            .replace('rl-l7-s0p25-roi', 'RL★').replace('rl-l7-it10-s0p5', 'v2 RL★'))


def main(out):
    thr = json.loads(sweep.SCORING.read_text())['threshold']['value']
    rows = []
    # training: identity, v1 references, final stars, fusion
    lab, ids = sweep.labels_by_split('train')
    ident, ref = sweep.load(sweep.IDENTITY, set(ids))
    arms = {'identity': ident}
    for s in ('v1-wiener-length11', 'v1-rl-angle45'):
        arms[s] = sweep.load(f'runs/deblurring/{sweep.PREFIX}{s}', set(ids), ref)[0]
    for spec in sweep.star_specs(sweep.final_stars(sweep.HERE), ident, ids, ref, ''):
        arms[spec[0]] = spec[3]
    rows += evaluate('train (246)', lab, ids, thr, arms)
    print('train done', flush=True)
    # validation without the post-hoc exclusions
    lab, vids = sweep.labels_by_split('validation')
    drop = {f['frame_id'] for f in json.loads(posthoc.EXCLUSIONS.read_text())['frames']}
    vids = [k for k in vids if k not in drop]
    ident, specs = posthoc.specs(vids)
    arms = {'identity': ident, **{s[0]: s[3] for s in specs}}
    for name, sub in [('val new (32)', [k for k in vids if lab[k]['label_source'] == sweep.ELEVEN]),
                      ('val old (10)', [k for k in vids if lab[k]['label_source'] == sweep.SEVEN]),
                      ('val all (42)', vids)]:
        rows += evaluate(name, lab, sub, thr, arms)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    for set_name in dict.fromkeys(r['set'] for r in rows):
        print(f'\n== {set_name} ==')
        print(f"{'arm':22s} {'TP':>3s} {'kept':>4s} " + ' '.join(f'{k:>24s}' for k in KEYS))
        for r in (r for r in rows if r['set'] == set_name):
            cells = [f"{r[k]:.3f}" + (f" ({r['d_' + k]:+.3f}{'*' if excludes_zero(r['ci_' + k]) else ' '})"
                                       if 'd_' + k in r else '') for k in KEYS]
            print(f"{short(r['arm'])[:22]:22s} {r['TP']:3d} {r['kept']:4d} " + ' '.join(f'{c:>24s}' for c in cells))


if __name__ == '__main__':
    main(HERE / 'posthoc-standard-metrics.csv')
