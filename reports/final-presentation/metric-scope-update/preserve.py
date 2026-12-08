"""Install only authored shapes on slides 2/11 and objective speaker notes."""
from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
import sys,json
ROOT=Path(sys.argv[1]);NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
def xml(z,n):return E.fromstring(z.read(n))
def enc(x):return E.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
def sid(x):return x.find('p:nvSpPr/p:cNvPr',NS).get('id')
with ZipFile(ROOT/'source.pptx') as old,ZipFile(ROOT/'build/authored.pptx') as new:
 changes={}
 for n,ids in [(2,{str(i) for i in range(110,120)}),(11,{'263','285','287','290'})]:
  part=f'ppt/slides/slide{n}.xml';src=xml(old,part);dst=xml(new,part);tree=src.find('p:cSld/p:spTree',NS);before={sid(x):x for x in tree.findall('p:sp',NS)}
  for shape in dst.findall('p:cSld/p:spTree/p:sp',NS):
   key=sid(shape)
   if key in ids:tree.replace(before[key],deepcopy(shape))
   elif n==2 and key not in before:tree.append(deepcopy(shape))
  changes[part]=enc(src)
 part='ppt/notesSlides/notesSlide2.xml';src=xml(old,part);dst=xml(new,part)
 def body(root):return next(x for x in root.findall('p:cSld/p:spTree/p:sp',NS) if x.find('p:nvSpPr/p:nvPr/p:ph',NS) is not None and x.find('p:nvSpPr/p:nvPr/p:ph',NS).get('type')=='body')
 a,b=body(src),body(dst);a.replace(a.find('p:txBody',NS),deepcopy(b.find('p:txBody',NS)));changes[part]=enc(src)
 with ZipFile(ROOT/'build/candidate.pptx','w',ZIP_DEFLATED) as out:
  for info in old.infolist():out.writestr(info,changes.get(info.filename,old.read(info.filename)))
with ZipFile(ROOT/'source.pptx') as a,ZipFile(ROOT/'build/candidate.pptx') as b:
 changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
 assert set(changed)=={'ppt/slides/slide2.xml','ppt/slides/slide11.xml','ppt/notesSlides/notesSlide2.xml'}
 assert a.read('ppt/slides/slide9.xml')==b.read('ppt/slides/slide9.xml')
 print(json.dumps({'changed_parts':changed,'slide9_unchanged':True}))
