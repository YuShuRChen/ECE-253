"""train-sweep-v3: the locked train-sweep-v2 procedure on the expanded split — implements PLAN.md in this folder.

Run from the repository root, in order (each step only after the previous one finished):
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py prepare
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py run reference
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py run phaseA
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py score    # writes phaseB configs
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py run phaseB
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py score    # final choice
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py fuse     # Phase C, training
    uv run --frozen --extra detector python workspaces/deblurring/experiments/train-sweep-v3/sweep.py validate # once

Runs land in runs/deblurring/sweep-v3-<config>; identity in runs/shared/deblur-v3-identity
(validation: the same names with -val). `validate` reads the frozen final ★s from choice.json and
refuses to run again once validation-results.csv exists.

Differences from train-sweep-v2/sweep.py (PLAN.md, "Code changes needed"):
- paths and run prefixes;
- labels and frame lists combine seven100-v1-review1 with eleven-v1-review1 (a loader local to this
  folder; the shared analysis/best_settings.py is not changed);
- the reproduction check compares against train-sweep-v2 instead of v1;
- per-source and per-clip breakdowns are written next to the main tables.
Phase A/B settings, eligibility, ranking, fusion and the validation-once guard are unchanged.
"""
import csv
import functools
import json
import statistics
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
from analysis.best_settings import SCORING, load, metrics  # noqa: E402
from analysis.secondary_metrics import bootstrap_mean_ci  # noqa: E402
from ece253.data import sha256  # noqa: E402
from ece253.evaluation import box_iou  # noqa: E402

SPLITS = ('train', 'validation')
CFG = HERE / 'configs'
V2 = ROOT / 'workspaces/deblurring/experiments/train-sweep-v2'
IDENTITY = 'runs/shared/deblur-v3-identity'
PREFIX = 'sweep-v3-'
ENTRY = {'wiener': 'wiener', 'rl': 'richardson_lucy'}
SEVEN, ELEVEN = 'seven100-v1-review1', 'eleven-v1-review1'
LABEL_SOURCES = {  # label revision -> (reviewed labels, review record holding their SHA-256)
    SEVEN: (ROOT / 'data/annotations/seven100-v1-review1/labels.json', ROOT / 'data/manifests/seven100-v1-review1.json'),
    ELEVEN: (ROOT / 'data/annotations/eleven-v1-review1/labels.json', ROOT / 'data/manifests/eleven-v1-review1.json'),
}
FRAME_SOURCES = {SEVEN: {s: ROOT / f'data/frames/seven100-v1/frames-{s}.json' for s in SPLITS},
                 ELEVEN: {s: ROOT / 'data/frames/eleven-v1/frames.json' for s in SPLITS}}
SUBSET = {s: ROOT / f'data/frames/train-sweep-v3/frames-{s}.json' for s in SPLITS}
SOURCE_NAME = {SEVEN: 'seven100', ELEVEN: 'eleven-v1'}
V1_DEFAULT = {'wiener': {'length_px': 7, 'angle_deg': 0, 'regularization': 0.01, 'pad': 16, 'strength': 1, 'roi': False},
              'rl': {'length_px': 7, 'angle_deg': 0, 'iterations': 20, 'epsilon': 1e-6, 'pad': 16, 'strength': 1, 'roi': False}}
ELONGATION = 1.5           # reporting subset only (label box long / short side); never used for selection
KEPT_FACTOR = 1.5          # eligibility: kept boxes <= 1.5 x identity
NMS_IOU = 0.7              # Phase C fusion: shared detector's NMS IoU (rule of contrast-combo-v1/fuse.py)
V1_DEFAULT_CFG = {'wiener': ROOT / 'workspaces/deblurring/configs/wiener.yaml',
                  'rl': ROOT / 'workspaces/deblurring/configs/richardson_lucy.yaml'}


# ---- labels and frame lists ---------------------------------------------------------------------

def all_labels():
    """Reviewed labels of both revisions keyed by frame_id; each must match its review record."""
    lab = {}
    for revision, (path, record) in LABEL_SOURCES.items():
        if sha256(path) != json.loads(record.read_text())['labels_sha256']:
            raise ValueError(f'{path.relative_to(ROOT)} differs from its review record; rebuild it first')
        data = json.loads(path.read_text())
        if data['revision'] != revision:
            raise ValueError(f'{path.relative_to(ROOT)} is revision {data["revision"]}, expected {revision}')
        for f in data['frames']:
            if f['frame_id'] in lab:
                raise ValueError(f'frame_id {f["frame_id"]} appears in two label revisions')
            if f['annotation_status'] != 'human_reviewed' or not f['objects'] or len(f['objects']) != 1:
                raise ValueError(f'{f["frame_id"]}: not a reviewed single-ball label')
            lab[f['frame_id']] = {**f, 'label_source': revision}
    return lab


def labels_by_split(split):
    lab = all_labels()
    return lab, sorted(k for k, f in lab.items() if f['split'] == split)


def frame_rows(split, lab):
    """Frame-list rows (no labels) for every reviewed frame of a split, taken from the source manifests."""
    rows = []
    for revision, paths in FRAME_SOURCES.items():
        source = {r['frame_id']: r for r in json.loads(paths[split].read_text())['frames']}
        for k in sorted(k for k, f in lab.items() if f['split'] == split and f['label_source'] == revision):
            r = source[k]
            if (r['path'], r['sha256'], r['split']) != (lab[k]['path'], lab[k]['sha256'], split):
                raise ValueError(f'{k}: frame manifest and label disagree')
            rows.append(r)
    return rows


def prepare():
    lab = all_labels()
    for split in SPLITS:
        rows = frame_rows(split, lab)
        counts = {SOURCE_NAME[r]: sum(lab[x['frame_id']]['label_source'] == r for x in rows) for r in LABEL_SOURCES}
        SUBSET[split].parent.mkdir(parents=True, exist_ok=True)
        SUBSET[split].write_text(json.dumps({
            'recipe': {'version': 'train-sweep-v3', 'split': split, 'counts': counts,
                       'labels_sha256': {rev: sha256(p) for rev, (p, _) in LABEL_SOURCES.items()},
                       'note': 'Every frame with a reviewed label in this split; rows carry no labels.'},
            'frames': rows}, indent=2) + '\n')
        print(split, len(rows), counts)
    for stage, expected in (('phaseA', 12), ('reference', 2)):   # PLAN.md: v2 settings copied unchanged
        files = sorted((V2 / 'configs' / stage).glob('*.yaml'))
        assert len(files) == expected, (stage, len(files))
        (CFG / stage).mkdir(parents=True, exist_ok=True)
        for src in files:
            (CFG / stage / src.name).write_bytes(src.read_bytes())
        print(len(files), stage, 'configs copied from train-sweep-v2')


# ---- runs ---------------------------------------------------------------------------------------

def write_config(stage, stem, backend, params):
    cfg = {'method': ENTRY[backend], 'workspace': 'deblurring', 'variant': f'sweep-v3-{stage}', 'status': 'implemented',
           'entrypoint': f'workspaces.deblurring.methods:{ENTRY[backend]}', 'params': params}
    path = CFG / stage / f'{stem}.yaml'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# train-sweep-v3; see PLAN.md\n' + yaml.safe_dump(cfg, sort_keys=False))
    return path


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
        process_and_detect(cfg, f'{PREFIX}{cfg.stem}', 'train')
        print('done', cfg.stem, flush=True)


# ---- scoring helpers ----------------------------------------------------------------------------

def elongated_ids(lab, ids):
    def ratio(b):
        return max(b[2] - b[0], b[3] - b[1]) / min(b[2] - b[0], b[3] - b[1])
    return [k for k in ids if ratio(lab[k]['objects'][0]['bbox_xyxy']) >= ELONGATION]


@functools.lru_cache(maxsize=None)
def preproc_seconds(run_dir):
    return {f['frame_id']: f['preprocessing_seconds'] for f in json.loads((ROOT / run_dir / 'run.json').read_text())['frames']}


def context(lab, ids, thr, ident):
    return {'lab': lab, 'ids': ids, 'thr': thr, 'elongated': elongated_ids(lab, ids),
            'base_s': metrics(lab, ident, ids, thr)[1]}


def elongated_part(preds, ctx):
    if not ctx['elongated']:
        return {'S_elongated': '', 'matched_elongated': ''}
    m = metrics(ctx['lab'], preds, ctx['elongated'], ctx['thr'])[0]
    return {'S_elongated': m['S'], 'matched_elongated': m['matched']}


def identity_row(ident, ctx):
    m = metrics(ctx['lab'], ident, ctx['ids'], ctx['thr'])[0]
    return {'setting': 'identity', 'stage': 'reference', 'backend': '', **m, 'dS': '', 'dS_ci95': '', 'better': '',
            'worse': '', **elongated_part(ident, ctx), 'mean_preproc_s': '', 'params': {}}


def compare(setting, stage, backend, preds, run_dir, params, ctx):
    m, s, _ = metrics(ctx['lab'], preds, ctx['ids'], ctx['thr'])
    diffs = [a - b for a, b in zip(s, ctx['base_s'])]
    lo, hi = bootstrap_mean_ci(diffs)
    t = '' if run_dir is None else round(statistics.mean(preproc_seconds(run_dir)[k] for k in ctx['ids']), 3)
    return {'setting': setting, 'stage': stage, 'backend': backend, **m, 'dS': round(sum(diffs) / len(diffs), 4),
            'dS_ci95': f'[{lo:+.4f}, {hi:+.4f}]', 'better': sum(d > 1e-9 for d in diffs),
            'worse': sum(d < -1e-9 for d in diffs), **elongated_part(preds, ctx), 'mean_preproc_s': t,
            'params': params if params is not None else ''}


def evaluate(specs, lab, ids, thr, ident, subsets):
    """Rows on all ids plus breakdown rows per named subset; spec = (setting, stage, backend, preds, run_dir, params)."""
    ctx = context(lab, ids, thr, ident)
    main = [identity_row(ident, ctx)] + [compare(*spec, ctx) for spec in specs]
    parts = []
    for name, sub in subsets.items():
        c = context(lab, sub, thr, ident)
        parts += [{'subset': name, **identity_row(ident, c)}] + [{'subset': name, **compare(*spec, c)} for spec in specs]
    return main, parts


def source_subsets(lab, ids, per_clip=False):
    out = {SOURCE_NAME[rev]: [k for k in ids if lab[k]['label_source'] == rev] for rev in LABEL_SOURCES}
    if per_clip:
        for video in sorted({lab[k]['video_id'] for k in ids}):
            out[video] = [k for k in ids if lab[k]['video_id'] == video]
    return out


def write_rows(rows, path):
    out = [{**r, 'params': json.dumps(r['params']) if isinstance(r['params'], dict) else r['params']} for r in rows]
    keys = list(dict.fromkeys(k for r in out for k in r))
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(out)
    print('wrote', path.relative_to(ROOT))


def print_table(rows, title=None):
    if title:
        print(f'\n== {title} ==')
    print(f"{'setting':44s} {'S':>7s} {'dS [95% CI]':>27s} {'found':>5s} {'kept':>4s} {'conf':>6s} {'IoU':>6s} "
          f"{'b/w':>6s} {'elig':>4s} {'S_el':>6s} {'f_el':>4s}")
    for r in rows:
        print(f"{r['setting']:44s} {r['S']:7.4f} {str(r['dS']) + ' ' + r['dS_ci95']:>27s} {r['matched']:5d} "
              f"{r['kept']:4d} {r['mean_conf_detected']:6.3f} {r['mean_iou_detected']:6.3f} "
              f"{str(r['better']) + '/' + str(r['worse']):>6s} {str(r.get('eligible', ''))[:1]:>4s} "
              f"{str(r['S_elongated']):>6s} {str(r['matched_elongated']):>4s}")


def check_reproduction(lab, thr, preds_by, ids, v2_csv, what):
    """Settings present in train-sweep-v2 must give its S / matched / kept on the seven100 frames."""
    old = [k for k in ids if lab[k]['label_source'] == SEVEN]
    v2 = {r['setting']: r for r in csv.DictReader(open(v2_csv))}
    checked = []
    for setting, preds in preds_by.items():
        if setting not in v2:
            continue
        m = metrics(lab, preds, old, thr)[0]
        r = v2[setting]
        if (m['S'], m['matched'], m['kept']) != (float(r['S']), int(r['matched']), int(r['kept'])):
            raise ValueError(f'{setting} does not reproduce train-sweep-v2 on the {len(old)} seven100 {what} frames: '
                             f'({m["S"]}, {m["matched"]}, {m["kept"]}) vs ({r["S"]}, {r["matched"]}, {r["kept"]}); '
                             'stop and investigate')
        checked.append(setting)
    print(f'reproduction check: {len(checked)} settings reproduce train-sweep-v2 on the {len(old)} seven100 '
          f'{what} frames: {", ".join(checked)}', flush=True)
    return checked


# ---- training: Phase A/B selection --------------------------------------------------------------

def distance(backend, params):
    return sum(params.get(k, v) != v for k, v in V1_DEFAULT[backend].items())


def strength_stem(setting, strength):
    """Setting name without its trailing strength token, e.g. ('rl-l7-s0p25', 0.25) -> 'rl-l7'.

    Fails loudly if the name does not end with the token of its own strength (review fix, 2026-12-06;
    replaces a split on '-s0p' that only worked for the names used so far)."""
    token = f'-s{strength:g}'.replace('.', 'p')
    if not setting.endswith(token):
        raise ValueError(f'{setting}: name does not end with its strength token {token}')
    return setting[:-len(token)]


def rank(rows):
    return sorted(rows, key=lambda r: (-r['S'], -r['matched'], r['kept'], distance(r['backend'], r['params'])))


def score():
    lab, ids = labels_by_split('train')
    thr = json.loads(SCORING.read_text())['threshold']['value']
    ident, ref = load(IDENTITY, set(ids))
    specs, preds_by = [], {'identity': ident}
    for stage in ('reference', 'phaseA', 'phaseB'):
        cfgs = sorted((CFG / stage).glob('*.yaml')) if (CFG / stage).exists() else []
        # A missing run must not silently drop out of selection (review fix, 2026-12-06). Only Phase B may be
        # missing entirely: the first score pass writes its configs before they are run.
        missing = [c.stem for c in cfgs if not (ROOT / f'runs/deblurring/{PREFIX}{c.stem}/predictions.json').exists()]
        if missing and (stage != 'phaseB' or len(missing) < len(cfgs)):
            raise FileNotFoundError(f'{stage}: no predictions for {missing}; run them before scoring')
        for cfg in cfgs:
            rd = f'runs/deblurring/{PREFIX}{cfg.stem}'
            if cfg.stem in missing:
                continue
            c = yaml.safe_load(cfg.read_text())
            preds_by[cfg.stem] = load(rd, set(ids), ref)[0]
            specs.append((cfg.stem, stage, 'rl' if c['method'] == 'richardson_lucy' else 'wiener', preds_by[cfg.stem],
                          rd, c['params']))
    check_reproduction(lab, thr, preds_by, ids, V2 / 'train-results.csv', 'training')   # before any v3 number
    rows, parts = evaluate(specs, lab, ids, thr, ident, source_subsets(lab, ids))
    limit = KEPT_FACTOR * rows[0]['kept']
    for r in rows[1:]:
        r['eligible'] = r['stage'] != 'reference' and r['kept'] <= limit
    base = rows[0]
    choice = {}
    for backend in ('wiener', 'rl'):
        a = [r for r in rows if r['backend'] == backend and r['stage'] == 'phaseA' and r['eligible']]
        if a:
            top = rank(a)[0]
            choice[backend] = {'phaseA_star': top['setting'], 'params': top['params'], 'S': top['S']}
            p = top['params']
            write_config('phaseB', f"{top['setting']}-roi", backend, {**p, 'roi': True})
            if p['strength'] != 1:
                write_config('phaseB', f"{strength_stem(top['setting'], p['strength'])}-s1-roi", backend,
                             {**p, 'strength': 1.0, 'roi': True})
        final = [r for r in rows if r['backend'] == backend and r['stage'] in ('phaseA', 'phaseB') and r['eligible']]
        if final:
            top = rank(final)[0]
            choice.setdefault(backend, {}).update(final_star=top['setting'], final_params=top['params'], final_S=top['S'],
                                                  decision='use' if top['S'] > base['S'] else 'no deblurring (keep identity)')
    write_rows(rows, HERE / 'train-results.csv')
    write_rows(parts, HERE / 'train-results-by-source.csv')
    (HERE / 'choice.json').write_text(json.dumps({
        'kept_limit': limit, 'train_frames': {k: len(v) for k, v in source_subsets(lab, ids).items()},
        'elongated_frames': len(elongated_ids(lab, ids)), 'choice': choice}, indent=2) + '\n')
    print_table(rows, f'training, all {len(ids)} frames')
    for name in source_subsets(lab, ids):
        print_table([r for r in parts if r['subset'] == name], f'training, {name} only')
    print(json.dumps(choice, indent=2))


# ---- Phase C (fusion) and the single validation run -------------------------------------------

def fuse_frame(a, b):
    """Union of both arms' boxes, greedy NMS at NMS_IOU keeping the higher confidence; detector outputs only."""
    boxes = sorted(zip(a['confidence'] + b['confidence'], a['boxes_xyxy'] + b['boxes_xyxy']), key=lambda t: -t[0])
    kept = []
    for conf, box in boxes:
        if all(box_iou(box, other) < NMS_IOU for _, other in kept):
            kept.append((conf, box))
    return {'confidence': [c for c, _ in kept], 'boxes_xyxy': [b for _, b in kept]}


def final_stars(folder):
    """Frozen final ★ per backend from <folder>/choice.json -> (setting, config path)."""
    choice = json.loads((folder / 'choice.json').read_text())['choice']
    out = {}
    for backend in ('wiener', 'rl'):
        setting = choice[backend]['final_star']
        out[backend] = (setting, next(folder / 'configs' / s / f'{setting}.yaml' for s in ('phaseA', 'phaseB')
                                      if (folder / 'configs' / s / f'{setting}.yaml').exists()))
    return out


def star_specs(stars, ident, ids, ref, suffix, stage='final-star', fusion=True):
    specs = []
    for backend, (setting, cfg) in stars.items():
        rd = f'runs/deblurring/{PREFIX}{setting}{suffix}'
        preds, _ = load(rd, set(ids), ref)
        specs.append((setting, stage, backend, preds, rd, yaml.safe_load(cfg.read_text())['params']))
        if fusion:
            specs.append((f'fuse-identity+{setting}', 'phaseC', backend, {k: fuse_frame(ident[k], preds[k]) for k in ids},
                          None, None))
    return specs


def fuse():
    lab, ids = labels_by_split('train')
    thr = json.loads(SCORING.read_text())['threshold']['value']
    ident, ref = load(IDENTITY, set(ids))
    rows, parts = evaluate(star_specs(final_stars(HERE), ident, ids, ref, ''), lab, ids, thr, ident,
                           source_subsets(lab, ids))
    write_rows(rows, HERE / 'fusion-train-results.csv')
    write_rows(parts, HERE / 'fusion-train-results-by-source.csv')
    print_table(rows, f'fusion, training, all {len(ids)} frames')


def validate():
    out = HERE / 'validation-results.csv'
    if out.exists():
        raise FileExistsError('validation already scored once (PLAN.md); it is not rerun')
    stars, v2_stars = final_stars(HERE), final_stars(V2)
    mine = {s for s, _ in stars.values()}
    extra = {b: (s, c) for b, (s, c) in v2_stars.items() if s not in mine}   # reproduction check only
    print('frozen final stars:', {b: s for b, (s, _) in stars.items()},
          '| v2 stars run for the reproduction check:', {b: s for b, (s, _) in extra.items()}, flush=True)
    identity_val = IDENTITY + '-val'
    process_and_detect(ROOT / 'configs/identity.yaml', Path(identity_val).name, 'validation', 'shared')
    for backend, cfg in V1_DEFAULT_CFG.items():
        process_and_detect(cfg, f'{PREFIX}v1-default-{backend}-val', 'validation')
    for setting, cfg in [*stars.values(), *extra.values()]:
        process_and_detect(cfg, f'{PREFIX}{setting}-val', 'validation')
    lab, ids = labels_by_split('validation')
    thr = json.loads(SCORING.read_text())['threshold']['value']
    ident, ref = load(identity_val, set(ids))
    defaults = []
    for backend, cfg in V1_DEFAULT_CFG.items():
        rd = f'runs/deblurring/{PREFIX}v1-default-{backend}-val'
        defaults.append((f'v1-default-{backend}', 'v1-default', backend, load(rd, set(ids), ref)[0], rd,
                         yaml.safe_load(cfg.read_text())['params']))
    star = star_specs(stars, ident, ids, ref, '-val')
    v2_only = star_specs(extra, ident, ids, ref, '-val', stage='v2-star (reproduction check)', fusion=False)
    preds_by = {'identity': ident, **{s[0]: s[3] for s in defaults + star + v2_only}}
    v2_names = {s for s, _ in v2_stars.values()} | {'identity', 'v1-default-wiener', 'v1-default-rl'}
    check_reproduction(lab, thr, {k: v for k, v in preds_by.items() if k in v2_names}, ids,
                       V2 / 'validation-results.csv', 'validation')   # before any new-frame number
    subsets = {'new (eleven-v1)': [k for k in ids if lab[k]['label_source'] == ELEVEN],
               'old (seven100)': [k for k in ids if lab[k]['label_source'] == SEVEN],
               **{v: [k for k in ids if lab[k]['video_id'] == v] for v in sorted({lab[k]['video_id'] for k in ids})}}
    rows, parts = evaluate(defaults + star + v2_only, lab, ids, thr, ident, subsets)
    # Write before printing, so that no validation number is shown unless the run-once guard above is armed
    # (review fix, 2026-12-06; the original run printed first and then wrote).
    write_rows(parts, HERE / 'validation-results-by-subset.csv')
    write_rows(rows, out)
    for name in ('new (eleven-v1)', 'old (seven100)'):
        print_table([r for r in parts if r['subset'] == name], f'validation, {name}: {len(subsets[name])} frames')
    print_table(rows, f'validation, all {len(ids)} frames')
    print(f'validation frames {len(ids)}, elongated {len(elongated_ids(lab, ids))}')


if __name__ == '__main__':
    cmd = sys.argv[1]
    {'prepare': prepare, 'score': score, 'fuse': fuse, 'validate': validate}.get(cmd, lambda: run(sys.argv[2]))()
