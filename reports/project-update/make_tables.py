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

    # Best setting per method (selected on train by EVALUATION_PLAN_ADDENDUM_2), one table per workspace.
    ws_of = {'msr': 'illumination', 'clahe': 'contrast', 'wiener': 'deblurring', 'rl': 'deblurring'}
    label = {'msr': 'MSR', 'clahe': 'CLAHE', 'wiener': 'Wiener', 'rl': 'RL'}
    for ws in ('illumination', 'contrast', 'deblurring'):
        rows, ident = [], None
        for m in [m for m, w in ws_of.items() if w == ws]:
            cp = ROOT / 'workspaces' / ws / 'experiments/train-sweep-v1' / f'{m}-choice.json'
            if not cp.exists():
                continue
            ch = json.loads(cp.read_text())
            ident = ident or ch['identity_train_metrics']
            d, t = ch['default_train_metrics'], ch['train_metrics']
            rows.append({'method': label[m], 'setting': 'default', 'S': f"{d['S']:.3f}", 'balls found': f"{d['matched']}/{t['balls']}",
                         'boxes kept': d['kept'], 'prec. ≥': f"{d['precision_lb']:.2f}"})
            rows.append({'method': label[m], 'setting': '★ ' + ch['selected'].split('-', 1)[1].replace('_', ' '),
                         'S': f"{t['S']:.3f}", 'balls found': f"{t['matched']}/{t['balls']}", 'boxes kept': t['kept'],
                         'prec. ≥': f"{t['precision_lb']:.2f}"})
        if rows:
            rows.insert(0, {'method': 'identity', 'setting': '—', 'S': f"{ident['S']:.3f}",
                            'balls found': f"{ident['matched']}/{ident['balls']}", 'boxes kept': ident['kept'],
                            'prec. ≥': f"{ident['precision_lb']:.2f}"})
            write(f'best-{ws}.csv', rows)
    print('wrote method-status.csv and split-summary.csv')


if __name__ == '__main__':
    main()
