"""Complete original-frame COCO YOLO baseline; validated per-video resume."""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import shutil
import time

import cv2
import numpy as np
from PIL import Image
import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import capture_source_hashes, process_frames

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/allframes-pretrained-v1'


def save_progress(record):
    stage = OUTPUT / 'record.json.tmp'
    stage.write_text(json.dumps(record, indent=2) + '\n')
    stage.replace(OUTPUT / 'record.json')


def check_run(folder, rows, config, detector, model, sources):
    run = json.loads((folder / 'run.json').read_text())
    if run['source_hashes'] != sources or run['config'] != config or run.get('image_storage') != 'hardlink':
        raise ValueError('Prior processing differs from the frozen baseline')
    expected = {r['frame_id']: r for r in rows}
    if {r['frame_id']: r['input_sha256'] for r in run['frames']} != {k: r['sha256'] for k, r in expected.items()}:
        raise ValueError('Prior processing input coverage differs')
    for image in run['frames']:
        if sha256(folder / image['output_path']) != image['output_sha256'] or image['output_sha256'] != expected[image['frame_id']]['sha256']:
            raise ValueError('Linked identity image differs from its archive digest')
    pred = json.loads((folder / 'predictions.json').read_text())
    if pred['source_hashes'] != sources or pred['config'] != detector or pred['model']['sha256'] != model['sha256']:
        raise ValueError('Prior predictions differ from frozen detector/code')
    if len(pred['frames']) != len(expected) or {r['frame_id'] for r in pred['frames']} != set(expected):
        raise ValueError('Incomplete or duplicate predictions')
    for row in pred['frames']:
        frame = expected[row['frame_id']]
        if row['processed_sha256'] != frame['sha256'] or row['image_shape'] != [frame['height'], frame['width']] or any(c != 32 for c in row['class_ids']):
            raise ValueError('Prediction source/native shape/class mismatch')
        if not len(row['boxes_xyxy']) == len(row['confidence']) == len(row['class_ids']):
            raise ValueError('Prediction arrays differ in length')
        for box, confidence in zip(row['boxes_xyxy'], row['confidence']):
            if not (len(box) == 4 and all(np.isfinite(box)) and 0 <= box[0] < box[2] <= frame['width'] and 0 <= box[1] < box[3] <= frame['height'] and .05 <= confidence <= 1):
                raise ValueError('Prediction bounds/confidence are invalid')
    return pred


def decoder_probe(frames, identity, detector):
    chosen = [next(r for r in frames if r['session_id'] == session) for session in sorted({r['session_id'] for r in frames})]
    checks = []
    for row in chosen:
        path = ROOT / row['path']
        pil = np.array(Image.open(path).convert('RGB'))
        decoded = cv2.cvtColor(cv2.imread(str(path), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        pixel_hash = hashlib.sha256(pil.tobytes()).hexdigest()
        if not np.array_equal(pil, decoded) or pixel_hash != row['rgb_sha256']:
            raise ValueError('Archive decoder/pixel digest mismatch')
        checks.append({'frame_id': row['frame_id'], 'session_id': row['session_id'], 'pixel_hash': pixel_hash, 'PIL_OpenCV_RGB_identical': True})
    for name, storage in [('webp', 'hardlink'), ('png', 'png')]:
        folder = OUTPUT / 'format-probe' / name
        if not folder.exists():
            process_frames([{**r, 'path': str(ROOT / r['path'])} for r in chosen], identity, folder, identity_storage=storage)
        if not (folder / 'predictions.json').exists():
            detect_processed_run(ROOT, folder, detector)
    webp = json.loads((OUTPUT / 'format-probe/webp/predictions.json').read_text())['frames']
    png = json.loads((OUTPUT / 'format-probe/png/predictions.json').read_text())['frames']
    for a, b in zip(webp, png):
        if not all(a[k] == b[k] for k in ['frame_id', 'boxes_xyxy', 'confidence', 'class_ids', 'image_shape']):
            raise ValueError('WebP/PNG inference differs')
    return {'frames': checks, 'all_four_sessions_pixel_and_prediction_equivalent': True}


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    archive_path = ROOT / 'data/frames/all-frames-v1/frames.json'
    archive = json.loads(archive_path.read_text())
    frames = archive['frames']
    if archive['status'] != 'complete' or len(frames) != 4352 or len({r['frame_id'] for r in frames}) != 4352:
        raise ValueError('Expected the completed unique 4,352-frame archive')
    groups = defaultdict(list)
    for row in frames:
        groups[row['video_id']].append(row)
    detector = yaml.safe_load((ROOT / 'configs/detector.yaml').read_text())
    _, model = validate_checkpoint(ROOT, detector)
    if model['sha256'] != '0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1' or detector['classes'] != [32]:
        raise ValueError('This experiment requires the non-fine-tuned COCO checkpoint')
    identity = yaml.safe_load((ROOT / 'configs/identity.yaml').read_text())
    sources = capture_source_hashes(ROOT)
    frozen = {'archive_sha256': sha256(archive_path), 'plan_sha256': sha256(HERE / 'PLAN.md'), 'runner_sha256': sha256(Path(__file__)),
              'source_hashes': sources, 'detector': detector, 'model': model, 'identity_config': identity}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    progress = OUTPUT / 'record.json'
    if progress.exists():
        record = json.loads(progress.read_text())
        if any(record[k] != v for k, v in frozen.items()):
            raise ValueError('Resume identities differ; use a new experiment version')
        if record['status'] == 'complete':
            if sha256(OUTPUT / 'predictions.json') != record['merged_predictions_sha256']:
                raise ValueError('Completed merged predictions changed')
            for video, rows in sorted(groups.items()):
                check_run(OUTPUT / 'videos' / video, rows, identity, detector, model, sources)
            print('Already complete; verified without overwriting predictions', flush=True)
            return
    else:
        record = {**frozen, 'status': 'in_progress', 'run_root': str(OUTPUT.relative_to(ROOT)), 'frames_total': 4352,
                  'frames_completed': 0, 'videos_total': len(groups), 'runs': {}, 'decoder_probe': None,
                  'operating_threshold': json.loads((ROOT / 'results/seven100-v1-review1/scoring-record.json').read_text())['threshold'],
                  'annotation_status': 'unreviewed archive diagnostic; no new human labels or accuracy metrics', 'started_unix': time.time()}
        for path in [HERE / 'PLAN.md', Path(__file__)]: shutil.copy2(path, OUTPUT / path.name)
        save_progress(record)
    if record['decoder_probe'] is None:
        print('VERIFY WebP/PNG RGB and inference equivalence across four sessions', flush=True)
        record['decoder_probe'] = decoder_probe(frames, identity, detector)
        save_progress(record)
        print('FORMAT PROBE PASSED', flush=True)
    merged = []
    for index, (video, rows) in enumerate(sorted(groups.items()), 1):
        folder = OUTPUT / 'videos' / video
        print(f'[{index}/{len(groups)}] {video}: identity {len(rows)} frames', flush=True)
        if folder.exists() and not (folder / 'run.json').exists():
            folder.rename(folder.with_name(f'{video}-incomplete-{time.time_ns()}'))
        if not folder.exists():
            for row in rows:
                if sha256(ROOT / row['path']) != row['sha256']:
                    raise ValueError('Archive source file changed')
            process_frames([{**r, 'path': str(ROOT / r['path'])} for r in rows], identity, folder, identity_storage='hardlink')
        if not (folder / 'predictions.json').exists():
            print(f'DETECT {video}', flush=True)
            detect_processed_run(ROOT, folder, detector)
        pred = check_run(folder, rows, identity, detector, model, sources)
        rows_by_id = {r['frame_id']: r for r in rows}
        merged.extend({**rows_by_id[p['frame_id']], 'prediction': p} for p in pred['frames'])
        record['runs'][video] = {'path': str(folder.relative_to(ROOT)), 'frames': len(rows),
                                 'run_json_sha256': sha256(folder / 'run.json'), 'predictions_sha256': sha256(folder / 'predictions.json')}
        record['frames_completed'] = sum(r['frames'] for r in record['runs'].values())
        save_progress(record)
        print(f'COMPLETE {record["frames_completed"]}/4352 frames', flush=True)
        if capture_source_hashes(ROOT) != sources:
            raise ValueError('Source changed during the archive run')
    if len(merged) != 4352 or {r['frame_id'] for r in merged} != {r['frame_id'] for r in frames}:
        raise ValueError('Merged archive coverage mismatch')
    merged_path = OUTPUT / 'predictions.json'
    merged_path.write_text(json.dumps({'model': model, 'detector': detector, 'archive_sha256': frozen['archive_sha256'],
                                    'status': 'complete original-image predictions; human review pending', 'frames': merged}, separators=(',', ':')) + '\n')
    # Golden predictions from the earlier generic-model validation run.
    old_path = ROOT / 'runs/illumination/pretrained-validation-v1/original/predictions.json'
    old = json.loads(old_path.read_text())
    current = {r['frame_id']: r['prediction'] for r in merged}
    reproduced = all(all(p[k] == current[p['frame_id']][k] for k in ['boxes_xyxy', 'confidence', 'class_ids', 'image_shape']) for p in old['frames'])
    if not reproduced: raise ValueError('Earlier ten-frame pretrained baseline did not reproduce')
    record['status'] = 'complete'; record['merged_predictions_sha256'] = sha256(merged_path)
    record['prior_ten_frame_predictions_identical'] = reproduced; record['completed_unix'] = time.time()
    save_progress(record)
    (HERE / 'record.json').write_text(json.dumps(record, indent=2) + '\n')
    print(merged_path, flush=True)


if __name__ == '__main__':
    main()
