"""Build the offline browser from saved all-frame extraction outputs."""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ece253.frame_inspection import build_frame_browser

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default='data/frames/all-frames-v1/frames.json')
    args = parser.parse_args()
    print(build_frame_browser(ROOT, ROOT / args.manifest))
