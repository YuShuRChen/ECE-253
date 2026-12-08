"""Independently verify complete archive coverage and frozen prediction identity."""
from collections import Counter
import json
from pathlib import Path

from ece253.data import sha256
from ece253.pipeline import capture_source_hashes

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/allframes-pretrained-v1'


def main():
    record = json.loads((OUTPUT / 'record.json').read_text())
    assert record['status'] == 'complete' and record['frames_completed'] == 4352
    assert record['source_hashes'] == capture_source_hashes(ROOT)
    assert sha256(HERE / 'PLAN.md') == record['plan_sha256'] and sha256(HERE / 'run.py') == record['runner_sha256']
    assert sha256(ROOT / record['model']['path']) == record['model']['sha256']
    archive = ROOT / 'data/frames/all-frames-v1/frames.json'
    assert sha256(archive) == record['archive_sha256']
    expected = {r['frame_id']: r for r in json.loads(archive.read_text())['frames']}
    assert len(expected) == 4352
    seen, proposals, per_clip_predictions = set(), 0, {}
    for video, meta in record['runs'].items():
        folder = ROOT / meta['path']
        assert sha256(folder / 'run.json') == meta['run_json_sha256'] and sha256(folder / 'predictions.json') == meta['predictions_sha256']
        run = json.loads((folder / 'run.json').read_text())
        det = json.loads((folder / 'predictions.json').read_text())
        assert run['config']['entrypoint'] == 'identity' and run['image_storage'] == 'hardlink'
        assert det['config'] == record['detector'] and det['model']['sha256'] == record['model']['sha256']
        assert run['source_hashes'] == det['source_hashes'] == record['source_hashes']
        images = {r['frame_id']: r for r in run['frames']}
        assert len(det['frames']) == len(images) == meta['frames']
        for pred in det['frames']:
            fid = pred['frame_id']; source = expected[fid]; image = images[fid]
            assert fid not in seen and source['video_id'] == video
            seen.add(fid)
            per_clip_predictions[fid] = pred
            assert sha256(ROOT / source['path']) == sha256(folder / image['output_path']) == source['sha256'] == image['input_sha256'] == image['output_sha256'] == pred['processed_sha256']
            assert pred['image_shape'] == [source['height'], source['width']]
            assert len(pred['confidence']) == len(pred['boxes_xyxy']) == len(pred['class_ids'])
            assert all(c == 32 for c in pred['class_ids'])
            proposals += len(pred['confidence'])
    assert seen == set(expected)
    merged_path = OUTPUT / 'predictions.json'
    assert sha256(merged_path) == record['merged_predictions_sha256']
    merged = json.loads(merged_path.read_text())
    assert len(merged['frames']) == len({r['frame_id'] for r in merged['frames']}) == 4352
    for row in merged['frames']:
        assert {k: v for k, v in row.items() if k != 'prediction'} == expected[row['frame_id']]
        assert row['prediction'] == per_clip_predictions[row['frame_id']]
    counts = dict(Counter(r['session_id'] for r in expected.values()))
    assert counts == {'session-001': 403, 'session-002': 504, 'session-003': 1436, 'session-004': 2009}
    result = {'complete_frames': 4352, 'videos': len(record['runs']), 'counts_by_session': counts,
              'model': record['model']['name'], 'model_sha256': record['model']['sha256'], 'class_ids': [32],
              'saved_proposals_at_floor': proposals, 'all_source_and_prediction_hashes_verified': True,
              'unique_complete_coverage': True, 'no_sampling_or_artifact_filtering': True,
              'four_session_pixel_prediction_format_probe_passed': record['decoder_probe']['all_four_sessions_pixel_and_prediction_equivalent'],
              'prior_ten_frame_predictions_identical': record['prior_ten_frame_predictions_identical'],
              'new_human_reviewed_labels': 0, 'accuracy_metrics_computed': False,
              'verifier_sha256': sha256(Path(__file__)), 'record_sha256': sha256(OUTPUT / 'record.json')}
    (HERE / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
    (OUTPUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
