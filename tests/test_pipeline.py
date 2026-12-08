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


def test_modular_illumination_source_and_runtime_are_captured(tmp_path):
    image=np.arange(12*14*3,dtype=np.uint8).reshape(12,14,3)
    source=tmp_path/'frame.png';Image.fromarray(image).save(source)
    config={'method':'msr','entrypoint':'workspaces.illumination.methods:msr','params':{'sigmas':[1,2,3],'highlight_blend':{'strength':.4}}}
    process_frames([{'frame_id':'a','path':str(source)}],config,tmp_path/'run')
    info=json.loads((tmp_path/'run/run.json').read_text())
    assert info['method_runtime']['highlight_blend']['strength']==.4
    for name in ['workspaces/illumination/highlights.py','workspaces/illumination/tiling.py','workspaces/illumination/uformer_backend.py','workspaces/illumination/vendor/flare7k/uformer_arch.py','workspaces/illumination/vendor/flare7k/LICENSE','models/flare7kpp-uformer.json']:
        assert name in info['source_hashes'] and (tmp_path/'run/source'/name).is_file()


def test_runtime_metadata_follows_executed_callable_not_display_label():
    from ece253.processing import describe_method_runtime
    metadata=describe_method_runtime({'method':'uformer','entrypoint':'workspaces.illumination.methods:msr','params':{}})
    assert metadata['baseline'].startswith('Equal-weight RGB MSR')


def test_source_capture_supports_minimal_roots_and_nested_owner_modules(tmp_path):
    from ece253.pipeline import capture_source_hashes
    assert capture_source_hashes(tmp_path)=={}
    helper=tmp_path/'workspaces/illumination/helpers/mask.py';helper.parent.mkdir(parents=True);helper.write_text('MASK_VERSION=1\n')
    captured=capture_source_hashes(tmp_path)
    assert 'workspaces/illumination/helpers/mask.py' in captured
    helper.write_text('MASK_VERSION=2\n')
    assert capture_source_hashes(tmp_path)!=captured


@pytest.mark.parametrize('suffix', ['png', 'webp'])
def test_identity_link_keeps_original_bytes_pixels_and_inode(tmp_path, suffix):
    image = np.random.default_rng(9).integers(0, 256, (25, 31, 3), dtype=np.uint8)
    source = tmp_path / f'frame.{suffix}'
    Image.fromarray(image).save(source, **({'lossless': True} if suffix == 'webp' else {}))
    before = source.read_bytes()
    output = tmp_path / 'run'
    rows = process_frames([{'frame_id': 'a', 'path': str(source)}], {'entrypoint': 'identity', 'params': {}}, output, identity_storage='hardlink')
    linked = output / rows[0]['output_path']
    assert linked.stat().st_ino == source.stat().st_ino
    assert source.read_bytes() == linked.read_bytes() == before
    assert rows[0]['input_sha256'] == rows[0]['output_sha256']
    np.testing.assert_array_equal(np.array(Image.open(linked)), image)


def test_link_policy_rejects_nonidentity_and_implicit_color_conversion(tmp_path):
    source = tmp_path / 'gray.png'; Image.new('L', (8, 9), 17).save(source)
    rows = [{'frame_id': 'a', 'path': str(source)}]
    with pytest.raises(ValueError, match='pure identity'):
        process_frames(rows, {'entrypoint': 'workspaces.illumination.methods:msr'}, tmp_path / 'method', identity_storage='hardlink')
    with pytest.raises(ValueError, match='native RGB'):
        process_frames(rows, {'entrypoint': 'identity'}, tmp_path / 'gray', identity_storage='hardlink')
