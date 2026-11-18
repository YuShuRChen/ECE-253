from pathlib import Path
import json
import av
import numpy as np
import pytest
from ece253.video import extract_video, inspect_video


def sample_video(path):
    with av.open(str(path), 'w', format='mp4') as container:
        stream = container.add_stream('mpeg4', rate=4)
        stream.width = 32; stream.height = 24; stream.pix_fmt = 'yuv420p'
        for i in range(8):
            frame = av.VideoFrame.from_ndarray(np.full((24, 32, 3), i * 20, dtype=np.uint8), format='rgb24')
            for packet in stream.encode(frame): container.mux(packet)
        for packet in stream.encode(): container.mux(packet)


def test_extract_uses_decoded_timestamps_and_preserves_source(tmp_path):
    source = tmp_path / 'source.MOV'; sample_video(source)
    before = source.read_bytes()
    destination = tmp_path / 'frames'; destination.mkdir()
    records = extract_video(source, destination, 'clip', interval_seconds=0.5, max_frames=3)
    assert [r['frame_index'] for r in records] == [0, 2, 4]
    assert [r['timestamp_seconds'] for r in records] == [0.0, 0.5, 1.0]
    assert all((r['width'], r['height']) == (32, 24) for r in records)
    assert source.read_bytes() == before
    info = inspect_video(source)
    assert info['width'] == 32 and info['height'] == 24


@pytest.mark.parametrize('interval, limit', [(0, 2), (-1, 2), (1, 0)])
def test_reject_invalid_extraction_settings(tmp_path, interval, limit):
    with pytest.raises(ValueError):
        extract_video(tmp_path / 'absent.MOV', tmp_path, 'clip', interval_seconds=interval, max_frames=limit)
