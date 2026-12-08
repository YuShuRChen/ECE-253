"""Explicitly restore the pinned author-released Uformer checkpoint."""
import argparse
from .checkpoints import DEFAULT_MANIFEST, prepare_checkpoint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default=DEFAULT_MANIFEST)
    parser.add_argument('--archive', help='Use an already downloaded, checksum-verified author archive')
    args = parser.parse_args()
    print(prepare_checkpoint(args.manifest, archive=args.archive))


if __name__ == '__main__':
    main()
