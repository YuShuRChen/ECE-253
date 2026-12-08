"""Run fixed full-frame illumination methods on seven explicit human reviews."""
import copy
import json
import os
from pathlib import Path
import shutil

import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import capture_source_hashes, process_frames

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/reviewed-seven-pretrained-v1'
REVIEW = ROOT / 'data/annotations/illumination-targets-v1/review-1.json'


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    if OUTPUT.exists():
        raise FileExistsError('Preserve earlier outputs; use a new run version')
    selection_path = HERE.parent / 'illumination-targets-v1/selection.json'
    selection = json.loads(selection_path.read_text())
    imported = json.loads(REVIEW.read_text())
    if imported['selection_sha256'] != sha256(selection_path):
        raise ValueError('Wrong human-review selection')
    rows_by_id = {r['review_id']: r for r in selection['frames']}
    labels = imported['frames']
    if [r['review_id'] for r in labels] != ['T01', 'T02', 'T03', 'T04', 'T06', 'T08', 'T29']:
        raise ValueError('Require the fixed seven human reviews')
    frames = []
    for label in labels:
        frame = rows_by_id[label['review_id']]['frame']
        if (label['annotation_status'] != 'human_reviewed' or not label['human_attestation'] or
                label['label_scope'] != 'all_visible_balls' or label['ball_state'] != 'visible' or
                len(label['objects']) != 1 or frame['split'] != 'unassigned' or
                sha256(ROOT / frame['path']) != label['sha256'] or frame['sha256'] != label['sha256']):
            raise ValueError('Human label/input/coverage mismatch')
        frames.append({**frame, 'path': str(ROOT / frame['path'])})
    configs = {'original': yaml.safe_load((ROOT / 'configs/identity.yaml').read_text())}
    for arm in ['msr', 'msr_adapted', 'uformer', 'uformer_adapted']:
        configs[arm] = yaml.safe_load((ROOT / f'workspaces/illumination/configs/{arm}.yaml').read_text())
    for baseline in ['msr', 'uformer']:
        pair = copy.deepcopy(configs[baseline + '_adapted']['params'])
        pair.pop('highlight_blend')
        if pair != configs[baseline]['params']:
            raise ValueError('Standard/adapted pair differs beyond protection')
    for arm, name in [('uformer_large', 'reference'), ('uformer_large_adapted', 'reference_adapted'), ('resize_only', 'resize_only')]:
        configs[arm] = yaml.safe_load((HERE.parent / f'uformer-context-v1/configs/{name}.yaml').read_text())
    detector = yaml.safe_load((ROOT / 'configs/detector.yaml').read_text())
    _, model = validate_checkpoint(ROOT, detector)
    archive_root = ROOT / 'runs/illumination/allframes-pretrained-v1'
    archive_record = json.loads((archive_root / 'record.json').read_text())
    if (archive_record['model']['sha256'] != model['sha256'] or archive_record['detector'] != detector or
            sha256(archive_root / 'predictions.json') != archive_record['merged_predictions_sha256']):
        raise ValueError('Archived baseline/model/config mismatch')
    sources = capture_source_hashes(ROOT)
    record = {'status': 'in_progress', 'run_root': str(OUTPUT.relative_to(ROOT)),
              'scope': 'Seven user-reviewed selected development frames; not an independent final test',
              'plan_sha256': sha256(HERE / 'PLAN.md'), 'runner_sha256': sha256(Path(__file__)),
              'labels_path': str(REVIEW.relative_to(ROOT)), 'labels_sha256': sha256(REVIEW),
              'human_export_sha256': imported['human_export_sha256'], 'selection_sha256': sha256(selection_path),
              'frames': [rows_by_id[l['review_id']]['frame'] for l in labels],
              'review_ids': [l['review_id'] for l in labels], 'source_hashes': sources,
              'method_configs': configs, 'detector': detector, 'model': model,
              'threshold': archive_record['operating_threshold'],
              'archive_predictions_sha256': archive_record['merged_predictions_sha256'],
              'source_splits_preserved': True, 'settings_changed_after_results': False, 'runs': {}}
    OUTPUT.mkdir(parents=True)
    for path in [HERE / 'PLAN.md', Path(__file__)]:
        shutil.copy2(path, OUTPUT / path.name)
    shutil.copy2(REVIEW, OUTPUT / 'human-reviewed-labels.json')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    for arm, config in configs.items():
        print('PROCESS', arm, '7 full native originals', flush=True)
        process_frames(frames, config, OUTPUT / arm)
        print('DETECT', arm, 'COCO-pretrained YOLO11n', flush=True)
        detect_processed_run(ROOT, OUTPUT / arm, detector)
        record['runs'][arm] = {'path': str((OUTPUT / arm).relative_to(ROOT)),
                               'run_json_sha256': sha256(OUTPUT / arm / 'run.json'),
                               'predictions_sha256': sha256(OUTPUT / arm / 'predictions.json')}
        (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
        print('DONE', arm, flush=True)
    archived = {r['frame_id']: r['prediction'] for r in json.loads((archive_root / 'predictions.json').read_text())['frames']}
    original = json.loads((OUTPUT / 'original/predictions.json').read_text())['frames']
    record['original_predictions_reproduce_archive'] = all(
        all(r[k] == archived[r['frame_id']][k] for k in ['boxes_xyxy', 'confidence', 'class_ids', 'image_shape']) for r in original)
    if not record['original_predictions_reproduce_archive']:
        raise ValueError('Fresh baseline differs from archived original predictions')
    if (capture_source_hashes(ROOT) != sources or sha256(REVIEW) != record['labels_sha256'] or
            sha256(HERE / 'PLAN.md') != record['plan_sha256'] or sha256(Path(__file__)) != record['runner_sha256']):
        raise ValueError('Frozen methods, labels or plan changed during execution')
    record['status'] = 'complete'
    (HERE / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    print('COMPLETE', OUTPUT, flush=True)


if __name__ == '__main__':
    main()
