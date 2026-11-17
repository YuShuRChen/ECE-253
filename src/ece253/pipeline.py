"""Shared processing runner; unique runs and immutable source-frame provenance."""
import json
import re
import subprocess
import time
from pathlib import Path
import numpy as np
from PIL import Image
from .data import sha256
from .processing import apply_method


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
    output.mkdir(parents=True)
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
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=Path(__file__).resolve().parents[2], text=True).strip()
        dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=Path(__file__).resolve().parents[2], text=True).strip())
    except subprocess.CalledProcessError:
        commit, dirty = None, True
    (output / 'run.json').write_text(json.dumps({'config': config, 'code_commit': commit, 'working_tree_dirty': dirty,
                                               'frames': records, 'status': 'processing only; no detector metrics'}, indent=2) + '\n')
    return records
