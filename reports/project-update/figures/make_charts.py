"""Hand-drawn result charts, read only from results/seven100-v1-review1/*.csv.

    uv run --with matplotlib python reports/project-update/figures/make_charts.py
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

HERE = Path(__file__).resolve().parent
RES = HERE.parents[2] / 'results/seven100-v1-review1'
BG, INK, GRAY = '#F6F1E7', '#1F2A44', '#6B7280'
COLOR = {'identity': '#9CA3AF', 'msr': '#B7791F', 'wiener': '#0F7C80', 'rl': '#14B8A6', 'clahe': '#2563EB'}
LABEL = {'identity': 'identity', 'msr': 'MSR', 'wiener': 'Wiener', 'rl': 'RL', 'clahe': 'CLAHE'}
ORDER = ['identity', 'msr', 'wiener', 'rl', 'clahe']


def rows(name):
    with open(RES / name, newline='') as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(HERE / name, dpi=200, bbox_inches='tight', facecolor=BG)
    plt.close(fig)
    print('wrote', name)


def recall_chart():
    s = {(r['method'], r['split']): r for r in rows('summary.csv')}
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.6), sharey=True)
    fig.patch.set_facecolor(BG)
    for ax, split in zip(axes, ('train', 'validation')):
        ax.set_facecolor(BG)
        vals = [float(s[(m, split)]['recall_at_thr']) for m in ORDER]
        bars = ax.bar(range(len(ORDER)), vals, color=[COLOR[m] for m in ORDER], edgecolor=INK, lw=1.5)
        for b, m in zip(bars, ORDER):
            r = s[(m, split)]
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.02, f"{r['matched']}/{r['references']}",
                    ha='center', fontsize=12, color=INK)
        ax.set_xticks(range(len(ORDER)), [LABEL[m] for m in ORDER], fontsize=12)
        ax.set_title(f'{split} ({s[("identity", split)]["references"]} balls)', fontsize=15, color=INK)
        ax.set_ylim(0, 1.1)
    axes[0].set_ylabel('recall at the frozen threshold', fontsize=13)
    save(fig, 'recall-by-method.png')


def paired_chart(methods, name):
    """Per member: balls found only after processing vs lost, relative to identity, per split."""
    pf = {}
    for r in rows('per-frame.csv'):
        pf.setdefault(r['method'], {})[r['frame_id']] = r
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.3))
    fig.patch.set_facecolor(BG)
    for ax, split in zip(axes, ('train', 'validation')):
        ax.set_facecolor(BG)
        ids = [k for k, r in pf['identity'].items() if r['split'] == split]
        gained = [sum(int(pf[m][k]['matched']) > int(pf['identity'][k]['matched']) for k in ids) for m in methods]
        lost = [sum(int(pf[m][k]['matched']) < int(pf['identity'][k]['matched']) for k in ids) for m in methods]
        x = list(range(len(methods)))
        ax.bar([i - 0.18 for i in x], gained, width=0.34, color='#0F7C80', edgecolor=INK, lw=1.3, label='found only after processing')
        ax.bar([i + 0.18 for i in x], lost, width=0.34, color='#B42318', edgecolor=INK, lw=1.3, label='lost after processing')
        for i in x:
            ax.text(i - 0.18, gained[i] + 0.2, str(gained[i]), ha='center', fontsize=12)
            ax.text(i + 0.18, lost[i] + 0.2, str(lost[i]), ha='center', fontsize=12)
        ax.set_xticks(x, [LABEL[m] for m in methods], fontsize=12)
        ax.set_xlim(-0.7, len(methods) - 0.3)
        ax.set_title(f'{split} ({len(ids)} frames)', fontsize=13, color=INK)
        ax.set_ylim(0, max(gained + lost + [1]) * 1.3 + 0.5)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    axes[0].set_ylabel('balls vs identity', fontsize=12)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, fontsize=11, frameon=False, loc='upper center', ncol=2, bbox_to_anchor=(0.5, 1.1))
    save(fig, name)


def best_chart(workspace, color):
    """Default -> best config on S, mean confidence and mean IoU, against the original frame (dashed)."""
    kpi_path = HERE.parent / 'data/kpi.csv'
    if not kpi_path.exists():
        return
    with open(kpi_path, newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['workspace'] == workspace]
    if not rows:
        return
    metrics = [('S', 'score S (conf × IoU)', 3), ('conf', 'mean confidence', 2), ('iou', 'mean IoU', 2)]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4 + 1.0 * (len(rows) - 1)), sharey=True)
    fig.patch.set_facecolor(BG)
    for ax, (key, title, nd) in zip(axes, metrics):
        ax.set_facecolor(BG)
        orig = float(rows[0][f'original_{key}'])
        vals = [orig]
        for i, r in enumerate(rows):
            y = len(rows) - 1 - i
            d, bst = float(r[f'default_{key}']), float(r[f'best_{key}'])
            vals += [d, bst]
            ax.annotate('', xy=(bst, y), xytext=(d, y),
                        arrowprops=dict(arrowstyle='-|>', lw=2.5, color=color, mutation_scale=18, shrinkA=6, shrinkB=6))
            ax.plot([d], [y], 'o', ms=11, color='#9CA3AF', mec=INK, mew=1, zorder=3)
            ax.plot([bst], [y], 'o', ms=13, color=color, mec=INK, mew=1, zorder=3)
            ax.text(bst, y + 0.22, f'{bst:.{nd}f}', ha='center', va='bottom', fontsize=12, color=INK, weight='bold')
            ax.text(d, y - 0.24, f'{d:.{nd}f}', ha='center', va='top', fontsize=10, color=GRAY)
        ax.axvline(orig, ls='--', lw=1.8, color=INK)
        ax.text(orig, len(rows) - 0.45, f'original {orig:.{nd}f}', ha='center', va='bottom', fontsize=10, color=INK)
        span = max(vals) - min(vals) or 0.01
        ax.set_xlim(min(vals) - 0.35 * span, max(vals) + 0.35 * span)
        ax.set_ylim(-0.75, len(rows) - 0.05)
        ax.set_title(title, fontsize=13, color=INK, pad=18)
        ax.set_yticks([])
        ax.xaxis.set_major_locator(MaxNLocator(3))
        for side in ('left', 'right', 'top'):
            ax.spines[side].set_visible(False)
    axes[0].set_yticks(range(len(rows)), [r['label'] for r in reversed(rows)], fontsize=13)
    axes[0].tick_params(axis='y', length=0)
    for ax in axes:
        ax.tick_params(axis='y', length=0)
    fig.text(0.5, -0.1, 'grey dot = default config  ->  coloured dot = best config', ha='center', fontsize=11, color=GRAY)
    save(fig, f'best-{workspace}.png')


def decomposition_chart():
    """S = detection rate x quality per detected ball; default (hollow) -> best (filled) per method."""
    import numpy as np
    path = HERE.parent / 'data/s-decomposition.csv'
    if not path.exists():
        return
    with open(path, newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['method'] != 'all']
    col = {'msr': '#B7791F', 'clahe': '#2563EB', 'wiener': '#0F7C80', 'rl': '#14B8A6'}
    fig, ax = plt.subplots(figsize=(9, 6.2))
    fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    xs = np.linspace(28, 50, 200)
    for S in (0.08, 0.10, 0.12, 0.14):
        ax.plot(xs, S / (xs / 90), color='#D9D0BE', lw=1.6, zorder=1)
        x_top = S * 90 / 0.30          # where the curve leaves the top of the plot
        if 29.5 < x_top < 49.5:
            ax.text(x_top, 0.300, f'S = {S:.2f}', fontsize=11, color=GRAY, ha='center', va='bottom')
        elif 0.198 < S / (49.6 / 90) < 0.30:
            ax.text(49.6, S / (49.6 / 90) + 0.002, f'S = {S:.2f}', fontsize=11, color=GRAY, ha='right', va='bottom')
    orig = next(r for r in rows if r['arm'] == 'original')
    ox, oy = int(orig['detected']), float(orig['quality'])
    ax.axvline(ox, color=INK, ls='--', lw=1.4, zorder=1)
    ax.text(ox + 0.25, 0.236, f'original detector\nfinds {ox}', fontsize=11, color=INK, va='top')
    ax.plot([ox], [oy], marker='*', ms=20, color='#F2C14E', mec=INK, mew=1.2, zorder=6)
    ax.text(ox + 0.5, oy - 0.0005, 'original  ≈  CLAHE best', fontsize=12, color=INK, ha='left', va='center',
            bbox=dict(fc=BG, ec='none', pad=1), zorder=6)
    for m in ('msr', 'clahe', 'wiener', 'rl'):
        d = next(r for r in rows if r['method'] == m and r['arm'] == 'default')
        b = next(r for r in rows if r['method'] == m and r['arm'] == 'best')
        dx, dy, bx, by = int(d['detected']), float(d['quality']), int(b['detected']), float(b['quality'])
        ax.annotate('', xy=(bx, by), xytext=(dx, dy), arrowprops=dict(arrowstyle='-|>', lw=2.4, color=col[m],
                                                                    mutation_scale=20, shrinkA=7, shrinkB=8), zorder=3)
        ax.plot([dx], [dy], 'o', ms=12, mfc=BG, mec=col[m], mew=2.2, zorder=4)
        ax.plot([bx], [by], 'o', ms=14, color=col[m], mec=INK, mew=1, zorder=4)
        ax.text(dx - 0.45, dy, d['label'], fontsize=13, color=col[m], ha='right', va='center', weight='bold')
    ax.set_xlim(29, 50); ax.set_ylim(0.195, 0.31)
    ax.set_xlabel('balls detected (of 90 training balls)', fontsize=13)
    ax.set_ylabel('quality per detected ball (mean conf × IoU)', fontsize=13)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    for side in ('right', 'top'):
        ax.spines[side].set_visible(False)
    ax.text(29.4, 0.2, 'hollow = default config   filled = best config', fontsize=11, color=GRAY)
    save(fig, 'decomposition.png')


def validation_chart():
    """Best configs on the 10 validation frames: change in S vs the original frame, with 95% bootstrap CI."""
    path = HERE.parents[2] / 'results/best-settings-v1/summary.csv'
    if not path.exists():
        return
    with open(path, newline='') as f:
        rows = list(csv.DictReader(f))
    label = {'msr': 'MSR', 'clahe': 'CLAHE', 'wiener': 'Wiener', 'rl': 'RL'}
    fig, ax = plt.subplots(figsize=(10, 2.6))
    fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    for i, r in enumerate(rows):
        y = len(rows) - 1 - i
        d = float(r['val_dS']); lo, hi = (float(x) for x in r['val_dS_ci'].strip('[]').split(','))
        c = '#B42318' if r['val_dS_verdict'] == 'worse' else ('#0F7C80' if r['val_dS_verdict'] == 'better' else '#6B7280')
        ax.plot([lo, hi], [y, y], color=c, lw=3, solid_capstyle='round')
        ax.plot([d], [y], 'o', ms=11, color=c, mec=INK, mew=1)
        ax.text(hi + 0.006, y, r['val_dS_verdict'], va='center', fontsize=11, color=c)
    ax.axvline(0, color=INK, ls='--', lw=1.4)
    ax.text(0.002, len(rows) - 0.45, 'same as original', fontsize=10, color=INK)
    ax.set_yticks(range(len(rows)), [label[r['method']] for r in reversed(rows)], fontsize=12)
    ax.tick_params(axis='y', length=0)
    ax.set_xlabel('change in S vs original frame on validation (95% CI)', fontsize=11)
    ax.set_xlim(-0.27, 0.09); ax.set_ylim(-0.6, len(rows) - 0.4)
    for side in ('left', 'right', 'top'):
        ax.spines[side].set_visible(False)
    save(fig, 'validation-forest.png')


if __name__ == '__main__':
    plt.xkcd(scale=1.0, length=120, randomness=2)
    plt.rcParams['font.family'] = ['Comic Sans MS']
    recall_chart()
    paired_chart(['msr'], 'paired-illumination.png')
    paired_chart(['wiener', 'rl'], 'paired-deblurring.png')
    paired_chart(['clahe'], 'paired-contrast.png')
    best_chart('illumination', '#B7791F')
    best_chart('deblurring', '#0F7C80')
    best_chart('contrast', '#2563EB')
    decomposition_chart()
    validation_chart()
