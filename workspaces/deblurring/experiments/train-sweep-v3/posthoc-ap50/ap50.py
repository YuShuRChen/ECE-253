"""Post-hoc counterfactual: the train-sweep-v3 selection with AP50 in place of S (NOT in PLAN.md).

Requested by Chi-Han Chiu on 2026-12-06, after every v3 result, the validation run included, had been
seen. The locked selection score is S (EVALUATION_PLAN_ADDENDUM_2.md); this asks whether the choices
would change if AP50 had been the selection metric. It does not replace the locked v3 choice.

Everything except the metric is the locked v3 procedure:
- same training frames, settings, eligibility (kept <= 1.5 x identity; references never eligible);
- ranking by AP50, ties -> more balls matched -> fewer kept boxes -> closeness to the v1 default;
- Phase B: ROI version of each backend's Phase-A star, plus an s = 1 ROI version if its strength != 1;
- decision: "use" if the final star's AP50 is above identity's, else "no deblurring";
- Phase C fusion with the identity detections (NMS 0.7), reported separately;
- validation once, after choice.json here is written.

AP50 is the all-point interpolated AP at IoU 0.5 pooled over frames (ece253.evaluation), as in the
v3 tables. Runs reuse locked v3 runs when the config is the same; new runs are named
runs/deblurring/sweep-v3-ap50-<setting>[-val]. Validation is scored without the frames in
../posthoc-exclusions.json, as in the v3 README; the 35-frame new-subset rows are also written.

    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc-ap50/ap50.py train
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/posthoc-ap50/ap50.py validate
"""
import json
import random
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sweep  # noqa: E402
from ece253.evaluation import average_precision, match_frame  # noqa: E402

CFG = HERE / 'configs'
LOCKED_CFG = sweep.CFG
PREFIX = 'sweep-v3-ap50-'
N_BOOT, SEED = 2000, 253   # seed as in the v3 bootstrap; fewer resamples (AP is slower)


# ---- configs and runs -----------------------------------------------------------------------------

def locked_configs():
    """stem -> (stage, config path) for every locked v3 training config with a finished run."""
    out = {}
    for stage in ('reference', 'phaseA', 'phaseB'):
        for cfg in sorted((LOCKED_CFG / stage).glob('*.yaml')):
            if (sweep.ROOT / f'runs/deblurring/{sweep.PREFIX}{cfg.stem}/predictions.json').exists():
                out[cfg.stem] = (stage, cfg)
    return out


def params_of(cfg):
    return yaml.safe_load(cfg.read_text())['params']


def backend_of(cfg):
    return 'rl' if yaml.safe_load(cfg.read_text())['method'] == 'richardson_lucy' else 'wiener'


def run_dir(stem, suffix=''):
    """Locked v3 run if it exists, else this analysis's own run."""
    locked = f'runs/deblurring/{sweep.PREFIX}{stem}{suffix}'
    return locked if (sweep.ROOT / locked / 'predictions.json').exists() else f'runs/deblurring/{PREFIX}{stem}{suffix}'


def write_config(stem, backend, params):
    cfg = {'method': sweep.ENTRY[backend], 'workspace': 'deblurring', 'variant': 'sweep-v3-posthoc-ap50-phaseB',
           'status': 'implemented', 'entrypoint': f'workspaces.deblurring.methods:{sweep.ENTRY[backend]}',
           'params': params}
    path = CFG / 'phaseB' / f'{stem}.yaml'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# train-sweep-v3 post-hoc AP50 counterfactual; see ap50.py\n' + yaml.safe_dump(cfg, sort_keys=False))
    return path


# ---- metrics ----------------------------------------------------------------------------------------

def frame_parts(lab, preds, ids, thr):
    out = []
    for k in ids:
        ref = [lab[k]['objects'][0]['bbox_xyxy']]
        b, c = preds[k]['boxes_xyxy'], preds[k]['confidence']
        q, m = match_frame(b, c, ref, min_confidence=thr)
        out.append({'items': match_frame(b, c, ref)[0], 'tp': len(m), 'kept': len(q)})
    return out


def summary(parts, idx):
    tp = sum(parts[i]['tp'] for i in idx); kept = sum(parts[i]['kept'] for i in idx)
    r = tp / len(idx); p = tp / kept if kept else 0.0
    return {'AP50': average_precision([x for i in idx for x in parts[i]['items']], len(idx)),
            'F1': 2 * p * r / (p + r) if p + r else 0.0}


def ap50_f1_cis(parts_by, ids):
    """Paired bootstrap over frames (seed 253) of AP50 and F1 differences to identity."""
    rng = random.Random(SEED)
    d = {a: {'AP50': [], 'F1': []} for a in parts_by if a != 'identity'}
    for _ in range(N_BOOT):
        idx = [rng.randrange(len(ids)) for _ in ids]
        base = summary(parts_by['identity'], idx)
        for a in d:
            s = summary(parts_by[a], idx)
            for k in d[a]:
                d[a][k].append(s[k] - base[k])
    full = list(range(len(ids)))
    point = {a: summary(p, full) for a, p in parts_by.items()}
    out = {}
    for a in d:
        out[a] = {}
        for k in ('AP50', 'F1'):
            v = sorted(d[a][k])
            out[a][f'd{k}'] = round(point[a][k] - point['identity'][k], 4)
            out[a][f'd{k}_ci95'] = f'[{v[int(0.025 * N_BOOT)]:+.4f}, {v[int(0.975 * N_BOOT) - 1]:+.4f}]'
    return point, out


def table(rows, lab, ids, thr, preds_by, subset_name=None):
    """sweep.evaluate rows (S, dS, AP50, recall, ...) + F1 and the AP50 / F1 bootstrap CIs."""
    parts_by = {a: frame_parts(lab, p, ids, thr) for a, p in preds_by.items()}
    point, cis = ap50_f1_cis(parts_by, ids)
    out = []
    for r in rows:
        extra = {'F1': round(point[r['setting']]['F1'], 4), **cis.get(r['setting'], {})}
        out.append({**({'subset': subset_name} if subset_name else {}), **r, **extra})
    return out


def print_rows(rows, title):
    print(f'\n== {title} ==')
    print(f"{'setting':44s} {'AP50':>6s} {'dAP50 [95% CI]':>28s} {'F1':>6s} {'dF1 [95% CI]':>28s} {'S':>7s} "
          f"{'dS':>8s} {'found':>5s} {'kept':>4s} {'elig':>4s}")
    for r in rows:
        print(f"{r['setting']:44s} {r['ap50']:6.4f} {str(r.get('dAP50', '')) + ' ' + r.get('dAP50_ci95', ''):>28s} "
              f"{r['F1']:6.4f} {str(r.get('dF1', '')) + ' ' + r.get('dF1_ci95', ''):>28s} {r['S']:7.4f} "
              f"{str(r['dS']):>8s} {r['matched']:5d} {r['kept']:4d} {str(r.get('eligible', ''))[:1]:>4s}")


def rank(rows):
    return sorted(rows, key=lambda r: (-r['ap50'], -r['matched'], r['kept'], sweep.distance(r['backend'], r['params'])))


# ---- training: selection by AP50 --------------------------------------------------------------------

def train_rows(lab, ids, thr, ident, ref, configs):
    specs, preds_by = [], {'identity': ident}
    for stem, (stage, cfg) in configs.items():
        rd = run_dir(stem)
        preds_by[stem] = sweep.load(rd, set(ids), ref)[0]
        specs.append((stem, stage, backend_of(cfg), preds_by[stem], rd, params_of(cfg)))
    rows, _ = sweep.evaluate(specs, lab, ids, thr, ident, {})
    limit = sweep.KEPT_FACTOR * rows[0]['kept']
    for r in rows[1:]:
        r['eligible'] = r['stage'] != 'reference' and r['kept'] <= limit
    return rows, preds_by, limit


def train():
    lab, ids = sweep.labels_by_split('train')
    thr = json.loads(sweep.SCORING.read_text())['threshold']['value']
    ident, ref = sweep.load(sweep.IDENTITY, set(ids))
    configs = {k: v for k, v in locked_configs().items() if v[0] != 'phaseB'}
    rows, _, _ = train_rows(lab, ids, thr, ident, ref, configs)

    # Phase B from the AP50 Phase-A stars (same rule as sweep.score)
    locked_b = {tuple(sorted(params_of(c).items())): (s, c) for s, (st, c) in locked_configs().items() if st == 'phaseB'}
    phase_b = {}
    for backend in ('wiener', 'rl'):
        top = rank([r for r in rows if r['backend'] == backend and r['stage'] == 'phaseA' and r['eligible']])[0]
        p = top['params']
        wanted = [(f"{top['setting']}-roi", {**p, 'roi': True})]
        if p['strength'] != 1:
            wanted.append((f"{sweep.strength_stem(top['setting'], p['strength'])}-s1-roi",
                           {**p, 'strength': 1.0, 'roi': True}))
        print(f'{backend}: AP50 Phase-A star {top["setting"]} (AP50 {top["ap50"]})', flush=True)
        for stem, params in wanted:
            same = locked_b.get(tuple(sorted(params.items())))
            if same:
                phase_b[same[0]] = ('phaseB', same[1])
                print(f'  Phase B {stem}: same config as locked {same[0]}, reusing its run', flush=True)
            else:
                cfg = write_config(stem, backend, params)
                print(f'  Phase B {stem}: new run {PREFIX}{stem}', flush=True)
                sweep.process_and_detect(cfg, f'{PREFIX}{stem}', 'train')
                phase_b[stem] = ('phaseB', cfg)

    rows, preds_by, limit = train_rows(lab, ids, thr, ident, ref, {**configs, **phase_b})
    base = rows[0]
    choice = {}
    for backend in ('wiener', 'rl'):
        a = rank([r for r in rows if r['backend'] == backend and r['stage'] == 'phaseA' and r['eligible']])[0]
        final = rank([r for r in rows if r['backend'] == backend and r['stage'] in ('phaseA', 'phaseB') and r['eligible']])[0]
        cfg = ({**configs, **phase_b})[final['setting']][1]
        choice[backend] = {'phaseA_star': a['setting'], 'phaseA_ap50': a['ap50'], 'final_star': final['setting'],
                           'final_config': str(cfg.relative_to(sweep.ROOT)), 'final_params': final['params'],
                           'final_ap50': final['ap50'], 'identity_ap50': base['ap50'],
                           'decision': 'use' if final['ap50'] > base['ap50'] else 'no deblurring (keep identity)'}
    rows = table(rows, lab, ids, thr, preds_by)
    sweep.write_rows(rows, HERE / 'train-results.csv')
    (HERE / 'choice.json').write_text(json.dumps({
        'selection_metric': 'AP50 (post-hoc counterfactual; the locked v3 choice uses S)',
        'decided': '2026-12-06', 'kept_limit': limit, 'train_frames': len(ids), 'choice': choice}, indent=2) + '\n')
    print_rows(rows, f'training, all {len(ids)} frames, ranked as run (AP50 selection)')
    print(json.dumps(choice, indent=2))


# ---- validation (once) ------------------------------------------------------------------------------

def validate():
    out = HERE / 'validation-results.csv'
    if out.exists():
        raise FileExistsError('the AP50 counterfactual validation was already scored once; it is not rerun')
    choice = json.loads((HERE / 'choice.json').read_text())['choice']
    s_stars = sweep.final_stars(sweep.HERE)
    for backend, c in choice.items():
        rd = run_dir(c['final_star'], '-val')
        if not (sweep.ROOT / rd / 'predictions.json').exists():
            sweep.process_and_detect(sweep.ROOT / c['final_config'], Path(rd).name, 'validation')
    lab, all_ids = sweep.labels_by_split('validation')
    thr = json.loads(sweep.SCORING.read_text())['threshold']['value']
    drop = {f['frame_id'] for f in json.loads((sweep.HERE / 'posthoc-exclusions.json').read_text())['frames']}
    ident, ref = sweep.load(sweep.IDENTITY + '-val', set(all_ids))
    specs = []
    for label, stars in (('S star (locked)', {b: s for b, (s, _) in s_stars.items()}),
                         ('AP50 star (post-hoc)', {b: c['final_star'] for b, c in choice.items()})):
        for backend, setting in stars.items():
            rd = run_dir(setting, '-val')
            preds = sweep.load(rd, set(all_ids), ref)[0]
            name = f'{setting} [{label.split()[0]}]'
            specs.append((name, label, backend, preds, rd, None))
            specs.append((f'fuse-identity+{name}', f'phaseC ({label.split()[0]})', backend,
                          {k: sweep.fuse_frame(ident[k], preds[k]) for k in all_ids}, None, None))
    preds_by = {'identity': ident, **{s[0]: s[3] for s in specs}}
    ids = [k for k in all_ids if k not in drop]
    new = [k for k in ids if lab[k]['label_source'] == sweep.ELEVEN]
    subsets = {'new (eleven-v1, 32)': new,
               'new (eleven-v1, all 35 reviewed)': [k for k in all_ids if lab[k]['label_source'] == sweep.ELEVEN],
               'old (seven100, 10)': [k for k in ids if lab[k]['label_source'] == sweep.SEVEN],
               **{v: [k for k in ids if lab[k]['video_id'] == v] for v in sorted({lab[k]['video_id'] for k in new})}}
    rows, _ = sweep.evaluate(specs, lab, ids, thr, ident, {})
    rows = table(rows, lab, ids, thr, preds_by)
    parts = []
    for name, sub in subsets.items():
        r, _ = sweep.evaluate(specs, lab, sub, thr, ident, {})
        parts += table(r, lab, sub, thr, preds_by, name)
    for name in subsets:
        print_rows([r for r in parts if r['subset'] == name], f'validation, {name}')
    print_rows(rows, f'validation, all {len(ids)} frames ({len(drop)} excluded post hoc)')
    sweep.write_rows(parts, HERE / 'validation-results-by-subset.csv')
    sweep.write_rows(rows, out)


if __name__ == '__main__':
    {'train': train, 'validate': validate}[sys.argv[1]]()
