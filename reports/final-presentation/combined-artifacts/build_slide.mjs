import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const helper=process.env.PRESENTATION_HELPERS;
const {importRuntimeModule}=await import(path.join(path.dirname(helper),'runtime_helpers.mjs'));
const {makeSpeakerNotesParagraphs}=await import(helper);
const {FileBlob,PresentationFile}=await importRuntimeModule('@oai/artifact-tool');
const root=path.resolve(process.argv[2]),here=path.dirname(fileURLToPath(import.meta.url));
const content=JSON.parse(await fs.readFile(here+'/slide-content.json','utf8'));
const p=await PresentationFile.importPptx(await FileBlob.load(root+'/source.pptx'));
const s=p.slides.add({width:1278.6666666667,height:720,background:{fill:'#F6F1E7'}});
const ink='#1F2A44',gray='#6B7280';
function box(name,value,x,y,w,h,size=12,bold=false,color=ink){return s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none'},text:{text:value,style:{typeface:'Calibri',fontSize:`${size}pt`,bold,color,alignment:'left',verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0}}});}
s.shapes.add({geometry:'rect',name:'Section bar',position:{left:0,top:0,width:15.36,height:720},fill:gray,line:{fill:'none'}});
box('Section label','COMBINED ARTIFACTS',55.68,26.67,858.24,20.15,10,true,gray);
box('Title','Combined Artifacts',55.68,56.63,1024.61,48.34,32,true);
box('Subtitle','Original scores highest on two fixed development cases',55.68,111,1120,25,13,false,gray);
for(let j=0;j<2;j++){
 const row=content.figures[j],y=j===0?140:383;
 box('Case '+j+' heading',row.review_id+': glare, blur and low target contrast',52.8,y,667.2,24,12,true);
 const labels=['Original full frame','Original target','Protected Uformer'];const xs=[52.8,366.8,548.8];const ws=[302,170,170];
 for(let i=0;i<3;i++){
  box(`Case ${j} label ${i}`,labels[i],xs[i],y+27,ws[i],20,10,true);
  const img=i===0?row.full:row.images[i-1];s.images.add({blob:new Uint8Array(await fs.readFile(here+'/'+img)),contentType:'image/png',alt:row.review_id+' '+labels[i],fit:'contain',position:{left:xs[i],top:y+48,width:ws[i],height:170}});
  if(i>0)box(`Case ${j} match ${i}`,row.captions[i-1],xs[i],y+220,ws[i],18,10);
 }
}
box('Overlay legend','Cyan: reference. Green: match.\nRed: unmatched or duplicate box.',52.8,609,302,29,9.5,false,gray);
box('Table heading','2 cases, 11 fixed settings',746.88,144,479.04,24,13,true,gray);
const tb=s.tables.add({rows:12,columns:4,left:744,top:180,width:484.8,height:330,columnWidths:[234,65,80,105.8],values:content.values});
tb.styleOptions={headerRow:true,bandedRows:false};tb.borders.assign({style:'solid',fill:'#FFFFFF',width:1});
tb.cells.block({row:0,column:0,rowCount:12,columnCount:4}).assign({margins:{left:6,right:6,top:4,bottom:4},textStyle:{typeface:'Calibri',fontSize:'11pt',color:ink,alignment:'left'}});
for(let r=0;r<12;r++){tb.rows[r].height=27.5;for(let c=0;c<4;c++){const cell=tb.getCell(r,c);cell.fill=r===0?ink:r===1?'#E8E1D1':r%2===0?'#EFE8D9':'#FFFDFA';cell.text.style={typeface:'Calibri',fontSize:'11pt',bold:r<=1,color:r===0?'#FFFFFF':ink,alignment:c===0?'left':'center'};}}
box('Finding heading','Original has the highest S_ref (0.404)',746.88,528,479.04,25,13,true);
box('Finding detail','Most settings tie at 1/2 matched targets.\nNone recover B100. Standard MSR loses B053.',746.88,561,479.04,44,12);
box('Source qualification','AI artifact selection. Human-reviewed target boxes.\nOne visit. Conf. ≥ 0.25, IoU ≥ 0.5. Precision* is a lower bound.',746.88,603,479.04,32,9.5,false,gray);
s.shapes.add({geometry:'roundRect',name:'Takeaway background',position:{left:52.8,top:646,width:1174.37,height:43.28},fill:'#FFFDFA',line:{fill:'#D8CDBA',width:1},borderRadius:4});
s.shapes.add({geometry:'rect',name:'Takeaway bar',position:{left:52.8,top:646,width:6.72,height:43.28},fill:gray,line:{fill:'none'}});
box('Takeaway','On these two cases, keep the original. No tested preprocessing recovers the harder target, and strong MSR loses the easier one.',74.88,655,1130.21,31,12.5,true);
box('Page number','10 / 11',1129.25,691.2,99.84,17.78,9,false,gray).text.style={typeface:'Calibri',fontSize:'9pt',color:gray,alignment:'right',insets:0};
s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:content.notes,sources:content.sources});
await (await PresentationFile.exportPptx(p)).save(root+'/build/authored.pptx');
const png=await p.export({slide:s,format:'png',scale:1});await fs.writeFile(root+'/build/combined-preview.png',new Uint8Array(await png.arrayBuffer()));
