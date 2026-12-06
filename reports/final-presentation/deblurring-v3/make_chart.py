"""Deblurring v3 slide: the tuning chart and the detection-metrics table.

Reads only the frozen train-sweep-v3 result CSVs (no hand-typed numbers). If they are not in the
working tree, they are read from a git ref (default: member/chi-han-deblurring).

    uv run --frozen python reports/final-presentation/deblurring-v3/make_chart.py [git-ref]

Writes next to this file:
- deblurring-v3-tuning.png: training ΔS of every setting tried, with the v1 -> blend -> ★ path;
- slide-table.json / slide-table.md: S, recall, precision, AP50 as training / new validation, with
  ▲▼ where the 95 % paired bootstrap CI of the difference to the original frame excludes 0.
"""
import csv
import io
import json
import subprocess
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MultipleLocator  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
V3 = 'workspaces/deblurring/experiments/train-sweep-v3'
REF = sys.argv[1] if len(sys.argv) > 1 else 'member/chi-han-deblurring'
BG, INK, GRAY = '#F6F1E7', '#1F2A44', '#6B7280'   # deck colours (reports/project-update/figures)

WIENER, RL = 'wiener-l11-lam0p1-s0p5-roi', 'rl-l7-s0p25-roi'
ARMS = [('original frame', 'identity'), ('Wiener ★', WIENER), ('RL ★', RL),
        ('orig. + Wiener ★', f'fuse-identity+{WIENER}'), ('orig. + RL ★', f'fuse-identity+{RL}')]
NEW_VAL = 'new (eleven-v1)'
METRICS = ['S', 'recall', 'precision', 'AP50']


def text(name):
    path = ROOT / V3 / name
    return path.read_text() if path.exists() else subprocess.run(
        ['git', 'show', f'{REF}:{V3}/{name}'], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def read(name):
    return list(csv.DictReader(io.StringIO(text(name))))


def ci(value):
    lo, hi = (float(x) for x in value.strip('[]').split(','))
    return lo, hi


def verdict(lo, hi):
    """Same rule as posthoc_metrics.excludes_zero: a CI that touches 0 (e.g. [+0.0000, ...]) is n.s."""
    return 'better' if lo > 0 else 'worse' if hi < 0 else 'n.s.'


def half_up(x, nd=3):
    """Round the CSV's decimal string half-up (float formatting would round 0.0255 down)."""
    return Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)


def signed(x, nd=3):
    return f'{half_up(x, nd):+.{nd}f}'.replace('-', '−')


def tuning_chart():
    """Training ΔS of every setting per backend; the v1 setting -> Phase-A ★ -> final ★ path is marked."""
    rows = {r['setting']: r for r in read('train-results.csv')}
    choice = json.loads(text('choice.json'))['choice']
    n = int(rows['identity']['balls'])
    others = [r for r in rows.values() if r['setting'] != 'identity']
    all_below = all(ci(r['dS_ci95'])[1] < 0 for r in others)
    fig, ax = plt.subplots(figsize=(4.6, 2.3))
    fig.patch.set_facecolor(BG)
    ax.patch.set_visible(False)  # xkcd strokes the axes patch white; the figure already has BG
    counts = {}
    for y, backend, label in ((1, 'wiener', 'Wiener'), (0, 'rl', 'RL')):
        c = choice[backend]
        v1 = next(r for r in others if r['backend'] == backend and r['stage'] == 'reference')
        blend = rows[c['phaseA_star']]
        path = [(v1, 'v1'), (blend, f"s = {json.loads(blend['params'])['strength']:g}"), (rows[c['final_star']], '★')]
        named = {r['setting'] for r, _ in path}
        rest = [r for r in others if r['backend'] == backend and r['setting'] not in named]
        counts[label] = len(rest) + len(path)
        ax.plot([float(r['dS']) for r in rest], [y] * len(rest), 'o', ms=5, color='#C9C2B4', mec='none', zorder=2)
        xs = [float(r['dS']) for r, _ in path]
        for a, b in zip(xs, xs[1:]):
            ax.annotate('', xy=(b, y), xytext=(a, y), zorder=3,
                        arrowprops=dict(arrowstyle='-|>', lw=1.5, color=GRAY, mutation_scale=11, shrinkA=6, shrinkB=8))
        lo, hi = ci(path[2][0]['dS_ci95'])
        ax.plot([lo, hi], [y, y], color='#B8860B', lw=1.8, solid_capstyle='round', zorder=2.5)
        ax.plot([xs[0]], [y], 'o', ms=8, mfc=BG, mec=INK, mew=1.6, zorder=4)
        ax.plot([xs[1]], [y], 'o', ms=8, color='#8F8A80', mec=INK, mew=1, zorder=4)
        ax.plot([xs[2]], [y], '*', ms=15, color='#F2C14E', mec=INK, mew=1, zorder=5)
        for k, (x, (r, name)) in enumerate(zip(xs, path)):
            above = k == len(path) - 1  # the ★ label goes above its marker so it cannot collide
            ax.text(x, y + (0.18 if above else -0.16), f"{name}\n{signed(r['dS'])}", ha='center',
                    va='bottom' if above else 'top', fontsize=8.5, color=INK, weight='bold' if above else 'normal',
                    linespacing=1.0)
    ax.axvline(0, color=INK, ls='--', lw=1.3, zorder=1)
    ax.text(0, 1.62, 'original frame', ha='center', va='bottom', fontsize=9, color=INK)
    ax.set_yticks([0, 1], ['RL', 'Wiener'], fontsize=11.5, color=INK)
    ax.tick_params(axis='y', length=0)
    ax.set_ylim(-0.78, 1.66)
    ax.xaxis.set_major_locator(MultipleLocator(0.01))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: '0' if abs(x) < 1e-12 else signed(x, 2)))
    ax.tick_params(axis='x', labelsize=9, colors=INK, pad=1)
    ax.set_xlabel(f'change in S vs original frame (training, {n} frames)', fontsize=9.5, color=INK, labelpad=2)
    for side in ('left', 'right', 'top'):
        ax.spines[side].set_visible(False)
    note = '○ v1: full strength, whole frame  →  ● blended (s), whole frame  →  ★ blended + ROI\n' \
           'light dots = other settings tried · gold line = 95% CI of ★'
    if all_below:
        note += f' · all {len(others)} settings: CI below 0'
    fig.text(0.5, -0.1, note, ha='center', fontsize=8, color=GRAY, linespacing=1.3)
    fig.tight_layout(pad=0.3)
    out = HERE / 'deblurring-v3-tuning.png'
    fig.savefig(out, dpi=300, bbox_inches='tight', facecolor=BG)
    plt.close(fig)
    print('wrote', out.relative_to(ROOT), '| settings per backend:', counts, '| all CIs below 0:', all_below)


def slide_table():
    train_s = {r['setting']: r for r in read('fusion-train-results.csv')}
    val_s = {r['setting']: r for r in read('validation-results-by-subset-posthoc.csv') if r['subset'] == NEW_VAL}
    std = {(r['set'], r['arm']): r for r in read('posthoc-standard-metrics.csv')}
    n_train, n_val = int(train_s['identity']['balls']), int(val_s['identity']['balls'])
    sets = {'train': f'train ({n_train})', 'val': f'val new ({n_val})'}
    assert all((s, 'identity') in std for s in sets.values()), 'frame counts differ between CSVs'

    def cell(split, arm, metric):
        if metric == 'S':
            r = (train_s if split == 'train' else val_s)[arm]
            value, band = r['S'], r['dS_ci95']
        else:
            r = std[(sets[split], arm)]
            value, band = r[metric], r[f'ci_{metric}']
        mark = '' if arm == 'identity' else {'better': '▲', 'worse': '▼', 'n.s.': ''}[verdict(*ci(band))]
        return f'{half_up(value):.3f}{mark}'

    rows = [{'config': label, 'setting': arm,
             'cells': {m: {s: cell(s, arm, m) for s in ('train', 'val')} for m in METRICS}} for label, arm in ARMS]
    table = {'metrics': METRICS, 'splits': {'train': n_train, 'val': n_val}, 'rows': rows,
             'sources': ['fusion-train-results.csv (S, training)',
                         'validation-results-by-subset-posthoc.csv (S, new validation)',
                         'posthoc-standard-metrics.csv (recall, precision, AP50)']}
    (HERE / 'slide-table.json').write_text(json.dumps(table, ensure_ascii=False, indent=2) + '\n')
    lines = ['| config | ' + ' | '.join(f'{m} train | {m} val' for m in METRICS) + ' |',
             '|---|' + '---:|' * (2 * len(METRICS))]
    for r in rows:
        lines.append(f"| {r['config']} | " + ' | '.join(f"{r['cells'][m]['train']} | {r['cells'][m]['val']}"
                                                       for m in METRICS) + ' |')
    (HERE / 'slide-table.md').write_text('<!-- generated by make_chart.py; ▲▼ = 95 % CI of the difference to the '
                                         'original frame excludes 0 -->\n' + '\n'.join(lines) + '\n')
    print('wrote slide-table.json, slide-table.md')
    print('\n'.join(lines))


if __name__ == '__main__':
    plt.xkcd(scale=0.5, length=120, randomness=1)
    plt.rcParams['font.family'] = ['Comic Sans MS', 'DejaVu Sans']
    tuning_chart()
    slide_table()
