"""Prepare the fixed original-image illumination review batch, never approve it."""
import json
import os
from pathlib import Path

import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run
from ece253.pipeline import process_frames

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/illumination-review-v1'


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    if OUTPUT.exists():
        raise FileExistsError('Never overwrite an existing review batch')
    selection = json.loads((HERE / 'selection.json').read_text())
    rows = [r['frame'] for r in selection['frames']]
    if len(rows) != 16 or len({r['video_id'] for r in rows}) != 16:
        raise ValueError('Expected one selected frame from each of 16 clips')
    for row in rows:
        if sha256(ROOT / row['path']) != row['sha256']:
            raise ValueError('Original image changed')
    OUTPUT.mkdir(parents=True)
    folder = OUTPUT / 'original'
    process_frames([{**r, 'path': str(ROOT / r['path'])} for r in rows], yaml.safe_load((ROOT / 'configs/identity.yaml').read_text()), folder)
    detector = yaml.safe_load((ROOT / 'workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml').read_text())
    detect_processed_run(ROOT, folder, detector)
    record = {'status': 'prepared; human review pending', 'selection_sha256': sha256(HERE / 'selection.json'),
              'preparer_sha256': sha256(Path(__file__)), 'run_root': str(OUTPUT.relative_to(ROOT)),
              'run_json_sha256': sha256(folder / 'run.json'), 'predictions_sha256': sha256(folder / 'predictions.json'),
              'frames': 16, 'clips': 16, 'sessions': sorted({r['session_id'] for r in rows}),
              'reviewed_frames': 0, 'accuracy_metrics_computed': False}
    (HERE / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    (OUTPUT / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    print(OUTPUT)


if __name__ == '__main__':
    main()
