"""Read-only capture integrity and pinned restoration across all capture manifests."""
import csv
import hashlib
import json
import shutil
import tempfile
from pathlib import Path, PurePosixPath

REQUIRED = {'video_id', 'path', 'bytes', 'sha256', 'session_id', 'split', 'purpose'}


def sha256(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def capture_path(root, relative):
    path = PurePosixPath(relative)
    if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] != 'raw' or path.suffix.lower() != '.mov':
        raise ValueError(f'Unsafe capture path: {relative}')
    base = (Path(root) / 'data').resolve()
    target = base.joinpath(*path.parts)
    if target.is_symlink() or base not in target.resolve().parents:
        raise ValueError(f'Capture must be a regular file within data/: {relative}')
    return target


def manifest_paths(root):
    directory = Path(root) / 'data/manifests'
    return sorted(set(directory.glob('*-videos.csv')) | set(directory.glob('captures-*.csv')))


def load_captures(root):
    rows, seen, ids = [], set(), set()
    for manifest in manifest_paths(root):
        with manifest.open(newline='') as stream:
            reader = csv.DictReader(stream)
            if not REQUIRED.issubset(reader.fieldnames or []):
                raise ValueError(f'Missing manifest fields: {manifest}')
            for row in reader:
                capture_path(root, row['path'])
                if row['path'] in seen or row['video_id'] in ids:
                    raise ValueError('Duplicate capture path or video_id')
                if int(row['bytes']) <= 0 or len(row['sha256']) != 64 or any(c not in '0123456789abcdef' for c in row['sha256']):
                    raise ValueError('Invalid capture size or checksum')
                if not row['session_id'] and row['split'] != 'unassigned':
                    raise ValueError('Unknown session must retain unassigned split')
                seen.add(row['path']); ids.add(row['video_id']); rows.append(dict(row))
    if not rows:
        raise ValueError('No captures in registered manifests')
    return rows


def verify_captures(root, rows=None):
    rows = load_captures(root) if rows is None else rows
    for row in rows:
        target = capture_path(root, row['path'])
        if not target.is_file():
            raise ValueError(f'Missing capture: {row["path"]}; run make data-restore')
        if target.stat().st_size != int(row['bytes']) or sha256(target) != row['sha256']:
            raise ValueError(f'Capture size/checksum mismatch: {row["path"]}')
    return rows


def restore_captures(root):
    from huggingface_hub import hf_hub_download
    root = Path(root)
    config = json.loads((root / 'configs/storage.json').read_text())
    revision = config['hf_dataset_revision']
    if len(revision) != 40 or any(c not in '0123456789abcdef' for c in revision):
        raise ValueError('Restoration requires a pinned full dataset commit SHA')
    rows = load_captures(root)
    for row in rows:
        target = capture_path(root, row['path'])
        if not target.exists():
            hf_hub_download(repo_id=config['hf_dataset_repo'], repo_type='dataset', revision=revision, filename=row['path'], local_dir=root / 'data')
    return verify_captures(root, rows)


def prepare_bundle(root):
    root = Path(root)
    rows = verify_captures(root)
    scratch = root / 'tmp'; scratch.mkdir(exist_ok=True)
    bundle = Path(tempfile.mkdtemp(prefix='hf-dataset-', dir=scratch))
    shutil.copy2(root / 'docs/huggingface/dataset-card.md', bundle / 'README.md')
    for manifest in manifest_paths(root):
        destination = bundle / 'manifests' / manifest.name
        destination.parent.mkdir(exist_ok=True)
        shutil.copy2(manifest, destination)
    for row in rows:
        destination = bundle / row['path']; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(capture_path(root, row['path']), destination)
        if sha256(destination) != row['sha256']:
            raise ValueError('Staged capture checksum mismatch')
    return bundle
