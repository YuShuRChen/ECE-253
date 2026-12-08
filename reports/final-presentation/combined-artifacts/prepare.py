"""Use saved full-frame outputs and reviewed references for presentation crops."""
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
import csv,json
from PIL import Image,ImageDraw
from ece253.data import sha256
from ece253.evaluation import match_frame

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
EXP=ROOT/'workspaces/illumination/experiments/combined-artifacts-cases-v1'


def main():
 r=json.loads((EXP/'record.json').read_text());assert r['status']=='complete'
 labels={x['review_id']:x for x in json.loads((ROOT/r['labels_path']).read_text())['frames']}
 names={'original':'Original','msr':'MSR','msr_adapted':'MSR + protection','uformer_large':'Uformer (large)','uformer_large_adapted':'Uformer + protection','resize_only':'Resize control','wiener':'Wiener ROI','rl':'Richardson–Lucy ROI','clahe_Lb':'CLAHE (L,b)','decorrelation':'Decorrelation','clahe_decorrelation':'CLAHE + decorrelation'}
 values=[['Input','Found','S_ref','Precision*']];figures=[];assets=[]
 for x in csv.DictReader(open(EXP/'summary.csv')):
  values.append([names[x['arm']],x['matched']+'/2',str(Decimal(x['S_ref']).quantize(Decimal('.001'),rounding=ROUND_HALF_UP)),f"{float(x['precision_against_known_references_lower_bound'])*100:.1f}%"])
 for key in ['B053','B100']:
  lab=labels[key];fid=lab['frame_id'];refs=[x['bbox_xyxy'] for x in lab['objects']];ref=refs[0];pad=max(60,round(max(ref[2]-ref[0],ref[3]-ref[1])*.6));crop=[max(0,int(ref[0])-pad),max(0,int(ref[1])-pad),min(lab['width'],int(ref[2])+pad+1),min(lab['height'],int(ref[3])+pad+1)]
  figs=[];caps=[]
  for a in ['original','uformer_large_adapted']:
   folder=ROOT/r['arms'][a]['path'];run=json.loads((folder/'run.json').read_text());src=next(x for x in run['frames'] if x['frame_id']==fid);pred=next(x for x in json.loads((folder/'predictions.json').read_text())['frames'] if x['frame_id']==fid);source=folder/src['output_path'];assert sha256(source)==src['output_sha256']
   with Image.open(source) as im:im=im.convert('RGB')
   if a=='original':
    full=im.copy();ImageDraw.Draw(full).rectangle(ref,outline='#00d5ef',width=4);full.thumbnail((1200,675));fn=f'assets/{key}-full.png';full.save(HERE/fn)
   im=im.crop(crop);d=ImageDraw.Draw(im);local=lambda b:[b[0]-crop[0],b[1]-crop[1],b[2]-crop[0],b[3]-crop[1]];d.rectangle(local(ref),outline='#00d5ef',width=2)
   _,mm=match_frame(pred['boxes_xyxy'],pred['confidence'],refs,min_confidence=.25);matched={i for i,_,_ in mm}
   for i,(b,c) in enumerate(zip(pred['boxes_xyxy'],pred['confidence'])):
    if c<.25 or b[2]<crop[0] or b[0]>crop[2] or b[3]<crop[1] or b[1]>crop[3]:continue
    d.rectangle(local(b),outline='#31ed6b' if i in matched else '#ed5e56',width=2)
   name=f'assets/{key}-{a}.png';im.save(HERE/name);figs.append(name);caps.append('Matched' if any(j==0 for _,j,_ in mm) else 'No match')
   assets.append({'path':name,'source':str(source.relative_to(ROOT)),'source_sha256':src['output_sha256'],'crop_xyxy':crop,'sha256':sha256(HERE/name)})
  figures.append({'review_id':key,'full':fn,'images':figs,'captions':caps})
 content={'values':values,'figures':figures,'sources':['workspaces/illumination/experiments/combined-artifacts-cases-v1/{PLAN.md,record.json,summary.csv,per-reference.csv,verification.json}','workspaces/illumination/experiments/broader100-review-v1/review-selection.json (original-only AI artifact assessment)','data/annotations/broader100-review-v1/review-1.json (human-confirmed target boxes)'],'notes':['About 45 seconds. We also checked the combined-artifact requirement. These two original frames show bright court-light glare, a motion streak and low target contrast. We selected both from the original-image review packet before running the extra methods. The ball boxes are human-confirmed, but the artifact tags are our visual assessment.','We compared eleven fixed settings with the same fine-tuned YOLO. The original finds one of the two targets and has the highest confidence-times-IoU score, about zero point four zero four. Most methods keep that one match. Standard MSR loses it, and none recover the second target.','For these cases, keeping the original is the best choice on that score. This is a small development illustration, not evidence that preprocessing always fails on combined artifacts. Precision is still a lower bound because other visible balls may be unlabelled.','Reference only: ROI Wiener and RL retain their existing input-only COCO-pretrained proposal mechanism. All final detections use the same fine-tuned checkpoint. No label crops enter inference. Original-only AI flags were used to select every eligible all-three candidate, without replacing failures. Some visits were already used in team method development.']}
 (HERE/'slide-content.json').write_text(json.dumps(content,indent=2)+'\n');(HERE/'assets.json').write_text(json.dumps(assets,indent=2)+'\n');print(json.dumps(content['values']))


if __name__=='__main__':main()
