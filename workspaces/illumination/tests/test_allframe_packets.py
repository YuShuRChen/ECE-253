import json
from pathlib import Path
import runpy
import shutil

from ece253.data import sha256


def test_archive_packets_keep_all_frames_and_never_promote_detector_proposals(tmp_path):
    owner = Path(__file__).resolve().parents[1]
    builder = owner / 'experiments/allframes-pretrained-v1/build.py'
    namespace = runpy.run_path(str(builder))
    here = tmp_path / 'workspaces/illumination/experiments/allframes-pretrained-v1'
    here.mkdir(parents=True)
    canonical = here.parent / 'illumination-review-v1/build.py'
    canonical.parent.mkdir()
    shutil.copy2(owner / 'experiments/illumination-review-v1/build.py', canonical)
    output = tmp_path / 'runs/illumination/allframes-pretrained-v1'
    output.mkdir(parents=True)
    frames = []
    for index, video in enumerate(['IMG_A', 'IMG_A', 'IMG_B']):
        pred = {'boxes_xyxy': [[2, 3, 8, 9]] if index == 0 else [], 'confidence': [.6] if index == 0 else []}
        frames.append({'frame_id': f'frame_{index}', 'video_id': video, 'frame_index': index,
                       'timestamp_seconds': index / 30, 'session_id': 'session-003', 'split': 'unassigned',
                       'source_domain': 'SDR', 'color_conversion': 'original-SDR-RGB24', 'width': 64, 'height': 36,
                       'path': f'frames/frame_{index}.webp', 'sha256': f'frame_hash_{index}', 'prediction': pred})
    merged = output / 'predictions.json'
    merged.write_text(json.dumps({'frames': frames}))
    (output / 'record.json').write_text(json.dumps({'status': 'complete', 'merged_predictions_sha256': sha256(merged),
             'model': {'sha256': 'model'}, 'detector': {'classes': [32]}, 'operating_threshold': {'value': .0582}}))
    namespace['main'].__globals__.update(ROOT=tmp_path, HERE=here, OUTPUT=output)
    namespace['main']()
    drafts = json.loads((output / 'annotation-drafts.json').read_text())['frames']
    assert len(drafts) == 3 and all(r['objects'] is None and not r['eligible_for_scoring'] for r in drafts)
    assert drafts[0]['proposed_objects'][0]['proposal_class_id'] == 32
    assert drafts[1]['proposed_objects'] == [] and drafts[1]['objects'] is None
    packets = list((output / 'labeling').glob('*/selection.json'))
    assert len(packets) == 2
    assert sum(len(json.loads(p.read_text())['frames']) for p in packets) == 3
    for packet in packets:
        page = packet.with_name('index.html').read_text()
        assert 'id="proposals" checked' not in page
        assert 'Choose detail area' in page and 'location.hash' in page
        assert all(r['frame']['split'] == 'unassigned' for r in json.loads(packet.read_text())['frames'])
