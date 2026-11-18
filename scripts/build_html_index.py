"""Build one local HTML entry point; leave complete report packages in place."""
from pathlib import Path
from html import escape
import json
import os

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / 'output/html/index.html'


def main():
    config = json.loads((ROOT / 'configs/storage.json').read_text())
    release = json.loads((ROOT / 'data/manifests/seven100-v1-release.json').read_text())
    version = release['version']
    if config['hf_dataset_revision'] != release['hf_dataset_revision']:
        raise ValueError('Storage pin and release receipt disagree')
    repo = config['hf_dataset_repo']
    revision = config['hf_dataset_revision']
    hub = f'https://huggingface.co/datasets/{repo}/tree/{revision}'
    reports = [
        ('Annotation review', ROOT / f'output/annotations/{version}/index.html',
         '100 AI visual drafts; orders 1–90 train, 91–100 validation. Human confirmation pending.'),
        ('Lab book', ROOT / 'output/labbook/index.html',
         'Research plan, current dataset inventory and verification gates.'),
        ('Classical tuning', ROOT / 'output/labbook/classical-methods.html',
         'Parameter families, fixed controls, metric choices and rejection rules.'),
        ('Metric definitions', ROOT / 'output/labbook/metrics.html',
         'Evaluation definitions and limitations; no current-batch performance results.'),
    ]
    for path in sorted((ROOT / 'output/diagnostics').glob('*/index.html')):
        reports.append((f'Development diagnostics: {path.parent.name}', path,
                        'Unlabeled diagnostic outputs from a separate development run; not current-batch accuracy.'))
    rows = []
    for title, path, description in reports:
        if path.is_file():
            relative = os.path.relpath(path, DESTINATION.parent)
            entry = f'<a href="{escape(relative, quote=True)}">{escape(title)}</a>'
            state = 'Available locally'
        else:
            entry = escape(title)
            state = 'Not built locally'
        rows.append(f'<tr><td>{entry}</td><td>{escape(description)}</td><td>{state}</td></tr>')
    resources = [
        ('Original recordings', 'raw', 'Seven immutable MOV files.'),
        ('Native frames', f'frames/{version}', '100 PNGs and their frame/source manifest.'),
        ('Annotation drafts', f'annotations/{version}', 'Proposals, train/validation views and exclusions; not approved labels.'),
        ('Manifests and hashes', 'manifests', 'Source/split metadata and the release checksum ledger.'),
        ('Recipe snapshots', f'recipes/{version}', 'Conversion policy, source snapshots and locked environment.'),
    ]
    links = ''.join(f'<li><a href="{escape(hub + "/" + path, quote=True)}">{escape(title)}</a> — {escape(description)}</li>'
                    for title, path, description in resources)
    readme = os.path.relpath(ROOT / 'README.md', DESTINATION.parent)
    guide = os.path.relpath(ROOT / 'docs/huggingface/README.md', DESTINATION.parent)
    page = f'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>ECE 253 · Local HTML index</title>
<style>
body{{font:16px/1.6 system-ui,sans-serif;max-width:1120px;margin:40px auto;padding:0 20px;color:#172b40;background:#f7f9fc}}
h1{{line-height:1.2}}a{{color:#075f93}}table{{border-collapse:collapse;width:100%;background:white}}
th,td{{text-align:left;vertical-align:top;padding:14px;border:1px solid #d4dee8}}th{{background:#e7eff6}}
code,pre{{background:#e9eef4;padding:3px 6px;overflow-wrap:anywhere}}pre{{padding:16px;white-space:pre-wrap}}
.note{{padding:16px;border-left:4px solid #ae7820;background:#fff5df}}@media(max-width:650px){{table{{font-size:13px}}th,td{{padding:8px}}}}
</style><body>
<p>UCSD ECE 253 · Local report navigation</p><h1>HTML index</h1>
<p>Open this page to reach complete local report packages. Report pages and their images stay together in their own directories.</p>
<p class="note">The selected dataset contains AI annotation drafts requiring human review. Preparing or viewing these reports does not approve labels or run training.</p>
<table><thead><tr><th>Report</th><th>Contents</th><th>Status</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<h2>Private Hugging Face resources</h2><p>Access requires a Hugging Face account with permission to the dataset.</p>
<p>Dataset: {escape(repo)} · pinned revision <code>{escape(revision)}</code></p><ul>{links}</ul>
<h2>Rebuild this index</h2><pre>make html-index</pre>
<p>This updates navigation only. Build annotation and lab-book reports separately using the commands in the
<a href="{escape(readme, quote=True)}">project README</a> and
<a href="{escape(guide, quote=True)}">download guide</a>.</p>
<p>Generated HTML stays local and ignored by Git. Do not move an individual HTML page away from its images or supporting files.</p>
</body></html>'''
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    DESTINATION.write_text(page)
    print(json.dumps({'index': str(DESTINATION), 'available_reports': sum(p.is_file() for _, p, _ in reports),
                      'reports_moved': 0, 'dataset_revision': revision}, indent=2))


if __name__ == '__main__':
    main()
