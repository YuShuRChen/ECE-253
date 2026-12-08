import csv
import hashlib
import json
from pathlib import Path

import av
import numpy as np
from PIL import Image
import pytest

from ece253.frame_archive import prepare_all_frames
from ece253.video import extract_video


def fixture_root(tmp_path):
    source = tmp_path / 'data/raw/session-001/clip.MOV'
    source.parent.mkdir(parents=True)
    with av.open(str(source), 'w', format='mp4') as container:
        stream = container.add_stream('mpeg4', rate=4)
        stream.width, stream.height, stream.pix_fmt = 32, 24, 'yuv420p'
        for index in range(8):
            array = np.random.default_rng(index).integers(0, 256, (24, 32, 3), dtype=np.uint8)
            for packet in stream.encode(av.VideoFrame.from_ndarray(array, format='rgb24')):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)
    # Real source videos explicitly identify BT.709. MPEG-4 fixture headers omit it.
    import ece253.frame_archive as module
    original_inspect = module.inspect_video
    def inspect(path):
        result = original_inspect(path)
        result['color_transfer'] = 1
        return result
    manifest = tmp_path / 'data/manifests/pilot-videos.csv'
    manifest.parent.mkdir(parents=True)
    row = dict(video_id='clip', path='raw/session-001/clip.MOV', bytes=source.stat().st_size,
               sha256=hashlib.sha256(source.read_bytes()).hexdigest(), session_id='session-001',
               split='pilot', purpose='fixture')
    with manifest.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row)); writer.writeheader(); writer.writerow(row)
    (tmp_path / 'configs').mkdir()
    (tmp_path / 'configs/storage.json').write_text(json.dumps({'hf_dataset_repo': 'fixture', 'hf_dataset_revision': 'a' * 40}))
    config = dict(version='all-v1', session_ids=['session-001'], sampling='every_decoded_frame',
                  format='lossless-webp', webp_method=0, hlg_policy='hlg1000-reinhard100-srgb-v1',
                  workers=2, min_free_bytes=0)
    return source, config, inspect


def test_all_frames_native_pixels_timing_and_resume(tmp_path, monkeypatch):
    source, config, inspect = fixture_root(tmp_path)
    monkeypatch.setattr('ece253.frame_archive.inspect_video', inspect)
    original = source.read_bytes()
    archive = prepare_all_frames(tmp_path, config)
    assert len(archive['frames']) == 8
    with av.open(str(source)) as container:
        for index, (frame, row) in enumerate(zip(container.decode(video=0), archive['frames'], strict=True)):
            assert row['frame_index'] == index
            assert row['pts'] == frame.pts and row['time_base'] == str(frame.time_base)
            assert row['timestamp_seconds'] == float(frame.time)
            assert row['session_id'] == 'session-001' and row['split'] == 'train'
            assert row['annotation_status'] == 'unreviewed'
            with Image.open(tmp_path / row['path']) as saved:
                assert saved.size == (32, 24) and saved.mode == 'RGB'
                assert np.array_equal(np.asarray(saved), frame.to_ndarray(format='rgb24'))
    assert source.read_bytes() == original
    first = tmp_path / archive['frames'][0]['path']; previous = first.stat().st_mtime_ns
    assert prepare_all_frames(tmp_path, config) == archive
    assert first.stat().st_mtime_ns == previous
    first.write_bytes(b'corrupt')
    with pytest.raises(ValueError, match='Archived frame changed'):
        prepare_all_frames(tmp_path, config)


def test_archive_recipe_change_requires_new_version(tmp_path, monkeypatch):
    _, config, inspect = fixture_root(tmp_path)
    monkeypatch.setattr('ece253.frame_archive.inspect_video', inspect)
    prepare_all_frames(tmp_path, config)
    with pytest.raises(ValueError, match='recipe changed'):
        prepare_all_frames(tmp_path, {**config, 'webp_method': 1})


def test_all_frame_path_does_not_disable_default_hdr_guard(tmp_path, monkeypatch):
    source, config, inspect = fixture_root(tmp_path)
    with pytest.raises(ValueError, match='fixed HLG policy'):
        prepare_all_frames(tmp_path, {**config, 'hlg_policy': 'automatic'})
    monkeypatch.setattr('ece253.video.inspect_video', lambda _: {'color_transfer': 18})
    with pytest.raises(ValueError, match='HDR'):
        extract_video(source, tmp_path / 'wrong', 'clip', interval_seconds=.25, max_frames=10)
