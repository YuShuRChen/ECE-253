"""Build the eleven-v1 AI annotation drafts and review pages from the eleven session-004 clips.

Plan: docs/plans/2026-12-05-expand-eleven-clips.md. Inputs:
- data/frames/eleven-candidates-v1/candidates.json (scripts/prepare_annotation_eleven.py), and
- data/manifests/eleven-v1-ai-selection.csv: one AI visual decision per candidate. It records which
  search blob is the ball (0 = none), a visual note, and an optional box action. The actions are
  `blob` (use the search-blob box), `near x,y` (seed a ball the aids missed), or `reject <reason>`.

Every candidate whose note is not accepted, or whose box check failed, is excluded with its reason.
Draft box: the CIELAB component of pixels closer to the ball colour than halfway to the local
background, grown from the chosen blob and capped at 0.6x the blob size on each side, plus a 1 px
margin. Then AI visual inspection. No detector is used anywhere. Drafts keep objects null; human
review is required before any training or scoring (AI.md).

    uv run --frozen python scripts/build_annotation_eleven.py
"""
import csv
import hashlib
import html
import json
import os
import shutil
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'eleven-v1'
CANDIDATES = ROOT / 'data/frames/eleven-candidates-v1/candidates.json'
SELECTION = ROOT / 'data/manifests/eleven-v1-ai-selection.csv'
CAPTURES = ROOT / 'data/manifests/eleven-v1-sources.csv'
FRAMES = ROOT / 'data/frames' / VERSION
ANNOTATIONS = ROOT / 'data/annotations' / VERSION
OUT = ROOT / 'output/annotations' / VERSION
MANIFEST = ROOT / 'data/manifests/annotation-eleven-v1.csv'
PER_PAGE = 20
ACCEPT = {'clear', 'blur', 'blur-large', 'clear-small', 'in-hand', 'in-hand-blur', 'probable', 'probable-in-hand',
          'probable-edge', 'probable-large-near-camera', 'probable-sky', 'blur-check', 'check'}
PARTIAL = {'in-hand', 'in-hand-blur', 'probable-in-hand'}
NOTES = {'in-hand': 'Ball held in a hand; fingers may hide part of it.',
         'in-hand-blur': 'Ball moving in or leaving a hand; fingers may hide part of it.',
         'probable-in-hand': 'Small distant ball near a hand; confirm it is the ball.',
         'probable': 'Small or soft ball footprint; confirm it is the ball.',
         'probable-sky': 'Ball against the dark sky; its colour is desaturated.',
         'blur-large': 'Large near-camera blur; check both ends of the streak.',
         'probable-large-near-camera': 'Large near-camera blur; check both ends of the streak.',
         'clear-small': 'Small distant ball; check the box is on the ball, not a court mark.',
         'blur-check': 'Streak near a bin or bench; confirm it is the moving ball, not a static object.',
         'check': 'Confirm it is the moving ball, not a static object.',
         'blur': 'Motion streak; check both soft ends.',
         'clear': '',
         'not-in-aids': 'The search aids missed this ball; it was located visually.'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def refine(img, blob_box):
    """Half-contrast CIELAB colour component around the chosen blob; returns (box, method)."""
    x0, y0, x1, y1 = blob_box
    bw, bh = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    r = max(40, 3 * max(bw, bh))
    wx0, wy0 = max(0, cx - r), max(0, cy - r)
    win = img[wy0:min(img.shape[0], cy + r), wx0:min(img.shape[1], cx + r)]
    lab = cv2.cvtColor(win, cv2.COLOR_BGR2LAB).astype(np.float32)
    hsv = cv2.cvtColor(win, cv2.COLOR_BGR2HSV)
    inside = np.zeros(win.shape[:2], bool)
    inside[y0 - wy0:y1 - wy0, x0 - wx0:x1 - wx0] = True
    strict = inside & (hsv[..., 0] >= 22) & (hsv[..., 0] <= 46) & (hsv[..., 1] >= 40) & (hsv[..., 2] >= 120)
    seed = strict if strict.sum() >= 3 else inside
    ball = np.median(lab[seed], axis=0)
    border = np.ones(win.shape[:2], bool)
    border[6:-6, 6:-6] = False
    contrast = float(np.linalg.norm(ball - np.median(lab[border], axis=0)))
    member = (np.linalg.norm(lab - ball, axis=2) < 0.5 * contrast).astype(np.uint8)
    n, comp, _, _ = cv2.connectedComponentsWithStats(member, connectivity=8)
    keep = [i for i in range(1, n) if (seed & (comp == i)).any()]
    if not keep or contrast < 15:
        return [x0, y0, x1, y1], 'blob'
    ys, xs = np.nonzero(np.isin(comp, keep))
    bx0, by0, bx1, by1 = xs.min() + wx0, ys.min() + wy0, xs.max() + wx0 + 1, ys.max() + wy0 + 1
    if (bx1 - bx0) > 3 * bw + 30 or (by1 - by0) > 3 * bh + 30:
        return [x0 - 1, y0 - 1, x1 + 1, y1 + 1], 'blob-fallback'
    k = max(6, int(0.6 * max(bw, bh)))
    capped = bx0 < x0 - k or by0 < y0 - k or bx1 > x1 + k or by1 > y1 + k
    bx0, by0, bx1, by1 = max(bx0, x0 - k), max(by0, y0 - k), min(bx1, x1 + k), min(by1, y1 + k)
    box = [min(bx0, x0) - 1, min(by0, y0) - 1, max(bx1, x1) + 1, max(by1, y1) + 1]
    return box, 'colour-capped' if capped else 'colour-component'


def seed_blob(img, x, y):
    """Strict-colour component nearest to a visually located point (for balls the aids missed)."""
    hsv = cv2.cvtColor(img[y - 30:y + 30, x - 30:x + 30], cv2.COLOR_BGR2HSV)
    mask = ((hsv[..., 0] >= 22) & (hsv[..., 0] <= 46) & (hsv[..., 1] >= 40) & (hsv[..., 2] >= 120)).astype(np.uint8)
    n, _, stats, centres = cv2.connectedComponentsWithStats(mask, connectivity=8)
    i = min(range(1, n), key=lambda i: (centres[i][0] - 30) ** 2 + (centres[i][1] - 30) ** 2 - 4 * stats[i][4])
    bx, by, bw, bh = stats[i][:4]
    return [x - 30 + bx, y - 30 + by, x - 30 + bx + bw, y - 30 + by + bh]


def review_crop(box, width, height):
    """9:8 crop around the box, at least 180x160, clipped to the frame."""
    x0, y0, x1, y1 = box
    w = max(180, int(1.6 * (x1 - x0)) + 40, int((1.6 * (y1 - y0) + 40) * 9 / 8))
    h = w * 8 // 9
    left = int(np.clip((x0 + x1) // 2 - w // 2, 0, width - w))
    top = int(np.clip((y0 + y1) // 2 - h // 2, 0, height - h))
    return [left, top, left + w, top + h]


def main():
    destination = ANNOTATIONS / 'proposals.json'
    if destination.exists():
        existing = json.loads(destination.read_text())
        if any(f.get('objects') is not None or f.get('annotation_status') != 'unreviewed' for f in existing['frames']):
            raise RuntimeError('Refusing to overwrite human-reviewed annotations; create a new version.')
    for folder in (FRAMES, ANNOTATIONS, OUT):
        folder.mkdir(parents=True, exist_ok=True)
    cand = json.loads(CANDIDATES.read_text())
    byid = {f['frame_id']: f for f in cand['frames']}
    rows = list(csv.DictReader(SELECTION.open()))
    if [r['frame_id'] for r in rows] != [f['frame_id'] for f in cand['frames']]:
        raise ValueError('Selection log must list every candidate once, in candidates.json order')
    captures = {r['video_id']: r for r in csv.DictReader(CAPTURES.open())}

    frames, excluded = [], []
    for r in rows:
        c = byid[r['frame_id']]
        idx, note, action, arg = int(r['search_blob']), r['visual_note'], r['box_action'], r['box_arg']
        if action == 'reject':
            excluded.append({'frame_id': c['frame_id'], 'split': c['split'], 'reason': 'box check: ' + arg})
            continue
        if action != 'near' and (note not in ACCEPT or idx == 0):
            excluded.append({'frame_id': c['frame_id'], 'split': c['split'], 'reason': 'selection: ' + note})
            continue
        img = cv2.imread(str(ROOT / c['path']))
        if action == 'near':
            blob = seed_blob(img, *[int(v) for v in arg.split(',')])
            box, method = refine(img, blob)
            method = 'visual-seed+' + method
        else:
            blob = c['search_blobs'][idx - 1]['bbox_xyxy']
            box, method = refine(img, blob)
            if action == 'blob':
                box, method = [blob[0] - 1, blob[1] - 1, blob[2] + 1, blob[3] + 1], 'search-blob'
        box = [max(0, int(box[0])), max(0, int(box[1])), min(c['width'], int(box[2])), min(c['height'], int(box[3]))]
        partial = note in PARTIAL
        frames.append({'frame': c, 'box': box, 'method': method, 'note': note, 'partial': partial})
    frames.sort(key=lambda e: (e['frame']['split'] != 'train', e['frame']['video_id'], e['frame']['frame_index']))

    records = []
    for order, e in enumerate(frames, 1):
        c, box = e['frame'], e['box']
        target = FRAMES / Path(c['path']).name
        shutil.copyfile(ROOT / c['path'], target)
        status = 'partial' if e['partial'] else 'visible'
        records.append({
            'frame_id': c['frame_id'], 'video_id': c['video_id'], 'frame_index': c['frame_index'],
            'timestamp_seconds': c['timestamp_seconds'], 'width': c['width'], 'height': c['height'],
            'path': str(target.relative_to(ROOT)), 'sha256': digest(target), 'source_path': c['source_path'],
            'source_sha256': c['source_sha256'], 'session_id': c['session_id'],
            'split': c['split'], 'source_split': 'session-004', 'order': order,
            'annotation_status': 'unreviewed', 'annotator': None, 'second_review': None, 'objects': None,
            'human_review_required': True, 'exclude_from_scoring': True,
            'issues': {'motion_blur': None, 'illumination_glare': None, 'background_similarity': None},
            'proposed_by': ('Claude (AI) source-pixel visual inspection with source-colour and frame-difference '
                            'candidate assistance; no YOLO or other detector; not human ground truth'),
            'annotation_revision': f'{VERSION}-ai-draft', 'reference_eligibility': 'pending_human_review',
            'proposed_objects': [{
                'class_name': 'pickleball', 'bbox_xyxy': box,
                'bbox_interpretation': ('Approximate discernible visible footprint, including blur; soft boundaries '
                                        'require human confirmation.'),
                'center_xy': [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2],
                'center_method': 'midpoint of visible footprint box; not physical ball position',
                'visible_streak_axis_endpoints_xy': None, 'blur_angle_degrees': None,
                'visible_streak_axis_extent_px': None, 'blur_length_px': None,
                'visibility': status, 'boundary_uncertain': True, 'axis_annotation_status': 'not_annotated'}],
            'review_note': ' '.join(filter(None, ['AI visual draft from source pixels.', NOTES.get(e['note'], ''),
                                                  'Check the box covers the complete visible ball or streak.'])),
            'proposal_initialization': f'{e["method"]}_followed_by_AI_visual_inspection',
            'proposed_target_status': status, 'review_crop_xyxy': review_crop(box, c['width'], c['height']),
            'source_domain': c['source_domain'], 'color_conversion': c['color_conversion'],
            'eligible_for_training': False,
            'eligibility_reason': 'Human annotation review pending; split assignment alone does not approve these labels.'})
    train = [f for f in records if f['split'] == 'train']
    validation = [f for f in records if f['split'] == 'validation']

    doc = {'schema_version': 1, 'revision': f'{VERSION}-ai-draft',
           'purpose': (f'{len(records)} visible-ball annotation drafts from eleven session-004 clips received on 2026-12-05: '
                       f'{len(train)} training (IMG_7807-7814), {len(validation)} validation (IMG_3783/3785/3787). '
                       'Added to seven100-v1, which is unchanged.'),
           'dataset_revision': None, 'source_batch': 'raw/session-004',
           'provenance': {'conversion_policy': cand['conversion_policy'],
                          'conversion_policy_document': 'docs/annotation-hlg-policy.md',
                          'conversion_script_sha256': digest(ROOT / 'scripts/prepare_annotation_seven.py'),
                          'candidate_script_sha256': cand['script_sha256'], 'candidates_sha256': digest(CANDIDATES),
                          'selection_log': str(SELECTION.relative_to(ROOT)), 'selection_log_sha256': digest(SELECTION),
                          'builder_sha256': digest(Path(__file__)),
                          'sampling': cand['sampling'], 'search_aids': cand['search_aids'],
                          'session_assignment': ('User decisions 2026-12-05: IMG_7807-7814 training, IMG_3783/3785/3787 '
                                                 'validation; all eleven were recorded on the same visit, so all are '
                                                 'session-004 (HF manifests/sessions.json convention: one session per '
                                                 'recording visit).')},
           'label_policy': ('AI visual proposals only; all objects null and scoring/training eligibility blocked '
                            'until human review. No detector outputs select frames or define boxes.'),
           'split_policy': 'User-assigned by clip; no clip crosses partitions. Both partitions are in session-004.',
           'limitation': ('Validation clips come from the same recording visit (session-004) as the training clips '
                          '(different camera position and players), so they are not session-independent. '
                          'Not a final test set.'),
           'coordinates': 'Native stored raster, upper-left origin, exclusive right/bottom bbox. Converted HLG 1920x1080.',
           'frames': records}
    save(destination, doc)
    proposals_digest = digest(destination)
    for name, part in (('train.json', train), ('validation.json', validation)):
        save(ANNOTATIONS / name, {**doc, 'frames': part})
    save(ANNOTATIONS / 'excluded.json', {'revision': f'{VERSION}-ai-draft', 'excluded': excluded})
    keys = ('order', 'frame_id', 'video_id', 'frame_index', 'timestamp_seconds', 'width', 'height', 'path', 'sha256',
            'source_path', 'source_sha256', 'session_id', 'split', 'source_domain', 'color_conversion')
    save(FRAMES / 'frames.json', {'recipe': {'version': VERSION, 'selection': doc['purpose'],
                                             'provenance': {**doc['provenance'], 'annotation_proposals_sha256': proposals_digest}},
                                  'frames': [{k: f[k] for k in keys} for f in records]})
    with MANIFEST.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=[*keys, 'annotation_status'], lineterminator='\n')
        writer.writeheader()
        writer.writerows({k: f[k] for k in [*keys, 'annotation_status']} for f in records)

    write_review(records, excluded)
    report = validate(records, excluded, train, validation, captures, destination, proposals_digest)
    print(json.dumps(report, indent=2))


def write_review(records, excluded):
    for old in OUT.glob('*'):
        old.unlink()
    for f in records:
        n, crop = f['order'], f['review_crop_xyxy']
        im = Image.open(ROOT / f['path']).convert('RGB')
        scale = 360 / (crop[2] - crop[0])
        raw = im.crop(crop).resize((360, 320), Image.Resampling.NEAREST)
        boxed = raw.copy()
        b = f['proposed_objects'][0]['bbox_xyxy']
        ImageDraw.Draw(boxed).rectangle(tuple((v - crop[i % 2]) * scale for i, v in enumerate(b)), outline='cyan', width=2)
        context = im.resize((480, 270), Image.Resampling.LANCZOS)
        ImageDraw.Draw(context).rectangle(tuple(v * 480 / f['width'] for v in crop), outline='cyan', width=1)
        raw.save(OUT / f'{n:03}-raw.png')
        boxed.save(OUT / f'{n:03}-box.png')
        context.save(OUT / f'{n:03}-context.jpg', quality=94)
    style = ('body{font:16px system-ui;max-width:1260px;margin:32px auto;padding:0 20px;background:#10151c;color:#e8edf3}'
             'a{color:#79d4ff}article{border-top:1px solid #526170;padding:18px 0}.views{display:flex;gap:8px;flex-wrap:wrap}'
             '.views img{max-width:32%;height:auto}nav a{margin-right:14px}code{overflow-wrap:anywhere}'
             '.warning{background:#493c1e;padding:14px}td,th{padding:2px 10px;text-align:left}')

    def page(title, body):
        return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                f'<title>{title}</title><style>{style}</style><body>{body}</body></html>')
    pages = [records[i:i + PER_PAGE] for i in range(0, len(records), PER_PAGE)]
    nav = '<nav><a href="index.html">Overview</a>' + ''.join(
        f'<a href="page-{p:02}.html">{chunk[0]["order"]}–{chunk[-1]["order"]} '
        f'({"/".join(sorted({f["split"] for f in chunk}))})</a>' for p, chunk in enumerate(pages, 1)) + '</nav>'
    for p, chunk in enumerate(pages, 1):
        body = (f'<h1>{chunk[0]["order"]}–{chunk[-1]["order"]}</h1>{nav}<p class="warning">AI visual annotation drafts. '
                'Human review pending. Split assignment does not make these labels approved ground truth.</p>'
                '<p>Left: source context; middle: raw source crop; right: proposed complete visible-extent box (cyan).</p>')
        for f in chunk:
            n = f['order']
            body += (f'<article id="frame-{n:03}"><h2>{n:03} {f["frame_id"]} · {f["split"]} · {f["proposed_target_status"]}</h2>'
                     f'<p>{f["width"]}×{f["height"]} · {f["source_domain"]} · {f["session_id"]} · '
                     f'{html.escape(f["proposal_initialization"])}</p><div class="views">'
                     f'<img src="{n:03}-context.jpg" alt="Source context"><img src="{n:03}-raw.png" alt="Raw source crop">'
                     f'<img src="{n:03}-box.png" alt="Proposed box"></div><p>{html.escape(f["review_note"])}</p>'
                     f'<p><a href="{os.path.relpath(ROOT / f["path"], OUT)}">Native source PNG</a> · '
                     f'<code>{html.escape(json.dumps(f["proposed_objects"][0]["bbox_xyxy"]))}</code></p></article>')
        (OUT / f'page-{p:02}.html').write_text(page(f'{VERSION} {p}', body + nav))
    counts = Counter((f['video_id'], f['split']) for f in records)
    reasons = Counter(e['reason'].split(':')[0] + ': ' + e['reason'].split(': ', 1)[1].split(';')[0] for e in excluded)
    body = (f'<h1>{VERSION}: {sum(f["split"] == "train" for f in records)} train / '
            f'{sum(f["split"] == "validation" for f in records)} validation drafts</h1>{nav}'
            f'<p class="warning">{len(records)} AI visual annotation drafts; human review is required before any '
            'training or scoring. No detector was used to select frames or draw boxes.</p>'
            '<p>Training: IMG_7807–7814. Validation: IMG_3783, IMG_3785, IMG_3787. All eleven clips were recorded on '
            'one visit (session-004, two camera positions), so validation is not session-independent from training. '
            'seven100-v1 is unchanged.</p><table><tr><th>Video</th><th>Split</th><th>Frames</th></tr>'
            + ''.join(f'<tr><td>{v}</td><td>{s}</td><td>{n}</td></tr>' for (v, s), n in sorted(counts.items()))
            + '</table><h2>Excluded candidates</h2><table><tr><th>Reason</th><th>Frames</th></tr>'
            + ''.join(f'<tr><td>{html.escape(k)}</td><td>{n}</td></tr>' for k, n in reasons.most_common())
            + f'</table><p><a href="{os.path.relpath(ANNOTATIONS / "excluded.json", OUT)}">excluded.json</a> · '
            f'<a href="{os.path.relpath(SELECTION, OUT)}">AI selection log</a> · '
            f'<a href="{os.path.relpath(ANNOTATIONS / "proposals.json", OUT)}">proposals.json</a> · '
            '<a href="validation.json">Package validation checks</a></p>')
    (OUT / 'index.html').write_text(page(f'{VERSION} annotation review', body))


def validate(records, excluded, train, validation, captures, destination, proposals_digest):
    assert len(records) + len(excluded) == len(json.loads(CANDIDATES.read_text())['frames'])
    assert len({f['sha256'] for f in records}) == len(records)
    assert {f['video_id'] for f in train}.isdisjoint(f['video_id'] for f in validation)
    shared = {f['session_id'] for f in train} & {f['session_id'] for f in validation}
    assert {f['session_id'] for f in records} == {'session-004'}
    for f in records:
        assert digest(ROOT / f['path']) == f['sha256']
        with Image.open(ROOT / f['path']) as im:
            assert im.size == (f['width'], f['height'])
        assert f['objects'] is None and f['annotation_status'] == 'unreviewed' and not f['eligible_for_training']
        left, top, right, bottom = f['proposed_objects'][0]['bbox_xyxy']
        assert 0 <= left < right <= f['width'] and 0 <= top < bottom <= f['height']
        source = captures[f['video_id']]
        assert (f['source_path'], f['source_sha256'], f['split']) == (source['path'], source['sha256'], source['split'])
    for video, row in captures.items():
        assert digest(ROOT / 'data' / row['intake_path']) == row['sha256'], video

    class Links(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for key, value in attrs:
                if key in ('href', 'src') and value and not value.startswith(('#', 'http', 'data:')):
                    assert (OUT / value.split('#')[0]).resolve().exists(), value
    report = {'frames': len(records), 'train': len(train), 'validation': len(validation), 'excluded': len(excluded),
              'counts_by_video': dict(Counter(f['video_id'] for f in records)),
              'visibility_counts': dict(Counter(f['proposed_target_status'] for f in records)),
              'box_methods': dict(Counter(f['proposal_initialization'] for f in records)),
              'human_reviewed_frames': 0, 'no_video_overlap': True,
              'session_ids_shared_across_splits': sorted(shared), 'unique_native_frame_hashes': len(records),
              'source_video_hashes_verified': len(captures),
              'annotation_reference_unchanged': digest(destination) == proposals_digest,
              'all_html_links_resolve': False}
    save(OUT / 'validation.json', report)
    for file in OUT.glob('*.html'):
        Links().feed(file.read_text())
    report['all_html_links_resolve'] = True
    save(OUT / 'validation.json', report)
    return report


if __name__ == '__main__':
    main()
