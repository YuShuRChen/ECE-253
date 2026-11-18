"""Add presenter/time/talking-point speaker notes from deck_spec.md (re-run after every render).

Numbers in the notes resolve through the same evidence_manifest.json values as the
slides, so notes never show raw {{placeholders}}.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / '.claude/skills/_shared/deck'))
import spec as specmod  # noqa: E402
from build import resolve_value  # noqa: E402
from pptx import Presentation  # noqa: E402

here = Path(__file__).resolve().parent
root = here.parents[1]
deck = specmod.parse(here / 'deck_spec.md')
manifest = json.loads((here / 'evidence_manifest.json').read_text())
pptx = here / 'ece253-project-update.pptx'
prs = Presentation(str(pptx))
slides = list(prs.slides)


def values_for(n):
    out = {}
    for e in manifest.get('slides', {}).get(str(n), []):
        if e['kind'] == 'values' and (root / e['source']).exists():
            for k, ks in e['keys'].items():
                out[k] = resolve_value(root, e, ks)
    return out


def fill(text, values):
    return re.sub(r'\{\{(\w+)\}\}', lambda m: str(values.get(m.group(1), '…')), text)


slides[0].notes_slide.notes_text_frame.text = (
    'Opening (~10 s): name the team (CourtRef) and the question. Method owners: Yu-Shu slide 4, '
    'Chi-Han 5, Yuan Lin 6. Slides 1-3 and 7-8 are not assigned yet; slide 9 is backup only. Budget about 8 minutes.')
slides[1].notes_slide.notes_text_frame.text = 'Storyline slide: skip in the live talk or show for 5 s.'
for sl, s in zip(deck.slides, slides[2:]):
    v = values_for(sl.number)
    t = re.search(r'~(\d+)\s*s', sl.purpose)
    who = 'to be assigned' if sl.extra.get('presenter') == 'unassigned' else sl.extra.get('presenter', 'TBD')
    s.notes_slide.notes_text_frame.text = (
        f"Presenter: {who} | time: {t.group(1) + ' s' if t else 'TBD'} | status: {sl.status}\n"
        f"Key message: {fill(sl.claim, v)}\nSay: {fill(sl.takeaway, v)}\n"
        f"Why this slide: {sl.purpose}\nEvidence: {sl.evidence}")
prs.save(str(pptx))
total = sum(int(m.group(1)) for sl in deck.slides if (m := re.search(r'~(\d+)\s*s', sl.purpose)))
print('notes added; planned content time', total, 's')
