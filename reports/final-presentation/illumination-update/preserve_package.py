"""Preserve source deck parts while installing Artifact Tool-authored edits."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import posixpath
import json
import sys
from lxml import etree as E

ROOT = Path(sys.argv[1]).resolve()
NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
RNS = 'http://schemas.openxmlformats.org/package/2006/relationships'
def xml(z, path): return E.fromstring(z.read(path))
def encoded(x): return E.tostring(x, xml_declaration=True, encoding='UTF-8', standalone=True)
def target_path(part, target): return target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(part), target))
with ZipFile(ROOT/'source.pptx') as old, ZipFile(ROOT/'build/authored.pptx') as new:
 changes = {}
 part = 'ppt/slides/slide7.xml'
 src, dst = xml(old,part), xml(new,part)
 src.find('p:cSld',NS).replace(src.find('p:cSld/p:spTree',NS),deepcopy(dst.find('p:cSld/p:spTree',NS)))
 changes[part] = encoded(src)
 relpath = 'ppt/slides/_rels/slide7.xml.rels'
 rel = xml(old,relpath)
 for x in list(rel):
  if x.get('Type').endswith('/image'): rel.remove(x)
 for i,x in enumerate(xml(new,relpath)):
  if not x.get('Type').endswith('/image'): continue
  media=f'ppt/media/illumination-update-{i}.png'
  changes[media]=new.read(target_path(part,x.get('Target')))
  assert changes[media].startswith(b'\x89PNG')
  y=deepcopy(x);y.set('Target','../media/'+posixpath.basename(media));rel.append(y)
 changes[relpath]=encoded(rel)
 # Keep all other discussion elements byte-semantically identical, including teammates' text.
 part='ppt/slides/slide11.xml'; src,dst=xml(old,part),xml(new,part)
 names={'TextBox 14','TextBox 18','TextBox 22','TextBox 23','TextBox 34'}
 st=src.find('p:cSld/p:spTree',NS)
 for sp in dst.findall('p:cSld/p:spTree/p:sp',NS):
  nv=sp.find('p:nvSpPr/p:cNvPr',NS)
  if nv.get('name') in names:
   match=next(x for x in st.findall('p:sp',NS) if x.find('p:nvSpPr/p:cNvPr',NS).get('name')==nv.get('name'))
   st.replace(match,deepcopy(sp))
 changes[part]=encoded(src)
 for n in [7,11]:
  part=f'ppt/notesSlides/notesSlide{n}.xml';src,dst=xml(old,part),xml(new,part)
  def body(root):
   return next(sp for sp in root.findall('p:cSld/p:spTree/p:sp',NS) if sp.find('p:nvSpPr/p:nvPr/p:ph',NS) is not None and sp.find('p:nvSpPr/p:nvPr/p:ph',NS).get('type')=='body')
  a,b=body(src),body(dst);a.replace(a.find('p:txBody',NS),deepcopy(b.find('p:txBody',NS)))
  changes[part]=encoded(src)
 with ZipFile(ROOT/'build/candidate.pptx','w',ZIP_DEFLATED) as out:
  for info in old.infolist(): out.writestr(info,changes.pop(info.filename,old.read(info.filename)))
  for path,data in changes.items():out.writestr(path,data)
with ZipFile(ROOT/'source.pptx') as a,ZipFile(ROOT/'build/candidate.pptx') as b:
 changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
 assert set(changed)=={'ppt/slides/slide7.xml','ppt/slides/slide11.xml','ppt/slides/_rels/slide7.xml.rels','ppt/notesSlides/notesSlide7.xml','ppt/notesSlides/notesSlide11.xml'}
 print(json.dumps({'changed_source_parts':changed,'added_media':[n for n in b.namelist() if n not in a.namelist()],'other_slides_preserved':True},indent=2))
