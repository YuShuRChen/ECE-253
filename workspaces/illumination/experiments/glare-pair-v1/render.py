"""Render saved full-frame outputs, native crops and prediction diagnostics."""
import html
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ece253.data import sha256

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
LABELS = {'original': 'Original', 'msr': 'MSR', 'msr_adapted': 'Adapted MSR',
          'uformer': 'Uformer', 'uformer_adapted': 'Adapted Uformer'}


def confidence(value):
    return f'{value:.3f}' if value is not None else 'No box ≥ 0.05'


def main():
    record = json.loads((HERE / 'record.json').read_text())
    measurements = json.loads((HERE / 'measurements.json').read_text())
    assert measurements['all_ten_outputs_verified']
    assert sha256(HERE / 'record.json') == measurements['run_record_sha256']
    assert sha256(HERE / 'analyze.py') == measurements['analysis_script_sha256']
    assert sha256(HERE / 'summary.csv') == measurements['summary_sha256']
    output = ROOT / record['run_root']
    assets = output / 'inspection'
    values = {(r['target'], r['arm']): r for r in measurements['measurements']}
    font = ImageFont.load_default(size=21)
    # Follow-up inspection of extra control-frame boxes, explicitly post hoc.
    extra_roi = [1690, 315, 1775, 390]
    extra_crop = [1400, 80, 2050, 680]
    extra = {'selection_stage': 'post hoc, after observing extra MSR control-frame boxes; no settings changed',
             'annotation_status': 'AI-proposed flare identity, human review pending',
             'frame_id': 'IMG_0530_f000030', 'region_xyxy': extra_roi, 'context_crop_xyxy': extra_crop, 'arms': {}}
    extra_strip = Image.new('RGB', (2500, 550), '#f3f1ec')
    extra_draw = ImageDraw.Draw(extra_strip)
    for index, arm in enumerate(record['runs']):
        pred_path = output / arm / 'predictions.json'
        assert sha256(pred_path) == record['runs'][arm]['predictions_sha256']
        pred = next(r for r in json.loads(pred_path.read_text())['frames'] if r['frame_id'] == extra['frame_id'])
        overlapping = [{'box_xyxy': b, 'confidence': c} for b, c in zip(pred['boxes_xyxy'], pred['confidence'])
                       if min(b[2], extra_roi[2]) > max(b[0], extra_roi[0]) and min(b[3], extra_roi[3]) > max(b[1], extra_roi[1])]
        best = max((r['confidence'] for r in overlapping), default=None)
        extra['arms'][arm] = {'best_confidence': best, 'overlapping_predictions': overlapping}
        image = Image.open(output / arm / f"{extra['frame_id']}.png").convert('RGB').crop(extra_crop)
        image.thumbnail((490, 440))
        extra_strip.paste(image, (index * 500 + 5, 65))
        extra_draw.text((index * 500 + 8, 8), LABELS[arm], fill='#18253a', font=font)
        extra_draw.text((index * 500 + 8, 35), f'Region confidence: {confidence(best)}', fill='#455166', font=ImageFont.load_default(size=17))
    extra_strip.save(output / 'E3-flare-posthoc.jpg', quality=96)
    (HERE / 'posthoc-inspection.json').write_text(json.dumps(extra, indent=2) + '\n')
    rows = []
    for arm in record['runs']:
        g, e = values['G1', arm], values['E3', arm]
        rows.append('<tr>' + ''.join(f'<td>{html.escape(str(v))}</td>' for v in [LABELS[arm],
                    confidence(g['best_confidence_overlapping_inspection_region']),
                    'Yes' if g['boxes_overlapping_region_at_025'] else 'No',
                    confidence(e['best_confidence_overlapping_inspection_region']),
                    confidence(extra['arms'][arm]['best_confidence']),
                    e['boxes_full_frame_at_025'],
                    f"{g['image_mean_abs_rgb_change_0_255']:.3f} / {e['image_mean_abs_rgb_change_0_255']:.3f}"]) + '</tr>')
    sections = []
    contact_paths = []
    for target in record['targets']:
        key, fid = target['candidate_id'], target['frame_id']
        crop, roi = target['context_crop_xyxy'], target['inspection_roi_xyxy']
        original = np.array(Image.open(output / 'original' / f'{fid}.png').convert('RGB'))
        contact = Image.new('RGB', (2500, 550), '#f3f1ec')
        contact_draw = ImageDraw.Draw(contact)
        cards = []
        for index, arm in enumerate(record['runs']):
            path = output / arm / f'{fid}.png'
            image = Image.open(path).convert('RGB')
            image.crop(crop).save(assets / f'{key}-{arm}-raw.png')
            display = image.copy()
            display.thumbnail((1280, 720))
            display.save(assets / f'{key}-{arm}-full-preview.jpg', quality=93)
            pred_path = output / arm / 'predictions.json'
            assert sha256(pred_path) == record['runs'][arm]['predictions_sha256']
            pred = next(r for r in json.loads(pred_path.read_text())['frames'] if r['frame_id'] == fid)
            assert sha256(path) == pred['processed_sha256']
            overlay = image.copy()
            draw = ImageDraw.Draw(overlay)
            draw.rectangle(roi, outline='#00c5ed', width=3)
            for box, conf in zip(pred['boxes_xyxy'], pred['confidence']):
                color = '#37ed65' if conf >= .25 else '#ff9f1c'
                draw.rectangle(box, outline=color, width=3)
                draw.text((box[0], max(0, box[1] - 20)), f'{conf:.3f}', fill=color, font=font)
            overlay.crop(crop).save(assets / f'{key}-{arm}-overlay.png')
            overlay.save(assets / f'{key}-{arm}-full-overlay.jpg', quality=94)
            delta = np.abs(np.asarray(image).astype(np.int16) - original.astype(np.int16))
            diff = Image.fromarray(np.clip(delta * 8, 0, 255).astype(np.uint8))
            diff.crop(crop).save(assets / f'{key}-{arm}-difference.png')
            v = values[key, arm]
            thumb = image.crop(crop)
            thumb.thumbnail((490, 440))
            contact.paste(thumb, (index * 500 + 5, 65))
            contact_draw.text((index * 500 + 8, 8), LABELS[arm], fill='#18253a', font=font)
            contact_draw.text((index * 500 + 8, 35), f"Region confidence: {confidence(v['best_confidence_overlapping_inspection_region'])}", fill='#455166', font=ImageFont.load_default(size=17))
            prefix = f'inspection/{key}-{arm}'
            cards.append(f'''<figure><figcaption><b>{LABELS[arm]}</b><br>Region confidence: {confidence(v['best_confidence_overlapping_inspection_region'])}</figcaption>
<a class="crop-link" href="{prefix}-raw.png" target="_blank"><img class="crop" src="{prefix}-raw.png" data-raw="{prefix}-raw.png" data-overlay="{prefix}-overlay.png" data-difference="{prefix}-difference.png" alt="Saved output crop at native image coordinates"></a>
<p>Crop mean absolute RGB change: {v['region_mean_abs_rgb_change_0_255']:.3f} / 255<br>Full-frame boxes ≥ 0.25: {v['boxes_full_frame_at_025']}</p>
<details><summary>Full image and predictions</summary><a href="{arm}/{fid}.png" target="_blank"><img loading="lazy" src="{prefix}-full-preview.jpg" alt="Full-frame viewing preview"></a><p><a href="{arm}/{fid}.png" target="_blank">Lossless native PNG</a> · <a href="{prefix}-full-overlay.jpg" target="_blank">All prediction boxes</a> · <a href="{arm}/predictions.json">Prediction data</a></p></details></figure>''')
        contact_path = output / f'{key}-comparison.jpg'
        contact.save(contact_path, quality=96)
        contact_paths.append(contact_path)
        topic = 'G1 · spectral flare distraction' if key == 'G1' else 'E3 · detected-ball control'
        checks = measurements['blend_checks'][key]
        sections.append(f'''<section><h2>{topic}</h2><p>{fid} · native 3840 × 2160 · proposed inspection region {roi}. Its input-derived protection-mask mean is {checks['protection_mean_in_inspection_region']:.1f}, so the adapted versions use a 50/50 original/baseline blend in this region.</p><div class="grid">{''.join(cards)}</div><p><a href="inspection/{key}-protection-mask.png" target="_blank">Full input-derived protection mask</a> · <a href="{key}-comparison.jpg" target="_blank">Exported comparison strip</a>. White mask pixels preserve the input; these lamp-core pixels are retained exactly in both adapted outputs.</p></section>''')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Glare example and control: processing comparison</title><style>
body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1800px;margin:auto}p{line-height:1.55}h1{margin-bottom:8px}table{border-collapse:collapse;background:white;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #d8dce0}.grid{display:grid;grid-template-columns:repeat(5,minmax(260px,1fr));gap:12px;overflow:auto}figure{margin:0;padding:12px;background:white;border-radius:7px}.crop{width:100%;height:auto}img{max-width:100%}figcaption{line-height:1.6;margin-bottom:10px}figure p{font-size:14px}a{color:#22599e}.controls{position:sticky;top:0;background:#f3f1ec;padding:16px 0;z-index:2}select{font:inherit;padding:6px}section{margin:35px 0}.notice{background:#e8edf1;padding:14px;border-radius:8px}
</style><main><h1>Glare example and detected-ball control</h1><p>Five arms, the same two full native-resolution SDR images, unchanged method settings, and fresh frozen fine-tuned YOLO predictions. All outputs and both original baselines passed provenance checks. Uformer ran on MPS; the detector ran on CPU.</p>
<table><thead><tr><th>Input</th><th>G1 flare-region confidence</th><th>G1 box ≥ 0.25?</th><th>E3 ball-region confidence</th><th>E3 flare confidence (post hoc)</th><th>E3 full-frame boxes ≥ 0.25</th><th>Full-image mean RGB change: G1 / E3</th></tr></thead><tbody>ROWS</tbody></table>
<p>Confidence is the highest saved prediction overlapping the fixed proposed inspection region, not a verified object match. The inference floor is 0.05; the operating threshold is 0.25. Full-image change is mean absolute encoded-RGB difference on the 0–255 scale; it is not a restoration-quality score.</p>
<div class="notice"><b>What these images show:</b> Uformer changes the image subtly and leaves the broad flare visibly present. Its flare-region prediction falls to 0.245, only about 0.005 below the threshold. MSR produces much stronger tonal/texture changes and lowers this prediction to 0.147, while its control-image box count rises from one to five. Inspection of the extra MSR boxes points to the flare ray and small ground objects. In that control-frame flare region, confidence rises from 0.063 to 0.432. Both adapted versions retain more of the original and leave the G1 flare-region prediction above threshold. Every version retains a prediction on the control ball above threshold. Object/artifact identities await human review.</div>
<div class="controls"><label>Crop display <select id="mode"><option value="raw">Processed image</option><option value="overlay">Recorded boxes + proposed region</option><option value="difference">Absolute difference from original × 8</option></select></label><span> · Green: confidence ≥ 0.25 · Orange: 0.05–0.25 · Cyan: inspection region, not ground truth</span></div>
SECTIONS
<section><h2>Follow-up: flare in the control image</h2><p>This additional region was inspected after observing MSR's extra control-frame boxes. It was not a preselected outcome, and no method settings changed. MSR increases the spectral-flare prediction above the operating threshold here, despite reducing it in G1. The original, adapted MSR and Uformer versions remain below threshold in this region. Confidence is a diagnostic observation, not a verified false-positive count.</p><a href="E3-flare-posthoc.jpg" target="_blank"><img src="E3-flare-posthoc.jpg" alt="Control-frame flare across all five outputs"></a></section>
<p>Processing and detector inference used full frames without inspection boxes or crops. These are two selected development images with pending human review; no AP, recall, precision, S or verified false-positive counts are computed. The mask/blend checks pass exactly. No method setting was tuned from these outcomes.</p><p><a href="measurements.json">Image/box diagnostics and blend verification</a> · <a href="record.json">Frozen run provenance</a></p></main><script>
document.querySelector('#mode').onchange=e=>{for(const img of document.querySelectorAll('.crop')){img.src=img.dataset[e.target.value];img.parentElement.href=img.src;}};
</script></html>'''
    (output / 'index.html').write_text(page.replace('ROWS', ''.join(rows)).replace('SECTIONS', ''.join(sections)))
    (HERE / 'render-record.json').write_text(json.dumps({'renderer_sha256': sha256(Path(__file__)),
        'measurements_sha256': sha256(HERE / 'measurements.json'), 'html_sha256': sha256(output / 'index.html'),
        'posthoc_inspection_sha256': sha256(HERE / 'posthoc-inspection.json'),
        'comparison_strips': {str(p.relative_to(ROOT)): sha256(p) for p in contact_paths}}, indent=2) + '\n')
    print(output / 'index.html')


if __name__ == '__main__':
    main()
