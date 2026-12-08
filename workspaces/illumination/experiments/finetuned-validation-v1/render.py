"""Render saved detections and evaluation-only reference crops; never runs models."""
from pathlib import Path
import csv,html,json,math,sys
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw
from ece253.evaluation import match_frame
from ece253.data import sha256
HERE=Path(__file__).resolve().parent


def main():
    record=json.loads((HERE/'record.json').read_text());output=ROOT/record['run_root'];threshold=record['threshold']['value']
    labels={f['frame_id']:f for f in json.loads((ROOT/'data/annotations/seven100-v1-review1/labels.json').read_text())['frames']}
    with (HERE/'summary.csv').open() as f:summary=list(csv.DictReader(f))
    with (HERE/'per-frame.csv').open() as f:details={(r['arm'],r['frame_id']):r for r in csv.DictReader(f)}
    arms=[r['arm'] for r in summary];frames=list(record['input_frames'])
    predictions={arm:{r['frame_id']:r for r in json.loads((output/arm/'predictions.json').read_text())['frames']} for arm in arms}
    cards=[]
    for frame_id in frames:
        lab=labels[frame_id];ref=lab['objects'][0]['bbox_xyxy'];width,height=lab['width'],lab['height']
        crop=(max(0,math.floor(ref[0])-80),max(0,math.floor(ref[1])-80),min(width,math.ceil(ref[2])+80),min(height,math.ceil(ref[3])+80))
        cells=[]
        for arm in arms:
            pred=predictions[arm][frame_id];_,matches=match_frame(pred['boxes_xyxy'],pred['confidence'],[ref],min_confidence=threshold)
            hit_ids={i for i,_,_ in matches}
            with Image.open(output/arm/f'{frame_id}.png') as source:image=source.convert('RGB')
            draw=ImageDraw.Draw(image);draw.rectangle(ref,outline='#00e5ff',width=3)
            for i,(box,confidence) in enumerate(zip(pred['boxes_xyxy'],pred['confidence'])):
                if confidence<threshold:continue
                color='#52ef6e' if i in hit_ids else '#ff726f';draw.rectangle(box,outline=color,width=2)
                draw.text((max(0,box[0]),max(0,box[1]-14)),f'{confidence:.3f}',fill=color)
            overlay=output/'overlays'/arm/f'{frame_id}.jpg';overlay.parent.mkdir(parents=True,exist_ok=True);image.save(overlay,quality=92)
            cropped=output/'crops'/arm/f'{frame_id}.png';cropped.parent.mkdir(parents=True,exist_ok=True);image.crop(crop).save(cropped)
            d=details[arm,frame_id];found='found' if d['matched_at_threshold']=='1' else 'missed'
            cells.append(f'<figure><figcaption>{html.escape(arm)} · {found}<br>reference-matching confidence {float(d["best_reference_confidence"]):.3f}</figcaption><a href="overlays/{arm}/{frame_id}.jpg"><img src="crops/{arm}/{frame_id}.png" alt="Evaluation-only reference crop"></a></figure>')
        cards.append(f'<h3>{html.escape(frame_id)}</h3><div class="frames">'+''.join(cells)+'</div>')
    rows=[]
    for r in summary:
        rows.append('<tr>'+''.join(f'<td>{html.escape(v)}</td>' for v in [r['arm'],f"{r['matched']}/{r['balls']}",f"{float(r['recall']):.0%}",r['ap50'],r['S'],r['delta_S'],r['kept'],f"+{r['gained_vs_original']} / −{r['lost_vs_original']}"] )+'</tr>')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Illumination — paired YOLO validation</title>
<style>body{font:16px system-ui;margin:24px;background:#f3f1ec;color:#18253a}main{max-width:1700px;margin:auto}p{line-height:1.55}table{border-collapse:collapse;background:white;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}.frames{display:grid;grid-template-columns:repeat(5,minmax(180px,1fr));gap:10px;overflow:auto}figure{margin:0;background:white;padding:10px;border-radius:6px}figcaption{font-size:14px;line-height:1.4;margin-bottom:8px}img{width:100%;height:auto}a{color:#22599e}</style>
<main><h1>Illumination preprocessing with the fine-tuned YOLO11n</h1>
<p>Ten reviewed validation frames from one visit. Same fine-tuned YOLO11n, single ball class 0 (item), image size 1280, NMS IoU 0.7, confidence floor 0.05 and detector CPU for every arm. Operating threshold: THRESHOLD, fixed in the existing fine-tuning plan before its validation results. The processing images are byte-identical to the earlier pretrained-model comparison.</p>
<table><thead><tr><th>Arm</th><th>Found</th><th>Recall</th><th>AP50</th><th>Score S</th><th>ΔS</th><th>Kept boxes</th><th>Gained / lost</th></tr></thead><tbody>ROWS</tbody></table>
<p>S is mean best reference-matching confidence × IoU across all ten frames, with zero for a miss. AP50 uses the full confidence-floor prediction list; recall uses the frozen operating threshold.</p>
<p>This is exploratory: one ball changes recall by ten percentage points, neighboring frames are correlated, and the labels cover one selected ball per image. Unmatched boxes may include unlabelled real balls. No processing settings were tuned after seeing validation. The model was trained on the 90 original training frames. This small validation set has already been used in development comparisons; these results do not establish performance on an independent final test or the unlabelled new sessions.</p>
<h2>Every frame, paired across all arms</h2><p>Cyan = reviewed reference; green = prediction matched at IoU ≥ 0.5; red = unmatched prediction at the frozen threshold. These native-coordinate crops are generated after scoring for inspection only. No reference boxes or crops were supplied to preprocessing or YOLO. Click a crop for the full-frame detection overlay. Overlays are JPEG viewing copies; metrics use the retained lossless processed PNGs.</p>CARDS
<p>Compact metrics and the checksum-recorded run manifest are in the experiment directory; full per-arm code/model/runtime provenance is retained in each run.json and predictions.json.</p></main></html>'''
    (output/'index.html').write_text(page.replace('THRESHOLD',f'{threshold:.8f}').replace('ROWS',''.join(rows)).replace('CARDS',''.join(cards)))
    print(output/'index.html')


if __name__=='__main__':main()
