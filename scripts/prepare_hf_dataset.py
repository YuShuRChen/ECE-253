#!/usr/bin/env python3
"""Verify pilot captures and prepare an explicit, local-only HF upload bundle."""

import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MANIFEST = DATA / "manifests/pilot-videos.csv"
CARD = ROOT / "docs/huggingface/dataset-card.md"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verified_captures():
    with MANIFEST.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("Pilot manifest is empty.")
    seen = set()
    captures = []
    for row in rows:
        relative = PurePosixPath(row["path"])
        if (
            relative.is_absolute() or ".." in relative.parts
            or relative.parts[:2] != ("raw", "pilot")
            or relative.suffix.lower() != ".mov"
        ):
            raise ValueError("Unexpected pilot path: " + row["path"])
        if row["path"] in seen:
            raise ValueError("Duplicate manifest path: " + row["path"])
        seen.add(row["path"])
        path = DATA.joinpath(*relative.parts)
        if path.is_symlink() or DATA.resolve() not in path.resolve().parents:
            raise ValueError("Capture must be a regular file inside data/: " + row["path"])
        if not path.is_file():
            raise ValueError("Missing capture: " + str(path))
        if path.stat().st_size != int(row["bytes"]) or sha256(path) != row["sha256"]:
            raise ValueError("Capture differs from its manifest: " + row["path"])
        captures.append((relative, path))
    return captures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="Check files without preparing a bundle.")
    args = parser.parse_args()
    try:
        captures = verified_captures()
        size = sum(path.stat().st_size for _, path in captures)
        print("Verified {} original clips: {:,} bytes; SHA-256 checksums match.".format(len(captures), size))
        if args.verify_only:
            return 0
        if not CARD.is_file():
            raise ValueError("Dataset card is missing: " + str(CARD))
        work = ROOT / "tmp"
        work.mkdir(exist_ok=True)
        bundle = Path(tempfile.mkdtemp(prefix="hf-dataset-", dir=work))
        shutil.copy2(CARD, bundle / "README.md")
        (bundle / "manifests").mkdir()
        shutil.copy2(MANIFEST, bundle / "manifests/pilot-videos.csv")
        for relative, source in captures:
            target = bundle.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            if sha256(target) != sha256(source):
                raise ValueError("Staged copy failed verification: " + str(target))
        print("Prepared local upload bundle: " + str(bundle))
        print("Contains only the dataset card, pilot manifest, and manifest-listed recordings.")
        print("No repository was created and no files were uploaded.")
        config = json.loads((ROOT / "configs/storage.json").read_text())
        if config.get("hf_dataset_repo"):
            print("Configured HF dataset: " + config["hf_dataset_repo"])
        return 0
    except (OSError, ValueError, KeyError) as error:
        print("Dataset preparation failed: " + str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
