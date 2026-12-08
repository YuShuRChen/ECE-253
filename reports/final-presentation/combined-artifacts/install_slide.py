"""Install the Artifact Tool-authored slide and update page counts only elsewhere."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import posixpath,re,sys,json
from lxml import etree as E

ROOT=Path(sys.argv[1]).resolve()
NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
REL='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
def enc(x):return E.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
def xml(z,p):return E.fromstring(z.read(p))
def resolve(part,target):return target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(part),target))

with ZipFile(ROOT/'source.pptx') as old,ZipFile(ROOT/'build/authored.pptx') as authored:
 changes={};added=[]
 for n in range(1,12):
  part=f'ppt/slides/slide{n}.xml';root=xml(old,part);changed=False
  for t in root.findall('.//a:t',NS):
   if re.fullmatch(r'\d+ / 10',t.text or ''):
    number=11 if n==11 else int(t.text.split('/')[0]);t.text=f'{number} / 11';changed=True
  if changed:changes[part]=enc(root)
 part='ppt/slides/slide12.xml';changes[part]=authored.read(part)
 relpart='ppt/slides/_rels/slide12.xml.rels';rels=xml(authored,relpart)
 for i,rel in enumerate(rels):
  if rel.get('Type').endswith('/image'):
   source=resolve(part,rel.get('Target'));name=f'ppt/media/combined-artifacts-{i}'+posixpath.splitext(source)[1];changes[name]=authored.read(source);assert changes[name];rel.set('Target','../media/'+posixpath.basename(name))
  elif rel.get('Type').endswith('/slideLayout'):
   # The source Blank layout is the actual design reference. Preserve its exact part.
   rel.set('Target','../slideLayouts/slideLayout7.xml')
  elif rel.get('Type').endswith('/notesSlide'):rel.set('Target','../notesSlides/notesSlide12.xml')
 changes[relpart]=enc(rels)
 for part in ['ppt/notesSlides/notesSlide12.xml','ppt/notesSlides/_rels/notesSlide12.xml.rels']:
  changes[part]=authored.read(part)
  if part.endswith('.rels'):
   rels=E.fromstring(changes[part])
   for rel in rels:
    if rel.get('Type').endswith('/notesMaster'):rel.set('Target','../notesMasters/notesMaster1.xml')
    elif rel.get('Type').endswith('/slide'):rel.set('Target','../slides/slide12.xml')
   changes[part]=enc(rels)
 part='ppt/_rels/presentation.xml.rels';rels=xml(old,part);rid='rIdCombinedArtifacts'
 assert not any(x.get('Id')==rid for x in rels)
 E.SubElement(rels,'{'+REL+'}Relationship',Id=rid,Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide',Target='slides/slide12.xml');changes[part]=enc(rels)
 part='ppt/presentation.xml';pres=xml(old,part);lst=pres.find('p:sldIdLst',NS);assert len(lst)==11
 entry=E.Element('{'+NS['p']+'}sldId',id=str(max(int(x.get('id')) for x in lst)+1));entry.set('{'+NS['r']+'}id',rid);lst.insert(10,entry);changes[part]=enc(pres)
 part='[Content_Types].xml';ct=xml(old,part)
 for name,typ in [('ppt/slides/slide12.xml','application/vnd.openxmlformats-officedocument.presentationml.slide+xml'),('ppt/notesSlides/notesSlide12.xml','application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml')]:
  E.SubElement(ct,'{'+CT+'}Override',PartName='/'+name,ContentType=typ)
 changes[part]=enc(ct)
 if 'docProps/app.xml' in old.namelist():
  app=xml(old,'docProps/app.xml')
  for n in app.iter():
   if E.QName(n).localname=='Slides':n.text='12'
  changes['docProps/app.xml']=enc(app)
 # Prove that every existing slide differs only in its page marker.
 for n in range(1,12):
  part=f'ppt/slides/slide{n}.xml';before=xml(old,part);after=E.fromstring(changes.get(part,old.read(part)))
  for root in [before,after]:
   for t in root.findall('.//a:t',NS):
    if re.fullmatch(r'\d+ / (10|11)',t.text or ''):t.text='PAGE MARKER'
  assert E.tostring(before)==E.tostring(after),part
 with ZipFile(ROOT/'build/candidate.pptx','w',ZIP_DEFLATED) as out:
  for info in old.infolist():out.writestr(info,changes.pop(info.filename,old.read(info.filename)))
  for name,data in changes.items():out.writestr(name,data);added.append(name)
 print(json.dumps({'existing_slides_only_page_markers_changed':True,'new_combined_slide_visible_number':10,'new_conclusion_visible_number':11,'stored_slides':12,'visible_slides':11,'added_parts':added},indent=2))
