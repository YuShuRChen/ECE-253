"""Detection-level fusion (test-time augmentation) of the original and one processed arm.

Rule, fixed before scoring: per frame, take the union of both arms' boxes and apply
greedy NMS at IoU 0.7 (the shared detector's NMS IoU), keeping the higher-confidence
box. Uses only detector outputs, never labels. Both arms come from the same batch and
pass the paired code/model/detector check.

    uv run --frozen --extra detector python workspaces/contrast/experiments/contrast-combo-v1/fuse.py train <arm> [<arm> ...]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
from analysis.best_settings import SCORING, labels_by_split, load, metrics, write_csv  # noqa: E402
from analysis.secondary_metrics import bootstrap_mean_ci  # noqa: E402
from ece253.evaluation import box_iou  # noqa: E402

PREFIX = HERE.name.removeprefix('contrast-')
NMS_IOU = 0.7


def fuse_frame(a, b):
    boxes = sorted(zip(a['confidence'] + b['confidence'], a['boxes_xyxy'] + b['boxes_xyxy']), key=lambda t: -t[0])
    kept = []
    for conf, box in boxes:
        if all(box_iou(box, other) < NMS_IOU for _, other in kept):
            kept.append((conf, box))
    return {'confidence': [c for c, _ in kept], 'boxes_xyxy': [b for _, b in kept]}


def main(split, arms):
    suffix = '-val' if split == 'validation' else ''
    lab, ids = labels_by_split(split)
    thr = json.loads(SCORING.read_text())['threshold']['value']
    original, ref = load(f'runs/shared/{PREFIX}-identity{suffix}', set(ids))
    base_m, base, _ = metrics(lab, original, ids, thr)
    rows = [{'setting': 'identity', **base_m}]
    for arm in arms:
        processed, _ = load(f'runs/contrast/{PREFIX}-{arm}{suffix}', set(ids), ref)
        fused = {k: fuse_frame(original[k], processed[k]) for k in ids}
        for name, preds in ((arm, processed), (f'fuse-identity+{arm}', fused)):
            m, s, _ = metrics(lab, preds, ids, thr)
            diffs = [x - y for x, y in zip(s, base)]
            lo, hi = bootstrap_mean_ci(diffs)
            m.update(dS=round(sum(diffs) / len(diffs), 4), dS_ci95=f'[{lo:.4f}, {hi:.4f}]')
            rows.append({'setting': name, **m})
    for r in rows:
        print(f"{r['setting']:48s} S={r['S']:.4f} dS={r.get('dS', 0):+.4f} {r.get('dS_ci95', '')} "
              f"matched={r['matched']}/{r['balls']} kept={r['kept']}")
    write_csv(HERE / f'fusion-{split}-results.csv', rows)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
