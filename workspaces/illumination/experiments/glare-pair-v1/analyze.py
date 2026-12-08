"""Verify saved runs and describe image/region changes without accuracy scoring."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from ece253.data import sha256
from ece253.pipeline import capture_source_hashes
from workspaces.illumination.highlights import protected_blend, protection_mask

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent


def main():
    record = json.loads((HERE / 'record.json').read_text())
    output = ROOT / record['run_root']
    assert record['status'] == 'complete'
    assert sha256(HERE / 'PLAN.md') == record['plan_sha256']
    assert sha256(HERE / 'run.py') == record['runner_sha256']
    assert record['source_hashes'] == capture_source_hashes(ROOT)
    assert sha256(ROOT / record['model']['path']) == record['model']['sha256']
    assert sha256(ROOT / 'data/frames/all-frames-v1/frames.json') == record['archive_sha256']
    assert sha256(HERE.parent / 'artifact-candidates-v1/shortlist.json') == record['shortlist_sha256']
    frames = {r['frame_id']: r for r in record['frames']}
    predictions, runs = {}, {}
    for arm, meta in record['runs'].items():
        folder = ROOT / meta['path']
        assert sha256(folder / 'run.json') == meta['run_json_sha256']
        assert sha256(folder / 'predictions.json') == meta['predictions_sha256']
        run = json.loads((folder / 'run.json').read_text())
        det = json.loads((folder / 'predictions.json').read_text())
        assert run['source_hashes'] == det['source_hashes'] == record['source_hashes']
        assert run['config'] == record['method_configs'][arm]
        assert det['config'] == record['detector'] and det['model']['sha256'] == record['model']['sha256']
        predictions[arm] = {r['frame_id']: r for r in det['frames']}
        assert set(predictions[arm]) == set(frames)
        for row in run['frames']:
            fid = row['frame_id']
            assert sha256(ROOT / frames[fid]['path']) == row['input_sha256'] == frames[fid]['sha256']
            assert sha256(folder / row['output_path']) == row['output_sha256'] == predictions[arm][fid]['processed_sha256']
            assert predictions[arm][fid]['image_shape'] == [2160, 3840]
            assert all(c == 0 for c in predictions[arm][fid]['class_ids'])
        runs[arm] = run
    discovery = json.loads((ROOT / 'runs/illumination/artifact-candidates-v1/selection.json').read_text())
    options = record['method_configs']['msr_adapted']['params']['highlight_blend']
    measurements, summaries, checks, baseline_checks = [], [], {}, {}
    for target in record['targets']:
        fid, key = target['frame_id'], target['candidate_id']
        images = {}
        for arm in record['runs']:
            with Image.open(output / arm / f'{fid}.png') as im:
                assert im.mode == 'RGB' and im.size == (3840, 2160)
                images[arm] = np.array(im)
        original = images['original']
        old_folder = ROOT / discovery['runs'][frames[fid]['video_id']]['path']
        old = next(r for r in json.loads((old_folder / 'predictions.json').read_text())['frames'] if r['frame_id'] == fid)
        baseline_checks[key] = all(old[field] == predictions['original'][fid][field] for field in ['processed_sha256', 'boxes_xyxy', 'confidence', 'class_ids', 'image_shape'])
        assert baseline_checks[key], 'Original baseline did not reproduce discovery'
        mask = protection_mask(original, options)
        assets = output / 'inspection'
        assets.mkdir(exist_ok=True)
        Image.fromarray(np.rint(mask * 255).astype(np.uint8)).save(assets / f'{key}-protection-mask.png')
        x1, y1, x2, y2 = target['inspection_roi_xyxy']
        region = np.s_[y1:y2, x1:x2]
        checks[key] = {'protected_core_pixels': int((mask == 1).sum()),
                       'protected_core_fraction': float((mask == 1).mean()),
                       'protection_mean_in_inspection_region': float(mask[region].mean()), 'blends': {}}
        for method in ['msr', 'uformer']:
            expected = protected_blend(original, images[method], options)
            actual = images[f'{method}_adapted']
            error = int(np.abs(expected.astype(np.int16) - actual.astype(np.int16)).max())
            core_exact = bool(np.array_equal(actual[mask == 1], original[mask == 1]))
            checks[key]['blends'][method] = {'max_difference_from_declared_blend': error, 'protected_cores_exact': core_exact}
            assert error <= 1 and core_exact
        for arm, image in images.items():
            pred = predictions[arm][fid]
            overlaps, centers = [], []
            for index, (box, confidence) in enumerate(zip(pred['boxes_xyxy'], pred['confidence'])):
                entry = {'index': index, 'box_xyxy': box, 'confidence': confidence}
                if min(box[2], x2) > max(box[0], x1) and min(box[3], y2) > max(box[1], y1):
                    overlaps.append(entry)
                if x1 <= (box[0] + box[2]) / 2 <= x2 and y1 <= (box[1] + box[3]) / 2 <= y2:
                    centers.append(entry)
            delta = np.abs(image.astype(np.int16) - original.astype(np.int16))
            rgb = image[region].mean(axis=(0, 1))
            best = max((r['confidence'] for r in overlaps), default=None)
            values = {'target': key, 'frame_id': fid, 'arm': arm,
                      'best_confidence_overlapping_inspection_region': best,
                      'boxes_overlapping_region_at_025': sum(r['confidence'] >= .25 for r in overlaps),
                      'boxes_full_frame_at_025': sum(c >= .25 for c in pred['confidence']),
                      'boxes_full_frame_at_floor': len(pred['confidence']),
                      'image_mean_abs_rgb_change_0_255': float(delta.mean()),
                      'region_mean_abs_rgb_change_0_255': float(delta[region].mean()),
                      'image_changed_pixel_fraction': float(np.any(delta != 0, axis=2).mean()),
                      'region_mean_encoded_brightness_0_255': float(rgb @ np.array([.2126, .7152, .0722])),
                      'region_mean_red': float(rgb[0]), 'region_mean_green': float(rgb[1]), 'region_mean_blue': float(rgb[2]),
                      'preprocessing_seconds_single_observation': next(r['preprocessing_seconds'] for r in runs[arm]['frames'] if r['frame_id'] == fid)}
            summaries.append(values)
            measurements.append({**values, 'overlapping_region_predictions': overlaps, 'center_in_region_predictions': centers,
                                 'method_runtime': runs[arm]['method_runtime']})
    with (HERE / 'summary.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    report = {'status': 'verified unlabeled diagnostic; no accuracy metrics', 'targets': record['targets'],
              'region_policy': 'Fixed AI-proposed inspection regions; box overlap is spatial association, not a verified match. Pixel change is not restoration quality.',
              'measurements': measurements, 'blend_checks': checks,
              'original_predictions_reproduce_discovery': baseline_checks,
              'all_ten_outputs_verified': True, 'plan_runner_input_output_model_code_checks_passed': True,
              'analysis_script_sha256': sha256(Path(__file__)), 'run_record_sha256': sha256(HERE / 'record.json'),
              'summary_sha256': sha256(HERE / 'summary.csv')}
    (HERE / 'measurements.json').write_text(json.dumps(report, indent=2) + '\n')
    (output / 'measurements.json').write_text(json.dumps(report, indent=2) + '\n')
    for row in summaries:
        print(json.dumps(row))
    print('BLEND CHECKS', json.dumps(checks))


if __name__ == '__main__':
    main()
