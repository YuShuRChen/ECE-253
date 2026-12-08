import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const {importRuntimeModule}=await import(path.join(path.dirname(process.env.PRESENTATION_HELPERS),'runtime_helpers.mjs'));
const {FileBlob,PresentationFile}=await importRuntimeModule('@oai/artifact-tool');
const {makeSpeakerNotesParagraphs}=await import(process.env.PRESENTATION_HELPERS);
if(!process.argv[2])throw new Error('Pass a workspace containing source.pptx and build/.');
const root=path.resolve(process.argv[2]);
const here=path.dirname(fileURLToPath(import.meta.url));
const content=JSON.parse(await fs.readFile(here+'/slide-content.json','utf8'));
const p=await PresentationFile.importPptx(await FileBlob.load(root+'/source.pptx'));
const inspected=await p.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.name','elements.kind','elements.text']});
const records=inspected.records;
const seven=records.find(x=>x.index===6),eleven=records.find(x=>x.elements.some(e=>e.text==='Discussion and Limitations'));
if(!eleven)throw new Error('Discussion slide missing');
const s=p.slides.getItem(6),d=p.slides.getItem(eleven.index);
const ink='#1F2A44',ochre='#B7791F',gray='#6B7280';
function set(record,name,value,size=12,bold=false,color=ink,position){
 const id=record.elements.find(x=>x.name===name)?.id;if(!id)throw new Error('Missing shape '+name);
 const x=p.resolve(id);x.text=value;
 x.text.style={typeface:'Calibri',fontSize:`${size}pt`,bold,color,alignment:'left',verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};
 if(position)x.position=position;return x;
}
function text(name,value,x,y,w,h,size=12,bold=false,color=ink){
 return s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none'},text:{text:value,style:{typeface:'Calibri',fontSize:`${size}pt`,bold,color,alignment:'left',verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0}}});
}
// Keep the imported template, footer and callout backgrounds anchored.
const keep=new Set(['Rectangle 1','TextBox 2','TextBox 5','TextBox 8','TextBox 11','Rounded Rectangle 12','Rectangle 13','TextBox 14','TextBox 35']);
for(const el of seven.elements)if(!keep.has(el.name))p.delete(el.id);
set(seven,'TextBox 2','ILLUMINATION  ·  YU-SHU CHEN',10,true,ochre);
set(seven,'TextBox 5','Updated Results: Glare/Low Light',32,true);
set(seven,'TextBox 8',content.right_heading,13,true,ochre);
const values=content.values;
const tb=s.tables.add({rows:values.length,columns:5,left:744,top:180,width:484.8,height:231,columnWidths:[203,77,90,58,56.8],values});
tb.styleOptions={headerRow:true,bandedRows:false};tb.borders.assign({style:'solid',fill:'#FFFFFF',width:1});
tb.cells.block({row:0,column:0,rowCount:values.length,columnCount:5}).assign({margins:{left:5,right:5,top:5,bottom:4},textStyle:{typeface:'Calibri',fontSize:'11.5pt',color:ink,alignment:'left',verticalAlignment:'middle'}});
for(let r=0;r<values.length;r++){tb.rows[r].height=33;for(let c=0;c<5;c++){
 const cell=tb.getCell(r,c);cell.fill=r===0?ink:r%2===0?'#EFE8D9':'#FFFDFA';
 cell.text.style={typeface:'Calibri',fontSize:'11.5pt',bold:r===0||r===5,color:r===0?'#FFFFFF':ink,alignment:c===0?'left':'center'};
}}
text('Study heading',content.study_heading,746.88,435,479.04,26,13,true,ochre);
text('Study scope',content.study_lines,746.88,468,479.04,74,12);
set(seven,'TextBox 11',content.footnote,10,false,gray,{left:746.88,top:552,width:479.04,height:64});
set(seven,'TextBox 14',content.takeaway,13,true);
if(content.mixed_examples){
 const row=content.rows[0],g=content.ground_comparison;
 text('Recovery example heading','B090: target recovery with fine-tuned YOLO',52.8,137,667.2,24,12,true);
 for(let i=0;i<3;i++){
  const x=52.8+i*225.6;
  text('Recovery example label '+i,row.labels[i],x,164,216,21,11,true);
  s.images.add({blob:new Uint8Array(await fs.readFile(here+'/'+row.images[i])),contentType:'image/png',alt:'B090 '+row.labels[i]+'. Cyan is the reviewed ball, green is a matched fine-tuned prediction.',fit:'contain',position:{left:x,top:188,width:216,height:150}});
  text('Recovery example result '+i,row.captions[i],x,341,216,20,10);
 }
 text('False-alarm example heading','T08: false-alarm removal, pretrained YOLO (threshold 0.0582)',52.8,373,667.2,24,12,true);
 for(let i=0;i<2;i++){
  const x=52.8+i*338.4;
  text('Ground example label '+i,g.labels[i],x,400,323.2,21,11,true);
  s.images.add({blob:new Uint8Array(await fs.readFile(here+'/'+g.views[i].ground)),contentType:'image/png',alt:'T08 '+g.labels[i]+'. Wider court-floor view with numbered actual false detections.',fit:'contain',position:{left:x,top:425,width:323.2,height:155}});
 }
 text('Example qualification',g.note,52.8,590,667.2,31,10,false,gray);
}else if(content.ground_comparison){
 const g=content.ground_comparison;
 text('Wide example heading',g.title,52.8,137,667.2,24,12,true);
 for(let i=0;i<2;i++){
  const x=52.8+i*338.4;
  text('Wide example label '+i,g.labels[i],x,164,323.2,21,12,true);
  for(const [view,y,h] of [['full',188,182],['ground',411,170]])s.images.add({blob:new Uint8Array(await fs.readFile(here+'/'+g.views[i][view])),contentType:'image/png',alt:'T08 '+g.labels[i]+', '+view+' view. Numbered red boxes are actual pretrained YOLO false detections.',fit:'contain',position:{left:x,top:y,width:323.2,height:h}});
 }
 text('Wide ground heading',g.detail_title,52.8,382,667.2,23,12,true);
 text('Wide example qualification',g.note,52.8,590,667.2,31,10,false,gray);
}else{
for(let j=0;j<content.rows.length;j++){
 const row=content.rows[j],y=j===0?137:365;
 text(`Example ${j} heading`,row.title,52.8,y,667.2,24,12,true);
 for(let i=0;i<3;i++){
  const x=52.8+i*225.6;text(`Example ${j} ${i} label`,row.labels[i],x,y+27,216,21,11,true);
  s.images.add({blob:new Uint8Array(await fs.readFile(here+'/'+row.images[i])),contentType:'image/png',alt:row.title+': '+row.labels[i]+'. Cyan is the approved reference; green a match; red an unmatched prediction.',fit:'contain',position:{left:x,top:y+51,width:216,height:150}});
  text(`Example ${j} ${i} result`,row.captions[i],x,y+204,216,20,10);
 }
}
text('Overlay legend','Cyan: reference. Green: match. Red: unmatched or duplicate box. Same crop per row.',52.8,599,667.2,20,10,false,gray);
}
set(eleven,'TextBox 14',content.discussion.labels,12,false,ink,{left:74.88,top:369.28,width:536.64,height:80});
set(eleven,'TextBox 18',content.discussion.validation,12,false,ink,{left:74.88,top:512.96,width:536.64,height:80});
set(eleven,'TextBox 22',content.discussion.heading,13,true);
set(eleven,'TextBox 23',content.discussion.body,12,false,ink,{left:679.68,top:225.6,width:536.64,height:80});
set(eleven,'TextBox 34',content.discussion.takeaway,13,true);
s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:content.notes7,sources:content.sources});
d.speakerNotes.text=makeSpeakerNotesParagraphs({cues:content.notes11,sources:content.sources});
await (await PresentationFile.exportPptx(p)).save(root+'/build/authored.pptx');
for(const [n,slide] of [[7,s],[11,d]]){
 const png=await p.export({slide,format:'png',scale:1});await fs.writeFile(root+`/build/authored-${n}.png`,new Uint8Array(await png.arrayBuffer()));
}
