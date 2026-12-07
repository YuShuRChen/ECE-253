"""Bring the final deck's shared slides up to date (title, setup, dataset, limitations).

Edits ece253-project-final-present.pptx in place. Text keeps each box's original formatting;
member result slides are not touched except slide 9's page number. Safe to rerun.

    uv run --frozen --with python-pptx python reports/final-presentation/shared-slides/update_shared_slides.py [--date "Month D, YYYY"]

Sources of every number (see CHANGES.md):
- deblurring: workspaces/deblurring/experiments/train-sweep-v3 (slide 8; validation merge: 14 vs 11 balls,
  validation-results-by-subset-posthoc.csv, new frames);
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
    'discussion': (
        'to be assigned · 55 s\n\n'
        'To wrap up, one artifact at a time. Glare and low light: [TBD]. '
        'Motion blur: at full strength, Wiener and RL visibly sharpen every ball, but S did not follow. Our one '
        'fixed kernel is likely too long for the 1080p streaks, so those frames ring, and YOLO shrinks each frame '
        'to 1280 pixels and misses even nearly round balls two times in three. '
        'Look-alike background: the gain comes from equalising the blue-yellow '
        'b-star channel; lightness alone stays within noise. Plain decorrelation compressed brightness '
        'contrast by about forty percent and dropped borderline balls. With a YOLO fine-tuned on our training '
        'frames, no contrast setting is confirmed, and decorrelation adds false alarms. '
        "Thank you, we're happy to take questions."),
}

TEXT = {
    'title': {'TextBox 7': 'ECE 253  ·  Final presentation'},
    'Dataset': {'TextBox 15': '291 AI-drafted ball labels, each reviewed by one of us'},
    'discussion': {
        'TextBox 2': 'COMPARISON AND DISCUSSION',
        'TextBox 5': 'Discussion and Limitations',
        'TextBox 9': 'Only contrast enhancement beat the original on training',
        'TextBox 10': 'With the pretrained YOLO, tuned CLAHE → decorrelation beats the original on training '
                      '(S 0.133 vs 0.122, CI above 0). Tuned MSR stays below it (0.099), and so does deblurring '
                      '(ΔS −0.010 Wiener, −0.008 RL). Deblurring lead: on 32 new validation frames, merging the '
                      'original and RL ★ detections finds 14 vs 11 balls.',
        'TextBox 14': 'Labels are AI drafts reviewed by one of us; no second review yet. 291 frames from three '
                      'sessions is still small, and glare and contrast were scored on the first 100 frames only.',
        'TextBox 18': '10 frames from another session, at a different resolution and input type, so method effects '
                      "mix with domain shift. Deblurring's 32 new validation frames share a session with training "
                      'clips. No independent test set yet.',
        'TextBox 19': 'Discussion by artifact',
        'TextBox 22': 'Glare and low light',
        'TextBox 23': '[TBD]',
        'TextBox 26': 'Motion blur: sharper to the eye, not to YOLO',
        'TextBox 27': 'Full-strength Wiener and RL sharpen every training ball (edge gradient 1.6–2.5×). The score '
                      'did not follow: one fixed 7–11\u00a0px kernel fits 4K streaks (~10\u00a0px) but likely overshoots '
                      "1080p ones (~5\u00a0px) and rings, and YOLO shrinks frames to 1280\u00a0px and finds even near-round "
                      'balls only 24 of 71 times.',
        'TextBox 30': 'Look-alike background: the gain is in colour, not lightness',
        'TextBox 31': 'The gain comes from CLAHE on the blue–yellow b* channel; CLAHE on lightness alone stays '
                      'within noise of the original. Plain decorrelation cuts brightness contrast by ~40\u00a0% and '
                      'drops borderline balls. With a fine-tuned YOLO no setting shows a confirmed gain, and '
                      'decorrelation adds false alarms (16–18 boxes vs 11).',
        'TextBox 34': 'Glare and low light: [TBD]. Motion blur: deblurring visibly sharpens the ball, but one fixed '
                      'kernel and the pretrained YOLO kept that from raising the score. Look-alike background: colour CLAHE '
                      'gave the only training gain, which a fine-tuned YOLO does not confirm.',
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
    if texts.get('TextBox 2', '').startswith('COMPARISON AND'):   # last page; its title changed on 2026-12-06
        return 'discussion'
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
