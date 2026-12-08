"""Build slide text and scientific crops from the completed, verified comparison."""
import csv
from decimal import Decimal, ROUND_HALF_UP
import json
import runpy
from pathlib import Path
from PIL import Image,ImageDraw
from ece253.data import sha256
from ece253.evaluation import match_frame

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
EXP=ROOT/'workspaces/illumination/experiments/reviewed-72-finetuned-v1'


def main():
    r=json.loads((EXP/'record.json').read_text())
    rows=list(csv.DictReader(open(EXP/'summary.csv')));stats={x['arm']:x for x in rows}
    assert len(stats)==6 and r['status'] in ['inference_complete','complete']
    labels={x['review_id']:x for x in json.loads((ROOT/r['labels_path']).read_text())['frames'] if x['annotation_status']=='human_reviewed'}
    arms=['original','msr','msr_adapted','uformer_large','uformer_large_adapted','resize_only']
    names=['Original','MSR','MSR + protection','Uformer (large)','Uformer + protection','Resize control']
    values=[['Input','Recall','Precision*','S_ref','+ / −']]
    for arm,name in zip(arms,names):
        x=stats[arm];values.append([name,f"{float(x['reference_recall'])*100:.1f}%",f"{float(x['precision_against_known_references_lower_bound'])*100:.1f}%",str(Decimal(x['S_ref']).quantize(Decimal('.001'),rounding=ROUND_HALF_UP)),f"{x['gained_vs_original']}/{x['lost_vs_original']}"])
    examples=[];assets=[]
    for key,family,title in [('B090',['original','msr','msr_adapted'],'B090: MSR recovers a missed target')]:
        lab=labels[key];fid=lab['frame_id'];j=0;ref=lab['objects'][j]['bbox_xyxy'];pad=max(60,round(max(ref[2]-ref[0],ref[3]-ref[1])*.6));crop=[max(0,int(ref[0])-pad),max(0,int(ref[1])-pad),min(lab['width'],int(ref[2])+pad+1),min(lab['height'],int(ref[3])+pad+1)]
        images=[];caps=[]
        for arm in family:
            folder=ROOT/r['runs'][arm]['path'];run=json.loads((folder/'run.json').read_text());src=next(x for x in run['frames'] if x['frame_id']==fid);pred=next(x for x in json.loads((folder/'predictions.json').read_text())['frames'] if x['frame_id']==fid)
            source=folder/src['output_path'];assert sha256(source)==src['output_sha256']
            _,matches=match_frame(pred['boxes_xyxy'],pred['confidence'],[o['bbox_xyxy'] for o in lab['objects']],min_confidence=.25)
            hit=any(j==j0 for _,j0,_ in matches);matched={i for i,_,_ in matches}
            with Image.open(source) as im:im=im.convert('RGB').crop(crop)
            d=ImageDraw.Draw(im);local=lambda b:[b[0]-crop[0],b[1]-crop[1],b[2]-crop[0],b[3]-crop[1]]
            d.rectangle(local(ref),outline='#00d5ef',width=2)
            for i,(b,c) in enumerate(zip(pred['boxes_xyxy'],pred['confidence'])):
                if c<.25 or b[2]<crop[0] or b[0]>crop[2] or b[3]<crop[1] or b[1]>crop[3]:continue
                d.rectangle(local(b),outline='#31ed6b' if i in matched else '#ed5e56',width=2)
            name=f'assets/{key}-{arm}.png';im.save(HERE/name);images.append(name);caps.append('Matched' if hit else 'No match')
            assets.append({'path':name,'sha256':sha256(HERE/name),'source':str(source.relative_to(ROOT)),'source_sha256':src['output_sha256'],'reference_index':j,'crop_xyxy':crop,'matched':hit})
        examples.append({'title':title,'labels':[names[arms.index(a)] for a in family],'images':images,'captions':caps})
    # A verified false positive from the separate exhaustive seven-frame cohort.
    old_exp=ROOT/'workspaces/illumination/experiments/reviewed-seven-finetuned-v1'
    old=json.loads((old_exp/'record.json').read_text())
    old_labels=json.loads((ROOT/old['labels_path']).read_text())['frames']
    lab=next(x for x in old_labels if x['review_id']=='T02')
    assert lab['complete_frame_checked'] and lab['label_scope']=='all_visible_balls'
    assert old['detector']==r['detector'] and old['model']['sha256']==r['model']['sha256']
    fid=lab['frame_id'];refs=[x['bbox_xyxy'] for x in lab['objects']]
    original_folder=ROOT/old['runs']['original']['path']
    original_pred=next(x for x in json.loads((original_folder/'predictions.json').read_text())['frames'] if x['frame_id']==fid)
    _,matches=match_frame(original_pred['boxes_xyxy'],original_pred['confidence'],refs,min_confidence=.25)
    true_indices={i for i,_,_ in matches}
    wrong=[(b,c) for i,(b,c) in enumerate(zip(original_pred['boxes_xyxy'],original_pred['confidence'])) if c>=.25 and i not in true_indices]
    assert len(wrong)==1 and len(matches)==1
    box=wrong[0][0];crop=[max(0,int(box[0])-50),max(0,int(box[1])-50),min(lab['width'],int(box[2])+51),min(lab['height'],int(box[3])+51)]
    images=[];false_counts=[]
    for arm in ['original','uformer_large','uformer_large_adapted']:
        folder=ROOT/old['runs'][arm]['path'];run=json.loads((folder/'run.json').read_text());src=next(x for x in run['frames'] if x['frame_id']==fid);pred=next(x for x in json.loads((folder/'predictions.json').read_text())['frames'] if x['frame_id']==fid)
        source=folder/src['output_path'];assert sha256(source)==src['output_sha256']
        _,mm=match_frame(pred['boxes_xyxy'],pred['confidence'],refs,min_confidence=.25);assert len(mm)==1
        matched={i for i,_,_ in mm};false=0
        with Image.open(source) as im:im=im.convert('RGB').crop(crop)
        draw=ImageDraw.Draw(im)
        for i,(b,c) in enumerate(zip(pred['boxes_xyxy'],pred['confidence'])):
            if c<.25 or b[2]<crop[0] or b[0]>crop[2] or b[3]<crop[1] or b[1]>crop[3]:continue
            draw.rectangle([b[0]-crop[0],b[1]-crop[1],b[2]-crop[0],b[3]-crop[1]],outline='#31ed6b' if i in matched else '#ed5e56',width=2)
            false+=i not in matched
        name=f'assets/T02-false-alarm-{arm}.png';im.save(HERE/name);images.append(name);false_counts.append(false)
        assets.append({'path':name,'sha256':sha256(HERE/name),'source':str(source.relative_to(ROOT)),'source_sha256':src['output_sha256'],'crop_xyxy':crop,'verified_false_positive_boxes_in_crop':false,'true_ball_matched_in_full_frame':True,'review_scope':'all_visible_balls','review_id':'T02'})
    assert false_counts==[1,0,1]
    examples.append({'title':'T02 (7-frame set): Uformer removes a false ball detection','labels':['Original','Uformer (large)','Uformer + protection'],'images':images,'captions':['False ball detection','Removed, real ball retained','False alarm remains']})
    o=stats['original'];u=stats['uformer_large'];p=stats['uformer_large_adapted'];m=stats['msr']
    best=max(int(x['matched']) for a,x in stats.items() if a!='original')
    verdict='No preprocessing arm exceeds original recall on these 72 images.' if best<=int(o['matched']) else 'The larger batch shows gains and losses that the selected examples alone do not capture.'
    content={'values':values,'rows':examples,'right_heading':'72 images: 78 confirmed target boxes',
      'study_heading':'7 full-frame reviews: precision',
      'study_lines':'Original: 33.3%, Uformer: 42.9% (both 3/7).\nUformer reduces wrong boxes from 6 to 4.\nProtected Uformer: 40.0%, with 4/7 found.',
      'footnote':'Conf. ≥ 0.25, IoU ≥ 0.5. + / − = gained / lost.\n* Precision lower bound: only target crops reviewed.\nS_ref: per-box conf. × IoU at saved floor 0.05.\n15 clips, 2 visits. Artifact flags remain unreviewed.',
      'takeaway':verdict+' The seven fully reviewed examples show a precision benefit from reducing wrong detections.',
      'discussion':{
        'labels':'We reviewed 78 target boxes in 72 images using target crops. Other balls may remain unlabelled, so precision is a lower bound. Another 28 sampled originals remain unresolved. Artifact flags and full-frame coverage are unconfirmed.',
        'validation':'The 72-image check covers 15 clips in two previously used development visits. Frames within clips are correlated. Deblurring’s 32 new validation frames share a training visit. We still have no independent test set.',
        'heading':'Glare and low light: recall and precision trade off',
        'body':f"Protected Uformer recall is {float(p['reference_recall'])*100:.1f}% versus {float(o['reference_recall'])*100:.1f}% originally. MSR reaches {float(m['reference_recall'])*100:.1f}%. On seven full-frame reviews, Uformer cuts wrong boxes from 6 to 4 at the same 3/7 recall. A separate low-light benefit remains untested.",
        'takeaway':('Illumination: no recall gain on the 72-image check.' if best<=int(o['matched']) else f"Illumination: protected Uformer finds {p['matched']}/78 targets.")+' Motion blur: sharper images do not raise S. Contrast: colour CLAHE improves training S, without a confirmed gain after YOLO fine-tuning.'},
      'notes7':[
        'Yu-Shu Chen. We expanded the comparison to seventy-two confirmed images, with seventy-eight ball boxes across fifteen clips. The detector and preprocessing settings stay fixed.',
        f"On the originals, YOLO finds {o['matched']} of the seventy-eight targets. Standard MSR finds {m['matched']}. Large-policy Uformer finds {u['matched']}, and protected Uformer finds {p['matched']}. "+verdict,
        'The pictures show two kinds of benefit. In B090, MSR recovers a missed target. T02 comes from the separate seven-frame exhaustive review. Original YOLO mistakes court debris for a ball. Large-policy Uformer removes that false alarm while retaining the real ball elsewhere in the frame. The protected blend keeps the false alarm. Across the 72-image batch, both Uformer versions still lose one original match, so the table includes that loss.',
        'Recall is not the whole result. On the seven earlier images where we reviewed the full frame, Uformer reduces wrong boxes from six to four, so precision rises from thirty-three to forty-three percent at unchanged recall. The protected version finds one more ball, with forty percent precision.',
        'For the seventy-two-image batch, we reviewed target crops. Some unmatched predictions could be other real balls. That is why its precision column is a lower bound. These are selected development frames, and we have not isolated a low-light effect.',
        'Technical detail: S_ref averages one-to-one matched confidence times IoU per approved box at the saved 0.05 floor. No aligned box scores zero, but a subthreshold box can contribute. The denominator is 78 boxes rather than 72 images. Many accepted boxes originated in original-detector proposals, which can favor original-box geometry. This cohort is not an exhaustive all-ball or negative-frame test. The 28 deferred images remain unreviewed. Large-policy Uformer changes scaling, stitching and residual handling together.'
      ],
      'notes11':[
        'To wrap up, the larger illumination check is less encouraging than the selected examples. '+verdict+f" Protected Uformer finds {p['matched']} of seventy-eight targets, compared with {o['matched']} originally. Precision also matters: on the seven fully reviewed examples, Uformer reduces wrong boxes from six to four. Precision on the larger batch remains a lower bound because we reviewed target crops.",
        'Motion blur: at full strength, Wiener and RL visibly sharpen every ball, but S did not follow. Our one fixed kernel is likely too long for the 1080p streaks, so those frames ring, and YOLO shrinks each frame to 1280 pixels and misses even nearly round balls two times in three.',
        'Look-alike background: the gain comes from equalising the blue-yellow b-star channel. Lightness alone stays within noise. Plain decorrelation compressed brightness contrast by about forty percent and dropped borderline balls. With a YOLO fine-tuned on our training frames, no contrast setting is confirmed, and decorrelation adds false alarms.',
        'The illumination frames share development visits and have no human-confirmed artifact subgroup. Avoid interpreting this as an independent test or a causal glare/low-light comparison. Keep the seven-frame exhaustive precision cohort separate from the 72-image lower bound. Do not add the 72 to the deck’s dataset total without checking overlap.'
      ],
      'sources':['workspaces/illumination/experiments/reviewed-72-finetuned-v1/{PLAN.md,PRECISION_ADDENDUM.md,coverage-clarification.json,summary.csv,per-reference.csv,groups.csv,verification.json}', 'workspaces/illumination/experiments/reviewed-seven-finetuned-v1/{summary.csv,verification.json}', 'data/annotations/broader100-review-v1/review-1.json; workspaces/illumination/experiments/broader100-review-v1/chat-confirmation.json']}
    runpy.run_path(str(HERE/'prepare_ground_example.py'))['add_ground_example'](content,assets)
    (HERE/'slide-content.json').write_text(json.dumps(content,indent=2)+'\n');(HERE/'assets.json').write_text(json.dumps(assets,indent=2)+'\n')
    print(json.dumps({'values':values,'examples':examples,'takeaway':verdict},indent=2))


if __name__=='__main__':main()
