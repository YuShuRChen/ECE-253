"""Paired Uformer scale audit with a pinned upstream-class oracle."""
import ast
import copy
import json
import os
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageChops
import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import capture_source_hashes, process_frames

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/uformer-context-v1'


def upstream_oracle(image, params):
    import torch
    import torchvision.transforms as transforms
    from workspaces.illumination.uformer_backend import _verified_model
    source = ROOT / 'tmp/uformer-setup/upstream/test_large.py'
    tree = ast.parse(source.read_text())
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ImageProcessor')
    namespace = {'torch': torch, 'transforms': transforms}
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<pinned upstream ImageProcessor>', 'exec'), namespace)
    model, details, _, _ = _verified_model(params)
    processor = namespace['ImageProcessor'](model)
    processor.device = torch.device(details['device'])
    with torch.inference_mode():
        result = processor.process_image(image).unsqueeze(0)
    restored = result[0, :3].permute(1, 2, 0).clamp(0, 1).cpu().numpy()
    # Literal reconstruction from the pinned authors' script; independent of helper.
    low = Image.fromarray((restored * 255).astype(np.uint8))
    residual = ImageChops.difference(image.resize(low.size), low)
    native = ImageChops.difference(image, residual.resize(image.size, resample=Image.Resampling.BICUBIC))
    return native, low, residual


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    if OUTPUT.exists() or (HERE / 'record.json').exists():
        raise FileExistsError('Use a new version; never overwrite runs')
    prior_path = HERE.parent / 'glare-pair-v1/record.json'
    prior = json.loads(prior_path.read_text())
    upstream_manifest_path = ROOT / 'workspaces/illumination/vendor/flare7k/UPSTREAM.json'
    manifest = json.loads(upstream_manifest_path.read_text())
    upstream = {}
    for item in manifest['files']:
        if item['path'] not in {'test.py', 'test_large.py', 'basicsr/utils/flare_util.py'}:
            continue
        path = ROOT / 'tmp/uformer-setup/upstream' / item['path']
        if sha256(path) != item['sha256']:
            raise ValueError('Pinned upstream source changed')
        upstream[str(path.relative_to(ROOT))] = item['sha256']
    configs = {'original': copy.deepcopy(prior['method_configs']['original']),
               'native': copy.deepcopy(prior['method_configs']['uformer']),
               'resize_only': {'method': 'resize_roundtrip', 'workspace': 'illumination', 'variant': 'scale-control-v1',
                               'status': 'implemented', 'entrypoint': 'workspaces.illumination.methods:resize_roundtrip', 'params': {}}}
    reference = copy.deepcopy(configs['native'])
    reference['variant'] = 'upstream-large-audit-v1'
    reference['params'] = {k: v for k, v in reference['params'].items() if k not in {'tile_size', 'overlap'}}
    reference['params']['inference_policy'] = 'upstream_large'
    configs['reference'] = reference
    configs['reference_adapted'] = copy.deepcopy(reference)
    configs['reference_adapted']['variant'] = 'upstream-large-protected-audit-v1'
    configs['reference_adapted']['params']['highlight_blend'] = copy.deepcopy(prior['method_configs']['uformer_adapted']['params']['highlight_blend'])
    detector = prior['detector']
    _, model = validate_checkpoint(ROOT, detector)
    if model['sha256'] != prior['model']['sha256']:
        raise ValueError('Detector changed')
    frames = prior['frames']
    for row in frames:
        if sha256(ROOT / row['path']) != row['sha256']:
            raise ValueError('Input changed')
    sources = capture_source_hashes(ROOT)
    record = {'status': 'in_progress', 'run_root': str(OUTPUT.relative_to(ROOT)), 'targets': prior['targets'], 'frames': frames,
              'prior_record_sha256': sha256(prior_path), 'plan_sha256': sha256(HERE / 'PLAN.md'),
              'runner_sha256': sha256(Path(__file__)), 'source_hashes': sources,
              'upstream_sources': upstream, 'upstream_manifest_sha256': sha256(upstream_manifest_path),
              'method_configs': configs, 'detector': detector, 'model': model, 'operating_threshold': .25,
              'annotation_status': 'unreviewed development diagnostic; no accuracy metrics', 'runs': {}, 'regression_checks': {}, 'oracle_checks': {}}
    OUTPUT.mkdir(parents=True)
    for path in [HERE / 'PLAN.md', Path(__file__)]:
        shutil.copy2(path, OUTPUT / path.name)
    for path in upstream:
        destination = OUTPUT / 'upstream' / Path(path).relative_to('tmp/uformer-setup/upstream')
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / path, destination)
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    for arm, config in configs.items():
        print('PROCESS', arm, flush=True)
        folder = OUTPUT / arm
        process_frames([{**r, 'path': str(ROOT / r['path'])} for r in frames], config, folder)
        print('DETECT', arm, flush=True)
        detect_processed_run(ROOT, folder, detector)
        record['runs'][arm] = {'path': str(folder.relative_to(ROOT)), 'run_json_sha256': sha256(folder / 'run.json'), 'predictions_sha256': sha256(folder / 'predictions.json')}
        (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    old_root = ROOT / prior['run_root']
    for target in prior['targets']:
        fid, key = target['frame_id'], target['candidate_id']
        before = np.array(Image.open(old_root / 'uformer' / f'{fid}.png'))
        after = np.array(Image.open(OUTPUT / 'native' / f'{fid}.png'))
        delta = np.abs(before.astype(np.int16) - after.astype(np.int16))
        old_preds = next(r for r in json.loads((old_root / 'original/predictions.json').read_text())['frames'] if r['frame_id'] == fid)
        new_preds = next(r for r in json.loads((OUTPUT / 'original/predictions.json').read_text())['frames'] if r['frame_id'] == fid)
        reproduced = all(old_preds[k] == new_preds[k] for k in ['processed_sha256', 'boxes_xyxy', 'confidence', 'class_ids'])
        record['regression_checks'][key] = {'native_max_pixel_delta': int(delta.max()), 'native_mean_abs_delta': float(delta.mean()), 'original_predictions_identical': reproduced}
        if delta.max() > 1 or not reproduced:
            raise ValueError('Default-native or original baseline regression')
        with Image.open(OUTPUT / 'original' / f'{fid}.png') as image:
            native, low, residual = upstream_oracle(image.convert('RGB'), reference['params'])
        oracle_root = OUTPUT / 'oracle'
        oracle_root.mkdir(exist_ok=True)
        for name, image in [('native', native), ('restored-low', low), ('residual-low', residual)]:
            image.save(oracle_root / f'{key}-{name}.png')
        actual = np.array(Image.open(OUTPUT / 'reference' / f'{fid}.png'))
        delta = np.abs(np.array(native).astype(np.int16) - actual.astype(np.int16))
        record['oracle_checks'][key] = {'max_pixel_delta': int(delta.max()), 'mean_abs_pixel_delta': float(delta.mean()), 'resized_shape': [low.height, low.width]}
        if delta.max() > 1:
            raise ValueError('Reference arm differs from pinned upstream oracle')
        print(key, record['regression_checks'][key], record['oracle_checks'][key], flush=True)
    if capture_source_hashes(ROOT) != sources or sha256(HERE / 'PLAN.md') != record['plan_sha256'] or sha256(Path(__file__)) != record['runner_sha256']:
        raise ValueError('Frozen code or protocol changed during execution')
    record['status'] = 'complete'
    (HERE / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    print(OUTPUT / 'record.json', flush=True)


if __name__ == '__main__':
    main()
