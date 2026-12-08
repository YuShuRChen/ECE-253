"""Build a saved-prediction browser and clip-sized human-labeling packets."""
import ast
from collections import Counter, defaultdict
import csv
import html
import json
import os
from pathlib import Path

from ece253.data import sha256

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/allframes-pretrained-v1'


def canonical_review_template():
    # One maintained review UI implementation; reuse its literal template.
    builder = HERE.parent / 'illumination-review-v1/build.py'
    tree = ast.parse(builder.read_text())
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    assignment = next(n for n in main.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'template' for t in n.targets))
    return ast.literal_eval(assignment.value), builder


def main():
    record = json.loads((OUTPUT / 'record.json').read_text())
    if record['status'] != 'complete' or sha256(OUTPUT / 'predictions.json') != record['merged_predictions_sha256']:
        raise ValueError('Require complete, checksum-verified archive predictions')
    merged = json.loads((OUTPUT / 'predictions.json').read_text())
    groups = defaultdict(list)
    for row in merged['frames']:
        groups[row['video_id']].append(row)
    template, review_builder = canonical_review_template()
    original_intro = '16 original frames · 16 source clips · three visits. No restoration output is shown. Cyan shapes are AI proposals and remain unreviewed until you explicitly confirm/edit them. Two session-001 examples were used on the detector training side; all original session splits remain unchanged.'
    if original_intro not in template:
        raise ValueError('Review template header changed; update its declared adapter')
    rows, browser_rows, selections = [], [], {}
    drafts = []
    threshold = record['operating_threshold']['value']
    for video, frames in sorted(groups.items(), key=lambda pair: (pair[1][0]['session_id'], pair[0])):
        frames.sort(key=lambda r: r['frame_index'])
        folder = OUTPUT / 'labeling' / video
        folder.mkdir(parents=True, exist_ok=True)
        entries = []
        for i, row in enumerate(frames):
            frame = {k: v for k, v in row.items() if k != 'prediction'}
            pred = row['prediction']
            proposed = [{'bbox_xyxy': box, 'center_xy': [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2],
                         'visibility': 'visible', 'blur_length_px': None, 'blur_angle_degrees': None,
                         'proposal_confidence': confidence, 'proposal_class_id': 32,
                         'proposal_source': 'COCO-pretrained YOLO11n; unreviewed'} for box, confidence in zip(pred['boxes_xyxy'], pred['confidence'])]
            if proposed:
                box = max(proposed, key=lambda p: p['proposal_confidence'])['bbox_xyxy']
                cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            else:
                cx, cy = frame['width'] / 2, frame['height'] * .6
            half_w, half_h = min(350, frame['width'] / 2), min(300, frame['height'] / 2)
            left = max(0, min(int(cx - half_w), int(frame['width'] - 2 * half_w)))
            top = max(0, min(int(cy - half_h), int(frame['height'] - 2 * half_h)))
            entry = {'review_id': f'{video}-{i:06d}', 'frame': frame,
                     'proposed_role': 'unselected original frame; task labels pending',
                     'review_crop_xyxy': [left, top, int(left + 2 * half_w), int(top + 2 * half_h)],
                     'proposed_objects': proposed, 'proposed_artifact_regions': [],
                     'note': 'All shown proposals are raw detector outputs and may be wrong or incomplete. An empty list does not mean ball absence. Choose detail area to inspect any missed target.',
                     'detector_training_session': False, 'objects': None,
                     'issues': {'illumination_glare': None, 'motion_blur': None, 'background_similarity': None},
                     'annotation_status': 'unreviewed', 'eligible_for_scoring': False,
                     'image_url': os.path.relpath(ROOT / frame['path'], folder)}
            entries.append(entry)
            drafts.append({**frame, 'objects': None, 'proposed_objects': proposed, 'issues': entry['issues'],
                           'annotation_status': 'unreviewed', 'eligible_for_scoring': False})
            browser_rows.append({**frame, 'image_url': os.path.relpath(ROOT / frame['path'], OUTPUT),
                                 'boxes': pred['boxes_xyxy'], 'confidence': pred['confidence'],
                                 'label_url': f'labeling/{video}/index.html#{frame["frame_id"]}'})
        version = f'allframes-pretrained-v1-{video}'
        selection = {'version': version, 'status': 'detector proposals; human review pending',
                     'model_sha256': record['model']['sha256'], 'split_policy': 'Preserve source session/split; no new evaluation assignment', 'frames': entries}
        selection_path = folder / 'selection.json'
        if selection_path.exists() and json.loads(selection_path.read_text()) != selection:
            raise ValueError('Existing labeling selection differs; use a new packet version')
        selection_path.write_text(json.dumps(selection, separators=(',', ':')) + '\n')
        digest = sha256(selection_path)
        data = {'selection_sha256': digest, 'version': version, 'frames': entries}
        intro = f'{len(frames)} original frames · one source clip · {frames[0]["session_id"]}. No restoration output is shown. Optional cyan proposals come from COCO-pretrained YOLO11n, class 32; they are not labels. Source split remains {frames[0]["split"]}. Confirm missed balls as well as incorrect proposals.'
        page = template.replace(original_intro, intro).replace('Illumination review · 16 originals', f'Original-frame review · {video}')
        page = page.replace('Illumination examples: human review', f'{video}: original-frame labeling')
        page = page.replace('id="proposals" checked', 'id="proposals"')
        page = page.replace("a.download='illumination-review-v1-human-review.json'", f"a.download='{version}-human-review.json'")
        page = page.replace('DATA', json.dumps(data).replace('<', '\\u003c'))
        (folder / 'index.html').write_text(page)
        selections[video] = {'selection_path': str(selection_path.relative_to(ROOT)), 'selection_sha256': digest,
                             'html_sha256': sha256(folder / 'index.html'), 'frames': len(frames)}
        rows.append({'video_id': video, 'session_id': frames[0]['session_id'], 'split': frames[0]['split'],
                     'frames': len(frames), 'frames_with_predictions_at_floor': sum(bool(r['prediction']['confidence']) for r in frames),
                     'frames_without_predictions_at_floor': sum(not r['prediction']['confidence'] for r in frames),
                     'boxes_at_floor': sum(len(r['prediction']['confidence']) for r in frames),
                     'boxes_at_existing_threshold': sum(sum(c >= threshold for c in r['prediction']['confidence']) for r in frames)})
    (OUTPUT / 'annotation-drafts.json').write_text(json.dumps({'status': 'unreviewed detector proposals; no ground truth',
            'model': record['model'], 'detector': record['detector'], 'frames': drafts}, separators=(',', ':')) + '\n')
    with (HERE / 'inventory.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    table = ''.join(f'<tr><td>{r["session_id"]}</td><td>{r["video_id"]}</td><td>{r["split"]}</td><td>{r["frames"]}</td><td>{r["frames_with_predictions_at_floor"]}</td><td>{r["frames_without_predictions_at_floor"]}</td><td><a href="labeling/{r["video_id"]}/index.html">Label this clip</a></td></tr>' for r in rows)
    data = json.dumps(browser_rows, separators=(',', ':')).replace('<', '\\u003c')
    page = r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>All original frames · pretrained YOLO</title><style>body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1450px;margin:auto}p{line-height:1.6}canvas{max-width:100%;height:auto;background:#172332}select,input,button{font:inherit;margin:5px;padding:5px}.controls{display:flex;flex-wrap:wrap;align-items:center}table{border-collapse:collapse;background:white;width:100%}td,th{padding:9px;text-align:left;border-bottom:1px solid #ddd}a{color:#215ba1}#metadata{white-space:pre-line}</style><main><h1>Pretrained YOLO on all 4,352 original frames</h1><p>22 clips · four visits · no temporal or artifact filtering. COCO-pretrained YOLO11n, sports-ball class 32, image size 1280, confidence floor 0.05, NMS IoU 0.7, max 100, CPU. No fine-tuned weights and no image preprocessing. RGB archive views retain their original native geometry and fixed SDR/HLG conversion.</p><p>Every saved prediction is a model proposal. No prediction does not mean no ball. Boxes may fall on glare, leaves or other objects. Human labels and task subsets remain pending. Original session splits are retained; unassigned visits are not automatically made training or test data.</p><div class="controls"><label>Clip <select id="clip"></select></label><label>Filter <select id="filter"><option value="all">All frames</option><option value="none">No predictions at 0.05</option><option value="any">Some predictions at 0.05</option></select></label><button id="previous">Previous</button><button id="next">Next</button><label>Frame <input id="number" type="number" min="0" style="width:100px"></label><span id="position"></span></div><p><input type="range" id="slider" min="0" value="0" style="width:min(900px,90vw)"></p><div class="controls"><label><input type="checkbox" id="overlay"> Show YOLO boxes</label><label>Display confidence <input id="threshold" type="number" min="0.05" max="1" step="0.01" value="THRESHOLD"></label><a id="native" target="_blank">Native original</a><a id="label" target="_blank">Label this frame</a></div><canvas id="view"></canvas><p id="metadata"></p><p>Display filtering never changes stored predictions. The recorded pretrained operating threshold is THRESHOLD, selected earlier on identity/training frames. Labeling pages open on originals with proposals hidden by default. Draw missed targets or correct proposals, review issues, and export each clip's human-review JSON. Use selected-reference scope unless you explicitly confirm all visible balls/full-frame absence.</p><h2>Clip packets</h2><table><tr><th>Visit</th><th>Clip</th><th>Source split</th><th>Frames</th><th>Some proposals ≥ 0.05</th><th>No proposals ≥ 0.05</th><th>Review</th></tr>TABLE</table><p><a href="predictions.json">Complete predictions</a> · <a href="annotation-drafts.json">Unreviewed proposal packet</a> · <a href="verification.json">Coverage/provenance checks</a></p></main><script>
const frames=DATA,groups=new Map(),$=id=>document.getElementById(id);for(const f of frames){const key=f.session_id+' / '+f.video_id;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(f);}for(const [key,rows] of groups){const o=document.createElement('option');o.value=key;o.textContent=key+' ('+rows.length+' frames)';$('clip').append(o);}let rows=[],index=0,image=new Image();function draw(){if(!image.complete||!image.naturalWidth||!rows.length)return;const f=rows[index],c=$('view');c.width=Math.min(1280,f.width);c.height=Math.round(c.width*f.height/f.width);const g=c.getContext('2d');g.drawImage(image,0,0,c.width,c.height);if($('overlay').checked){const scale=c.width/f.width;g.lineWidth=2;g.font='14px system-ui';for(let i=0;i<f.boxes.length;i++){if(f.confidence[i]<Number($('threshold').value))continue;const b=f.boxes[i];g.strokeStyle='#34ef6b';g.fillStyle='#34ef6b';g.strokeRect(b[0]*scale,b[1]*scale,(b[2]-b[0])*scale,(b[3]-b[1])*scale);g.fillText(f.confidence[i].toFixed(3),b[0]*scale,Math.max(14,b[1]*scale-3));}}}function show(i){if(!rows.length){$('position').textContent='No frames in this filter';$('metadata').textContent='No frames match this display filter.';$('view').width=0;$('view').height=0;$('native').removeAttribute('href');$('label').removeAttribute('href');$('previous').disabled=true;$('next').disabled=true;$('slider').disabled=true;$('number').disabled=true;return;}$('slider').disabled=false;$('number').disabled=false;index=Math.max(0,Math.min(rows.length-1,Number(i)||0));const f=rows[index];$('slider').value=index;$('number').value=index;$('number').max=rows.length-1;$('position').textContent=(index+1)+' / '+rows.length;$('metadata').textContent=f.frame_id+' · source index '+f.frame_index+' · '+f.timestamp_seconds.toFixed(6)+' s\n'+f.width+' × '+f.height+' · '+f.source_domain+' · '+f.color_conversion+'\nSource split '+f.split+' · '+f.confidence.length+' saved proposals ≥ 0.05';$('native').href=f.image_url;$('label').href=f.label_url;image=new Image();image.onload=draw;image.src=f.image_url;$('previous').disabled=index===0;$('next').disabled=index===rows.length-1;}function choose(){rows=groups.get($('clip').value).filter(f=>$('filter').value==='all'||($('filter').value==='none'?f.confidence.length===0:f.confidence.length>0));$('slider').max=Math.max(0,rows.length-1);show(0);}$('clip').onchange=choose;$('filter').onchange=choose;$('slider').oninput=()=>show($('slider').value);$('number').onchange=()=>show($('number').value);$('previous').onclick=()=>show(index-1);$('next').onclick=()=>show(index+1);$('overlay').onchange=draw;$('threshold').onchange=draw;choose();
</script></html>'''
    (OUTPUT / 'index.html').write_text(page.replace('THRESHOLD', f'{threshold:.9f}').replace('TABLE', table).replace('DATA', data))
    manifest = {'status': 'complete labeling preparation; human labels pending', 'frames': len(drafts),
                'clips': len(selections), 'sessions': dict(Counter(r['session_id'] for r in browser_rows)),
                'builder_sha256': sha256(Path(__file__)), 'canonical_review_builder_sha256': sha256(review_builder),
                'merged_predictions_sha256': record['merged_predictions_sha256'], 'inventory_sha256': sha256(HERE / 'inventory.csv'),
                'drafts_sha256': sha256(OUTPUT / 'annotation-drafts.json'), 'html_sha256': sha256(OUTPUT / 'index.html'),
                'labeling_packets': selections, 'reviewed_frames_created': 0}
    (HERE / 'labeling-record.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (OUTPUT / 'labeling-record.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(OUTPUT / 'index.html')


if __name__ == '__main__':
    main()
