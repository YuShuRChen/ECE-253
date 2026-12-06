"""Prepare eleven-v1 annotation candidates from the eleven session-004 clips (no model results).

Follows the seven100-v1 recipe (docs/plans/2026-12-05-expand-eleven-clips.md):
every sixth decoded frame, the fixed HLG view `hlg1000-reinhard100-srgb-v1`
(docs/annotation-hlg-policy.md, implemented in prepare_annotation_seven.convert), native
1920x1080 geometry. To help visual inspection it also lists small moving / ball-coloured
blobs per candidate (frame differences on the decoded luma plane and a yellow-green colour
mask). These are search aids only: no detector is used, and a blob is never a label.

Sources: data/manifests/eleven-v1-sources.csv. `path` is the dataset path (raw/session-004/...);
`intake_path` is where this checkout holds the same bytes (checked by SHA-256).

    uv run --frozen python scripts/prepare_annotation_eleven.py
"""
import collections
import csv
import hashlib
import json
from pathlib import Path

import av
import cv2
import numpy as np

from prepare_annotation_seven import POLICY, convert

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'data/manifests/eleven-v1-sources.csv'
OUT = ROOT / 'data/frames/eleven-candidates-v1'
STEP = 6            # every sixth decoded frame, as in seven100-v1
GAP = 2             # luma difference against frames i-2 and i+2
MOTION_THR = 30     # 10-bit luma code values (of 876)
MAX_BLOBS = 6


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def luma(frame):
    plane = frame.planes[0]
    return np.frombuffer(plane, dtype='<u2').reshape(plane.height, plane.line_size // 2)[:, :plane.width].astype(np.int16)


def aligned(reference, moving):
    """Translate `moving` onto `reference` (global camera shake), phase correlation on luma."""
    a = cv2.resize(reference.astype(np.float32), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    b = cv2.resize(moving.astype(np.float32), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    (dx, dy), _ = cv2.phaseCorrelate(a, b, cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F))
    shift = np.float32([[1, 0, -2 * dx], [0, 1, -2 * dy]])
    return cv2.warpAffine(moving.astype(np.float32), shift, moving.shape[::-1], borderMode=cv2.BORDER_REPLICATE)


def blobs(rgb, motion):
    """Small ball-coloured moving / ball-coloured / moving components, ranked; search aid only."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    colour = ((hsv[..., 0] >= 26) & (hsv[..., 0] <= 42) & (hsv[..., 1] >= 45) & (hsv[..., 2] >= 150)).astype(np.uint8)
    moving = (motion > MOTION_THR).astype(np.uint8)
    both = colour & cv2.dilate(moving, np.ones((5, 5), np.uint8))
    found = []
    for kind, mask, prior in (('ball', both, 3), ('colour', colour, 1), ('motion', moving, 0)):
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        n, _, stats, cents = cv2.connectedComponentsWithStats(mask, connectivity=8)
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if not 6 <= area <= 1500 or max(w, h) > 90 or max(w, h) / max(1, min(w, h)) > 8:
                continue
            region = (slice(y, y + h), slice(x, x + w))
            score = prior + float(colour[region].mean()) + min(float(motion[region].mean()) / 100, 1) + area / (w * h)
            found.append({'kind': kind, 'bbox_xyxy': [int(x), int(y), int(x + w), int(y + h)],
                          'centre_xy': [float(cents[i][0]), float(cents[i][1])], 'area': int(area), 'score': round(score, 3)})
    found.sort(key=lambda b: -b['score'])
    kept = []
    for b in found:
        if all(abs(b['centre_xy'][0] - k['centre_xy'][0]) > 12 or abs(b['centre_xy'][1] - k['centre_xy'][1]) > 12 for k in kept):
            kept.append(b)
        if len(kept) == MAX_BLOBS:
            break
    return kept


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(MANIFEST.open()))
    records = []
    for row in rows:
        source = ROOT / 'data' / row['intake_path']
        if sha256(source) != row['sha256']:
            raise ValueError(f'{source}: checksum mismatch')
        source_hash = row['sha256']
        lumas = collections.deque(maxlen=2 * GAP + 1)       # (index, luma)
        pending = {}                                        # candidate index -> (rgb, timestamp)
        with av.open(str(source)) as container:
            stream = container.streams.video[0]
            for index, frame in enumerate(container.decode(stream)):
                lumas.append((index, luma(frame)))
                if index % STEP == 0:
                    pending[index] = (convert(frame), float(frame.time))
                centre = index - GAP
                if centre in pending and len(lumas) == 2 * GAP + 1:
                    y = dict(lumas)
                    ref = y[centre].astype(np.float32)
                    motion = np.minimum(np.abs(ref - aligned(ref, y[centre - GAP])), np.abs(ref - aligned(ref, y[centre + GAP])))
                    rgb, ts = pending.pop(centre)
                    records.append(save(row, source_hash, centre, ts, rgb, blobs(rgb, motion)))
            for centre, (rgb, ts) in sorted(pending.items()):          # edge frames: no symmetric difference
                records.append(save(row, source_hash, centre, ts, rgb, blobs(rgb, np.zeros(rgb.shape[:2], np.int16))))
        print(row['video_id'], sum(r['video_id'] == row['video_id'] for r in records), 'candidates', flush=True)
    records.sort(key=lambda r: (r['split'] != 'train', r['video_id'], r['frame_index']))
    doc = {'version': 'eleven-candidates-v1', 'conversion_policy': POLICY, 'sampling': f'every {STEP}th decoded frame',
           'search_aids': 'frame-difference (i+-2, decoded luma) and yellow-green colour blobs; never labels; no detector',
           'manifest': str(MANIFEST.relative_to(ROOT)), 'manifest_sha256': sha256(MANIFEST),
           'script_sha256': sha256(Path(__file__)), 'frames': records}
    (OUT / 'candidates.json').write_text(json.dumps(doc, indent=1) + '\n')
    print('wrote', len(records), 'candidates')


def save(row, source_hash, index, timestamp, rgb, found):
    frame_id = f"{row['video_id']}_f{index:06d}"
    path = OUT / f'{frame_id}.png'
    cv2.imwrite(str(path), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    return {'frame_id': frame_id, 'video_id': row['video_id'], 'frame_index': index, 'timestamp_seconds': timestamp,
            'width': rgb.shape[1], 'height': rgb.shape[0], 'path': str(path.relative_to(ROOT)), 'sha256': sha256(path),
            'source_path': row['path'], 'source_sha256': source_hash, 'session_id': row['session_id'],
            'split': row['split'], 'source_domain': 'HLG-converted',
            'color_conversion': POLICY, 'search_blobs': found}


if __name__ == '__main__':
    main()
