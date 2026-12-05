"""Build the user-requested 90/10 session-grouped annotation draft and review UI.

Consumes the current self-contained proposal batch; never promotes AI labels.
uv run --frozen python scripts/build_annotation_seven.py
"""
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
import csv,hashlib,html,json,os,sys
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ece253.data import capture_path,load_captures
VERSION='seven100-v1'
OUT=ROOT/'output/annotations'/VERSION
ANNOTATIONS=ROOT/'data/annotations'/VERSION
FRAMES=ROOT/'data/frames'/VERSION

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,data):path.write_text(json.dumps(data,indent=2)+'\n')

def validate_source_videos(frames):
    # Released labels retain their historical paths; current manifests locate the same bytes.
    captures={row['video_id']:row for row in load_captures(ROOT)}
    for frame in {f['video_id']:f for f in frames}.values():
        source=captures[frame['video_id']]
        assert source['sha256']==frame['source_sha256']
        assert digest(capture_path(ROOT,source['path']))==frame['source_sha256']

def main():
    for folder in (OUT,ANNOTATIONS,FRAMES):folder.mkdir(parents=True,exist_ok=True)
    destination=ANNOTATIONS/'proposals.json'
    if destination.exists():
        existing=json.loads(destination.read_text())
        if any(f.get('objects') is not None or f.get('annotation_status')=='reviewed' for f in existing['frames']):
            raise RuntimeError('Refusing to overwrite human-reviewed annotations; create a new version.')
    doc=json.loads(destination.read_text())
    frames=doc['frames'];train=frames[:90];validation=frames[90:]
    assert len(frames)==100 and all(f['split']=='train' for f in train)
    assert len(validation)==10 and all(f['split']=='validation' for f in validation)
    byid={f['frame_id']:f for f in frames}
    reference_digest=digest(destination)
    provenance={**doc['provenance'],'annotation_proposals_sha256':reference_digest,
        'builder_sha256':digest(Path(__file__))}
    save(ANNOTATIONS/'train.json',{**doc,'frames':train})
    save(ANNOTATIONS/'validation.json',{**doc,'frames':validation})
    save(FRAMES/'frames.json',{'recipe':{'version':VERSION,'dataset_revision':doc['dataset_revision'],
        'selection':'90 training frames from one source session; 10 validation frames from a distinct session; seven recordings.',
        'provenance':provenance},'frames':[{k:f[k] for k in ('order','frame_id','video_id','frame_index','timestamp_seconds','width','height','path','sha256','source_path','source_sha256','session_id','split','source_domain','color_conversion')} for f in frames]})
    fields=['order','frame_id','video_id','frame_index','timestamp_seconds','width','height','path','sha256','source_path','source_sha256','session_id','split','source_domain','color_conversion','annotation_status']
    with (ROOT/'data/manifests/annotation-seven100-v1.csv').open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows({k:f[k] for k in fields} for f in frames)
    for f in frames:
        n=f['order']
        im=Image.open(ROOT/f['path']).convert('RGB');crop=f['review_crop_xyxy']
        raw=im.crop(crop).resize((360,320),Image.Resampling.NEAREST);boxed=raw.copy();d=ImageDraw.Draw(boxed)
        obj=f['proposed_objects'][0];b=obj['bbox_xyxy'];d.rectangle(((b[0]-crop[0])*2,(b[1]-crop[1])*2,(b[2]-crop[0])*2,(b[3]-crop[1])*2),outline='cyan',width=2)
        if obj['center_xy']:
            x,y=obj['center_xy'];x=(x-crop[0])*2;y=(y-crop[1])*2
            d.line((x-5,y,x+5,y),fill='#ff5588',width=2);d.line((x,y-5,x,y+5),fill='#ff5588',width=2)
        context=im.resize((480,270),Image.Resampling.LANCZOS);dc=ImageDraw.Draw(context);scale=480/f['width']
        dc.rectangle(tuple(v*scale for v in crop),outline='cyan',width=1)
        raw.save(OUT/f'{n:03}-raw.png');boxed.save(OUT/f'{n:03}-box.png');context.save(OUT/f'{n:03}-context.jpg',quality=94)
    style='body{font:16px system-ui;max-width:1260px;margin:32px auto;padding:0 20px;background:#10151c;color:#e8edf3}a{color:#79d4ff}article{border-top:1px solid #526170;padding:18px 0}.views{display:flex;gap:8px;flex-wrap:wrap}.views img{max-width:32%;height:auto}nav a{margin-right:16px}code{overflow-wrap:anywhere}.warning{background:#493c1e;padding:14px}'
    def page(title,body):return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'+title+'</title><style>'+style+'</style><body>'+body+'</body></html>'
    nav='<nav><a href="index.html">Overview</a>'+''.join(f'<a href="page-{p:02}.html">{(p-1)*10+1}–{p*10} ({"train" if p<=9 else "validation"})</a>' for p in range(1,11))+'</nav>'
    for p in range(1,11):
        role='TRAIN' if p<=9 else 'VALIDATION'
        body=f'<h1>{(p-1)*10+1}–{p*10} · {role}</h1>'+nav+'<p class="warning">AI visual annotation drafts. Human review pending. Split assignment does not make these labels approved ground truth.</p><p>Left: source context; middle: raw source crop; right: proposed complete visible-extent box (cyan) and approximate footprint center (pink, if recorded).</p>'
        for f in frames[(p-1)*10:p*10]:
            n=f['order'];source=os.path.relpath(ROOT/f['path'],OUT)
            body+=f'<article id="frame-{n:03}"><h2>{n:03} {f["frame_id"]} · {f["split"]} · {f["proposed_target_status"]}</h2><p>{f["width"]}×{f["height"]} native raster · {f["source_domain"]} · {f["session_id"]}</p><div class="views"><img src="{n:03}-context.jpg" alt="Source context"><img src="{n:03}-raw.png" alt="Raw source crop"><img src="{n:03}-box.png" alt="Proposed annotation"></div><p>{html.escape(f["review_note"])}</p><p><a href="{source}">Native source PNG</a> · <code>{html.escape(json.dumps(f["proposed_objects"]))}</code></p></article>'
        (OUT/f'page-{p:02}.html').write_text(page(f'{VERSION} {role} {p}',body+nav))
    counts=Counter(f['video_id'] for f in frames)
    rows=''.join(f'<tr><td>{key}</td><td>{count}</td><td>{byid[next(f["frame_id"] for f in frames if f["video_id"]==key)]["split"]}</td></tr>' for key,count in sorted(counts.items()))
    body='<h1>Seven-video annotation batch: 90 train / 10 validation</h1>'+nav
    body+='<p class="warning">100 AI visual annotation drafts; human confirmation remains pending for all labels. No detector was trained or evaluated by this preparation step.</p>'
    body+='<p>Frames 001–090: training, original four SDR recordings. Frames 091–100: validation, three new HLG recordings. The user confirmed these are two distinct recording sessions. No video or session crosses the split.</p><table><tr><th>Video</th><th>Frames</th><th>Split</th></tr>'+rows+'</table>'
    body+='<p>All retained frames have an identifiable ball proposal. Unresolved and severe player-overlap candidates are excluded from the selection, never converted into negative labels.</p><p>The validation set has only 10 selected frames from one session. Capture session, resolution and SDR/HLG domain differ together; report that limitation and keep a future final test set separate.</p>'
    for name in ('proposals.json','train.json','validation.json'):
        body+=f'<p><a href="{os.path.relpath(ANNOTATIONS/name,OUT)}">{name}</a></p>'
    body+=f'<p><a href="{os.path.relpath(ROOT/"docs/annotation-hlg-policy.md",OUT)}">Fixed HLG conversion policy</a> · <a href="validation.json">Package validation checks</a></p>'
    (OUT/'index.html').write_text(page(VERSION+' annotation review',body))
    # All new final raw/overlay pairs on two compact sheets for visual verification.
    for half in range(2):
        sheet=Image.new('RGB',(720,5*350),'white');d=ImageDraw.Draw(sheet)
        for k,f in enumerate(validation[half*5:half*5+5]):
            n=f['order'];y=k*350;d.text((5,y+3),f'{n:03} {f["frame_id"]} VALIDATION',fill='black')
            for j,kind in enumerate(('raw','box')):sheet.paste(Image.open(OUT/f'{n:03}-{kind}.png'),(360*j,y+25))
        sheet.save(OUT/f'validation-review-{half+1}.jpg',quality=96)
    assert len(frames)==len(byid)==100
    assert len({f['sha256'] for f in frames})==100
    assert {f['video_id'] for f in train}.isdisjoint(f['video_id'] for f in validation)
    assert {f['session_id'] for f in train}.isdisjoint(f['session_id'] for f in validation)
    for f in frames:
        assert digest(ROOT/f['path'])==f['sha256']
        with Image.open(ROOT/f['path']) as im:assert im.size==(f['width'],f['height'])
        assert f['objects'] is None and f['annotation_status']=='unreviewed'
        assert f['proposed_objects'] and not f['eligible_for_training']
        for obj in f['proposed_objects']:
            l,t,r,b=obj['bbox_xyxy'];assert 0<=l<r<=f['width'] and 0<=t<b<=f['height']
            if obj['center_xy']:x,y=obj['center_xy'];assert l<=x<=r and t<=y<=b
    validate_source_videos(frames)
    class Links(HTMLParser):
        def handle_starttag(self,tag,attrs):
            for key,value in attrs:
                if key in ('href','src') and value and not value.startswith(('#','http','data:')):assert (OUT/value.split('#')[0]).exists(),value
    report={'frames':100,'train':90,'validation':10,'counts_by_video':dict(counts),
        'visible_ball_proposal_frames':100,'unresolved_in_selected_batch':0,
        'visibility_counts':dict(Counter(f['proposed_target_status'] for f in frames)),
        'human_reviewed_frames':sum(f['annotation_status']=='reviewed' for f in frames),
        'no_video_overlap':True,'no_session_overlap':True,'unique_native_frame_hashes':100,
        'source_video_hashes_verified':7,'annotation_reference_unchanged':digest(destination)==reference_digest,
        'all_html_links_resolve':False,'input_domain_confounded_with_split':True}
    save(OUT/'validation.json',report)
    for file in OUT.glob('*.html'):Links().feed(file.read_text())
    report['all_html_links_resolve']=True
    save(OUT/'validation.json',report)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
