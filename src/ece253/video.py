"""Decode source timestamps without modifying originals or guessing capture sessions."""
import json
import math
import re
from pathlib import Path
import av
from PIL import Image
from .data import load_captures, verify_captures, capture_path, sha256


def ensure_supported_transfer(transfer):
    if transfer in (16, 18):
        raise ValueError('HDR PQ/HLG input requires an explicit shared tone-mapping policy; direct SDR extraction is disabled')


def inspect_video(path):
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        codec = stream.codec_context
        return {
            'width': stream.width, 'height': stream.height,
            'average_fps': float(stream.average_rate) if stream.average_rate else None,
            'duration_seconds': container.duration / av.time_base if container.duration is not None else None,
            'codec': codec.name, 'pixel_format': codec.format.name if codec.format else None,
            'color_transfer': getattr(codec, 'color_trc', None),
            'color_primaries': getattr(codec, 'color_primaries', None),
            'color_space': getattr(codec, 'colorspace', None),
            'metadata': {k: v for k, v in stream.metadata.items() if k in ('creation_time', 'rotate')},
            'orientation_policy': 'stored raster; no automatic rotation or geometric warp',
        }


def extract_video(source, destination, video_id, *, interval_seconds, max_frames):
    if not math.isfinite(interval_seconds) or interval_seconds <= 0 or max_frames <= 0:
        raise ValueError('Extraction interval and max_frames must be positive')
    if not re.fullmatch(r'[A-Za-z0-9_-]+', video_id):
        raise ValueError('Unsafe video_id')
    metadata = inspect_video(source)
    ensure_supported_transfer(metadata['color_transfer'])
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    records, origin, next_sample = [], None, 0.0
    with av.open(str(source)) as container:
        for index, frame in enumerate(container.decode(video=0)):
            if frame.time is None:
                raise ValueError('Decoded frame has no timestamp; frame-rate based timestamp guessing is disabled')
            timestamp = float(frame.time)
            if origin is None:
                origin = timestamp; next_sample = timestamp
            if timestamp + 1e-7 < next_sample:
                continue
            frame_id = f'{video_id}_f{index:06d}'
            path = destination / f'{frame_id}.png'
            if path.exists():
                raise FileExistsError(f'Will not overwrite extracted frame: {path}')
            image = frame.to_ndarray(format='rgb24')
            Image.fromarray(image).save(path)
            records.append({'frame_id': frame_id, 'video_id': video_id, 'frame_index': index,
                            'timestamp_seconds': timestamp, 'width': frame.width, 'height': frame.height,
                            'file_name': path.name, 'sha256': sha256(path)})
            while next_sample <= timestamp + 1e-7:
                next_sample += interval_seconds
            if len(records) >= max_frames:
                break
    return records


def prepare_development_frames(root, config):
    root = Path(root).resolve()
    selected = config['video_ids']
    if not selected or len(selected) != len(set(selected)):
        raise ValueError('Select distinct pilot video IDs')
    captures = {r['video_id']: r for r in load_captures(root)}
    rows = [captures[name] for name in selected]
    if any(row['split'] != 'pilot' for row in rows):
        raise ValueError('Default preparation is pilot/development only; unassigned/test sources are not consumed')
    verify_captures(root, rows)
    version = config['version']
    if not re.fullmatch(r'[A-Za-z0-9_-]+', version):
        raise ValueError('Unsafe frame version')
    destination = root / 'data/frames' / version
    manifest = destination / 'frames.json'
    dataset = json.loads((root / 'configs/storage.json').read_text())
    recipe = {'config': config, 'dataset_revision': dataset['hf_dataset_revision'], 'pyav_version': av.__version__,
              'source_checksums': {r['video_id']: r['sha256'] for r in rows}}
    if manifest.exists():
        previous = json.loads(manifest.read_text())
        if previous['recipe'] != recipe:
            raise ValueError('Frame version exists with a different recipe; choose a new version')
        for row in previous['frames']:
            if sha256(root / row['path']) != row['sha256']:
                raise ValueError('Existing frame checksum mismatch')
        return previous
    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError('Incomplete frame output exists; inspect it or choose a new version')
    # Preflight every source before producing any frames.
    inventory = {r['video_id']: inspect_video(capture_path(root, r['path'])) for r in rows}
    for info in inventory.values():
        ensure_supported_transfer(info['color_transfer'])
    frames = []
    for source in rows:
        records = extract_video(capture_path(root, source['path']), destination, source['video_id'],
                                interval_seconds=config['interval_seconds'], max_frames=config['max_frames_per_video'])
        for record in records:
            record.update(path=f'data/frames/{version}/{record.pop("file_name")}', source_path=source['path'],
                          source_sha256=source['sha256'], session_id=source['session_id'], split='development', source_split='pilot')
            frames.append(record)
    if not frames:
        raise ValueError('No frames decoded')
    result = {'recipe': recipe, 'source_metadata': inventory, 'frames': frames,
              'annotation_status': 'unlabeled; do not interpret empty annotations as ball absence',
              'decode_policy': 'SDR RGB uint8, stored raster, no resizing; HDR PQ/HLG rejected'}
    manifest.write_text(json.dumps(result, indent=2) + '\n')
    return result
