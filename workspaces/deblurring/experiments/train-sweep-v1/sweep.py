"""Bounded Wiener/RL sweep on training frames — implements PLAN.md in this folder.

Steps (run from the repository root, in order):
    uv run --frozen python workspaces/deblurring/experiments/train-sweep-v1/sweep.py prepare
    uv run --frozen python workspaces/deblurring/experiments/train-sweep-v1/sweep.py run grid
    uv run --frozen python workspaces/deblurring/experiments/train-sweep-v1/sweep.py score      # writes combo configs
    uv run --frozen python workspaces/deblurring/experiments/train-sweep-v1/sweep.py run combo
    uv run --frozen python workspaces/deblurring/experiments/train-sweep-v1/sweep.py score      # final choice
    uv run --frozen python workspaces/deblurring/experiments/train-sweep-v1/sweep.py run validation
    uv run --frozen python workspaces/deblurring/experiments/train-sweep-v1/sweep.py validate

Runs land in runs/deblurring/sweep-v1-<name>; frame subsets in data/frames/seven100-v1/.
"""
import csv
import json
import statistics
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from ece253.data import sha256  # noqa: E402
from ece253.evaluation import average_precision, center_error, match_frame  # noqa: E402

FRAMES = ROOT / 'data/frames/seven100-v1/frames.json'
SUBSET = {s: ROOT / f'data/frames/seven100-v1/frames-{s}.json' for s in ('train', 'validation')}
LABELS = ROOT / 'data/annotations/seven100-v1-review1/labels.json'
IDENTITY = ROOT / 'runs/shared/seven100-diag-v2'
SCORING = ROOT / 'results/seven100-v1-review1/scoring-record.json'
CFG = HERE / 'configs'
DEFAULT = {'wiener': {'length_px': 7, 'angle_deg': 0, 'regularization': 0.01, 'pad': 16},
           'richardson_lucy': {'length_px': 7, 'angle_deg': 0, 'iterations': 20, 'epsilon': 1e-6, 'pad': 16}}
FAMILIES = {'wiener': {'length_px': [3, 11, 15], 'angle_deg': [45, 90, 135], 'regularization': [0.001, 0.1]},
            'richardson_lucy': {'length_px': [3, 11, 15], 'angle_deg': [45, 90, 135], 'iterations': [5, 10, 40]}}
SHORT = {'wiener': 'wiener', 'richardson_lucy': 'rl'}


def name(method, params):
    d = DEFAULT[method]
    diff = [f'{k.split("_")[0]}{params[k]}' for k in ('length_px', 'angle_deg', 'regularization', 'iterations')
            if k in params and params[k] != d[k]]
    return f"{SHORT[method]}-{'-'.join(diff) if diff else 'default'}".replace('.', 'p')  # run IDs allow [A-Za-z0-9_-] only


def write_config(method, params, stage):
    cfg = {'method': method, 'workspace': 'deblurring', 'variant': f'sweep-{stage}', 'status': 'implemented',
           'entrypoint': f'workspaces.deblurring.methods:{method}', 'params': params}
    path = CFG / stage / f'{name(method, params)}.yaml'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# train-sweep-v1; see PLAN.md\n' + yaml.safe_dump(cfg, sort_keys=False))
    return path


def prepare():
    data = json.loads(FRAMES.read_text())
    for split, path in SUBSET.items():
        path.write_text(json.dumps({**data, 'frames': [f for f in data['frames'] if f['split'] == split]}, indent=2) + '\n')
    for method, fams in FAMILIES.items():
        write_config(method, dict(DEFAULT[method]), 'grid')
        for key, values in fams.items():
            for v in values:
                write_config(method, {**DEFAULT[method], key: v}, 'grid')
    print({s: sha256(p) for s, p in SUBSET.items()}, len(list((CFG / 'grid').glob('*.yaml'))), 'grid configs')


def run(stage):
    split = 'validation' if stage == 'validation' else 'train'
    for cfg in sorted((CFG / stage).glob('*.yaml')):
        run_id = f'sweep-v1-{cfg.stem}' + ('-val' if split == 'validation' else '')
        out = ROOT / 'runs/deblurring' / run_id
        if (out / 'predictions.json').exists():
            continue
        for args in (['process', '--config', str(cfg.relative_to(ROOT)), '--frames', str(SUBSET[split].relative_to(ROOT)),
                      '--run-id', run_id], ['detect', '--run', str(out.relative_to(ROOT))]):
            subprocess.run(['uv', 'run', '--frozen', '--extra', 'detector', 'ece253', *args], cwd=ROOT, check=True)


def load_run(d, ids, reference=None):
    run = json.loads((d / 'run.json').read_text()); det = json.loads((d / 'predictions.json').read_text())
    if det['source_hashes'] != run['source_hashes']:
        raise ValueError(f'{d.name}: snapshot mismatch')
    inv = (run['source_hashes'], det['model']['sha256'], det['config'])
    if reference is not None and inv != reference:
        raise ValueError(f'{d.name}: code/model/detector differ from the identity reference; not scored')
    preds = {r['frame_id']: r for r in det['frames'] if r['frame_id'] in ids}
    by = {r['frame_id']: r for r in run['frames']}
    if set(preds) != set(ids):
        raise ValueError(f'{d.name}: does not cover the expected frames')
    for k in ids:
        if not sha256(d / by[k]['output_path']) == by[k]['output_sha256'] == preds[k]['processed_sha256']:
            raise ValueError(f'{d.name}/{k}: stale output')
    t = statistics.mean(by[k]['preprocessing_seconds'] for k in ids)
    return preds, inv, run, t


def metrics(labels, preds, ids, thr):
    n, pooled, kept, matched, cerr = 0, [], 0, 0, []
    for k in ids:
        lab = labels[k]; refs = [o['bbox_xyxy'] for o in lab['objects']]; n += len(refs)
        p, _ = match_frame(preds[k]['boxes_xyxy'], preds[k]['confidence'], refs); pooled += p
        q, m = match_frame(preds[k]['boxes_xyxy'], preds[k]['confidence'], refs, min_confidence=thr)
        kept += len(q); matched += len(m)
        for i, j, _ in m:
            c = lab['objects'][j]['center_xy']
            if c is not None:
                cerr.append(center_error(preds[k]['boxes_xyxy'][i], c, lab['width'], lab['height'])[0])
    return {'references': n, 'matched': matched, 'recall': round(matched / n, 4), 'ap50': round(average_precision(pooled, n), 4),
            'kept': kept, 'precision_lb': round(matched / kept, 4) if kept else '',
            'median_center_error_px': round(statistics.median(cerr), 2) if cerr else ''}


def context(split):
    labels = {f['frame_id']: f for f in json.loads(LABELS.read_text())['frames']}
    ids = sorted(k for k, f in labels.items() if f['split'] == split)
    thr = json.loads(SCORING.read_text())['threshold']['value']
    ident, ref, _, t = load_run(IDENTITY, set(ids))
    return labels, ids, thr, ident, ref, t


def write_rows(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)


def rank_key(r):
    d = DEFAULT[r['method']]
    distance = sum(r['params'][k] != v for k, v in d.items())
    return (-r['matched'], -r['ap50'], r['mean_preproc_s'], distance)


def score():
    labels, ids, thr, ident, ref, t_id = context('train')
    base = {'setting': 'identity', 'method': 'identity', 'stage': 'reference', **metrics(labels, ident, ids, thr),
            'mean_preproc_s': round(t_id, 3), 'params': '{}'}
    rows = []
    for stage in ('grid', 'combo'):
        for cfg in sorted((CFG / stage).glob('*.yaml')) if (CFG / stage).exists() else []:
            d = ROOT / 'runs/deblurring' / f'sweep-v1-{cfg.stem}'
            if not (d / 'predictions.json').exists():
                continue
            c = yaml.safe_load(cfg.read_text())
            preds, _, _, t = load_run(d, set(ids), ref)
            rows.append({'setting': cfg.stem, 'method': c['method'], 'stage': stage, **metrics(labels, preds, ids, thr),
                         'mean_preproc_s': round(t, 3), 'params': c['params']})
    choice = {}
    for method in FAMILIES:
        mine = [r for r in rows if r['method'] == method]
        if not mine:
            continue
        if not (CFG / 'combo').exists() or not any(r['stage'] == 'combo' for r in mine):
            best = dict(DEFAULT[method])
            for key, values in FAMILIES[method].items():
                fam = [r for r in mine if all(r['params'][k] == v for k, v in DEFAULT[method].items() if k != key)]
                best[key] = sorted(fam, key=rank_key)[0]['params'][key]
            if all(r['params'] != best for r in mine):
                write_config(method, best, 'combo')
        top = sorted(mine, key=rank_key)[0]
        choice[method] = {'setting': top['setting'], 'params': top['params'], 'matched': top['matched'],
                          'identity_matched': base['matched'],
                          'decision': 'use' if top['matched'] > base['matched'] else 'no deblurring (keep identity)'}
    out = [base] + [{**r, 'params': json.dumps(r['params'])} for r in rows]
    write_rows(HERE / 'train-results.csv', out)
    (HERE / 'choice.json').write_text(json.dumps({'threshold': thr, 'choice': choice}, indent=2) + '\n')
    for method, c in choice.items():
        p = CFG / 'validation' / f"{c['setting']}.yaml"
        p.parent.mkdir(parents=True, exist_ok=True)
        src = next((CFG / s / f"{c['setting']}.yaml" for s in ('grid', 'combo') if (CFG / s / f"{c['setting']}.yaml").exists()))
        p.write_text(src.read_text())
    print(json.dumps(choice, indent=2))


def validate():
    labels, ids, thr, ident, ref, t_id = context('validation')
    choice = json.loads((HERE / 'choice.json').read_text())['choice']
    rows = [{'setting': 'identity', 'method': 'identity', **metrics(labels, ident, ids, thr), 'mean_preproc_s': round(t_id, 3)}]
    for method, c in choice.items():
        d = ROOT / 'runs/deblurring' / f"sweep-v1-{c['setting']}-val"
        preds, _, _, t = load_run(d, set(ids), ref)
        rows.append({'setting': c['setting'], 'method': method, **metrics(labels, preds, ids, thr), 'mean_preproc_s': round(t, 3)})
    write_rows(HERE / 'validation-results.csv', rows)
    for r in rows:
        print(r)


if __name__ == '__main__':
    cmd = sys.argv[1]
    {'prepare': prepare, 'score': score, 'validate': validate}.get(cmd, lambda: run(sys.argv[2]))()
