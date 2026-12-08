"""Score and inspect saved paired outputs; no model execution or label editing."""
import csv
import html
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from analysis.best_settings import load, metrics, write_csv
from ece253.data import sha256
from ece253.evaluation import box_iou, match_frame
from ece253.pipeline import capture_source_hashes
from workspaces.illumination.highlights import protection_mask, protected_blend

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
TITLES = {'original': 'Original', 'msr': 'MSR', 'msr_adapted': 'Protected MSR',
          'uformer': 'Native Uformer', 'uformer_adapted': 'Protected native Uformer',
          'uformer_large': 'Large-image Uformer', 'uformer_large_adapted': 'Protected large Uformer',
          'resize_only': 'Resize-only control'}


def main():
    record = json.loads((HERE / 'record.json').read_text())
    output = ROOT / record['run_root']
    assert record['status'] == 'complete'
    assert sha256(HERE / 'PLAN.md') == record['plan_sha256']
    assert sha256(HERE / 'run.py') == record['runner_sha256']
    assert capture_source_hashes(ROOT) == record['source_hashes']
    label_path = ROOT / record['labels_path']
    assert sha256(label_path) == record['labels_sha256']
    labels = {r['frame_id']: r for r in json.loads(label_path.read_text())['frames']}
    frames = {r['frame_id']: r for r in record['frames']}
    ids = list(frames)
    threshold = record['threshold']['value']
    summary, details, predictions, runs = [], [], {}, {}
    reference = base_scores = base_hits = None
    independent = {}
    for arm, meta in record['runs'].items():
        folder = ROOT / meta['path']
        assert sha256(folder / 'run.json') == meta['run_json_sha256']
        assert sha256(folder / 'predictions.json') == meta['predictions_sha256']
        run = json.loads((folder / 'run.json').read_text())
        det = json.loads((folder / 'predictions.json').read_text())
        assert det['model']['sha256'] == record['model']['sha256'] and det['config'] == record['detector']
        assert run['config'] == record['method_configs'][arm]
        assert {r['frame_id']: r['input_sha256'] for r in run['frames']} == {k: r['sha256'] for k, r in frames.items()}
        pred, invariant = load(folder.relative_to(ROOT), set(ids), reference)
        reference = reference or invariant
        assert run['source_hashes'] == record['source_hashes']
        predictions[arm], runs[arm] = pred, {r['frame_id']: r for r in run['frames']}
        values, scores, hits = metrics(labels, pred, ids, threshold)
        if base_scores is None:
            base_scores, base_hits = scores, hits
        values['precision'] = values.pop('precision_lb')
        summary.append({'arm': arm, **values, 'unmatched_predictions': values['kept'] - values['matched'],
                        'gained_vs_original': sum(a > b for a, b in zip(hits, base_hits)),
                        'lost_vs_original': sum(a < b for a, b in zip(hits, base_hits)),
                        'delta_S': round(sum(a - b for a, b in zip(scores, base_scores)) / len(ids), 4)})
        # Independent one-reference count directly from retained numeric boxes.
        recount = sum(any(c >= threshold and box_iou(b, labels[k]['objects'][0]['bbox_xyxy']) >= .5
                          for b, c in zip(pred[k]['boxes_xyxy'], pred[k]['confidence'])) for k in ids)
        assert recount == values['matched']
        independent[arm] = recount
        for fid, score, hit, base_hit in zip(ids, scores, hits, base_hits):
            frame, label, p = frames[fid], labels[fid], pred[fid]
            assert p['image_shape'] == [frame['height'], frame['width']]
            assert all(c == 32 for c in p['class_ids'])
            source = folder / runs[arm][fid]['output_path']
            with Image.open(source) as im:
                assert im.mode == 'RGB' and im.size == (frame['width'], frame['height'])
            ref = label['objects'][0]['bbox_xyxy']
            options = [(box_iou(box, ref), confidence, box) for box, confidence in zip(p['boxes_xyxy'], p['confidence'])]
            best = max(options, default=(0., None, None))
            good = [(c, iou) for iou, c, _ in options if iou >= .5]
            best_match = max(good, default=(0., 0.))
            details.append({'review_id': label['review_id'], 'frame_id': fid, 'arm': arm,
                            'matched_at_threshold': hit, 'original_matched': base_hit,
                            'best_reference_confidence': best_match[0], 'best_reference_iou': best_match[1],
                            'best_overlap_iou': best[0], 'best_overlap_confidence': best[1] if best[0] > 0 else None,
                            'score_S': score, 'kept_at_threshold': sum(c >= threshold for c in p['confidence']),
                            'local_illumination_impairment': label['local_illumination_impairment']})
    write_csv(HERE / 'summary.csv', summary)
    write_csv(HERE / 'per-frame.csv', details)
    by_pair = {(r['arm'], r['frame_id']): r for r in details}
    assets = output / 'inspection'
    assets.mkdir(exist_ok=True)
    selection = json.loads((HERE.parent / 'illumination-targets-v1/selection.json').read_text())
    selection_by_id = {r['frame']['frame_id']: r for r in selection['frames']}
    blend_checks, image_changes, sections = {}, [], []
    font = ImageFont.load_default(size=20)
    small_font = ImageFont.load_default(size=16)
    for fid in ids:
        label, frame = labels[fid], frames[fid]
        key = label['review_id']
        ref = label['objects'][0]['bbox_xyxy']
        crop = [max(0, math.floor(ref[0]) - 80), max(0, math.floor(ref[1]) - 80),
                min(frame['width'], math.ceil(ref[2]) + 80), min(frame['height'], math.ceil(ref[3]) + 80)]
        context = selection_by_id[fid]['review_crop_xyxy']
        arrays, cards = {}, []
        for arm in record['runs']:
            image_path = output / arm / runs[arm][fid]['output_path']
            with Image.open(image_path) as im:
                im = im.convert('RGB'); array = np.array(im); arrays[arm] = array
                im.crop(crop).save(assets / f'{key}-{arm}-ball.png')
                im.crop(context).save(assets / f'{key}-{arm}-context.png')
                preview = im.copy(); preview.thumbnail((1280, 720)); preview.save(assets / f'{key}-{arm}-full.jpg', quality=94)
                overlay = im.copy(); draw = ImageDraw.Draw(overlay)
                draw.rectangle(ref, outline='#00d5ef', width=2)
                p = predictions[arm][fid]
                _, mm = match_frame(p['boxes_xyxy'], p['confidence'], [ref], min_confidence=threshold)
                matched = {i for i, _, _ in mm}
                for i, (box, confidence) in enumerate(zip(p['boxes_xyxy'], p['confidence'])):
                    if confidence < threshold:
                        continue
                    color = '#31ed6b' if i in matched else '#ed5e56'
                    draw.rectangle(box, outline=color, width=2)
                    draw.text((box[0], max(0, box[1] - 18)), f'{confidence:.3f}', fill=color, font=small_font)
                overlay.save(assets / f'{key}-{arm}-overlay.jpg', quality=94)
                overlay.crop(crop).save(assets / f'{key}-{arm}-ball-overlay.png')
            detail = by_pair[arm, fid]
            found = 'matched' if detail['matched_at_threshold'] else 'not matched'
            conf = detail['best_overlap_confidence']
            message = 'No overlapping saved box' if conf is None else f'Best-overlap box: confidence {conf:.3f}, IoU {detail["best_overlap_iou"]:.3f}'
            cards.append(f'<figure><figcaption><b>{TITLES[arm]}</b> · {found}<br>{message}<br>Full-frame boxes: {detail["kept_at_threshold"]}</figcaption><a href="inspection/{key}-{arm}-overlay.jpg"><img src="inspection/{key}-{arm}-ball-overlay.png" alt="Ball crop with reference and predictions"></a><details><summary>Original-size context and full frame</summary><a href="inspection/{key}-{arm}-context.png"><img src="inspection/{key}-{arm}-context.png" alt="Processed context"></a><a href="{arm}/{fid}.png"><img src="inspection/{key}-{arm}-full.jpg" alt="Processed full frame"></a></details></figure>')
            delta = np.abs(array.astype(np.int16) - arrays['original'].astype(np.int16))
            image_changes.append({'review_id': key, 'arm': arm, 'mean_abs_rgb_change': float(delta.mean()),
                                  'ball_crop_mean_abs_rgb_change': float(delta[crop[1]:crop[3], crop[0]:crop[2]].mean())})
        for baseline in ['msr', 'uformer', 'uformer_large']:
            adapted = baseline + '_adapted'
            options = record['method_configs'][adapted]['params']['highlight_blend']
            expected = protected_blend(arrays['original'], arrays[baseline], options)
            maximum = int(np.abs(expected.astype(np.int16) - arrays[adapted].astype(np.int16)).max())
            mask = protection_mask(arrays['original'], options)
            cores_exact = np.array_equal(arrays[adapted][mask == 1], arrays['original'][mask == 1])
            assert maximum <= 1 and cores_exact
            blend_checks[f'{key}/{adapted}'] = {'maximum_blend_pixel_difference': maximum, 'protected_cores_exact': cores_exact}
        links = []
        families = {'msr': ['original', 'msr', 'msr_adapted'],
                    'uformer-native': ['original', 'uformer', 'uformer_adapted'],
                    'uformer-large': ['original', 'resize_only', 'uformer_large', 'uformer_large_adapted']}
        for family, arms in families.items():
            for view, area in [('ball', crop), ('context', context)]:
                sheet = Image.new('RGB', (500 * len(arms), 530), '#f3f1ec'); draw = ImageDraw.Draw(sheet)
                for i, arm in enumerate(arms):
                    im = Image.fromarray(arrays[arm]).crop(area)
                    scale = min(490 / im.width, 420 / im.height)
                    im = im.resize((round(im.width * scale), round(im.height * scale)),
                                   Image.Resampling.NEAREST if scale > 1 else Image.Resampling.LANCZOS)
                    sheet.paste(im, (i * 500 + 5, 100))
                    d = by_pair[arm, fid]
                    draw.text((i * 500 + 8, 6), TITLES[arm], fill='#18253a', font=font)
                    draw.text((i * 500 + 8, 34), 'Matched' if d['matched_at_threshold'] else 'Not matched', fill='#18253a', font=small_font)
                    c = d['best_overlap_confidence']
                    text = 'No overlapping saved box' if c is None else f'Confidence {c:.3f} | IoU {d["best_overlap_iou"]:.3f}'
                    draw.text((i * 500 + 8, 59), text, fill='#18253a', font=small_font)
                name = f'{key}-{family}-{view}.jpg'; sheet.save(output / name, quality=96)
                links.append(f'<a href="{name}">{family} {view} comparison</a>')
        sections.append(f'<section id="{key}"><h2>{key} · {fid}</h2><p>Human flags: glare={label["issues"]["illumination_glare"]}, blur={label["issues"]["motion_blur"]}, local illumination impairment={label["local_illumination_impairment"]}. Full-frame coverage confirmed.</p><p>'+ ' · '.join(links) + '</p><div class="grid">' + ''.join(cards) + '</div></section>')
    write_csv(HERE / 'image-changes.csv', image_changes)
    table = ''.join('<tr>' + ''.join(f'<td>{html.escape(str(v))}</td>' for v in
                    [TITLES[r['arm']], f'{r["matched"]}/7', f'{r["recall"]:.1%}', r['ap50'], r['S'],
                     r['unmatched_predictions'], f'+{r["gained_vs_original"]}/−{r["lost_vs_original"]}']) + '</tr>' for r in summary)
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Seven reviewed illumination examples</title><style>body{font:16px system-ui;margin:24px;background:#f3f1ec;color:#18253a}main{max-width:1800px;margin:auto}p{line-height:1.6}.grid{display:grid;grid-template-columns:repeat(4,minmax(230px,1fr));gap:12px;overflow:auto}figure{margin:0;background:white;padding:12px;border-radius:7px}figcaption{line-height:1.5;margin-bottom:10px}img{max-width:100%;height:auto}table{width:100%;border-collapse:collapse;background:white}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}a{color:#22599e}</style><main><h1>Illumination methods on seven human-reviewed originals</h1><p>COCO-pretrained YOLO11n · class 32 · image size 1280 · inference floor 0.05 · fixed operating threshold 0.058215562254190445 · IoU match ≥ 0.5. Every method processes the full native original; labels/crops are used only after inference. Method settings and weights are unchanged.</p><table><tr><th>Input</th><th>Matched</th><th>Recall</th><th>AP50</th><th>Score S</th><th>Unmatched predictions</th><th>Gained/lost</th></tr>TABLE</table><p>Seven selected development frames from five clips and two unassigned visits; correlated pairs and one reviewer. All seven have scene glare and motion blur, but only T06 has human-confirmed local illumination impairment. There are no reviewed negative images or clean restoration targets. These results describe this fixed batch, not general accuracy or artifact-specific effectiveness. AP50 is computed from predictions retained at 0.05; S averages reference-match confidence × IoU at that floor, with zero for misses. Counts use the fixed operating threshold.</p><p>Fresh original predictions reproduce the complete archive baseline. Cyan = human reference, green = matched prediction, red = unmatched prediction. Click a ball crop for the full overlay. Comparison strips show unmarked processed images, with all methods and failures retained. Pixel-change magnitude is not a restoration-quality metric.</p>SECTIONS<p><a href="record.json">Run provenance</a> · <a href="verification.json">Verification</a> · <a href="human-reviewed-labels.json">Imported human labels</a></p></main></html>'''
    (output / 'index.html').write_text(page.replace('TABLE', table).replace('SECTIONS', ''.join(sections)))
    verification = {'status': 'passed', 'frames': len(ids), 'arms': len(record['runs']),
                    'source_input_output_model_config_hashes_verified': True, 'native_geometry_preserved': True,
                    'independent_match_recount': independent, 'original_predictions_reproduce_archive': record['original_predictions_reproduce_archive'],
                    'blend_checks': blend_checks, 'reviewer_scope': 'human-confirmed all visible balls',
                    'labels_sha256': record['labels_sha256'], 'plan_sha256': record['plan_sha256'],
                    'summary_sha256': sha256(HERE / 'summary.csv'), 'per_frame_sha256': sha256(HERE / 'per-frame.csv'),
                    'reporter_sha256': sha256(Path(__file__)), 'html_sha256': sha256(output / 'index.html')}
    (HERE / 'verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    (output / 'verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    for row in summary:
        print(json.dumps(row))
    print(output / 'index.html')


if __name__ == '__main__':
    main()
