"""train-sweep-v2: strength-blended and region-limited Wiener / RL — implements PLAN.md in this folder.

Run from the repository root, in order (each step only after the previous one finished):
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py prepare
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py run reference
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py run phaseA
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py score    # writes phaseB configs
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py run phaseB
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py score    # final choice
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py fuse     # Phase C, training
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v2/sweep.py validate # once

Runs land in runs/deblurring/sweep-v2-<config>; identity in runs/shared/deblur-v2-identity
(validation: the same names with -val). `validate` reads the frozen final ★s from choice.json and
refuses to run again once validation-results.csv exists.
"""
import csv
import json
import statistics
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
from analysis.best_settings import SCORING, SUBSET, labels_by_split, load, metrics  # noqa: E402
from analysis.secondary_metrics import bootstrap_mean_ci  # noqa: E402
from ece253.evaluation import box_iou  # noqa: E402

CFG = HERE / 'configs'
V1 = ROOT / 'workspaces/deblurring/experiments/train-sweep-v1'
IDENTITY = 'runs/shared/deblur-v2-identity'
ENTRY = {'wiener': 'wiener', 'rl': 'richardson_lucy'}
BASE = {'wiener': {'length_px': 11, 'angle_deg': 0, 'regularization': 0.01, 'pad': 16},
        'rl': {'length_px': 7, 'angle_deg': 0, 'iterations': 20, 'epsilon': 1e-6, 'pad': 16}}
V1_DEFAULT = {'wiener': {'length_px': 7, 'angle_deg': 0, 'regularization': 0.01, 'pad': 16, 'strength': 1, 'roi': False},
              'rl': {'length_px': 7, 'angle_deg': 0, 'iterations': 20, 'epsilon': 1e-6, 'pad': 16, 'strength': 1, 'roi': False}}
PHASE_A = {  # PLAN.md, Phase A table
    'wiener-l11-s0p5': ('wiener', {'strength': 0.5}),
    'wiener-l11-s0p25': ('wiener', {'strength': 0.25}),
    'wiener-l11-lam0p05': ('wiener', {'regularization': 0.05}),
    'wiener-l11-lam0p05-s0p5': ('wiener', {'regularization': 0.05, 'strength': 0.5}),
    'wiener-l11-lam0p1-s0p5': ('wiener', {'regularization': 0.1, 'strength': 0.5}),
    'wiener-l7-s0p5': ('wiener', {'length_px': 7, 'strength': 0.5}),
    'rl-l7-s0p5': ('rl', {'strength': 0.5}),
    'rl-l7-s0p25': ('rl', {'strength': 0.25}),
    'rl-l7-it10-s0p5': ('rl', {'iterations': 10, 'strength': 0.5}),
    'rl-l11-s0p5': ('rl', {'length_px': 11, 'strength': 0.5}),
    'rl-l11-it10-s0p5': ('rl', {'length_px': 11, 'iterations': 10, 'strength': 0.5}),
    'rl-l11-it10': ('rl', {'length_px': 11, 'iterations': 10}),
}
REFERENCE = {'v1-wiener-length11': V1 / 'configs/grid/wiener-length11.yaml',
             'v1-rl-angle45': V1 / 'configs/grid/rl-angle45.yaml'}
V1_RESULTS = {'v1-wiener-length11': (V1 / 'wiener-train-results.csv', 'wiener-length11'),
              'v1-rl-angle45': (V1 / 'rl-train-results.csv', 'rl-angle45')}
ELONGATION = 1.5           # reporting subset only (label box long / short side); never used for selection
KEPT_FACTOR = 1.5          # eligibility: kept boxes <= 1.5 x identity
NMS_IOU = 0.7              # Phase C fusion: shared detector's NMS IoU (rule of contrast-combo-v1/fuse.py)
V1_DEFAULT_CFG = {'wiener': ROOT / 'workspaces/deblurring/configs/wiener.yaml',
                  'rl': ROOT / 'workspaces/deblurring/configs/richardson_lucy.yaml'}
V1_VALIDATION = {'wiener': V1 / 'wiener-validation-results.csv', 'rl': V1 / 'rl-validation-results.csv'}


def write_config(stage, stem, backend, params):
    cfg = {'method': ENTRY[backend], 'workspace': 'deblurring', 'variant': f'sweep-v2-{stage}', 'status': 'implemented',
           'entrypoint': f'workspaces.deblurring.methods:{ENTRY[backend]}', 'params': params}
    path = CFG / stage / f'{stem}.yaml'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# train-sweep-v2; see PLAN.md\n' + yaml.safe_dump(cfg, sort_keys=False))
    return path


def prepare():
    for stem, (backend, change) in PHASE_A.items():
        write_config('phaseA', stem, backend, {**BASE[backend], 'strength': 1.0, 'roi': False, **change})
    (CFG / 'reference').mkdir(parents=True, exist_ok=True)
    for stem, src in REFERENCE.items():
        (CFG / 'reference' / f'{stem}.yaml').write_text(src.read_text())
    print(len(PHASE_A), 'phaseA configs,', len(REFERENCE), 'reference configs')


def process_and_detect(cfg, run_id, split, workspace='deblurring'):
    out = ROOT / 'runs' / workspace / run_id
    if (out / 'predictions.json').exists():
        return
    if out.exists():
        raise FileExistsError(f'{out} exists without predictions; inspect it before rerunning')
    for args in (['process', '--config', str(cfg.relative_to(ROOT)), '--frames', str(SUBSET[split].relative_to(ROOT)),
                  '--run-id', run_id], ['detect', '--run', str(out.relative_to(ROOT))]):
        subprocess.run(['uv', 'run', '--frozen', '--extra', 'detector', 'ece253', *args], cwd=ROOT, check=True)


def run(stage):
    if stage == 'reference':
        process_and_detect(ROOT / 'configs/identity.yaml', Path(IDENTITY).name, 'train', 'shared')
    for cfg in sorted((CFG / stage).glob('*.yaml')):
        process_and_detect(cfg, f'sweep-v2-{cfg.stem}', 'train')
        print('done', cfg.stem, flush=True)


def distance(backend, params):
    return sum(params.get(k, v) != v for k, v in V1_DEFAULT[backend].items())


def score_rows():
    lab, ids = labels_by_split('train')
    thr = json.loads(SCORING.read_text())['threshold']['value']
    elongated = [k for k in ids if (lambda b: max(b[2] - b[0], b[3] - b[1]) / min(b[2] - b[0], b[3] - b[1]))(
        lab[k]['objects'][0]['bbox_xyxy']) >= ELONGATION]
    ident, ref = load(IDENTITY, set(ids))
    base, base_s, _ = metrics(lab, ident, ids, thr)
    sub_base = metrics(lab, ident, elongated, thr)[0]
    rows = [{'setting': 'identity', 'stage': 'reference', 'backend': '', **base, 'dS': '', 'dS_ci95': '',
             'better': '', 'worse': '', 'eligible': '', 'S_elongated': sub_base['S'],
             'matched_elongated': sub_base['matched'], 'params': '{}'}]
    limit = KEPT_FACTOR * base['kept']
    for stage in ('reference', 'phaseA', 'phaseB'):
        for cfg in sorted((CFG / stage).glob('*.yaml')) if (CFG / stage).exists() else []:
            rd = f'runs/deblurring/sweep-v2-{cfg.stem}'
            if not (ROOT / rd / 'predictions.json').exists():
                continue
            c = yaml.safe_load(cfg.read_text())
            preds, _ = load(rd, set(ids), ref)
            m, s, _ = metrics(lab, preds, ids, thr)
            diffs = [a - b for a, b in zip(s, base_s)]
            lo, hi = bootstrap_mean_ci(diffs)
            sub = metrics(lab, preds, elongated, thr)[0]
            t = statistics.mean(f['preprocessing_seconds'] for f in json.loads((ROOT / rd / 'run.json').read_text())['frames'])
            rows.append({'setting': cfg.stem, 'stage': stage, 'backend': 'rl' if c['method'] == 'richardson_lucy' else 'wiener',
                         **m, 'dS': round(sum(diffs) / len(diffs), 4), 'dS_ci95': f'[{lo:+.4f}, {hi:+.4f}]',
                         'better': sum(d > 1e-9 for d in diffs), 'worse': sum(d < -1e-9 for d in diffs),
                         'eligible': stage != 'reference' and m['kept'] <= limit, 'S_elongated': sub['S'],
                         'matched_elongated': sub['matched'], 'mean_preproc_s': round(t, 3), 'params': c['params']})
    return rows, base, len(elongated)


def check_references(rows):
    for stem, (csv_path, setting) in V1_RESULTS.items():
        mine = next((r for r in rows if r['setting'] == stem), None)
        if mine is None:
            continue
        v1 = next(r for r in csv.DictReader(open(csv_path)) if r['setting'] == setting)
        if (mine['S'], mine['matched'], mine['kept']) != (float(v1['S']), int(v1['matched']), int(v1['kept'])):
            raise ValueError(f'{stem} does not reproduce v1 ({mine["S"]}, {mine["matched"]}, {mine["kept"]}) vs '
                             f'({v1["S"]}, {v1["matched"]}, {v1["kept"]}); stop and investigate')
        print(f'{stem}: reproduces v1 (S {mine["S"]}, matched {mine["matched"]}, kept {mine["kept"]})')


def rank(rows):
    return sorted(rows, key=lambda r: (-r['S'], -r['matched'], r['kept'], distance(r['backend'], r['params'])))


def score():
    rows, base, n_el = score_rows()
    check_references(rows)
    choice = {}
    for backend in ('wiener', 'rl'):
        a = [r for r in rows if r['backend'] == backend and r['stage'] == 'phaseA' and r['eligible']]
        if a:
            top = rank(a)[0]
            choice[backend] = {'phaseA_star': top['setting'], 'params': top['params'], 'S': top['S']}
            p = top['params']
            write_config('phaseB', f"{top['setting']}-roi", backend, {**p, 'roi': True})
            if p['strength'] != 1:
                write_config('phaseB', f"{top['setting'].rsplit('-s0p', 1)[0]}-s1-roi", backend, {**p, 'strength': 1.0, 'roi': True})
        final = [r for r in rows if r['backend'] == backend and r['stage'] in ('phaseA', 'phaseB') and r['eligible']]
        if final:
            top = rank(final)[0]
            choice.setdefault(backend, {}).update(final_star=top['setting'], final_params=top['params'], final_S=top['S'],
                                                  decision='use' if top['S'] > base['S'] else 'no deblurring (keep identity)')
    out = [{**r, 'params': json.dumps(r['params'])} for r in rows]
    keys = list(dict.fromkeys(k for r in out for k in r))
    with open(HERE / 'train-results.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(out)
    (HERE / 'choice.json').write_text(json.dumps({'kept_limit': KEPT_FACTOR * base['kept'], 'elongated_frames': n_el,
                                                  'choice': choice}, indent=2) + '\n')
    print(f"{'setting':28s} {'S':>7s} {'dS [95% CI]':>27s} {'found':>5s} {'kept':>4s} {'conf':>6s} {'IoU':>6s} "
          f"{'b/w':>6s} {'elig':>4s} {'S_el':>6s} {'f_el':>4s}")
    for r in rows:
        print(f"{r['setting']:28s} {r['S']:7.4f} {str(r['dS']) + ' ' + r['dS_ci95']:>27s} {r['matched']:5d} {r['kept']:4d} "
              f"{r['mean_conf_detected']:6.3f} {r['mean_iou_detected']:6.3f} {str(r['better']) + '/' + str(r['worse']):>6s} "
              f"{str(r['eligible'])[:1]:>4s} {r['S_elongated']:6.4f} {r['matched_elongated']:4d}")
    print(json.dumps(choice, indent=2))


# ---- Phase C (fusion) and the single validation run -------------------------------------------

def elongated_ids(lab, ids):
    def ratio(b):
        return max(b[2] - b[0], b[3] - b[1]) / min(b[2] - b[0], b[3] - b[1])
    return [k for k in ids if ratio(lab[k]['objects'][0]['bbox_xyxy']) >= ELONGATION]


def fuse_frame(a, b):
    """Union of both arms' boxes, greedy NMS at NMS_IOU keeping the higher confidence; detector outputs only."""
    boxes = sorted(zip(a['confidence'] + b['confidence'], a['boxes_xyxy'] + b['boxes_xyxy']), key=lambda t: -t[0])
    kept = []
    for conf, box in boxes:
        if all(box_iou(box, other) < NMS_IOU for _, other in kept):
            kept.append((conf, box))
    return {'confidence': [c for c, _ in kept], 'boxes_xyxy': [b for _, b in kept]}


def final_stars():
    """Frozen final ★ per backend from choice.json -> (setting, config path)."""
    choice = json.loads((HERE / 'choice.json').read_text())['choice']
    out = {}
    for backend in ('wiener', 'rl'):
        setting = choice[backend]['final_star']
        out[backend] = (setting, next(CFG / s / f'{setting}.yaml' for s in ('phaseA', 'phaseB')
                                      if (CFG / s / f'{setting}.yaml').exists()))
    return out


def baseline(split, identity_dir):
    lab, ids = labels_by_split(split)
    thr = json.loads(SCORING.read_text())['threshold']['value']
    elongated = elongated_ids(lab, ids)
    ident, ref = load(identity_dir, set(ids))
    m, s, _ = metrics(lab, ident, ids, thr)
    sub = metrics(lab, ident, elongated, thr)[0]
    row = {'setting': 'identity', 'stage': 'reference', 'backend': '', **m, 'dS': '', 'dS_ci95': '', 'better': '',
           'worse': '', 'S_elongated': sub['S'], 'matched_elongated': sub['matched'], 'mean_preproc_s': '', 'params': '{}'}
    return lab, ids, thr, elongated, ident, ref, s, row


def compare(setting, stage, backend, preds, ctx, run_dir=None, params=None):
    lab, ids, thr, elongated, base_s = ctx
    m, s, _ = metrics(lab, preds, ids, thr)
    diffs = [a - b for a, b in zip(s, base_s)]
    lo, hi = bootstrap_mean_ci(diffs)
    sub = metrics(lab, preds, elongated, thr)[0]
    t = '' if run_dir is None else round(statistics.mean(
        f['preprocessing_seconds'] for f in json.loads((ROOT / run_dir / 'run.json').read_text())['frames']), 3)
    return {'setting': setting, 'stage': stage, 'backend': backend, **m, 'dS': round(sum(diffs) / len(diffs), 4),
            'dS_ci95': f'[{lo:+.4f}, {hi:+.4f}]', 'better': sum(d > 1e-9 for d in diffs),
            'worse': sum(d < -1e-9 for d in diffs), 'S_elongated': sub['S'], 'matched_elongated': sub['matched'],
            'mean_preproc_s': t, 'params': json.dumps(params) if params is not None else ''}


def report(rows, path):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print(f"{'setting':44s} {'S':>7s} {'dS [95% CI]':>27s} {'found':>5s} {'kept':>4s} {'conf':>6s} {'IoU':>6s} "
          f"{'b/w':>6s} {'S_el':>6s} {'f_el':>4s}")
    for r in rows:
        print(f"{r['setting']:44s} {r['S']:7.4f} {str(r['dS']) + ' ' + r['dS_ci95']:>27s} {r['matched']:5d} "
              f"{r['kept']:4d} {r['mean_conf_detected']:6.3f} {r['mean_iou_detected']:6.3f} "
              f"{str(r['better']) + '/' + str(r['worse']):>6s} {r['S_elongated']:6.4f} {r['matched_elongated']:4d}")
    print('wrote', path.relative_to(ROOT))


def star_and_fusion_rows(stars, ident, ref, ctx, suffix=''):
    rows = []
    for backend, (setting, cfg) in stars.items():
        rd = f'runs/deblurring/sweep-v2-{setting}{suffix}'
        preds, _ = load(rd, set(ctx[1]), ref)
        fused = {k: fuse_frame(ident[k], preds[k]) for k in ctx[1]}
        params = yaml.safe_load(cfg.read_text())['params']
        rows.append(compare(setting, 'final-star', backend, preds, ctx, rd, params))
        rows.append(compare(f'fuse-identity+{setting}', 'phaseC', backend, fused, ctx))
    return rows


def fuse():
    lab, ids, thr, elongated, ident, ref, base_s, row = baseline('train', IDENTITY)
    ctx = (lab, ids, thr, elongated, base_s)
    report([row, *star_and_fusion_rows(final_stars(), ident, ref, ctx)], HERE / 'fusion-train-results.csv')


def check_validation_references(rows):
    """Identity and v1 defaults must reproduce the v1 validation rows (default code path is unchanged)."""
    for backend, path in V1_VALIDATION.items():
        v1 = {r['arm']: r for r in csv.DictReader(open(path))}
        for arm, setting in (('identity', 'identity'), ('default', f'v1-default-{backend}')):
            mine = next(r for r in rows if r['setting'] == setting)
            old = v1[arm]
            if (mine['S'], mine['matched'], mine['kept']) != (float(old['S']), int(old['matched']), int(old['kept'])):
                raise ValueError(f'{setting} does not reproduce v1 validation ({mine["S"]}, {mine["matched"]}, '
                                 f'{mine["kept"]}) vs ({old["S"]}, {old["matched"]}, {old["kept"]}); investigate')
            print(f'{setting}: reproduces v1 validation (S {mine["S"]}, matched {mine["matched"]}, kept {mine["kept"]})')


def validate():
    out = HERE / 'validation-results.csv'
    if out.exists():
        raise FileExistsError('validation already scored once (PLAN.md); it is not rerun')
    stars = final_stars()
    print('frozen final stars:', {b: s for b, (s, _) in stars.items()}, flush=True)
    identity_val = IDENTITY + '-val'
    process_and_detect(ROOT / 'configs/identity.yaml', Path(identity_val).name, 'validation', 'shared')
    for backend, cfg in V1_DEFAULT_CFG.items():
        process_and_detect(cfg, f'sweep-v2-v1-default-{backend}-val', 'validation')
    for setting, cfg in stars.values():
        process_and_detect(cfg, f'sweep-v2-{setting}-val', 'validation')
    lab, ids, thr, elongated, ident, ref, base_s, row = baseline('validation', identity_val)
    ctx = (lab, ids, thr, elongated, base_s)
    rows = [row]
    for backend, cfg in V1_DEFAULT_CFG.items():
        rd = f'runs/deblurring/sweep-v2-v1-default-{backend}-val'
        preds, _ = load(rd, set(ids), ref)
        rows.append(compare(f'v1-default-{backend}', 'v1-default', backend, preds, ctx, rd,
                            yaml.safe_load(cfg.read_text())['params']))
    rows += star_and_fusion_rows(stars, ident, ref, ctx, '-val')
    check_validation_references(rows)
    print(f'validation frames {len(ids)}, elongated {len(elongated)}')
    report(rows, out)


if __name__ == '__main__':
    cmd = sys.argv[1]
    {'prepare': prepare, 'score': score, 'fuse': fuse, 'validate': validate}.get(cmd, lambda: run(sys.argv[2]))()
