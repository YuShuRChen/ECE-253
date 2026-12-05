"""Build an offline frame browser from a completed archive manifest."""
from pathlib import Path
import html
import json
import os


def build_frame_browser(root, manifest_path):
    root, manifest_path = Path(root).resolve(), Path(manifest_path).resolve()
    archive = json.loads(manifest_path.read_text())
    if archive.get('status') != 'complete':
        raise ValueError('Only completed frame archives can be browsed')
    frames = archive['frames']
    output = manifest_path.parent / 'index.html'
    records = []
    for frame in frames:
        image = root / frame['path']
        if not image.is_file():
            raise ValueError(f'Missing archived image: {image}')
        records.append({k: frame[k] for k in ['frame_id', 'video_id', 'session_id', 'frame_index',
                                             'timestamp_seconds', 'width', 'height', 'source_domain',
                                             'color_conversion', 'split']})
        records[-1].update(image=os.path.relpath(image, output.parent),
                           video=os.path.relpath(root / 'data' / frame['source_path'], output.parent))
    name = archive['recipe']['config']['version']
    data = json.dumps(records, separators=(',', ':')).replace('<', '\\u003c')
    template = r'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Frame archive — TITLE</title>
<style>
body{margin:0;background:#f3f1ec;color:#18253a;font:16px system-ui,sans-serif}header,main{max-width:1400px;margin:auto;padding:20px}
h1{margin:0 0 8px}p{margin:8px 0;color:#536074}.controls{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
select,button,input{font:inherit}select,button{padding:8px;border:1px solid #bac2ca;border-radius:6px;background:white}
button{cursor:pointer}input[type=range]{width:min(650px,80vw)}figure{margin:20px 0;background:#152033;border-radius:8px;padding:8px}
img{display:block;max-width:100%;max-height:72vh;object-fit:contain;margin:auto}#metadata{white-space:pre-line;line-height:1.65}
a{color:#22599e}.badge{display:inline-block;background:#e4e9ed;padding:5px 10px;border-radius:6px;font-size:14px}
</style>
<header><h1>All-frame archive · TITLE</h1><p>COUNT frames · VIDEOS source videos · SESSIONS recording visits. No sampling or artifact filtering.</p>
<span class="badge">Unreviewed · artifact tags and ball labels are unassigned</span>
<p>This browser displays saved native-resolution RGB views. HLG footage uses the fixed conversion recorded below. Original videos retain their original precision.</p></header>
<main><div class="controls"><label>Source clip <select id="clip"></select></label><button id="prev">Previous</button><button id="next">Next</button>
<label>Frame <input type="number" min="0" id="number" style="width:90px"></label><span id="position"></span></div>
<p><input id="slider" type="range" min="0" value="0" aria-label="Frame within clip"> Use left/right arrow keys to step through every frame.</p>
<figure><img id="image" alt="Decoded source video frame"></figure><div id="metadata"></div>
<p><a id="native" target="_blank">Open full-resolution image</a> · <a id="video">Open original video</a> · <a href="frames.json">Frame manifest</a></p>
<p>Source-session split boundaries are retained. Sessions 003 and 004 remain unassigned. The earlier 100-frame labeled batch is separate.</p></main>
<script>
const frames=DATA, groups=new Map();
for(const f of frames){const key=f.session_id+' / '+f.video_id;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(f);}
const select=document.querySelector('#clip'),slider=document.querySelector('#slider'),number=document.querySelector('#number');
for(const [key,rows] of groups){const option=document.createElement('option');option.value=key;option.textContent=key+' ('+rows.length+' frames)';select.append(option);}
let rows=[], index=0;
function show(i){index=Math.max(0,Math.min(rows.length-1,Number(i)||0));const f=rows[index];slider.value=index;number.value=index;number.max=rows.length-1;
document.querySelector('#image').src=f.image;document.querySelector('#image').alt=f.frame_id;
document.querySelector('#position').textContent=(index+1)+' / '+rows.length;
document.querySelector('#metadata').textContent=f.frame_id+'\nSource timestamp: '+f.timestamp_seconds.toFixed(6)+' s · '+f.width+' × '+f.height+' pixels\n'+f.source_domain+' · '+f.color_conversion+'\nSession: '+f.session_id+' · source-session split: '+f.split;
document.querySelector('#native').href=f.image;document.querySelector('#video').href=f.video;
document.querySelector('#prev').disabled=index===0;document.querySelector('#next').disabled=index===rows.length-1;}
function choose(){rows=groups.get(select.value);slider.max=rows.length-1;show(0);}
select.onchange=choose;slider.oninput=()=>show(slider.value);number.onchange=()=>show(number.value);
document.querySelector('#prev').onclick=()=>show(index-1);document.querySelector('#next').onclick=()=>show(index+1);
document.addEventListener('keydown',e=>{if(['INPUT','SELECT'].includes(e.target.tagName))return;if(e.key==='ArrowLeft'){e.preventDefault();show(index-1);}if(e.key==='ArrowRight'){e.preventDefault();show(index+1);}});choose();
</script></html>'''
    output.write_text(template.replace('TITLE', html.escape(name)).replace('COUNT', str(len(frames)))
                      .replace('VIDEOS', str(len({r['video_id'] for r in frames})))
                      .replace('SESSIONS', str(len({r['session_id'] for r in frames}))).replace('DATA', data))
    return output
