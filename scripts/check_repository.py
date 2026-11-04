#!/usr/bin/env python3
"""Check the tracked files and non-ignored additions intended for GitHub."""

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PAYLOAD_DIRS = (
    "data/raw/", "data/frames/", "data/annotations/", "data/processed/",
    "data/external/", "models/pretrained/", "models/checkpoints/", "runs/", "tmp/",
)
PAYLOAD_SUFFIXES = {
    ".mov", ".mp4", ".avi", ".mkv", ".pt", ".pth", ".ckpt", ".safetensors",
    ".onnx", ".bin",
}


def main():
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, check=True, stdout=subprocess.PIPE,
    )
    paths = {p.decode("utf-8") for p in result.stdout.split(b"\0") if p}
    failures = []
    checked = 0
    for name in sorted(paths):
        path = ROOT / name
        if not path.exists():
            continue  # A tracked file removed or moved in the working tree.
        if not path.is_file():
            continue
        checked += 1
        if name.startswith(PAYLOAD_DIRS) or path.suffix.lower() in PAYLOAD_SUFFIXES:
            failures.append(name + ": data/model payload belongs outside GitHub")
        if path.name == ".env" or (
            path.name.startswith(".env.") and path.name != ".env.example"
        ):
            failures.append(name + ": local environment file")
        if path.name == ".DS_Store":
            failures.append(name + ": macOS metadata")
        if path.stat().st_size > 10 * 1024 * 1024:
            failures.append(name + ": exceeds this project's 10 MiB Git file limit")
    if failures:
        print("Repository check failed:\n" + "\n".join(failures), file=sys.stderr)
        return 1
    print("GitHub file check passed: {} current files; no bulk data or weights.".format(checked))
    return 0


if __name__ == "__main__":
    sys.exit(main())
