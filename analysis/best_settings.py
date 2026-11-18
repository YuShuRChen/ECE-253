"""Best setting per method — implements results/seven100-v1-review1/EVALUATION_PLAN_ADDENDUM_2.md.

    uv run --frozen --extra detector python analysis/best_settings.py run grid <method|all>
    uv run --frozen --extra detector python analysis/best_settings.py select <method|all>   # writes combos if needed
    uv run --frozen --extra detector python analysis/best_settings.py run combo <method|all>
    uv run --frozen --extra detector python analysis/best_settings.py select <method|all>   # final choice
    uv run --frozen --extra detector python analysis/best_settings.py run validation <method|all>
    uv run --frozen --extra detector python analysis/best_settings.py validate

Runs: runs/<workspace>/sweep-v1-<name>[-val]. Configs and per-method results:
workspaces/<workspace>/experiments/train-sweep-v1/. Summary: results/best-settings-v1/.
"""
import copy
import csv
import json
import random
import statistics
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
from ece253.data import sha256  # noqa: E402
from ece253.evaluation import average_precision, box_iou, center_error, match_frame  # noqa: E402
from analysis.secondary_metrics import bootstrap_mean_ci  # noqa: E402

FRAMES = ROOT / 'data/frames/seven100-v1/frames.json'
SUBSET = {s: ROOT / f'data/frames/seven100-v1/frames-{s}.json' for s in ('train', 'validation')}
LABELS = ROOT / 'data/annotations/seven100-v1-review1/labels.json'
SCORING = ROOT / 'results/seven100-v1-review1/scoring-record.json'
OUT = ROOT / 'results/best-settings-v1'
IDENTITY = 'runs/shared/seven100-diag-v2'

SPECS = {
    'msr': {'ws': 'illumination', 'short': 'msr', 'config': 'workspaces/illumination/configs/msr.yaml',
            'default_run': 'runs/illumination/seven100-diag-v2-msr',
            'families': {'sigmas': [[2.5, 7.5, 22.5], [10, 30, 90]], 'percentiles': [[0.5, 99.5], [2, 98]]}},
    'clahe': {'ws': 'contrast', 'short': 'clahe', 'config': 'workspaces/contrast/configs/clahe.yaml',
              'default_run': 'runs/contrast/seven100-diag-v2-clahe',
              'families': {'clip_limit': [1.0, 4.0, 8.0], 'tile_grid': [[4, 4], [16, 16]]}},
    'wiener': {'ws': 'deblurring', 'short': 'wiener', 'config': 'workspaces/deblurring/configs/wiener.yaml',
               'default_run': 'runs/deblurring/seven100-diag-v2-wiener',
               'families': {'length_px': [3, 11, 15], 'angle_deg': [45, 90, 135], 'regularization': [0.001, 0.1]}},
    'rl': {'ws': 'deblurring', 'short': 'rl', 'config': 'workspaces/deblurring/configs/richardson_lucy.yaml',
           'default_run': 'runs/deblurring/seven100-diag-v2-rl',
           'families': {'length_px': [3, 11, 15], 'angle_deg': [45, 90, 135], 'iterations': [5, 10, 40]}},
}


def fmt(v):
    return '_'.join(fmt(x) for x in v) if isinstance(v, list) else (f'{v:g}' if isinstance(v, float) else str(v))


def name(m, params):
    d = default_params(m)
    diff = [f"{k.split('_')[0]}{fmt(params[k])}" for k in SPECS[m]['families'] if params[k] != d[k]]
    return f"{SPECS[m]['short']}-{'-'.join(diff) if diff else 'default'}".replace('.', 'p')


def default_params(m):
    return yaml.safe_load((ROOT / SPECS[m]['config']).read_text())['params']


def cfg_dir(m, stage):
    return ROOT / 'workspaces' / SPECS[m]['ws'] / 'experiments/train-sweep-v1/configs' / stage


def write_config(m, params, stage):
    base = yaml.safe_load((ROOT / SPECS[m]['config']).read_text())
    base.update(variant=f'sweep-{stage}', params=params)
    p = cfg_dir(m, stage) / f'{name(m, params)}.yaml'
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text('# best-settings-v1; see results/seven100-v1-review1/EVALUATION_PLAN_ADDENDUM_2.md\n'
                     + yaml.safe_dump(base, sort_keys=False))
    return p


def grid(m):
    d = default_params(m)
    out = [copy.deepcopy(d)]
    for key, values in SPECS[m]['families'].items():
        out += [{**copy.deepcopy(d), key: v} for v in values]
    return out


def methods(arg):
    return list(SPECS) if arg == 'all' else [arg]


def run(stage, arg):
    split = 'validation' if stage == 'validation' else 'train'
    for m in methods(arg):
        if stage == 'grid':
            for params in grid(m):
                write_config(m, params, 'grid')
        for cfg in sorted(cfg_dir(m, stage).glob(f"{SPECS[m]['short']}-*.yaml")) if cfg_dir(m, stage).exists() else []:
            run_id = f'sweep-v1-{cfg.stem}' + ('-val' if split == 'validation' else '')
            out = ROOT / 'runs' / SPECS[m]['ws'] / run_id
            if (out / 'predictions.json').exists():
                continue
            for args in (['process', '--config', str(cfg.relative_to(ROOT)), '--frames',
                          str(SUBSET[split].relative_to(ROOT)), '--run-id', run_id],
                         ['detect', '--run', str(out.relative_to(ROOT))]):
                subprocess.run(['uv', 'run', '--frozen', '--extra', 'detector', 'ece253', *args], cwd=ROOT, check=True)


# ---------- scoring ----------

def labels_by_split(split):
    lab = {f['frame_id']: f for f in json.loads(LABELS.read_text())['frames']}
    return lab, sorted(k for k, f in lab.items() if f['split'] == split)


def load(run_dir, ids, reference=None):
    d = ROOT / run_dir
    run = json.loads((d / 'run.json').read_text()); det = json.loads((d / 'predictions.json').read_text())
    inv = (run['source_hashes'], det['model']['sha256'], det['config'])
    if det['source_hashes'] != run['source_hashes'] or (reference is not None and inv != reference):
        raise ValueError(f'{run_dir}: code/model/detector differ from the identity reference; not scored')
    preds = {r['frame_id']: r for r in det['frames'] if r['frame_id'] in ids}
    rows = {r['frame_id']: r for r in run['frames']}
    if set(preds) != set(ids):
        raise ValueError(f'{run_dir}: does not cover the expected frames')
    for k in ids:
        if not sha256(d / rows[k]['output_path']) == rows[k]['output_sha256'] == preds[k]['processed_sha256']:
            raise ValueError(f'{run_dir}/{k}: stale output')
    return preds, inv


def frame_scores(lab, preds, ids, thr, parts=None):
    s, hit = [], []
    for k in ids:
        ref = lab[k]['objects'][0]['bbox_xyxy']
        pairs = [(c, box_iou(b, ref)) for b, c in zip(preds[k]['boxes_xyxy'], preds[k]['confidence'])]
        good = [p for p in pairs if p[1] >= 0.5]
        best = max(good) if good else (0.0, 0.0)
        s.append(best[0] * best[1])
        if parts is not None and good:
            parts.append(best)
        hit.append(len(match_frame(preds[k]['boxes_xyxy'], preds[k]['confidence'], [ref], min_confidence=thr)[1]))
    return s, hit


def metrics(lab, preds, ids, thr):
    parts = []
    s, hit = frame_scores(lab, preds, ids, thr, parts)
    pooled, kept, cerr = [], 0, []
    for k in ids:
        ref = lab[k]['objects'][0]
        p, _ = match_frame(preds[k]['boxes_xyxy'], preds[k]['confidence'], [ref['bbox_xyxy']]); pooled += p
        q, mm = match_frame(preds[k]['boxes_xyxy'], preds[k]['confidence'], [ref['bbox_xyxy']], min_confidence=thr)
        kept += len(q)
        for i, _, _ in mm:
            if ref['center_xy'] is not None:
                cerr.append(center_error(preds[k]['boxes_xyxy'][i], ref['center_xy'], lab[k]['width'], lab[k]['height'])[0])
    n = len(ids)
    return {'S': round(statistics.mean(s), 4),
            'detected_any_conf': len(parts),
            'mean_conf_detected': round(statistics.mean(c for c, _ in parts), 4) if parts else 0.0,
            'mean_iou_detected': round(statistics.mean(u for _, u in parts), 4) if parts else 0.0,
            'matched': sum(hit), 'balls': n, 'recall': round(sum(hit) / n, 4),
            'ap50': round(average_precision(pooled, n), 4), 'kept': kept,
            'precision_lb': round(sum(hit) / kept, 4) if kept else '',
            'median_center_error_px': round(statistics.median(cerr), 2) if cerr else ''}, s, hit


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def select(arg):
    lab, ids = labels_by_split('train')
    thr = json.loads(SCORING.read_text())['threshold']['value']
    ident, ref = load(IDENTITY, set(ids))
    base = metrics(lab, ident, ids, thr)[0]
    for m in methods(arg):
        d = default_params(m)
        rows = []
        for stage in ('grid', 'combo'):
            for cfg in sorted(cfg_dir(m, stage).glob(f"{SPECS[m]['short']}-*.yaml")) if cfg_dir(m, stage).exists() else []:
                rd = f"runs/{SPECS[m]['ws']}/sweep-v1-{cfg.stem}"
                if not (ROOT / rd / 'predictions.json').exists():
                    continue
                params = yaml.safe_load(cfg.read_text())['params']
                preds, _ = load(rd, set(ids), ref)
                rows.append({'setting': cfg.stem, 'stage': stage, **metrics(lab, preds, ids, thr)[0],
                             'changed': sum(params[k] != d[k] for k in d), 'params': params})
        key = lambda r: (-r['S'], -r['matched'], r['changed'])
        if not any(r['stage'] == 'combo' for r in rows):
            best = copy.deepcopy(d)
            for fam in SPECS[m]['families']:
                cands = [r for r in rows if all(r['params'][k] == d[k] for k in d if k != fam)]
                best[fam] = sorted(cands, key=key)[0]['params'][fam]
            if all(r['params'] != best for r in rows):
                write_config(m, best, 'combo')
                print(f'{m}: combined setting {name(m, best)} written; run it, then select again')
        top = sorted(rows, key=key)[0]
        ws = ROOT / 'workspaces' / SPECS[m]['ws'] / 'experiments/train-sweep-v1'
        write_csv(ws / f'{m}-train-results.csv', [{'setting': 'identity', 'stage': 'reference', **base, 'changed': '', 'params': ''}]
                  + [{**r, 'params': json.dumps(r['params'])} for r in sorted(rows, key=key)])
        choice = {'method': m, 'selected': top['setting'], 'params': top['params'], 'train_S': top['S'],
                  'train_matched': top['matched'], 'identity_train_S': base['S'], 'identity_train_matched': base['matched'],
                  'settings_scored': len(rows), 'rule': 'max mean(conf x IoU) on train; ties: matched, fewer changes',
                  'train_metrics': {k: top[k] for k in ('S', 'detected_any_conf', 'mean_conf_detected', 'mean_iou_detected', 'matched', 'balls', 'recall', 'ap50', 'kept', 'precision_lb')},
                  'identity_train_metrics': {k: base[k] for k in ('S', 'detected_any_conf', 'mean_conf_detected', 'mean_iou_detected', 'matched', 'balls', 'recall', 'ap50', 'kept', 'precision_lb')},
                  'default_train_metrics': next(({k: r[k] for k in ('S', 'detected_any_conf', 'mean_conf_detected', 'mean_iou_detected', 'matched', 'kept', 'precision_lb')}
                                                 for r in rows if r['setting'].endswith('-default')), None),
                  'combined_setting_pending': any(not (ROOT / f"runs/{SPECS[m]['ws']}/sweep-v1-{c.stem}/predictions.json").exists()
                                                  for c in (cfg_dir(m, 'combo').glob(f"{SPECS[m]['short']}-*.yaml")
                                                            if cfg_dir(m, 'combo').exists() else []))}
        (ws / f'{m}-choice.json').write_text(json.dumps(choice, indent=2) + '\n')
        vd = cfg_dir(m, 'validation'); vd.mkdir(parents=True, exist_ok=True)
        for old in vd.glob(f"{SPECS[m]['short']}-*.yaml"):
            old.unlink()
        src = next(cfg_dir(m, s) / f"{top['setting']}.yaml" for s in ('grid', 'combo')
                   if (cfg_dir(m, s) / f"{top['setting']}.yaml").exists())
        (vd / src.name).write_text(src.read_text())
        print(m, '->', top['setting'], 'S', top['S'], 'vs identity', base['S'], '| matched', top['matched'], 'vs', base['matched'])


def validate():
    lab, ids = labels_by_split('validation')
    thr = json.loads(SCORING.read_text())['threshold']['value']
    ident, ref = load(IDENTITY, set(ids))
    bi, si, hi = metrics(lab, ident, ids, thr)
    rows, summary = [], []
    for m in SPECS:
        ws = ROOT / 'workspaces' / SPECS[m]['ws'] / 'experiments/train-sweep-v1'
        ch = json.loads((ws / f'{m}-choice.json').read_text())
        default_preds, _ = load(SPECS[m]['default_run'], set(ids), ref)
        sel_dir = SPECS[m]['default_run'] if ch['selected'].endswith('-default') else \
            f"runs/{SPECS[m]['ws']}/sweep-v1-{ch['selected']}-val"
        sel_preds, _ = load(sel_dir, set(ids), ref)
        bd = metrics(lab, default_preds, ids, thr)[0]
        bs, ss, hs = metrics(lab, sel_preds, ids, thr)
        dS = [a - b for a, b in zip(ss, si)]; dR = [a - b for a, b in zip(hs, hi)]
        ciS, ciR = bootstrap_mean_ci(dS), bootstrap_mean_ci(dR)
        verdict = lambda ci: 'better' if ci[0] > 0 else ('worse' if ci[1] < 0 else 'no clear difference')
        for label, b in (('identity', bi), ('default', bd), ('selected', bs)):
            rows.append({'method': m, 'arm': label, 'setting': ch['selected'] if label == 'selected' else label, **b})
        summary.append({'method': m, 'selected': ch['selected'], 'train_S': ch['train_S'], 'identity_train_S': ch['identity_train_S'],
                        'train_matched': ch['train_matched'], 'identity_train_matched': ch['identity_train_matched'],
                        'val_S': bs['S'], 'identity_val_S': bi['S'], 'val_dS': round(statistics.mean(dS), 4),
                        'val_dS_ci': f'[{ciS[0]:.3f}, {ciS[1]:.3f}]', 'val_dS_verdict': verdict(ciS),
                        'val_matched': bs['matched'], 'identity_val_matched': bi['matched'],
                        'val_dRecall_ci': f'[{ciR[0]:.2f}, {ciR[1]:.2f}]', 'val_dRecall_verdict': verdict(ciR)})
        write_csv(ws / f'{m}-validation-results.csv', [r for r in rows if r['method'] == m])
    write_csv(OUT / 'validation.csv', rows)
    write_csv(OUT / 'summary.csv', summary)
    for r in summary:
        print(r)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'run':
        run(sys.argv[2], sys.argv[3])
    elif cmd == 'select':
        select(sys.argv[2])
    elif cmd == 'validate':
        validate()
