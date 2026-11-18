#!/usr/bin/env python3
"""Run the four predeclared development conditions; never select a winning method."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from ece253.diagnostics import write_report

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = {
    'identity': ('shared', 'configs/identity.yaml'),
    'msr': ('illumination', 'workspaces/illumination/configs/msr.yaml'),
    'wiener': ('deblurring', 'workspaces/deblurring/configs/wiener.yaml'),
    'clahe': ('contrast', 'workspaces/contrast/configs/clahe.yaml'),
}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch',required=True)
    args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+',args.batch):
        parser.error('Batch ID must be path-safe')
    directories={arm:ROOT/'runs'/workspace/args.batch for arm,(workspace,_) in CONFIGS.items()}
    output=ROOT/'output/diagnostics'/args.batch
    if output.exists() or any(directory.exists() for directory in directories.values()):
        parser.error('Batch ID already exists; inspect prior outputs and choose a fresh batch ID')
    for arm,(_,config) in CONFIGS.items():
        print(f'[{arm}] Processing the shared development frames',flush=True)
        subprocess.run([sys.executable,'-m','ece253.cli','process','--config',config,'--run-id',args.batch],cwd=ROOT,check=True)
        print(f'[{arm}] Shared frozen-detector diagnostic inference',flush=True)
        subprocess.run([sys.executable,'-m','ece253.cli','detect','--run',str(directories[arm])],cwd=ROOT,check=True)
    result=write_report(ROOT,directories,ROOT/'data/frames/pilot-v1/frames.json',output)
    print(json.dumps({'report':str(output.relative_to(ROOT)/'index.html'),'evidence_status':result['evidence_status'],'summary':result['summary']},indent=2))


if __name__=='__main__':main()
