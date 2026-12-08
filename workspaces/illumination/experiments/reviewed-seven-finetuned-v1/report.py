"""Compare saved detectors on identical images and render model-specific evidence."""
import html
import json
from pathlib import Path
import runpy

from PIL import Image, ImageDraw, ImageFont

from analysis.best_settings import load, metrics, write_csv
from ece253.data import sha256
from ece253.evaluation import box_iou, match_frame
from ece253.pipeline import capture_source_hashes

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
TITLES = runpy.run_path(str(HERE.parent / 'reviewed-seven-pretrained-v1/report.py'))['TITLES']


def main():
    r = json.loads((HERE / 'record.json').read_text())
    assert r['status'] == 'complete' and capture_source_hashes(ROOT) == r['source_hashes']
    assert sha256(HERE / 'PLAN.md') == r['plan_sha256'] and sha256(HERE / 'run.py') == r['runner_sha256']
    prior_path = ROOT / r['reused_processing_record']['path']
    assert sha256(prior_path) == r['reused_processing_record']['sha256']
    prior = json.loads(prior_path.read_text())
    output = ROOT / r['run_root']; old_output = ROOT / prior['run_root']
    assert sha256(ROOT / r['labels_path']) == r['labels_sha256'] == prior['labels_sha256']
    labels = {x['frame_id']: x for x in json.loads((ROOT / r['labels_path']).read_text())['frames']}
    ids = [x['frame_id'] for x in r['frames']]
    frames = {x['frame_id']: x for x in r['frames']}
    selection = {x['frame']['frame_id']: x for x in json.loads((HERE.parent / 'illumination-targets-v1/selection.json').read_text())['frames']}
    summary, per_frame, comparison, predictions, runs = [], [], [], {}, {}
    invariant = base_hits = base_scores = None
    for arm, meta in r['runs'].items():
        folder = ROOT / meta['path']; previous = ROOT / prior['runs'][arm]['path']
        assert sha256(folder / 'run.json') == meta['run_json_sha256']
        assert sha256(folder / 'predictions.json') == meta['predictions_sha256']
        run = json.loads((folder / 'run.json').read_text()); det = json.loads((folder / 'predictions.json').read_text())
        assert det['config'] == r['detector'] and det['model']['sha256'] == r['model']['sha256']
        assert run['config'] == r['method_configs'][arm] and run['source_hashes'] == r['source_hashes']
        preds, inv = load(folder.relative_to(ROOT), set(ids), invariant); invariant = invariant or inv
        predictions[arm] = preds; runs[arm] = {x['frame_id']: x for x in run['frames']}
        assert set(runs[arm]) == set(ids)
        for fid, row in runs[arm].items():
            image = folder / row['output_path']; old_image = previous / row['output_path']
            assert row['input_sha256'] == frames[fid]['sha256'] == sha256(ROOT / frames[fid]['path'])
            assert sha256(image) == row['output_sha256'] == sha256(old_image)
            assert image.stat().st_ino == old_image.stat().st_ino
            assert preds[fid]['image_shape'] == [frames[fid]['height'], frames[fid]['width']]
            assert all(c == 0 for c in preds[fid]['class_ids'])
            with Image.open(image) as im: assert im.mode == 'RGB' and im.size == (frames[fid]['width'], frames[fid]['height'])
        values, scores, hits = metrics(labels, preds, ids, .25)
        if base_hits is None: base_hits, base_scores = hits, scores
        values['precision'] = values.pop('precision_lb')
        recount = sum(any(c >= .25 and box_iou(b, labels[fid]['objects'][0]['bbox_xyxy']) >= .5
                          for b, c in zip(preds[fid]['boxes_xyxy'], preds[fid]['confidence'])) for fid in ids)
        assert recount == values['matched']
        summary.append({'arm': arm, **values, 'unmatched_predictions': values['kept'] - values['matched'],
                        'gained_vs_original': sum(a > b for a, b in zip(hits, base_hits)),
                        'lost_vs_original': sum(a < b for a, b in zip(hits, base_hits)),
                        'delta_S': round(sum(a-b for a,b in zip(scores,base_scores))/7,4)})
        assert sha256(previous / 'predictions.json') == prior['runs'][arm]['predictions_sha256']
        old_preds = {x['frame_id']: x for x in json.loads((previous / 'predictions.json').read_text())['frames']}
        old_values, _, _ = metrics(labels, old_preds, ids, prior['threshold']['value'])
        old_common, _, _ = metrics(labels, old_preds, ids, .25)
        old_floor, _, _ = metrics(labels, old_preds, ids, .05)
        new_floor, _, _ = metrics(labels, preds, ids, .05)
        comparison.append({'arm': arm, 'pretrained_threshold': prior['threshold']['value'], 'finetuned_threshold': .25,
                           'pretrained_matches_at_recorded_threshold': old_values['matched'], 'finetuned_matches_at_recorded_threshold': values['matched'],
                           'pretrained_matches_at_025': old_common['matched'], 'finetuned_matches_at_025': values['matched'],
                           'pretrained_matches_at_005': old_floor['matched'], 'finetuned_matches_at_005': new_floor['matched'],
                           'pretrained_ap50': old_values['ap50'], 'finetuned_ap50': values['ap50']})
        for fid, hit, base_hit in zip(ids, hits, base_hits):
            ref = labels[fid]['objects'][0]['bbox_xyxy']; p = preds[fid]
            ranked = [(box_iou(b, ref), c) for b, c in zip(p['boxes_xyxy'], p['confidence'])]
            iou, confidence = max(ranked, default=(0., 0.))
            per_frame.append({'review_id': labels[fid]['review_id'], 'frame_id': fid, 'arm': arm,
                              'matched_at_threshold': hit, 'original_matched': base_hit,
                              'best_overlap_iou': iou, 'best_overlap_confidence': confidence if iou > 0 else None,
                              'kept_at_threshold': sum(c >= .25 for c in p['confidence'])})
    write_csv(HERE / 'summary.csv', summary); write_csv(HERE / 'per-frame.csv', per_frame)
    write_csv(HERE / 'model-comparison.csv', comparison)
    details = {(x['arm'], x['frame_id']): x for x in per_frame}
    assets = output / 'inspection'; assets.mkdir(exist_ok=True)
    sections = []; font = ImageFont.load_default(size=20); small = ImageFont.load_default(size=16)
    for fid in ids:
        label = labels[fid]; key = label['review_id']; ref = label['objects'][0]['bbox_xyxy']; frame = frames[fid]
        crop = [max(0,int(ref[0])-80), max(0,int(ref[1])-80), min(frame['width'],int(ref[2])+81), min(frame['height'],int(ref[3])+81)]
        context = selection[fid]['review_crop_xyxy']; cards = []
        for arm in r['runs']:
            p = predictions[arm][fid]; d = details[arm,fid]
            with Image.open(output / arm / runs[arm][fid]['output_path']) as raw:
                overlay = raw.convert('RGB'); draw = ImageDraw.Draw(overlay); draw.rectangle(ref,outline='#00d5ef',width=2)
                _, mm = match_frame(p['boxes_xyxy'],p['confidence'],[ref],min_confidence=.25); matched = {i for i,_,_ in mm}
                for i,(box,c) in enumerate(zip(p['boxes_xyxy'],p['confidence'])):
                    if c < .25: continue
                    color = '#31ed6b' if i in matched else '#ed5e56'; draw.rectangle(box,outline=color,width=2);draw.text((box[0],max(0,box[1]-18)),f'{c:.3f}',fill=color,font=small)
                overlay.save(assets/f'{key}-{arm}-overlay.jpg',quality=94)
                overlay.crop(crop).save(assets/f'{key}-{arm}-ball-overlay.png')
            c = d['best_overlap_confidence']; text = 'No overlapping saved box' if c is None else f'Confidence {c:.3f} · IoU {d["best_overlap_iou"]:.3f}'
            status = 'matched' if d['matched_at_threshold'] else 'not matched'
            cards.append(f'<figure><figcaption><b>{TITLES[arm]}</b> · {status}<br>{text}<br>Full-frame boxes ≥ 0.25: {d["kept_at_threshold"]}</figcaption><a href="inspection/{key}-{arm}-overlay.jpg"><img src="inspection/{key}-{arm}-ball-overlay.png" alt="Reviewed reference and fine-tuned detections"></a></figure>')
        links = []
        for family, arms in {'msr':['original','msr','msr_adapted'],'uformer-native':['original','uformer','uformer_adapted'],'uformer-large':['original','resize_only','uformer_large','uformer_large_adapted']}.items():
            for view,area in [('ball',crop),('context',context)]:
                sheet=Image.new('RGB',(500*len(arms),530),'#f3f1ec');draw=ImageDraw.Draw(sheet)
                for i,arm in enumerate(arms):
                    with Image.open(output/arm/runs[arm][fid]['output_path']) as raw: im=raw.convert('RGB').crop(area)
                    scale=min(490/im.width,420/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.NEAREST if scale>1 else Image.Resampling.LANCZOS);sheet.paste(im,(500*i+5,100));d=details[arm,fid]
                    draw.text((500*i+8,6),TITLES[arm],fill='#18253a',font=font);draw.text((500*i+8,34),'Matched' if d['matched_at_threshold'] else 'Not matched',fill='#18253a',font=small)
                    c=d['best_overlap_confidence'];text='No overlapping saved box' if c is None else f'Confidence {c:.3f} | IoU {d["best_overlap_iou"]:.3f}';draw.text((500*i+8,59),text,fill='#18253a',font=small)
                name=f'{key}-{family}-{view}.jpg';sheet.save(output/name,quality=96);links.append(f'<a href="{name}">{family} {view}</a>')
        sections.append(f'<section id="{key}"><h2>{key} · {fid}</h2><p>'+ ' · '.join(links) +'</p><div class="grid">'+''.join(cards)+'</div></section>')
    rows=''.join('<tr>'+''.join(f'<td>{html.escape(str(x))}</td>' for x in [TITLES[v['arm']],f'{v["matched"]}/7',v['ap50'],v['unmatched_predictions'],f'+{v["gained_vs_original"]}/−{v["lost_vs_original"]}'])+'</tr>' for v in summary)
    models=''.join('<tr>'+''.join(f'<td>{html.escape(str(x))}</td>' for x in [TITLES[v['arm']],v['pretrained_matches_at_recorded_threshold'],v['finetuned_matches_at_recorded_threshold'],v['pretrained_matches_at_025'],v['pretrained_ap50'],v['finetuned_ap50']])+'</tr>' for v in comparison)
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fine-tuned YOLO: same seven reviewed frames</title><style>body{font:16px system-ui;margin:24px;background:#f3f1ec;color:#18253a}main{max-width:1800px;margin:auto}p{line-height:1.6}.grid{display:grid;grid-template-columns:repeat(4,minmax(230px,1fr));gap:12px;overflow:auto}figure{background:white;margin:0;padding:12px;border-radius:7px}figcaption{line-height:1.5;margin-bottom:10px}img{max-width:100%}table{width:100%;border-collapse:collapse;background:white}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}a{color:#22599e}</style><main><h1>Fine-tuned YOLO on the same seven reviewed frames</h1><p>All 56 processed PNGs are byte-identical to the pretrained experiment. Only the detector changes: verified finetune-a-v1 checkpoint, class 0, image size 1280, saved confidence floor 0.05, NMS IoU 0.7, CPU. Fine-tuned operating threshold = 0.25; IoU match ≥ 0.5. No training, threshold selection or processing rerun.</p><h2>Preprocessing with fine-tuned YOLO</h2><table><tr><th>Input</th><th>Matched / 7</th><th>AP50</th><th>Unmatched predictions</th><th>Gained/lost vs original</th></tr>ROWS</table><h2>Detector comparison on identical pixels</h2><table><tr><th>Input</th><th>Pretrained matches at 0.0582</th><th>Fine-tuned matches at 0.25</th><th>Pretrained matches at 0.25</th><th>Pretrained AP50</th><th>Fine-tuned AP50</th></tr>MODELS</table><p>Both AP50 values use predictions saved at confidence ≥ 0.05. The operating-threshold columns use different recorded thresholds, made explicit above. The additional pretrained-at-0.25 column permits a common numeric threshold comparison; confidence is not calibrated across checkpoints. Full counts at 0.05 are in the saved model-comparison CSV.</p><p>Selected development examples: seven references, five clips, two unassigned visits, one reviewer, correlated pairs, no reviewed negative images. Only T06 has human-confirmed local illumination impairment. T04 was accepted from a pretrained proposal. These results do not establish overall model superiority or independent generalization. No human label, session split or preprocessing setting changed.</p><p>Cyan = reviewed reference, green = matched fine-tuned prediction, red = unmatched at 0.25. Click a crop for the complete overlay. Raw comparison strips show the same processed pixels with new detector-specific captions. All frames and failed methods are retained.</p>SECTIONS<p><a href="record.json">Provenance</a> · <a href="verification.json">Verification</a> · <a href="human-reviewed-labels.json">Human labels</a></p></main></html>'''
    (output/'index.html').write_text(page.replace('ROWS',rows).replace('MODELS',models).replace('SECTIONS',''.join(sections)))
    verification={'status':'passed','frames':7,'arms':8,'all_56_lossless_inputs_identical_to_pretrained':True,'same_input_inodes_and_hashes':True,'model_config_class_geometry_source_hashes_verified':True,'independent_match_recount':{v['arm']:v['matched'] for v in summary},'labels_sha256':r['labels_sha256'],'summary_sha256':sha256(HERE/'summary.csv'),'per_frame_sha256':sha256(HERE/'per-frame.csv'),'model_comparison_sha256':sha256(HERE/'model-comparison.csv'),'reporter_sha256':sha256(Path(__file__)),'html_sha256':sha256(output/'index.html')}
    (HERE/'verification.json').write_text(json.dumps(verification,indent=2)+'\n');(output/'verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    for v in summary:print(json.dumps(v))
    print(output/'index.html')


if __name__ == '__main__':
    main()
