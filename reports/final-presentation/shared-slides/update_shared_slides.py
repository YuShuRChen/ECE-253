"""Bring the final deck's shared slides up to date (title, setup, dataset, limitations).

Edits ece253-project-final-present.pptx in place. Text keeps each box's original formatting;
member result slides are not touched except slide 9's page number. Safe to rerun.

    uv run --frozen --with python-pptx python reports/final-presentation/shared-slides/update_shared_slides.py [--date "Month D, YYYY"]

Sources of every number (see CHANGES.md):
- deblurring: workspaces/deblurring/experiments/train-sweep-v3 (slide 8);
- contrast: workspaces/contrast/experiments/contrast-combo-v1 and finetune-a-v1 (slide 9);
- illumination: slide 7 (MSR best S 0.099; Uformer in progress);
- data: data/manifests/eleven-v1-review1.json, seven100-v1-review1.json, eleven-v1-release.json.
Run make_dataset_figure.py first (writes dataset.png).
"""
import argparse
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DECK = ROOT / 'reports/final-presentation/ece253-project-final-present.pptx'
DATASET_PNG = HERE / 'dataset.png'

NOTES = {
    'Objective and Evaluation': (
        'to be assigned · 35 s\n\n'
        'Our goal is to make a pickleball detector more robust under three conditions: glare, motion blur and '
        'low contrast. We keep one YOLO11n detector fixed and run it on each frame twice: once unchanged and '
        'once after preprocessing. Since only the image changes, any difference belongs to the method. We report '
        'recall, mean IoU and a selection score S: confidence times IoU, averaged over all frames, with a missed '
        'ball counting as zero. Even on the original frames, the off-the-shelf detector finds only 43 of our '
        'first 90 training balls.'),
    'Artifact 1': (
        'to be assigned · 35 s\n\n'
        'The first problem is glare. Court lights create halos and uneven lighting. They lower the contrast '
        'between the ball and its background, can hide the ball, and add bright shapes that distract the '
        'detector. We test two fixes. Multiscale Retinex normalises the illumination at several spatial scales. '
        'The Flare7k++ Uformer is a pretrained network that removes optical flare.'),
    'Artifact 2': (
        'to be assigned · 35 s\n\n'
        'The second problem is motion blur. A fast ball moves during the exposure and smears into a streak, so '
        'its edges weaken and its shape changes. The detector can then miss it or draw a poor box. We test two '
        'deconvolution methods. Wiener deconvolution inverts an assumed blur kernel, with regularisation to limit '
        'noise. Richardson–Lucy restores the image iteratively, and stopping early limits noise and artifacts.'),
    'Artifact 3': (
        'to be assigned · 35 s\n\n'
        'The third problem is low contrast. The yellow-green ball can blend into grass, the court surface or '
        'clothing of a similar colour, which makes its edges hard to see. We test two methods. Luminance CLAHE '
        'boosts local lightness contrast, with a clip limit to restrain noise. Regularised colour decorrelation '
        'stretches weak colour differences while limiting channel gain and colour shifts.'),
    'Dataset': (
        'to be assigned · 35 s\n\n'
        'All data are our own recordings. The first set has 100 frames: 90 training frames from four 4K videos, '
        'and 10 validation frames from three HLG videos recorded in another session. In December we added '
        'eleven clips from a new session: 156 training and 35 validation frames. Here we split by clip, so this '
        'validation set is not independent of training. Every label started as an AI draft and was reviewed by '
        'one of us. So far, only the deblurring results use the new frames.'),
    'Limitations and Next Steps': (
        'to be assigned · 55 s\n\n'
        'To wrap up. After tuning, only contrast enhancement beat the original frames: CLAHE followed by '
        'decorrelation raises S from 0.122 to 0.133 on training. Glare correction with Retinex and deblurring '
        'stay below the original. A YOLO fine-tuned on our 90 training frames changes much more: validation S '
        'rises from 0.14 to 0.35, and with that detector the contrast gain is no longer confirmed. Our data also '
        'limit us. Each label was reviewed by one person, glare and contrast used only the first 100 frames, and '
        'validation is small and not independent. Next, we test glare and deblurring with the fine-tuned '
        'detector, finish the Uformer and try other learning-based methods, and record a held-out test session '
        "that includes daytime play. Thank you, we're happy to take questions."),
}

TEXT = {
    'title': {'TextBox 7': 'ECE 253  ·  Final presentation'},
    'Dataset': {'TextBox 15': '291 AI-drafted ball labels, each reviewed by one of us'},
    'Limitations and Next Steps': {
        'TextBox 9': 'Only contrast enhancement beat the original frames',
        'TextBox 10': 'With the pretrained YOLO, tuned CLAHE → decorrelation beats the original on training '
                      '(S 0.133 vs 0.122, CI above 0). Tuned MSR stays below it (0.099), and so does deblurring '
                      'on 246 training frames (ΔS −0.010 Wiener, −0.008 RL).',
        'TextBox 14': 'Labels are AI drafts reviewed by one of us; no second review yet. 291 frames from three '
                      'sessions is still small, and glare and contrast were scored on the first 100 frames only.',
        'TextBox 18': '10 frames from another session, at a different resolution and input type, so method effects '
                      "mix with domain shift. Deblurring's 32 new validation frames share a session with training "
                      'clips. No independent test set yet.',
        'TextBox 22': 'Small-scale YOLO fine-tune: first result',
        'TextBox 23': 'YOLO11n fine-tuned on the 90 training frames lifts validation S from 0.14 to 0.35. With it, '
                      'contrast preprocessing shows no confirmed gain (all CIs include 0, 10 frames). Next: test '
                      'glare and deblurring with it.',
        'TextBox 27': 'Finish the Flare7k++ Uformer for glare, then try learned deblurring for motion blur and '
                      'learned colour/contrast enhancement for look-alike backgrounds.',
        'TextBox 31': 'Eleven clips from a new session (191 frames) were added in December. Still needed: daytime '
                      'play, a second label review, and a new held-out session as the final test set.',
        'TextBox 34': 'Tuned preprocessing beat the original frames only for contrast, by a small margin that a '
                      'fine-tuned YOLO does not confirm; next we test glare and deblurring with the fine-tuned '
                      'detector, try learning-based methods and add a held-out test session.',
    },
}


def by_name(slide, name):
    found = [sh for sh in slide.shapes if sh.name == name]
    assert len(found) == 1, (name, len(found))
    return found[0]


def set_text(shape, text):
    """Replace the text but keep the first run's formatting (same helper as make_slide.py)."""
    paragraphs = shape.text_frame.paragraphs
    for p in paragraphs[1:]:
        p._p.getparent().remove(p._p)
    runs = paragraphs[0].runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def slide_key(slide):
    texts = {sh.name: sh.text_frame.text for sh in slide.shapes if sh.has_text_frame}
    if texts.get('TextBox 6') == 'COURTREF':
        return 'title'
    if texts.get('TextBox 2', '').startswith('CONTRAST') and texts['TextBox 2'].endswith('UPDATE'):
        return 'contrast update'
    return texts.get('TextBox 5')


def replace_picture(slide, name, image, center_on_old=True):
    """Swap a picture for a new image at the same width and z-order, centred on the old one."""
    old = by_name(slide, name)
    tree = old._element.getparent()
    index = list(tree).index(old._element)
    old_rid = old._element.find('.//' + qn('a:blip')).get(qn('r:embed'))
    center = old.top + old.height // 2
    pic = slide.shapes.add_picture(str(image), old.left, old.top, width=old.width)
    if center_on_old:
        pic.top = center - pic.height // 2
    tree.remove(pic._element)
    tree.insert(index, pic._element)
    tree.remove(old._element)
    if pic._element.find('.//' + qn('a:blip')).get(qn('r:embed')) != old_rid:
        slide.part.drop_rel(old_rid)
    pic.name = name
    return pic


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', help='presentation date for the title slide, e.g. "December 9, 2026"')
    args = ap.parse_args()
    prs = Presentation(DECK)
    slides = {}
    for s in prs.slides:
        slides.setdefault(slide_key(s), s)
    missing = [k for k in [*NOTES, *TEXT, 'contrast update'] if k not in slides]
    assert not missing, f'slides not found: {missing}'

    for key, boxes in TEXT.items():
        for name, text in boxes.items():
            set_text(by_name(slides[key], name), text)
    by_name(slides['title'], 'TextBox 7').width = Inches(3.6)  # was 2.36 in: "Final presentation" wrapped
    if args.date:
        set_text(by_name(slides['title'], 'TextBox 12'), args.date)
    for key, notes in NOTES.items():
        slides[key].notes_slide.notes_text_frame.text = notes
    pic = replace_picture(slides['Dataset'], 'Picture 6', DATASET_PNG)
    page = by_name(slides['contrast update'], 'TextBox 35')
    if page.text_frame.text == '11 / 11':  # it sits 9th of the 10 visible slides (slide 10 is hidden)
        set_text(page, '9 / 10')

    prs.save(DECK)
    print('wrote', DECK.relative_to(ROOT), '| slides:', len(prs.slides),
          f'| dataset figure at y {Emu(pic.top).inches:.2f}-{Emu(pic.top + pic.height).inches:.2f} in',
          '| date:', args.date or 'unchanged')


if __name__ == '__main__':
    main()
