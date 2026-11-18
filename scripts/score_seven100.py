#!/usr/bin/env python3
"""Score paired seven100-v1 runs against the reviewed labels (seven100-v1-review1).

Implements results/seven100-v1-review1/EVALUATION_PLAN.md. Refuses to score unless all
arms share inputs, model, detector settings and code snapshot. Writes the full tables
to results/seven100-v1-review1/ and each owner's rows to
workspaces/<ws>/experiments/seven100-eval-v1/.

    uv run --frozen python scripts/score_seven100.py --batch seven100-diag-v2
"""
import argparse
import csv
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ece253.data import sha256  # noqa: E402
from ece253.evaluation import average_precision, center_error, match_frame, select_threshold  # noqa: E402

LABELS = ROOT / 'data/annotations/seven100-v1-review1/labels.json'
RECORD = ROOT / 'data/manifests/seven100-v1-review1.json'
FRAMES = ROOT / 'data/frames/seven100-v1/frames.json'
ARMS = {'identity': ('shared', ''), 'msr': ('illumination', '-msr'), 'clahe': ('contrast', '-clahe'),
        'wiener': ('deblurring', '-wiener'), 'rl': ('deblurring', '-rl')}
OUT = ROOT / 'results/seven100-v1-review1'


def load(batch):
    record = json.loads(RECORD.read_text())
    if sha256(LABELS) != record['labels_sha256']:
        raise ValueError('labels.json differs from the review record; rebuild with scripts/apply_seven100_review.py')
    labels = {f['frame_id']: f for f in json.loads(LABELS.read_text())['frames']}
    frames = {f['frame_id']: f for f in json.loads(FRAMES.read_text())['frames']}
    if labels.keys() != frames.keys() or any(labels[k]['sha256'] != frames[k]['sha256'] for k in frames):
        raise ValueError('labels and frame manifest disagree')
    arms, reference = {}, None
    for arm, (ws, suffix) in ARMS.items():
        d = ROOT / 'runs' / ws / f'{batch}{suffix}'
        run = json.loads((d / 'run.json').read_text())
        det = json.loads((d / 'predictions.json').read_text())
        if not run['source_hashes'] or det['source_hashes'] != run['source_hashes']:
            raise ValueError(f'source snapshot mismatch in {arm}')
        by_run = {r['frame_id']: r for r in run['frames']}
        preds = {r['frame_id']: r for r in det['frames']}
        if not by_run.keys() == preds.keys() == labels.keys():
            raise ValueError(f'{arm} does not cover exactly the labelled frames')
        inv = {'sources': {k: v['input_sha256'] for k, v in by_run.items()}, 'model': det['model']['sha256'],
               'detector': det['config'], 'code': run['source_hashes']}
        if reference is None:
            reference = inv
        elif inv != reference:
            raise ValueError(f'paired input/model/detector/code mismatch in {arm}')
        for k, r in by_run.items():
            if r['input_sha256'] != labels[k]['sha256']:
                raise ValueError(f'{arm}/{k}: input is not the labelled frame')
            if not sha256(d / r['output_path']) == r['output_sha256'] == preds[k]['processed_sha256']:
                raise ValueError(f'{arm}/{k}: stale processed image or inference')
        arms[arm] = {'preds': preds, 'run': run, 'dir': d}
    return record, labels, arms, reference


def frame_inputs(labels, preds, ids):
    return [(preds[k]['boxes_xyxy'], preds[k]['confidence'], [o['bbox_xyxy'] for o in labels[k]['objects']]) for k in ids]


def score(labels, preds, ids, thr):
    n_ref = sum(len(labels[k]['objects']) for k in ids)
    pooled, kept, matched, ious, cerr, cnorm, per_frame = [], 0, 0, [], [], [], []
    for k in ids:
        lab = labels[k]
        boxes, confs = preds[k]['boxes_xyxy'], preds[k]['confidence']
        refs = [o['bbox_xyxy'] for o in lab['objects']]
        all_preds, _ = match_frame(boxes, confs, refs)
        pooled += all_preds
        at_thr, matches = match_frame(boxes, confs, refs, min_confidence=thr)
        kept += len(at_thr)
        matched += len(matches)
        errs = []
        for i, j, iou in matches:
            ious.append(iou)
            c = lab['objects'][j]['center_xy']
            if c is not None:
                d, n = center_error(boxes[i], c, lab['width'], lab['height'])
                cerr.append(d); cnorm.append(n); errs.append(round(d, 2))
        per_frame.append({'frame_id': k, 'split': lab['split'], 'matched': len(matches), 'kept_predictions': len(at_thr),
                          'center_error_px': errs[0] if errs else ''})
    med = lambda xs: round(statistics.median(xs), 4) if xs else ''
    return {'references': n_ref, 'predictions_at_thr': kept, 'matched': matched,
            'recall_at_thr': round(matched / n_ref, 4),
            'precision_at_thr_lower_bound': round(matched / kept, 4) if kept else '',
            'ap50': round(average_precision(pooled, n_ref), 4),
            'median_matched_iou': med(ious), 'center_coverage': f'{len(cerr)}/{n_ref}',
            'median_center_error_px': med(cerr), 'median_center_error_diag': med(cnorm)}, per_frame


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--batch', required=True)
    a = ap.parse_args()
    record, labels, arms, inv = load(a.batch)
    train = [k for k in labels if labels[k]['split'] == 'train']
    val = [k for k in labels if labels[k]['split'] == 'validation']
    thr, f1 = select_threshold(frame_inputs(labels, arms['identity']['preds'], train))
    summary, frames = [], []
    for arm in ARMS:
        for split, ids in (('train', train), ('validation', val)):
            row, pf = score(labels, arms[arm]['preds'], ids, thr)
            summary.append({'method': arm, 'split': split, **row})
            frames += [{'method': arm, **r} for r in pf]
    write_csv(OUT / 'summary.csv', summary)
    write_csv(OUT / 'per-frame.csv', frames)
    meta = {'plan': 'results/seven100-v1-review1/EVALUATION_PLAN.md', 'batch': a.batch,
            'label_revision': record['label_revision'], 'labels_sha256': record['labels_sha256'],
            'threshold': {'value': thr, 'selected_on': 'identity / train', 'train_f1': round(f1, 4)},
            'detector': inv['detector'], 'model_sha256': inv['model'],
            'code_commit': arms['identity']['run']['code_commit'],
            'working_tree_dirty': arms['identity']['run']['working_tree_dirty'],
            'runs': {arm: str(v['dir'].relative_to(ROOT)) for arm, v in arms.items()},
            'run_json_sha256': {arm: sha256(v['dir'] / 'run.json') for arm, v in arms.items()},
            'predictions_sha256': {arm: sha256(v['dir'] / 'predictions.json') for arm, v in arms.items()}}
    (OUT / 'scoring-record.json').write_text(json.dumps(meta, indent=2) + '\n')
    for ws, mine in (('illumination', {'identity', 'msr'}), ('contrast', {'identity', 'clahe'}),
                     ('deblurring', {'identity', 'wiener', 'rl'})):
        write_csv(ROOT / 'workspaces' / ws / 'experiments/seven100-eval-v1/summary.csv',
                  [r for r in summary if r['method'] in mine])
    print(json.dumps({'threshold': meta['threshold'], 'commit': meta['code_commit'][:7],
                      'dirty': meta['working_tree_dirty']}, indent=2))
    for r in summary:
        print(r['method'], r['split'], r['recall_at_thr'], r['ap50'], r['precision_at_thr_lower_bound'],
              r['median_center_error_px'], r['center_coverage'])


if __name__ == '__main__':
    main()
