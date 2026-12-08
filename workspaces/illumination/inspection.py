"""One-frame visual integration report built from actual shared-pipeline outputs."""
from pathlib import Path
import html
import json
import re

import numpy as np
from PIL import Image
import yaml

from ece253.data import sha256
from ece253.pipeline import process_frames
from .checkpoints import ROOT
from .highlights import protection_mask

ARMS = ('msr', 'msr_adapted', 'uformer', 'uformer_adapted')


def render_report(record_path):
    record_path = Path(record_path)
    record = json.loads(record_path.read_text())
    folder = record_path.parent
    figures = [('Original', 'input.png'), ('Protection mask (white = retain input)', 'protection-mask.png')]
    figures += [(name.replace('_', ' '), f'{name}/{record["frame_id"]}.png') for name in ARMS]
    cards = []
    for title, image in figures:
        if not (folder / image).is_file():
            raise ValueError(f'Missing saved comparison image: {image}')
        cards.append(f'<figure><figcaption>{html.escape(title)}</figcaption><a href="{html.escape(image)}"><img src="{html.escape(image)}" alt="{html.escape(title)}"></a></figure>')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Illumination implementation check</title><style>body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}main{max-width:1500px;margin:auto}h1{margin-bottom:8px}p{line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px}figure{margin:0;padding:12px;background:white;border-radius:8px}img{width:100%;height:auto}figcaption{font-weight:650;margin-bottom:8px}a{color:#22599e}</style><main>
<h1>Illumination implementation check</h1><p>FRAME · native WIDTH × HEIGHT. Click any image for the full-resolution view.</p>
<p>Initial diagnostic settings. No labels or detector predictions were used. This report checks implementation and image changes; it does not measure detection improvement.</p>
<p>The same input-only mask and blending settings are used by both adapted methods. White mask pixels preserve the original exactly; gray pixels feather the transition.</p>
<div class="grid">FIGURES</div><p><a href="comparison.json">Parameters, checksums, runtime provenance and blend checks</a></p></main></html>'''
    page = page.replace('FRAME', html.escape(record['frame_id'])).replace('WIDTH', str(record['shape'][1])).replace('HEIGHT', str(record['shape'][0])).replace('FIGURES', ''.join(cards))
    output = folder / 'index.html'; output.write_text(page)
    return output


def run_comparison(input_path, output):
    source, output = Path(input_path).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError('Choose a new output directory; comparison runs are never overwritten')
    frame_id = source.stem
    if not re.fullmatch(r'[A-Za-z0-9_-]+', frame_id):
        raise ValueError('Source image basename must be a safe frame ID')
    configs = {name: yaml.safe_load((ROOT / 'workspaces/illumination/configs' / f'{name}.yaml').read_text()) for name in ARMS}
    if configs['msr']['params'] != {k:v for k,v in configs['msr_adapted']['params'].items() if k!='highlight_blend'}:
        raise ValueError('Standard/adapted MSR baseline parameters differ')
    if configs['uformer']['params'] != {k:v for k,v in configs['uformer_adapted']['params'].items() if k!='highlight_blend'}:
        raise ValueError('Standard/adapted Uformer baseline parameters differ')
    options = configs['msr_adapted']['params']['highlight_blend']
    if options != configs['uformer_adapted']['params']['highlight_blend']:
        raise ValueError('Adapted methods must share highlight settings in this comparison')
    image = np.asarray(Image.open(source).convert('RGB'))
    original_hash = sha256(source)
    output.mkdir(parents=True)
    Image.fromarray(image).save(output / 'input.png')
    outputs, runs = {}, {}
    for name in ARMS:
        print(f'Processing {name}', flush=True)
        process_frames([{'frame_id':frame_id, 'path':str(source)}], configs[name], output / name)
        with Image.open(output / name / f'{frame_id}.png') as saved:
            outputs[name] = np.array(saved)
        if outputs[name].shape != image.shape or outputs[name].dtype != np.uint8:
            raise ValueError(f'{name} broke the RGB/native geometry contract')
        runs[name] = json.loads((output / name / 'run.json').read_text())
    mask = protection_mask(image, options)
    Image.fromarray(np.rint(mask * 255).astype(np.uint8)).save(output / 'protection-mask.png')
    from .highlights import protected_blend
    checks = {}
    for method in ('msr', 'uformer'):
        expected = protected_blend(image, outputs[method], options)
        actual = outputs[f'{method}_adapted']
        delta = np.abs(expected.astype(np.int16) - actual.astype(np.int16))
        checks[method] = {'repeat_baseline_blend_max_delta':int(delta.max()),
                          'protected_core_exact':bool(np.array_equal(actual[mask == 1],image[mask == 1]))}
        if not checks[method]['protected_core_exact'] or delta.max() > 1:
            raise ValueError(f'{method} adaptation differs from its declared blend beyond one quantization level')
    if sha256(source) != original_hash:
        raise ValueError('Source image changed during the comparison')
    record = {'frame_id':frame_id, 'source':str(source.relative_to(ROOT)) if source.is_relative_to(ROOT) else str(source),
              'input_sha256':original_hash, 'shape':list(image.shape), 'input_unchanged':True,
              'purpose':'Visual integration check only; no detection accuracy or repeated timing benchmark',
              'highlight_settings':options, 'protected_core_fraction':float(np.mean(mask == 1)),
              'protected_or_feathered_fraction':float(np.mean(mask > 0)), 'blend_checks':checks,
              'arms':{name:{'config':configs[name], 'output_sha256':sha256(output/name/f'{frame_id}.png'),
                            'seconds':runs[name]['frames'][0]['preprocessing_seconds'],
                            'method_runtime':runs[name]['method_runtime'], 'run_manifest':f'{name}/run.json'} for name in ARMS}}
    record_path = output / 'comparison.json';record_path.write_text(json.dumps(record,indent=2)+'\n')
    return render_report(record_path)
