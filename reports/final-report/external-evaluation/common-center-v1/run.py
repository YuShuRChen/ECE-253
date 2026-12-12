"""Rescore frozen external predictions under one geometry-relative point rule."""

import csv
import hashlib
import json
import math
from pathlib import Path
import runpy
from statistics import mean, median


ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
LEGACY_PATH = HERE.parent / 'rochester/scoring.py'
LEGACY = runpy.run_path(str(LEGACY_PATH))
CONFIDENCE = 0.25
RADIUS_FRACTION = 0.0075


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n')


def score_frame(reference, prediction):
    """Primary-box localization in native pixels; reference never selects a box."""
    width, height = reference['width'], reference['height']
    if width <= 0 or height <= 0 or prediction['image_shape'] != [height, width]:
        raise ValueError('Prediction and reference raster differ')
    boxes, confidence = prediction['boxes_xyxy'], prediction['confidence']
    if len(boxes) != len(confidence):
        raise ValueError('Prediction lengths differ')
    for box in boxes:
        if (len(box) != 4 or not all(math.isfinite(v) for v in box) or
            not (0 <= box[0] <= box[2] <= width and 0 <= box[1] <= box[3] <= height)):
            raise ValueError('Invalid native prediction box')
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in confidence):
        raise ValueError('Invalid confidence')
    visible, truth = reference['ball_present'], reference['center_pixels']
    if visible and (truth is None or len(truth) != 2 or
                    not all(math.isfinite(v) for v in truth) or
                    not (0 <= truth[0] <= width and 0 <= truth[1] <= height)):
        raise ValueError('Invalid visible reference center')
    if not visible and truth is not None:
        raise ValueError('Absent reference must not provide a center')
    kept = [i for i, value in enumerate(confidence) if value >= CONFIDENCE]
    top = max(kept, key=lambda i: confidence[i]) if kept else None
    centers = {i: [(boxes[i][0] + boxes[i][2]) / 2,
                   (boxes[i][1] + boxes[i][3]) / 2] for i in kept}
    diagonal = math.hypot(width, height)
    radius = RADIUS_FRACTION * diagonal
    error = math.dist(centers[top], truth) if visible and top is not None else None
    hit = error is not None and error <= radius
    return dict(
        frame_id=reference['frame_id'], frame_index=reference['frame_index'],
        visible=visible, predicted=top is not None, top_index=top,
        top_confidence=confidence[top] if top is not None else None,
        predicted_center=centers[top] if top is not None else None,
        center_error_pixels=error, hit=hit,
        false_positive=top is not None and not hit,
        false_negative=visible and not hit,
        true_negative=not visible and top is None,
        wrong_location=visible and top is not None and not hit,
        visible_abstention=visible and top is None,
        absent_false_alarm=not visible and top is not None,
        kept_boxes=len(kept), extra_boxes=max(0, len(kept) - 1),
        any_box_hit=visible and any(math.dist(c, truth) <= radius for c in centers.values()),
        hit_half_radius=error is not None and error <= radius / 2,
        hit_double_radius=error is not None and error <= radius * 2,
        center_error_diagonal_percent=100 * error / diagonal if error is not None else None,
    )


def summarize(rows):
    value = LEGACY['summarize'](rows)
    errors = [r['center_error_pixels'] for r in rows if r['center_error_pixels'] is not None]
    normalized = [r['center_error_diagonal_percent'] for r in rows if r['center_error_pixels'] is not None]
    if len(errors) != value['visible'] - value['visible_abstentions']:
        raise ValueError('Conditional-error coverage differs from prediction counts')
    value.update(error_frames=len(errors),
                 visible_prediction_coverage=len(errors) / value['visible'],
                 median_center_error_pixels=median(errors) if errors else None,
                 mean_center_error_pixels=mean(errors) if errors else None,
                 median_center_error_diagonal_percent=median(normalized) if errors else None,
                 mean_center_error_diagonal_percent=mean(normalized) if errors else None)
    return value


def table_lines(rows):
    names = runpy.run_path(str(HERE.parent / 'report.py'))['NAMES']
    by_key = {(r['dataset'], r['arm']): r for r in rows}
    lines = []
    for arm, name in names.items():
        values = []
        for dataset in ('roboflow', 'rochester'):
            r = by_key[(dataset, arm)]
            error = r['median_center_error_diagonal_percent']
            error_text = '--' if error in (None, '') else f'{float(error):.3f}'
            values += [f"{100 * float(r['location_recall']):.1f}", error_text, str(r['error_frames'])]
        lines.append(name + ' & ' + ' & '.join(values) + ' ' + chr(92) * 2)
    return lines


def main():
    output = ROOT / 'runs/external/common-center-v1'
    if output.exists():
        raise FileExistsError('Preserve completed common rescoring; use a new analysis identity')
    rf_record_path = HERE.parent / 'record.json'
    roc_record_path = HERE.parent / 'rochester/comparison-record.json'
    rf = read(rf_record_path)
    roc = read(roc_record_path)
    if rf['status'] != 'complete' or roc['status'] != 'complete':
        raise ValueError('Both inference experiments must be complete')
    identities = roc['identities']
    for key in ('source_hashes', 'method_configs', 'detector', 'model'):
        if rf[key] != identities[key]:
            raise ValueError(f'Dataset inference conditions differ: {key}')
    if sha(ROOT / rf['detector']['checkpoint']) != rf['model']['sha256']:
        raise ValueError('Changed checkpoint')
    if sha(LEGACY_PATH) != identities['scoring_sha256']:
        raise ValueError('Frozen Rochester scorer changed')
    rf_manifest_path = ROOT / 'data/external/roboflow-v6-test-v1/manifest.json'
    roc_manifest_path = ROOT / 'data/external/rochester-tracknet-v1/sample-1fps-v1/manifest.json'
    if sha(rf_manifest_path) != rf['dataset_manifest_sha256'] or sha(roc_manifest_path) != identities['manifest_sha256']:
        raise ValueError('Changed source manifest')
    rf_frames = []
    for index, f in enumerate(read(rf_manifest_path)['frames']):
        if len(f['objects']) != 1:
            raise ValueError('Common primary-point contract requires one Roboflow reference')
        box = f['objects'][0]['bbox_xyxy']
        rf_frames.append(dict(frame_id=f['frame_id'], frame_index=index,
                              width=f['width'], height=f['height'], ball_present=True,
                              center_pixels=[(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]))
    roc_frames = read(roc_manifest_path)['frames']
    if len(rf_frames) != 83 or [f['frame_index'] for f in roc_frames] != list(range(0, 12000, 30)):
        raise ValueError('Changed cohort selection')
    output.mkdir(parents=True)
    receipt = dict(status='in_progress', posthoc_saved_prediction_rescore=True,
                   inference_performed=False, plan_sha256=sha(HERE / 'PLAN.md'),
                   scorer_sha256=sha(Path(__file__)), legacy_scorer_sha256=sha(LEGACY_PATH),
                   source_records={str(p.relative_to(ROOT)): sha(p) for p in (rf_record_path, roc_record_path, rf_manifest_path, roc_manifest_path)},
                   model_sha256=rf['model']['sha256'], detector=rf['detector'],
                   method_configs=rf['method_configs'], radius_fraction=RADIUS_FRACTION,
                   operating_confidence=CONFIDENCE, predictions={}, runs={})
    summaries, all_rows = [], []
    parity = 0
    for dataset, frames, runs in [('roboflow', rf_frames, rf['runs']), ('rochester', roc_frames, roc['runs'])]:
        for arm, saved in runs.items():
            if dataset == 'roboflow':
                path = ROOT / saved['path'] / 'predictions.json'
                expected = saved['predictions_sha256']
            else:
                path = ROOT / 'runs/external/rochester-1fps-finetuned-v1' / arm / 'predictions.json'
                expected = saved['predictions_sha256']
            if sha(path) != expected:
                raise ValueError('Changed saved predictions')
            predictions = read(path)
            if predictions['config'] != rf['detector'] or predictions['model'] != rf['model']:
                raise ValueError('Changed detector in saved predictions')
            by_id = {p['frame_id']: p for p in predictions['frames']}
            if len(by_id) != len(frames) or set(by_id) != {f['frame_id'] for f in frames}:
                raise ValueError('Prediction frame coverage differs')
            scores = [score_frame(f, by_id[f['frame_id']]) for f in frames]
            result = summarize(scores)
            if dataset == 'rochester':
                for f, score in zip(frames, scores):
                    old = LEGACY['score_frame'](f, by_id[f['frame_id']])
                    if any(score[k] != v for k, v in old.items()):
                        raise ValueError('Rochester point scoring changed')
                    parity += 1
                if any(result[k] != v for k, v in saved['summary'].items()):
                    raise ValueError('Rochester summary changed')
            summaries.append(dict(dataset=dataset, arm=arm, **result))
            all_rows.extend(dict(dataset=dataset, arm=arm, **score) for score in scores)
            receipt['predictions'][str(path.relative_to(ROOT))] = expected
            receipt['runs'][f'{dataset}/{arm}'] = result
    baseline = {(r['dataset'], r['frame_id']): r for r in all_rows if r['arm'] == 'original'}
    for row in summaries:
        selected = [r for r in all_rows if r['dataset'] == row['dataset'] and r['arm'] == row['arm']]
        row.update(recovered=sum(r['hit'] and not baseline[(row['dataset'], r['frame_id'])]['hit'] for r in selected),
                   lost=sum(baseline[(row['dataset'], r['frame_id'])]['hit'] and not r['hit'] for r in selected))
    with (HERE / 'summary.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summaries[0]))
        writer.writeheader(); writer.writerows(summaries)
    write(output / 'per-frame.json', all_rows)
    write(output / 'summary.json', summaries)
    receipt.update(status='complete', datasets=2, methods=15, scored_frames=len(all_rows),
                   unchanged_rochester_scores_verified=parity,
                   summary_sha256=sha(HERE / 'summary.csv'),
                   per_frame_sha256=sha(output / 'per-frame.json'))
    write(HERE / 'record.json', receipt)
    write(output / 'record.json', receipt)
    table_writer = runpy.run_path(str(HERE.parents[1] / 'prepare_report.py'))['write_table']
    table_writer('external-center.tex', table_lines(summaries))
    print(json.dumps({k: receipt[k] for k in ('status', 'scored_frames', 'unchanged_rochester_scores_verified')}, indent=2))
    for row in summaries:
        print(row['dataset'], row['arm'], row['hits'], row['visible'],
              row['median_center_error_diagonal_percent'], row['error_frames'])


if __name__ == '__main__':
    main()
