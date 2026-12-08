"""Freeze metadata-only sampling, infer original-image aids, render AI inspection sheets."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run
from ece253.pipeline import process_frames

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
OUTPUT=ROOT/'runs/illumination/broader100-review-v1'


def select():
    path=HERE/'selection.json'
    if path.exists(): return json.loads(path.read_text())
    archive_path=ROOT/'data/frames/all-frames-v1/frames.json'
    archive=json.loads(archive_path.read_text())
    excluded=set();sources={}
    for name in ['illumination-targets-v1','illumination-review-v1']:
        p=HERE.parent/name/'selection.json';sources[str(p.relative_to(ROOT))]=sha256(p)
        for x in json.loads(p.read_text())['frames']:
            f=x['frame']
            for delta in range(-2,3):excluded.add(f'{f["video_id"]}_f{f["frame_index"]+delta:06d}')
    groups=defaultdict(list)
    for f in archive['frames']:
        if f['session_id'] in ['session-003','session-004'] and f['frame_id'] not in excluded:groups[f['video_id']].append(f)
    rng=random.Random(2531206);selected=[];quotas={}
    for session in ['session-003','session-004']:
        clips=sorted(v for v,rows in groups.items() if rows[0]['session_id']==session)
        total=sum(len(groups[v]) for v in clips);remaining=50-2*len(clips)
        ideal={v:remaining*len(groups[v])/total for v in clips}
        q={v:2+math.floor(ideal[v]) for v in clips}
        for v in sorted(clips,key=lambda v:(-(ideal[v]-math.floor(ideal[v])),v))[:50-sum(q.values())]:q[v]+=1
        quotas.update(q)
        for video in clips:
            rows=sorted(groups[video],key=lambda r:r['frame_index']);end=max(r['frame_index'] for r in archive['frames'] if r['video_id']==video)+1
            used=set()
            for j in range(q[video]):
                lo=j*end/q[video];hi=(j+1)*end/q[video]
                options=[f for f in rows if lo<=f['frame_index']<hi and f['frame_id'] not in used]
                if not options: raise ValueError('Empty temporal stratum; do not silently change selection')
                f=rng.choice(options);used.add(f['frame_id'])
                selected.append({'frame':f,'sampling_bin':[lo,hi],'sampling_clip_quota':q[video]})
    selected.sort(key=lambda x:(x['frame']['session_id'],x['frame']['video_id'],x['frame']['frame_index']))
    for i,x in enumerate(selected,1):x['review_id']=f'B{i:03d}'
    assert len(selected)==len({x['frame']['frame_id'] for x in selected})==100
    assert Counter(x['frame']['session_id'] for x in selected)=={'session-003':50,'session-004':50}
    doc={'version':'broader100-review-v1','status':'fixed original-image sample; AI/human review pending','seed':2531206,
         'recipe':'Equal visit allocation; minimum two per clip; proportional remaining quota; uniform seeded choice per temporal bin',
         'archive_sha256':sha256(archive_path),'exclusion_sources':sources,'excluded_frame_ids':sorted(excluded),
         'clip_quotas':quotas,'plan_sha256':sha256(HERE/'PLAN.md'),'frames':selected}
    path.write_text(json.dumps(doc,indent=2)+'\n');return doc


def inspect():
    selection=select();OUTPUT.mkdir(parents=True,exist_ok=True)
    frames=[{**x['frame'],'path':str(ROOT/x['frame']['path'])} for x in selection['frames']]
    run=OUTPUT/'original'
    if not run.exists():
        process_frames(frames,yaml.safe_load((ROOT/'configs/identity.yaml').read_text()),run,identity_storage='hardlink')
    if not (run/'predictions.json').exists():
        print('Predicting original-image aids for 100 fixed sample frames',flush=True)
        detector=yaml.safe_load((ROOT/'workspaces/contrast/experiments/finetune-a-v1/detector-finetuned.yaml').read_text())
        detect_processed_run(ROOT,run,detector)
    preds={r['frame_id']:r for r in json.loads((run/'predictions.json').read_text())['frames']}
    assets=OUTPUT/'ai-inspection';assets.mkdir(exist_ok=True)
    aid_rows=[]
    for entry in selection['frames']:
        f=entry['frame'];im=Image.open(ROOT/f['path']).convert('RGB');a=np.asarray(im);p=preds[f['frame_id']]
        candidates=[]
        for i,(box,c) in enumerate(zip(p['boxes_xyxy'],p['confidence'])):
            candidates.append({'id':f'M{i}','bbox_xyxy':box,'confidence':c,'basis':'fine-tuned YOLO; unreviewed'})
        hsv=cv2.cvtColor(a,cv2.COLOR_RGB2HSV)
        mask=((hsv[:,:,0]>=20)&(hsv[:,:,0]<=45)&(hsv[:,:,1]>=75)&(hsv[:,:,2]>=90)).astype(np.uint8)
        n,lab,stats,centers=cv2.connectedComponentsWithStats(mask,8)
        colors=[]
        for i in range(1,n):
            x,y,w,h,area=map(int,stats[i])
            if 5<=area<=5000 and 2<=w<=220 and 2<=h<=220 and y>im.height*.12 and y<im.height*.93:
                pixels=a[y:y+h,x:x+w][lab[y:y+h,x:x+w]==i]
                score=float(np.mean(pixels[:,1].astype(float)-pixels[:,2]))*min(area,300)**.35
                colors.append((score,[x,y,x+w,y+h],area))
        for i,(score,box,area) in enumerate(sorted(colors,reverse=True)[:12]):
            if any(min(box[2],c['bbox_xyxy'][2])>max(box[0],c['bbox_xyxy'][0]) and min(box[3],c['bbox_xyxy'][3])>max(box[1],c['bbox_xyxy'][1]) for c in candidates):continue
            candidates.append({'id':f'C{i}','bbox_xyxy':box,'color_area':area,'basis':'yellow/green connected component; unreviewed'})
        aid_rows.append({'review_id':entry['review_id'],'frame_id':f['frame_id'],'candidates':candidates})
        # Individual native-coordinate candidate sheets; all candidates preserved in JSON.
        cols=4;rows=max(1,math.ceil(len(candidates)/cols));sheet=Image.new('RGB',(1600,rows*250),'#f3f1ec');draw=ImageDraw.Draw(sheet)
        for i,c in enumerate(candidates):
            b=c['bbox_xyxy'];cx=(b[0]+b[2])/2;cy=(b[1]+b[3])/2
            half=max(45,(b[2]-b[0])/2+20,(b[3]-b[1])/2+20);crop=[max(0,int(cx-half)),max(0,int(cy-half)),min(im.width,int(cx+half)),min(im.height,int(cy+half))]
            patch=im.crop(crop);pd=ImageDraw.Draw(patch);pd.rectangle([b[0]-crop[0],b[1]-crop[1],b[2]-crop[0],b[3]-crop[1]],outline='#00c5ef',width=1)
            patch.thumbnail((390,210));scale=min(390/patch.width,210/patch.height);patch=patch.resize((round(patch.width*scale),round(patch.height*scale)),Image.Resampling.NEAREST)
            x=i%cols*400;y=i//cols*250;sheet.paste(patch,(x+4,y+35));draw.text((x+4,y+4),c['id']+' '+str([round(v,1) for v in b]),fill='#18253a',font=ImageFont.load_default(size=14))
        sheet.save(assets/(entry['review_id']+'-candidates.jpg'),quality=95)
    (OUTPUT/'inspection-aids.json').write_text(json.dumps({'status':'location aids only; no labels','frames':aid_rows},indent=2)+'\n')
    # Ten full originals per contact sheet; inference boxes assist locating, not truth.
    for start in range(0,100,10):
        sheet=Image.new('RGB',(2000,5*620),'#f3f1ec');draw=ImageDraw.Draw(sheet)
        for j,entry in enumerate(selection['frames'][start:start+10]):
            f=entry['frame'];im=Image.open(ROOT/f['path']).convert('RGB');p=preds[f['frame_id']];d=ImageDraw.Draw(im)
            for i,(b,c) in enumerate(zip(p['boxes_xyxy'],p['confidence'])):
                d.rectangle(b,outline='#00ec70',width=3);d.text((b[0],max(0,b[1]-25)),f'M{i} {c:.2f}',fill='#00ec70',font=ImageFont.load_default(size=20))
            im.thumbnail((990,557));x=j%2*1000;y=j//2*620;sheet.paste(im,(x,y+35));draw.text((x+5,y+4),entry['review_id']+' '+f['frame_id'],fill='#18253a',font=ImageFont.load_default(size=21))
        sheet.save(assets/f'full-{start+1:03d}-{start+10:03d}.jpg',quality=95)
    print(json.dumps({'frames':100,'clip_quotas':selection['clip_quotas'],'selection_sha256':sha256(HERE/'selection.json')}),flush=True)


if __name__=='__main__':inspect()
