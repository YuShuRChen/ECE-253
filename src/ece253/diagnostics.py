"""Paired unlabeled diagnostics: predictions are observations, never accuracy metrics."""
import csv
import html
import json
from pathlib import Path
import statistics
from PIL import Image, ImageDraw
from .data import sha256

ARMS = ('identity', 'msr', 'wiener', 'clahe')


def summarize_runs(directories):
    if set(directories) != set(ARMS):
        raise ValueError('Expected identity, MSR, Wiener and CLAHE runs')
    summary, paired, reference = [], {}, None
    for arm in ARMS:
        directory = Path(directories[arm]).resolve()
        run = json.loads((directory / 'run.json').read_text())
        detection = json.loads((directory / 'predictions.json').read_text())
        if not run.get('source_hashes') or detection.get('source_hashes') != run['source_hashes']:
            raise ValueError(f'Missing or inconsistent source snapshot in {arm}')
        frames, predicted = run['frames'], detection['frames']
        by_id = {r['frame_id']: r for r in frames}
        predictions = {r['frame_id']: r for r in predicted}
        if len(by_id) != len(frames) or len(predictions) != len(predicted) or not by_id or by_id.keys() != predictions.keys():
            raise ValueError(f'Processing/inference frame IDs do not match in {arm}')
        sources = {key: row['input_sha256'] for key, row in by_id.items()}
        invariants = {'sources': sources, 'model_sha256': detection['model']['sha256'],
                      'detector_config': detection['config'], 'source_hashes': run.get('source_hashes')}
        if reference is None:
            reference = invariants
        elif invariants != reference:
            raise ValueError(f'Paired source/model/config/code mismatch in {arm}')
        confidences, counts = [], []
        for frame_id, frame in by_id.items():
            prediction = predictions[frame_id]
            file = (directory / frame['output_path']).resolve()
            if directory not in file.parents or sha256(file) != frame['output_sha256'] or prediction['processed_sha256'] != frame['output_sha256']:
                raise ValueError(f'Stale processed image or inference in {arm}/{frame_id}')
            if sha256(frame['input_path']) != frame['input_sha256']:
                raise ValueError(f'Original frame changed: {frame_id}')
            count = len(prediction['confidence'])
            if len(prediction['class_ids']) != count or len(prediction['boxes_xyxy']) != count:
                raise ValueError('Inconsistent prediction arrays')
            counts.append(count); confidences.extend(prediction['confidence'])
            paired.setdefault(frame_id, {'frame_id': frame_id})[f'{arm}_predicted_boxes'] = count
        summary.append({'method': arm, 'frames': len(frames), 'frames_with_predictions': sum(n > 0 for n in counts),
                        'total_predicted_boxes': sum(counts),
                        'median_prediction_confidence': statistics.median(confidences) if confidences else None,
                        'observed_preprocessing_mean_seconds': statistics.mean(r['preprocessing_seconds'] for r in frames),
                        'timing_status': 'one pass; not a repeated end-to-end benchmark'})
    for frame in paired.values():
        for arm in ARMS[1:]:
            frame[f'{arm}_minus_identity_boxes'] = frame[f'{arm}_predicted_boxes'] - frame['identity_predicted_boxes']
    return {'evidence_status': 'unlabeled development diagnostics; no accuracy metrics',
            'warning': 'More predicted boxes or higher confidence do not establish correct ball detection.',
            'summary': summary, 'paired': [paired[key] for key in sorted(paired)], 'paired_invariants': reference}


def write_report(root, directories, frame_manifest, output):
    root, output = Path(root), Path(output)
    if output.exists():
        raise FileExistsError('Report output exists; choose a new batch ID')
    result = summarize_runs(directories)
    expected = json.loads(Path(frame_manifest).read_text())
    frame_info = {row['frame_id']: row for row in expected['frames']}
    if set(frame_info) != {row['frame_id'] for row in result['paired']}:
        raise ValueError('Diagnostic batch does not cover exactly the shared development frames')
    output.mkdir(parents=True)
    (output / 'diagnostics.json').write_text(json.dumps(result, indent=2) + '\n')
    for filename, rows in [('summary.csv', result['summary']), ('paired-counts.csv', result['paired'])]:
        with (output / filename).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    # Deterministic representatives: temporal middle sampled frame per video,
    # selected without looking at detector output or any ground-truth labels.
    grouped = {}
    for row in expected['frames']:
        grouped.setdefault(row['video_id'], []).append(row)
    selected = [sorted(rows, key=lambda r: r['frame_index'])[len(rows)//2] for _, rows in sorted(grouped.items())]
    tile_width, header = 640, 36
    sheet = Image.new('RGB', (4 * tile_width, len(selected) * (360 + header)), 'white')
    drawing = ImageDraw.Draw(sheet)
    for row_index, frame in enumerate(selected):
        for column, arm in enumerate(ARMS):
            directory = Path(directories[arm]);run = json.loads((directory / 'run.json').read_text())
            source = next(r for r in run['frames'] if r['frame_id'] == frame['frame_id'])
            with Image.open(directory / source['output_path']) as image:
                preview = image.convert('RGB');preview.thumbnail((tile_width, 360))
            x, y = column * tile_width, row_index * (360 + header)
            drawing.text((x + 8, y + 8), f'{arm} | {frame["frame_id"]}', fill='black')
            sheet.paste(preview, (x + (tile_width-preview.width)//2, y + header))
    sheet.save(output / 'paired-previews.jpg', quality=92)
    (output / 'selected-frames.json').write_text(json.dumps({'selection': 'middle sampled frame per source video; independent of predictions',
                                                            'frames': selected}, indent=2) + '\n')
    fields = ['method', 'frames', 'frames_with_predictions', 'total_predicted_boxes', 'median_prediction_confidence']
    table = '<tr>' + ''.join(f'<th>{html.escape(field)}</th>' for field in fields) + '</tr>'
    for row in result['summary']:
        table += '<tr>' + ''.join(f'<td>{html.escape(str(row[field]))}</td>' for field in fields) + '</tr>'
    content = f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>ECE 253 development diagnostics</title>
<style>body{{font:16px system-ui;max-width:1200px;margin:40px auto;padding:0 20px;color:#152132}}table{{border-collapse:collapse;width:100%}}td,th{{padding:12px;border-bottom:1px solid #ccd5dd;text-align:left}}.note{{background:#fff4d5;padding:18px}}img{{width:100%;height:auto}}a{{color:#125fa6}}</style>
<h1>First preprocessing baseline diagnostics</h1><p class="note"><strong>Unlabeled development data.</strong> Prediction counts and confidence are not accuracy, recall, or AP. More boxes may mean more false positives. No ground-truth labels or parameter search were used.</p>
<p>All four arms use the same {len(frame_info)} SDR pilot frames and shared YOLO11n checkpoint/settings. Fixed diagnostic parameters are recorded in each run; code snapshots preserve dirty-source runs. Timing observations are single-pass, not a repeated latency benchmark.</p>
<table>{table}</table><h2>Paired image previews</h2><p>Rows show the temporal middle sampled frame of each pilot video. All methods see the same native-resolution image; this preview is resized only for display. No ground-truth boxes are shown.</p><a href="paired-previews.jpg"><img src="paired-previews.jpg" alt="Paired identity, MSR, Wiener and CLAHE previews"></a>
<p><a href="summary.csv">Summary CSV</a> · <a href="paired-counts.csv">All paired prediction counts</a> · <a href="diagnostics.json">Checked diagnostic metadata</a></p>
<h2>Next evidence required</h2><p>Review ball/streak annotations, verify the generic detector against real labels, fine-tune one common detector if needed, then evaluate standard/adapted methods on session-held-out data. These diagnostics cannot establish preprocessing gains.</p></html>'''
    (output / 'index.html').write_text(content)
    return result
