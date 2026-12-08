"""Prepare a fixed original-image shortlist using the maintained human-review UI."""
from collections import Counter
import html
import json
import os
from pathlib import Path
import runpy

from PIL import Image

from ece253.data import sha256

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/illumination-targets-v1'
BASELINE = ROOT / 'runs/illumination/allframes-pretrained-v1'
GROUPS = {
    'priority': 'Start here: ball near flare, haze or background light',
    'mixed': 'Then: contrast, scale and blur comparisons',
    'control': 'Controls: check ball preservation',
    'distractor': 'Last: artifact identity and ambiguity checks',
}


def immutable_json(path, value):
    content = json.dumps(value, indent=2) + '\n'
    if path.exists() and path.read_text() != content:
        raise ValueError(f'Frozen selection changed; create a new version: {path}')
    path.write_text(content)


def main():
    spec = json.loads((HERE / 'candidates.json').read_text())
    record = json.loads((BASELINE / 'record.json').read_text())
    if record['status'] != 'complete' or sha256(BASELINE / 'predictions.json') != record['merged_predictions_sha256']:
        raise ValueError('Require verified complete original-image baseline')
    merged = json.loads((BASELINE / 'predictions.json').read_text())
    if merged['detector']['classes'] != [32] or merged['model']['sha256'] != record['model']['sha256']:
        raise ValueError('Require the frozen COCO-pretrained model, class 32')
    frames = {r['frame_id']: r for r in merged['frames']}
    ids = [r['frame_id'] for r in spec['frames']]
    if len(ids) != 30 or len(set(ids)) != len(ids):
        raise ValueError('This packet requires 30 unique selected originals')
    template, canonical_builder = runpy.run_path(str(HERE.parent / 'allframes-pretrained-v1/build.py'))['canonical_review_template']()
    previous = json.loads((HERE.parent / 'illumination-review-v1/selection.json').read_text())
    previous_ids = {r['frame']['frame_id'] for r in previous['frames']}
    assets = OUTPUT / 'assets'
    assets.mkdir(parents=True, exist_ok=True)
    entries = []
    for i, item in enumerate(spec['frames'], 1):
        row = frames[item['frame_id']]
        frame = {k: v for k, v in row.items() if k != 'prediction'}
        source = ROOT / frame['path']
        if frame['split'] != 'unassigned' or frame['session_id'] not in {'session-003', 'session-004'}:
            raise ValueError('This development packet must preserve the two unassigned new visits')
        if sha256(source) != frame['sha256']:
            raise ValueError('Source image changed')
        crop = item['crop']
        left, top, right, bottom = crop
        if not 0 <= left < right <= frame['width'] or not 0 <= top < bottom <= frame['height']:
            raise ValueError('Inspection area exceeds native coordinates')
        pred = row['prediction']
        if any(c != 32 for c in pred['class_ids']):
            raise ValueError('Unexpected proposal class')
        proposals = [dict(bbox_xyxy=box, center_xy=[(box[0] + box[2]) / 2, (box[1] + box[3]) / 2],
                          visibility='visible', blur_length_px=None, blur_angle_degrees=None,
                          proposal_confidence=confidence, proposal_class_id=32,
                          proposal_source='COCO-pretrained YOLO11n; unreviewed')
                     for box, confidence in zip(pred['boxes_xyxy'], pred['confidence'])]
        neighbors = []
        for delta in [-2, -1, 0, 1, 2]:
            neighbor_id = f'{frame["video_id"]}_f{frame["frame_index"] + delta:06d}'
            neighbor = frames.get(neighbor_id)
            if neighbor is None:
                continue
            original = ROOT / neighbor['path']
            if sha256(original) != neighbor['sha256']:
                raise ValueError('Temporal source image changed')
            with Image.open(original) as image:
                if image.mode != 'RGB' or image.size != (neighbor['width'], neighbor['height']):
                    raise ValueError('Unexpected native archive format')
                preview = image.crop(crop)
                preview.thumbnail((500, 400))
                preview_path = assets / f'{i:02d}-{delta:+d}.jpg'
                preview.save(preview_path, quality=94)
            neighbors.append({'frame_id': neighbor_id, 'offset': delta, 'sha256': neighbor['sha256'],
                              'path': neighbor['path'], 'image_url': os.path.relpath(original, OUTPUT),
                              'preview_url': str(preview_path.relative_to(OUTPUT))})
        entry = {'review_id': f'T{i:02d}', 'frame': frame, 'group': item['group'],
                 'proposed_role': GROUPS[item['group']], 'review_crop_xyxy': crop,
                 'note': item['note'], 'event_group': item['event'],
                 'conservative_analysis_group': f'{frame["session_id"]}/{frame["video_id"]}',
                 'previous_shortlist_exposure': frame['frame_id'] in previous_ids,
                 'prior_preprocessing_exposure': item.get('prior_preprocessing_exposure', False),
                 'detector_training_session': False, 'proposed_objects': proposals,
                 'proposed_artifact_regions': [], 'objects': None,
                 'issues': {'illumination_glare': None, 'motion_blur': None, 'background_similarity': None},
                 'annotation_status': 'unreviewed', 'eligible_for_scoring': False,
                 'reviewer': None, 'image_url': os.path.relpath(source, OUTPUT), 'neighbors': neighbors}
        entries.append(entry)
    selection = {'version': spec['version'], 'status': spec['status'], 'selection_scope': spec['selection_scope'],
                 'selection_spec_sha256': sha256(HERE / 'candidates.json'),
                 'baseline_predictions_sha256': record['merged_predictions_sha256'], 'model': merged['model'],
                 'detector': merged['detector'], 'operating_threshold': record['operating_threshold'],
                 'split_policy': 'Keep source session/split; no new training/test assignment', 'frames': entries}
    immutable_json(HERE / 'selection.json', selection)
    immutable_json(OUTPUT / 'selection.json', selection)
    digest = sha256(HERE / 'selection.json')
    old_intro = '16 original frames · 16 source clips · three visits. No restoration output is shown. Cyan shapes are AI proposals and remain unreviewed until you explicitly confirm/edit them. Two session-001 examples were used on the detector training side; all original session splits remain unchanged.'
    intro = ('30 selected original frames · 14 clips · two new recording visits. Start with T01–T08. '
             'All issue categories are questions for human review. Nighttime does not automatically mean low light. '
             'Optional proposals use COCO-pretrained YOLO11n, class 32. No restoration output is shown. '
             'T23 and T27 are familiar previously processed diagnostics; keep them separate from new evidence. '
             'This is a development shortlist with correlated events, not a representative final test.')
    if old_intro not in template:
        raise ValueError('Canonical review introduction changed; check adapter')
    page = template.replace(old_intro, intro)
    page = page.replace('Illumination review · 16 originals', 'Illumination targets · 30 originals')
    page = page.replace('Illumination examples: human review', 'Illumination targets: label the originals')
    page = page.replace('id="proposals" checked', 'id="proposals"')
    page = page.replace('<p id="prior"></p>', '<p id="prior"></p><p><a href="index.html">Back to candidate overview</a></p><div id="temporal" class="panel"></div>')
    page = page.replace("a.download='illumination-review-v1-human-review.json'", "a.download='illumination-targets-v1-human-review.json'")
    anchor = 'image.src=f.image_url;progress();}'
    if page.count(anchor) != 1:
        raise ValueError('Canonical review rendering hook changed')
    page = page.replace(anchor, 'image.src=f.image_url;progress();renderTemporal();}')
    temporal_js = '''function renderTemporal(){const panel=$('temporal');panel.replaceChildren();const title=document.createElement('p');title.textContent='Neighboring originals — identify the moving ball, then draw only on the selected frame below. Click a thumbnail to inspect its full original.';panel.append(title);for(const n of frames[index].neighbors){const a=document.createElement('a');a.href=n.image_url;a.target='_blank';a.style.display='inline-block';a.style.margin='5px';const label=document.createElement('div');label.textContent=n.offset===0?'Selected frame':(n.offset>0?'+':'')+n.offset+' frame';a.append(label);const image=document.createElement('img');image.src=n.preview_url;image.alt=n.frame_id;image.style.width='180px';image.style.maxHeight='180px';image.style.objectFit='contain';a.append(image);panel.append(a);}}\n'''
    page = page.replace("if(typeof location!=='undefined'&&location.hash)", temporal_js + "if(typeof location!=='undefined'&&location.hash)")
    data = {'version': spec['version'], 'selection_sha256': digest, 'frames': entries}
    page = page.replace('DATA', json.dumps(data).replace('<', '\\u003c'))
    (OUTPUT / 'review.html').write_text(page)
    cards = []
    for group, title in GROUPS.items():
        cards.append(f'<h2>{html.escape(title)}</h2><div class="grid">')
        for row in entries:
            if row['group'] != group:
                continue
            center = next(n for n in row['neighbors'] if n['offset'] == 0)
            frame = row['frame']
            link = f'review.html#{frame["frame_id"]}'
            flag = '<p><b>Previously processed diagnostic.</b></p>' if row['prior_preprocessing_exposure'] else ''
            cards.append(f'<article><a href="{link}"><b>{row["review_id"]} · {frame["frame_id"]}</b><br><img src="{center["preview_url"]}" alt="Original inspection crop"></a><p>{html.escape(row["note"])}</p>{flag}<p>{frame["session_id"]} · {frame["timestamp_seconds"]:.3f} s · unassigned</p><a href="{link}">Label this original</a></article>')
        cards.append('</div>')
    overview = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Illumination labeling shortlist</title><style>body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1400px;margin:auto}p{line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:16px}article{background:white;padding:16px;border-radius:8px}img{width:100%;height:260px;object-fit:contain}a{color:#215ba1}.warning{padding:16px;background:#eee2bd}</style><main><h1>30 originals for illumination review</h1><p>Start with the first eight: real ball targets near flare/haze or background lights, with mixed blur cases included explicitly. Then label the comparisons and controls. The four final entries check artifact identity; they are not assumed ball-absent images.</p><p><a href="review.html">Start labeling T01</a> · <a href="selection.json">Fixed selection</a></p><p class="warning">All frames remain unreviewed. These are AI-selected development candidates from 14 clips and two visits; several share a rally. No pure low-light category or preprocessing benefit is established. T23/T27 have prior preprocessing exposure. Your earlier per-video reviews are separate and untouched.</p><p>Label the visible ball or complete streak, glare/haze, blur, background similarity and local illumination impairment. Use ambiguous when needed. Keep whole-frame coverage unchecked unless you actually checked every ball. Optional YOLO proposals start hidden. Export review JSON before closing; partial exports are supported by the importer. The page preserves original native coordinates and existing unassigned splits.</p>CARDS</main></html>'''
    (OUTPUT / 'index.html').write_text(overview.replace('CARDS', ''.join(cards)))
    result = {'status': 'prepared; human review pending', 'frames': len(entries),
              'clips': len({r['frame']['video_id'] for r in entries}),
              'sessions': dict(Counter(r['frame']['session_id'] for r in entries)),
              'groups': dict(Counter(r['group'] for r in entries)),
              'source_and_neighbor_hashes_verified': True,
              'selection_sha256': digest, 'builder_sha256': sha256(Path(__file__)),
              'canonical_review_builder_sha256': sha256(canonical_builder),
              'model_sha256': merged['model']['sha256'],
              'baseline_predictions_sha256': record['merged_predictions_sha256'],
              'prior_preprocessing_exposure': [r['frame']['frame_id'] for r in entries if r['prior_preprocessing_exposure']],
              'html_sha256': sha256(OUTPUT / 'index.html'), 'review_html_sha256': sha256(OUTPUT / 'review.html'),
              'neighbor_previews': {str(p.relative_to(OUTPUT)): sha256(p) for p in sorted(assets.glob('*.jpg'))},
              'human_reviews_created': 0, 'accuracy_metrics_computed': False, 'run_root': str(OUTPUT.relative_to(ROOT))}
    (HERE / 'record.json').write_text(json.dumps(result, indent=2) + '\n')
    (OUTPUT / 'record.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['status', 'frames', 'clips', 'sessions', 'groups', 'human_reviews_created']}))
    print(OUTPUT / 'index.html')


if __name__ == '__main__':
    main()
