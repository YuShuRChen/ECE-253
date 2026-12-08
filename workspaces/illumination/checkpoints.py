"""Explicit preparation and checksum verification for the released Uformer weights."""
from pathlib import Path
import json
import shutil
import tempfile
import urllib.request
import zipfile

from ece253.data import sha256

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = 'models/flare7kpp-uformer.json'


def project_path(value):
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def read_manifest(value=DEFAULT_MANIFEST):
    path = project_path(value)
    record = json.loads(path.read_text())
    if record['architecture'] != {'img_size': 512, 'img_ch': 3, 'output_ch': 6}:
        raise ValueError('Expected the released Flare7K++ 512-pixel, six-channel Uformer')
    digest = record['sha256']
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('Checkpoint manifest must pin a SHA-256 digest')
    return path, record


def verify_checkpoint(manifest=DEFAULT_MANIFEST):
    metadata, record = read_manifest(manifest)
    checkpoint = project_path(record['path'])
    if not checkpoint.is_file():
        raise FileNotFoundError(f'Uformer checkpoint missing: {checkpoint}. Run python -m workspaces.illumination.prepare_uformer')
    if checkpoint.stat().st_size != record['bytes'] or sha256(checkpoint) != record['sha256']:
        raise ValueError(f'Uformer checkpoint checksum/size mismatch: {checkpoint}')
    return checkpoint, record, sha256(metadata)


def prepare_checkpoint(manifest=DEFAULT_MANIFEST, *, archive=None):
    """Download only when explicitly requested by the preparation entry point."""
    _, record = read_manifest(manifest)
    target = project_path(record['path'])
    if target.exists():
        return verify_checkpoint(manifest)[0]
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='uformer-', dir=target.parent) as directory:
        scratch = Path(directory)
        source = Path(archive) if archive is not None else scratch / 'checkpoint.zip'
        if archive is None:
            with urllib.request.urlopen(record['download']['url'], timeout=60) as response, source.open('wb') as stream:
                shutil.copyfileobj(response, stream)
        if source.stat().st_size != record['download']['archive_bytes'] or sha256(source) != record['download']['archive_sha256']:
            raise ValueError('Official checkpoint archive differs from the pinned download')
        output = scratch / 'weights.pth'
        with zipfile.ZipFile(source) as zipped:
            member = zipped.getinfo(record['download']['member'])
            if member.file_size != record['bytes']:
                raise ValueError('Checkpoint archive member has an unexpected size')
            with zipped.open(member) as src, output.open('wb') as dst:
                shutil.copyfileobj(src, dst)
        if sha256(output) != record['sha256']:
            raise ValueError('Extracted checkpoint does not match its pinned checksum')
        output.replace(target)
    return verify_checkpoint(manifest)[0]
