"""Style pass for the project-update deck (run after build.py, before add_notes.py).

Paper background on every slide, a designed title slide, a storyline slide grouped
by section/presenter with a proportional timeline, section/presenter tags on each
content slide, reserved-slot styling for planned slides, and table colours.
Content (claims, takeaways, evidence) is untouched; it all comes from deck_spec.md.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / '.claude/skills/_shared/deck'))
import spec as specmod  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.dml import MSO_LINE_DASH_STYLE  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

HERE = Path(__file__).resolve().parent
PPTX = HERE / 'ece253-project-update.pptx'
BG, PAPER, INK, GRAY, LINE = 'F6F1E7', 'FFFDF8', '1F2A44', '6B7280', 'D9D0BE'
PRESENTER = {'Yu-Shu Chen': 'B7791F', 'Chi-Han Chiu': '0F7C80', 'Yuan Lin Huang': '2563EB', 'backup': '6B7280'}
W, H = 13.333, 7.5


def rgb(h):
    return RGBColor.from_string(h)


def text(slide, x, y, w, h, s, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.04)
    for i, line in enumerate(s.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, rgb(color), 'Calibri'
    return tb


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, dash=None, width=1.25):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Pt(width)
        if dash:
            s.line.dash_style = dash
    else:
        s.line.fill.background()
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.12
    s.shadow.inherit = False
    return s


def clear(slide):
    for shape in list(slide.shapes):
        shape._element.getparent().remove(shape._element)


def seconds(sl):
    m = re.search(r'~(\d+)\s*s', sl.purpose)
    return int(m.group(1)) if m else 0


def sections(deck):
    out = []
    for sl in deck.slides:
        key = (sl.extra.get('section', ''), sl.extra.get('presenter', ''))
        if not out or out[-1][0] != key:
            out.append((key, []))
        out[-1][1].append(sl)
    return out


def title_slide(slide, deck):
    clear(slide)
    rect(slide, 0, 0, 0.28, H, INK, shape=MSO_SHAPE.RECTANGLE)
    text(slide, 0.9, 1.25, 11.5, 0.5, 'ECE 253 · Project update · ' + deck.updated, 16, color=GRAY)
    text(slide, 0.9, 1.8, 11.5, 1.8, 'Image Preprocessing for\nRobust Pickleball Detection', 44, bold=True)
    text(slide, 0.9, 3.75, 11.0, 0.9, 'Where the study is heading, what data and tools now exist,\nand which results are measured versus still pending.', 18, color=GRAY)
    x = 0.9
    for name, col in list(PRESENTER.items())[:3]:
        chip = rect(slide, x, 5.35, 3.2, 0.62, PAPER, line=col, width=2)
        text(slide, x, 5.35, 3.2, 0.62, name, 16, bold=True, color=col, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        x += 3.45
    text(slide, 0.9, 6.35, 11.5, 0.4, 'Glare · motion blur · look-alike backgrounds  —  one frozen YOLO11n, paired comparisons on seven100-v1', 13, color=GRAY)


def storyline_slide(slide, deck):
    clear(slide)
    text(slide, 0.6, 0.35, 9, 0.7, 'Storyline', 30, bold=True)
    talk = [s for s in deck.slides if s.extra.get('section') != 'Backup']
    total = sum(seconds(s) for s in talk)
    text(slide, 7.0, 0.5, 5.7, 0.5, f'{len(talk)} slides · ~{round(total / 60, 1)} min · 3 presenters + backup',
         14, color=GRAY, align=PP_ALIGN.RIGHT)
    groups = [g for g in sections(deck) if g[0][0] != 'Backup']
    # proportional timeline
    x0, bar_w, y = 0.6, W - 1.2, 1.25
    x = x0
    for (sec, who), sls in groups:
        w = bar_w * sum(seconds(s) for s in sls) / total
        col = PRESENTER.get(who, GRAY)
        rect(slide, x + 0.02, y, w - 0.04, 0.42, col, shape=MSO_SHAPE.RECTANGLE)
        text(slide, x, y, w, 0.42, f'{sec} · {sum(seconds(s) for s in sls)} s', 11, bold=True, color='FFFFFF',
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        x += w
    # section cards: short chapter labels from the spec, time per slide, card height fits content
    n = len(groups)
    gap, cy, row = 0.18, 2.0, 0.78
    cw = (W - 1.2 - gap * (n - 1)) / n
    ch = 1.05 + max(len(sls) for _, sls in groups) * row
    for i, ((sec, who), sls) in enumerate(groups):
        cx = 0.6 + i * (cw + gap)
        col = PRESENTER.get(who, GRAY)
        rect(slide, cx, cy, cw, ch, PAPER, line=LINE)
        rect(slide, cx, cy, cw, 0.09, col, shape=MSO_SHAPE.RECTANGLE)
        text(slide, cx + 0.14, cy + 0.17, cw - 0.28, 0.35, sec, 16, bold=True, color=col)
        text(slide, cx + 0.14, cy + 0.52, cw - 0.28, 0.3, who, 11, color=GRAY)
        yy = cy + 1.0
        for sl in sls:
            planned = sl.status == 'planned'
            dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx + 0.16), Inches(yy + 0.11), Inches(0.17), Inches(0.17))
            dot.shadow.inherit = False
            if planned:
                dot.fill.background(); dot.line.color.rgb = rgb(col); dot.line.width = Pt(1.5)
            else:
                dot.fill.solid(); dot.fill.fore_color.rgb = rgb(col); dot.line.fill.background()
            label = f"{sl.number}  {sl.extra.get('short', sl.claim)}"
            text(slide, cx + 0.4, yy, cw - 0.82, 0.62, label, 14, color=GRAY if planned else INK)
            text(slide, cx + cw - 0.48, yy + 0.03, 0.42, 0.3, f"{seconds(sl)} s", 11, color=GRAY, align=PP_ALIGN.RIGHT)
            yy += row
    text(slide, 0.6, cy + ch + 0.25, W - 1.2, 0.45,
         'Problem → shared setup → each member’s method and results → limits → next step', 15, color=INK, align=PP_ALIGN.CENTER)
    text(slide, 0.6, cy + ch + 0.75, 12, 0.3, '●  ready    ○  reserved slot for that member’s results    Backup: slide 15 (pilot MSR/CLAHE run)',
         10, color=GRAY)


def content_slide(slide, sl):
    who = sl.extra.get('presenter', '')
    col = PRESENTER.get(who, GRAY)
    rect(slide, 0, 0, 0.18, H, col, shape=MSO_SHAPE.RECTANGLE)
    tag = sl.extra.get('section', '') if who == 'backup' else f"{sl.extra.get('section', '')}  ·  {who}"
    text(slide, 0.8, 0.12, 8, 0.35, tag.upper(), 11, bold=True, color=col)
    for shape in list(slide.shapes):
        if shape.has_text_frame and shape.text_frame.text.startswith('[PLANNED]'):
            tf = shape.text_frame
            tf.clear()
            lines = [(f'RESERVED FOR {who.upper()}', 20, True, col),
                     ('This slot is filled from the file below once the run passes its paired checks.', 14, False, GRAY),
                     ('', 8, False, GRAY),
                     ('Expected evidence: ' + sl.evidence, 14, False, INK),
                     ('Source: ' + sl.source, 13, False, GRAY)]
            for i, (s, size, bold, c) in enumerate(lines):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                r = p.add_run(); r.text = s
                r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), bold, rgb(c), 'Calibri'
        elif shape.shape_type == 1 and shape.has_text_frame and shape.text_frame.text == '' and sl.status == 'planned':
            if shape.width > Inches(8):  # the evidence placeholder rectangle
                shape.fill.solid(); shape.fill.fore_color.rgb = rgb(PAPER)
                shape.line.color.rgb = rgb(col); shape.line.width = Pt(1.75)
                shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        if shape.has_table:
            tbl = shape.table
            for r, row in enumerate(tbl.rows):
                for cell in row.cells:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = rgb(INK if r == 0 else (PAPER if r % 2 else 'EFE8DA'))
                    for p in cell.text_frame.paragraphs:
                        for run in p.runs:
                            run.font.color.rgb = rgb('FFFFFF' if r == 0 else INK)


def main():
    deck = specmod.parse(HERE / 'deck_spec.md')
    prs = Presentation(str(PPTX))
    slides = list(prs.slides)
    for s in slides:
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(BG)
    title_slide(slides[0], deck)
    storyline_slide(slides[1], deck)
    for sl, s in zip(deck.slides, slides[2:]):
        content_slide(s, sl)
    prs.save(str(PPTX))
    print('styled', len(slides), 'slides')


if __name__ == '__main__':
    main()
