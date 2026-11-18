"""Derive the small deck tables from repository files (never typed by hand).

- data/method-status.csv: owner/method/status from workspaces/*/configs/*.yaml
- data/split-summary.csv: per-split frame/video/session/geometry/input from
  data/frames/seven100-v1/frames.json

    uv run --with pyyaml python reports/project-update/make_tables.py
"""
import csv
import json
from collections import OrderedDict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / 'data'
OWNERS = OrderedDict([('illumination', ('Glare', 'Yu-Shu')), ('deblurring', ('Motion blur', 'Chi-Han')),
                      ('contrast', ('Look-alike bg', 'Yuan Lin'))])
NAMES = {'msr': 'MSR', 'uformer': 'Uformer', 'wiener': 'Wiener', 'richardson_lucy': 'Richardson–Lucy',
         'clahe': 'CLAHE', 'decorrelation': 'Decorrelation'}


def pretty(base, params):
    """Human-readable difference between a config and the default."""
    names = {'length_px': lambda v: f'kernel {v} px', 'angle_deg': lambda v: f'kernel {v}°',
             'regularization': lambda v: f'λ {v:g}', 'iterations': lambda v: f'{v} iterations',
             'sigmas': lambda v: 'σ {' + ', '.join(f'{x:g}' for x in v) + '}',
             'percentiles': lambda v: f'percentiles ({v[0]:g}, {v[1]:g})',
             'clip_limit': lambda v: f'clip {v:g}', 'tile_grid': lambda v: f'tiles {v[0]}×{v[1]}'}
    diff = [names.get(k, lambda v: f'{k} {v}')(params[k]) for k in params if params[k] != base.get(k)]
    return ', '.join(diff) or 'default'


def write(name, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)


def main():
    rows = []
    for ws, (problem, owner) in OWNERS.items():
        cfgs = [yaml.safe_load(c.read_text()) for c in sorted((ROOT / 'workspaces' / ws / 'configs').glob('*.yaml'))]
        # canonical order: MSR, Uformer | Wiener, RL | CLAHE, decorrelation
        cfgs.sort(key=lambda c: list(NAMES).index(c['method']))
        if len(cfgs) != 2:
            raise ValueError(f'{ws}: expected exactly two methods')
        st = lambda c: 'runs' if c['status'] == 'implemented' else c['status']
        rows.append({'owner': owner, 'failure mode': problem,
                     'method 1': NAMES[cfgs[0]['method']], 'status 1': st(cfgs[0]),
                     'method 2': NAMES[cfgs[1]['method']], 'status 2': st(cfgs[1])})
    write('method-status.csv', rows)

    frames = json.loads((ROOT / 'data/frames/seven100-v1/frames.json').read_text())['frames']
    out = []
    for split in ('train', 'validation'):
        fs = [f for f in frames if f['split'] == split]
        out.append({'split': split, 'frames': len(fs), 'videos': len({f['video_id'] for f in fs}),
                    'session': ', '.join(sorted({f['session_id'] for f in fs})),
                    'native size': ', '.join(sorted({f"{f['width']}x{f['height']}" for f in fs})),
                    'input': ', '.join(sorted({f['source_domain'] for f in fs}))})
    write('split-summary.csv', out)

    per_frame = ROOT / 'results/seven100-v1-review1/per-frame.csv'
    if per_frame.exists():
        with open(per_frame, newline='') as f:
            pf = {}
            for r in csv.DictReader(f):
                pf.setdefault(r['method'], {})[r['frame_id']] = r
        paired = []
        for m in [k for k in pf if k != 'identity']:
            for split in ('train', 'validation'):
                ids = [k for k, r in pf['identity'].items() if r['split'] == split]
                d = [int(pf[m][k]['matched']) - int(pf['identity'][k]['matched']) for k in ids]
                paired.append({'method': m, 'split': split, 'frames': len(ids), 'gained': sum(x > 0 for x in d),
                               'lost': sum(x < 0 for x in d), 'same': sum(x == 0 for x in d)})
        write('paired-outcomes.csv', paired)

    # Default vs best config per method (best chosen on training frames, EVALUATION_PLAN_ADDENDUM_2).
    ws_of = {'msr': 'illumination', 'clahe': 'contrast', 'wiener': 'deblurring', 'rl': 'deblurring'}
    label = {'msr': 'MSR', 'clahe': 'CLAHE', 'wiener': 'Wiener', 'rl': 'RL'}
    kpi = []
    for m, ws in ws_of.items():
        base = yaml.safe_load((ROOT / 'workspaces' / ws / 'configs' / {'rl': 'richardson_lucy.yaml'}.get(m, f'{m}.yaml')).read_text())['params']
        cp = ROOT / 'workspaces' / ws / 'experiments/train-sweep-v1' / f'{m}-choice.json'
        if not cp.exists():
            continue
        ch = json.loads(cp.read_text())
        d, t, o = ch['default_train_metrics'], ch['train_metrics'], ch['identity_train_metrics']
        kpi.append({'method': m, 'label': label[m], 'workspace': ws, 'best_config': pretty(base, ch['params']),
                    'balls': t['balls'], 'original_found': o['matched'], 'default_found': d['matched'],
                    'best_found': t['matched'], 'gain': t['matched'] - d['matched'],
                    'original_S': round(o['S'], 3), 'default_S': round(d['S'], 3), 'best_S': round(t['S'], 3),
                    'original_conf': o['mean_conf_detected'], 'default_conf': d['mean_conf_detected'], 'best_conf': t['mean_conf_detected'],
                    'original_iou': o['mean_iou_detected'], 'default_iou': d['mean_iou_detected'], 'best_iou': t['mean_iou_detected'],
                    'original_extra': o['kept'] - o['matched'], 'default_extra': d['kept'] - d['matched'],
                    'best_extra': t['kept'] - t['matched']})
    if kpi:
        write('kpi.csv', kpi)
    for ws in ('illumination', 'contrast', 'deblurring'):
        rows = [r for r in kpi if r['workspace'] == ws]
        if not rows:
            continue
        o = rows[0]
        def row(name, pre, r):
            return {'config': name, 'found': f"{r[pre + '_found']}/{r['balls']}", 'conf': f"{r[pre + '_conf']:.2f}",
                    'IoU': f"{r[pre + '_iou']:.2f}", 'S': f"{r[pre + '_S']:.3f}", 'extra': r[pre + '_extra']}
        table = [row('original frame', 'original', o)]
        for r in rows:
            table += [row(f"{r['label']} default", 'default', r), row(f"{r['label']} best ★", 'best', r)]
        write(f'best-{ws}.csv', table)
    # S = (detected / 90) x mean(conf x IoU | detected): where each method's S comes from.
    dec = []
    for m, ws in ws_of.items():
        cp = ROOT / 'workspaces' / ws / 'experiments/train-sweep-v1' / f'{m}-choice.json'
        if not cp.exists():
            continue
        ch = json.loads(cp.read_text())
        for arm, r in (('original', ch['identity_train_metrics']), ('default', ch['default_train_metrics']),
                       ('best', ch['train_metrics'])):
            det = r['detected_any_conf']
            dec.append({'method': m, 'label': label[m], 'arm': arm, 'detected': det, 'balls': 90,
                        'quality': round(r['S'] / (det / 90), 4) if det else 0.0, 'S': r['S']})
    if dec:
        best = [r for r in dec if r['arm'] == 'best']
        orig = next(r for r in dec if r['arm'] == 'original')
        dec.append({'method': 'all', 'label': 'summary', 'arm': 'best-range', 'detected': f"{min(r['detected'] for r in best)}–{max(r['detected'] for r in best)}",
                    'balls': 90, 'quality': f"{min(r['quality'] for r in best):.2f}–{max(r['quality'] for r in best):.2f}", 'S': ''})
        dec.append({'method': 'all', 'label': 'summary', 'arm': 'original', 'detected': orig['detected'], 'balls': 90,
                    'quality': f"{orig['quality']:.2f}", 'S': orig['S']})
        write('s-decomposition.csv', dec)
    vsum0 = ROOT / 'results/best-settings-v1/summary.csv'
    if vsum0.exists() and kpi:
        with open(vsum0, newline='') as f:
            verdict = {r['method']: r['val_dS_verdict'] for r in csv.DictReader(f)}
        word = {'no clear difference': '≈ original', 'worse': 'lower', 'better': 'higher'}
        by = {r['method']: r for r in kpi}
        comp = []
        for m, lab, owner in (('msr', 'MSR', 'Yu-Shu'), ('uformer', 'Uformer', 'Yu-Shu'), ('wiener', 'Wiener', 'Chi-Han'),
                              ('rl', 'RL', 'Chi-Han'), ('clahe', 'CLAHE', 'Yuan Lin'), ('decorrelation', 'Decorrelation', 'Yuan Lin')):
            if m in by:
                comp.append({'method': lab, 'best config': by[m]['best_config'], 'S train': f"{float(by[m]['best_S']):.3f}",
                             'validation': word.get(verdict.get(m, ''), verdict.get(m, ''))})
            else:
                comp.append({'method': lab, 'best config': 'to be added', 'S train': '—', 'validation': 'to be added'})
        write('comparison.csv', comp)
    vsum = ROOT / 'results/best-settings-v1/summary.csv'
    if vsum.exists() and kpi:
        pretty_of = {r['method']: r['best_config'] for r in kpi}
        with open(vsum, newline='') as f:
            vrows = list(csv.DictReader(f))
        write('validation-best.csv', [{'method': label[r['method']], 'best config': pretty_of.get(r['method'], r['selected']),
                                       'found': f"{r['val_matched']}/10", 'original': f"{r['identity_val_matched']}/10",
                                       'ΔS': f"{float(r['val_dS']):+.3f}", '95% CI': '[' + ', '.join(f'{float(x):+.2f}' for x in r['val_dS_ci'].strip('[]').split(',')) + ']', 'verdict': r['val_dS_verdict']}
                                      for r in vrows])
    print('wrote method-status.csv and split-summary.csv')


if __name__ == '__main__':
    main()
