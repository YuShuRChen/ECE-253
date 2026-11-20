"""Render the project-update deck with planned two-panel layouts.

Text (claims, takeaways, presenter, section, status) comes from deck_spec.md; numbers
come only from files: {{key}} placeholders resolve through the `values` entries in
evidence_manifest.json, tables are read from CSV/JSON. Each slide's panels are defined
in LAYOUTS below. Every file a slide reads is hashed into the manifest's build record.

    uv run --with python-pptx python reports/project-update/render_deck.py
"""
import csv
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(Path.home() / '.claude/skills/_shared/deck'))
import spec as specmod  # noqa: E402
from build import resolve_value  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

OUT = HERE / 'ece253-project-update.pptx'
MANIFEST = HERE / 'evidence_manifest.json'
W, H = 13.333, 7.5
BG, PAPER, ALT, INK, GRAY, LINE = 'F6F1E7', 'FFFDF8', 'EFE8DA', '1F2A44', '6B7280', 'D9D0BE'
PRESENTER = {'Yu-Shu Chen': 'B7791F', 'Chi-Han Chiu': '0F7C80', 'Yuan Lin Huang': '2563EB', 'backup': '6B7280',
             'unassigned': '6B7280'}
UNASSIGNED = 'To be assigned'
OWNER_COLOR = {'MSR': 'B7791F', 'Uformer': 'B7791F', 'Wiener': '0F7C80', 'RL': '0F7C80', 'CLAHE': '2563EB',
               'Decorrelation': '2563EB'}
PRESENT = False          # --present: hide status chips (Keynote-style slides)
PAGE_LABEL = {}          # --page-label N=TEXT: override a slide's page number
STATUS = {'planned': 'A8A29E', 'partial': 'B7791F', 'filled': '0F7C80'}
F = 'reports/project-update/figures/'
RES = 'results/seven100-v1-review1/'

# Content area: y 1.45 .. 6.35. Left panel x 0.55..7.55, right panel x 7.8..12.8 unless noted.
L, R = (0.55, 1.5, 6.95, 4.8), (7.75, 1.5, 5.05, 4.8)
METRIC_COLS = ['method', 'split', 'recall_at_thr', 'ap50', 'precision_at_thr_lower_bound', 'median_center_error_px']
METRIC_HEAD = {'recall_at_thr': 'recall', 'ap50': 'AP50', 'precision_at_thr_lower_bound': 'precision ≥',
               'median_center_error_px': 'center err (px)'}


def metric_table(methods, box, title, pending_methods=()):
    return {'kind': 'table', 'src': RES + 'summary.csv', 'box': box, 'title': title,
            'extra': [{'method': m, 'split': 'train + val', 'recall_at_thr': 'in progress'} for m in pending_methods],
            'rows': lambda r: r['method'] in methods, 'columns': METRIC_COLS, 'headers': METRIC_HEAD,
            'formats': {'recall_at_thr': '.2f', 'ap50': '.2f', 'precision_at_thr_lower_bound': '.2f',
                        'median_center_error_px': '.1f'}}


LAYOUTS = {
    1: [{'kind': 'image', 'src': F + 'failure-modes.png', 'box': (0.55, 1.5, 8.2, 4.8)},
        {'kind': 'cards', 'box': (9.0, 1.6, 3.8, 4.6), 'items': [
            ('Glare', 'Floodlights wash out the ball; the detector loses its outline.'),
            ('Motion blur', 'A fast ball smears into a streak that no longer looks round.'),
            ('Look-alike background', 'Ball colour sits close to court, fence and clothing.')]}],
    2: [{'kind': 'image', 'src': F + 'paired-pipeline.png', 'box': (0.55, 1.55, 6.95, 4.0)},
        {'kind': 'pairs', 'src': 'reports/project-update/data/method-status.csv', 'box': (7.75, 1.5, 5.05, 2.25),
         'title': 'Two methods per teammate'},
        {'kind': 'cards', 'box': (7.75, 3.95, 5.05, 2.35), 'items': [
            ('Same contract for all six', 'RGB uint8 in, same-shape RGB uint8 out; a method in progress raises an error instead of copying the input.'),
            ('Then one adaptation each', 'Every method gets a data-specific adapted version, compared with its standard version.')]}],
    3: [{'kind': 'image', 'src': F + 'data-release.png', 'box': (0.55, 1.5, 6.95, 3.6)},
        {'kind': 'table', 'src': 'reports/project-update/data/split-summary.csv', 'box': (0.55, 5.2, 6.95, 1.15),
         'columns': ['split', 'frames', 'videos', 'session', 'native size', 'input']},
        {'kind': 'kv', 'box': (7.75, 1.5, 5.05, 2.15), 'title': 'Human label review', 'rows': [
            ('reviewer', '{{reviewer}}'), ('date', '{{review_date}}'),
            ('decision', '{{outcome}}'), ('second review', 'not yet performed')]},
        {'kind': 'kv', 'box': (7.75, 3.85, 5.05, 2.5), 'title': 'Scoring rules (fixed before scoring)', 'rows': [
            ('match', 'one-to-one, IoU ≥ 0.5'),
            ('threshold', 'conf ≥ {{thr}}, chosen on identity / train'),
            ('detector', 'YOLO11n, imgsz {{imgsz}}, conf {{conf}}'),
            ('main score', 'S = mean conf × IoU of the ball\'s detection (0 if missed)')]}],
    4: [{'kind': 'image', 'src': F + 'compare-msr.png', 'box': (0.55, 1.5, 6.95, 2.35)},
        {'kind': 'image', 'src': F + 'compare-uformer.png', 'box': (0.55, 3.95, 6.95, 2.35)},
        {'kind': 'table', 'src': 'reports/project-update/data/best-illumination.csv', 'box': (7.75, 1.5, 5.05, 1.55),
         'title': 'Default vs best config', 'columns': ['config', 'found', 'conf', 'IoU', 'S', 'extra']},
        {'kind': 'image', 'src': F + 'best-illumination.png', 'box': (7.75, 3.2, 5.05, 2.55)},
        {'kind': 'note', 'box': (7.75, 5.86, 5.05, 0.55),
         'text': 'found: balls detected at the frozen threshold · conf, IoU: mean over detected balls · '
                 'S = mean over all 90 training frames of conf × IoU (0 if missed) · extra: boxes on no ball · '
                 'best config = highest S'}],
    5: [{'kind': 'image', 'src': F + 'compare-wiener.png', 'box': (0.55, 1.5, 6.95, 2.35)},
        {'kind': 'image', 'src': F + 'compare-rl.png', 'box': (0.55, 3.95, 6.95, 2.35)},
        {'kind': 'table', 'src': 'reports/project-update/data/best-deblurring.csv', 'box': (7.75, 1.5, 5.05, 2.25),
         'title': 'Default vs best config', 'columns': ['config', 'found', 'conf', 'IoU', 'S', 'extra']},
        {'kind': 'image', 'src': F + 'best-deblurring.png', 'box': (7.75, 3.85, 5.05, 1.95)},
        {'kind': 'note', 'box': (7.75, 5.86, 5.05, 0.55),
         'text': 'found: balls detected at the frozen threshold · conf, IoU: mean over detected balls · '
                 'S = mean over all 90 training frames of conf × IoU (0 if missed) · extra: boxes on no ball · '
                 'best config = highest S'}],
    6: [{'kind': 'image', 'src': F + 'compare-clahe.png', 'box': (0.55, 1.5, 6.95, 2.35)},
        {'kind': 'image', 'src': F + 'compare-decorrelation.png', 'box': (0.55, 3.95, 6.95, 2.35)},
        {'kind': 'table', 'src': 'reports/project-update/data/best-contrast.csv', 'box': (7.75, 1.5, 5.05, 1.55),
         'title': 'Default vs best config', 'columns': ['config', 'found', 'conf', 'IoU', 'S', 'extra']},
        {'kind': 'image', 'src': F + 'best-contrast.png', 'box': (7.75, 3.2, 5.05, 2.55)},
        {'kind': 'note', 'box': (7.75, 5.86, 5.05, 0.55),
         'text': 'found: balls detected at the frozen threshold · conf, IoU: mean over detected balls · '
                 'S = mean over all 90 training frames of conf × IoU (0 if missed) · extra: boxes on no ball · '
                 'best config = highest S'}],
    7: [{'kind': 'image', 'src': F + 'decomposition.png', 'box': (0.55, 1.45, 6.95, 4.9)},
        {'kind': 'table', 'src': 'reports/project-update/data/comparison.csv', 'box': (7.75, 1.5, 5.05, 2.75),
         'title': 'Best config per method (original frame S = {{so}})',
         'columns': ['method', 'best config', 'S train', 'validation'], 'colors': True,
         'headers': {'S train': 'S', 'validation': 'validation'}},
        {'kind': 'cards', 'box': (7.75, 4.6, 5.05, 1.75), 'items': [
            ('Insight: the detector appears to set the ceiling',
             'Best configs recover detections that preprocessing lost ({{dr}} of 90 vs the original\'s {{do}}), '
             'but quality per detected ball stays at {{qr}}. Cleaner images alone do not push far past what YOLO already finds, '
             'so next we fine-tune it on a small scale.')]}],
    8: [{'kind': 'cards', 'box': (0.55, 1.95, 5.95, 4.35), 'title': 'What we learned', 'items': [
            ('Current preprocessing has not shown a consistent improvement',
             'With the four implemented methods tuned, the best configs roughly match the original frames on '
             'training, and most fall behind on validation. The zero-shot detector does not appear to reward cleaner images.'),
            ('Our labels and dataset can improve',
             'Labels were made in-house (AI-assisted, checked by our team) without a rigorous protocol, '
             'and 100 frames from two sessions is a small dataset.'),
            ('Validation is small and shifted',
             '10 frames from another session, at a different resolution and input type, so differences mix '
             'method effects with domain shift.')]},
        {'kind': 'cards', 'box': (6.85, 1.95, 5.95, 4.35), 'title': 'Next steps', 'items': [
            ('Small-scale YOLO fine-tune',
             'Adapt the detector to pickleballs, then rerun the same paired comparison to see whether '
             'preprocessing helps a detector that knows the target.'),
            ('Finish the in-progress methods, then learning-based ones',
             'Complete Uformer (learned flare removal) and colour decorrelation, then try further learned '
             'enhancement, deblurring and colour methods for the three problems.'),
            ('More and better data',
             'Collect more sessions, including daytime play, label them more carefully, and keep a new held-out '
             'session as the final test set.')]}],
    9: [{'kind': 'kv', 'box': (0.55, 1.5, 4.3, 2.6), 'title': 'Threshold and run record', 'rows': [
            ('threshold', '{{thr}} (identity / train F1 {{f1}})'), ('code commit', '{{commit}}'),
            ('label revision', '{{label_rev}}'), ('best configs', 'highest S on 90 training frames')]},
         {'kind': 'table', 'src': 'reports/project-update/data/validation-best.csv', 'box': (5.1, 1.5, 7.7, 2.6),
          'title': 'Best configs on the 10 validation frames (run once, after selection)',
          'columns': ['method', 'best config', 'found', 'original', 'ΔS', '95% CI', 'verdict']},
         {'kind': 'note', 'box': (5.1, 4.25, 7.7, 0.5),
          'text': 'ΔS = mean change in conf × IoU vs the original frame; CI from 10,000 bootstrap resamples (seed 253). '
                  'Validation is 1080p HLG from another session; training is 4K SDR.'},
         {'kind': 'image', 'src': F + 'validation-forest.png', 'box': (5.1, 4.75, 7.7, 1.6)}],
}


def rgb(h):
    return RGBColor.from_string(h)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def text(slide, x, y, w, h, s, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    for i, line in enumerate(s.split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line
        r.font.size, r.font.bold, r.font.italic = Pt(size), bold, italic
        r.font.color.rgb, r.font.name = rgb(color), 'Calibri'
    return tb


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, width=1.0, radius=0.06):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Pt(width)
    else:
        s.line.fill.background()
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.shadow.inherit = False
    return s


def fmt(value, f):
    if value in ('', None) or not f:
        return value
    return format(float(value), f)


def pending(slide, box, col, src):
    x, y, w, h = box
    r = rect(slide, x, y, w, h, PAPER, line=col)
    r.line.dash_style = 4
    text(slide, x + 0.15, y + h / 2 - 0.35, w - 0.3, 0.7, 'Scores pending\n' + src, 12, color=GRAY,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def fit_image(slide, path, box):
    from PIL import Image
    x, y, w, h = box
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def panel_title(slide, x, y, w, title, col):
    text(slide, x, y, w, 0.34, title, 13, bold=True, color=col)
    return 0.38


def render_table(slide, p, col, used, values=None):
    src = ROOT / p['src']; used.add(p['src'])
    with open(src, newline='') as f:
        rows = [r for r in csv.DictReader(f) if p.get('rows', lambda r: True)(r)]
    extra = p.get('extra', [])
    rows = rows + [dict(e, _pending=True) for e in extra]
    x, y, w, h = p['box']
    if p.get('title'):
        title = re.sub(r'\{\{(\w+)\}\}', lambda m: str((values or {}).get(m.group(1), '…')), p['title'])
        y += panel_title(slide, x, y, w, title, col); h -= 0.38
    cols, heads, fmts = p['columns'], p.get('headers', {}), p.get('formats', {})
    n = len(rows) + 1
    row_h = min(0.4, h / n)
    size = 12 if row_h >= 0.36 else (11 if row_h >= 0.3 else 10)
    shape = slide.shapes.add_table(n, len(cols), Inches(x), Inches(y), Inches(w), Inches(row_h * n))
    tbl = shape.table
    first = tbl.first_row
    fixed = []   # give label columns room; split the rest evenly
    if cols[0] == 'method' and len(cols) > 2:
        fixed = [1.3] + ([0.95] if cols[1] == 'split' else ([1.45] if cols[1] == 'setting' else []))
    elif cols[0] == 'config':
        fixed = [1.85]
    if p.get('colors'):
        fixed = [1.25, 2.3, 0.6]
    if fixed:
        for j, fw in enumerate(fixed):
            tbl.columns[j].width = Inches(fw)
        for j in range(len(fixed), len(cols)):
            tbl.columns[j].width = Inches((w - sum(fixed)) / (len(cols) - len(fixed)))
    for i in range(n):
        tbl.rows[i].height = Inches(row_h)
        for j, c in enumerate(cols):
            cell = tbl.cell(i, j)
            pend = i > 0 and (rows[i - 1].get('_pending') or (p.get('colors') and rows[i - 1].get('best config') == 'to be added'))
            val = heads.get(c, c.replace('_', ' ')) if i == 0 else (
                str(rows[i - 1].get(c, '')) if pend else str(fmt(rows[i - 1].get(c, ''), fmts.get(c))))
            cell.text = val
            cell.margin_left = cell.margin_right = Inches(0.05)
            cell.margin_top = cell.margin_bottom = Inches(0.01)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(INK if i == 0 else (PAPER if i % 2 else ALT))
            for para in cell.text_frame.paragraphs:
                para.alignment = PP_ALIGN.LEFT if j < 2 else PP_ALIGN.RIGHT
                for r in para.runs:
                    r.font.size, r.font.name = Pt(size), 'Calibri'
                    r.font.bold = i == 0
                    r.font.italic = bool(pend)
                    color = 'FFFFFF' if i == 0 else (GRAY if pend else INK)
                    if p.get('colors') and i > 0 and not pend:
                        if c == 'method':
                            color = OWNER_COLOR.get(val, INK); r.font.bold = True
                        elif c == 'validation':
                            color = {'≈ original': '0F7C80', 'lower': 'B42318', 'higher': '0F7C80'}.get(val, INK); r.font.bold = True
                    r.font.color.rgb = rgb(color)
            if pend and j == 2 and not p.get('colors'):
                cell.merge(tbl.cell(i, len(cols) - 1))
                break
    del first


def render_pairs(slide, p, col, used):
    """One row per owner: name, then a chip per method (filled = runs, dashed = pending)."""
    used.add(p['src'])
    with open(ROOT / p['src'], newline='') as f:
        rows = list(csv.DictReader(f))
    x, y, w, h = p['box']
    y += panel_title(slide, x, y, w, p['title'], col)
    full = {'Yu-Shu': 'Yu-Shu Chen', 'Chi-Han': 'Chi-Han Chiu', 'Yuan Lin': 'Yuan Lin Huang'}
    rh = (h - 0.4) / len(rows)
    chip_w = (w - 1.35 - 0.15) / 2
    for i, r in enumerate(rows):
        ry = y + i * rh
        c = PRESENTER.get(full.get(r['owner'], ''), GRAY)
        text(slide, x, ry, 1.3, rh - 0.1, f"{r['owner']}\n{r['failure mode']}", 12, bold=False, color=INK,
             anchor=MSO_ANCHOR.MIDDLE)
        for j in (1, 2):
            cx = x + 1.35 + (j - 1) * (chip_w + 0.15)
            runs = r[f'status {j}'] == 'runs'
            chip = rect(slide, cx, ry + 0.06, chip_w, rh - 0.18, c if runs else PAPER, line=None if runs else c,
                        radius=0.25, width=1.5)
            if not runs:
                chip.line.dash_style = 4
            text(slide, cx, ry + 0.06, chip_w, rh - 0.18, f"{r[f'method {j}']}\n{'runs' if runs else 'in progress'}", 12,
                 bold=runs, color='FFFFFF' if runs else c, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def render_kv(slide, p, col, values):
    x, y, w, h = p['box']
    rect(slide, x, y, w, h, PAPER, line=LINE)
    yy = y + 0.1 + panel_title(slide, x + 0.12, y + 0.08, w - 0.24, p['title'], col)
    row_h = (h - (yy - y) - 0.08) / len(p['rows'])
    for k, v in p['rows']:
        v = re.sub(r'\{\{(\w+)\}\}', lambda m: str(values.get(m.group(1), "…")), v)
        text(slide, x + 0.12, yy, 1.45, row_h, k, 12, color=GRAY)
        text(slide, x + 1.55, yy, w - 1.7, row_h, v, 12, color=INK)
        yy += row_h


def render_cards(slide, p, col, values=None):
    x, y, w, h = p['box']
    fill = lambda t: re.sub(r'\{\{(\w+)\}\}', lambda m: str((values or {}).get(m.group(1), '…')), t)
    if p.get('title'):
        text(slide, x, y - 0.42, w, 0.36, p['title'], 16, bold=True, color=INK)
    n = len(p['items']); gap = 0.14
    ch = (h - gap * (n - 1)) / n
    for i, (head, body) in enumerate(p['items']):
        cy = y + i * (ch + gap)
        rect(slide, x, cy, w, ch, PAPER, line=LINE)
        rect(slide, x, cy, 0.07, ch, col, shape=MSO_SHAPE.RECTANGLE)
        text(slide, x + 0.2, cy + 0.08, w - 0.3, 0.32, fill(head), 13, bold=True, color=INK if col == GRAY else col)
        text(slide, x + 0.2, cy + 0.4, w - 0.3, ch - 0.45, fill(body), 12, color=INK)


def chrome(slide, sl, n_total):
    who = sl.extra.get('presenter', '')
    col = PRESENTER.get(who, GRAY)
    rect(slide, 0, 0, 0.16, H, col, shape=MSO_SHAPE.RECTANGLE)
    tag = sl.extra.get('section', '') if who in ('backup', 'unassigned') else f"{sl.extra.get('section', '')}  ·  {who}"
    text(slide, 0.55, 0.14, 9, 0.3, tag.upper(), 10.5, bold=True, color=col)
    if not PRESENT:
        rect(slide, W - 1.75, 0.18, 1.2, 0.3, STATUS[sl.status], radius=0.5)
        text(slide, W - 1.75, 0.18, 1.2, 0.3, sl.status.upper(), 9.5, bold=True, color='FFFFFF',
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    return col


def render_content(slide, sl, values, n_total, used):
    col = chrome(slide, sl, n_total)
    # Slides show a formal section title; the claim sentence lives in the spec and speaker notes.
    claim = sl.extra.get('title') or re.sub(r'\{\{(\w+)\}\}', lambda m: str(values.get(m.group(1), "…")), sl.claim)
    take = re.sub(r'\{\{(\w+)\}\}', lambda m: str(values.get(m.group(1), "…")), sl.takeaway)
    if PRESENT:   # Keynote-style title: larger and higher
        text(slide, 0.55, 0.3, W - 1.1, 0.8, claim, 30, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    else:
        text(slide, 0.55, 0.45, W - 2.6, 0.95, claim, 24, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    for p in LAYOUTS.get(sl.number, []):
        if 'src' in p and not (ROOT / p['src']).exists():
            pending(slide, p['box'], col, p['src'])
        elif p['kind'] == 'image':
            used.add(p['src']); fit_image(slide, ROOT / p['src'], p['box'])
        elif p['kind'] == 'table':
            render_table(slide, p, col, used, values)
        elif p['kind'] == 'kv':
            render_kv(slide, p, col, values)
        elif p['kind'] == 'cards':
            render_cards(slide, p, col, values)
        elif p['kind'] == 'note':
            x, y, w, h = p['box']
            text(slide, x, y, w, h, p['text'], 10, color=GRAY, italic=True)
        elif p['kind'] == 'pairs':
            render_pairs(slide, p, col, used)
    if sl.status == 'planned' and not LAYOUTS.get(sl.number):
        rect(slide, 0.55, 1.5, W - 1.1, 4.8, PAPER, line=col)
        text(slide, 0.8, 1.7, W - 1.6, 2, f'RESERVED · {sl.evidence}\nsource: {sl.source}', 14, color=GRAY)
    rect(slide, 0.55, 6.5, W - 1.1, 0.68, PAPER, line=LINE)
    rect(slide, 0.55, 6.5, 0.07, 0.68, col, shape=MSO_SHAPE.RECTANGLE)
    text(slide, 0.75, 6.5, W - 1.5, 0.68, take, 13.5, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, W - 1.6, 7.2, 1.1, 0.25, PAGE_LABEL.get(sl.number, f'{sl.number} / {n_total}'), 9, color=GRAY,
         align=PP_ALIGN.RIGHT)


def seconds(sl):
    m = re.search(r'~(\d+)\s*s', sl.purpose)
    return int(m.group(1)) if m else 0


def render_title(slide, deck):
    # full-bleed photo strip on the right: the three failure modes from our own footage
    strip_w = 2.5
    for i, name in enumerate(('case_glare.png', 'case_blur.png', 'case_background.png')):
        slide.shapes.add_picture(str(ROOT / 'reports/proposal/figures' / name), Inches(W - strip_w), Inches(i * H / 3),
                                 Inches(strip_w), Inches(H / 3))
    for i in (1, 2):
        rect(slide, W - strip_w, i * H / 3 - 0.02, strip_w, 0.04, BG, shape=MSO_SHAPE.RECTANGLE)
    x, tw = 0.85, W - strip_w - 1.5
    text(slide, x, 0.75, tw, 0.4, 'COURTREF', 15, bold=True, color=INK)
    text(slide, x, 1.12, tw, 0.35, 'ECE 253  ·  Project update', 13, color=GRAY)
    text(slide, x, 2.25, tw, 1.7, 'Image Preprocessing for\nRobust Pickleball Detection', 40, bold=True)
    text(slide, x, 3.95, tw, 0.95, 'Glare, motion blur and look-alike backgrounds: six preprocessing methods,\n'
         'one frozen YOLO11n detector, first scores on human-reviewed labels.', 16, color=GRAY)
    rect(slide, x + 0.06, 5.25, 1.6, 0.04, INK, shape=MSO_SHAPE.RECTANGLE)
    text(slide, x, 5.42, tw, 0.4, 'Yu-Shu Chen   ·   Chi-Han Chiu   ·   Yuan Lin Huang', 17, color=INK)
    text(slide, x, 5.85, tw, 0.35, 'November 17, 2026', 13, color=GRAY)


def render_storyline(slide, deck):
    talk = [s for s in deck.slides if s.extra.get('section') != 'Backup']
    backup = [s for s in deck.slides if s.extra.get('section') == 'Backup']
    total = sum(seconds(s) for s in talk)
    text(slide, 0.6, 0.4, 7, 0.6, 'Storyline', 30, bold=True)
    text(slide, 6.5, 0.55, W - 7.1, 0.4, f'{len(talk)} slides  ·  {total // 60}:{total % 60:02d} min',
         14, color=GRAY, align=PP_ALIGN.RIGHT)
    # column grid (inches): start, presenter, section, #, slide, duration
    cx = {'start': 0.6, 'bar': 1.55, 'who': 1.72, 'sec': 3.85, 'num': 6.35, 'slide': 6.85, 'dur': 11.7}
    right = W - 0.6
    y0, rh = 1.45, 0.5
    for key, label, align in (('start', 'START', PP_ALIGN.LEFT), ('who', 'PRESENTER', PP_ALIGN.LEFT),
                              ('sec', 'SECTION', PP_ALIGN.LEFT), ('num', '#', PP_ALIGN.LEFT),
                              ('slide', 'SLIDE', PP_ALIGN.LEFT)):
        text(slide, cx[key], y0, 2.2, 0.3, label, 10, bold=True, color=GRAY, align=align)
    text(slide, cx['dur'], y0, right - cx['dur'], 0.3, 'TIME', 10, bold=True, color=GRAY, align=PP_ALIGN.RIGHT)
    rect(slide, 0.6, y0 + 0.34, right - 0.6, 0.02, INK, shape=MSO_SHAPE.RECTANGLE)
    y_first = y0 + 0.42
    mid = MSO_ANCHOR.MIDDLE
    # one continuous colour bar and one name per presenter run
    runs, start = [], 0
    for i in range(1, len(talk) + 1):
        if i == len(talk) or talk[i].extra.get('presenter') != talk[start].extra.get('presenter'):
            runs.append((start, i)); start = i
    for a, b in runs:
        who = talk[a].extra.get('presenter', '')
        col = PRESENTER.get(who, GRAY)
        rect(slide, cx['bar'], y_first + a * rh + 0.08, 0.07, (b - a) * rh - 0.16, col, shape=MSO_SHAPE.RECTANGLE)
        if who == 'unassigned':
            text(slide, cx['who'], y_first + a * rh, 2.1, rh, UNASSIGNED, 13, color=GRAY, anchor=mid, italic=True)
        else:
            text(slide, cx['who'], y_first + a * rh, 2.1, rh, who, 13, bold=True, color=col, anchor=mid)
    y, t, prev = y_first, 0, None
    for i, sl in enumerate(talk):
        sec = sl.extra.get('section', '')
        if sec != prev:
            if prev is not None:
                rect(slide, 0.6, y - 0.008, right - 0.6, 0.016, LINE, shape=MSO_SHAPE.RECTANGLE)
            text(slide, cx['sec'], y, 2.45, rh, sec, 13, color=INK, anchor=mid)
        text(slide, cx['start'], y, 0.9, rh, f'{t // 60}:{t % 60:02d}', 12, color=GRAY, anchor=mid)
        text(slide, cx['num'], y, 0.45, rh, str(sl.number), 13, color=GRAY, anchor=mid)
        text(slide, cx['slide'], y, 4.6, rh, sl.extra.get('short', sl.claim), 14, color=INK, anchor=mid)
        if sl.status == 'planned':
            text(slide, cx['slide'] + 3.6, y, cx['dur'] - cx['slide'] - 3.7, rh, 'scores pending', 11,
                 color=GRAY, anchor=mid, italic=True)
        text(slide, cx['dur'], y, right - cx['dur'], rh, f'{seconds(sl)} s', 12, color=GRAY, anchor=mid, align=PP_ALIGN.RIGHT)
        t += seconds(sl); y += rh; prev = sec
    rect(slide, 0.6, y + 0.02, right - 0.6, 0.02, INK, shape=MSO_SHAPE.RECTANGLE)
    text(slide, cx['start'], y + 0.08, 0.9, 0.4, f'{t // 60}:{t % 60:02d}', 12, bold=True, color=INK)
    text(slide, cx['slide'], y + 0.08, 4.5, 0.4, 'end of talk', 12, color=GRAY)
    for sl in backup:
        y += 0.5
        text(slide, cx['who'], y, 2.1, 0.4, 'Backup', 12, bold=True, color=GRAY)
        text(slide, cx['num'], y, 0.45, 0.4, str(sl.number), 12, color=GRAY)
        text(slide, cx['slide'], y, 4.8, 0.4, sl.extra.get('short', sl.claim) + '  (questions only)', 12, color=GRAY)


def main():
    global PRESENT, OUT
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--present', action='store_true')
    ap.add_argument('--page-label', action='append', default=[])
    ap.add_argument('--out')
    a = ap.parse_args()
    PRESENT = a.present
    PAGE_LABEL.update({int(k): v for k, v in (x.split('=', 1) for x in a.page_label)})
    alternate = a.out is not None
    if alternate:
        OUT = Path(a.out).resolve()
    deck = specmod.parse(HERE / 'deck_spec.md')
    manifest = json.loads(MANIFEST.read_text())
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    blank = prs.slide_layouts[6]

    def new_slide():
        s = prs.slides.add_slide(blank)
        s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(BG)
        return s

    render_title(new_slide(), deck)
    render_storyline(new_slide(), deck)
    records = []
    for sl in deck.slides:
        values, used = {}, set()
        for e in manifest.get('slides', {}).get(str(sl.number), []):
            if e['kind'] == 'values' and not (ROOT / e['source']).exists():
                values.update({k: '…' for k in e['keys']})
            elif e['kind'] == 'values':
                used.add(e['source'])
                for k, ks in e['keys'].items():
                    values[k] = resolve_value(ROOT, e, ks)
        render_content(new_slide(), sl, values, len(deck.slides), used)
        records.append({'slide': sl.number, 'files': [{'source': u, 'sha256': sha256(ROOT / u)} for u in sorted(used)]})
    prs.save(str(OUT))
    if alternate:          # presentation-only render: leave the evidence manifest untouched
        print('rendered', len(deck.slides) + 2, 'slides to', OUT)
        return
    manifest.setdefault('builds', []).append({'built': dt.datetime.now().isoformat(timespec='seconds'),
                                              'renderer': 'reports/project-update/render_deck.py',
                                              'output': str(OUT.relative_to(ROOT)), 'records': records})
    MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n')
    print('rendered', len(deck.slides) + 2, 'slides')


if __name__ == '__main__':
    main()
