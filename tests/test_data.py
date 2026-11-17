import csv
import hashlib
from pathlib import Path
import pytest
from ece253.data import load_captures, verify_captures


def manifest(root, relative='raw/pilot/a.MOV', **overrides):
    path = root / 'data/manifests/pilot-videos.csv'
    path.parent.mkdir(parents=True)
    row = dict(video_id='a', path=relative, bytes='3', sha256=hashlib.sha256(b'abc').hexdigest(), session_id='pilot-1', split='pilot', purpose='development')
    row.update(overrides)
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader(); w.writerow(row)
    return row


def test_verify_manifest_and_detect_corruption(tmp_path):
    manifest(tmp_path)
    capture = tmp_path / 'data/raw/pilot/a.MOV'
    capture.parent.mkdir(parents=True); capture.write_bytes(b'abc')
    rows = load_captures(tmp_path)
    assert len(verify_captures(tmp_path, rows)) == 1
    capture.write_bytes(b'abd')
    with pytest.raises(ValueError, match='checksum'):
        verify_captures(tmp_path, rows)


@pytest.mark.parametrize('relative', ['../outside.MOV', '/tmp/a.MOV', 'raw/../../a.MOV', 'frames/a.MOV'])
def test_reject_unsafe_capture_paths(tmp_path, relative):
    manifest(tmp_path, relative)
    with pytest.raises(ValueError):
        load_captures(tmp_path)


def test_reject_symlink_capture(tmp_path):
    manifest(tmp_path)
    outside = tmp_path / 'outside.MOV'; outside.write_bytes(b'abc')
    capture = tmp_path / 'data/raw/pilot/a.MOV'; capture.parent.mkdir(parents=True)
    capture.symlink_to(outside)
    with pytest.raises(ValueError):
        load_captures(tmp_path)


def test_unknown_session_remains_unassigned(tmp_path):
    manifest(tmp_path, session_id='', split='unassigned')
    row = load_captures(tmp_path)[0]
    assert row['session_id'] == '' and row['split'] == 'unassigned'
