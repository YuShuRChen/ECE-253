"""Secondary metrics for seven100-diag-v2 — implements
results/seven100-v1-review1/EVALUATION_PLAN_ADDENDUM_1.md.

    uv run --frozen --extra detector python analysis/secondary_metrics.py

Writes results/seven100-v1-review1/secondary/{true-ball.csv, paired-tests.csv,
image-effects.csv, image-effects-per-frame.csv, synthetic-blur.csv, record.json}.
Kept outside scripts/ and src/ so that adding it does not change the processing
code snapshot of runs that were in progress.
"""
import csv
import hashlib
import json
import math
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT))
from ece253.evaluation import box_iou, match_frame  # noqa: E402

SEED, N_RESAMPLE = 253, 10_000
RES = ROOT / 'results/seven100-v1-review1'
OUT = RES / 'secondary'
LABELS = ROOT / 'data/annotations/seven100-v1-review1/labels.json'
RUNS = {'identity': 'runs/shared/seven100-diag-v2', 'msr': 'runs/illumination/seven100-diag-v2-msr',
        'clahe': 'runs/contrast/seven100-diag-v2-clahe', 'wiener': 'runs/deblurring/seven100-diag-v2-wiener',
        'rl': 'runs/deblurring/seven100-diag-v2-rl'}
METHODS = ['msr', 'clahe', 'wiener', 'rl']


# ---------- statistics (pure, tested) ----------

def true_ball_confidence(boxes, confidences, reference, iou_threshold=0.5):
    """Highest confidence among predictions overlapping the reference by IoU >= threshold; 0 if none."""
    hits = [c for b, c in zip(boxes, confidences) if box_iou(b, reference) >= iou_threshold]
    return max(hits) if hits else 0.0


def mcnemar_exact(gained, lost):
    """Two-sided exact McNemar p-value: binomial(n=gained+lost, 0.5) on discordant pairs."""
    n = gained + lost
    if n == 0:
        return 1.0
    k = min(gained, lost)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def bootstrap_mean_ci(diffs, n=N_RESAMPLE, seed=SEED, level=0.95):
    rng = random.Random(seed)
    m = len(diffs)
    means = sorted(sum(diffs[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    lo, hi = means[int((1 - level) / 2 * n)], means[int((1 + level) / 2 * n) - 1]
    return lo, hi


def sign_flip_p(diffs, n=N_RESAMPLE, seed=SEED):
    """Two-sided paired permutation p-value for mean difference = 0 (add-one corrected)."""
    rng = random.Random(seed)
    observed = abs(sum(diffs))
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= observed - 1e-12 for _ in range(n))
    return (hits + 1) / (n + 1)


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted, running = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


# ---------- data ----------

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load():
    labels = {f['frame_id']: f for f in json.loads(LABELS.read_text())['frames']}
    preds = {}
    for m, d in RUNS.items():
        det = json.loads((ROOT / d / 'predictions.json').read_text())
        preds[m] = {r['frame_id']: r for r in det['frames']}
    thr = json.loads((RES / 'scoring-record.json').read_text())['threshold']['value']
    return labels, preds, thr


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)


def detector_metrics(labels, preds, thr):
    tb, tests = [], []
    for split in ('train', 'validation'):
        ids = sorted(k for k, f in labels.items() if f['split'] == split)
        ref = {k: labels[k]['objects'][0]['bbox_xyxy'] for k in ids}
        conf = {m: [true_ball_confidence(preds[m][k]['boxes_xyxy'], preds[m][k]['confidence'], ref[k]) for k in ids]
                for m in RUNS}
        hit = {m: [len(match_frame(preds[m][k]['boxes_xyxy'], preds[m][k]['confidence'], [ref[k]],
                                   min_confidence=thr)[1]) for k in ids] for m in RUNS}
        for m in RUNS:
            tb.append({'method': m, 'split': split, 'frames': len(ids),
                       'mean_true_ball_conf': round(statistics.mean(conf[m]), 4),
                       'median_true_ball_conf': round(statistics.median(conf[m]), 4),
                       'frames_ball_detected_any_conf': sum(c > 0 for c in conf[m])})
        rows = []
        for m in METHODS:
            d = [a - b for a, b in zip(conf[m], conf['identity'])]
            lo, hi = bootstrap_mean_ci(d)
            rd = [a - b for a, b in zip(hit[m], hit['identity'])]
            rlo, rhi = bootstrap_mean_ci(rd)
            gained, lost = sum(x > 0 for x in rd), sum(x < 0 for x in rd)
            rows.append({'method': m, 'split': split, 'frames': len(ids),
                         'delta_true_ball_conf': round(statistics.mean(d), 4), 'conf_ci_low': round(lo, 4),
                         'conf_ci_high': round(hi, 4), 'conf_permutation_p': round(sign_flip_p(d), 4),
                         'recall_delta': round(statistics.mean(rd), 4), 'recall_ci_low': round(rlo, 4),
                         'recall_ci_high': round(rhi, 4), 'gained': gained, 'lost': lost,
                         'mcnemar_p': round(mcnemar_exact(gained, lost), 4)})
        if split == 'train':
            for key in ('conf_permutation_p', 'mcnemar_p'):
                for r, a in zip(rows, holm([r[key] for r in rows])):
                    r[key + '_holm'] = round(a, 4)
        else:
            for r in rows:
                r['conf_permutation_p_holm'] = r['mcnemar_p_holm'] = 'descriptive only'
        tests += rows
    return tb, tests


def image_metrics(labels):
    import numpy as np
    from PIL import Image
    from scripts.build_labbook import image_effects
    per_frame, summary = [], []
    for m in METHODS:
        run = json.loads((ROOT / RUNS[m] / 'run.json').read_text())
        out = {r['frame_id']: r for r in run['frames']}
        for k, lab in sorted(labels.items()):
            orig = np.asarray(Image.open(ROOT / lab['path']).convert('RGB'))
            proc = np.asarray(Image.open(ROOT / RUNS[m] / out[k]['output_path']).convert('RGB'))
            box = lab['objects'][0]['bbox_xyxy']
            before = image_effects(orig, orig, box)
            after = image_effects(orig, proc, box)
            row = {'method': m, 'split': lab['split'], 'frame_id': k}
            for key in ('roi_ring_luma_cnr', 'roi_ring_lab_distance'):
                a, b = after[key], before[key]
                row['delta_' + key] = round(a - b, 5) if a is not None and b is not None else ''
            row.update({'roi_gradient_energy_gain': round(after['roi_gradient_energy_gain'], 5)
                        if after['roi_gradient_energy_gain'] is not None else '',
                        'outside_rgb_mae': round(after['outside_rgb_mae'], 4),
                        'roi_endpoint_fraction_delta': round(after['roi_endpoint_fraction_delta'], 5)})
            per_frame.append(row)
    for m in METHODS:
        for split in ('train', 'validation'):
            rs = [r for r in per_frame if r['method'] == m and r['split'] == split]
            med = lambda key: round(statistics.median([r[key] for r in rs if r[key] != '']), 4)
            up = lambda key: f"{sum(1 for r in rs if r[key] != '' and r[key] > 0)}/{len(rs)}"
            summary.append({'method': m, 'split': split, 'median_delta_cnr': med('delta_roi_ring_luma_cnr'),
                            'frames_cnr_up': up('delta_roi_ring_luma_cnr'),
                            'median_delta_lab': med('delta_roi_ring_lab_distance'),
                            'frames_lab_up': up('delta_roi_ring_lab_distance'),
                            'median_roi_gradient_gain': med('roi_gradient_energy_gain'),
                            'median_outside_mae': med('outside_rgb_mae'),
                            'median_roi_endpoint_delta': med('roi_endpoint_fraction_delta')})
    return per_frame, summary


def synthetic_blur(labels):
    import cv2
    import numpy as np
    from PIL import Image
    from workspaces.deblurring.methods import linear_motion_psf, richardson_lucy, wiener
    rng = random.Random(SEED)
    train = sorted(k for k, f in labels.items() if f['split'] == 'train')
    patches = []
    for _ in range(64):
        f = labels[train[rng.randrange(len(train))]]
        img = np.asarray(Image.open(ROOT / f['path']).convert('RGB'))
        y, x = rng.randrange(img.shape[0] - 256), rng.randrange(img.shape[1] - 256)
        patches.append(img[y:y + 256, x:x + 256].copy())
    defaults = {'wiener': {'length_px': 7, 'angle_deg': 0, 'regularization': 0.01, 'pad': 16},
                'rl': {'length_px': 7, 'angle_deg': 0, 'iterations': 20, 'epsilon': 1e-6, 'pad': 16}}
    fn = {'wiener': wiener, 'rl': richardson_lucy}

    def psnr(a, b):
        c = slice(16, -16)
        mse = float(np.mean((a[c, c].astype(np.float64) - b[c, c].astype(np.float64)) ** 2))
        return 10 * math.log10(255 ** 2 / mse) if mse > 0 else float('inf')
    rows = []
    for length in (7, 11, 15):
        for angle in (0, 45, 90):
            k = linear_motion_psf(length, angle).astype(np.float32)
            blurred = [np.clip(np.rint(cv2.filter2D(p.astype(np.float32), -1, k[::-1, ::-1],
                                                    borderType=cv2.BORDER_REFLECT_101)), 0, 255).astype(np.uint8)
                       for p in patches]
            for m in ('wiener', 'rl'):
                for psf_kind, params in (('default', defaults[m]),
                                         ('matched', {**defaults[m], 'length_px': length, 'angle_deg': angle})):
                    gains = [psnr(fn[m](b, params), p) - psnr(b, p) for b, p in zip(blurred, patches)]
                    rows.append({'method': m, 'true_length_px': length, 'true_angle_deg': angle, 'restore_psf': psf_kind,
                                 'patches': len(gains), 'median_psnr_gain_db': round(statistics.median(gains), 3),
                                 'patches_improved': sum(g > 0 for g in gains)})
    return rows


def main():
    labels, preds, thr = load()
    tb, tests = detector_metrics(labels, preds, thr)
    write('true-ball.csv', tb)
    write('paired-tests.csv', tests)
    per_frame, summary = image_metrics(labels)
    write('image-effects-per-frame.csv', per_frame)
    write('image-effects.csv', summary)
    write('synthetic-blur.csv', synthetic_blur(labels))
    record = {'plan': 'results/seven100-v1-review1/EVALUATION_PLAN_ADDENDUM_1.md', 'seed': SEED, 'resamples': N_RESAMPLE,
              'threshold': thr, 'labels_sha256': sha256(LABELS),
              'predictions_sha256': {m: sha256(ROOT / d / 'predictions.json') for m, d in RUNS.items()}}
    (OUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    print('wrote', sorted(p.name for p in OUT.iterdir()))


if __name__ == '__main__':
    main()
