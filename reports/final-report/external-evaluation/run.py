"""Audit the licensed external export, then run frozen existing methods."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import time
import zipfile

import numpy as np
from PIL import Image, ImageDraw
import yaml

from ece253.data import sha256
from ece253.detector import detect_processed_run, validate_checkpoint
from ece253.pipeline import capture_source_hashes, process_frames

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
DATA = ROOT / 'data/external/roboflow-v6-test-v1'
OUTPUT = ROOT / 'runs/external/roboflow-v6-test-v1'
EVALUATOR = ROOT / 'workspaces/illumination/experiments/reviewed-72-finetuned-v1/evaluate.py'
CONFIG_PATHS = {
    'wiener_standard': 'workspaces/deblurring/configs/wiener.yaml',
    'wiener_roi': 'workspaces/deblurring/experiments/train-sweep-v3/configs/phaseB/wiener-l11-lam0p1-s0p5-roi.yaml',
    'rl_standard': 'workspaces/deblurring/configs/richardson_lucy.yaml',
    'rl_roi': 'workspaces/deblurring/experiments/train-sweep-v3/configs/phaseB/rl-l7-s0p25-roi.yaml',
    'clahe_standard': 'workspaces/contrast/configs/clahe.yaml',
    'clahe_Lb': 'workspaces/contrast/experiments/contrast-adapt-v1/configs/clahe-Lb-clip1-tile16_16-s0p5.yaml',
    'decorrelation_standard': 'workspaces/contrast/configs/decorrelation.yaml',
    'decorrelation_robust': 'workspaces/contrast/experiments/contrast-robust-v6/configs/decorrelation-nocomp-noclip-s0p25.yaml',
    'clahe_decorrelation': 'workspaces/contrast/experiments/contrast-combo-v1/configs/combo-clahe-then-decorr-s0p25.yaml',
}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def family(name):
    return re.split(r'\.rf\.', Path(name).stem)[0]


def boxes_from_yolo(text, class_id, width, height):
    boxes = []
    for line in text.splitlines():
        if not line.strip(): continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError('Expected five-column YOLO detection boxes')
        category, cx, cy, w, h = map(float, fields)
        if category != int(category) or not np.isfinite([cx, cy, w, h]).all():
            raise ValueError('Invalid class or nonfinite box')
        if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < w <= 1 and 0 < h <= 1):
            raise ValueError('Out-of-range normalized box')
        xyxy = [(cx-w/2)*width, (cy-h/2)*height, (cx+w/2)*width, (cy+h/2)*height]
        if min(xyxy[:2]) < -0.1 or xyxy[2] > width+0.1 or xyxy[3] > height+0.1:
            raise ValueError('Box extends beyond the source raster')
        if int(category) == class_id:
            boxes.append({'bbox_xyxy': [max(0., xyxy[0]), max(0., xyxy[1]), min(float(width), xyxy[2]), min(float(height), xyxy[3])]})
    return boxes


def audit(archive):
    if DATA.exists(): raise FileExistsError('Preserve the existing audited dataset')
    frames, excluded, split_counts = [], [], Counter()
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts for n in names):
            raise ValueError('Unsafe or duplicate archive entries')
        configs = [n for n in names if PurePosixPath(n).name == 'data.yaml']
        if len(configs) != 1: raise ValueError('Expected one Roboflow data.yaml')
        cfg = yaml.safe_load(z.read(configs[0])); classes = cfg['names']
        classes = dict(enumerate(classes)) if isinstance(classes, list) else {int(k): v for k,v in classes.items()}
        ball_classes = [i for i,n in classes.items() if re.sub(r'[^a-z]', '', n.lower()) in {'ball','pickleball','pickleballball'}]
        if len(ball_classes) != 1: raise ValueError(f'Expected one unambiguous ball class; found {classes}')
        if cfg.get('roboflow',{}).get('version') not in (None,6): raise ValueError('Wrong dataset version')
        public = cfg.get('roboflow',{})
        if public.get('project') not in (None,'pickleball-detector'): raise ValueError('Wrong external project')
        entries = []
        for name in names:
            match = re.search(r'(?:^|/)(train|valid|test)/images/([^/]+)$',name)
            if match and Path(name).suffix.lower() in {'.png','.jpg','.jpeg','.webp'}:
                entries.append((match.group(1),name))
        if sum(s=='test' for s,n in entries) != 83: raise ValueError('Export does not contain the declared 83-image test split')
        if sum(z.getinfo(n).file_size for s,n in entries)>2_000_000_000: raise ValueError('Unexpectedly large dataset export')
        other_pixels, other_families = set(), set()
        decoded = {}
        for split,name in sorted(entries):
            source = z.read(name)
            with Image.open(io.BytesIO(source)) as image: rgb=np.asarray(image.convert('RGB'))
            height,width=rgb.shape[:2]
            if (width,height)!=(640,640): raise ValueError('Expected the declared 640 x 640 export')
            pixel_sha=hashlib.sha256(rgb.tobytes()).hexdigest()
            label_name=name.rsplit('/images/',1)[0]+'/labels/'+Path(name).stem+'.txt'
            if label_name not in names: raise ValueError(f'Missing annotation file: {label_name}')
            objects=boxes_from_yolo(z.read(label_name).decode(),ball_classes[0],width,height)
            split_counts[split]+=1
            if split!='test': other_pixels.add(pixel_sha); other_families.add(family(name))
            else: decoded[name]=(rgb,pixel_sha,hashlib.sha256(source).hexdigest(),objects)
        DATA.mkdir(parents=True); (DATA/'images').mkdir()
        seen=set()
        for name,(rgb,pixel_sha,source_sha,objects) in sorted(decoded.items()):
            reason=('identical_RGB_in_train_or_validation' if pixel_sha in other_pixels else
                    'shared_Roboflow_original_stem_with_train_or_validation' if family(name) in other_families else
                    'identical_RGB_within_test' if pixel_sha in seen else None)
            if reason: excluded.append({'archive_path':name,'reason':reason}); continue
            seen.add(pixel_sha)
            fid='RF6_'+hashlib.sha256(name.encode()).hexdigest()[:16]
            path=DATA/'images'/f'{fid}.png'; Image.fromarray(rgb).save(path)
            frames.append({'frame_id':fid,'path':str(path.relative_to(ROOT)),'sha256':sha256(path),
                           'width':640,'height':640,'objects':objects,'archive_path':name,
                           'source_file_sha256':source_sha,'rgb_sha256':pixel_sha,
                           'source_split':'test','annotation_origin':'published_external_dataset',
                           'artifact_flags_human_reviewed':False,'complete_frame_checked':False})
    if not frames or not sum(len(f['objects']) for f in frames): raise ValueError('No eligible external ball references')
    manifest={'status':'audited_not_scored','source_url':'https://universe.roboflow.com/pickleball-ball-detection/pickleball-detector/dataset/6',
              'license':'CC BY 4.0','version':6,'archive_sha256':sha256(archive),'archive_bytes':archive.stat().st_size,
              'split_counts':dict(split_counts),'excluded':excluded,'frames':frames,
              'annotation_scope':'Published ball boxes; full-frame exhaustiveness not independently established',
              'plan_sha256':sha256(HERE/'PLAN.md'),'auditor_sha256':sha256(Path(__file__))}
    write_json(DATA/'manifest.json',manifest)
    # Show every retained frame with its published boxes, independent of predictions.
    for start in range(0,len(frames),12):
        sheet=Image.new('RGB',(1600,1740),'white'); draw=ImageDraw.Draw(sheet)
        for i,row in enumerate(frames[start:start+12]):
            with Image.open(ROOT/row['path']) as image: view=image.copy()
            d=ImageDraw.Draw(view)
            for box in row['objects']: d.rectangle(box['bbox_xyxy'],outline='#ff3030',width=3)
            view.thumbnail((390,390)); x=i%4*400; y=i//4*580+30; sheet.paste(view,(x,y))
            draw.text((x,y-20),row['frame_id'],fill='black')
            # A native crop makes each tiny published target inspectable.
            if row['objects']:
                b=row['objects'][0]['bbox_xyxy']; cx=(b[0]+b[2])/2; cy=(b[1]+b[3])/2
                crop=view  # overwritten using the native raster below
                with Image.open(ROOT/row['path']) as image:
                    crop=image.crop((max(0,int(cx)-40),max(0,int(cy)-40),min(640,int(cx)+40),min(640,int(cy)+40)))
                crop.thumbnail((155,155)); sheet.paste(crop,(x,y+400))
        sheet.save(DATA/f'audit-{start//12+1:02}.jpg',quality=90)
    print(json.dumps({'eligible_test_frames':len(frames),'references':sum(len(f['objects']) for f in frames),'excluded':excluded,
                      'manifest':str(DATA/'manifest.json')},indent=2))


def run():
    if OUTPUT.exists(): raise FileExistsError('Preserve the earlier run; use a new experiment ID')
    manifest_path=DATA/'manifest.json'; manifest=json.loads(manifest_path.read_text())
    if manifest['plan_sha256']!=sha256(HERE/'PLAN.md') or manifest['auditor_sha256']!=sha256(Path(__file__)):
        raise ValueError('Protocol/runner changed after dataset audit')
    prior=json.loads((ROOT/'workspaces/illumination/experiments/reviewed-72-finetuned-v1/record.json').read_text())
    configs=dict(prior['method_configs'])
    configs.update({name:yaml.safe_load((ROOT/path).read_text()) for name,path in CONFIG_PATHS.items()})
    detector=prior['detector']; _,model=validate_checkpoint(ROOT,detector)
    if model['sha256']!='270d55a84a4b1ba66aff0273f7cd1b366a1a1367712fbe504bb39f3639b0ba51': raise ValueError('Unexpected detector weights')
    frames=[{**f,'path':str(ROOT/f['path'])} for f in manifest['frames']]
    for frame in frames:
        if sha256(frame['path'])!=frame['sha256']: raise ValueError('Input checksum changed')
    sources=capture_source_hashes(ROOT)
    record={'status':'in_progress','dataset_manifest_sha256':sha256(manifest_path),'plan_sha256':sha256(HERE/'PLAN.md'),
            'runner_sha256':sha256(Path(__file__)),'evaluator_sha256':sha256(EVALUATOR),'source_hashes':sources,
            'method_configs':configs,'detector':detector,'model':model,'operating_confidence':.25,'runs':{}}
    OUTPUT.mkdir(parents=True); write_json(OUTPUT/'record.json',record)
    evaluate=runpy.run_path(str(EVALUATOR))['evaluate']; labels={f['frame_id']:f for f in frames}; ids=list(labels)
    summaries=[]; details=[]
    for arm,config in configs.items():
        start=time.perf_counter(); print('PROCESS',arm,len(frames),'images',flush=True)
        process_frames(frames,config,OUTPUT/arm)
        predictions=detect_processed_run(ROOT,OUTPUT/arm,detector)
        by_id={f['frame_id']:f for f in predictions['frames']}
        summary,per_reference=evaluate(labels,by_id,ids)
        summaries.append({'arm':arm,**summary})
        details.extend({'arm':arm,**row} for row in per_reference)
        record['runs'][arm]={'path':str((OUTPUT/arm).relative_to(ROOT)),
                             'run_json_sha256':sha256(OUTPUT/arm/'run.json'),
                             'predictions_sha256':sha256(OUTPUT/arm/'predictions.json'),
                             'wall_seconds':round(time.perf_counter()-start,3)}
        write_json(OUTPUT/'record.json',record); print('DONE',arm,json.dumps(summary),flush=True)
    if capture_source_hashes(ROOT)!=sources or sha256(manifest_path)!=record['dataset_manifest_sha256']:
        raise ValueError('Code or audited inputs changed during the comparison')
    for name,rows in [('summary.csv',summaries),('per-reference.csv',details)]:
        with (HERE/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    record.update(status='complete',summary_sha256=sha256(HERE/'summary.csv'))
    write_json(HERE/'record.json',record); write_json(OUTPUT/'record.json',record)
    print('COMPLETE',flush=True)


def main():
    os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'tmp/ultralytics'))
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'tmp/matplotlib'))
    os.environ.setdefault('YOLO_AUTOINSTALL','false')
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('action',choices=['audit','run']); p.add_argument('--archive',type=Path)
    a=p.parse_args()
    if a.action=='audit':
        if a.archive is None: p.error('audit requires --archive pointing to the licensed v6 export')
        audit(a.archive)
    else: run()


if __name__=='__main__': main()
