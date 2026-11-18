"""Build the current dataset inventory and lab-book HTML; never launch experiments."""
import argparse
import csv
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import statistics


def box_iou(box, reference):
    intersection = max(0, min(box[2], reference[2])-max(box[0], reference[0])) * max(0, min(box[3], reference[3])-max(box[1], reference[1]))
    union = (box[2]-box[0])*(box[3]-box[1]) + (reference[2]-reference[0])*(reference[3]-reference[1]) - intersection
    return intersection/union if union > 0 else 0.0


def mean_present(values):
    present = [value for value in values if value is not None]
    return statistics.mean(present) if present else None


def verify_reference_digest(path, expected):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
        raise ValueError(f'Annotation reference changed: {path}; preserve the old reference or version the analysis')


def matched_target(frame, reference, threshold=0.5):
    if len(frame['boxes_xyxy']) != len(frame['confidence']):
        raise ValueError('Inconsistent prediction arrays')
    matches = [{'confidence': confidence, 'iou': box_iou(box, reference), 'box_xyxy':box} for box, confidence in zip(frame['boxes_xyxy'], frame['confidence']) if box_iou(box, reference) >= threshold]
    return max(matches, key=lambda item: item['confidence']) if matches else None


def image_effects(original, restored, bbox, ring_width=16):
    import cv2
    import numpy as np
    if original.shape != restored.shape or original.ndim != 3 or original.shape[2] != 3:
        raise ValueError('Expected matching RGB images')
    height, width = original.shape[:2]
    x1,y1,x2,y2 = map(int,bbox)
    if not 0 <= x1 < x2 <= width or not 0 <= y1 < y2 <= height:
        raise ValueError('Evaluation ROI outside image')
    delta = np.abs(restored.astype(np.float32)-original.astype(np.float32))
    roi = delta[y1:y2,x1:x2]
    roi_total = roi.sum(dtype=np.float64)
    outside_count = delta.size-roi.size
    result = {'full_rgb_mae':float(delta.mean(dtype=np.float64)),
              'roi_rgb_mae':float(roi.mean(dtype=np.float64)),
              'outside_rgb_mae':float((delta.sum(dtype=np.float64)-roi_total)/outside_count) if outside_count else None,
              'changed_pixel_fraction':float(np.any(original!=restored,axis=2).mean())}
    del delta
    px1,py1,px2,py2=max(0,x1-ring_width),max(0,y1-ring_width),min(width,x2+ring_width),min(height,y2+ring_width)
    # Sobel needs real neighboring pixels outside the measurement ring. Only
    # physical image edges use reflected padding, not artificial crop edges.
    hx1,hy1,hx2,hy2=max(0,px1-1),max(0,py1-1),min(width,px2+1),min(height,py2+1)
    local_roi=(slice(y1-py1,y2-py1),slice(x1-px1,x2-px1))
    energies=[];contrasts=[]
    for image in (original,restored):
        gray=cv2.cvtColor(image[hy1:hy2,hx1:hx2],cv2.COLOR_RGB2GRAY).astype(np.float32)/255
        gx=cv2.Sobel(gray,cv2.CV_32F,1,0,ksize=3,scale=1/8,borderType=cv2.BORDER_REFLECT_101)
        gy=cv2.Sobel(gray,cv2.CV_32F,0,1,ksize=3,scale=1/8,borderType=cv2.BORDER_REFLECT_101)
        energy=(gx*gx+gy*gy)[py1-hy1:py2-hy1,px1-hx1:px2-hx1]
        roi_energy=energy[local_roi]
        ring_count=energy.size-roi_energy.size
        ring_energy=float((energy.sum(dtype=np.float64)-roi_energy.sum(dtype=np.float64))/ring_count) if ring_count else None
        energies.append((float(roi_energy.mean(dtype=np.float64)),ring_energy))
        measured_gray=gray[py1-hy1:py2-hy1,px1-hx1:px2-hx1]
        ring_mask=np.ones(measured_gray.shape,dtype=bool);ring_mask[local_roi]=False
        target=measured_gray[local_roi];surround=measured_gray[ring_mask]
        variance=float(target.var()+surround.var()) if surround.size else 0
        cnr=abs(float(target.mean()-surround.mean()))/np.sqrt(variance) if variance>1e-12 else None
        lab=cv2.cvtColor(image[py1:py2,px1:px2].astype(np.float32)/255,cv2.COLOR_RGB2LAB)
        color_distance=float(np.linalg.norm(lab[local_roi].mean(axis=(0,1))-lab[ring_mask].mean(axis=0))) if surround.size else None
        contrasts.append((cnr,color_distance))
    for j,label in [(0,'roi'),(1,'ring')]:
        old,new=energies[0][j],energies[1][j]
        result[label+'_gradient_energy_gain']=new/old if old is not None and old>1e-12 else None
    def endpoint_fraction(image):
        return float(np.any((image==0)|(image==255),axis=2).mean())
    result['roi_endpoint_fraction']=endpoint_fraction(restored[y1:y2,x1:x2])
    result['roi_endpoint_fraction_delta']=result['roi_endpoint_fraction']-endpoint_fraction(original[y1:y2,x1:x2])
    result['full_endpoint_fraction']=endpoint_fraction(restored)
    result['full_endpoint_fraction_delta']=result['full_endpoint_fraction']-endpoint_fraction(original)
    result['roi_ring_luma_cnr']=contrasts[1][0]
    result['roi_ring_lab_distance']=contrasts[1][1]
    # Fixed forward-model check on saved uint8 output, not latent float loss.
    fx1,fy1,fx2,fy2=max(0,x1-3),max(0,y1-3),min(width,x2+3),min(height,y2+3)
    patch=restored[fy1:fy2,fx1:fx2].astype(np.float32)
    reblurred=cv2.filter2D(patch,-1,np.ones((1,7),np.float32)/7,borderType=cv2.BORDER_REFLECT_101)
    residual=reblurred[y1-fy1:y2-fy1,x1-fx1:x2-fx1]-original[y1:y2,x1:x2].astype(np.float32)
    result['roi_reblur_rmse']=float(np.sqrt(np.mean(residual**2,dtype=np.float64)))
    return result


def prediction_geometry(box, reference, center, image_shape):
    import math
    predicted_area=(box[2]-box[0])*(box[3]-box[1])
    reference_area=(reference[2]-reference[0])*(reference[3]-reference[1])
    point=((box[0]+box[2])/2,(box[1]+box[3])/2)
    error=math.dist(point,center) if center is not None else None
    return {'box_area_ratio':predicted_area/reference_area,
            'center_error_px':error,
            'center_error_diagonal':error/math.hypot(*image_shape) if error is not None else None}


def markdown_table(headers, rows):
    return '\n'.join(['| '+' | '.join(map(str, headers))+' |', '| '+' | '.join(['---']*len(headers))+' |'] + ['| '+' | '.join(map(str, row))+' |' for row in rows])


def build(root, record_date):
    root=Path(root).resolve();book=root/'docs/labbook';output=root/'output/labbook'
    output.mkdir(parents=True,exist_ok=True)
    from collections import Counter
    reference=root/'data/annotations/seven100-v1/proposals.json'
    doc=json.loads(reference.read_text());frames=doc['frames']
    assert len(frames)==100 and len({f['frame_id'] for f in frames})==100
    assert all(f['split']=='train' for f in frames[:90])
    assert all(f['split']=='validation' for f in frames[90:])
    for f in frames:verify_reference_digest(root/f['path'],f['sha256'])
    counts=Counter(f['video_id'] for f in frames)
    rows=[[video,count,next(f['split'] for f in frames if f['video_id']==video)] for video,count in sorted(counts.items())]
    text=(book/'LABBOOK.md').read_text()
    block=markdown_table(['Recording','Frames','Split'],rows)
    text=re.sub(r'<!-- BEGIN_GENERATED inventory -->.*?<!-- END_GENERATED inventory -->',
        '<!-- BEGIN_GENERATED inventory -->\n\n'+block+'\n\n<!-- END_GENERATED inventory -->',text,flags=re.S)
    (book/'LABBOOK.md').write_text(text)
    generated=book/'generated';generated.mkdir(exist_ok=True)
    inventory={'record_date':record_date,'frames':len(frames),'split_counts':dict(Counter(f['split'] for f in frames)),
        'counts_by_video':dict(counts),'human_reviewed':sum(f['annotation_status']=='reviewed' for f in frames),
        'annotations_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),
        'status':'annotation inventory only; no restoration/detector results for this batch'}
    (generated/'dataset-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
    for filename,destination in [('LABBOOK.md','index.html'),('CLASSICAL_METHODS.md','classical-methods.html'),('METRICS.md','metrics.html')]:
        source=book/filename
        subprocess.run(['pandoc',str(source),'--from=markdown+tex_math_dollars','--to=html5','--standalone','--toc','--toc-depth=2','--embed-resources','--resource-path='+str(book),'--css='+str(book/'style.css'),'--output='+str(output/destination)],cwd=root,check=True)
        page=output/destination;rendered=page.read_text()
        for old,new in [('LABBOOK.md','index.html'),('CLASSICAL_METHODS.md','classical-methods.html'),('METRICS.md','metrics.html')]:
            rendered=rendered.replace(f'href="{old}"',f'href="{new}"')
        for name in ('annotation-protocol.md','annotation-hlg-policy.md'):
            rendered=rendered.replace(f'href="../{name}"',f'href="../../docs/{name}"')
        page.write_text(rendered)
    (output/'generated').mkdir(exist_ok=True)
    (output/'generated/dataset-inventory.json').write_bytes((generated/'dataset-inventory.json').read_bytes())
    print(json.dumps(inventory,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--record-date',required=True)
    args=parser.parse_args();datetime.date.fromisoformat(args.record_date)
    build(Path(__file__).resolve().parents[1],args.record_date)


if __name__=='__main__':main()
