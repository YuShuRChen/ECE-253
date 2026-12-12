"""Verify saved Rochester predictions and write the comparison without inference."""

import csv
import json
from pathlib import Path

from PIL import Image

from ece253.data import sha256
from scoring import score_frame, summarize


ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/external/rochester-1fps-finetuned-v1'


def read(path):
    return json.loads(path.read_text())


def pct(value):
    return 'undefined' if value is None else f'{100 * value:.1f}%'


def main():
    record = read(OUTPUT / 'record.json')
    if record['status'] != 'complete':
        raise ValueError('The comparison has not completed')
    identities = record['identities']
    for key, path in [('plan_sha256', HERE / 'PLAN.md'),
                      ('runner_sha256', HERE / 'compare.py'),
                      ('scoring_sha256', HERE / 'scoring.py'),
                      ('manifest_sha256', ROOT / 'data/external/rochester-tracknet-v1/sample-1fps-v1/manifest.json'),
                      ('prior_record_sha256', HERE.parent / 'record.json')]:
        if sha256(path) != identities[key]:
            raise ValueError(f'Changed evidence: {key}')
    prior = read(HERE.parent / 'record.json')
    if any(identities[key] != prior[key] for key in
           ('source_hashes', 'method_configs', 'detector', 'model')):
        raise ValueError('Implementation/configuration/model differs from the prior comparison')
    manifest = read(ROOT / 'data/external/rochester-tracknet-v1/sample-1fps-v1/manifest.json')
    for name, identity in manifest['source_files'].items():
        if sha256(ROOT / 'data/external/rochester-tracknet-v1' / name) != identity['sha256']:
            raise ValueError('Changed downloaded source file')
    references = {f['frame_id']: f for f in manifest['frames']}
    if [f['frame_index'] for f in references.values()] != list(range(0, 12000, 30)):
        raise ValueError('Changed frame selection')
    if any(abs(f['timestamp_seconds'] - f['frame_index'] / 30) > 1e-9
           for f in references.values()):
        raise ValueError('Decoded timestamps differ from the one-per-second sampling rule')
    for ref in references.values():
        if sha256(ROOT / ref['path']) != ref['sha256']:
            raise ValueError('Changed input frame')
    all_scores = {}
    verified_batches = verified_frames = retained = 0
    for arm, run in record['runs'].items():
        predictions_path = OUTPUT / arm / 'predictions.json'
        scores_path = OUTPUT / arm / 'point-scores.json'
        if sha256(predictions_path) != run['predictions_sha256'] or sha256(scores_path) != run['scores_sha256']:
            raise ValueError('Changed aggregate predictions/scores')
        predictions = read(predictions_path)
        if predictions['config'] != identities['detector'] or predictions['model'] != identities['model']:
            raise ValueError('Changed aggregate detector identity')
        by_id = {p['frame_id']: p for p in predictions['frames']}
        scores = read(scores_path)
        if list(by_id) != list(references) or len(scores) != len(references):
            raise ValueError('Incomplete aggregate frame coverage')
        rescored = [score_frame(ref, by_id[fid]) for fid, ref in references.items()]
        for fresh, saved in zip(rescored, scores):
            if any(saved.get(key) != value for key, value in fresh.items()):
                raise ValueError('Recomputed point score differs')
        if summarize(rescored) != run['summary']:
            raise ValueError('Recomputed summary differs')
        all_scores[arm] = {r['frame_id']: r for r in rescored}
        for key in run['batches']:
            path = OUTPUT / key
            batch = record['batches'][key]
            for file, digest in batch['files'].items():
                if sha256(path / file) != digest:
                    raise ValueError('Changed batch record')
            processing = read(path / 'run.json')
            pred = read(path / 'predictions.json')
            batch_scores = read(path / 'point-scores.json')
            if (processing['config'] != identities['method_configs'][arm] or
                processing['source_hashes'] != identities['source_hashes'] or
                pred['config'] != identities['detector'] or
                pred['model'] != identities['model'] or
                pred['processing_config'] != processing['config'] or
                len(processing['frames']) != 25 or len(pred['frames']) != 25):
                raise ValueError('Batch method/detector/source contract differs')
            for source, digest in identities['source_hashes'].items():
                if sha256(path / 'source' / source) != digest:
                    raise ValueError('Saved source snapshot differs')
            for processed, prediction, score in zip(processing['frames'], pred['frames'], batch_scores):
                fid = processed['frame_id']
                if (fid != prediction['frame_id'] or fid != score['frame_id'] or
                    processed['input_sha256'] != references[fid]['sha256'] or
                    processed['output_sha256'] != prediction['processed_sha256'] or
                    prediction['image_shape'] != [1080, 1920] or
                    prediction != by_id[fid]):
                    raise ValueError('Batch input/output/prediction linkage differs')
                if any(score.get(k) != v for k, v in all_scores[arm][fid].items()):
                    raise ValueError('Batch point scores differ from the aggregate')
                if score['retained_output']:
                    image_path = ROOT / score['retained_output']
                    if sha256(image_path) != processed['output_sha256']:
                        raise ValueError('Changed retained output image')
                    with Image.open(image_path) as image:
                        if image.size != (1920, 1080) or image.mode != 'RGB':
                            raise ValueError('Changed retained raster contract')
                    retained += 1
                verified_frames += 1
            verified_batches += 1
    baseline = all_scores['original']
    summary_rows = []
    for arm, run in record['runs'].items():
        rows = all_scores[arm]
        paired = dict(recovered=sum(r['hit'] and not baseline[fid]['hit'] for fid, r in rows.items()),
                      lost=sum(baseline[fid]['hit'] and not r['hit'] for fid, r in rows.items()),
                      absent_alarms_removed=sum(baseline[fid]['absent_false_alarm'] and not r['absent_false_alarm'] for fid, r in rows.items()),
                      absent_alarms_added=sum(r['absent_false_alarm'] and not baseline[fid]['absent_false_alarm'] for fid, r in rows.items()))
        if paired != run['paired_vs_original']:
            raise ValueError('Recomputed paired changes differ')
        summary_rows.append(dict(arm=arm, **run['summary'], **paired))
    with (HERE / 'summary.csv').open(newline='') as stream:
        saved_csv = list(csv.DictReader(stream))
    for actual, expected in zip(saved_csv, summary_rows):
        if actual != {k: str(v) if v is not None else '' for k, v in expected.items()}:
            raise ValueError('Saved CSV differs from recomputed metrics')
    if len(saved_csv) != 15 or verified_frames != 6000 or verified_batches != 240:
        raise ValueError('Incomplete expected experiment')
    baseline_summary = record['runs']['original']['summary']
    highest = max(row['hits'] for row in summary_rows)
    leader_rows = [row for row in summary_rows if row['hits'] == highest]
    leaders = ', '.join(row['arm'] for row in leader_rows)
    leader_tradeoffs = '; '.join(
        f"{row['arm']}: {pct(row['point_precision'])} point precision and "
        f"{row['absent_false_alarms']}/{row['absent']} absent frames flagged"
        for row in leader_rows)
    finding = (f"The highest observed location recall is {pct(highest / baseline_summary['visible'])} "
               f"({highest}/{baseline_summary['visible']}), achieved by {leaders} "
               f"({leader_tradeoffs}). "
               f"Original images locate {baseline_summary['hits']}/{baseline_summary['visible']} "
               f"({pct(baseline_summary['location_recall'])}), with "
               f"{pct(baseline_summary['point_precision'])} point precision and "
               f"{baseline_summary['absent_false_alarms']}/{baseline_summary['absent']} absent frames flagged. ")
    if highest == baseline_summary['hits']:
        finding += 'No preprocessing configuration exceeds original-image recall in this sample.'
    else:
        finding += 'This is a descriptive difference within one source match, not a claim of statistical superiority.'
    balanced = max(summary_rows, key=lambda row: row['point_f1'])
    balance_description = (
        f"By the separately reported point F1 metric, {balanced['arm']} has the "
        f"highest observed value ({balanced['point_f1']:.3f}, versus "
        f"{baseline_summary['point_f1']:.3f} for original images), with "
        f"{pct(balanced['location_recall'])} recall and {pct(balanced['point_precision'])} "
        'point precision. All configurations are reported below; this comparison '
        'does not select parameters or fit a method to these frames.')
    lines = [
        '# Rochester sampled comparison results', '',
        finding, '',
        balance_description, '',
        f"All 15 fixed input configurations completed on 400 native 1080p frames "
        f"(one per second): {baseline_summary['visible']} publisher-visible targets and "
        f"{baseline_summary['absent']} publisher-absent frames. The same fine-tuned YOLO11n "
        'checkpoint and detector settings were used for every method. No parameters were tuned.', '',
        'The primary prediction is the highest-confidence retained ball box center. '
        'A hit lies within 16.52 pixels of the published center. Recall counts every '
        'visible reference, including wrong locations and abstentions. Precision below '
        'is single-point precision for the in-play-ball task, not exhaustive multi-object '
        'box precision. Wrong locations count as both FP and FN.', '',
        '| Input method | Hits | Location recall | Point precision | Point F1 | Wrong location | Absent-frame alarms | Recovered / lost vs original |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for row in summary_rows:
        lines.append(f"| {row['arm']} | {row['hits']} | {pct(row['location_recall'])} | "
                     f"{pct(row['point_precision'])} | {row['point_f1']:.3f} | {row['wrong_locations']} | "
                     f"{row['absent_false_alarms']} | {row['recovered']} / {row['lost']} |")
    inspected = read(HERE / 'inspection-notes.json')
    fid = inspected['frame_id']
    example = all_scores['msr_adapted'][fid]
    original_predictions = read(OUTPUT / 'original/predictions.json')
    original_example = next(r for r in original_predictions['frames'] if r['frame_id'] == fid)
    if original_example['confidence'] or not example['hit'] or baseline[fid]['hit']:
        raise ValueError('The inspected recovery no longer matches its evidence')
    adaptation = record['runs']['msr_adapted']['paired_vs_original']
    lines += ['',
              f"One visually checked example, **{fid}**, is recovered by protected MSR "
              f"at {pct(example['top_confidence'])} confidence with "
              f"{example['center_error_pixels']:.2f}-pixel center error. The original "
              'run has no saved prediction even at the .05 confidence floor. '
              f"Across the full cohort, this method recovers {adaptation['recovered']} "
              f"target and loses {adaptation['lost']}; the example does not establish "
              'an overall benefit. '
              f"[Original frame](../../../../{inspected['source_image']}) and "
              f"[processed frame](../../../../{inspected['processed_image']}) "
              'are retained locally; [inspection notes](inspection-notes.json) '
              'record the visual check.']
    lines += ['',
              'The full [summary](summary.csv) also reports any-box target recall, extra '
              'detections, frame correctness, F1, and fixed half/double-radius sensitivities. '
              'All per-frame predictions and scores are saved under '
              '`runs/external/rochester-1fps-finetuned-v1/`.', '',
              'This is a deterministic sample from one correlated daylight match, using '
              'publisher annotations with spot checks. It does not establish nighttime '
              'glare performance or session-independent statistical superiority. These '
              'center-based results remain separate from our box-IoU/AP results. The '
              'existing report PDF and earlier external cohort are unchanged.', '']
    (HERE / 'RESULTS.md').write_text('\n'.join(lines))
    verification = dict(status='passed', methods=15, frames_per_method=400,
                        recomputed_point_scores=verified_frames, verified_batches=verified_batches,
                        retained_output_images_rehashed=retained,
                        all_inputs_and_source_snapshots_rehashed=True,
                        all_predictions_same_model_config=True,
                        unchanged_implementation_and_configs_from_prior_comparison=True,
                        verification_script_sha256=sha256(Path(__file__)),
                        inspection_notes_sha256=sha256(HERE / 'inspection-notes.json'),
                        generated_nonexample_outputs='Verified before pruning during inference; not retained for post-hoc rehash',
                        summary_sha256=sha256(HERE / 'summary.csv'),
                        results_sha256=sha256(HERE / 'RESULTS.md'))
    (HERE / 'comparison-verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    print(json.dumps(verification, indent=2))


if __name__ == '__main__':
    main()
