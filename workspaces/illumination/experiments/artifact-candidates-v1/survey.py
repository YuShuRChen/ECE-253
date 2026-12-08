"""Render recorded baseline outputs for visual discovery; no model execution."""
import html
import json
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = ROOT / 'runs/illumination/artifact-candidates-v1'


def main():
    record = json.loads((OUTPUT / 'selection.json').read_text())
    contacts = OUTPUT / 'survey'
    contacts.mkdir(exist_ok=True)
    sections = []
    for video, meta in sorted(record['runs'].items()):
        folder = ROOT / meta['path']
        predictions = {r['frame_id']: r for r in json.loads((folder / 'predictions.json').read_text())['frames']}
        frames = [r for r in record['frames'] if r['video_id'] == video]
        cards = []
        for start in range(0, len(frames), 12):
            page = frames[start:start + 12]
            sheet = Image.new('RGB', (1800, math.ceil(len(page) / 3) * 370), '#f3f1ec')
            draw = ImageDraw.Draw(sheet)
            for i, row in enumerate(page):
                pred = predictions[row['frame_id']]
                im = Image.open(folder / f"{row['frame_id']}.png").convert('RGB')
                im.thumbnail((590, 332))
                scale = im.width / row['width']
                view = ImageDraw.Draw(im)
                for box, confidence in zip(pred['boxes_xyxy'], pred['confidence']):
                    view.rectangle([v * scale for v in box], outline='#33ff70' if confidence >= 0.25 else '#ffa600', width=2)
                    view.text((box[0] * scale, max(0, box[1] * scale - 12)), f'{confidence:.2f}', fill='#33ff70' if confidence >= 0.25 else '#ffa600')
                thumb = contacts / f"{row['frame_id']}.jpg"
                im.save(thumb, quality=94)
                x, y = (i % 3) * 600, (i // 3) * 370
                sheet.paste(im, (x, y + 32))
                title = f"{row['frame_id']} {row['timestamp_seconds']:.2f}s  boxes>=.25: {sum(c >= .25 for c in pred['confidence'])}"
                draw.text((x + 4, y + 8), title, fill='#18253a')
                native = os.path.relpath(folder / f"{row['frame_id']}.png", OUTPUT)
                cards.append(f'<figure><figcaption>{html.escape(title)}</figcaption><a href="{native}" target="_blank"><img loading="lazy" src="survey/{row["frame_id"]}.jpg"></a></figure>')
            sheet.save(contacts / f'{video}-{start // 12 + 1:02d}.jpg', quality=94)
        sections.append(f'<h2>{video}</h2><div class="grid">' + ''.join(cards) + '</div>')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Artifact discovery baseline survey</title><style>body{font:16px system-ui;background:#f3f1ec;color:#18253a;margin:24px}p{max-width:1100px;line-height:1.6}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:12px}figure{margin:0;background:white;padding:12px}img{width:100%}figcaption{margin-bottom:10px;font-size:14px}</style><h1>Artifact discovery: original images + frozen fine-tuned YOLO</h1><p>Unreviewed development discovery sample. Green boxes: confidence ≥ 0.25. Orange: 0.05–0.25. Boxes anywhere in an image do not establish detection of the rally ball. No reviewed labels, accuracy metrics or preprocessing outcomes are supplied here. Click an image for its native-resolution baseline input. All archived frames remain intact; sessions 003/004 remain unassigned.</p>'''
    (OUTPUT / 'survey.html').write_text(page + ''.join(sections) + '</html>')
    print(OUTPUT / 'survey.html')


if __name__ == '__main__':
    main()
