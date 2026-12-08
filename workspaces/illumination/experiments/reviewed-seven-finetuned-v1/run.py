"""Reuse verified full-frame outputs and recompute only fine-tuned detections."""
import json
import os
from pathlib import Path
import shutil

import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import capture_source_hashes

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/reviewed-seven-finetuned-v1'
PRIOR = HERE.parent / 'reviewed-seven-pretrained-v1/record.json'


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    if OUTPUT.exists() or (HERE / 'record.json').exists():
        raise FileExistsError('Use a new version; preserve completed comparisons')
    previous = json.loads(PRIOR.read_text())
    assert previous['status'] == 'complete'
    assert sha256(ROOT / previous['labels_path']) == previous['labels_sha256']
    config_path = ROOT / 'workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml'
    detector = yaml.safe_load(config_path.read_text())
    _, model = validate_checkpoint(ROOT, detector)
    assert model['sha256'] == '270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51'
    assert detector['classes'] == [0] and detector['expected_class'] == 'item'
    source_hashes = capture_source_hashes(ROOT)
    assert previous['source_hashes'] == source_hashes
    record = {k: previous[k] for k in ['frames', 'review_ids', 'labels_path', 'labels_sha256',
              'human_export_sha256', 'selection_sha256', 'method_configs', 'source_splits_preserved']}
    record.update(status='in_progress', run_root=str(OUTPUT.relative_to(ROOT)),
                  scope='Same seven selected human-reviewed development frames; fine-tuned detector',
                  source_hashes=source_hashes, model=model, detector=detector,
                  detector_config_sha256=sha256(config_path),
                  threshold={'value': .25, 'selected_on': 'Pre-existing fine-tune-a-v1 plan; unchanged',
                             'source_sha256': sha256(ROOT / 'workspaces/contrast/experiments/finetune-a-v1/PLAN.md')},
                  plan_sha256=sha256(HERE / 'PLAN.md'), runner_sha256=sha256(Path(__file__)),
                  reused_processing_record={'path': str(PRIOR.relative_to(ROOT)), 'sha256': sha256(PRIOR)},
                  settings_changed_after_results=False, runs={})
    OUTPUT.mkdir(parents=True)
    for p in [HERE / 'PLAN.md', Path(__file__)]:
        shutil.copy2(p, OUTPUT / p.name)
    shutil.copy2(ROOT / record['labels_path'], OUTPUT / 'human-reviewed-labels.json')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    for arm, meta in previous['runs'].items():
        old = ROOT / meta['path']
        assert sha256(old / 'run.json') == meta['run_json_sha256']
        assert sha256(old / 'predictions.json') == meta['predictions_sha256']
        run = json.loads((old / 'run.json').read_text())
        assert run['source_hashes'] == source_hashes and run['config'] == previous['method_configs'][arm]
        assert {r['frame_id']: r['input_sha256'] for r in run['frames']} == {r['frame_id']: r['sha256'] for r in previous['frames']}
        for name, digest in source_hashes.items():
            assert sha256(old / 'source' / name) == digest
        folder = OUTPUT / arm
        folder.mkdir()
        shutil.copytree(old / 'source', folder / 'source', copy_function=os.link)
        for row in run['frames']:
            assert sha256(old / row['output_path']) == row['output_sha256']
            os.link(old / row['output_path'], folder / row['output_path'])
        run['processing_reused_from'] = {'path': str(old.relative_to(ROOT)),
                                        'run_json_sha256': meta['run_json_sha256'],
                                        'policy': 'Identical verified immutable lossless PNGs; detector recomputed only'}
        (folder / 'run.json').write_text(json.dumps(run, indent=2) + '\n')
        print('DETECT FINE-TUNED', arm, '7 identical processed images', flush=True)
        detect_processed_run(ROOT, folder, detector)
        record['runs'][arm] = {'path': str(folder.relative_to(ROOT)),
                               'run_json_sha256': sha256(folder / 'run.json'),
                               'predictions_sha256': sha256(folder / 'predictions.json')}
        (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    assert capture_source_hashes(ROOT) == source_hashes
    assert sha256(HERE / 'PLAN.md') == record['plan_sha256'] and sha256(Path(__file__)) == record['runner_sha256']
    assert sha256(ROOT / record['labels_path']) == record['labels_sha256'] and sha256(PRIOR) == record['reused_processing_record']['sha256']
    record['status'] = 'complete'
    (HERE / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    print('COMPLETE', OUTPUT, flush=True)


if __name__ == '__main__':
    main()
