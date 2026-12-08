import hashlib,json,zipfile
from pathlib import Path
import pytest
from workspaces.illumination.checkpoints import prepare_checkpoint,verify_checkpoint


def checkpoint_fixture(tmp_path):
    blob=b'weights-fixture';archive=tmp_path/'authors.zip'
    with zipfile.ZipFile(archive,'w') as z:z.writestr('net_g_last.pth',blob)
    manifest=tmp_path/'model.json'
    manifest.write_text(json.dumps({'path':str(tmp_path/'model.pth'),'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'architecture':{'img_size':512,'img_ch':3,'output_ch':6},'download':{'archive_bytes':archive.stat().st_size,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'member':'net_g_last.pth'}}))
    return manifest,archive


def test_explicit_archive_restore_and_no_overwrite_of_corruption(tmp_path):
    manifest,archive=checkpoint_fixture(tmp_path)
    target=prepare_checkpoint(manifest,archive=archive)
    assert verify_checkpoint(manifest)[0]==target
    target.write_bytes(b'tampered')
    with pytest.raises(ValueError,match='checksum'):prepare_checkpoint(manifest,archive=archive)


def test_missing_checkpoint_fails_without_network_or_placeholder(tmp_path):
    manifest,_=checkpoint_fixture(tmp_path)
    with pytest.raises(FileNotFoundError,match='prepare_uformer'):verify_checkpoint(manifest)


def test_changed_download_is_rejected(tmp_path):
    manifest,archive=checkpoint_fixture(tmp_path);archive.write_bytes(b'not the released archive')
    with pytest.raises(ValueError,match='pinned download'):prepare_checkpoint(manifest,archive=archive)
