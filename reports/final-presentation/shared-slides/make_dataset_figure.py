"""Dataset diagram for the final deck's "Dataset" slide: seven100-v1 plus the eleven-v1 clips.

Same hand-drawn style and helpers as the project-update figure it replaces
(reports/project-update/figures/make_figures.py, fig04). Schematic only, no results. Facts:
- seven100-v1: data/manifests/annotation-seven100-v1.csv, seven100-v1-review1.json, configs/storage.json;
- eleven-v1: data/manifests/eleven-v1-review1.json (outcome), eleven-v1-release.json (HF revision),
  docs/plans/2026-12-05-expand-eleven-clips.md (clips and split).

    uv run --frozen python reports/final-presentation/shared-slides/make_dataset_figure.py

Writes dataset.png next to this file.
"""
import importlib.util
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('pu_figures', ROOT / 'reports/project-update/figures/make_figures.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)


def facts():
    review = json.loads((ROOT / 'data/manifests/eleven-v1-review1.json').read_text())
    release = json.loads((ROOT / 'data/manifests/eleven-v1-release.json').read_text())
    storage = json.loads((ROOT / 'configs/storage.json').read_text())
    assert review['outcome'].startswith('187 accepted unchanged, 4 corrected, 2 excluded; 191 labelled frames '
                                        '(156 train, 35 validation)'), review['outcome']
    return storage['hf_dataset_revision'][:7], release['hf_dataset_revision'][:7]


def main():
    seven_rev, eleven_rev = facts()
    fig, ax = F.canvas(12, 6.6)
    box, arrow = F.box, F.arrow
    # seven100-v1: split by session
    box(ax, 1, 80, 25, 12, '4 videos, SDR 3840x2160\n(session 1)', 'gray', size=12.5)
    box(ax, 1, 59, 25, 12, '3 videos, HLG -> fixed SDR\n1920x1080 (session 2)', 'gray', size=12.5)
    box(ax, 35, 67, 19, 13, 'seven100-v1\n100 frames', 'gray', size=13.5)
    box(ax, 64, 80, 18, 11, 'train\n90 frames', 'teal', size=13)
    box(ax, 64, 60, 18, 11, 'validation\n10 frames', 'amber', size=13)
    arrow(ax, 27, 86, 34, 78, rad=-0.15)
    arrow(ax, 27, 65, 34, 70, rad=0.15)
    arrow(ax, 55, 77, 63, 85, rad=-0.15)
    arrow(ax, 55, 70, 63, 66, rad=0.15)
    ax.text(92, 75, 'split by\nsession', ha='center', va='center', fontsize=12, color=F.RED)
    # eleven-v1: one new session, split by clip
    box(ax, 1, 28, 25, 17, '11 new clips (Dec 2026)\nHLG -> fixed SDR\n1920x1080 (new session)', 'teal', size=12.5)
    box(ax, 35, 29, 19, 15, 'eleven-v1\n191 frames\n(193 drafts, 2 dropped)', 'teal', size=12.5)
    box(ax, 64, 40, 18, 11, 'train\n156 (8 clips)', 'teal', size=13)
    box(ax, 64, 20, 18, 11, 'validation\n35 (3 clips)', 'amber', size=13)
    arrow(ax, 27, 36.5, 34, 36.5)
    arrow(ax, 55, 40, 63, 45, rad=-0.15)
    arrow(ax, 55, 33, 63, 26, rad=0.15)
    ax.text(92, 35, 'split by clip,\nsame session', ha='center', va='center', fontsize=12, color=F.RED)
    ax.text(50, 16, 'in total 246 training + 45 validation frames  ·  labels: AI drafts, each reviewed by one of us'
                      '\nso far only the deblurring results use eleven-v1',
            ha='center', va='center', fontsize=11, color=F.GRAY)
    box(ax, 2, 1.5, 36, 8, 'GitHub: code, configs,\nmanifests + checksums, docs', 'blue', size=11.5)
    box(ax, 46, 1.5, 51, 8, f'Hugging Face (private): videos, frames, labels, splits\n'
                          f'pinned revisions {seven_rev} (seven100) + {eleven_rev} (eleven-v1)', 'amber', size=11)
    out = HERE / 'dataset.png'
    fig.savefig(out, dpi=200, bbox_inches='tight', facecolor=F.BG)
    plt.close(fig)
    print('wrote', out.relative_to(ROOT))


if __name__ == '__main__':
    plt.xkcd(scale=1.2, length=120, randomness=2)
    plt.rcParams['font.family'] = ['Comic Sans MS']
    main()
