import json
from pathlib import Path
from ece253.annotations import create_template


def test_unreviewed_frames_are_not_negative_labels_and_edits_survive(tmp_path):
    path = tmp_path / 'frames.json'
    path.write_text(json.dumps({'frames': [{'frame_id': 'clip_f000000', 'path': 'data/frames/a.png', 'width': 32, 'height': 24, 'session_id': 'pilot-1', 'split': 'development'}]}))
    output = tmp_path / 'labels.json'
    first = create_template(path, output)
    assert first['frames'][0]['objects'] is None
    assert first['frames'][0]['annotation_status'] == 'unreviewed'
    edited = {'human_edits': True};output.write_text(json.dumps(edited))
    assert create_template(path, output) == edited
    assert json.loads(output.read_text()) == edited
