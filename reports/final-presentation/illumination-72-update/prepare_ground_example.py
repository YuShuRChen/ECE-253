"""Render wide, source-faithful T08 views with actual saved detector boxes."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
from ece253.data import sha256
from ece253.evaluation import match_frame

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]


def add_ground_example(content,assets):
    exp=ROOT/'workspaces/illumination/experiments/reviewed-seven-pretrained-v1'
    record=json.loads((exp/'record.json').read_text())
    labels=json.loads((ROOT/record['labels_path']).read_text())['frames']
    lab=next(x for x in labels if x['review_id']=='T08');fid=lab['frame_id']
    assert lab['complete_frame_checked'] and lab['label_scope']=='all_visible_balls'
    refs=[x['bbox_xyxy'] for x in lab['objects']];threshold=record['threshold']['value']
    font=ImageFont.load_default(size=30);views=[];counts=[]
    assets[:]=[x for x in assets if x['path'].startswith('assets/B090-')]
    for arm in ['original','msr']:
        folder=ROOT/record['runs'][arm]['path'];run=json.loads((folder/'run.json').read_text());src=next(x for x in run['frames'] if x['frame_id']==fid);pred=next(x for x in json.loads((folder/'predictions.json').read_text())['frames'] if x['frame_id']==fid)
        source=folder/src['output_path'];assert sha256(source)==src['output_sha256']
        kept,mm=match_frame(pred['boxes_xyxy'],pred['confidence'],refs,min_confidence=threshold);assert len(mm)==0
        wrong=[(i,b,c) for i,(b,c) in enumerate(zip(pred['boxes_xyxy'],pred['confidence'])) if c>=threshold];counts.append(len(wrong));paths={}
        for view,crop in [('full',[0,0,lab['width'],lab['height']]),('ground',[650,900,2850,2050])]:
            scale=1000/(crop[2]-crop[0]);height=round((crop[3]-crop[1])*scale)
            with Image.open(source) as im:im=im.convert('RGB').crop(crop).resize((1000,height),Image.Resampling.LANCZOS)
            draw=ImageDraw.Draw(im)
            def transform(b):return [(b[0]-crop[0])*scale,(b[1]-crop[1])*scale,(b[2]-crop[0])*scale,(b[3]-crop[1])*scale]
            for ref in refs:
                if ref[3]>=crop[1] and ref[1]<=crop[3]:draw.rectangle(transform(ref),outline='#00D5EF',width=4)
            for number,(i,b,c) in enumerate(wrong,1):
                if b[2]<crop[0] or b[0]>crop[2] or b[3]<crop[1] or b[1]>crop[3]:continue
                local=transform(b);draw.rectangle(local,outline='#EF4444',width=4)
                draw.text((local[0]-12,max(0,local[1]-35)),str(number),font=font,fill='#EF4444',stroke_width=2,stroke_fill='#FFFFFF')
            name=f'assets/T08-pretrained-{arm}-{view}.png';im.save(HERE/name);paths[view]=name
            assets.append({'path':name,'sha256':sha256(HERE/name),'source':str(source.relative_to(ROOT)),'source_sha256':src['output_sha256'],'crop_xyxy':crop,'output_width':1000,'model':'COCO-pretrained YOLO11n','threshold':threshold,'false_alarm_count_full_frame':len(wrong),'true_ball_matched':False,'numbered_callouts_are_actual_saved_predictions':True})
        views.append(paths)
    assert counts==[5,0]
    fine=json.loads((ROOT/'workspaces/illumination/experiments/reviewed-seven-finetuned-v1/record.json').read_text())
    fine_pred=next(x for x in json.loads((ROOT/fine['runs']['original']['path']/'predictions.json').read_text())['frames'] if x['frame_id']==fid)
    assert not any(c>=.25 for c in fine_pred['confidence'])
    content['ground_comparison']={'title':'T08: ground false alarms with pretrained YOLO','labels':['Original: 5 false alarms','MSR: 0 false alarms'],'views':views,'detail_title':'Same ground area, with court context','note':'Pretrained threshold 0.0582. Red: false alarms. Cyan: reviewed ball.\nBall missed in both. Fine-tuned YOLO already has 0 false alarms here.'}
    content['mixed_examples']=True
    content['rows']=[x for x in content['rows'] if x['title'].startswith('B090:')]
    content['ground_comparison']['note']='T08: ball missed in both. Fine-tuned YOLO already has 0 false alarms here.\nRed: T08 false alarms, B090 unmatched boxes. Cyan: reference. Green: match.'
    content['right_heading']='Fine-tuned YOLO: 72 images, 78 targets'
    content['study_heading']='Fine-tuned YOLO: 7 full reviews'
    content['notes7'][2]='The top row shows target recovery in B090 with the fine-tuned detector: original YOLO misses the target, while MSR and protected MSR match it. The lower row is T08 from the earlier exhaustive review, showing the same wide ground area. Pretrained YOLO mistakes five shoe/ground-debris regions for balls. MSR suppresses all five at the same fixed threshold, but still misses the real ball. Fine-tuned YOLO already has zero false alarms on T08, so the lower example does not establish an additional gain over that model. Both detector versions are labeled on the slide.'
    content['notes7'][3]='Separately, with fine-tuned YOLO on the seven fully reviewed images, Uformer reduces wrong boxes from six to four, raising precision from thirty-three to forty-three percent at unchanged recall. The protected version finds one more ball, with forty percent precision. Keep these statistics separate from the displayed pretrained T08 example.'
    content['sources'].append('workspaces/illumination/experiments/reviewed-seven-pretrained-v1/{record.json,summary.csv,per-frame.csv,verification.json}; T08, IMG_0530_f000015')
