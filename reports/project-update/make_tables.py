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
        for cfg in sorted((ROOT / 'workspaces' / ws / 'configs').glob('*.yaml')):
            c = yaml.safe_load(cfg.read_text())
            rows.append({'problem': problem, 'owner': owner, 'method': NAMES.get(c['method'], c['method']),
                         'status': 'runs' if c['status'] == 'implemented' else c['status']})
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
    print('wrote method-status.csv and split-summary.csv')


if __name__ == '__main__':
    main()
