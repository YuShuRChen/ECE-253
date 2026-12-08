"""Run one saved-frame comparison and write an offline inspection report."""
import argparse
from pathlib import Path
from .checkpoints import ROOT
from .inspection import run_comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True)
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]+', args.run_id):
        parser.error('run-id must contain only letters, digits, underscores and hyphens')
    source = Path(args.input)
    print(run_comparison(source if source.is_absolute() else ROOT/source, ROOT/'runs/illumination'/args.run_id))


if __name__ == '__main__':
    main()
