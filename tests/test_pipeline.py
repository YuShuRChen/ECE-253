import json
from pathlib import Path
import numpy as np
from PIL import Image
import pytest
from ece253.pipeline import process_frames


def test_identity_runner_and_refuse_output_overwrite(tmp_path):
    image = np.arange(60, dtype=np.uint8).reshape(4, 5, 3)
    path = tmp_path / 'frame.png'; Image.fromarray(image).save(path)
    output = tmp_path / 'run'
    result = process_frames([{'frame_id': 'a', 'path': str(path)}], {'entrypoint': 'identity', 'params': {}}, output)
    np.testing.assert_array_equal(np.asarray(Image.open(output / 'a.png')), image)
    assert result[0]['frame_id'] == 'a' and result[0]['output_path'] == 'a.png'
    assert result[0]['input_sha256'] == result[0]['output_sha256']
    metadata = json.loads((output / 'run.json').read_text())
    assert metadata['source_hashes']
    for relative in metadata['source_hashes']:
        assert (output / 'source' / relative).is_file()
    with pytest.raises(FileExistsError):
        process_frames([{'frame_id': 'a', 'path': str(path)}], {'entrypoint': 'identity', 'params': {}}, output)


def test_reject_unsafe_frame_id(tmp_path):
    source = tmp_path / 'a.png'; Image.new('RGB', (4, 4)).save(source)
    with pytest.raises(ValueError):
        process_frames([{'frame_id': '../escape', 'path': str(source)}], {'entrypoint': 'identity'}, tmp_path / 'out')
