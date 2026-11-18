"""Per-method comparison strips: original + three settings of one parameter, same crop.

Frame choice is fixed by rules on the ORIGINAL training frame and its reviewed ball box,
never by how a result looks or scores:
  MSR (glare)        most near-saturated pixels (grey >= 245) within 300 px of the ball
  Wiener, RL (blur)  most elongated reviewed ball box (long/short side)
  CLAHE (contrast)   smallest ball-vs-ring Lab colour distance
Settings vary one knob around the committed default (middle panel):
  MSR sigmas x0.5 / default / x2;  CLAHE clip 1 / 2 / 8;
  Wiener lambda 0.001 / 0.01 / 0.1;  RL PSF length 3 / 7 / 15 px.
Each full frame is processed, saved as PNG and passed to the shared YOLO11n exactly like the
pipeline (same checkpoint and settings), then cropped. Checks: the default setting must
reproduce the scored seven100-diag-v2 output byte for byte, and its detections must match
the scored predictions. Boxes: thin white = reviewed ball; green = detection matching it
(IoU >= 0.5) at the frozen threshold; red = other detections at that threshold.

    uv run --frozen --extra detector python reports/project-update/make_comparisons.py
"""
import copy
import math
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT))
from ece253.detector import validate_checkpoint  # noqa: E402
from ece253.evaluation import box_iou  # noqa: E402
from scripts.build_labbook import image_effects  # noqa: E402
from workspaces.contrast.methods import clahe  # noqa: E402
from workspaces.deblurring.methods import richardson_lucy, wiener  # noqa: E402
from workspaces.illumination.methods import msr  # noqa: E402

FIG = HERE / 'figures'
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('make_tables', HERE / 'make_tables.py'); _mt = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mt)
PRETTY = _mt.pretty
WS = {'msr': 'illumination', 'clahe': 'contrast', 'wiener': 'deblurring', 'rl': 'deblurring'}
TMP = ROOT / 'tmp/comparisons'
LABELS = ROOT / 'data/annotations/seven100-v1-review1/labels.json'
THR = json.loads((ROOT / 'results/seven100-v1-review1/scoring-record.json').read_text())['threshold']['value']
BG, INK, GRAY = (246, 241, 231), (31, 42, 68), (107, 114, 128)
FONT = '/System/Library/Fonts/Helvetica.ttc'


def cfg(path):
    return yaml.safe_load((ROOT / path).read_text())


METHODS = {
    'msr': (msr, cfg('workspaces/illumination/configs/msr.yaml'), 'runs/illumination/seven100-diag-v2-msr',
            'MSR', [('sigmas', 'σ ×0.5', [2.5, 7.5, 22.5]), ('sigmas', 'σ {5, 15, 45}', None), ('sigmas', 'σ ×2', [10, 30, 90])]),
    'clahe': (clahe, cfg('workspaces/contrast/configs/clahe.yaml'), 'runs/contrast/seven100-diag-v2-clahe',
              'CLAHE', [('clip_limit', 'clip 1', 1.0), ('clip_limit', 'clip 2', None), ('clip_limit', 'clip 8', 8.0)]),
    'wiener': (wiener, cfg('workspaces/deblurring/configs/wiener.yaml'), 'runs/deblurring/seven100-diag-v2-wiener',
               'Wiener', [('regularization', 'λ 0.001', 0.001), ('regularization', 'λ 0.01', None), ('regularization', 'λ 0.1', 0.1)]),
    'rl': (richardson_lucy, cfg('workspaces/deblurring/configs/richardson_lucy.yaml'), 'runs/deblurring/seven100-diag-v2-rl',
           'Richardson–Lucy', [('length_px', 'PSF 3 px', 3), ('length_px', 'PSF 7 px', None), ('length_px', 'PSF 15 px', 15)]),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_rgb(path):
    with Image.open(path) as im:
        return np.asarray(im.convert('RGB'))


def select_frames(labels):
    train = [f for f in labels.values() if f['split'] == 'train']
    score = {'glare': {}, 'blur': {}, 'contrast': {}}
    for f in train:
        x1, y1, x2, y2 = f['objects'][0]['bbox_xyxy']
        w, h = x2 - x1, y2 - y1
        score['blur'][f['frame_id']] = max(w, h) / max(1, min(w, h))
        img = load_rgb(ROOT / f['path'])
        gray = img.astype(np.float32).mean(axis=2)
        r = 300   # glare: share of near-saturated pixels (grey >= 245) within 300 px of the ball, ball box excluded
        px1, py1, px2, py2 = max(0, x1 - r), max(0, y1 - r), min(img.shape[1], x2 + r), min(img.shape[0], y2 + r)
        patch = gray[py1:py2, px1:px2].copy()
        mask = np.ones(patch.shape, bool); mask[y1 - py1:y2 - py1, x1 - px1:x2 - px1] = False
        score['glare'][f['frame_id']] = float((patch[mask] >= 245).mean())
        score['contrast'][f['frame_id']] = image_effects(img, img, [x1, y1, x2, y2])['roi_ring_lab_distance']
    pick = {'glare': max(score['glare'], key=score['glare'].get), 'blur': max(score['blur'], key=score['blur'].get),
            'contrast': min((k for k, v in score['contrast'].items() if v is not None), key=score['contrast'].get)}
    return pick, {k: round(score[k][v], 3) for k, v in pick.items()}


class Detector:
    def __init__(self):
        self.config = cfg('configs/detector.yaml')
        checkpoint, self.record = validate_checkpoint(ROOT, self.config)
        os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
        from ultralytics import YOLO
        self.model = YOLO(str(checkpoint))
        self.settings = {k: self.config[k] for k in ('classes', 'imgsz', 'conf', 'iou', 'max_det', 'device')}

    def __call__(self, png):
        b = self.model.predict(str(png), verbose=False, save=False, **self.settings)[0].boxes
        return b.xyxy.cpu().tolist(), b.conf.cpu().tolist()


def crop_box(ref, shape, side_min=200):
    x1, y1, x2, y2 = ref
    side = max(side_min, 4 * max(x2 - x1, y2 - y1))
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    left = int(min(max(0, cx - side / 2), shape[1] - side)); top = int(min(max(0, cy - side / 2), shape[0] - side))
    return left, top, int(side)


def panel(img, ref, boxes, confs, crop, size=380):
    left, top, side = crop
    im = Image.fromarray(img[top:top + side, left:left + side]).resize((size, size), Image.NEAREST)
    d, s = ImageDraw.Draw(im), size / side
    t = lambda b: [(b[0] - left) * s, (b[1] - top) * s, (b[2] - left) * s, (b[3] - top) * s]
    d.rectangle(t(ref), outline=(255, 255, 255), width=1)
    for b, c in zip(boxes, confs):
        if c >= THR:
            d.rectangle(t(b), outline=(34, 197, 94) if box_iou(b, ref) >= 0.5 else (220, 38, 38), width=3)
    return im


def strip(panels, labels, title, note, path, size=380, gap=14):
    font, small, head = (ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 21), ImageFont.truetype(FONT, 28))
    W = len(panels) * size + (len(panels) - 1) * gap
    canvas = Image.new('RGB', (W, size + 104), BG)
    d = ImageDraw.Draw(canvas)
    d.text((0, 2), title, fill=INK, font=head)
    d.text((W, 8), note, fill=GRAY, font=small, anchor='ra')
    for i, (p, lab) in enumerate(zip(panels, labels)):
        x = i * (size + gap)
        canvas.paste(p, (x, 44))
        uni = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'   # Helvetica has no ★ glyph
        f = ImageFont.truetype(uni if lab.startswith('★') else FONT, 26 if d.textlength(lab, font=font) <= size else 19)
        d.text((x + size / 2, 44 + size + 10), lab, fill=(150, 105, 10) if lab.startswith('★') else (INK if i else GRAY), font=f, anchor='ma')
    canvas.save(path)


def placeholder(title, path, size=380, gap=14):
    font, head = ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 28)
    W = 4 * size + 3 * gap
    canvas = Image.new('RGB', (W, size + 104), BG)
    d = ImageDraw.Draw(canvas)
    d.text((0, 2), title, fill=INK, font=head)
    d.rounded_rectangle([0, 44, W - 1, 44 + size], radius=18, outline=GRAY, width=3)
    d.text((W / 2, 44 + size / 2), 'in progress — comparison strip reserved', fill=GRAY, font=font, anchor='mm')
    canvas.save(path)


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    labels = {f['frame_id']: f for f in json.loads(LABELS.read_text())['frames']}
    pick, picked_score = select_frames(labels)
    which = {'msr': 'glare', 'clahe': 'contrast', 'wiener': 'blur', 'rl': 'blur'}
    det = Detector()
    record = {'threshold': THR, 'selection': pick, 'selection_score': picked_score, 'strips': {}}
    for key, (fn, config, run_dir, name, variants) in METHODS.items():
        fid = pick[which[key]]
        lab = labels[fid]; ref = lab['objects'][0]['bbox_xyxy']
        original = load_rgb(ROOT / lab['path'])
        crop = crop_box(ref, original.shape, side_min=640 if which[key] == 'glare' else 200)   # glare crop shows the 300-px rule window
        ob, oc = det(ROOT / lab['path'])
        panels, names, checks = [panel(original, ref, ob, oc, crop)], ['original'], {}
        choice_path = ROOT / 'workspaces' / WS[key] / 'experiments/train-sweep-v1' / f'{key}-choice.json'
        star = None
        if choice_path.exists():
            ch = json.loads(choice_path.read_text())
            if ch['params'] != config['params']:
                star = ch
        if star is not None:   # original | default | star (selected on train) | one extreme setting
            def gap(v):   # how far a variant's value is from the selected setting's value (log scale)
                a = v[2][0] if isinstance(v[2], list) else v[2]
                b = star['params'][v[0]]; b = b[0] if isinstance(b, list) else b
                return abs(math.log(a / b)) if a > 0 and b > 0 else 0.0
            extreme = max((v for v in variants if v[2] is not None and
                           {**config['params'], v[0]: v[2]} != star['params']), key=gap)
            plan = [(None, variants[1][1], None), ('*', 'selected on train', star['params']), extreme]
        else:
            plan = variants
        for param, label, value in plan:
            params = copy.deepcopy(config['params'])
            if param == '*':
                params = copy.deepcopy(value)
                label = '★ best: ' + PRETTY(config['params'], star['params'])
            elif value is not None:
                params[param] = value
            out = fn(original, params)
            png = TMP / f'{key}-{abs(hash(json.dumps(params, sort_keys=True)))}.png'
            Image.fromarray(out).save(png)
            boxes, confs = det(png)
            if value is None and param != '*':   # default must reproduce the scored run exactly
                run = json.loads((ROOT / run_dir / 'run.json').read_text())
                row = next(r for r in run['frames'] if r['frame_id'] == fid)
                scored = next(r for r in json.loads((ROOT / run_dir / 'predictions.json').read_text())['frames']
                              if r['frame_id'] == fid)
                checks = {'output_sha256_matches_run': sha(png) == row['output_sha256'],
                          'detections_match_run': (len(boxes) == len(scored['boxes_xyxy']) and
                                                   all(abs(a - b) < 1e-3 for x, y in zip(boxes, scored['boxes_xyxy']) for a, b in zip(x, y)))}
            p_img = panel(out, ref, boxes, confs, crop)
            if param == '*':
                ImageDraw.Draw(p_img).rectangle([0, 0, p_img.width - 1, p_img.height - 1], outline=(217, 160, 30), width=8)
            panels.append(p_img)
            names.append(label + (' (default)' if value is None and param != '*' else ''))
        rule = {'glare': 'most floodlight glare near the ball', 'blur': 'most elongated ball box',
                'contrast': 'smallest ball/background colour gap'}[which[key]]
        strip(panels, names, name, f'{fid} · chosen by rule: {rule}', FIG / f'compare-{key}.png')
        record['strips'][key] = {'frame': fid, 'crop_native_px': crop, 'default_checks': checks}
    placeholder('Uformer', FIG / 'compare-uformer.png')
    placeholder('Decorrelation stretch', FIG / 'compare-decorrelation.png')
    (HERE / 'data/comparisons.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
