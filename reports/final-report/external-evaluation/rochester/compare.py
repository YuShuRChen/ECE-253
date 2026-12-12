"""Run the frozen sampled Rochester comparison using canonical project runners."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import time

import av
import numpy as np
from PIL import Image

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import capture_source_hashes, process_frames
from scoring import RADIUS, score_frame, summarize


ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
DATA = ROOT / 'data/external/rochester-tracknet-v1'
SAMPLE = DATA / 'sample-1fps-v1'
OUTPUT = ROOT / 'runs/external/rochester-1fps-finetuned-v1'


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def csv_write(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def prepare():
    if SAMPLE.exists():
        raise FileExistsError('Preserve the previously extracted sample')
    audit = read(HERE / 'audit-record.json')
    for name, identity in audit['files'].items():
        if sha256(DATA / name) != identity['sha256']:
            raise ValueError('Downloaded source checksum mismatch')
    with (DATA / 'InPlayBalls_54min_vid_labels.csv').open(newline='') as stream:
        labels = list(csv.DictReader(stream))
    SAMPLE.mkdir()
    frames = []
    with av.open(str(DATA / 'InPlayBalls_54min_vid.mp4')) as container:
        for index, frame in enumerate(container.decode(video=0)):
            if index >= 12000:
                break
            if index % 30:
                continue
            image = frame.to_image().convert('RGB')
            if image.size != (1920, 1080):
                raise ValueError('Unexpected source geometry')
            fid = f'ROC_f{index:05d}'
            path = SAMPLE / f'{fid}.png'
            image.save(path, compress_level=3)
            label = labels[index]
            if int(label['Frame']) != index:
                raise ValueError('Label frame index mismatch')
            present = label['Ball'] == '1'
            frames.append(dict(frame_id=fid, frame_index=index,
                               timestamp_seconds=float(frame.time),
                               width=1920, height=1080,
                               path=str(path.relative_to(ROOT)), sha256=sha256(path),
                               rgb_sha256=hashlib.sha256(np.asarray(image).tobytes()).hexdigest(),
                               ball_present=present,
                               center_pixels=[float(label['x']) * 1920,
                                              float(label['y']) * 1080] if present else None))
            if len(frames) % 50 == 0:
                print('EXTRACTED', len(frames), flush=True)
    if [f['frame_index'] for f in frames] != list(range(0, 12000, 30)):
        raise ValueError('Frozen sampling rule was not satisfied')
    manifest = dict(schema_version=1, frames=frames, source_files=audit['files'],
                    plan_sha256=sha256(HERE / 'PLAN.md'),
                    runner_sha256=sha256(Path(__file__)),
                    scoring_sha256=sha256(HERE / 'scoring.py'),
                    extraction='PyAV decoded frame index; RGB24 via frame.to_image; native PNG; no auto-rotation or resampling')
    write(SAMPLE / 'manifest.json', manifest)
    print('PREPARED', len(frames), 'visible', sum(f['ball_present'] for f in frames), flush=True)


def run():
    manifest_path = SAMPLE / 'manifest.json'
    manifest = read(manifest_path)
    for key, path in [('plan_sha256', HERE / 'PLAN.md'),
                      ('runner_sha256', Path(__file__)),
                      ('scoring_sha256', HERE / 'scoring.py')]:
        if manifest[key] != sha256(path):
            raise ValueError('Experiment source changed since preparation')
    prior_path = HERE.parent / 'record.json'
    prior = read(prior_path)
    configs, detector = prior['method_configs'], prior['detector']
    _, model = validate_checkpoint(ROOT, detector)
    if model['sha256'] != '270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51':
        raise ValueError('Wrong fine-tuned checkpoint')
    if len(configs) != 15 or list(configs)[0] != 'original':
        raise ValueError('Expected all 15 fixed methods, with original first')
    frames = [{**f, 'path': str(ROOT / f['path'])} for f in manifest['frames']]
    for f in frames:
        if sha256(Path(f['path'])) != f['sha256']:
            raise ValueError('Sample image changed')
    identities = dict(plan_sha256=sha256(HERE / 'PLAN.md'),
                      runner_sha256=sha256(Path(__file__)),
                      scoring_sha256=sha256(HERE / 'scoring.py'),
                      manifest_sha256=sha256(manifest_path),
                      prior_record_sha256=sha256(prior_path),
                      source_hashes=capture_source_hashes(ROOT),
                      method_configs=configs, detector=detector, model=model)
    if OUTPUT.exists():
        record = read(OUTPUT / 'record.json')
        if record['identities'] != identities or record['status'] == 'complete':
            raise ValueError('Cannot resume a changed or already completed experiment')
    else:
        OUTPUT.mkdir(parents=True)
        record = dict(status='in_progress', identities=identities, radius_pixels=RADIUS,
                      sampling='400 native frames: range(0,12000,30)', batches={}, runs={})
        write(OUTPUT / 'record.json', record)
    baseline = {}
    for arm, config in configs.items():
        arm_output = OUTPUT / arm
        arm_output.mkdir(exist_ok=True)
        all_predictions, scored, batches = [], [], []
        example_counts = {}
        start = time.perf_counter()
        for offset in range(0, len(frames), 25):
            batch_id = f'{offset // 25:02d}'
            key = f'{arm}/{batch_id}'
            path = arm_output / batch_id
            refs = frames[offset:offset + 25]
            if key in record['batches']:
                saved = record['batches'][key]
                for file, digest in saved['files'].items():
                    if sha256(path / file) != digest:
                        raise ValueError('Saved batch record changed')
                predictions = read(path / 'predictions.json')
                rows = read(path / 'point-scores.json')
                for category, count in saved['example_counts'].items():
                    example_counts[category] = example_counts.get(category, 0) + count
            else:
                if path.exists():
                    raise FileExistsError(f'Incomplete batch requires inspection before retry: {path}')
                if shutil.disk_usage(ROOT).free < 900_000_000:
                    raise RuntimeError('Insufficient disk reserve for next batch')
                print('PROCESS', arm, batch_id, flush=True)
                # Only image inputs are passed to the production runner.
                inputs = [{k: r[k] for k in ('frame_id', 'path', 'sha256', 'width', 'height')} for r in refs]
                processed = process_frames(inputs, config, path,
                                           identity_storage='hardlink' if arm == 'original' else 'png')
                predictions = detect_processed_run(ROOT, path, detector)
                if predictions['model'] != model or predictions['config'] != detector:
                    raise ValueError('Detector identity changed between methods')
                by_id = {r['frame_id']: r for r in predictions['frames']}
                if set(by_id) != {r['frame_id'] for r in refs}:
                    raise ValueError('Missing or duplicate predictions')
                rows = [score_frame(r, by_id[r['frame_id']]) for r in refs]
                batch_examples = {}
                for ref, output_row, row in zip(refs, processed, rows):
                    generated = path / output_row['output_path']
                    if sha256(generated) != output_row['output_sha256']:
                        raise ValueError('Processed output hash changed')
                    with Image.open(generated) as image:
                        if image.size != (1920, 1080) or image.mode != 'RGB':
                            raise ValueError('Processed image contract failed')
                    categories = []
                    if ref['frame_index'] in (0, 3000, 6000, 9000):
                        categories.append('fixed')
                    if arm != 'original':
                        before = baseline[ref['frame_id']]
                        for category, predicate in {
                            'recovered': row['hit'] and not before['hit'],
                            'lost': before['hit'] and not row['hit'],
                            'absent_alarm_removed': before['absent_false_alarm'] and not row['absent_false_alarm'],
                            'absent_alarm_added': row['absent_false_alarm'] and not before['absent_false_alarm'],
                        }.items():
                            if predicate and example_counts.get(category, 0) < 2:
                                categories.append(category)
                                example_counts[category] = example_counts.get(category, 0) + 1
                                batch_examples[category] = batch_examples.get(category, 0) + 1
                    row['example_categories'] = categories
                    row['retained_output'] = str(generated.relative_to(ROOT)) if categories else None
                write(path / 'point-scores.json', rows)
                batch = dict(files={name: sha256(path / name) for name in
                                    ('run.json', 'predictions.json', 'point-scores.json')},
                             verified_outputs=len(rows), example_counts=batch_examples)
                record['batches'][key] = batch
                write(OUTPUT / 'record.json', record)
                # Only reproducible generated outputs are pruned, after successful
                # prediction and pixel/hash verification. Inputs are untouched.
                for output_row, row in zip(processed, rows):
                    if not row['retained_output']:
                        (path / output_row['output_path']).unlink()
                print('BATCH_DONE', arm, offset + len(refs), summarize(rows)['hits'], flush=True)
            all_predictions.extend(predictions['frames'])
            scored.extend(rows)
            batches.append(key)
        if arm == 'original':
            baseline = {r['frame_id']: r for r in scored}
        summary = summarize(scored)
        paired = dict(recovered=sum(r['hit'] and not baseline[r['frame_id']]['hit'] for r in scored),
                      lost=sum(baseline[r['frame_id']]['hit'] and not r['hit'] for r in scored),
                      absent_alarms_removed=sum(baseline[r['frame_id']]['absent_false_alarm'] and not r['absent_false_alarm'] for r in scored),
                      absent_alarms_added=sum(r['absent_false_alarm'] and not baseline[r['frame_id']]['absent_false_alarm'] for r in scored))
        write(arm_output / 'predictions.json', dict(model=model, config=detector, frames=all_predictions))
        write(arm_output / 'point-scores.json', scored)
        record['runs'][arm] = dict(summary=summary, paired_vs_original=paired,
                                   batches=batches, wall_seconds_this_invocation=time.perf_counter() - start,
                                   predictions_sha256=sha256(arm_output / 'predictions.json'),
                                   scores_sha256=sha256(arm_output / 'point-scores.json'))
        write(OUTPUT / 'record.json', record)
        print('ARM_DONE', arm, json.dumps(summary), flush=True)
    if capture_source_hashes(ROOT) != identities['source_hashes']:
        raise ValueError('Shared source changed during the comparison')
    summaries = [dict(arm=arm, **run['summary'], **run['paired_vs_original']) for arm, run in record['runs'].items()]
    csv_write(HERE / 'summary.csv', summaries)
    record.update(status='complete', summary_sha256=sha256(HERE / 'summary.csv'))
    write(OUTPUT / 'record.json', record)
    write(HERE / 'comparison-record.json', record)
    print('COMPLETE', flush=True)


if __name__ == '__main__':
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'run'])
    args = parser.parse_args()
    prepare() if args.action == 'prepare' else run()
