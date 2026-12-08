"""Independently recount saved predictions using the original shared evaluator."""
from pathlib import Path
import csv,json,runpy,sys
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT))
from ece253.data import sha256
from ece253.evaluation import box_iou
from ece253.pipeline import capture_source_hashes
HERE=Path(__file__).resolve().parent


def main():
    record=json.loads((HERE/'record.json').read_text());runroot=ROOT/record['run_root'];threshold=record['threshold']['value']
    assert sha256(HERE/'PLAN.md')==record['plan_sha256'] and sha256(HERE/'run.py')==record['runner_sha256']
    assert sha256(HERE/'summary.csv')==record['summary_sha256'] and sha256(HERE/'per-frame.csv')==record['per_frame_sha256']
    labels_path=ROOT/'data/annotations/seven100-v1-review1/labels.json';assert sha256(labels_path)==record['labels_sha256']
    labels={r['frame_id']:r for r in json.loads(labels_path.read_text())['frames']};ids=list(record['input_frames'])
    score=runpy.run_path(str(ROOT/'scripts/score_seven100.py'))['score']
    with (HERE/'summary.csv').open() as f:rows=list(csv.DictReader(f))
    checks={};versions=set()
    for row in rows:
        arm=row['arm'];metadata=record['runs'][arm];folder=runroot/arm
        assert sha256(folder/'run.json')==metadata['run_json_sha256'] and sha256(folder/'predictions.json')==metadata['predictions_sha256']
        run=json.loads((folder/'run.json').read_text());det=json.loads((folder/'predictions.json').read_text());versions.add(det['ultralytics_version'])
        assert run['source_hashes']==det['source_hashes']==record['source_hashes']==capture_source_hashes(ROOT)
        assert det['config']==record['detector'] and det['model']['sha256']==record['model']['sha256']
        assert {r['frame_id']:r['input_sha256'] for r in run['frames']}==record['input_frames']
        preds={r['frame_id']:r for r in det['frames']};assert set(preds)==set(ids)
        for image in run['frames']:
            p=folder/image['output_path'];assert sha256(p)==image['output_sha256']==preds[image['frame_id']]['processed_sha256']
            assert all(c in record['detector']['classes'] for c in preds[image['frame_id']]['class_ids'])
        recount,_=score(labels,preds,ids,threshold)
        assert recount['matched']==int(row['matched']) and recount['references']==int(row['balls'])==10
        assert recount['recall_at_thr']==float(row['recall']) and recount['ap50']==float(row['ap50'])
        assert recount['predictions_at_thr']==int(row['kept']) and recount['precision_at_thr_lower_bound']==float(row['precision_lb'])
        values=[]
        for k in ids:
            ref=labels[k]['objects'][0]['bbox_xyxy'];pairs=[(c,box_iou(b,ref)) for b,c in zip(preds[k]['boxes_xyxy'],preds[k]['confidence']) if box_iou(b,ref)>=.5]
            c,u=max(pairs) if pairs else (0,0);values.append(c*u)
        assert round(sum(values)/len(values),4)==float(row['S'])
        checks[arm]={'matched':recount['matched'],'recall':recount['recall_at_thr'],'ap50':recount['ap50'],'S':float(row['S'])}
    assert len(versions)==1
    old=list(csv.DictReader((ROOT/'workspaces/contrast/experiments/finetune-a-v1/validation-results.csv').open()))
    historical=next(r for r in old if r['arm']=='original');base=checks['original']
    reproduced=base['matched']==int(historical['matched']) and base['ap50']==float(historical['ap50']) and base['S']==float(historical['S'])
    result={'all_five_arms_verified':True,'paired_inputs_model_detector_code':True,'original_evaluator_recount_matches':True,'independent_S_aggregation_matches':True,'original_baseline_reproduces_prior_results':reproduced,'ultralytics_version':next(iter(versions)),'arms':checks}
    (HERE/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
