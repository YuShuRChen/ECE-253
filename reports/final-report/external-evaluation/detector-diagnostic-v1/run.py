"""Diagnose saved external misses and compare a fixed pretrained detector."""
import json
import os
from pathlib import Path
import statistics

import numpy as np
from PIL import Image
import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run
from ece253.evaluation import box_iou, match_frame
from ece253.pipeline import process_frames

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
OUTPUT=ROOT/'runs/external/roboflow-v6-detector-diagnostic-v1'


def read(path): return json.loads(Path(path).read_text())


def diagnose(rows,frames):
    by_id={r['frame_id']:r for r in rows}; categories={}; details=[]
    sensitivities=[]
    for conf in (.05,.0582,.1,.25):
        for iou in (.1,.25,.5):
            count=sum(len(match_frame(by_id[f['frame_id']]['boxes_xyxy'],by_id[f['frame_id']]['confidence'],
                                      [o['bbox_xyxy'] for o in f['objects']],iou_threshold=iou,min_confidence=conf)[1]) for f in frames)
            sensitivities.append({'confidence':conf,'IoU':iou,'matched':count,'references':83})
    for f in frames:
        row=by_id[f['frame_id']]; ref=f['objects'][0]['bbox_xyxy']
        overlaps=[(box_iou(box,ref),conf,box) for box,conf in zip(row['boxes_xyxy'],row['confidence'])]
        high=[o for o in overlaps if o[1]>=.25]
        if any(iou>=.5 for iou,c,b in high): category='matched_at_frozen_rule'
        elif any(iou>=.5 for iou,c,b in overlaps): category='overlapping_box_below_operating_confidence'
        elif any(iou>=.1 for iou,c,b in overlaps): category='saved_box_overlaps_but_below_IoU_0p5'
        else: category='no_saved_ball_box_with_IoU_0p1'
        categories[category]=categories.get(category,0)+1
        best=max(overlaps,key=lambda x:x[0]) if overlaps else (0.,None,None)
        details.append({'frame_id':f['frame_id'],'category':category,'best_saved_IoU':best[0],
                        'best_saved_confidence':best[1],'reference':ref,'best_saved_box':best[2]})
    return {'categories':categories,'threshold_IoU_sensitivity_diagnostic_only':sensitivities,'frames':details}


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL','false')
    if OUTPUT.exists():raise FileExistsError('Preserve the earlier diagnostic')
    manifest_path=ROOT/'data/external/roboflow-v6-test-v1/manifest.json';manifest=read(manifest_path)
    frames=[{**f,'path':str(ROOT/f['path'])} for f in manifest['frames']]
    ft_path=ROOT/'runs/external/roboflow-v6-test-v1/original/predictions.json';ft=read(ft_path)
    assert len(frames)==83
    for f in frames:
        assert sha256(f['path'])==f['sha256']
        with Image.open(f['path']) as image:
            import hashlib
            assert hashlib.sha256(np.asarray(image.convert('RGB')).tobytes()).hexdigest()==f['rgb_sha256']
    config=yaml.safe_load((ROOT/'configs/detector.yaml').read_text())
    record={'status':'in_progress','scope':'Post-hoc model and matching diagnosis; no tuning or replacement of frozen external results',
            'plan_sha256':sha256(HERE/'PLAN.md'),'runner_sha256':sha256(Path(__file__)),
            'manifest_sha256':sha256(manifest_path),'fine_tuned_prediction_sha256':sha256(ft_path),
            'pretrained_detector':config,'original_pixels_and_geometry_verified':True}
    OUTPUT.mkdir(parents=True)
    (OUTPUT/'record.json').write_text(json.dumps(record,indent=2)+chr(10))
    process_frames(frames,yaml.safe_load((ROOT/'configs/identity.yaml').read_text()),OUTPUT/'pretrained')
    pretrained=detect_processed_run(ROOT,OUTPUT/'pretrained',config)
    for pred in pretrained['frames']:assert pred['image_shape']==[640,640]
    result={'fine_tuned':diagnose(ft['frames'],frames),'pretrained':diagnose(pretrained['frames'],frames)}
    record.update(status='complete',pretrained_prediction_sha256=sha256(OUTPUT/'pretrained/predictions.json'),
                  pretrained_model=pretrained['model'])
    for name,data in [('record.json',record),('diagnosis.json',result)]:
        text=json.dumps(data,indent=2)+chr(10);(OUTPUT/name).write_text(text);(HERE/name).write_text(text)
    for model,value in result.items():
        print(model,value['categories'])
        print([r for r in value['threshold_IoU_sensitivity_diagnostic_only'] if r['IoU']==.5 or r['confidence']==.25])


if __name__=='__main__':main()
