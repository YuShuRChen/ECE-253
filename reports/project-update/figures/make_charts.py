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


def paired_chart():
    pf = {}
    for r in rows('per-frame.csv'):
        pf.setdefault(r['method'], {})[r['frame_id']] = r
    methods = ['wiener', 'rl']
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.6), sharey=False)
    fig.patch.set_facecolor(BG)
    for ax, split in zip(axes, ('train', 'validation')):
        ax.set_facecolor(BG)
        ids = [k for k, r in pf['identity'].items() if r['split'] == split]
        gained = [sum(int(pf[m][k]['matched']) > int(pf['identity'][k]['matched']) for k in ids) for m in methods]
        lost = [sum(int(pf[m][k]['matched']) < int(pf['identity'][k]['matched']) for k in ids) for m in methods]
        x = range(len(methods))
        ax.bar([i - 0.18 for i in x], gained, width=0.34, color='#0F7C80', edgecolor=INK, lw=1.5, label='ball found only after deblurring')
        ax.bar([i + 0.18 for i in x], lost, width=0.34, color='#B42318', edgecolor=INK, lw=1.5, label='ball lost after deblurring')
        for i in x:
            ax.text(i - 0.18, gained[i] + 0.15, str(gained[i]), ha='center', fontsize=13)
            ax.text(i + 0.18, lost[i] + 0.15, str(lost[i]), ha='center', fontsize=13)
        ax.set_xticks(list(x), [LABEL[m] for m in methods], fontsize=13)
        ax.set_title(f'{split} ({len(ids)} frames)', fontsize=15, color=INK)
        ax.set_ylim(0, max(gained + lost + [1]) + 1.5)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    axes[0].set_ylabel('frames vs identity', fontsize=13)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, fontsize=12, frameon=False, loc='upper center', ncol=2, bbox_to_anchor=(0.5, 1.06))
    save(fig, 'paired-outcomes.png')


if __name__ == '__main__':
    plt.xkcd(scale=1.0, length=120, randomness=2)
    plt.rcParams['font.family'] = ['Comic Sans MS']
    recall_chart()
    paired_chart()
