"""Comparison strips for the contrast update slide: original, CLAHE L+b*, decorrelation, combination.

    uv run --frozen --extra detector python workspaces/contrast/experiments/slide-update/make_strips.py

Reuses the drawing and shared-detector helpers of reports/project-update/make_comparisons.py
(pretrained YOLO11n, frozen threshold). White box = reviewed ball; green = matching detection,
red = other detection at or above the threshold.
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('mc', ROOT / 'reports/project-update/make_comparisons.py')
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
from ece253.processing import apply_method  # noqa: E402

EXP = ROOT / 'workspaces/contrast/experiments'
ARMS = [('original', ROOT / 'configs/identity.yaml'),
        ('CLAHE L+b*', EXP / 'contrast-adapt-v1/configs/clahe-Lb-clip1-tile16_16-s0p5.yaml'),
        ('decorrelation', EXP / 'contrast-robust-v6/configs/decorrelation-nocomp-noclip-s0p25.yaml'),
        ('★ CLAHE → decorr.', EXP / 'contrast-combo-v1/configs/combo-clahe-then-decorr-s0p25.yaml')]
FRAMES = [('IMG_0417_f000013', 'Scene: look-alike background', 'same frame and crop as slide 9 · all four still miss this ball', 'scene.png', 200, 1.0),
          ('IMG_0419_f000054', 'Close-up: ball the original misses', 'IMG_0419_f000054 · training', 'closeup.png', 200, 1.4)]


def main():
    labels = {f['frame_id']: f for f in json.loads(mc.LABELS.read_text())['frames']} if hasattr(mc, 'LABELS') else \
        {f['frame_id']: f for f in json.loads((ROOT / 'data/annotations/seven100-v1-review1/labels.json').read_text())['frames']}
    detector = mc.Detector()
    tmp = ROOT / 'tmp/slide-update'; tmp.mkdir(parents=True, exist_ok=True)
    for fid, title, note, name, side_min, zoom in FRAMES:
        frame = labels[fid]
        original = np.asarray(Image.open(ROOT / frame['path']).convert('RGB'))
        ref = frame['objects'][0]['bbox_xyxy']
        left, top, side = mc.crop_box(ref, original.shape, side_min=side_min)
        if zoom != 1.0:   # zoom in around the same centre
            new = int(round(side / zoom)); left, top, side = left + (side - new) // 2, top + (side - new) // 2, new
        crop = (left, top, side)
        panels = []
        for label, cfg in ARMS:
            out = apply_method(original, yaml.safe_load(cfg.read_text()))
            png = tmp / f'{fid}-{len(panels)}.png'; Image.fromarray(out).save(png)
            boxes, confs = detector(png)
            panels.append(mc.panel(out, ref, boxes, confs, crop))
            hit = any(c >= mc.THR and mc.box_iou(b, ref) >= 0.5 for b, c in zip(boxes, confs))
            print(fid, label, 'ball found' if hit else 'missed')
        mc.strip(panels, [a for a, _ in ARMS], title, note, HERE / name)


if __name__ == '__main__':
    main()
