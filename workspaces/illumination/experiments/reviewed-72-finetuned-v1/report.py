"""Verify saved inference, score all approved references, and expose paired cases."""
from collections import Counter
import csv
import html
import json
from pathlib import Path
import runpy
import shutil

from PIL import Image,ImageDraw,ImageFont
from analysis.best_settings import load,write_csv
from ece253.data import sha256
from ece253.evaluation import box_iou,match_frame

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
evaluate=runpy.run_path(str(HERE/'evaluate.py'))['evaluate']


def maximum_matches(boxes,conf,refs):
    """Independent bipartite augmenting-path check, used only for verification."""
    edges=[[i for i,(box,c) in enumerate(zip(boxes,conf)) if c>=.25 and box_iou(box,ref)>=.5] for ref in refs]
    owners={}
    def assign(j,seen):
        for i in edges[j]:
            if i in seen:continue
            seen.add(i)
            if i not in owners or assign(owners[i],seen):owners[i]=j;return True
        return False
    return sum(assign(j,set()) for j in range(len(refs)))


def main():
    record_path=HERE/'record.json';r=json.loads(record_path.read_text())
    assert r['status'] in ['inference_complete','complete'] and len(r['runs'])==6
    output=ROOT/r['run_root']
    report_source=output/'report-source';report_source.mkdir(exist_ok=True)
    for name in ['report.py','evaluate.py','PRECISION_ADDENDUM.md','coverage-clarification.json']:
        shutil.copy2(HERE/name,report_source/name)
    assert sha256(ROOT/r['labels_path'])==r['labels_sha256']
    assert sha256(HERE/'PLAN.md')==r['plan_sha256'] and sha256(HERE/'run.py')==r['runner_sha256']
    labels={x['frame_id']:x for x in json.loads((ROOT/r['labels_path']).read_text())['frames'] if x['annotation_status']=='human_reviewed'}
    ids=[f['frame_id'] for f in r['frames']];frames={f['frame_id']:f for f in r['frames']}
    assert set(labels)==set(ids) and len(ids)==72 and sum(len(x['objects']) for x in labels.values())==78
    old=json.loads((ROOT/'runs/illumination/broader100-review-v1/original/predictions.json').read_text())
    assert old['model']['sha256']==r['model']['sha256'] and old['config']==r['detector']
    old_predictions={x['frame_id']:x for x in old['frames']}
    predictions={};runs={};invariant=None;details=[];summary=[];groups=[];max_checks=[];base={}
    for arm,meta in r['runs'].items():
        folder=ROOT/meta['path'];assert sha256(folder/'run.json')==meta['run_json_sha256'] and sha256(folder/'predictions.json')==meta['predictions_sha256']
        pred,inv=load(folder.relative_to(ROOT),set(ids),invariant);invariant=invariant or inv
        run=json.loads((folder/'run.json').read_text());det=json.loads((folder/'predictions.json').read_text())
        assert run['source_hashes']==r['source_hashes'] and run['config']==r['method_configs'][arm]
        assert det['config']==r['detector'] and det['model']['sha256']==r['model']['sha256']
        runs[arm]={x['frame_id']:x for x in run['frames']};predictions[arm]=pred
        for fid in ids:
            f=frames[fid];row=runs[arm][fid]
            assert sha256(ROOT/f['path'])==f['sha256']==labels[fid]['sha256']==row['input_sha256']
            assert pred[fid]['image_shape']==[f['height'],f['width']] and all(c==0 for c in pred[fid]['class_ids'])
            with Image.open(folder/row['output_path']) as im:assert im.mode=='RGB' and im.size==(f['width'],f['height'])
            if arm=='original':
                assert all(pred[fid][key]==old_predictions[fid][key] for key in ['boxes_xyxy','confidence','class_ids','image_shape'])
            refs=[o['bbox_xyxy'] for o in labels[fid]['objects']]
            greedy=len(match_frame(pred[fid]['boxes_xyxy'],pred[fid]['confidence'],refs,min_confidence=.25)[1])
            exact=maximum_matches(pred[fid]['boxes_xyxy'],pred[fid]['confidence'],refs)
            assert greedy<=exact
            max_checks.append({'arm':arm,'frame_id':fid,'greedy':greedy,'maximum':exact})
        values,detail=evaluate(labels,pred,ids)
        current={x['reference_key']:x for x in detail}
        if arm=='original':base=current
        gained=sum(x['matched'] and not base[k]['matched'] for k,x in current.items())
        lost=sum(not x['matched'] and base[k]['matched'] for k,x in current.items())
        assert values['matched']==sum(x['matched'] for x in current.values())
        assert values['matched']-sum(x['matched'] for x in base.values())==gained-lost
        summary.append({'arm':arm,**values,'gained_vs_original':gained,'lost_vs_original':lost,'net_matches_vs_original':gained-lost})
        for x in detail:
            x.update(arm=arm,review_id=labels[x['frame_id']]['review_id'],session_id=frames[x['frame_id']]['session_id'],video_id=frames[x['frame_id']]['video_id'],original_matched=base[x['reference_key']]['matched'])
            details.append(x)
        for field in ['session_id','video_id']:
            for value in sorted({f[field] for f in r['frames']}):
                keys=[k for k in ids if frames[k][field]==value]
                metrics,dd=evaluate(labels,pred,keys)
                groups.append({'group_by':field,'group':value,'arm':arm,**metrics,'gained_vs_original':sum(x['matched'] and not base[x['reference_key']]['matched'] for x in dd),'lost_vs_original':sum(not x['matched'] and base[x['reference_key']]['matched'] for x in dd)})
    write_csv(HERE/'summary.csv',summary);write_csv(HERE/'per-reference.csv',details);write_csv(HERE/'groups.csv',groups);write_csv(HERE/'matching-check.csv',max_checks)
    # A fixed ranking after the aggregate is reported, for inspection only.
    # Retain gains, losses, unchanged controls and every remaining frame in HTML.
    preferred=['uformer_large_adapted','msr_adapted','uformer_large','msr']
    order=[]
    for direction in ['gain','loss','unchanged']:
        for arm in preferred:
            for fid in ids:
                rows=[x for x in details if x['arm']==arm and x['frame_id']==fid]
                event=any(x['matched'] and not x['original_matched'] for x in rows) if direction=='gain' else any(not x['matched'] and x['original_matched'] for x in rows) if direction=='loss' else all(x['matched']==x['original_matched'] for x in rows)
                if event and fid not in order:order.append(fid)
    order+= [k for k in ids if k not in order]
    assets=output/'inspection';assets.mkdir(exist_ok=True)
    font=ImageFont.load_default(size=15);sections=[];example_records=[]
    # Crops show every approved object, with overlays from actual saved predictions.
    for fid in order:
        f=frames[fid];lab=labels[fid];key=lab['review_id'];cards=[]
        for j,obj in enumerate(lab['objects']):
            ref=obj['bbox_xyxy'];pad=max(60,round(max(ref[2]-ref[0],ref[3]-ref[1])*.6))
            crop=[max(0,int(ref[0])-pad),max(0,int(ref[1])-pad),min(f['width'],int(ref[2])+pad+1),min(f['height'],int(ref[3])+pad+1)]
            for arm in r['runs']:
                folder=ROOT/r['runs'][arm]['path'];p=predictions[arm][fid]
                with Image.open(folder/runs[arm][fid]['output_path']) as im:im=im.convert('RGB').crop(crop)
                draw=ImageDraw.Draw(im)
                local=lambda b:[b[0]-crop[0],b[1]-crop[1],b[2]-crop[0],b[3]-crop[1]]
                draw.rectangle(local(ref),outline='#00d5ef',width=2)
                _,mm=match_frame(p['boxes_xyxy'],p['confidence'],[o['bbox_xyxy'] for o in lab['objects']],min_confidence=.25)
                matches={i for i,_,_ in mm}
                for i,(b,c) in enumerate(zip(p['boxes_xyxy'],p['confidence'])):
                    if c<.25 or b[2]<crop[0] or b[0]>crop[2] or b[3]<crop[1] or b[1]>crop[3]:continue
                    color='#31ed6b' if i in matches else '#ed5e56';draw.rectangle(local(b),outline=color,width=2)
                name=f'{key}-{j}-{arm}.png';im.save(assets/name)
                detail=next(x for x in details if x['arm']==arm and x['frame_id']==fid and x['reference_index']==j)
                caption=f'{arm}: '+('matched' if detail['matched'] else 'missed')
                cards.append(f'<figure><figcaption>{html.escape(caption)}</figcaption><a href="{arm}/{runs[arm][fid]["output_path"]}"><img src="inspection/{name}" alt="Native reference crop with actual saved detections"></a></figure>')
                example_records.append({'review_id':key,'frame_id':fid,'reference_index':j,'arm':arm,'crop_xyxy':crop,'crop_path':'inspection/'+name,'matched':detail['matched'],'original_matched':detail['original_matched'],'source_output_sha256':runs[arm][fid]['output_sha256'],'crop_sha256':sha256(assets/name)})
        sections.append(f'<section id="{key}"><h2>{key}: {fid}</h2><p>{f["session_id"]}; {len(lab["objects"])} approved reference(s). Other balls may be unannotated.</p><div class="grid">'+''.join(cards)+'</div></section>')
    (output/'inspection.json').write_text(json.dumps(example_records,indent=2)+'\n')
    table=''.join('<tr>'+''.join(f'<td>{html.escape(str(v[k]))}</td>' for k in ['arm','matched','balls','reference_recall','precision_against_known_references_lower_bound','gained_vs_original','lost_vs_original','S_ref','unmatched_predictions_not_verified_false_positives'])+'</tr>' for v in summary)
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>72 confirmed originals: fixed illumination comparison</title><style>body{font:16px system-ui;margin:25px;background:#f6f1e7;color:#1f2a44}p{line-height:1.5}table{border-collapse:collapse;background:white}td,th{padding:9px;border:1px solid #ddd}.grid{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:8px}figure{margin:0;background:white;padding:8px}img{max-width:100%}section{margin-top:35px}</style><h1>72 confirmed images, 78 selected ball references</h1><p>All 15 clips in sessions 003/004. All approved boxes retained; 28 unresolved originals excluded, not negatives. Fine-tuned YOLO11n, input 1280, confidence 0.25, IoU 0.5; fixed existing preprocessing. No retuning. Selected correlated development frames; labels accepted from AI drafts, sometimes detector proposals. Artifact flags and complete-frame coverage are unconfirmed.</p><table><tr><th>Input</th><th>Matched</th><th>References</th><th>Reference recall</th><th>Gained</th><th>Lost</th><th>S_ref</th><th>Unmatched predictions (not verified FP)</th></tr>TABLE</table><p>S_ref averages confidence × IoU over the 78 approved boxes after one-to-one matching at the saved confidence floor 0.05. Subthreshold boxes can contribute; unaligned references score zero. This reference-weighted extension differs from averaging one reference per image. Cyan is a human reference, green is a matched prediction, red is unmatched or duplicate. Crops are for inspection only; all processing/detection used full frames. Click a crop to see the full saved processed image.</p>SECTIONS</html>'''
    page=page.replace('<th>Reference recall</th>','<th>Reference recall</th><th>Precision lower bound</th>')
    page=page.replace('<p>S_ref averages','<p>Precision lower bound = matched approved boxes / all retained predictions. Unmatched predictions may include other real balls. This does not establish a verified false-positive count.</p><p>S_ref averages')
    earlier=HERE.parent/'reviewed-seven-finetuned-v1'
    prior_verify=json.loads((earlier/'verification.json').read_text())
    assert sha256(earlier/'summary.csv')==prior_verify['summary_sha256']
    prior_labels=json.loads((ROOT/'data/annotations/illumination-targets-v1/review-1.json').read_text())['frames']
    assert len(prior_labels)==7 and all(x['label_scope']=='all_visible_balls' for x in prior_labels)
    seven=[]
    for row in csv.DictReader(open(earlier/'summary.csv')):
        if row['arm'] not in r['runs']:continue
        matches=int(row['matched']);kept=int(row['kept'])
        seven.append({'arm':row['arm'],'matched':matches,'balls':7,'kept_predictions':kept,'false_positive_boxes':kept-matches,'recall':round(matches/7,4),'precision':round(matches/kept,4) if kept else None})
    write_csv(HERE/'earlier-seven-precision.csv',seven)
    seven_table=''.join('<tr>'+''.join(f'<td>{html.escape(str(v[k]))}</td>' for k in ['arm','matched','balls','precision','false_positive_boxes'])+'</tr>' for v in seven)
    page=page.replace('SECTIONS','<h2>Separate earlier cohort: 7 fully reviewed positive images</h2><p>Human full-frame all-visible-ball coverage supports a stricter precision and false-positive count here. These are earlier selected development examples and are not pooled with the 72-image lower bound.</p><table><tr><th>Input</th><th>Matched</th><th>Balls</th><th>Precision</th><th>False-positive boxes</th></tr>'+seven_table+'</table>SECTIONS')
    (output/'index.html').write_text(page.replace('TABLE',table).replace('SECTIONS',''.join(sections)))
    verification={'status':'passed','frames':72,'references':78,'arms':6,'outputs':432,'source_label_input_output_geometry_model_config_hashes_verified':True,'original_predictions_identical_to_saved_100_batch':True,'canonical_one_to_one_matching':True,'greedy_maximum_count_disagreements':sum(x['greedy']!=x['maximum'] for x in max_checks),'all_reference_gains_losses_accounted':True,'labels_and_splits_unchanged':True,'plan_sha256':r['plan_sha256'],'reporter_sha256':sha256(Path(__file__)),'evaluator_sha256':sha256(HERE/'evaluate.py'),'precision_addendum_sha256':sha256(HERE/'PRECISION_ADDENDUM.md'),'coverage_clarification_sha256':sha256(HERE/'coverage-clarification.json'),'earlier_seven_summary_sha256':sha256(earlier/'summary.csv'),'earlier_seven_precision_sha256':sha256(HERE/'earlier-seven-precision.csv'),'summary_sha256':sha256(HERE/'summary.csv'),'details_sha256':sha256(HERE/'per-reference.csv'),'groups_sha256':sha256(HERE/'groups.csv'),'inspection_sha256':sha256(output/'inspection.json'),'html_sha256':sha256(output/'index.html')}
    for path in [HERE/'verification.json',output/'verification.json']:path.write_text(json.dumps(verification,indent=2)+'\n')
    r.update(status='complete',summary_sha256=verification['summary_sha256'],reporter_sha256=verification['reporter_sha256'],evaluator_sha256=verification['evaluator_sha256'])
    for path in [record_path,output/'record.json']:path.write_text(json.dumps(r,indent=2)+'\n')
    for row in summary:print(json.dumps(row),flush=True)
    print('REPORT COMPLETE',output/'index.html',flush=True)


if __name__=='__main__':main()
