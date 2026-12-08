"""Discover targets with canonical identity processing and frozen YOLO inference."""
import json
import os
from collections import defaultdict
from pathlib import Path

import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import process_frames

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/artifact-candidates-v1'


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    if OUTPUT.exists():
        raise FileExistsError('Use a new discovery version; never overwrite runs')
    archive_path = ROOT / 'data/frames/all-frames-v1/frames.json'
    archive = json.loads(archive_path.read_text())
    if archive['status'] != 'complete':
        raise ValueError('A completed archive is required')
    groups = defaultdict(list)
    for row in archive['frames']:
        if row['session_id'] in {'session-003', 'session-004'}:
            groups[row['video_id']].append(row)
    config = yaml.safe_load((ROOT / 'configs/identity.yaml').read_text())
    detector = yaml.safe_load((ROOT / 'workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml').read_text())
    _, model = validate_checkpoint(ROOT, detector)
    if model['sha256'] != '270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51':
        raise ValueError('Unexpected checkpoint')
    selection = []
    for video, rows in sorted(groups.items()):
        indices = {len(rows) // 8, len(rows) // 2, 7 * len(rows) // 8}
        tick = 0
        while tick * 0.5 <= rows[-1]['timestamp_seconds']:
            indices.add(min(range(len(rows)), key=lambda i: abs(rows[i]['timestamp_seconds'] - tick * 0.5)))
            tick += 1
        selection.extend(rows[i] for i in sorted(indices))
    OUTPUT.mkdir(parents=True)
    record = {'status': 'in_progress', 'archive': str(archive_path.relative_to(ROOT)),
              'archive_sha256': sha256(archive_path), 'plan_sha256': sha256(HERE / 'PLAN.md'),
              'runner_sha256': sha256(Path(__file__)), 'detector': detector, 'model': model,
              'operating_threshold': 0.25, 'selection': 'nearest frames at 0.5 seconds plus clip overview positions',
              'annotation_status': 'unreviewed; no accuracy metrics',
              'split_policy': 'sessions 003/004 remain unassigned; exposed to development discovery',
              'frames': selection, 'runs': {}}
    (OUTPUT / 'selection.json').write_text(json.dumps(record, indent=2) + '\n')
    print(f'SELECTED {len(selection)} frames in {len(groups)} clips', flush=True)
    for video in sorted(groups):
        frames = [row for row in selection if row['video_id'] == video]
        for row in frames:
            if sha256(ROOT / row['path']) != row['sha256']:
                raise ValueError('Archive image checksum mismatch')
        print(f'IDENTITY {video}: {len(frames)} frames', flush=True)
        folder = OUTPUT / 'baseline' / video
        process_frames([{**row, 'path': str(ROOT / row['path'])} for row in frames], config, folder)
        print(f'DETECT {video}', flush=True)
        detect_processed_run(ROOT, folder, detector)
        record['runs'][video] = {'path': str(folder.relative_to(ROOT)),
                                 'run_json_sha256': sha256(folder / 'run.json'),
                                 'predictions_sha256': sha256(folder / 'predictions.json')}
        (OUTPUT / 'selection.json').write_text(json.dumps(record, indent=2) + '\n')
    if sha256(archive_path) != record['archive_sha256'] or sha256(HERE / 'PLAN.md') != record['plan_sha256'] or sha256(Path(__file__)) != record['runner_sha256']:
        raise ValueError('Discovery inputs or protocol changed during execution')
    record['status'] = 'complete'
    (OUTPUT / 'selection.json').write_text(json.dumps(record, indent=2) + '\n')
    print(OUTPUT / 'selection.json', flush=True)


if __name__ == '__main__':
    main()
