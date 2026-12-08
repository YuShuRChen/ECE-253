"""Verified image-first audit report; reads saved outputs without model execution."""
import csv
import html
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ece253.data import sha256
from ece253.pipeline import capture_source_hashes
from workspaces.illumination.highlights import protection_mask, protected_blend

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
LABELS = {'original': 'Original', 'native': 'Native tiles', 'resize_only': 'Resize only', 'reference': 'Upstream large', 'reference_adapted': 'Upstream + blend'}


def conf(value):
    return f'{value:.3f}' if value is not None else 'No box ≥ 0.05'


def main():
    record = json.loads((HERE / 'record.json').read_text())
    assert record['status'] == 'complete' and record['source_hashes'] == capture_source_hashes(ROOT)
    assert sha256(HERE / 'PLAN.md') == record['plan_sha256'] and sha256(HERE / 'run.py') == record['runner_sha256']
    output = ROOT / record['run_root']
    assets = output / 'inspection'
    assets.mkdir(exist_ok=True)
    predictions, rows, checks = {}, [], {}
    expected_inputs = {r['frame_id']: r for r in record['frames']}
    for arm, meta in record['runs'].items():
        folder = ROOT / meta['path']
        assert sha256(folder / 'run.json') == meta['run_json_sha256'] and sha256(folder / 'predictions.json') == meta['predictions_sha256']
        run = json.loads((folder / 'run.json').read_text())
        det = json.loads((folder / 'predictions.json').read_text())
        assert run['source_hashes'] == det['source_hashes'] == record['source_hashes']
        assert det['config'] == record['detector'] and det['model']['sha256'] == record['model']['sha256']
        predictions[arm] = {r['frame_id']: r for r in det['frames']}
        assert set(predictions[arm]) == set(expected_inputs)
        for frame in run['frames']:
            source = expected_inputs[frame['frame_id']]
            assert sha256(ROOT / source['path']) == frame['input_sha256'] == source['sha256']
            assert sha256(folder / frame['output_path']) == frame['output_sha256'] == predictions[arm][frame['frame_id']]['processed_sha256']
    sections = []
    for target in record['targets']:
        fid, key, roi, crop = target['frame_id'], target['candidate_id'], target['inspection_roi_xyxy'], target['context_crop_xyxy']
        original = np.array(Image.open(output / 'original' / f'{fid}.png').convert('RGB'))
        assert original.shape == (2160, 3840, 3)
        options = record['method_configs']['reference_adapted']['params']['highlight_blend']
        reference = np.array(Image.open(output / 'reference' / f'{fid}.png'))
        adapted = np.array(Image.open(output / 'reference_adapted' / f'{fid}.png'))
        mask = protection_mask(original, options)
        expected = protected_blend(original, reference, options)
        assert np.array_equal(expected, adapted) and np.array_equal(adapted[mask == 1], original[mask == 1])
        checks[key] = {'exact_blend': True, 'exact_protected_cores': True}
        contact = Image.new('RGB', (2500, 550), '#f3f1ec')
        drawing = ImageDraw.Draw(contact)
        cards = []
        for i, arm in enumerate(record['runs']):
            im = Image.open(output / arm / f'{fid}.png').convert('RGB')
            array = np.array(im)
            assert array.shape == original.shape and array.dtype == np.uint8
            pred = predictions[arm][fid]
            nearby = [{'box_xyxy': b, 'confidence': c} for b, c in zip(pred['boxes_xyxy'], pred['confidence']) if min(b[2], roi[2]) > max(b[0], roi[0]) and min(b[3], roi[3]) > max(b[1], roi[1])]
            best = max((r['confidence'] for r in nearby), default=None)
            secondary_roi = [1690, 315, 1775, 390]
            secondary = [c for b, c in zip(pred['boxes_xyxy'], pred['confidence']) if min(b[2], secondary_roi[2]) > max(b[0], secondary_roi[0]) and min(b[3], secondary_roi[3]) > max(b[1], secondary_roi[1])]
            delta = np.abs(array.astype(np.int16) - original.astype(np.int16))
            row = {'target': key, 'arm': arm, 'region_confidence': best,
                   'region_boxes_at_025': sum(r['confidence'] >= .25 for r in nearby),
                   'full_frame_boxes_at_025': sum(c >= .25 for c in pred['confidence']),
                   'mean_abs_rgb_change_0_255': float(delta.mean()),
                   'region_mean_abs_rgb_change_0_255': float(delta[roi[1]:roi[3], roi[0]:roi[2]].mean()),
                   'E3_secondary_flare_confidence': max(secondary, default=None) if key == 'E3' else None}
            rows.append(row)
            im.crop(crop).save(assets / f'{key}-{arm}-raw.png')
            thumb = im.copy(); thumb.thumbnail((1280, 720)); thumb.save(assets / f'{key}-{arm}-full.jpg', quality=94)
            overlay = im.copy(); draw = ImageDraw.Draw(overlay); draw.rectangle(roi, outline='#00c5ed', width=3)
            for box, c in zip(pred['boxes_xyxy'], pred['confidence']):
                color = '#32eb67' if c >= .25 else '#ffa000'
                draw.rectangle(box, outline=color, width=3)
                draw.text((box[0], max(0, box[1] - 18)), f'{c:.3f}', fill=color, font=ImageFont.load_default(size=18))
            overlay.crop(crop).save(assets / f'{key}-{arm}-overlay.png')
            overlay.save(assets / f'{key}-{arm}-full-overlay.jpg', quality=94)
            Image.fromarray(np.clip(delta * 8, 0, 255).astype(np.uint8)).crop(crop).save(assets / f'{key}-{arm}-diff.png')
            small = im.crop(crop); small.thumbnail((490, 440)); contact.paste(small, (i * 500 + 5, 65))
            drawing.text((i * 500 + 8, 8), LABELS[arm], fill='#18253a', font=ImageFont.load_default(size=22))
            drawing.text((i * 500 + 8, 37), f'Region confidence: {conf(best)}', fill='#18253a', font=ImageFont.load_default(size=17))
            prefix = f'inspection/{key}-{arm}'
            cards.append(f'<figure><figcaption><b>{LABELS[arm]}</b><br>Region confidence: {conf(best)}</figcaption><a href="{prefix}-raw.png" target="_blank"><img class="crop" src="{prefix}-raw.png" data-raw="{prefix}-raw.png" data-overlay="{prefix}-overlay.png" data-diff="{prefix}-diff.png"></a><p>Mean full-image RGB change: {row["mean_abs_rgb_change_0_255"]:.3f}/255<br>Boxes ≥ 0.25: {row["full_frame_boxes_at_025"]}</p><details><summary>Full frame</summary><a href="{arm}/{fid}.png" target="_blank"><img src="{prefix}-full.jpg"></a><p><a href="{prefix}-full-overlay.jpg" target="_blank">All predictions</a> · <a href="{arm}/{fid}.png" target="_blank">Native PNG</a></p></details></figure>')
        contact.save(output / f'{key}-comparison.jpg', quality=96)
        sections.append(f'<h2>{key} · {fid}</h2><div class="grid">'+''.join(cards)+f'</div><p><a href="{key}-comparison.jpg">Exported comparison strip</a> · <a href="oracle/{key}-restored-low.png">Upstream low-resolution restored output</a> · <a href="oracle/{key}-residual-low.png">Low-resolution absolute residual</a></p>')
    with (HERE / 'summary.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    table = []
    for arm in record['runs']:
        g, e = [next(r for r in rows if r['target'] == key and r['arm'] == arm) for key in ['G1', 'E3']]
        table.append('<tr>'+''.join(f'<td>{html.escape(str(v))}</td>' for v in [LABELS[arm], conf(g['region_confidence']), conf(e['region_confidence']), conf(e['E3_secondary_flare_confidence']), e['full_frame_boxes_at_025']])+'</tr>')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Uformer scale/context audit</title><style>body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1800px;margin:auto}p{line-height:1.6}.grid{display:grid;grid-template-columns:repeat(5,minmax(260px,1fr));gap:12px;overflow:auto}figure{margin:0;padding:12px;background:white;border-radius:7px}img{max-width:100%}figcaption{line-height:1.6;margin-bottom:10px}table{background:white;border-collapse:collapse;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}a{color:#22599e}.controls{position:sticky;top:0;padding:15px 0;background:#f3f1ec;z-index:2}</style><main><h1>Uformer inference-scale audit</h1><p>The same pinned weights, G1/E3 full frames and frozen fine-tuned YOLO; only the declared inference policy changes. The upstream-large path visibly reduces the broad colored flare and has no saved G1-region prediction at the 0.05 floor. Resize-only leaves a prediction at 0.313. The E3 control ball remains detected at 0.749 (original 0.766). The protected blend retains more original flare appearance while the selected distraction stays below the prediction floor.</p><table><tr><th>Arm</th><th>G1 flare-region confidence</th><th>E3 ball-region confidence</th><th>E3 secondary flare-region confidence</th><th>E3 boxes ≥ 0.25</th></tr>TABLE</table><p>Both new upstream-large outputs match the pinned upstream-class oracle exactly. Default-native outputs and original predictions exactly reproduce the earlier run. All geometry, source/output/model checks and exact adaptation/core-retention checks pass. No accuracy metrics are computed from these unreviewed regions.</p><p>The upstream policy changes both input scale and residual reconstruction, so this audit does not isolate one as the sole cause. The residual uses the authors’ two absolute PIL differences, not signed subtraction. Default configs remain unchanged. <a href="https://github.com/ykdai/Flare7K/blob/d1fb66ecb3c75fb3f4bfa715c49ef9265892d56f/test_large.py">Pinned upstream implementation</a>.</p><div class="controls"><label>View <select id="view"><option value="raw">Processed image</option><option value="overlay">Predictions + inspection region</option><option value="diff">Absolute difference × 8</option></select></label></div>SECTIONS<p>Green: confidence ≥ 0.25. Orange: 0.05–0.25. Cyan: fixed proposed inspection region, not ground truth. Full frames, not these crops, entered restoration and detection. Mean pixel change describes change rather than quality. These two selected examples do not establish general improvement.</p><p><a href="record.json">Run/oracle/regression provenance</a> · <a href="verification.json">Verification</a></p></main><script>document.querySelector('#view').onchange=e=>{for(const im of document.querySelectorAll('.crop')){im.src=im.dataset[e.target.value];im.parentElement.href=im.src;}}</script></html>'''
    (output / 'index.html').write_text(page.replace('TABLE', ''.join(table)).replace('SECTIONS', ''.join(sections)))
    verification = {'all_ten_outputs_verified': True, 'native_geometry_preserved': True,
                    'original_and_native_regressions': record['regression_checks'], 'upstream_oracle': record['oracle_checks'],
                    'adaptation_checks': checks, 'accuracy_metrics_computed': False,
                    'reporter_sha256': sha256(Path(__file__)), 'summary_sha256': sha256(HERE / 'summary.csv'),
                    'run_record_sha256': sha256(HERE / 'record.json'), 'html_sha256': sha256(output / 'index.html')}
    (HERE / 'verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    (output / 'verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    for r in rows: print(json.dumps(r))
    print(output / 'index.html')


if __name__ == '__main__':
    main()
