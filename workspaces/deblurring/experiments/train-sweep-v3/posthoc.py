"""Post-hoc validation tables without the frames in posthoc-exclusions.json (NOT in PLAN.md).

Decided by Chi-Han Chiu on 2026-12-05, after the single validation run had been seen. Nothing is
re-run: the stored validation detections of the locked run are re-scored on the remaining frames.
The locked tables (validation-results.csv, validation-results-by-subset.csv) are not touched.

Before writing anything, the same code path re-scores all frames and must reproduce the locked
validation-results.csv exactly; otherwise it stops.

    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc.py
"""
import csv
import json

import yaml

import sweep

EXCLUSIONS = sweep.HERE / 'posthoc-exclusions.json'
OUT = sweep.HERE / 'validation-results-posthoc.csv'
OUT_SUBSET = sweep.HERE / 'validation-results-by-subset-posthoc.csv'
CHECKED = ('S', 'matched', 'kept', 'dS', 'dS_ci95', 'better', 'worse')


def specs(ids):
    """The validate() specs, built from the stored -val runs (no processing, no detection)."""
    stars, v2_stars = sweep.final_stars(sweep.HERE), sweep.final_stars(sweep.V2)
    mine = {s for s, _ in stars.values()}
    extra = {b: (s, c) for b, (s, c) in v2_stars.items() if s not in mine}
    ident, ref = sweep.load(sweep.IDENTITY + '-val', set(ids))
    defaults = []
    for backend, cfg in sweep.V1_DEFAULT_CFG.items():
        rd = f'runs/deblurring/{sweep.PREFIX}v1-default-{backend}-val'
        defaults.append((f'v1-default-{backend}', 'v1-default', backend, sweep.load(rd, set(ids), ref)[0], rd,
                         yaml.safe_load(cfg.read_text())['params']))
    star = sweep.star_specs(stars, ident, ids, ref, '-val')
    v2_only = sweep.star_specs(extra, ident, ids, ref, '-val', stage='v2-star (reproduction check)', fusion=False)
    return ident, defaults + star + v2_only


def subsets(lab, ids):
    return {'new (eleven-v1)': [k for k in ids if lab[k]['label_source'] == sweep.ELEVEN],
            'old (seven100)': [k for k in ids if lab[k]['label_source'] == sweep.SEVEN],
            **{v: [k for k in ids if lab[k]['video_id'] == v] for v in sorted({lab[k]['video_id'] for k in ids})}}


def main():
    lab, ids = sweep.labels_by_split('validation')
    thr = json.loads(sweep.SCORING.read_text())['threshold']['value']
    drop = {f['frame_id'] for f in json.loads(EXCLUSIONS.read_text())['frames']}
    if not drop <= set(ids) or any(lab[k]['label_source'] != sweep.ELEVEN for k in drop):
        raise ValueError('every excluded frame must be an eleven-v1 validation frame')

    ident, all_specs = specs(ids)
    locked = {r['setting']: r for r in csv.DictReader(open(sweep.HERE / 'validation-results.csv'))}
    rows, _ = sweep.evaluate(all_specs, lab, ids, thr, ident, {})
    for r in rows:
        if any(str(r[c]) != locked[r['setting']][c] for c in CHECKED):
            raise ValueError(f'{r["setting"]}: re-scoring all {len(ids)} frames does not reproduce validation-results.csv')
    print(f'check: re-scoring all {len(ids)} frames reproduces validation-results.csv ({len(rows)} rows)')

    kept_ids = [k for k in ids if k not in drop]
    ident, all_specs = specs(kept_ids)
    sub = subsets(lab, kept_ids)
    rows, parts = sweep.evaluate(all_specs, lab, kept_ids, thr, ident, sub)
    for name in ('new (eleven-v1)', 'old (seven100)'):
        sweep.print_table([r for r in parts if r['subset'] == name], f'post-hoc validation, {name}: {len(sub[name])} frames')
    sweep.print_table(rows, f'post-hoc validation, all {len(kept_ids)} frames ({len(drop)} excluded)')
    sweep.write_rows(parts, OUT_SUBSET)
    sweep.write_rows(rows, OUT)


if __name__ == '__main__':
    main()
