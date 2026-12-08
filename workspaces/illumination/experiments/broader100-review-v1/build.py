"""Turn visually inspected AI decisions into an unapproved human-review packet.

The sampling manifest stays frozen. Review order may prioritize original-image
detector failures against AI drafts; it does not define ground truth or accuracy.
"""
from collections import Counter
import html
import json
import os
from pathlib import Path
import runpy

from PIL import Image, ImageDraw

from ece253.data import sha256
from ece253.evaluation import box_iou, match_frame

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/broader100-review-v1'
GROUPS = {
    'moving_miss': '1 · Likely moving-ball misses — start here',
    'other_miss': '2 · Other weak/missed draft balls — includes held balls',
    'control': '3 · Detected-ball controls',
    'uncertain': '4 · Unresolved originals — identify or exclude',
}


def immutable_json(path, doc):
    content = json.dumps(doc, indent=2) + '\n'
    if path.exists() and path.read_text() != content:
        raise ValueError(f'Frozen packet changed; create a new revision: {path}')
    path.write_text(content)


def crop_for(box, width, height):
    """A detail window around one proposed object, in native coordinates."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    half = max(65 if width < 3000 else 95, box[2] - box[0], box[3] - box[1])
    return [max(0, int(cx-half)), max(0, int(cy-half)),
            min(width, int(cx+half)), min(height, int(cy+half))]


def replace_once(page, old, new):
    if page.count(old) != 1:
        raise ValueError(f'Canonical review hook changed: {old[:80]}')
    return page.replace(old, new)


def review_page(entries, digest):
    template, canonical = runpy.run_path(str(HERE.parent / 'allframes-pretrained-v1/build.py'))['canonical_review_template']()
    old = '16 original frames · 16 source clips · three visits. No restoration output is shown. Cyan shapes are AI proposals and remain unreviewed until you explicitly confirm/edit them. Two session-001 examples were used on the detector training side; all original session splits remain unchanged.'
    intro = ('100 additional originals · 15 clips · two new recording visits. AI has inspected the originals and prefilled editable ball/streak boxes and issue suggestions. '
             'These are unreviewed drafts. Likely fine-tuned YOLO misses come first, based only on original inputs at confidence 0.25 and IoU 0.5 against the drafts. '
             'No restoration output influenced the sample or labels. Check held balls and other courts as well as moving balls. Ambiguous does not mean absent.')
    page = replace_once(template, old, intro)
    page = page.replace('Illumination review · 16 originals', '100 originals · AI draft review')
    page = page.replace('Illumination examples: human review', 'Confirm or correct the AI drafts')
    page = page.replace('id="proposals" checked', 'id="proposals"')
    page = page.replace('Show AI proposals', 'Also show frozen AI draft overlay (cyan)')
    page = page.replace('Copy proposed boxes into editable draft', 'Restore original AI draft boxes')
    page = page.replace('Reference ball is visible', 'One or more reference balls are visible')
    page = replace_once(page, '<p id="prior"></p>', '<p id="prior"></p><p><a href="index.html">Candidate overview and groups</a></p><div id="ball-details" class="controls"></div>')
    page = replace_once(page, '<div class="panel"><div class="controls"><label>Ball review', '<div id="temporal" class="panel"></div><div class="panel"><div class="controls"><label>Ball review')
    page = page.replace("a.download='illumination-review-v1-human-review.json'", "a.download='broader100-review-v1-human-review.json'")
    page = replace_once(page, "function value(){return state[frames[index].review_id]||fresh();}", """function aiDraft(f){const r=fresh();r.ball_state=f.proposed_ball_state;r.objects=clone(f.proposed_objects);r.artifact_regions=clone(f.proposed_artifact_regions);for(const n of Object.keys(r.issues))r.issues[n]=f.proposed_issues[n];r.local_illumination_impairment=f.proposed_local_illumination_impairment;r.note=f.proposal_note;return r;}
function value(){return state[frames[index].review_id]||aiDraft(frames[index]);}""")
    # Untouched drafts must survive export without inventing human approval.
    page = replace_once(page, "...clone(state[f.review_id]||fresh())", "...clone(state[f.review_id]||aiDraft(f))")
    page = replace_once(page, 'image.src=f.image_url;progress();}', 'image.src=f.image_url;progress();renderContext();}')
    js = """function renderContext(){
 const f=frames[index],buttons=$('ball-details');buttons.replaceChildren();
 for(let j=0;j<f.proposal_detail_crops.length;j++){const b=document.createElement('button');b.textContent='Inspect draft ball '+(j+1);b.onclick=()=>{viewCrop=clone(f.proposal_detail_crops[j]);paint();};buttons.append(b);}
 const panel=$('temporal');panel.replaceChildren();const p=document.createElement('p');p.textContent='Neighboring originals: use motion to check identity. Draw boxes only on the selected frame. The original image remains the labeling source. Green boxes above are editable AI drafts until you personally save a review.';panel.append(p);
 for(const n of f.neighbors){const a=document.createElement('a');a.href=n.image_url;a.target='_blank';a.style.display='inline-block';a.style.margin='5px';const label=document.createElement('div');label.textContent=n.offset===0?'Selected original':(n.offset>0?'+':'')+n.offset+' frames';a.append(label);const im=document.createElement('img');im.src=n.preview_url;im.alt=n.frame_id;im.style.width='190px';im.style.maxHeight='180px';im.style.objectFit='contain';a.append(im);panel.append(a);}
}
"""
    page = replace_once(page, "if(typeof location!=='undefined'&&location.hash)", js+"if(typeof location!=='undefined'&&location.hash)")
    # This stricter UI also makes complete-frame coverage an explicit deliberate step.
    page = page.replace('Review the ball or complete visible streak in native coordinates.', 'Review every proposed box against the original; correct loose boxes and add missed balls. Keep the complete-frame checkbox unchecked until you have inspected the entire image. Review the ball or complete visible streak in native coordinates.')
    data = {'version': 'broader100-review-v1', 'selection_sha256': digest, 'frames': entries}
    return page.replace('DATA', json.dumps(data).replace('<', '\\u003c')), canonical


def main():
    selection = json.loads((HERE / 'selection.json').read_text())
    decisions = json.loads((HERE / 'ai-decisions.json').read_text())
    aids = {r['review_id']: r for r in json.loads((OUTPUT / 'inspection-aids.json').read_text())['frames']}
    prediction_doc = json.loads((OUTPUT / 'original/predictions.json').read_text())
    preds = {r['frame_id']: r for r in prediction_doc['frames']}
    archive = {f['frame_id']: f for f in json.loads((ROOT / 'data/frames/all-frames-v1/frames.json').read_text())['frames']}
    assert set(decisions['frames']) == {r['review_id'] for r in selection['frames']}
    assert len(preds) == len(selection['frames']) == 100
    assert prediction_doc['model']['sha256'] == '270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51'
    assert prediction_doc['config']['classes'] == [0]
    assets = OUTPUT / 'assets'; assets.mkdir(exist_ok=True)
    entries = []; neighbor_hashes = {}
    for sample in selection['frames']:
        f, key = sample['frame'], sample['review_id']; decision = decisions['frames'][key]
        source = ROOT / f['path']
        assert f['session_id'] in ['session-003', 'session-004'] and f['split'] == 'unassigned'
        assert sha256(source) == f['sha256']
        candidates = {c['id']: c for c in aids[key]['candidates']}
        objects = []
        for candidate_id in decision['choices']:
            c = candidates[candidate_id]; box = c['bbox_xyxy']
            objects.append({'bbox_xyxy': box, 'center_xy': [(box[0]+box[2])/2, (box[1]+box[3])/2],
                            'visibility': 'visible', 'blur_length_px': None, 'blur_angle_degrees': None,
                            'proposal_source': 'AI visual draft on original; human confirmation pending',
                            'location_aid': candidate_id, 'location_aid_basis': c['basis']})
        for box in decision.get('boxes', []):
            objects.append({'bbox_xyxy': box, 'center_xy': [(box[0]+box[2])/2, (box[1]+box[3])/2],
                            'visibility': 'visible', 'blur_length_px': None, 'blur_angle_degrees': None,
                            'proposal_source': 'AI visual draft with manually adjusted native box; human confirmation pending'})
        state = decision.get('ball_state', 'visible')
        assert bool(objects) == (state == 'visible')
        issues = {k: decision.get(k, v) for k, v in decisions['defaults'].items() if k != 'local_illumination_impairment'}
        issues['motion_blur'] = decision['motion_blur']
        local = decision.get('local_illumination_impairment', decisions['defaults']['local_illumination_impairment'])
        for obj in objects:
            b = obj['bbox_xyxy']; assert 0 <= b[0] < b[2] <= f['width'] and 0 <= b[1] < b[3] <= f['height']
        pred = preds[f['frame_id']]
        _, matches = match_frame(pred['boxes_xyxy'], pred['confidence'], [o['bbox_xyxy'] for o in objects], min_confidence=.25)
        matched = {j for _, j, _ in matches}
        misses = [i for i in range(len(objects)) if i not in matched]
        for j, obj in enumerate(objects):
            overlaps = [(box_iou(b, obj['bbox_xyxy']), c) for b, c in zip(pred['boxes_xyxy'], pred['confidence'])]
            aligned = [c for iou, c in overlaps if iou >= .5]
            obj['draft_baseline_check'] = {'status': 'unverified AI-reference diagnostic',
                'matched_at_0_25': j in matched, 'best_aligned_confidence': max(aligned, default=None),
                'max_saved_iou': max((iou for iou, _ in overlaps), default=0),
                'miss_reason': None if j in matched else 'below_threshold' if aligned else 'no_aligned_saved_box'}
        group = 'uncertain' if state == 'ambiguous' else 'moving_miss' if misses and issues['motion_blur'] else 'other_miss' if misses else 'control'
        focus = objects[misses[0] if misses else 0]['bbox_xyxy'] if objects else [f['width']*.25,f['height']*.25,f['width']*.75,f['height']*.75]
        crop = crop_for(focus, f['width'], f['height']) if objects else [0,int(f['height']*.18),f['width'],int(f['height']*.8)]
        neighbors = []
        for delta in [-3, -1, 0, 1, 3]:
            neighbor = archive.get(f'{f["video_id"]}_f{f["frame_index"]+delta:06d}')
            if neighbor is None: continue
            native = ROOT / neighbor['path']; assert sha256(native) == neighbor['sha256']
            neighbor_hashes[neighbor['frame_id']] = neighbor['sha256']
            with Image.open(native) as im:
                assert im.mode == 'RGB' and im.size == (f['width'], f['height'])
                preview = im.crop(crop); preview.thumbnail((500, 350))
                path = assets / f'{key}-{delta:+d}.jpg'; preview.save(path, quality=94)
            neighbors.append({'frame_id': neighbor['frame_id'], 'offset': delta, 'sha256': neighbor['sha256'],
                'image_url': os.path.relpath(native, OUTPUT), 'preview_url': str(path.relative_to(OUTPUT))})
        with Image.open(source) as im:
            preview = im.copy(); draw = ImageDraw.Draw(preview)
            for obj in objects: draw.rectangle(obj['bbox_xyxy'], outline='#00dc70', width=3)
            preview.thumbnail((700, 394)); preview.save(assets / f'{key}-full.jpg', quality=94)
            preview = im.crop(crop); draw = ImageDraw.Draw(preview)
            for obj in objects:
                b = obj['bbox_xyxy']
                if b[0] >= crop[0] and b[2] <= crop[2] and b[1] >= crop[1] and b[3] <= crop[3]:
                    draw.rectangle([b[0]-crop[0],b[1]-crop[1],b[2]-crop[0],b[3]-crop[1]], outline='#00dc70', width=1)
            preview.thumbnail((500,350)); preview.save(assets / f'{key}-detail.jpg', quality=94)
        entries.append({**sample, 'group': group, 'proposed_role': GROUPS[group], 'review_crop_xyxy': crop,
            'proposal_detail_crops': [crop_for(o['bbox_xyxy'],f['width'],f['height']) for o in objects],
            'proposed_objects': objects, 'proposed_ball_state': state, 'proposed_issues': issues,
            'proposed_local_illumination_impairment': local, 'proposed_artifact_regions': [],
            'note': decision['note']+' Draft-to-baseline checks are provisional, not confirmed model errors.',
            'proposal_note': decision['note'], 'objects': None,
            'issues': {k: None for k in ['illumination_glare','motion_blur','background_similarity']},
            'local_illumination_impairment': None, 'complete_frame_checked': False,
            'annotation_status': 'unreviewed', 'reviewer': None, 'review_date': None,
            'human_attestation': False, 'eligible_for_scoring': False, 'detector_training_session': False,
            'prior_preprocessing_exposure': False, 'conservative_analysis_group': f'{f["session_id"]}/{f["video_id"]}',
            'image_url': os.path.relpath(source, OUTPUT), 'neighbors': neighbors,
            'draft_baseline_diagnostic': {'status': 'AI labels unconfirmed; no accuracy claim', 'confidence': .25,
                'iou': .5, 'proposed_balls': len(objects), 'unmatched_draft_balls': len(misses)}})
    group_order = list(GROUPS)
    entries.sort(key=lambda r: (group_order.index(r['group']), r['review_id']))
    packet = {'version': 'broader100-review-v1', 'status': 'AI drafts; zero human approvals',
        'selection_scope': 'fixed metadata-stratified 100; model-informed review order only',
        'sampling_selection_sha256': sha256(HERE/'selection.json'), 'ai_decisions_sha256': sha256(HERE/'ai-decisions.json'),
        'baseline_predictions_sha256': sha256(OUTPUT/'original/predictions.json'),
        'model': prediction_doc['model'], 'detector': prediction_doc['config'],
        'operating_threshold': .25, 'split_policy': 'Original unassigned sessions retained; no training/test assignment',
        'frames': entries}
    for path in [HERE/'review-selection.json', OUTPUT/'selection.json']: immutable_json(path, packet)
    digest = sha256(HERE/'review-selection.json')
    page, canonical = review_page(entries, digest); (OUTPUT/'review.html').write_text(page)
    cards = []
    for group, title in GROUPS.items():
        rows = [r for r in entries if r['group']==group]
        cards.append(f'<h2>{html.escape(title)} ({len(rows)})</h2><div class="grid">')
        for r in rows:
            key = r['review_id']; url = 'review.html#'+r['frame']['frame_id']; diag = r['draft_baseline_diagnostic']
            cards.append(f'<article><a href="{url}"><b>{key} · {r["frame"]["frame_id"]}</b><img src="assets/{key}-detail.jpg" alt="Unreviewed AI draft detail"><img class="full" src="assets/{key}-full.jpg" alt="Full original with AI draft boxes"></a><p>{html.escape(r["proposal_note"])}</p><p>{diag["proposed_balls"]} draft balls · {diag["unmatched_draft_balls"]} unmatched at 0.25 / IoU 0.5 (unconfirmed)</p><a href="{url}">Confirm or correct this original</a></article>')
        cards.append('</div>')
    overview = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>100 original frames to review</title><style>body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1450px;margin:auto}p{line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}article{background:white;padding:16px;border-radius:8px}img{width:100%;height:220px;object-fit:contain}.full{height:170px}a{color:#215ba1}.warning{padding:16px;background:#eee2bd}</style><main><h1>100 additional originals: AI drafts for your confirmation</h1><p>50 frames from each newer visit · all 15 new clips. The sample was frozen from source metadata before prediction or preprocessing. Review order puts likely fine-tuned YOLO failures first. A missed ball here means a provisional mismatch against an AI draft, not a verified error.</p><p><a href="review.html">Start review</a> · <a href="selection.json">Draft packet and provenance</a> · <a href="record.json">Preparation record</a></p><p class="warning">All 100 remain unreviewed. Green boxes and issue flags are editable AI suggestions. Check ball identity, full visible streak/soft edges, glare, blur and background similarity. Some held-ball/secondary-ball identities need confirmation. Ambiguous frames have no guessed boxes and are not negatives. Complete-frame coverage is unchecked. No preprocessing or accuracy evaluation was run for this batch.</p><p>Work through 10–20 at a time. Enter your name, correct/add/remove boxes, review the issue flags, and check personal attestation before saving each reviewed frame. For all-ball statistics, inspect the full image including other courts and explicitly check complete-frame coverage. Export <b>broader100-review-v1-human-review.json</b> after each sitting; partial progress can be restored and imported. Source splits and older reviews are unchanged.</p>CARDS</main></html>'''
    (OUTPUT/'index.html').write_text(overview.replace('CARDS',''.join(cards)))
    record = {'status':'prepared; human confirmation pending', 'frames':len(entries),
        'sessions':dict(Counter(r['frame']['session_id'] for r in entries)),
        'clips':len({r['frame']['video_id'] for r in entries}), 'groups':dict(Counter(r['group'] for r in entries)),
        'proposed_ball_boxes':sum(len(r['proposed_objects']) for r in entries),
        'visible_draft_frames':sum(r['proposed_ball_state']=='visible' for r in entries),
        'ambiguous_draft_frames':sum(r['proposed_ball_state']=='ambiguous' for r in entries),
        'sampling_selection_sha256':sha256(HERE/'selection.json'),'review_selection_sha256':digest,
        'ai_decisions_sha256':sha256(HERE/'ai-decisions.json'), 'builder_sha256':sha256(Path(__file__)),
        'canonical_review_builder_sha256':sha256(canonical),'preparer_sha256':sha256(HERE/'prepare.py'),
        'baseline_predictions_sha256':sha256(OUTPUT/'original/predictions.json'),
        'model_sha256':prediction_doc['model']['sha256'], 'html_sha256':sha256(OUTPUT/'index.html'),
        'review_html_sha256':sha256(OUTPUT/'review.html'), 'neighbor_source_hashes':neighbor_hashes,
        'assets_sha256':{str(p.relative_to(OUTPUT)):sha256(p) for p in sorted(assets.glob('*.jpg'))},
        'human_reviews_created':0,'accuracy_metrics_computed':False,'run_root':str(OUTPUT.relative_to(ROOT))}
    for path in [HERE/'record.json',OUTPUT/'record.json']: path.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({k:record[k] for k in ['frames','clips','sessions','groups','proposed_ball_boxes','visible_draft_frames','ambiguous_draft_frames']},indent=2))


if __name__ == '__main__': main()
