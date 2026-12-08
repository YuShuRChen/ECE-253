import fs from 'node:fs/promises';
import path from 'node:path';
const helper=process.env.PRESENTATION_HELPERS;
const {importRuntimeModule}=await import(path.join(path.dirname(helper),'runtime_helpers.mjs'));
const {makeSpeakerNotesParagraphs}=await import(helper);
const {FileBlob,PresentationFile}=await importRuntimeModule('@oai/artifact-tool');
const root=path.resolve(process.argv[2]);
const p=await PresentationFile.importPptx(await FileBlob.load(root+'/source.pptx'));
const records=(await p.inspect({select:'$.slides[*]',include:['index','elements.id','elements.name','elements.kind','elements.text','elements.position']})).records;
const objective=records.find(s=>s.elements.some(e=>e.text==='Objective and Evaluation'));
const combined=records.find(s=>s.elements.some(e=>e.text==='Combined Artifacts'));
const o=p.slides.getItem(objective.index),c=p.slides.getItem(combined.index);
const ink='#1F2A44',gray='#6B7280';
function find(record,value){const e=record.elements.find(e=>e.text===value||e.name===value);if(!e)throw new Error('Missing '+value);return p.resolve(e.id);}
function edit(x,value,x0,y,w,h,size=13,bold=false,color=ink){
 x.text=value;x.position={left:x0,top:y,width:w,height:h};x.text.style={typeface:'Calibri',fontSize:`${size}pt`,bold,color,alignment:'left',verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};return x;
}
function add(slide,name,value,x,y,w,h,size=13,bold=false,color=ink){return slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none'},text:{text:value,style:{typeface:'Calibri',fontSize:`${size}pt`,bold,color,alignment:'left',verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0}}});}
// Reflow only the metric cards to accommodate precision at the existing right edge.
const x=765.28,w=458.19;
for(const [name,y,h] of [['Rounded Rectangle 7',196,84],['Rounded Rectangle 11',380,84],['Rounded Rectangle 15',472,124]])find(objective,name).position={left:x,top:y,width:w,height:h};
o.shapes.add({geometry:'roundRect',name:'Precision card',position:{left:x,top:288,width:w,height:84},fill:'#FFFDFA',line:{fill:'#D8CDBA',width:1},borderRadius:8});
edit(find(objective,'Recall ↑'),'Recall ↑',774.4,205,440,25,14,true);
edit(find(objective,'Fraction of labeled balls detected'),'Matched labeled balls ÷ total labeled balls',774.4,238,440,33);
add(o,'Precision heading','Precision ↑',774.4,297,440,25,14,true);
add(o,'Precision definition','Matched ball boxes ÷ all predicted ball boxes',774.4,330,440,34);
edit(find(objective,'Mean IoU ↑'),'Mean IoU ↑',774.4,389,440,25,14,true);
edit(find(objective,'Bounding-box overlap for detected balls'),'Average box overlap among matched balls',774.4,422,440,34);
edit(find(objective,'Selection score S ↑'),'Selection score S ↑',774.4,481,440,25,14,true);
edit(find(objective,'Mean confidence × IoU across all frames; missed balls contribute zero'),'Mean confidence × IoU over labeled targets.\nZero when no aligned prediction is saved.',774.4,514,440,74);
add(o,'Score threshold clarification','Saved boxes below the recall threshold can still contribute to S.',768,603,455,33,10,false,gray);
edit(find(objective,'Test whether preprocessing improves ball detection and localization while keeping the detector fixed'),'Test whether preprocessing improves ball detection and localization while keeping the detector fixed',74.88,650,1130,34,14,false,gray);
const previous=o.speakerNotes.text;
o.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[previous,'Precision is matched labeled ball boxes divided by retained predicted ball boxes. Where labels cover only selected targets, report it as a lower bound.','Recall uses the operating confidence threshold and IoU matching criterion. S uses saved aligned predictions, including predictions below that operating threshold. Zero operating-threshold recall can therefore coexist with nonzero S.'],sources:['src/ece253/evaluation.py: match_frame; analysis/best_settings.py: frame_scores','workspaces/illumination/experiments/reviewed-72-finetuned-v1/{PLAN.md,evaluate.py,PRECISION_ADDENDUM.md}']});
edit(find(combined,'Original scores highest on two fixed development cases'),'On these two examples, the original has the highest S_ref',55.68,111,1120,25,13,false,gray);
edit(find(combined,'Original has the highest S_ref (0.404)'),'On these two examples: original S_ref = 0.404',746.88,528,479.04,26,13,true);
edit(find(combined,'Source qualification'),'Two exploratory examples, one visit. Reviewed targets.\nAI artifact tags. Conf. ≥ 0.25, IoU ≥ 0.5. Precision* lower bound.',746.88,603,479.04,32,9.5,false,gray);
edit(find(combined,'Takeaway'),'On these two examples, the original has the highest S_ref. No preprocessing recovers the harder target.',74.88,655,1130.21,31,12.5,true);
await (await PresentationFile.exportPptx(p)).save(root+'/build/authored.pptx');
for(const [name,s] of [['objective',o],['combined',c]]){const blob=await p.export({slide:s,format:'png',scale:1});await fs.writeFile(root+'/build/'+name+'.png',new Uint8Array(await blob.arrayBuffer()));}
