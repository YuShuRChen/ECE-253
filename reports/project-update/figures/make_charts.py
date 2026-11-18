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
    """Default -> best config, in balls found, against the original frame (dashed line)."""
    kpi_path = HERE.parent / 'data/kpi.csv'
    if not kpi_path.exists():
        return
    with open(kpi_path, newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['workspace'] == workspace]
    if not rows:
        return
    fig, ax = plt.subplots(figsize=(8, 1.2 + 1.05 * len(rows)))
    fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    orig, n = int(rows[0]['original_found']), int(rows[0]['balls'])
    for i, r in enumerate(rows):
        y = len(rows) - 1 - i
        d, b = int(r['default_found']), int(r['best_found'])
        ax.annotate('', xy=(b, y), xytext=(d, y), arrowprops=dict(arrowstyle='-|>', lw=3, color=color, mutation_scale=22))
        ax.plot([d], [y], 'o', ms=13, color='#9CA3AF', mec=INK, mew=1.2, zorder=3)
        ax.plot([b], [y], 'o', ms=15, color=color, mec=INK, mew=1.2, zorder=3)
        ax.text(d, y - 0.32, f'default {d}', ha='center', va='top', fontsize=12, color=GRAY)
        ax.text(b, y + 0.28, f"best {b}  (+{b - d})" if b >= d else f'best {b}', ha='center', va='bottom', fontsize=13,
                color=INK, weight='bold')
        ax.text(min(d, b) - 1.2, y, r['label'], ha='right', va='center', fontsize=15, color=INK)
    ax.axvline(orig, ls='--', lw=2, color=INK)
    ax.text(orig, len(rows) - 0.35, f'original frame {orig}', ha='center', va='bottom', fontsize=12, color=INK)
    lo = min(int(r['default_found']) for r in rows)
    ax.set_xlim(lo - 8, max(orig, max(int(r['best_found']) for r in rows)) + 3)
    ax.set_ylim(-0.8, len(rows) - 0.1)
    ax.set_yticks([])
    for side in ('left', 'right', 'top'):
        ax.spines[side].set_visible(False)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel(f'balls found (of {n} training balls)', fontsize=12)
    save(fig, f'best-{workspace}.png')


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
