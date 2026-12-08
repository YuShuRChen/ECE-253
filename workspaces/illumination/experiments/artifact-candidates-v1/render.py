"""Render the proposed shortlist using saved inputs and predictions only."""
import html
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw

from ece253.data import sha256
from ece253.pipeline import capture_source_hashes

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/artifact-candidates-v1'


def main():
    shortlist = json.loads((HERE / 'shortlist.json').read_text())
    selection = json.loads((OUTPUT / 'selection.json').read_text())
    followup = json.loads((OUTPUT / 'followup.json').read_text())
    archive_path = ROOT / selection['archive']
    assert sha256(archive_path) == selection['archive_sha256']
    archive = {r['frame_id']: r for r in json.loads(archive_path.read_text())['frames']}
    assert selection['status'] == followup['status'] == 'complete'
    assert sha256(HERE / 'PLAN.md') == selection['plan_sha256']
    assert sha256(HERE / 'scan.py') == selection['runner_sha256']
    assert sha256(HERE / 'additions.json') == followup['additions_sha256']
    assert sha256(HERE / 'followup.py') == followup['runner_sha256']
    assert sha256(OUTPUT / 'selection.json') == followup['baseline_selection_sha256']
    assert sha256(ROOT / selection['model']['path']) == selection['model']['sha256']
    frames = {r['frame_id']: r for r in selection['frames'] + followup['frames']}
    assert len(frames) == len(selection['frames']) + len(followup['frames'])
    predictions, images = {}, {}
    current_sources = capture_source_hashes(ROOT)
    for meta in list(selection['runs'].values()) + [followup['run']]:
        folder = ROOT / meta['path']
        assert sha256(folder / 'run.json') == meta['run_json_sha256']
        assert sha256(folder / 'predictions.json') == meta['predictions_sha256']
        run = json.loads((folder / 'run.json').read_text())
        det = json.loads((folder / 'predictions.json').read_text())
        assert run['source_hashes'] == det['source_hashes'] == current_sources
        assert det['config'] == selection['detector']
        assert det['model']['sha256'] == selection['model']['sha256']
        pred_by_id = {r['frame_id']: r for r in det['frames']}
        assert set(pred_by_id) == {r['frame_id'] for r in run['frames']}
        for row in run['frames']:
            fid = row['frame_id']
            assert fid not in predictions
            source = frames[fid]
            assert source['split'] == 'unassigned' and source['session_id'] in {'session-003', 'session-004'}
            assert sha256(ROOT / source['path']) == row['input_sha256'] == source['sha256']
            image = folder / row['output_path']
            assert sha256(image) == row['output_sha256'] == pred_by_id[fid]['processed_sha256']
            assert pred_by_id[fid]['image_shape'] == [source['height'], source['width']]
            predictions[fid], images[fid] = pred_by_id[fid], image
    assert set(predictions) == set(frames)
    assets = OUTPUT / 'shortlist'
    assets.mkdir(exist_ok=True)
    cards, details = [], []
    for item in shortlist['candidates']:
        fid, key = item['frame_id'], item['candidate_id']
        frame, pred = frames[fid], predictions[fid]
        roi, crop = item['inspection_roi_xyxy'], item['context_crop_xyxy']
        assert 0 <= crop[0] < crop[2] <= frame['width'] and 0 <= crop[1] < crop[3] <= frame['height']
        with Image.open(images[fid]) as source:
            native = source.convert('RGB')
        native.crop(crop).save(assets / f'{key}-raw.png')
        overlay = native.copy()
        draw = ImageDraw.Draw(overlay)
        if roi:
            draw.rectangle(roi, outline='#00c5ed', width=3)
        region_predictions = []
        for index, (box, confidence) in enumerate(zip(pred['boxes_xyxy'], pred['confidence'])):
            color = '#37ec63' if confidence >= 0.25 else '#ff9f1c'
            draw.rectangle(box, outline=color, width=2)
            draw.text((box[0], max(0, box[1] - 13)), f'{confidence:.3f}', fill=color)
            if roi and roi[0] <= (box[0] + box[2]) / 2 <= roi[2] and roi[1] <= (box[1] + box[3]) / 2 <= roi[3]:
                region_predictions.append({'prediction_index': index, 'box_xyxy': box, 'confidence': confidence})
        overlay.crop(crop).save(assets / f'{key}-overlay.png')
        overlay.save(assets / f'{key}-full.jpg', quality=94)
        supports = []
        strip = Image.new('RGB', (1080, 320), '#f3f1ec')
        strip_draw = ImageDraw.Draw(strip)
        for index, support_id in enumerate(item['support_frame_ids']):
            row = archive[support_id]
            assert row['video_id'] == frame['video_id'] and row['session_id'] == frame['session_id']
            source = ROOT / row['path']
            assert sha256(source) == row['sha256']
            with Image.open(source) as im:
                context = im.convert('RGB').crop(crop)
            context.thumbnail((350, 285))
            strip.paste(context, (index * 360, 30))
            strip_draw.text((index * 360 + 4, 7), f'{support_id} {row["timestamp_seconds"]:.3f}s', fill='#18253a')
            supports.append({'frame_id': support_id, 'path': row['path'], 'sha256': row['sha256']})
        strip.save(assets / f'{key}-neighbors.jpg', quality=95)
        best = max((r['confidence'] for r in region_predictions), default=None)
        message = f'Highest box-center confidence inside proposed region: {best:.3f}' if best is not None else 'No saved prediction has its center inside the proposed region.'
        native_link = os.path.relpath(images[fid], OUTPUT)
        cards.append(f'''<article data-role="{item['role']}" data-tasks="{html.escape(' '.join(item['proposed_tasks']))}">
<h3>{key} · {fid}</h3><p class="meta">{item['role']} · {frame['session_id']} · {frame['timestamp_seconds']:.3f} s · {frame['width']} × {frame['height']}<br>{html.escape(', '.join(item['proposed_tasks']))}</p>
<a href="shortlist/{key}-raw.png" target="_blank"><img class="context" src="shortlist/{key}-raw.png" data-raw="shortlist/{key}-raw.png" data-overlay="shortlist/{key}-overlay.png" alt="Native-coordinate inspection crop, unreviewed"></a>
<p>{html.escape(item['selection_reason'])}</p><p class="confidence">{message}</p>
<p><a href="{native_link}" target="_blank">Native full frame</a> · <a href="shortlist/{key}-full.jpg" target="_blank">Full prediction overlay</a></p>
<details><summary>Neighboring frames and uncertainty</summary><a href="shortlist/{key}-neighbors.jpg" target="_blank"><img src="shortlist/{key}-neighbors.jpg" alt="Temporal context only; no inferred labels"></a><p>{html.escape(item['uncertainty'])}</p><p>Event group: {html.escape(item['event_group'])}. Human review pending. Broad inspection region, not a ground-truth box.</p></details></article>''')
        details.append({**item, 'source_frame': frame, 'prediction_file': str((images[fid].parent / 'predictions.json').relative_to(ROOT)),
                        'predictions_in_proposed_region': region_predictions, 'support_frames': supports})
    (OUTPUT / 'candidates.json').write_text(json.dumps({'status': shortlist['status'], 'policy': shortlist['policy'], 'candidates': details}, indent=2) + '\n')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Proposed artifact targets</title><style>
body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1550px;margin:auto}p{line-height:1.55}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:18px}article{background:white;border-radius:8px;padding:18px}img{max-width:100%;height:auto}.context{display:block;max-height:430px;margin:auto}.meta{color:#586375;font-size:14px}h3{font-size:18px}a{color:#215ba1}.confidence{font-size:14px;background:#edf1f4;padding:10px}.controls{display:flex;gap:20px;flex-wrap:wrap;margin:24px 0}select{font:inherit;padding:6px}details{line-height:1.6}article[hidden]{display:none}
</style><main><h1>Proposed targets for glare, blur and low contrast</h1>
<p><b>8 candidate frames · 4 controls · 4 rejected examples.</b> 289 original-image baseline predictions from 15 new clips: 280 spaced survey frames plus nine recorded neighbors. The complete 4,352-frame archive is unchanged. Fine-tuned YOLO11n: single class 0, image size 1280, confidence floor 0.05, operating threshold 0.25. Both new sessions remain unassigned.</p>
<p>These are AI-proposed development examples. No human-reviewed ball boxes or artifact labels have been created, no accuracy has been calculated, and no preprocessing outcomes were used to select them. Glare cases include possible artifact distractions; low-contrast cases are provisional and overlap blur/small-scale effects. Related frames share event groups and do not count as independent events.</p>
<p>Green boxes: saved YOLO confidence ≥ 0.25. Orange: 0.05–0.25. Cyan: proposed inspection region, never ground truth or a model input. Confidence inside a region is a spatial diagnostic, not a verified ball match. Crops retain native coordinates; CSS may scale them for display. Click for the saved crop, or open a full frame. No crops or proposed regions were supplied to YOLO.</p>
<div class="controls"><label>Show <select id="role"><option value="all">All roles</option><option value="candidate">Candidates</option><option value="control">Controls</option><option value="rejected">Rejected</option></select></label><label>Task <select id="task"><option value="all">All tasks</option><option value="glare">Glare / haze</option><option value="motion_blur">Motion blur</option><option value="contrast">Low local contrast</option></select></label><label><input id="overlays" type="checkbox"> Show recorded boxes</label></div><div class="grid">CARDS</div>
<p><a href="survey.html">Full original-image baseline survey</a> · <a href="candidates.json">Candidate details and provenance</a>. The next step is human confirmation of ball extent and issue identity, then paired full-frame processing with the detector fixed. Keep failed cases and easy controls; reserve separate whole-session data for final evaluation.</p></main><script>
const role=document.querySelector('#role'),task=document.querySelector('#task');function filter(){for(const card of document.querySelectorAll('article'))card.hidden=(role.value!=='all'&&card.dataset.role!==role.value)||(task.value!=='all'&&!card.dataset.tasks.includes(task.value));}role.onchange=filter;task.onchange=filter;document.querySelector('#overlays').onchange=e=>{for(const img of document.querySelectorAll('.context'))img.src=e.target.checked?img.dataset.overlay:img.dataset.raw;};
</script></html>'''
    (OUTPUT / 'index.html').write_text(page.replace('CARDS', ''.join(cards)))
    preview = Image.new('RGB', (1500, 500), '#f3f1ec')
    preview_draw = ImageDraw.Draw(preview)
    for index, (key, title) in enumerate([('G1', 'Glare distraction · YOLO 0.452'), ('B1', 'Ball motion blur · no box in region'), ('C1', 'Provisional contrast target · no box')]):
        im = Image.open(assets / f'{key}-overlay.png').convert('RGB')
        im.thumbnail((480, 440))
        preview.paste(im, (index * 500 + 10, 45))
        preview_draw.text((index * 500 + 10, 12), title, fill='#18253a')
    preview.save(OUTPUT / 'preview.jpg', quality=95)
    verification = {'all_baseline_frames_verified': len(frames), 'baseline_clips': len(selection['runs']),
                    'model_sha256': selection['model']['sha256'], 'paired_code_model_settings_checked': True,
                    'source_and_prediction_image_hashes_checked': True, 'native_shapes_checked': True,
                    'split_assignments_unchanged': True, 'human_review_status': 'pending', 'accuracy_metrics_computed': False,
                    'selection_sha256': sha256(OUTPUT / 'selection.json'), 'followup_sha256': sha256(OUTPUT / 'followup.json'),
                    'shortlist_sha256': sha256(HERE / 'shortlist.json'), 'renderer_sha256': sha256(Path(__file__)),
                    'candidates_output_sha256': sha256(OUTPUT / 'candidates.json'),
                    'roles': {role: sum(i['role'] == role for i in shortlist['candidates']) for role in ['candidate', 'control', 'rejected']}}
    (HERE / 'inspection-record.json').write_text(json.dumps(verification, indent=2) + '\n')
    print(json.dumps(verification, indent=2))
    print(OUTPUT / 'index.html')


if __name__ == '__main__':
    main()
