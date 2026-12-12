"""Prepare, publish, verify, or restore the missing final-report assets.

Only existing project data and saved illumination outputs are included. Credentials
come from the active Hugging Face login; this tool never reads alternate tokens.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PREFIX = 'releases/final-report-v1'
REPO = 'CourtRef/ece-253'
RELEASES = {
    'illumination': {
        'prefix': PREFIX, 'stage': 'tmp/hf-final-report-v1',
        'receipt': 'reports/final-report/reproduction-release.json',
    },
    'external-predictions': {
        'prefix': 'releases/external-predictions-v1', 'stage': 'tmp/hf-external-predictions-v1',
        'receipt': 'reports/final-report/external-evaluation/prediction-release.json',
    },
}
RECORDS = [
    'reviewed-72-finetuned-v1', 'reviewed-seven-finetuned-v1',
    'uformer-context-v1', 'combined-artifacts-cases-v1',
]


def digest(path, algorithm='sha256'):
    h = hashlib.new(algorithm)
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def safe_relative(name):
    path = Path(name)
    if path.is_absolute() or '..' in path.parts or not path.parts:
        raise ValueError(f'Unsafe project path: {name}')
    return path


def prepare(stage):
    if stage.exists():
        raise FileExistsError(f'Preserve the existing release: {stage}')
    files, frames = set(), {}
    for experiment in RECORDS:
        record = read(ROOT / f'workspaces/illumination/experiments/{experiment}/record.json')
        if record['status'] != 'complete':
            raise ValueError(f'Incomplete experiment: {experiment}')
        for row in record.get('frames', []):
            frames[row['path']] = row['sha256']
        if record.get('labels_path'):
            path = ROOT / record['labels_path']
            if digest(path) != record['labels_sha256']:
                raise ValueError(f'Review checksum changed: {path}')
            files.add(path)
        folder = ROOT / f'runs/illumination/{experiment}'
        files.update(p for p in folder.rglob('*') if p.is_file())
    # Keep deferred originals and their unknown status; they are not negatives.
    confirmation = read(ROOT / 'workspaces/illumination/experiments/broader100-review-v1/confirmation-record.json')
    labels = ROOT / confirmation['labels_path']
    if digest(labels) != confirmation['labels_sha256']:
        raise ValueError('Broader review changed')
    for row in read(labels)['frames']:
        frames[row['path']] = row['sha256']
    for name, expected in frames.items():
        path = ROOT / safe_relative(name)
        if digest(path) != expected:
            raise ValueError(f'Source image checksum changed: {name}')
        files.add(path)
    for folder in ('illumination-targets-v1', 'broader100-review-v1'):
        files.update((ROOT / f'data/annotations/{folder}').glob('*.json'))
    files.update(ROOT / f'data/frames/all-frames-v1/{name}' for name in ('frames.json', 'recipe.json'))
    files.update(p for p in (ROOT / 'data/manifests').iterdir() if p.is_file())
    manifest = {
        'schema': 1, 'release': PREFIX, 'repo': REPO, 'status': 'prepared_not_published',
        'scope': 'Missing reviewed illumination inputs and four complete saved run folders; no model weights or external dataset redistribution.',
        'source_frames': len(frames), 'deferred_images_remain_unreviewed': True,
        'base_data_revision': 'a10259f6b472d47f4dfac5ab29bf1a3703e1c6d7',
        'eleven_revision': '3857027f9eb8691ca0507b86fbd8ef5e1050725f',
        'model_revision': 'd8f147cdfb9c66092e9b39032519a8e86351b74c',
        'files': {},
    }
    stage.mkdir(parents=True)
    for path in sorted(files):
        relative = path.relative_to(ROOT).as_posix()
        if path.is_symlink() or not relative.startswith(('data/annotations/', 'data/frames/', 'data/manifests/', 'runs/illumination/')):
            raise ValueError(f'Unexpected release input: {relative}')
        if path.suffix.lower() in {'.pt', '.pth', '.ckpt', '.bin', '.safetensors'} or path.name.startswith('.env'):
            raise ValueError(f'Weights/credentials are not release assets: {relative}')
        target = stage / 'payload' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(path, target)
        except OSError:
            shutil.copy2(path, target)
        manifest['files'][relative] = {'bytes': path.stat().st_size, 'sha256': digest(path)}
    (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (stage / 'README.md').write_text(
        '# Final report reproduction supplement\n\n'
        'Prepared locally; publication is attested only by the separate Git release receipt.\n'
        'Restore payload paths relative to the GitHub project root. `manifest.json` verifies every file.\n'
        'The 72-image cohort contains 78 confirmed selected targets. Its other 28 images remain unreviewed.\n'
        'The earlier seven-image full-frame review stays separate. Artifact tags remain unreviewed.\n'
        'Raw videos, seven100/eleven releases and model weights retain their separate pinned sources.\n'
        'Run `python reports/final-report/reproduction.py --help` from the GitHub checkout.\n')
    verify_stage(stage)
    print(json.dumps({'stage': str(stage), 'files': len(manifest['files']),
                      'logical_bytes': sum(x['bytes'] for x in manifest['files'].values()),
                      'source_frames': len(frames), 'status': manifest['status']}, indent=2))


def verify_stage(stage, release='illumination'):
    manifest = read(stage / 'manifest.json')
    if manifest.get('repo') != REPO or manifest.get('release') != RELEASES[release]['prefix']:
        raise ValueError('Manifest destination differs from the selected release')
    expected = set()
    for name, info in manifest['files'].items():
        target = stage / 'payload' / safe_relative(name)
        if release == 'external-predictions' and not (
            name.startswith(('runs/external/roboflow-v6-test-v1/', 'runs/external/rochester-1fps-finetuned-v1/'))
            and Path(name).name == 'predictions.json'
        ):
            raise ValueError('External release accepts only the recorded derived prediction files')
        if not target.is_file() or target.is_symlink() or target.stat().st_size != info['bytes'] or digest(target) != info['sha256']:
            raise ValueError(f'Release checksum mismatch: {name}')
        expected.add(target.relative_to(stage / 'payload').as_posix())
    actual = {p.relative_to(stage / 'payload').as_posix() for p in (stage / 'payload').rglob('*') if p.is_file()}
    if actual != expected:
        raise ValueError('Release contains unlisted or missing payload files')
    return manifest


def verify_remote(api, stage, revision, release='illumination'):
    manifest = verify_stage(stage, release)
    prefix = RELEASES[release]['prefix']
    prior_receipt = read(ROOT / RELEASES[release]['receipt'])
    if digest(stage / 'manifest.json') != prior_receipt['manifest_sha256']:
        raise ValueError('Stage manifest differs from the recorded package')
    expected = {name: stage / name for name in ('README.md', 'manifest.json')}
    expected.update({'payload/' + name: stage / 'payload' / name for name in manifest['files']})
    remote = {p.path.removeprefix(prefix + '/'): p for p in api.list_repo_tree(
        REPO, path_in_repo=prefix, repo_type='dataset', recursive=True, revision=revision)
              if hasattr(p, 'blob_id')}
    if set(expected) != set(remote):
        raise ValueError('Published file inventory differs from prepared release')
    for name, local in expected.items():
        remote_file = remote[name]
        if remote_file.size != local.stat().st_size:
            raise ValueError(f'Remote size mismatch: {name}')
        lfs = remote_file.lfs
        if lfs:
            remote_sha = lfs['sha256'] if isinstance(lfs, dict) else lfs.sha256
            equal = remote_sha == digest(local)
        else:
            h = hashlib.sha1(f'blob {local.stat().st_size}\0'.encode())
            with local.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    h.update(chunk)
            equal = remote_file.blob_id == h.hexdigest()
        if not equal:
            raise ValueError(f'Remote content identity mismatch: {name}')
    return len(remote)


def upload(stage, release='illumination'):
    from huggingface_hub import HfApi
    api = HfApi()  # Active login only; no alternate credential search.
    manifest = verify_stage(stage, release)
    prefix = RELEASES[release]['prefix']
    if digest(stage / 'manifest.json') != read(ROOT / RELEASES[release]['receipt'])['manifest_sha256']:
        raise ValueError('Stage manifest differs from the recorded package')
    info = api.dataset_info(REPO)
    if not info.private:
        raise ValueError('Expected existing private destination; visibility will not be changed')
    api.auth_check(REPO, repo_type='dataset', write=True)
    existing = any(p.startswith(prefix + '/') for p in api.list_repo_files(REPO, repo_type='dataset'))
    if existing:
        # An interrupted upload may already have committed. Adopt only a byte-
        # identical prefix; never overwrite or remove an existing release.
        revision = info.sha
    else:
        print(f'Uploading {len(manifest["files"])} payload files to {prefix}', flush=True)
        commit = api.upload_folder(repo_id=REPO, repo_type='dataset', folder_path=stage,
                                   path_in_repo=prefix, revision='main', parent_commit=info.sha,
                                   allow_patterns=['README.md', 'manifest.json', 'payload/**'],
                                   commit_message=f'Add verified {release} reproduction supplement')
        revision = commit.oid
    attempt = ROOT / 'tmp' / f'hf-{release}-upload.json'
    attempt.parent.mkdir(parents=True, exist_ok=True)
    attempt.write_text(json.dumps({'repo': REPO, 'prefix': prefix, 'revision': revision}, indent=2) + '\n')
    print(f'Verifying remote content at {revision}', flush=True)
    count = verify_remote(api, stage, revision, release)
    receipt_path = ROOT / RELEASES[release]['receipt']
    receipt = read(receipt_path) if receipt_path.exists() else {}
    receipt.update({'status': 'published_and_remote_content_verified', 'repo': REPO, 'prefix': prefix,
               'release': prefix, 'revision': revision, 'remote_revision': revision,
               'manifest_sha256': digest(stage / 'manifest.json'),
               'payload_files': len(manifest['files']), 'remote_files_verified': count,
               'publication_blocker': None,
               'publication_status_note': 'Published and remote content identities verified.',
               'verification': 'Every remote LFS SHA-256 or Git blob identity and byte size matches the staged bytes.'})
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


def restore(destination, revision, release='illumination', *, verified_cache_stage=None, download_root=None, receipt_path=None):
    from huggingface_hub import HfApi, hf_hub_download
    if len(revision) != 40 or any(c not in '0123456789abcdef' for c in revision):
        raise ValueError('Restore requires an immutable 40-character revision from the published receipt')
    prefix = RELEASES[release]['prefix']
    download_root = download_root or destination / 'tmp' / 'hf-restore-downloads' / release
    local_manifest = hf_hub_download(REPO, f'{prefix}/manifest.json', repo_type='dataset', revision=revision,
                                     local_dir=download_root, force_download=True)
    manifest = read(local_manifest)
    published = read(ROOT / RELEASES[release]['receipt'])
    if digest(local_manifest) != published['manifest_sha256'] or manifest.get('release') != prefix or manifest.get('repo') != REPO:
        raise ValueError('Remote manifest differs from the pinned release')
    remote_files_verified = None
    if verified_cache_stage is not None:
        remote_files_verified = verify_remote(HfApi(), verified_cache_stage, revision, release)
    counts = {'downloaded_and_verified': 0, 'downloaded_bytes': 0, 'cache_files_verified': 0,
              'copy_on_write_clones': 0, 'existing_identical': 0}
    completed = 0
    for name, info in manifest['files'].items():
        target = destination / safe_relative(name)
        if target.is_symlink():
            raise ValueError(f'Refusing a symlink target: {name}')
        if target.exists():
            if digest(target) != info['sha256']:
                raise FileExistsError(f'Existing file differs; preserving it: {target}')
            counts['existing_identical'] += 1
            continue
        if verified_cache_stage is not None:
            cached = verified_cache_stage / 'payload' / safe_relative(name)
            counts['cache_files_verified'] += 1
        else:
            cached = Path(hf_hub_download(REPO, f'{prefix}/payload/{name}', repo_type='dataset', revision=revision,
                                         local_dir=download_root, force_download=True))
            counts['downloaded_and_verified'] += 1
            counts['downloaded_bytes'] += info['bytes']
        if cached.stat().st_size != info['bytes'] or digest(cached) != info['sha256']:
            raise ValueError(f'Download checksum mismatch: {name}')
        target.parent.mkdir(parents=True, exist_ok=True)
        if verified_cache_stage is not None and sys.platform == 'darwin':
            # Remote inventory/content identities and local package bytes were
            # verified first. COW copies preserve independent writable files.
            subprocess.run(['cp', '-c', str(cached), str(target)], check=True)
            counts['copy_on_write_clones'] += 1
        elif verified_cache_stage is not None:
            shutil.copy2(cached, target)
        else:
            shutil.move(str(cached), target)
        if digest(target) != info['sha256']:
            raise ValueError(f'Restored target checksum mismatch: {name}')
        if verified_cache_stage is None and cached.exists(): cached.unlink()
        completed += 1
        if completed % 100 == 0:
            print(f'Restored {completed}/{len(manifest["files"])} {release} payloads', flush=True)
    receipt = {'status': 'all_payloads_restored_and_verified', 'repo': REPO, 'prefix': prefix,
               'revision': revision, 'manifest_sha256': digest(local_manifest),
               'payload_files': len(manifest['files']), 'destination': str(destination),
               'verification_mode': 'remote-content-identity-verified cache-assisted restore' if verified_cache_stage else 'network restore',
               'remote_files_verified': remote_files_verified, **counts}
    if receipt_path:
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'verify', 'upload', 'restore'])
    parser.add_argument('--release', choices=RELEASES, default='illumination')
    parser.add_argument('--stage', type=Path)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--revision')
    parser.add_argument('--verified-cache-stage', type=Path, help='Verify a prepared cache against every remote file identity, then restore from that cache; uses COW copies on macOS')
    parser.add_argument('--download-root', type=Path)
    parser.add_argument('--restore-receipt', type=Path)
    args = parser.parse_args()
    stage = args.stage or ROOT / RELEASES[args.release]['stage']
    if args.action == 'prepare':
        if args.release != 'illumination': parser.error('External prediction stage is defined by its frozen prediction-release manifest; verify the prepared stage instead')
        prepare(stage)
    elif args.action == 'verify':
        manifest = verify_stage(stage, args.release); print(f'Verified {len(manifest["files"])} staged payload files')
    elif args.action == 'upload': upload(stage, args.release)
    elif not args.revision: parser.error('restore requires --revision from the published release receipt')
    else: restore(args.root.resolve(), args.revision, args.release,
                  verified_cache_stage=args.verified_cache_stage.resolve() if args.verified_cache_stage else None,
                  download_root=args.download_root, receipt_path=args.restore_receipt)


if __name__ == '__main__':
    main()
