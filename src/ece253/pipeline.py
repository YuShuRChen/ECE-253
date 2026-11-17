"""Shared processing runner; unique runs and immutable source-frame provenance."""
import json
import re
import subprocess
import time
import shutil
import importlib.metadata
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from .data import sha256
from .processing import apply_method


def capture_source_hashes(root):
    root = Path(root)
    files = set((root / 'src/ece253').glob('*.py'))
    files.update((root / 'workspaces').glob('*/methods.py'))
    files.update((root / 'workspaces').glob('*/configs/*.yaml'))
    files.update((root / 'configs').glob('*.yaml'))
    files.update((root / 'scripts').glob('*.py'))
    files.update(root / name for name in ('pyproject.toml', 'uv.lock', 'models/yolo11n.json'))
    return {str(path.relative_to(root)): sha256(path) for path in sorted(files) if path.is_file()}


def read_frame_manifest(root, manifest):
    root = Path(root).resolve()
    data = json.loads(Path(manifest).read_text())
    records = []
    for row in data['frames']:
        path = (root / row['path']).resolve()
        if root not in path.parents or path.is_symlink():
            raise ValueError('Frame path must remain within repository')
        if sha256(path) != row['sha256']:
            raise ValueError(f'Input frame checksum mismatch: {row["frame_id"]}')
        records.append({**row, 'path': str(path)})
    return data, records


def process_frames(frames, config, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(f'Choose a new output/run ID: {output}')
    ids = [row['frame_id'] for row in frames]
    if not ids or len(ids) != len(set(ids)) or any(not re.fullmatch(r'[A-Za-z0-9_-]+', name) for name in ids):
        raise ValueError('Frame IDs must be nonempty, unique and path-safe')
    root = Path(__file__).resolve().parents[2]
    source_hashes = capture_source_hashes(root)
    output.mkdir(parents=True)
    for relative, digest in source_hashes.items():
        destination = output / 'source' / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, destination)
        if sha256(destination) != digest:
            raise ValueError('Source changed while preparing run snapshot')
    records = []
    for row in frames:
        source = Path(row['path'])
        with Image.open(source) as im:
            image = np.asarray(im.convert('RGB'))
        started = time.perf_counter()
        processed = apply_method(image, config)
        elapsed = time.perf_counter() - started
        destination = output / f'{row["frame_id"]}.png'
        Image.fromarray(processed).save(destination)
        records.append({'frame_id': row['frame_id'], 'input_path': str(source), 'input_sha256': sha256(source),
                        'output_path': destination.name, 'output_sha256': sha256(destination), 'preprocessing_seconds': elapsed})
    if capture_source_hashes(root) != source_hashes:
        raise ValueError('Code/config changed during processing; this incomplete run is not valid')
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=Path(__file__).resolve().parents[2], text=True).strip()
        dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=Path(__file__).resolve().parents[2], text=True).strip())
    except subprocess.CalledProcessError:
        commit, dirty = None, True
    versions = {name: importlib.metadata.version(name) for name in ('numpy', 'Pillow', 'opencv-python')}
    versions['python'] = sys.version.split()[0]
    (output / 'run.json').write_text(json.dumps({'config': config, 'code_commit': commit, 'working_tree_dirty': dirty,
                                               'source_hashes': source_hashes, 'source_snapshot': 'source', 'runtime_versions': versions,
                                               'frames': records, 'status': 'processing only; no detector metrics'}, indent=2) + '\n')
    return records
