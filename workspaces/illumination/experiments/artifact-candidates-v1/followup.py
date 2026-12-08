"""Run the recorded neighboring-frame additions through the shared baseline."""
import json
import os
from pathlib import Path

import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run
from ece253.pipeline import process_frames

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/artifact-candidates-v1'


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    baseline = json.loads((OUTPUT / 'selection.json').read_text())
    if baseline['status'] != 'complete':
        raise ValueError('Initial discovery must be complete')
    additions = json.loads((HERE / 'additions.json').read_text())
    archive = {r['frame_id']: r for r in json.loads((ROOT / baseline['archive']).read_text())['frames']}
    rows = [archive[item['frame_id']] for item in additions['frames']]
    for row in rows:
        if sha256(ROOT / row['path']) != row['sha256']:
            raise ValueError('Archive checksum mismatch')
    folder = OUTPUT / 'followup'
    process_frames([{**r, 'path': str(ROOT / r['path'])} for r in rows],
                   yaml.safe_load((ROOT / 'configs/identity.yaml').read_text()), folder)
    detect_processed_run(ROOT, folder, baseline['detector'])
    record = {'status': 'complete', 'frames': rows, 'selection_reasons': additions,
              'additions_sha256': sha256(HERE / 'additions.json'), 'runner_sha256': sha256(Path(__file__)),
              'baseline_selection_sha256': sha256(OUTPUT / 'selection.json'),
              'run': {'path': str(folder.relative_to(ROOT)), 'run_json_sha256': sha256(folder / 'run.json'),
                      'predictions_sha256': sha256(folder / 'predictions.json')},
              'annotation_status': 'unreviewed; no accuracy metrics'}
    (OUTPUT / 'followup.json').write_text(json.dumps(record, indent=2) + '\n')
    print(OUTPUT / 'followup.json')


if __name__ == '__main__':
    main()
