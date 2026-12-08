"""Preserve every decoded frame as a verified lossless RGB image, before selection."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from importlib.metadata import version as package_version
from pathlib import Path
import hashlib
import io
import json
import re
import shutil
import threading

import av
from PIL import Image

from .color import POLICY, convert
from .data import capture_path, sha256, verify_captures
from .video import inspect_video


def _write_json(path, value):
    temporary = path.with_suffix('.json.partial')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def _save_frame(root, destination, source, index, frame, image, policy, settings, stop):
    if stop.is_set():
        raise RuntimeError('Extraction stopped after another frame failed')
    frame_id = f"{source['video_id']}_f{index:06d}"
    path = destination / f'{frame_id}.webp'
    pixels = image.tobytes()
    pixel_hash = hashlib.sha256(pixels).hexdigest()
    if path.exists():
        with Image.open(path) as saved:
            if saved.mode != 'RGB' or saved.size != image.size or saved.tobytes() != pixels:
                raise ValueError(f'Existing frame differs; refusing overwrite: {path}')
    else:
        encoded = io.BytesIO()
        image.save(encoded, format='WEBP', lossless=True, exact=True, method=settings['webp_method'])
        with Image.open(io.BytesIO(encoded.getvalue())) as decoded:
            if decoded.mode != 'RGB' or decoded.size != image.size or decoded.tobytes() != pixels:
                raise ValueError(f'Lossless round trip failed: {frame_id}')
        if shutil.disk_usage(root).free - len(encoded.getvalue()) < settings['min_free_bytes']:
            stop.set()
            raise OSError('Disk reserve reached; verified partial frames are resumable')
        temporary = path.with_suffix('.webp.partial')
        temporary.write_bytes(encoded.getvalue())
        temporary.replace(path)
    return {
        'frame_id': frame_id, 'video_id': source['video_id'], 'frame_index': index,
        'pts': frame['pts'], 'time_base': frame['time_base'],
        'timestamp_seconds': frame['timestamp_seconds'],
        'width': image.width, 'height': image.height,
        'path': str(path.relative_to(root)), 'bytes': path.stat().st_size,
        'sha256': sha256(path), 'rgb_sha256': pixel_hash,
        'source_path': source['path'], 'source_sha256': source['sha256'],
        'session_id': source['session_id'], 'source_split': source['split'],
        'split': 'train' if source['split'] == 'pilot' else source['split'],
        'source_domain': 'HLG' if policy == POLICY else 'SDR',
        'color_conversion': policy, 'annotation_status': 'unreviewed',
    }


def prepare_all_frames(root, config, *, progress=None):
    """Decode all frames; retain source geometry, timing, session boundaries and hashes.

    WEBP lossless is exact relative to RGB uint8 extraction (including the explicit
    HLG view). Original HDR precision remains in the immutable source MOV files.
    Completed clips and partial verified image files can be reused with the same
    recipe. Different source/configuration/code identities require a new version.
    """
    root = Path(root).resolve()
    name = config['version']
    if not re.fullmatch(r'[A-Za-z0-9_-]+', name):
        raise ValueError('Unsafe frame archive version')
    if config['sampling'] != 'every_decoded_frame' or config['hlg_policy'] != POLICY:
        raise ValueError('Explicit every-frame sampling and the fixed HLG policy are required')
    if config['format'] != 'lossless-webp' or not 0 <= config['webp_method'] <= 6:
        raise ValueError('Expected lossless WebP with method 0 through 6')
    if not 1 <= config['workers'] <= 16 or config['min_free_bytes'] < 0:
        raise ValueError('Invalid workers or disk reserve')
    sessions = config['session_ids']
    if not sessions or len(set(sessions)) != len(sessions):
        raise ValueError('Select distinct session IDs')
    sources = sorted(verify_captures(root), key=lambda r: (r['session_id'], r['video_id']))
    if set(sessions) - {r['session_id'] for r in sources}:
        raise ValueError('Unknown session ID')
    sources = [r for r in sources if r['session_id'] in sessions]
    inventory = {r['video_id']: inspect_video(capture_path(root, r['path'])) for r in sources}
    for source in sources:
        info = inventory[source['video_id']]
        if info['color_transfer'] not in (1, 18):
            raise ValueError(f"Unsupported source transfer: {source['video_id']}")
        if info['color_transfer'] == 18 and (info['color_primaries'], info['color_space'], info['pixel_format']) != (9, 9, 'yuv420p10le'):
            raise ValueError('HLG sources must use the recorded limited-range BT.2020 10-bit recipe')
    dataset = json.loads((root / 'configs/storage.json').read_text())
    implementation_home = Path(__file__).resolve().parent
    implementation = {f'src/ece253/{name_}': sha256(implementation_home / name_)
                      for name_ in ['frame_archive.py', 'color.py', 'video.py', 'data.py']}
    recipe = {
        'schema_version': 1, 'config': config, 'dataset': dataset,
        'source_checksums': {r['video_id']: r['sha256'] for r in sources},
        'source_implementation_sha256': implementation,
        'packages': {p: package_version(p) for p in ['av', 'numpy', 'Pillow', 'opencv-python']},
        'pixel_policy': 'RGB uint8; native stored raster; no rotation/resizing/interpolation; SDR RGB24 or explicit fixed HLG view',
        'frame_selection': 'All decoded frames, including easy, difficult, ball-absent and unidentifiable frames; no artifact filtering',
        'split_policy': 'Pilot source session remains training; validation source session stays validation; new sessions stay unassigned',
    }
    destination = root / 'data/frames' / name
    destination.mkdir(parents=True, exist_ok=True)
    recipe_path = destination / 'recipe.json'
    if recipe_path.exists():
        if json.loads(recipe_path.read_text()) != recipe:
            raise ValueError('Archive recipe changed; select a new version')
    elif any(destination.iterdir()):
        raise ValueError('Nonempty archive without a recipe; inspect before proceeding')
    else:
        _write_json(recipe_path, recipe)
    stop = threading.Event()
    frames, clips = [], []
    with ThreadPoolExecutor(max_workers=config['workers']) as pool:
        for source in sources:
            folder = destination / source['session_id'] / source['video_id']
            folder.mkdir(parents=True, exist_ok=True)
            clip_manifest = folder / 'frames.json'
            if clip_manifest.exists():
                clip = json.loads(clip_manifest.read_text())
                if clip['source'] != source or clip['recipe_sha256'] != sha256(recipe_path):
                    raise ValueError('Completed clip has a different source or recipe')
                for row in clip['frames']:
                    if sha256(root / row['path']) != row['sha256']:
                        raise ValueError(f"Archived frame changed: {row['path']}")
                frames.extend(clip['frames']); clips.append({k: v for k, v in clip.items() if k != 'frames'})
                if progress: progress({'video_id': source['video_id'], 'frames': len(clip['frames']), 'reused': True})
                continue
            pending, records = [], []
            with av.open(str(capture_path(root, source['path']))) as container:
                stream = container.streams.video[0]
                reported = stream.frames
                policy = POLICY if inventory[source['video_id']]['color_transfer'] == 18 else 'original-SDR-RGB24'
                for index, frame in enumerate(container.decode(video=0)):
                    if frame.time is None or frame.pts is None:
                        raise ValueError('Missing decoded timestamp; no frame-rate guessing permitted')
                    image = Image.fromarray(convert(frame) if policy == POLICY else frame.to_ndarray(format='rgb24'))
                    if image.mode != 'RGB' or image.size != (frame.width, frame.height):
                        raise ValueError('Unexpected frame geometry or mode')
                    timing = {'pts': frame.pts, 'time_base': str(frame.time_base), 'timestamp_seconds': float(frame.time)}
                    pending.append(pool.submit(_save_frame, root, folder, source, index, timing, image, policy, config, stop))
                    if len(pending) >= 2 * config['workers']:
                        records.append(pending.pop(0).result())
                        if progress and len(records) % 50 == 0:
                            progress({'video_id': source['video_id'], 'frames_written': len(records), 'reported_frames': reported})
                records.extend(f.result() for f in pending)
            if not records or (reported and len(records) != reported):
                raise ValueError(f"Decoded count differs from reported count: {source['video_id']}")
            if [r['frame_index'] for r in records] != list(range(len(records))):
                raise ValueError('Missing or reordered decoded frames')
            if any(a['timestamp_seconds'] > b['timestamp_seconds'] for a, b in zip(records, records[1:])):
                raise ValueError('Non-monotone decoded timestamps')
            clip = {'source': source, 'recipe_sha256': sha256(recipe_path), 'reported_frames': reported,
                    'decoded_frames': len(records), 'first_timestamp': records[0]['timestamp_seconds'],
                    'last_timestamp': records[-1]['timestamp_seconds'], 'frames': records}
            _write_json(clip_manifest, clip)
            frames.extend(records); clips.append({k: v for k, v in clip.items() if k != 'frames'})
            if progress: progress({'video_id': source['video_id'], 'completed_frames': len(records), 'archive_frames': len(frames)})
    # Recheck immutable inputs and implementation before declaring the archive complete.
    verify_captures(root, sources)
    for name_, digest in implementation.items():
        if sha256(implementation_home / Path(name_).name) != digest:
            raise ValueError('Implementation changed during extraction')
    manifest = {'recipe': recipe, 'recipe_sha256': sha256(recipe_path),
                'status': 'complete', 'annotation_status': 'unreviewed; no labels or artifact flags assigned',
                'counts_by_session': dict(Counter(r['session_id'] for r in frames)),
                'clips': clips, 'frames': frames}
    _write_json(destination / 'frames.json', manifest)
    return manifest
