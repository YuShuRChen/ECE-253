"""Build the one-slide deblurring v3 update in the final deck's own style.

Rewrites the deck's v1 deblurring slide (header "DEBLURRING ..."): header, title, takeaway and notes
keep their original formatting; the v1 image strips, table, chart and footnote are replaced.

Inputs (run make_examples.py and make_chart.py first): deblurring-v3-examples.png,
deblurring-v3-validation.png, slide-table.json, and the TEXT block below. Table cells above the original
frame's value are green; those with ▲ (significant) are also bold.

    uv run --frozen --with python-pptx python reports/final-presentation/deblurring-v3/make_slide.py [--into-deck]

- default: starts from the deck as committed in SOURCE_REV, keeps only the deblurring slide, and writes
  deblurring-v3-slide.pptx next to this file. The deck is not touched.
- --into-deck: replaces the v1 deblurring slide inside ece253-project-final-present.pptx itself and
  saves the deck in place; the other slides are left as they are. Refuses to run once the slide has
  already been replaced.
"""
import io
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DECK = ROOT / 'reports/final-presentation/ece253-project-final-present.pptx'
OUT = HERE / 'deblurring-v3-slide.pptx'
SOURCE_REV = '543dec1417449bbc339748efe3512e53bbe99042'  # commit that added the deck (v1 slide 8)

TEXT = {
    'header': 'DEBLURRING  ·  CHI-HAN CHIU  ·  UPDATE',
    'title': 'Updated Results: Motion Blur',
    'table_heading': 'Detection metrics · training (246) / new validation (32)',
    'tuned': ('What we tuned on 246 training frames (2.7× v1): kernel 7 / 11 px · Wiener λ 0.01 / 0.05 / 0.1 · '
              'RL 10 / 20 iterations · blend strength s 0.25 / 0.5 / 1 (12 settings, whole frame), then the best '
              'one restored only around YOLO candidate boxes (ROI). ★ = highest training S among settings keeping '
              '≤ 1.5× the original frame\'s boxes. In the crops, full-strength Wiener (v1) adds stripes and the '
              '★s barely change the image.'),
    'footnote': ('green: higher than the original frame · ▲: and its 95 % paired bootstrap CI excludes 0 · declines '
                 'are not marked · '
                 'recall, precision at the frozen threshold, IoU ≥ 0.5 (precision is a lower bound) · AP50: '
                 'all-point · validation run once; 3 '
                 'rolling-ball frames dropped afterwards (no ΔS sign change with all 35) · train and val clips '
                 'share one session · not comparable with the 90/10-frame slides'),
    'takeaway': ('Blending + ROI brings both methods close to the original frame, but none beats it (training '
                 'ΔS −0.010 / −0.008, CIs below 0). On 32 new validation frames Wiener is worse, RL\'s CI '
                 'includes 0, and no AP50 gain is significant → keep the original frame.'),
    'notes': ('Chi-Han Chiu · 45 s\n\n'
              'For motion blur, we tuned Wiener and Richardson–Lucy deconvolution on 246 training frames. '
              'Full-strength Wiener adds visible stripes. Blending with the original and restoring only around '
              'YOLO\'s candidate boxes moved the score close to the original frame, but none of the 18 settings '
              'beat it on training. The chart shows the 32 new validation frames: Wiener is worse and RL shows '
              'no clear difference. Merging the original and RL star detections finds 14 balls instead of 11, '
              'the only significant gain, but merging only adds boxes, and it lowers precision on training. The '
              'examples show where it helped: full-strength Wiener finds a ball the original misses, but across '
              'all training frames it finds 7 new balls and loses 40. So for deblurring, we keep the original '
              'frame.'),
}

# Layout in inches (slide 13.32 × 7.5; the takeaway bar stays where the deck has it, y 6.50).
LEFT_X, LEFT_W, RIGHT_X, RIGHT_W, TOP = 0.55, 7.0, 7.75, 5.05, 1.30
ROW_H = 0.225


def by_name(slide, name):
    return next(sh for sh in slide.shapes if sh.name == name)


def set_text(shape, text):
    """Replace the text but keep the first run's formatting."""
    paragraphs = shape.text_frame.paragraphs
    for p in paragraphs[1:]:
        p._p.getparent().remove(p._p)
    runs = paragraphs[0].runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def set_default_run(shape, **attrs):
    """Edit the text box's list-style default run (size in 1/100 pt, italic, colour)."""
    d = shape._element.find('.//' + qn('a:lstStyle')).find('.//' + qn('a:defRPr'))
    for key in ('sz', 'i'):
        if key in attrs:
            d.set(key, str(attrs[key]))
    if 'color' in attrs:
        d.find('.//' + qn('a:srgbClr')).set('val', attrs['color'])


def clone_textbox(slide, shape, name):
    el = deepcopy(shape._element)
    new_id = max(int(e.get('id')) for e in slide.shapes._spTree.iter(qn('p:cNvPr'))) + 1
    el.find('.//' + qn('p:cNvPr')).set('id', str(new_id))
    el.find('.//' + qn('p:cNvPr')).set('name', name)
    slide.shapes._spTree.append(el)
    return by_name(slide, name)


def place(shape, x, y, w=None, h=None):
    shape.left, shape.top = Inches(x), Inches(y)
    if w is not None:
        shape.width = Inches(w)
    if h is not None:
        shape.height = Inches(h)


def remove_picture(slide, shape):
    rid = shape._element.find('.//' + qn('a:blip')).get(qn('r:embed'))
    shape._element.getparent().remove(shape._element)
    slide.part.drop_rel(rid)


def keep_only(prs, keep):
    lst = prs.slides._sldIdLst
    for sld_id, slide in list(zip(lst, prs.slides)):
        if slide is not keep:
            prs.part.drop_rel(sld_id.rId)
            lst.remove(sld_id)


GAIN_RGB = '15803D'   # cells with ▲ (significantly better than the original frame)


def cell_text(tc, text, align, size, bold=None, color=None):
    p = tc.find('.//' + qn('a:p'))
    runs = p.findall(qn('a:r'))
    for r in runs[1:]:
        p.remove(r)
    runs[0].find(qn('a:t')).text = text
    rpr = runs[0].find(qn('a:rPr'))
    rpr.set('sz', str(size))
    if bold is not None:
        rpr.set('b', '1' if bold else '0')
    if color is not None:
        rpr.find(qn('a:solidFill')).find(qn('a:srgbClr')).set('val', color)
    ppr = p.find(qn('a:pPr'))
    ppr.set('algn', align)


def build_table(shape, table):
    """Rebuild the deck's table in place: same cell fills, fonts and margins, new grid and text."""
    tbl = shape._element.find('.//' + qn('a:tbl'))
    old = tbl.findall(qn('a:tr'))
    hdr0, hdr = old[0].findall(qn('a:tc'))[:2]
    bodies = [(r.findall(qn('a:tc'))[0], r.findall(qn('a:tc'))[1]) for r in old[1:3]]  # two band fills
    grid = tbl.find(qn('a:tblGrid'))
    col_tpl = grid.findall(qn('a:gridCol'))[1]
    for el in list(grid) + old:
        el.getparent().remove(el)
    metrics = table['metrics']
    widths = [1.25] + [(RIGHT_W - 1.25) / (2 * len(metrics))] * (2 * len(metrics))
    for i, w in enumerate(widths):
        col = deepcopy(col_tpl)
        col.set('w', str(Inches(w)))
        col_id = col.find('.//{http://schemas.microsoft.com/office/drawing/2014/main}colId')
        if col_id is not None:
            col_id.set('val', str(30000 + i))
        grid.append(col)
    row_tpl = deepcopy(old[0])
    for tc in row_tpl.findall(qn('a:tc')):
        row_tpl.remove(tc)
    row_tpl.set('h', str(Inches(ROW_H)))

    def new_row(cells):
        tr = deepcopy(row_tpl)
        for tc in cells:
            tr.append(tc)
        tbl.append(tr)

    # header row 1: config (spans 2 rows) + one merged cell per metric
    cells = []
    tc = deepcopy(hdr0); cell_text(tc, 'config', 'l', 900); tc.set('rowSpan', '2'); cells.append(tc)
    for m in metrics:
        tc = deepcopy(hdr); cell_text(tc, m, 'ctr', 900); tc.set('gridSpan', '2'); cells.append(tc)
        tc = deepcopy(hdr); cell_text(tc, '', 'ctr', 900); tc.set('hMerge', '1'); cells.append(tc)
    new_row(cells)
    # header row 2: train / val
    cells = []
    tc = deepcopy(hdr0); cell_text(tc, '', 'l', 900); tc.set('vMerge', '1'); cells.append(tc)
    for _ in metrics:
        for split in ('train', 'val'):
            tc = deepcopy(hdr); cell_text(tc, split, 'ctr', 800); cells.append(tc)
    new_row(cells)
    base = next(r for r in table['rows'] if r['setting'] == 'identity')['cells']
    for k, row in enumerate(table['rows']):
        first, other = bodies[k % 2]
        bold = row['setting'] == 'identity'
        label = row['config'] + (' (kept)' if bold else '')
        cells = [deepcopy(first)]
        cell_text(cells[0], label, 'l', 900, bold)
        for m in metrics:
            for split in ('train', 'val'):
                value = row['cells'][m][split]
                gain = value.endswith('▲')
                higher = float(value.rstrip('▲')) > float(base[m][split])   # same rounding as shown
                tc = deepcopy(other)
                cell_text(tc, value, 'ctr', 900, True if gain else bold, GAIN_RGB if higher else None)
                cells.append(tc)
        new_row(cells)
    n_rows = 2 + len(table['rows'])
    place(shape, RIGHT_X, 0, RIGHT_W, ROW_H * n_rows)
    return ROW_H * n_rows


def old_deblurring_slide(prs):
    """The deck's v1 deblurring slide; None once it has been replaced."""
    for s in prs.slides:
        names = {sh.name for sh in s.shapes}
        if 'Picture 6' in names and any(sh.has_text_frame and sh.text_frame.text.startswith('DEBLURRING')
                                        for sh in s.shapes):
            return s
    return None


def main():
    table = json.loads((HERE / 'slide-table.json').read_text())
    into_deck = '--into-deck' in sys.argv
    if into_deck:
        prs = Presentation(DECK)                      # the current deck, edited in place
    else:                                             # the deck as received, for a reproducible single slide
        blob = subprocess.run(['git', 'show', f'{SOURCE_REV}:{DECK.relative_to(ROOT)}'], cwd=ROOT, check=True,
                              capture_output=True).stdout
        prs = Presentation(io.BytesIO(blob))
    slide = old_deblurring_slide(prs)
    if slide is None:
        sys.exit('No v1 deblurring slide found (already replaced?); nothing written.')
    if not into_deck:
        keep_only(prs, slide)

    set_text(by_name(slide, 'TextBox 2'), TEXT['header'])
    set_text(by_name(slide, 'TextBox 5'), TEXT['title'])
    set_text(by_name(slide, 'TextBox 14'), TEXT['takeaway'])
    for name in ('Picture 6', 'Picture 7', 'Picture 10'):
        remove_picture(slide, by_name(slide, name))

    # left column: example crops, then what was tuned
    ex = slide.shapes.add_picture(str(HERE / 'deblurring-v3-examples.png'), Inches(LEFT_X), Inches(TOP),
                                  width=Inches(LEFT_W))
    footnote = by_name(slide, 'TextBox 11')
    tuned = clone_textbox(slide, footnote, 'TextBox tuned')
    set_text(tuned, TEXT['tuned'])
    set_default_run(tuned, sz=950, i=0, color='1F2A44')
    place(tuned, LEFT_X + 0.03, Emu(ex.top + ex.height).inches + 0.08, LEFT_W - 0.06)

    # right column: validation chart, table heading, table, footnote
    tune = slide.shapes.add_picture(str(HERE / 'deblurring-v3-validation.png'), Inches(RIGHT_X), Inches(TOP),
                                    width=Inches(RIGHT_W - 0.1))
    y = Emu(tune.top + tune.height).inches + 0.04
    heading = by_name(slide, 'TextBox 8')
    set_text(heading, TEXT['table_heading'])
    place(heading, RIGHT_X + 0.03, y)
    y += 0.28
    tshape = by_name(slide, 'Table 9')
    height = build_table(tshape, table)
    tshape.top = Inches(y)
    y += height
    # footnote under the left column's text (the right column is full); 4 lines of 9.5 pt above it
    set_text(footnote, TEXT['footnote'])
    set_default_run(footnote, sz=750)
    place(footnote, LEFT_X + 0.03, Emu(tuned.top).inches + 0.74, LEFT_W - 0.06)

    slide.notes_slide.notes_text_frame.text = TEXT['notes']
    out = DECK if into_deck else OUT
    prs.save(out)
    print('wrote', out.relative_to(ROOT), '| slides:', len(prs.slides), '| right column ends at y =',
          round(y, 2), 'in; footnote starts at', round(Emu(footnote.top).inches, 2), 'in (takeaway bar: 6.50)')


if __name__ == '__main__':
    main()
