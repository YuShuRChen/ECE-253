"""A shared, provenance-checked pretrained detector for unlabeled diagnostics."""
import importlib.metadata
import json
import os
from pathlib import Path
import tempfile
import urllib.request
from .data import sha256

SOURCE = 'https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt'


def prepare_detector(root):
    root = Path(root)
    target = root / 'models/pretrained/yolo11n.pt'
    manifest = root / 'models/yolo11n.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    record = json.loads(manifest.read_text()) if manifest.exists() else None
    if record is not None and (record['path'] != 'models/pretrained/yolo11n.pt' or record['source'] != SOURCE):
        raise ValueError('Unexpected model path/source in pinned manifest')
    if target.exists():
        if record is None:
            raise FileExistsError('Unregistered model already exists; inspect before adopting it')
        if target.stat().st_size != record['bytes'] or sha256(target) != record['sha256']:
            raise ValueError('Detector checkpoint size/checksum mismatch; original is preserved')
        return record
    # A fresh clone has the tracked manifest but no ignored weights. Restore the
    # same official release asset and require its pinned digest before adoption.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='wb', dir=target.parent, suffix='.download', delete=False) as output:
            temporary = Path(output.name)
            with urllib.request.urlopen(SOURCE, timeout=60) as response:
                total = 0
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > 32 * 1024 * 1024:
                        raise ValueError('Unexpectedly large YOLO11n download')
                    output.write(chunk)
        if total < 100000:
            raise ValueError('Unexpectedly small YOLO11n download')
        digest = sha256(temporary)
        if record is not None and (total != record['bytes'] or digest != record['sha256']):
            raise ValueError('Downloaded checkpoint size/checksum differs from pinned manifest')
        if target.exists():
            raise FileExistsError('Checkpoint appeared during download; refusing overwrite')
        temporary.rename(target)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    if record is None:
        record = {'name': 'YOLO11n', 'path': 'models/pretrained/yolo11n.pt', 'source': SOURCE,
                  'sha256': digest, 'bytes': total,
                  'training_source': 'upstream COCO pretrained; not pickleball-fine-tuned',
                  'purpose': 'initial diagnostic baseline; no accuracy claimed'}
        manifest.write_text(json.dumps(record, indent=2) + '\n')
    return record


def validate_checkpoint(root, config):
    root = Path(root).resolve()
    checkpoint = (root / config['checkpoint']).resolve()
    if root not in checkpoint.parents:
        raise ValueError('Checkpoint must remain within the repository')
    record = json.loads((root / config['checkpoint_manifest']).read_text())
    if record['path'] != config['checkpoint'] or sha256(checkpoint) != record['sha256']:
        raise ValueError('Detector checkpoint checksum/path mismatch')
    return checkpoint, record


def detect_processed_run(root, run, config, *, limit=None):
    root, run = Path(root).resolve(), Path(run).resolve()
    if (root / 'runs').resolve() not in run.parents:
        raise ValueError('Detector input must be a processing run under runs/')
    output = run / 'predictions.json'
    if output.exists():
        raise FileExistsError('Detector output already exists; use a fresh processing run')
    checkpoint, model_record = validate_checkpoint(root, config)
    processed = json.loads((run / 'run.json').read_text())
    from .pipeline import capture_source_hashes
    if processed.get('source_hashes') != capture_source_hashes(root):
        raise ValueError('Code/config changed since processing; use a new processing run')
    rows = processed['frames'][:limit] if limit is not None else processed['frames']
    if not rows:
        raise ValueError('No processed frames for inference')
    for row in rows:
        candidate = (run / row['output_path']).resolve()
        if run not in candidate.parents or sha256(candidate) != row['output_sha256']:
            raise ValueError('Processed frame path/checksum mismatch')
    os.environ.setdefault('YOLO_CONFIG_DIR', str(root / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(root / 'tmp/matplotlib'))
    from ultralytics import YOLO
    model = YOLO(str(checkpoint))
    if any(model.names.get(index) != config['expected_class'] for index in config['classes']):
        raise ValueError('Detector class mapping differs from shared configuration')
    settings = {k: config[k] for k in ('classes', 'imgsz', 'conf', 'iou', 'max_det', 'device')}
    predictions = []
    for row in rows:
        result = model.predict(str(run / row['output_path']), verbose=False, save=False, **settings)[0]
        boxes = result.boxes
        predictions.append({'frame_id': row['frame_id'], 'processed_sha256': row['output_sha256'],
                            'boxes_xyxy': boxes.xyxy.cpu().tolist(), 'confidence': boxes.conf.cpu().tolist(),
                            'class_ids': boxes.cls.cpu().int().tolist(), 'image_shape': list(result.orig_shape),
                            'library_timings_ms': result.speed})
    result = {'model': model_record, 'ultralytics_version': importlib.metadata.version('ultralytics'),
              'source_hashes': processed['source_hashes'],
              'config': config, 'processing_config': processed['config'], 'code_commit': processed['code_commit'],
              'working_tree_dirty': processed['working_tree_dirty'], 'frames': predictions,
              'evaluation_status': 'unlabeled diagnostic inference only; AP/precision/recall not computed',
              'timing_status': 'library diagnostic timings; not a repeated end-to-end benchmark'}
    output.write_text(json.dumps(result, indent=2) + '\n')
    return result
