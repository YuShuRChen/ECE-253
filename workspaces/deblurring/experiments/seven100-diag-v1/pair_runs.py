"""Pair identity / Wiener / RL diagnostic runs on seven100-v1 and write the summary tables.

Unlabeled diagnostic only: prediction counts and confidence are detector behaviour,
never accuracy. Run from the repository root after the three runs in README.md exist:
    uv run --frozen python workspaces/deblurring/experiments/seven100-diag-v1/pair_runs.py
"""
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'src'))
from ece253.data import sha256  # noqa: E402

HERE = Path(__file__).resolve().parent
ARMS = {'identity': 'runs/shared/seven100-diag-v1',
        'wiener': 'runs/deblurring/seven100-diag-v1-wiener',
        'rl': 'runs/deblurring/seven100-diag-v1-rl'}
FRAMES = ROOT / 'data/frames/seven100-v1/frames.json'


def load_arms():
    meta = {r['frame_id']: r for r in json.loads(FRAMES.read_text())['frames']}
    reference, arms = None, {}
    for arm, rel in ARMS.items():
        d = (ROOT / rel).resolve()
        run = json.loads((d / 'run.json').read_text())
        det = json.loads((d / 'predictions.json').read_text())
        if not run['source_hashes'] or det['source_hashes'] != run['source_hashes']:
            raise ValueError(f'source snapshot mismatch in {arm}')
        frames = {r['frame_id']: r for r in run['frames']}
        preds = {r['frame_id']: r for r in det['frames']}
        if not frames.keys() == preds.keys() == meta.keys():
            raise ValueError(f'{arm} does not cover exactly the seven100-v1 frames')
        invariants = {'sources': {k: v['input_sha256'] for k, v in frames.items()}, 'model': det['model']['sha256'],
                      'detector': det['config'], 'code': run['source_hashes']}
        if reference is None:
            reference = invariants
        elif invariants != reference:
            raise ValueError(f'paired input/model/detector/code mismatch in {arm}')
        for k, f in frames.items():
            if f['input_sha256'] != meta[k]['sha256']:
                raise ValueError(f'input differs from frame manifest: {k}')
            if not sha256(d / f['output_path']) == f['output_sha256'] == preds[k]['processed_sha256']:
                raise ValueError(f'stale processed image or inference: {arm}/{k}')
        arms[arm] = {'frames': frames, 'preds': preds}
    return meta, arms


def main():
    meta, arms = load_arms()
    rows = []
    for split in ('train', 'validation', 'all'):
        ids = [k for k in meta if split == 'all' or meta[k]['split'] == split]
        for arm in ARMS:
            p = arms[arm]['preds']
            counts = [len(p[k]['confidence']) for k in ids]
            conf = [c for k in ids for c in p[k]['confidence']]
            rows.append({'split': split, 'method': arm, 'frames': len(ids),
                         'frames_with_predictions': sum(n > 0 for n in counts), 'total_predicted_boxes': sum(counts),
                         'median_conf': round(statistics.median(conf), 4) if conf else None,
                         'mean_preproc_s': round(statistics.mean(arms[arm]['frames'][k]['preprocessing_seconds'] for k in ids), 3)})
    with open(HERE / 'summary.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)
    with open(HERE / 'paired-counts.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['order', 'frame_id', 'split', *ARMS])
        for k, m in sorted(meta.items(), key=lambda x: x[1]['order']):
            w.writerow([m['order'], k, m['split'], *(len(arms[a]['preds'][k]['confidence']) for a in ARMS)])
    print('paired checks passed; wrote summary.csv and paired-counts.csv')


if __name__ == '__main__':
    main()
