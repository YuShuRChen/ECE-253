#!/usr/bin/env python3
"""Compatibility entry point: verify/stage all registered captures, never upload."""
import argparse
from pathlib import Path
from ece253.data import prepare_bundle, verify_captures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        rows = verify_captures(root)
        print(f'Verified {len(rows)} original clips; SHA-256 checksums match.')
        if not args.verify_only:
            print(f'Prepared local upload bundle: {prepare_bundle(root)}')
            print('No repository was created and no files were uploaded.')
        return 0
    except (ValueError, OSError) as error:
        print(error)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
