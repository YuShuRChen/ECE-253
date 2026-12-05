"""Evaluate the design-A fine-tuned checkpoint on four arms (see PLAN.md).

    uv run --frozen --extra detector python workspaces/contrast/experiments/finetune-a-v1/evaluate.py run validation
    uv run --frozen --extra detector python workspaces/contrast/experiments/finetune-a-v1/evaluate.py score validation
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
from analysis.best_settings import SUBSET, labels_by_split, load, metrics, write_csv  # noqa: E402
from analysis.secondary_metrics import bootstrap_mean_ci  # noqa: E402

EXP = ROOT / 'workspaces/contrast/experiments'
ARMS = {
    'original': ROOT / 'configs/identity.yaml',
    'clahe-Lb': EXP / 'contrast-adapt-v1/configs/clahe-Lb-clip1-tile16_16-s0p5.yaml',
    'decorrelation': EXP / 'contrast-robust-v6/configs/decorrelation-nocomp-noclip-s0p25.yaml',
    'combo': EXP / 'contrast-combo-v1/configs/combo-clahe-then-decorr-s0p25.yaml',
}
DETECTOR = HERE / 'detector-finetuned.yaml'
THRESHOLD = 0.25


def run_dir(arm, split):
    workspace = 'shared' if arm == 'original' else 'contrast'
    return ROOT / 'runs' / workspace / f"ft-a-v1-{arm}{'-val' if split == 'validation' else ''}"


def run(split):
    for arm, cfg in ARMS.items():
        out = run_dir(arm, split)
        if (out / 'predictions.json').exists():
            continue
        steps = [] if (out / 'run.json').exists() else [
            ['process', '--config', str(cfg.relative_to(ROOT)), '--frames', str(SUBSET[split].relative_to(ROOT)),
             '--run-id', out.name]]
        steps.append(['detect', '--run', str(out.relative_to(ROOT)), '--config', str(DETECTOR.relative_to(ROOT))])
        for args in steps:
            subprocess.run(['uv', 'run', '--frozen', '--extra', 'detector', 'ece253', *args], cwd=ROOT, check=True)


def score(split):
    lab, ids = labels_by_split(split)
    rows, ref, base = [], None, None
    for arm in ARMS:
        preds, inv = load(run_dir(arm, split).relative_to(ROOT), set(ids), ref)
        ref = ref or inv
        m, s, _ = metrics(lab, preds, ids, THRESHOLD)
        base = base or s
        diffs = [a - b for a, b in zip(s, base)]
        lo, hi = bootstrap_mean_ci(diffs)
        m.update(dS=round(sum(diffs) / len(diffs), 4), dS_ci95=f'[{lo:.4f}, {hi:.4f}]')
        rows.append({'arm': arm, **m})
        print(f"{arm:14s} S={m['S']:.4f} dS={m['dS']:+.4f} {m['dS_ci95']} found@0.25={m['matched']}/{m['balls']} "
              f"AP50={m['ap50']} kept={m['kept']} conf={m['mean_conf_detected']} iou={m['mean_iou_detected']}")
    write_csv(HERE / f'{split}-results.csv', rows)


if __name__ == '__main__':
    action, split = sys.argv[1], sys.argv[2]
    (run if action == 'run' else score)(split)
