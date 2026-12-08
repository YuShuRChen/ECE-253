"""Compare the large-image method on all currently reviewed non-training frames."""
from collections import Counter
import csv
import html
import json
import os
from pathlib import Path
import shutil

import yaml
from PIL import Image

from analysis.best_settings import load, metrics, write_csv
from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.evaluation import box_iou
from ece253.pipeline import capture_source_hashes, process_frames, read_frame_manifest

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/illumination/reviewed-seventeen-finetuned-v1'


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
    if OUTPUT.exists(): raise FileExistsError('Preserve earlier outputs; use a new version')
    old_path = ROOT / 'data/annotations/seven100-v1-review1/labels.json'
    review = json.loads((ROOT / 'data/manifests/seven100-v1-review1.json').read_text())
    assert sha256(old_path) == review['labels_sha256']
    old = {x['frame_id']: x for x in json.loads(old_path.read_text())['frames']}
    _, all_frames = read_frame_manifest(ROOT, ROOT / 'data/frames/seven100-v1/frames.json')
    frames = [f for f in all_frames if f['split'] == 'validation']
    assert len(frames) == 10
    labels = {f['frame_id']: old[f['frame_id']] for f in frames}
    group = {f['frame_id']: 'earlier-validation-10' for f in frames}
    for f in frames:
        lab = labels[f['frame_id']]
        assert lab['annotation_status'] == 'human_reviewed' and not lab['exclude_from_scoring']
        assert lab['split'] == 'validation' and lab['sha256'] == f['sha256'] and len(lab['objects']) == 1
    previous_path = HERE.parent / 'reviewed-seven-finetuned-v1/record.json'
    previous = json.loads(previous_path.read_text())
    new_path = ROOT / previous['labels_path']; assert sha256(new_path) == previous['labels_sha256']
    new = {f['frame_id']: f for f in json.loads(new_path.read_text())['frames']}
    for f in previous['frames']:
        lab = new[f['frame_id']]
        assert lab['annotation_status'] == 'human_reviewed' and lab['human_attestation']
        assert lab['source_split'] == f['split'] == 'unassigned' and len(lab['objects']) == 1
        assert sha256(ROOT / f['path']) == lab['sha256'] == f['sha256']
        frames.append({**f, 'path': str(ROOT / f['path'])}); labels[f['frame_id']] = lab
        group[f['frame_id']] = 'new-reviewed-7'
    ids = [f['frame_id'] for f in frames]
    assert len(ids) == len(set(ids)) == 17
    assert not set(ids) & {k for k, lab in old.items() if lab['split'] == 'train'}
    configs = {arm: previous['method_configs'][arm] for arm in ['original', 'uformer_large', 'uformer_large_adapted', 'resize_only']}
    detector = previous['detector']; _, model = validate_checkpoint(ROOT, detector)
    assert model['sha256'] == previous['model']['sha256'] and detector['classes'] == [0]
    sources = capture_source_hashes(ROOT)
    assert sources == previous['source_hashes']
    record = {'status':'in_progress', 'run_root':str(OUTPUT.relative_to(ROOT)), 'frames':frames,
              'groups':group, 'sessions':dict(Counter(f['session_id'] for f in frames)),
              'clips':len({f['video_id'] for f in frames}), 'source_hashes':sources,
              'labels_sources':{str(old_path.relative_to(ROOT)):sha256(old_path),str(new_path.relative_to(ROOT)):sha256(new_path)},
              'method_configs':configs,'model':model,'detector':detector,'threshold':.25,
              'plan_sha256':sha256(HERE/'PLAN.md'),'runner_sha256':sha256(Path(__file__)),
              'excluded_detector_training_frames':90,'source_splits_preserved':True,'runs':{}}
    OUTPUT.mkdir(parents=True)
    for p in [HERE/'PLAN.md',Path(__file__)]:shutil.copy2(p,OUTPUT/p.name)
    (OUTPUT/'reviewed-reference-labels.json').write_text(json.dumps({'source_hashes':record['labels_sources'],'frames':list(labels.values())},indent=2)+'\n')
    record['pooled_labels_sha256']=sha256(OUTPUT/'reviewed-reference-labels.json')
    (OUTPUT/'record.json').write_text(json.dumps(record,indent=2)+'\n')
    for arm,config in configs.items():
        print('PROCESS',arm,'17 reviewed non-training originals',flush=True)
        process_frames(frames,config,OUTPUT/arm)
        print('DETECT',arm,flush=True);detect_processed_run(ROOT,OUTPUT/arm,detector)
        record['runs'][arm]={'path':str((OUTPUT/arm).relative_to(ROOT)),'run_json_sha256':sha256(OUTPUT/arm/'run.json'),'predictions_sha256':sha256(OUTPUT/arm/'predictions.json')}
        (OUTPUT/'record.json').write_text(json.dumps(record,indent=2)+'\n')
    assert capture_source_hashes(ROOT)==sources and sha256(HERE/'PLAN.md')==record['plan_sha256'] and sha256(Path(__file__))==record['runner_sha256']
    for path,digest in record['labels_sources'].items():assert sha256(ROOT/path)==digest
    summary=[];detail=[];invariant=None;predictions={}
    for arm,meta in record['runs'].items():
        folder=ROOT/meta['path'];assert sha256(folder/'run.json')==meta['run_json_sha256'] and sha256(folder/'predictions.json')==meta['predictions_sha256']
        p,inv=load(folder.relative_to(ROOT),set(ids),invariant);invariant=invariant or inv;predictions[arm]=p
        run=json.loads((folder/'run.json').read_text());assert run['config']==configs[arm] and run['source_hashes']==sources
        assert {x['frame_id']:x['input_sha256'] for x in run['frames']}=={x['frame_id']:x['sha256'] for x in frames}
        for fid in ids:
            f=next(x for x in frames if x['frame_id']==fid);assert p[fid]['image_shape']==[f['height'],f['width']] and all(c==0 for c in p[fid]['class_ids'])
        for cohort in ['pooled-17','earlier-validation-10','new-reviewed-7']:
            keys=ids if cohort=='pooled-17' else [k for k in ids if group[k]==cohort]
            v,s,h=metrics(labels,p,keys,.25)
            _,bs,bh=metrics(labels,predictions['original'],keys,.25)
            recount=sum(any(c>=.25 and box_iou(b,labels[k]['objects'][0]['bbox_xyxy'])>=.5 for b,c in zip(p[k]['boxes_xyxy'],p[k]['confidence'])) for k in keys)
            assert recount==v['matched']
            summary.append({'cohort':cohort,'arm':arm,**v,'gained_vs_original':sum(a>b for a,b in zip(h,bh)),'lost_vs_original':sum(a<b for a,b in zip(h,bh))})
            if cohort=='pooled-17':
                for fid,hit,base in zip(keys,h,bh):detail.append({'frame_id':fid,'cohort':group[fid],'arm':arm,'matched':hit,'original_matched':base})
    # Fresh original predictions must match both earlier fine-tuned original runs.
    replays={}
    for name,keys in [('finetuned-validation-v1',[k for k in ids if group[k]=='earlier-validation-10']),('reviewed-seven-finetuned-v1',[k for k in ids if group[k]=='new-reviewed-7'])]:
        source=ROOT/f'runs/illumination/{name}/original/predictions.json';oldp={x['frame_id']:x for x in json.loads(source.read_text())['frames']}
        same=all(all(predictions['original'][k][field]==oldp[k][field] for field in ['boxes_xyxy','confidence','class_ids','image_shape']) for k in keys)
        assert same;replays[name]={'predictions_sha256':sha256(source),'identical_original_predictions':same}
    write_csv(HERE/'summary.csv',summary);write_csv(HERE/'per-frame.csv',detail)
    record.update(status='complete',original_replays=replays,summary_sha256=sha256(HERE/'summary.csv'),per_frame_sha256=sha256(HERE/'per-frame.csv'))
    (HERE/'record.json').write_text(json.dumps(record,indent=2)+'\n');(OUTPUT/'record.json').write_text(json.dumps(record,indent=2)+'\n')
    table=''.join('<tr>'+''.join(f'<td>{html.escape(str(x))}</td>' for x in [v['cohort'],v['arm'],f'{v["matched"]}/{v["balls"]}',v['recall'],v['ap50'],v['S'],f'+{v["gained_vs_original"]}/−{v["lost_vs_original"]}'])+'</tr>' for v in summary)
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>17 reviewed non-training frames</title><style>body{font:16px system-ui;margin:30px;background:#f3f1ec;color:#18253a}main{max-width:1400px;margin:auto}p{line-height:1.6}table{background:white;border-collapse:collapse;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}a{color:#22599e}</style><main><h1>Large-image Uformer on all 17 available reviewed non-training frames</h1><p>Ten earlier validation frames plus seven user-reviewed examples; eight clips and three recording visits. Ninety detector-training frames excluded. Same fine-tuned YOLO, image size 1280, confidence 0.25, IoU ≥ 0.5, saved floor 0.05. Method settings fixed. No new human labels or session/split assignments.</p><table><tr><th>Cohort</th><th>Input</th><th>Matched</th><th>Recall</th><th>Reference AP50</th><th>S</th><th>Gained/lost</th></tr>TABLE</table><p>These frames have been used for validation/development; they are not an independent final test. Neighboring frames are correlated. The old ten contain only selected-reference labels with unreviewed artifact flags; unmatched boxes may be other real balls. Therefore no aggregate verified false-positive count is claimed. AP50 uses the selected-reference protocol and saved floor; scores are descriptive. Seven new frames have full-frame human coverage, but only T06 has confirmed local illumination impairment.</p><p><a href="record.json">Verified run provenance</a> · <a href="reviewed-reference-labels.json">Pooled reviewed references</a></p></main></html>'''
    (OUTPUT/'index.html').write_text(page.replace('TABLE',table))
    verification={'status':'passed','frames':17,'arms':4,'outputs':68,'source_input_output_model_config_hashes_verified':True,'original_replays':replays,'independent_match_recounts_agree':True,'source_splits_preserved':True,'excluded_training_frames':90,'summary_sha256':sha256(HERE/'summary.csv'),'html_sha256':sha256(OUTPUT/'index.html')}
    (HERE/'verification.json').write_text(json.dumps(verification,indent=2)+'\n');(OUTPUT/'verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    for v in summary:print(json.dumps(v),flush=True)
    print('COMPLETE',OUTPUT,flush=True)


if __name__=='__main__':main()
