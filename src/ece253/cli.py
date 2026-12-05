"""Small common CLI; workspace owners implement methods, not separate data/detector stacks."""
import argparse
import importlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys
import yaml
from .data import load_captures, verify_captures, restore_captures, prepare_bundle
from .pipeline import process_frames, read_frame_manifest

ROOT = Path(__file__).resolve().parents[2]


def load_yaml(path):
    result = yaml.safe_load(Path(path).read_text())
    if not isinstance(result, dict):
        raise ValueError('Configuration must be a mapping')
    return result


def workspace_check():
    expected = {'illumination': {'msr', 'uformer'}, 'deblurring': {'wiener', 'richardson_lucy'}, 'contrast': {'clahe', 'decorrelation'}}
    summary = []
    for workspace, methods in expected.items():
        module = importlib.import_module(f'workspaces.{workspace}.methods')
        found = set()
        for path in sorted((ROOT / 'workspaces' / workspace / 'configs').glob('*.yaml')):
            config = load_yaml(path)
            method = config['method']; found.add(method)
            if config['workspace'] != workspace or config['entrypoint'] != f'workspaces.{workspace}.methods:{method}' or not callable(getattr(module, method, None)):
                raise ValueError(f'Invalid ownership/entrypoint in {path.relative_to(ROOT)}')
            summary.append({'workspace': workspace, 'method': method, 'status': config['status']})
        if found != methods:
            raise ValueError(f'Expected exactly two configured methods in {workspace}')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('doctor', 'data-check', 'data-restore', 'data-inventory', 'hf-prepare', 'workspace-check', 'model-prepare', 'annotation-template'):
        commands.add_parser(name)
    frames = commands.add_parser('frames'); frames.add_argument('--config', default='configs/development.yaml')
    archive = commands.add_parser('archive-frames'); archive.add_argument('--config', default='configs/all-frames-v1.yaml')
    process = commands.add_parser('process'); process.add_argument('--config', required=True)
    process.add_argument('--frames', default='data/frames/pilot-v1/frames.json'); process.add_argument('--run-id', required=True)
    detect = commands.add_parser('detect'); detect.add_argument('--run', required=True)
    detect.add_argument('--config', default='configs/detector.yaml'); detect.add_argument('--limit', type=int)
    args = parser.parse_args()
    def path(value):
        candidate = Path(value)
        return candidate if candidate.is_absolute() else ROOT / candidate
    try:
        if args.command == 'doctor':
            result = {'python': sys.version.split()[0], 'packages': {}, 'workspaces': workspace_check()}
            for package in ('numpy', 'Pillow', 'av', 'huggingface-hub', 'ultralytics', 'torch'):
                try: result['packages'][package] = importlib.metadata.version(package)
                except importlib.metadata.PackageNotFoundError: result['packages'][package] = 'not installed'
        elif args.command in ('data-check', 'data-restore'):
            rows = restore_captures(ROOT) if args.command == 'data-restore' else verify_captures(ROOT)
            result = {'verified_videos': len(rows), 'bytes': sum(int(row['bytes']) for row in rows)}
        elif args.command == 'data-inventory':
            from .video import inspect_video
            rows = verify_captures(ROOT)
            result = {'dataset': json.loads((ROOT / 'configs/storage.json').read_text()),
                      'videos': [{**r, 'media': inspect_video(ROOT / 'data' / r['path'])} for r in rows],
                      'note': 'Container creation_time is metadata, not a confirmed capture/session assignment'}
            target = ROOT / 'data/manifests/video-metadata.json'
            target.write_text(json.dumps(result, indent=2) + '\n')
        elif args.command == 'hf-prepare':
            result = {'local_bundle': str(prepare_bundle(ROOT)), 'uploaded': False}
        elif args.command == 'workspace-check':
            result = workspace_check()
        elif args.command == 'frames':
            from .video import prepare_development_frames
            result = prepare_development_frames(ROOT, load_yaml(path(args.config)))
            result = {'frames': len(result['frames']), 'version': result['recipe']['config']['version'], 'split': 'development', 'labeled': False}
        elif args.command == 'archive-frames':
            from .frame_archive import prepare_all_frames
            archive = prepare_all_frames(ROOT, load_yaml(path(args.config)),
                                         progress=lambda row: print(json.dumps(row), flush=True))
            result = {'frames': len(archive['frames']), 'sessions': archive['counts_by_session'],
                      'version': archive['recipe']['config']['version'], 'status': archive['status'], 'labeled': False}
        elif args.command == 'annotation-template':
            from .annotations import create_template
            result = create_template(ROOT / 'data/frames/pilot-v1/frames.json', ROOT / 'data/annotations/pilot-v1/annotations.json')
            result = {'annotation_file': 'data/annotations/pilot-v1/annotations.json', 'frames': len(result['frames']), 'note': 'Existing edits preserved; no labels generated'}
        elif args.command == 'process':
            if not re.fullmatch(r'[A-Za-z0-9_-]+', args.run_id): raise ValueError('Unsafe run ID')
            config = load_yaml(path(args.config))
            workspace = config.get('workspace')
            if workspace not in ('shared', 'illumination', 'deblurring', 'contrast'): raise ValueError('Unknown workspace')
            manifest, rows = read_frame_manifest(ROOT, path(args.frames))
            output = ROOT / 'runs' / workspace / args.run_id
            records = process_frames(rows, config, output)
            # Link the exact dataset/extraction recipe into each processing run.
            run_info = json.loads((output / 'run.json').read_text()); run_info['frame_recipe'] = manifest['recipe']
            (output / 'run.json').write_text(json.dumps(run_info, indent=2) + '\n')
            result = {'frames': len(records), 'output': str(output.relative_to(ROOT))}
        elif args.command == 'model-prepare':
            from .detector import prepare_detector
            result = prepare_detector(ROOT)
        elif args.command == 'detect':
            if args.limit is not None and args.limit <= 0: raise ValueError('limit must be positive')
            from .detector import detect_processed_run
            result = detect_processed_run(ROOT, path(args.run), load_yaml(path(args.config)), limit=args.limit)
            result = {'inferred_frames': len(result['frames']), 'evaluation_status': result['evaluation_status']}
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, FileNotFoundError, FileExistsError, KeyError, NotImplementedError) as error:
        print(f'{type(error).__name__}: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
