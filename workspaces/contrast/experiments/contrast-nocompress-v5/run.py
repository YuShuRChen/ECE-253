"""Contrast experiment runner (copy per experiment folder): process + detect each config on a split, then score (see PLAN.md).

    uv run --frozen --extra detector python workspaces/contrast/experiments/contrast-nocompress-v5/run.py run train
    uv run --frozen --extra detector python workspaces/contrast/experiments/contrast-nocompress-v5/run.py score train
    uv run --frozen --extra detector python workspaces/contrast/experiments/contrast-nocompress-v5/run.py run validation --only <names>

Identity is rerun under the same code snapshot so every arm is paired with it.
Scoring reuses analysis/best_settings.py (S, frozen threshold, reviewed labels).
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
from analysis.secondary_metrics import bootstrap_mean_ci  # noqa: E402
from analysis.best_settings import SUBSET, SCORING, labels_by_split, load, metrics, write_csv  # noqa: E402
import json  # noqa: E402

PREFIX = HERE.name.removeprefix('contrast-')
CONFIGS = [ROOT / 'configs/identity.yaml'] + sorted((HERE / 'configs').glob('*.yaml'))


def run_dir(cfg, split):
    stem = cfg.stem
    workspace = 'shared' if stem == 'identity' else 'contrast'
    return ROOT / 'runs' / workspace / f"{PREFIX}-{stem}{'-val' if split == 'validation' else ''}"


def selected(only):
    return [c for c in CONFIGS if not only or c.stem in only or c.stem == 'identity']


def run(split, only):
    for cfg in selected(only):
        out = run_dir(cfg, split)
        if (out / 'predictions.json').exists():
            continue
        for args in (['process', '--config', str(cfg.relative_to(ROOT)), '--frames', str(SUBSET[split].relative_to(ROOT)),
                      '--run-id', out.name],
                     ['detect', '--run', str(out.relative_to(ROOT))]):
            subprocess.run(['uv', 'run', '--frozen', '--extra', 'detector', 'ece253', *args], cwd=ROOT, check=True)


def score(split, only):
    lab, ids = labels_by_split(split)
    thr = json.loads(SCORING.read_text())['threshold']['value']
    rows, ref, base = [], None, None
    for cfg in selected(only):
        rd = run_dir(cfg, split).relative_to(ROOT)
        preds, inv = load(rd, set(ids), ref)
        ref = ref or inv
        m, s, _ = metrics(lab, preds, ids, thr)
        base = base or s
        diffs = [a - b for a, b in zip(s, base)]
        lo, hi = bootstrap_mean_ci(diffs)
        m.update(dS=round(sum(diffs) / len(diffs), 4), dS_ci95=f'[{lo:.4f}, {hi:.4f}]',
                 frames_better=sum(d > 1e-12 for d in diffs), frames_worse=sum(d < -1e-12 for d in diffs))
        rows.append({'setting': cfg.stem, **m})
        print(f"{cfg.stem:40s} S={m['S']:.4f} dS={m['dS']:+.4f} {m['dS_ci95']} matched={m['matched']}/{m['balls']} "
              f"kept={m['kept']} better/worse={m['frames_better']}/{m['frames_worse']}")
    write_csv(HERE / f'{split}-results.csv', rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['run', 'score']); p.add_argument('split', choices=['train', 'validation'])
    p.add_argument('--only', nargs='*', default=[])
    a = p.parse_args()
    (run if a.action == 'run' else score)(a.split, a.only)
