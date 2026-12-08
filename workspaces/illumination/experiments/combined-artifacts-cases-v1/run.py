"""Compare existing fixed methods on both original-only all-three candidates."""
import json
from pathlib import Path
import runpy
import shutil
import os
import yaml
from analysis.best_settings import write_csv
from ece253.data import sha256
from ece253.detector import detect_processed_run,validate_checkpoint
from ece253.pipeline import process_frames,capture_source_hashes

ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
OUTPUT=ROOT/'runs/illumination/combined-artifacts-cases-v1'
CONFIGS={
 'wiener':'workspaces/deblurring/experiments/train-sweep-v3/configs/phaseB/wiener-l11-lam0p1-s0p5-roi.yaml',
 'rl':'workspaces/deblurring/experiments/train-sweep-v3/configs/phaseB/rl-l7-s0p25-roi.yaml',
 'clahe_Lb':'workspaces/contrast/experiments/contrast-adapt-v1/configs/clahe-Lb-clip1-tile16_16-s0p5.yaml',
 'decorrelation':'workspaces/contrast/experiments/contrast-robust-v6/configs/decorrelation-nocomp-noclip-s0p25.yaml',
 'clahe_decorrelation':'workspaces/contrast/experiments/contrast-combo-v1/configs/combo-clahe-then-decorr-s0p25.yaml'}


def main():
 os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'tmp/ultralytics'));os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'tmp/matplotlib'));os.environ.setdefault('YOLO_AUTOINSTALL','false')
 if OUTPUT.exists():raise FileExistsError('Preserve previous runs')
 previous_path=HERE.parent/'reviewed-72-finetuned-v1/record.json';prior=json.loads(previous_path.read_text());assert prior['status']=='complete'
 packet_path=HERE.parent/'broader100-review-v1/review-selection.json';packet=json.loads(packet_path.read_text());all_labels=json.loads((ROOT/prior['labels_path']).read_text())['frames'];labels_by_review={x['review_id']:x for x in all_labels}
 selected=[x for x in packet['frames'] if labels_by_review[x['review_id']]['annotation_status']=='human_reviewed' and all(x['proposed_issues'].get(k) is True for k in ['illumination_glare','motion_blur','background_similarity'])]
 assert {x['review_id'] for x in selected}=={'B053','B100'}
 labels={x['frame']['frame_id']:labels_by_review[x['review_id']] for x in selected};ids=list(labels)
 frames=[{**x['frame'],'path':str(ROOT/x['frame']['path'])} for x in selected]
 assert sha256(ROOT/prior['labels_path'])==prior['labels_sha256'] and capture_source_hashes(ROOT)==prior['source_hashes']
 detector=prior['detector'];_,model=validate_checkpoint(ROOT,detector);assert model['sha256']==prior['model']['sha256']
 sources=capture_source_hashes(ROOT);OUTPUT.mkdir(parents=True)
 record={'status':'in_progress','scope':'Two original-only visually selected development cases; human-confirmed target boxes, AI artifact tags','review_ids':[x['review_id'] for x in selected],'frames':[{**f,'path':str(Path(f['path']).relative_to(ROOT))} for f in frames],'labels_path':prior['labels_path'],'labels_sha256':prior['labels_sha256'],'prior_record_sha256':sha256(previous_path),'original_review_packet_sha256':sha256(packet_path),'plan_sha256':sha256(HERE/'PLAN.md'),'runner_sha256':sha256(Path(__file__)),'model':model,'detector':detector,'source_hashes':sources,'arms':{}}
 def save():
  for p in [HERE/'record.json',OUTPUT/'record.json']:p.write_text(json.dumps(record,indent=2)+'\n')
 for a,m in prior['runs'].items():record['arms'][a]={'path':m['path'],'reused':True,'run_json_sha256':m['run_json_sha256'],'predictions_sha256':m['predictions_sha256']}
 save()
 for a,path in CONFIGS.items():
  print('PROCESS',a,flush=True);cfg=yaml.safe_load((ROOT/path).read_text());process_frames(frames,cfg,OUTPUT/a);detect_processed_run(ROOT,OUTPUT/a,detector)
  record['arms'][a]={'path':str((OUTPUT/a).relative_to(ROOT)),'reused':False,'config_path':path,'config_sha256':sha256(ROOT/path),'run_json_sha256':sha256(OUTPUT/a/'run.json'),'predictions_sha256':sha256(OUTPUT/a/'predictions.json')};save();print('DONE',a,flush=True)
 evaluate=runpy.run_path(str(HERE.parent/'reviewed-72-finetuned-v1/evaluate.py'))['evaluate'];summary=[];details=[];base=None
 for a,m in record['arms'].items():
  folder=ROOT/m['path'];assert sha256(folder/'run.json')==m['run_json_sha256'] and sha256(folder/'predictions.json')==m['predictions_sha256']
  run=json.loads((folder/'run.json').read_text());d=json.loads((folder/'predictions.json').read_text());assert run['source_hashes']==sources and d['config']==detector and d['model']['sha256']==model['sha256']
  predictions={x['frame_id']:x for x in d['frames'] if x['frame_id'] in ids};rows={x['frame_id']:x for x in run['frames']}
  for f in frames:
   fid=f['frame_id'];rr=rows[fid];assert sha256(f['path'])==f['sha256']==rr['input_sha256'];assert sha256(folder/rr['output_path'])==rr['output_sha256']==predictions[fid]['processed_sha256'];assert predictions[fid]['image_shape']==[f['height'],f['width']]
  value,dd=evaluate(labels,predictions,ids);current={x['reference_key']:x['matched'] for x in dd};base=base or current
  summary.append({'arm':a,**value,'gained_vs_original':sum(v and not base[k] for k,v in current.items()),'lost_vs_original':sum(not v and base[k] for k,v in current.items())})
  details.extend({'arm':a,'review_id':labels[x['frame_id']]['review_id'],**x} for x in dd)
 write_csv(HERE/'summary.csv',summary);write_csv(HERE/'per-reference.csv',details)
 assert capture_source_hashes(ROOT)==sources and sha256(ROOT/prior['labels_path'])==record['labels_sha256']
 record.update(status='complete',summary_sha256=sha256(HERE/'summary.csv'),details_sha256=sha256(HERE/'per-reference.csv'));save()
 for n in ['PLAN.md','run.py','summary.csv','per-reference.csv']:shutil.copy2(HERE/n,OUTPUT/n)
 verification={'status':'passed','frames':2,'references':2,'arms':len(summary),'reused_illumination_arms':6,'new_full_frame_outputs':10,'labels_and_source_splits_unchanged':True,'same_final_detector_for_all_arms':True,'native_geometry_and_source_output_hashes_verified':True,'artifact_flags_are_ai_visual_assessments':True,'summary_sha256':record['summary_sha256']}
 for p in [HERE/'verification.json',OUTPUT/'verification.json']:p.write_text(json.dumps(verification,indent=2)+'\n')
 for row in summary:print(json.dumps(row),flush=True)
 print('COMPLETE',OUTPUT,flush=True)


if __name__=='__main__':main()
