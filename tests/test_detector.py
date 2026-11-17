import hashlib
import io
import json
from pathlib import Path
import pytest
from ece253.detector import SOURCE, prepare_detector


def pinned_model(root, payload):
    record = {'name': 'YOLO11n', 'path': 'models/pretrained/yolo11n.pt', 'source': SOURCE,
              'sha256': hashlib.sha256(payload).hexdigest(), 'bytes': len(payload)}
    path = root / 'models/yolo11n.json'; path.parent.mkdir(parents=True)
    path.write_text(json.dumps(record))
    return path


def test_fresh_clone_restores_missing_weights_against_tracked_manifest(tmp_path, monkeypatch):
    payload = b'x' * 200000
    manifest = pinned_model(tmp_path, payload); before = manifest.read_bytes()
    monkeypatch.setattr('urllib.request.urlopen', lambda *args, **kwargs: io.BytesIO(payload))
    result = prepare_detector(tmp_path)
    assert (tmp_path / result['path']).read_bytes() == payload
    assert manifest.read_bytes() == before


def test_restore_rejects_changed_upstream_model_without_replacing_manifest(tmp_path, monkeypatch):
    manifest = pinned_model(tmp_path, b'x' * 200000); before = manifest.read_bytes()
    requested = []
    monkeypatch.setattr('urllib.request.urlopen', lambda *args, **kwargs: (requested.append(args[0]), io.BytesIO(b'y' * 200000))[1])
    with pytest.raises(ValueError, match='checksum'):
        prepare_detector(tmp_path)
    assert manifest.read_bytes() == before
    assert requested == [SOURCE]
    assert not (tmp_path / 'models/pretrained/yolo11n.pt').exists()
