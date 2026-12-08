import json
from pathlib import Path
import pytest
from ece253.frame_inspection import build_frame_browser


def test_browser_uses_saved_manifest_and_real_frame_links(tmp_path):
    folder = tmp_path / 'data/frames/all-v1'; folder.mkdir(parents=True)
    image = folder / 'session-001/clip/clip_f000000.webp'; image.parent.mkdir(parents=True); image.write_bytes(b'fixture')
    frame = dict(frame_id='clip_f000000', video_id='clip', session_id='session-001', frame_index=0,
                 timestamp_seconds=.125, width=3840, height=2160, source_domain='SDR',
                 color_conversion='original-SDR-RGB24', split='train', source_path='raw/session-001/clip.MOV',
                 path=str(image.relative_to(tmp_path)))
    manifest = folder / 'frames.json'
    manifest.write_text(json.dumps({'status':'complete','recipe':{'config':{'version':'all-v1'}},'frames':[frame]}))
    output = build_frame_browser(tmp_path, manifest)
    text = output.read_text()
    assert '1 frames · 1 source videos · 1 recording visits' in text
    assert 'session-001/clip/clip_f000000.webp' in text and '0.125' in text
    assert 'Unreviewed' in text and 'artifact tags and ball labels are unassigned' in text
    image.unlink()
    with pytest.raises(ValueError, match='Missing archived image'):
        build_frame_browser(tmp_path, manifest)
