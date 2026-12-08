import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const {makeSpeakerNotesParagraphs}=await import(process.env.PRESENTATION_HELPERS);
if(!process.argv[2]) throw new Error('Pass the build workspace containing source.pptx and build/.');
const root=path.resolve(process.argv[2]);
const repo=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../..');
const p=await PresentationFile.importPptx(await FileBlob.load(root+'/source.pptx'));
const s=p.slides.getItem(6), d=p.slides.getItem(10);
const ink='#1F2A44', ochre='#B7791F', gray='#6B7280';
function set(id,text,size=12,bold=false,color=ink,position){
 const x=p.resolve(id); x.text=text;
 x.text.style={typeface:'Calibri',fontSize:`${size}pt`,bold,color,alignment:'left',verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};
 if(position)x.position=position;return x;
}
function text(slide,name,value,x,y,w,h,size=12,bold=false,color=ink){
 return slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none'},text:{text:value,style:{typeface:'Calibri',fontSize:`${size}pt`,bold,color,alignment:'left',verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0}}});
}
set('sh/rqpwrihc','ILLUMINATION  ·  YU-SHU CHEN',10,true,ochre);
set('sh/6pgvidgr','Updated Results: Glare/Low Light',32,true);
for(const id of ['im/wjipgze1','im/xkr6p4fm','im/knipkzed','tb/bi5sfalw'])p.delete(id);
set('sh/fe9wvih8','Fine-tuned YOLO: 7 reviewed examples',13,true,ochre);
const values=[['Input','Found','Extra','S'],['Original','3/7','6','0.182'],['MSR','4/7','22','0.312'],['MSR + protection','4/7','10','0.288'],['Uformer (large)','3/7','4','0.212'],['Uformer + protection','4/7','6','0.203']];
const tb=s.tables.add({rows:6,columns:4,left:744,top:180,width:484.8,height:216,columnWidths:[242.8,82,74,86],values});
tb.styleOptions={headerRow:true,bandedRows:false};
tb.borders.assign({style:'solid',fill:'#FFFFFF',width:1});
tb.cells.block({row:0,column:0,rowCount:6,columnCount:4}).assign({margins:{left:7,right:7,top:6,bottom:4},textStyle:{typeface:'Calibri',fontSize:'11pt',color:ink,alignment:'left',verticalAlignment:'middle'}});
for(let r=0;r<6;r++){tb.rows[r].height=36;for(let c=0;c<4;c++){
 const cell=tb.getCell(r,c);cell.fill=r===0?ink:r%2===0?'#EFE8D9':'#FFFDFA';
 cell.text.style={typeface:'Calibri',fontSize:'11pt',bold:r===0||r===5,color:r===0?'#FFFFFF':ink,alignment:c===0?'left':'center'};
}}
text(s,'Broader check heading','Broader check: 17 reference balls',746.88,422,479,25,13,true,ochre);
text(s,'Broader check result','8/17 original → 9/17 protected Uformer',746.88,454,479,28,15,true);
text(s,'Broader check scope','Earlier 10 frames: both find 5/10.\n72 more images: boxes confirmed; comparison pending.',746.88,491,479,52,12);
set('sh/gfixonyt','Fixed YOLO11n: 1280 px, confidence ≥ 0.25, IoU ≥ 0.5.\nExtra = unmatched boxes. S = mean confidence × IoU; misses score 0. Selected development cases, not an independent test.',10,false,gray,{left:746.88,top:555,width:479.04,height:62});
set('sh/0n2dg7ex','Protected Uformer retains the original matches and adds one in these development cases. A broader improvement remains unconfirmed.',13,true);
// Reuse saved overlays without altering their pixels or drawing new detections.
const rows=[{key:'T01',title:'T01: ball beside flare',arms:['original','uformer_large','uformer_large_adapted'],names:['Original','Uformer (large)','Uformer + protection'],caps:['Missed (confidence 0.065)','Matched (0.662)','Matched (0.330)'],y:137},
{key:'T03',title:'T03: blurred ball against the building',arms:['original','msr','msr_adapted'],names:['Original','MSR','MSR + protection'],caps:['Missed (confidence 0.064)','Matched at threshold 0.25','Matched at threshold 0.25'],y:365}];
for(const row of rows){
 text(s,row.key+' heading',row.title,52.8,row.y,667.2,24,12,true);
 for(let i=0;i<3;i++){
  const x=52.8+i*225.6;
  text(s,`${row.key} ${i} label`,row.names[i],x,row.y+27,216,21,11,true);
  s.images.add({blob:new Uint8Array(await fs.readFile(repo+`/reports/final-presentation/illumination-update/assets/${row.key}-${row.arms[i]}-ball-overlay.png`)),contentType:'image/png',alt:`${row.key}: ${row.names[i]}. Cyan box is human reference; green box is a matched prediction.`,fit:'contain',position:{left:x,top:row.y+51,width:216,height:150}});
  text(s,`${row.key} ${i} result`,row.caps[i],x,row.y+204,216,20,10,false);
 }
}
text(s,'Overlay legend','Cyan: reference. Green: match. Red: unmatched or duplicate box. Same crop per row.',52.8,599,667.2,20,10,false,gray);
set('sh/43qdgz69','AI drafts have one human review, with no second review yet. Illumination covers 17 non-training frames. Another 72 originals have confirmed ball boxes; artifact flags and their preprocessing comparison are pending.',12,false,ink,{left:74.88,top:369.28,width:536.64,height:80});
set('sh/76dsfq5g','The earlier 10-frame validation has session, resolution and input-type shift. Illumination adds seven selected development examples. Deblurring’s 32 new validation frames share a session with training clips. No independent test set yet.',12,false,ink,{left:74.88,top:512.96,width:536.64,height:80});
set('sh/faxsjq5c','Glare and low light: limited detection gains',13,true);
set('sh/u9obql4r','Uformer reduces visible flare. Protected Uformer finds 9/17 balls versus 8/17 on originals, with no lost matches. The earlier ten frames give no extra recovery. MSR adds unmatched boxes. A separate low-light benefit remains untested.',12,false,ink,{left:679.68,top:225.6,width:536.64,height:80});
set('sh/qtg7ixkj','Glare: protected Uformer adds one match in 17 development frames. Motion blur: sharper images do not raise S. Contrast: colour CLAHE improves training S, without a confirmed gain after YOLO fine-tuning.',13,true);
const sources=['workspaces/illumination/experiments/reviewed-seven-finetuned-v1/{summary.csv,per-frame.csv,record.json,verification.json}', 'workspaces/illumination/experiments/reviewed-seventeen-finetuned-v1/{summary.csv,record.json,verification.json}', 'workspaces/illumination/experiments/broader100-review-v1/{chat-confirmation.json,confirmation-record.json}', 'workspaces/illumination/highlights.py; workspaces/illumination/configs/{uformer.yaml,uformer_adapted.yaml,msr_adapted.yaml}'];
s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[
'Yu-Shu Chen, about 70 seconds. We now have both MSR and Uformer running, plus a protected blend that keeps the brightest cores closer to the original image.',
'On the left are two reviewed examples. In T01, large-policy Uformer raises the ball confidence above our fixed detection threshold. In T03, MSR raises the confidence of a weak box that was already near the ball. These frames also have blur and background contrast issues, so this does not isolate glare as the cause.',
'Across seven reviewed frames, protected Uformer finds four balls instead of three, with no lost original matches. MSR also finds four, but its extra boxes rise from six to twenty-two. Protection reduces those extra boxes to ten.',
'In the broader seventeen-frame check, protected Uformer finds nine balls versus eight. The earlier ten frames add no further recovery. These are development results. We have seventy-two more images with confirmed boxes, but have not run that comparison yet.',
'Technical caveat: Uformer (large) changes scaling, stitching and residual handling together. The native-policy Uformer and resize-only control add no matches. Only T06 has confirmed local illumination impairment. Extra means unmatched predictions on the seven completely reviewed positive frames, not a negative-frame false-positive rate. S uses confidence times IoU, zero for misses; it can improve when confidence rises without adding a threshold match.'
],sources});
const oldNotes=d.speakerNotes.text;
d.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[oldNotes.replace('Glare and low light: [TBD].','Glare and low light: protected Uformer adds one match, from eight to nine out of seventeen development frames, and keeps all original matches. The earlier ten frames show no additional recovery, so this is a useful example, not evidence of a broad improvement. A separate low-light benefit remains untested.').replace('to be assigned · 55 s','To be assigned, about 70 seconds.'),
'Illumination evidence is selected and correlated, with one reviewer and no independent test. Seventy-two additional images have confirmed ball boxes, but their artifact flags and preprocessing comparison remain pending. Do not combine these with the deck’s dataset total without checking for overlap.'
],sources});
await (await PresentationFile.exportPptx(p)).save(root+'/build/authored.pptx');
for(const [n,slide] of [[7,s],[11,d]]){
 const png=await p.export({slide,format:'png',scale:1});await fs.writeFile(root+`/build/authored-${n}.png`,new Uint8Array(await png.arrayBuffer()));
}
await fs.writeFile(root+'/build/slide-content.json',JSON.stringify({values,rows,sources,notes7:s.speakerNotes.text,notes11:d.speakerNotes.text},null,2));
