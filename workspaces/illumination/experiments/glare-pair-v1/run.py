"""Run the fixed full-frame glare/control comparison with canonical components."""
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
OUTPUT = ROOT / 'runs/illumination/glare-pair-v1'
ARMS = ['original', 'msr', 'msr_adapted', 'uformer', 'uformer_adapted']


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    if OUTPUT.exists() or (HERE / 'record.json').exists():
        raise FileExistsError('Use a fresh experiment version; never overwrite runs')
    shortlist_path = HERE.parent / 'artifact-candidates-v1/shortlist.json'
    shortlist = json.loads(shortlist_path.read_text())
    targets = [next(r for r in shortlist['candidates'] if r['candidate_id'] == key) for key in ['G1', 'E3']]
    archive_path = ROOT / 'data/frames/all-frames-v1/frames.json'
    archive = json.loads(archive_path.read_text())
    indexed = {r['frame_id']: r for r in archive['frames']}
    frames = [indexed[target['frame_id']] for target in targets]
    if archive['status'] != 'complete' or any(r['session_id'] != 'session-003' or r['split'] != 'unassigned' or (r['width'], r['height']) != (3840, 2160) for r in frames):
        raise ValueError('Unexpected archive completion, input domain, geometry or split')
    for row in frames:
        if sha256(ROOT / row['path']) != row['sha256']:
            raise ValueError('Source image checksum mismatch')
    configs = {'original': yaml.safe_load((ROOT / 'configs/identity.yaml').read_text()),
               **{name: yaml.safe_load((ROOT / f'workspaces/illumination/configs/{name}.yaml').read_text()) for name in ARMS[1:]}}
    for method in ['msr', 'uformer']:
        if configs[method]['params'] != {k: v for k, v in configs[f'{method}_adapted']['params'].items() if k != 'highlight_blend'}:
            raise ValueError('Standard/adapted base parameters differ')
    if configs['msr_adapted']['params']['highlight_blend'] != configs['uformer_adapted']['params']['highlight_blend']:
        raise ValueError('Adaptations must share highlight settings')
    detector = yaml.safe_load((ROOT / 'workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml').read_text())
    _, model = validate_checkpoint(ROOT, detector)
    if model['sha256'] != '270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51' or detector['classes'] != [0] or detector['expected_class'] != 'item':
        raise ValueError('Unexpected checkpoint or class mapping')
    sources = capture_source_hashes(ROOT)
    record = {'status': 'in_progress', 'run_root': str(OUTPUT.relative_to(ROOT)), 'targets': targets,
              'frames': frames, 'archive_sha256': sha256(archive_path), 'shortlist_sha256': sha256(shortlist_path),
              'plan_sha256': sha256(HERE / 'PLAN.md'), 'runner_sha256': sha256(Path(__file__)),
              'source_hashes': sources, 'method_configs': configs, 'model': model, 'detector': detector,
              'operating_threshold': 0.25, 'annotation_status': 'AI-proposed regions; human review pending',
              'evaluation_status': 'two-image development diagnostic; no accuracy metrics', 'runs': {}}
    OUTPUT.mkdir(parents=True)
    shutil.copy2(HERE / 'PLAN.md', OUTPUT / 'PLAN.md')
    shutil.copy2(Path(__file__), OUTPUT / 'run.py')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    for arm in ARMS:
        print(f'PROCESS {arm}: two native 4K frames', flush=True)
        folder = OUTPUT / arm
        process_frames([{**r, 'path': str(ROOT / r['path'])} for r in frames], configs[arm], folder)
        print(f'DETECT {arm}: frozen fine-tuned YOLO on CPU', flush=True)
        detect_processed_run(ROOT, folder, detector)
        run = json.loads((folder / 'run.json').read_text())
        print(json.dumps({'arm': arm, 'seconds': [r['preprocessing_seconds'] for r in run['frames']], 'device': (run.get('method_runtime') or {}).get('device')}), flush=True)
        record['runs'][arm] = {'path': str(folder.relative_to(ROOT)), 'run_json_sha256': sha256(folder / 'run.json'),
                               'predictions_sha256': sha256(folder / 'predictions.json')}
        (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    if capture_source_hashes(ROOT) != sources or sha256(HERE / 'PLAN.md') != record['plan_sha256'] or sha256(Path(__file__)) != record['runner_sha256'] or sha256(shortlist_path) != record['shortlist_sha256'] or sha256(archive_path) != record['archive_sha256']:
        raise ValueError('Frozen implementation, plan or source records changed')
    record['status'] = 'complete'
    (HERE / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    print(OUTPUT / 'record.json', flush=True)


if __name__ == '__main__':
    main()
