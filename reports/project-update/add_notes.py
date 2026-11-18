"""Add presenter/time/talking-point speaker notes from deck_spec.md (re-run after every build)."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / '.claude/skills/_shared/deck'))
import spec as specmod
from pptx import Presentation

here = Path(__file__).resolve().parent
deck = specmod.parse(here / 'deck_spec.md')
pptx = here / 'ece253-project-update.pptx'
prs = Presentation(str(pptx))
slides = list(prs.slides)
slides[0].notes_slide.notes_text_frame.text = ('Opening (Yu-Shu, ~10 s): name the team and the question. '
    'Method owners: Yu-Shu slide 4, Chi-Han 5-6, Yuan Lin 7. Slides 1-3 and 8-9 are not assigned yet; slide 10 is backup only. Budget about 8 minutes.')
slides[1].notes_slide.notes_text_frame.text = 'Storyline slide: skip in the live talk or show for 5 s.'
for sl, s in zip(deck.slides, slides[2:]):
    t = re.search(r'~(\d+)\s*s', sl.purpose)
    s.notes_slide.notes_text_frame.text = (
        f"Presenter: {'to be assigned' if sl.extra.get('presenter') == 'unassigned' else sl.extra.get('presenter', 'TBD')} | time: {t.group(1) + ' s' if t else 'TBD'} | status: {sl.status}\n"
        f"Say: {sl.takeaway}\nWhy this slide: {sl.purpose}\nEvidence: {sl.evidence}")
prs.save(str(pptx))
total = sum(int(m.group(1)) for sl in deck.slides if (m := re.search(r'~(\d+)\s*s', sl.purpose)))
print('notes added; planned content time', total, 's')
