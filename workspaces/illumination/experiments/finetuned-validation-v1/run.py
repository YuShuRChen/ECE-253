"""Fixed, paired illumination comparison with the shared fine-tuned YOLO11n detector."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT))
import yaml
from analysis.best_settings import metrics,frame_scores,load,write_csv
from ece253.data import sha256
from ece253.detector import detect_processed_run,validate_checkpoint
from ece253.pipeline import process_frames,read_frame_manifest,capture_source_hashes
from ece253.evaluation import box_iou

HERE=Path(__file__).resolve().parent
ARMS={'original':ROOT/'configs/identity.yaml',**{name:ROOT/f'workspaces/illumination/configs/{name}.yaml' for name in ['msr','msr_adapted','uformer','uformer_adapted']}}


def reviewed_inputs():
    record=json.loads((ROOT/'data/manifests/seven100-v1-review1.json').read_text())
    labels_path=ROOT/'data/annotations/seven100-v1-review1/labels.json'
    if sha256(labels_path)!=record['labels_sha256']:raise ValueError('Reviewed labels differ from their review record')
    labels={r['frame_id']:r for r in json.loads(labels_path.read_text())['frames']}
    manifest,rows=read_frame_manifest(ROOT,ROOT/'data/frames/seven100-v1/frames.json')
    rows=[r for r in rows if r['split']=='validation']
    if len(rows)!=10:raise ValueError('Expected the frozen ten validation frames')
    for r in rows:
        lab=labels[r['frame_id']]
        if lab['sha256']!=r['sha256'] or lab['split']!='validation' or lab['annotation_status']!='human_reviewed' or lab['exclude_from_scoring'] or len(lab['objects'])!=1:
            raise ValueError('Input/label eligibility mismatch')
    return record,labels,manifest,rows


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run-id',default='finetuned-validation-v1');args=parser.parse_args()
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]+',args.run_id):parser.error('Unsafe run ID')
    os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'tmp/ultralytics'));os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'tmp/matplotlib'));os.environ.setdefault('YOLO_AUTOINSTALL','false')
    output=ROOT/'runs/illumination'/args.run_id
    if output.exists() or (HERE/'record.json').exists():raise FileExistsError('Use a new experiment version; never overwrite existing runs or metrics')
    detector_path=ROOT/'workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml'
    detector=yaml.safe_load(detector_path.read_text());_,model=validate_checkpoint(ROOT,detector)
    if model['sha256']!='270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51' or detector['classes']!=[0] or detector['expected_class']!='item':raise ValueError('Unexpected fine-tuned checkpoint or class mapping')
    threshold=0.25
    threshold_record={'value':threshold,'selected_on':'Fixed before fine-tuned validation in finetune-a-v1/PLAN.md','source':'workspaces/contrast/experiments/finetune-a-v1/PLAN.md','source_sha256':sha256(ROOT/'workspaces/contrast/experiments/finetune-a-v1/PLAN.md')}
    previous_path=ROOT/'workspaces/illumination/experiments/pretrained-validation-v1/record.json'
    previous=json.loads(previous_path.read_text())
    review,labels,manifest,rows=reviewed_inputs();ids=[r['frame_id'] for r in rows]
    configs={name:yaml.safe_load(p.read_text()) for name,p in ARMS.items()}
    if configs['msr']['params']!={k:v for k,v in configs['msr_adapted']['params'].items() if k!='highlight_blend'}:raise ValueError('MSR pair differs beyond the adaptation')
    if configs['uformer']['params']!={k:v for k,v in configs['uformer_adapted']['params'].items() if k!='highlight_blend'}:raise ValueError('Uformer pair differs beyond the adaptation')
    source_hashes=capture_source_hashes(ROOT);plan_hash=sha256(HERE/'PLAN.md');script_hash=sha256(Path(__file__))
    output.mkdir(parents=True);shutil.copy2(HERE/'PLAN.md',output/'PLAN.md');shutil.copy2(__file__,output/'run.py')
    for arm,config in configs.items():
        print('REUSE VERIFIED PROCESSING',arm,flush=True)
        old_folder=ROOT/previous['runs'][arm]['path'];old_run_path=old_folder/'run.json'
        if sha256(old_run_path)!=previous['runs'][arm]['run_json_sha256']:raise ValueError('Prior run manifest changed')
        old_run=json.loads(old_run_path.read_text())
        if old_run['source_hashes']!=source_hashes or old_run['config']!=config:raise ValueError('Processing implementation/config changed; fresh processing required')
        if {r['frame_id']:r['input_sha256'] for r in old_run['frames']}!={r['frame_id']:r['sha256'] for r in rows}:raise ValueError('Prior inputs do not match the reviewed validation inputs')
        for name,digest in old_run['source_hashes'].items():
            if sha256(old_folder/'source'/name)!=digest:raise ValueError('Prior source snapshot changed')
        folder=output/arm;folder.mkdir();shutil.copytree(old_folder/'source',folder/'source',copy_function=os.link)
        for image in old_run['frames']:
            source=old_folder/image['output_path']
            if sha256(source)!=image['output_sha256']:raise ValueError('Prior processed image changed')
            os.link(source,folder/image['output_path'])
        current={**old_run,'processing_reused_from':{'run':str(old_folder.relative_to(ROOT)),'run_json_sha256':sha256(old_run_path),'policy':'Verified identical input/config/code and lossless PNG bytes; only detector predictions are recomputed'}}
        (folder/'run.json').write_text(json.dumps(current,indent=2)+'\n')
        print('DETECT FINE-TUNED',arm,flush=True);detect_processed_run(ROOT,folder,detector)
    expected={r['frame_id']:r['sha256'] for r in rows};reference=None;predictions={};runs={}
    for arm in ARMS:
        run=json.loads((output/arm/'run.json').read_text())
        if {r['frame_id']:r['input_sha256'] for r in run['frames']}!=expected:raise ValueError('Arms do not use the same reviewed inputs')
        preds,invariant=load((output/arm).relative_to(ROOT),set(ids),reference)
        reference=reference or invariant;predictions[arm]=preds;runs[arm]=run
    if capture_source_hashes(ROOT)!=source_hashes or sha256(HERE/'PLAN.md')!=plan_hash or sha256(Path(__file__))!=script_hash:raise ValueError('Implementation or frozen plan changed during execution')
    summary=[];per_frame=[];base_scores=None;base_hits=None
    for arm,preds in predictions.items():
        values,scores,hits=metrics(labels,preds,ids,threshold)
        if base_scores is None:base_scores,base_hits=scores,hits
        summary.append({'arm':arm,**values,'delta_S':round(sum(a-b for a,b in zip(scores,base_scores))/len(ids),4),
                        'gained_vs_original':sum(a>b for a,b in zip(hits,base_hits)),'lost_vs_original':sum(a<b for a,b in zip(hits,base_hits))})
        for frame_id,score,hit,base_score,base_hit in zip(ids,scores,hits,base_scores,base_hits):
            refs=labels[frame_id]['objects'][0]['bbox_xyxy'];pred=preds[frame_id]
            eligible=[(c,box_iou(b,refs)) for b,c in zip(pred['boxes_xyxy'],pred['confidence']) if box_iou(b,refs)>=.5]
            best=max(eligible) if eligible else (0.,0.)
            per_frame.append({'arm':arm,'frame_id':frame_id,'matched_at_threshold':hit,'original_matched':base_hit,'best_reference_confidence':round(best[0],6),'best_reference_iou':round(best[1],6),'score_S':round(score,6),'delta_S':round(score-base_score,6),'kept_at_threshold':sum(c>=threshold for c in pred['confidence'])})
    write_csv(HERE/'summary.csv',summary);write_csv(HERE/'per-frame.csv',per_frame)
    record={'plan':str((HERE/'PLAN.md').relative_to(ROOT)),'plan_sha256':plan_hash,'runner_sha256':script_hash,'run_id':args.run_id,'run_root':str(output.relative_to(ROOT)),
            'model':model,'detector':detector,'threshold':threshold_record,'model_hf_pin':{k:v for k,v in json.loads((ROOT/'configs/storage.json').read_text()).items() if k.startswith('hf_model_')},'reused_processing_record':{'path':str(previous_path.relative_to(ROOT)),'sha256':sha256(previous_path)},'label_revision':review['label_revision'],'labels_sha256':review['labels_sha256'],
            'frame_manifest_sha256':sha256(ROOT/'data/frames/seven100-v1/frames.json'),'input_frames':expected,'frames':10,'split':'validation','source_recording_sessions':1,
            'method_configs':configs,'source_hashes':source_hashes,'frame_recipe':manifest['recipe'],'code_commit':runs['original']['code_commit'],'working_tree_dirty':runs['original']['working_tree_dirty'],
            'runs':{arm:{'path':str((output/arm).relative_to(ROOT)),'run_json_sha256':sha256(output/arm/'run.json'),'predictions_sha256':sha256(output/arm/'predictions.json')} for arm in ARMS},
            'summary_sha256':sha256(HERE/'summary.csv'),'per_frame_sha256':sha256(HERE/'per-frame.csv'),'settings_changed_after_validation':False,
            'limits':'10 selected frames from one visit; single reviewer; no reviewed negatives; one labeled reference per frame; precision is a lower bound; fine-tuned detector trained on original training inputs; reused development validation set; descriptive exploratory comparison only.'}
    (HERE/'record.json').write_text(json.dumps(record,indent=2)+'\n');shutil.copy2(HERE/'record.json',output/'record.json')
    for row in summary:print(json.dumps(row),flush=True)
    print('RESULTS',HERE,flush=True)


if __name__=='__main__':main()
