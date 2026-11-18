"""Register speaker-note masters so generated decks import into Apple Keynote.

python-pptx can create a notes-master part and relationship without the matching
presentation entry. Repair only presentation.xml; preserve all other ZIP parts.
"""
from pathlib import Path
import os
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile


def register_notes_master(path):
    path = Path(path)
    p = 'http://schemas.openxmlformats.org/presentationml/2006/main'
    r = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    part = 'ppt/presentation.xml'
    with ZipFile(path) as source:
        presentation = ET.fromstring(source.read(part))
        relationships = ET.fromstring(source.read('ppt/_rels/presentation.xml.rels'))
        masters = [rel.get('Id') for rel in relationships
                   if rel.get('Type') == r + '/notesMaster']
        if not masters or presentation.find(f'{{{p}}}notesMasterIdLst') is not None:
            return False
        for prefix, uri in [('p', p), ('r', r),
                            ('a', 'http://schemas.openxmlformats.org/drawingml/2006/main')]:
            ET.register_namespace(prefix, uri)
        master_list = ET.Element(f'{{{p}}}notesMasterIdLst')
        for relationship_id in masters:
            ET.SubElement(master_list, f'{{{p}}}notesMasterId', {f'{{{r}}}id': relationship_id})
        # PresentationML order: slide masters, notes masters, handout masters, slides.
        slide_masters = presentation.find(f'{{{p}}}sldMasterIdLst')
        index = list(presentation).index(slide_masters) + 1 if slide_masters is not None else 0
        presentation.insert(index, master_list)
        repaired = ET.tostring(presentation, encoding='utf-8', xml_declaration=True)
        descriptor, temporary = tempfile.mkstemp(dir=path.parent, suffix='.pptx')
        try:
            with os.fdopen(descriptor, 'w+b') as stream, ZipFile(stream, 'w') as target:
                target.comment = source.comment
                for entry in source.infolist():
                    target.writestr(entry, repaired if entry.filename == part else source.read(entry))
            os.chmod(temporary, path.stat().st_mode & 0o777)
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    return True


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('presentation', type=Path)
    args = parser.parse_args()
    changed = register_notes_master(args.presentation)
    print('Registered notes master.' if changed else 'No repair needed.')
