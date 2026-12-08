"""Build original-image review UI; only explicit human actions create reviews."""
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ece253.data import sha256

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent


def main():
    record = json.loads((HERE / 'record.json').read_text())
    selection = json.loads((HERE / 'selection.json').read_text())
    assert record['selection_sha256'] == sha256(HERE / 'selection.json')
    output = ROOT / record['run_root']
    assert sha256(output / 'original/run.json') == record['run_json_sha256']
    assert sha256(output / 'original/predictions.json') == record['predictions_sha256']
    assets = output / 'review-assets'
    assets.mkdir(exist_ok=True)
    rows = []
    sheet = Image.new('RGB', (2000, 1280), '#f3f1ec')
    drawing = ImageDraw.Draw(sheet)
    for i, item in enumerate(selection['frames']):
        frame, key = item['frame'], item['review_id']
        source = ROOT / frame['path']
        assert sha256(source) == frame['sha256']
        image = Image.open(source).convert('RGB')
        assert image.size == (frame['width'], frame['height'])
        preview = image.copy(); preview.thumbnail((490, 275)); preview.save(assets / f'{key}-context.jpg', quality=94)
        x, y = i % 4 * 500, i // 4 * 320
        sheet.paste(preview, (x, y + 32)); drawing.text((x + 5, y + 6), f"{key} {frame['frame_id']}", fill='#18253a', font=ImageFont.load_default(size=18))
        rows.append({**item, 'image_url': os.path.relpath(source, output),
                     'proposed_artifact_regions': [{'bbox_xyxy': item['inspection_roi_xyxy'], 'label': 'spectral_flare'}] if item['proposed_role'] == 'spectral_flare_distraction' else []})
    sheet.save(output / 'overview.jpg', quality=95)
    data = {'selection_sha256': record['selection_sha256'], 'version': selection['version'], 'frames': rows}
    template = r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Illumination review · 16 originals</title>
<style>body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1450px;margin:auto}p{line-height:1.5}button,select,input,textarea{font:inherit}button,select{padding:7px;margin:3px}input{padding:6px}textarea{width:98%;height:95px;font:14px monospace}canvas{display:block;max-width:100%;height:auto;background:#172332;touch-action:none;cursor:crosshair}.views{display:grid;grid-template-columns:1.5fr 1fr;gap:15px}.panel{padding:15px;background:white;border-radius:8px}.controls{display:flex;flex-wrap:wrap;align-items:center;gap:10px}label{display:inline-block;margin:6px}a{color:#215ba1}.warning{background:#eee2bd;padding:12px;border-radius:7px}#message{white-space:pre-line;color:#96361d}.status{font-weight:650}</style>
<main><h1>Illumination examples: human review</h1><p>16 original frames · 16 source clips · three visits. No restoration output is shown. Cyan shapes are AI proposals and remain unreviewed until you explicitly confirm/edit them. Two session-001 examples were used on the detector training side; all original session splits remain unchanged.</p>
<div class="controls"><label>Reviewer <input id="reviewer" placeholder="Your name"></label><button id="previous">Previous</button><select id="frame"></select><button id="next">Next</button><span id="progress"></span><button id="export">Export review JSON</button><label>Restore exported review <input id="import" type="file" accept="application/json"></label></div>
<p class="warning">Review the ball or complete visible streak in native coordinates. Use the detail view for small targets. The selected-reference scope does not imply every other ball is labeled. An ambiguous frame can be excluded; an artifact-only review does not create ball labels or a negative image. Existing proposals never become approved labels automatically.</p>
<h2 id="title"></h2><p id="metadata"></p><p id="note"></p><p id="prior"></p>
<div class="controls"><label><input type="checkbox" id="proposals" checked> Show AI proposals</label><label>Draw <select id="draw-mode"><option value="ball">Ball/streak box</option><option value="artifact">Artifact region</option><option value="detail">Choose detail area</option></select></label><button id="accept-proposals">Copy proposed boxes into editable draft</button><button id="clear-balls">Clear ball boxes</button><button id="clear-artifacts">Clear artifact regions</button><button id="reset-detail">Reset detail view</button></div>
<div class="views"><div class="panel"><b>Full original</b><canvas id="full"></canvas><p><a id="native" target="_blank">Open native source</a></p></div><div class="panel"><b>Native-coordinate detail</b><canvas id="detail"></canvas><p id="crop-info"></p></div></div>
<div class="panel"><div class="controls"><label>Ball review <select id="ball-state"><option value="not_assessed">Artifact-only / ball not assessed</option><option value="visible">Reference ball is visible</option><option value="ambiguous">Ball not reliably locatable — exclude</option><option value="absent">Confirmed ball-absent whole frame</option></select></label><label><input type="checkbox" id="complete">I checked the complete frame for ball absence/all-ball coverage</label></div>
<label>Glare/haze in the image <select id="illumination_glare"><option value="">Unreviewed</option><option value="true">Yes</option><option value="false">No</option></select></label>
<label>Reference-ball motion blur <select id="motion_blur"><option value="">Unreviewed</option><option value="true">Yes</option><option value="false">No</option></select></label>
<label>Reference/background similarity <select id="background_similarity"><option value="">Unreviewed</option><option value="true">Yes</option><option value="false">No</option></select></label>
<label>Local illumination limits this ball <select id="local-impairment"><option value="">Unreviewed / not applicable</option><option value="true">Yes</option><option value="false">No</option></select></label>
<p>Editable ball/streak boxes (JSON, native pixels):</p><textarea id="objects"></textarea><p>Editable artifact regions (JSON, native pixels):</p><textarea id="artifacts"></textarea>
<label>Review note <input id="review-note" style="width:75%"></label><p><label><input type="checkbox" id="attest">I personally checked this original image and the review fields.</label></p><button id="save">Save this frame as reviewed</button><button id="draft">Save draft only</button><span id="status" class="status"></span><p id="message"></p></div>
<p>Work is saved locally when the browser permits it. Export the JSON before closing. Exporting untouched proposals leaves them unreviewed. A later validation/import step checks this selection identity, reviewer, scope and native geometry before accepting any human labels. The batch is not assigned to an evaluation split by this page.</p></main>
<script>
const batch=DATA, frames=batch.frames, $=id=>document.getElementById(id), clone=x=>JSON.parse(JSON.stringify(x));
const key='ece253-review-'+batch.selection_sha256;let state={},index=0,image=new Image(),drag=null,viewCrop=null;
try{state=JSON.parse(localStorage.getItem(key)||'{}');}catch(e){}
function fresh(){return {ball_state:'not_assessed',objects:[],artifact_regions:[],issues:{illumination_glare:null,motion_blur:null,background_similarity:null},local_illumination_impairment:null,complete_frame_checked:false,annotation_status:'unreviewed',reviewer:null,review_date:null,human_attestation:false,note:''};}
function value(){return state[frames[index].review_id]||fresh();}
function booleanValue(id){return $(id).value===''?null:$(id).value==='true';}
function persist(){try{localStorage.setItem(key,JSON.stringify(state));}catch(e){$('message').textContent='Local save unavailable. Export the JSON to retain your work.';}progress();}
function progress(){let complete=Object.values(state).filter(r=>r.human_attestation&&r.annotation_status!=='unreviewed').length;$('progress').textContent=complete+' / '+frames.length+' explicitly reviewed';}
function boxes(list){const f=frames[index].frame;if(!Array.isArray(list))throw Error('Boxes must be a JSON list.');for(const o of list){const b=o.bbox_xyxy;if(!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||!(0<=b[0]&&b[0]<b[2]&&b[2]<=f.width&&0<=b[1]&&b[1]<b[3]&&b[3]<=f.height))throw Error('A box is outside native coordinates or has no area.');if(o.center_xy&&(!Array.isArray(o.center_xy)||o.center_xy.length!==2||!o.center_xy.every(Number.isFinite)||!(b[0]<=o.center_xy[0]&&o.center_xy[0]<=b[2]&&b[1]<=o.center_xy[1]&&o.center_xy[1]<=b[3])))throw Error('A center lies outside its box.');}return list;}
function gather(reviewed){let r=fresh();r.ball_state=$('ball-state').value;r.objects=boxes(JSON.parse($('objects').value));r.artifact_regions=boxes(JSON.parse($('artifacts').value));for(const name of Object.keys(r.issues))r.issues[name]=booleanValue(name);r.local_illumination_impairment=booleanValue('local-impairment');r.complete_frame_checked=$('complete').checked;r.note=$('review-note').value;
 if(reviewed){if(!$('reviewer').value.trim()||!$('attest').checked)throw Error('Enter your name and confirm personal review.');if(r.issues.illumination_glare===null)throw Error('Review the glare/haze field.');if(r.ball_state==='visible'&&(!r.objects.length||r.issues.motion_blur===null||r.issues.background_similarity===null))throw Error('A visible reference needs a box and reviewed blur/background fields.');if(r.ball_state==='absent'&&(!r.complete_frame_checked||r.objects.length))throw Error('Ball absence requires full-frame confirmation and no ball boxes.');if(['not_assessed','ambiguous'].includes(r.ball_state))r.objects=null;r.annotation_status=r.ball_state==='not_assessed'?'artifact_reviewed':r.ball_state==='ambiguous'?'human_reviewed_excluded':'human_reviewed';r.reviewer=$('reviewer').value.trim();r.review_date=new Date().toISOString();r.human_attestation=true;}return r;}
function save(reviewed){try{state[frames[index].review_id]=gather(reviewed);persist();$('status').textContent=value().annotation_status;$('message').textContent=reviewed?'Saved explicit human review.':'Saved unreviewed draft.';paint();}catch(e){$('message').textContent=e.message;}}
function keepDraft(){const draft=gather(false),old=value(),keys=['ball_state','objects','artifact_regions','issues','local_illumination_impairment','complete_frame_checked','note'];if(keys.some(k=>JSON.stringify(draft[k])!==JSON.stringify((k==='objects'||k==='artifact_regions')?(old[k]||[]):old[k]))){state[frames[index].review_id]=draft;persist();}}
function paintOne(canvas,crop){const w=crop[2]-crop[0],h=crop[3]-crop[1];const ratio=canvas.id==='full'?Math.min(1,1000/w):Math.min(650/w,800/h);canvas.width=Math.max(1,Math.round(w*ratio));canvas.height=Math.max(1,Math.round(h*ratio));const ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=canvas.id==='full';ctx.drawImage(image,...[crop[0],crop[1],w,h],0,0,canvas.width,canvas.height);canvas._crop=crop;
 const scale=canvas.width/w;function outline(list,color){ctx.strokeStyle=color;ctx.lineWidth=2;for(const o of list||[]){const b=o.bbox_xyxy;ctx.strokeRect((b[0]-crop[0])*scale,(b[1]-crop[1])*scale,(b[2]-b[0])*scale,(b[3]-b[1])*scale);}}
 if($('proposals').checked){outline(frames[index].proposed_objects,'#00c5ed');outline(frames[index].proposed_artifact_regions,'#ffa000');}try{outline(JSON.parse($('objects').value),'#24f067');outline(JSON.parse($('artifacts').value),'#ec62d4');}catch(e){}
}
function paint(){if(!image.complete||!image.naturalWidth)return;const f=frames[index];paintOne($('full'),[0,0,f.frame.width,f.frame.height]);paintOne($('detail'),viewCrop||f.review_crop_xyxy);$('crop-info').textContent='Detail coordinates: '+(viewCrop||f.review_crop_xyxy).join(', ');}
function show(){const f=frames[index],r=value();viewCrop=clone(f.review_crop_xyxy);$('frame').value=index;$('title').textContent=f.review_id+' · '+f.frame.frame_id;$('metadata').textContent=f.frame.session_id+' · '+f.frame.source_domain+' · '+f.frame.width+' × '+f.frame.height+' · source split '+f.frame.split+' · proposed role: '+f.proposed_role;$('note').textContent=f.note;$('prior').textContent=f.detector_training_session?'Training-session example: not independent of the detector. Prior reviewed ball box is shown only as a proposal for this new batch.':'';$('native').href=f.image_url;$('crop-info').textContent='Detail coordinates: '+f.review_crop_xyxy.join(', ');$('ball-state').value=r.ball_state;$('objects').value=JSON.stringify(r.objects||[],null,2);$('artifacts').value=JSON.stringify(r.artifact_regions||[],null,2);for(const n of Object.keys(r.issues))$(n).value=r.issues[n]===null?'':String(r.issues[n]);$('local-impairment').value=r.local_illumination_impairment===null?'':String(r.local_illumination_impairment);$('complete').checked=r.complete_frame_checked;$('review-note').value=r.note;$('attest').checked=false;$('status').textContent=r.annotation_status;$('message').textContent='';image=new Image();image.onload=paint;image.src=f.image_url;progress();}
for(let i=0;i<frames.length;i++){let o=document.createElement('option');o.value=i;o.textContent=frames[i].review_id+' '+frames[i].frame.frame_id;$('frame').append(o);}
$('frame').onchange=()=>{try{const next=Number($('frame').value);keepDraft();index=next;show();}catch(e){$('frame').value=index;$('message').textContent=e.message;}};$('previous').onclick=()=>{try{keepDraft();index=Math.max(0,index-1);show();}catch(e){$('message').textContent=e.message;}};$('next').onclick=()=>{try{keepDraft();index=Math.min(frames.length-1,index+1);show();}catch(e){$('message').textContent=e.message;}};$('proposals').onchange=paint;$('objects').onchange=paint;$('artifacts').onchange=paint;
$('accept-proposals').onclick=()=>{$('objects').value=JSON.stringify(frames[index].proposed_objects,null,2);$('artifacts').value=JSON.stringify(frames[index].proposed_artifact_regions,null,2);$('message').textContent='Copied into draft only. Review/edit before saving as reviewed.';paint();};$('clear-balls').onclick=()=>{$('objects').value='[]';paint();};$('clear-artifacts').onclick=()=>{$('artifacts').value='[]';paint();};$('save').onclick=()=>save(true);$('draft').onclick=()=>save(false);
$('reset-detail').onclick=()=>{viewCrop=clone(frames[index].review_crop_xyxy);paint();};
function coordinate(e,c){const r=c.getBoundingClientRect(),b=c._crop;return [Math.max(b[0],Math.min(b[2],b[0]+(e.clientX-r.left)/r.width*(b[2]-b[0]))),Math.max(b[1],Math.min(b[3],b[1]+(e.clientY-r.top)/r.height*(b[3]-b[1])))];}
for(const c of [$('full'),$('detail')]){c.onpointerdown=e=>{drag={canvas:c,start:coordinate(e,c)};c.setPointerCapture(e.pointerId);};c.onpointerup=e=>{if(!drag||drag.canvas!==c)return;const end=coordinate(e,c),b=[Math.floor(Math.min(drag.start[0],end[0])),Math.floor(Math.min(drag.start[1],end[1])),Math.ceil(Math.max(drag.start[0],end[0])),Math.ceil(Math.max(drag.start[1],end[1]))];drag=null;if(b[2]<=b[0]||b[3]<=b[1])return;if($('draw-mode').value==='detail'){viewCrop=b;paint();return;}const field=$('draw-mode').value==='ball'?'objects':'artifacts';try{let list=JSON.parse($(field).value);list.push(field==='objects'?{bbox_xyxy:b,center_xy:[(b[0]+b[2])/2,(b[1]+b[3])/2],visibility:'visible',blur_length_px:null,blur_angle_degrees:null}:{bbox_xyxy:b,label:'illumination_glare'});$(field).value=JSON.stringify(list,null,2);paint();}catch(err){$('message').textContent=err.message;}};}
$('export').onclick=()=>{try{keepDraft();const doc={version:batch.version,selection_sha256:batch.selection_sha256,exported_at:new Date().toISOString(),label_scope:'selected_reference_unless_complete_frame_checked',accuracy_metrics_computed:false,frames:frames.map(f=>({review_id:f.review_id,frame_id:f.frame.frame_id,sha256:f.frame.sha256,width:f.frame.width,height:f.frame.height,session_id:f.frame.session_id,source_split:f.frame.split,...clone(state[f.review_id]||fresh())}))};const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}));a.download='illumination-review-v1-human-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}catch(e){$('message').textContent=e.message;}};
$('import').onchange=async e=>{try{const d=JSON.parse(await e.target.files[0].text());if(d.selection_sha256!==batch.selection_sha256)throw Error('Review belongs to a different selection.');for(const r of d.frames){if(!frames.some(f=>f.review_id===r.review_id&&f.frame.sha256===r.sha256))throw Error('Unknown review frame.');state[r.review_id]=r;}persist();show();}catch(err){$('message').textContent=err.message;}};
if(typeof location!=='undefined'&&location.hash){const requested=decodeURIComponent(location.hash.slice(1)),found=frames.findIndex(f=>f.frame.frame_id===requested);if(found>=0)index=found;}show();
</script></html>'''
    (output / 'index.html').write_text(template.replace('DATA', json.dumps(data).replace('<', '\\u003c')))
    validation = {'status': 'prepared; zero human approvals created by builder', 'frames': 16, 'source_hashes_verified': True,
                  'selection_sha256': record['selection_sha256'], 'builder_sha256': sha256(Path(__file__)),
                  'html_sha256': sha256(output / 'index.html'), 'reviewed_frames': 0}
    (HERE / 'page-record.json').write_text(json.dumps(validation, indent=2) + '\n')
    print(output / 'index.html')


if __name__ == '__main__':
    main()
