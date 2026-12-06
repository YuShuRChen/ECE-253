"""Design A: fine-tune one shared YOLO11n on the 90 ORIGINAL training frames (see PLAN.md).

    uv run --frozen --extra detector python workspaces/contrast/experiments/finetune-a-v1/train.py

Uses labels seven100-v1-review1 (human reviewed) for training frames only. Validation
frames and labels are never read here; Ultralytics' internal val set is the training
set itself, and the final weights are last.pt (no checkpoint selection).
"""
import json
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / 'src'))
from ece253.data import sha256  # noqa: E402

LABELS = ROOT / 'data/annotations/seven100-v1-review1/labels.json'
DATA = ROOT / 'tmp/finetune-a-v1/dataset'
OUT = ROOT / 'models/checkpoints/finetune-a-v1'
SETTINGS = dict(epochs=60, imgsz=1280, batch=4, device='mps', seed=0, deterministic=True,
                single_cls=True, workers=2, patience=0, plots=False, val=False)


def build_dataset():
    frames = [f for f in json.loads(LABELS.read_text())['frames'] if f['split'] == 'train']
    if len(frames) != 90 or any(f['annotation_revision'] != 'seven100-v1-review1' for f in frames):
        raise ValueError('Expected the 90 reviewed training frames')
    if DATA.exists():
        shutil.rmtree(DATA)
    (DATA / 'images/train').mkdir(parents=True); (DATA / 'labels/train').mkdir(parents=True)
    for f in frames:
        source = ROOT / f['path']
        if sha256(source) != f['sha256']:
            raise ValueError(f'Frame checksum mismatch: {source}')
        os.symlink(source, DATA / 'images/train' / source.name)
        lines = []
        for obj in f['objects']:
            x0, y0, x1, y1 = obj['bbox_xyxy']
            w, h = f['width'], f['height']
            lines.append(f'0 {(x0 + x1) / 2 / w:.6f} {(y0 + y1) / 2 / h:.6f} {(x1 - x0) / w:.6f} {(y1 - y0) / h:.6f}')
        (DATA / 'labels/train' / f'{source.stem}.txt').write_text('\n'.join(lines) + '\n')
    yaml_path = DATA / 'data.yaml'
    yaml_path.write_text(f'path: {DATA}\ntrain: images/train\nval: images/train\nnames:\n  0: sports ball\n')
    return yaml_path


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    from ultralytics import YOLO
    data = build_dataset()
    model = YOLO(str(ROOT / 'models/pretrained/yolo11n.pt'))
    model.train(data=str(data), project=str(ROOT / 'tmp/finetune-a-v1'), name='train', exist_ok=True, **SETTINGS)
    last = ROOT / 'tmp/finetune-a-v1/train/weights/last.pt'
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / 'yolo11n-ball-original.pt'
    shutil.copy2(last, final)
    record = {'name': 'YOLO11n fine-tuned on original training frames (design A)',
              'path': str(final.relative_to(ROOT)), 'sha256': sha256(final), 'bytes': final.stat().st_size,
              'base': 'models/pretrained/yolo11n.pt', 'labels': 'seven100-v1-review1 training frames (90)',
              'settings': SETTINGS, 'selection': 'last epoch; no validation-based checkpoint selection'}
    (HERE / 'checkpoint.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
