#!/usr/bin/env python3
"""Build the human-reviewed seven100-v1 label revision from the AI drafts and a review record.

The review record (data/manifests/seven100-v1-review1.json, tracked in Git) states who
reviewed which frames and the decision per frame. This script copies each accepted
proposal into `objects`, marks the frame reviewed and scoring-eligible, and writes
data/annotations/seven100-v1-review1/{labels,train,validation}.json (local, like all
bulk labels). Only the decisions in the record are applied; nothing is inferred.
"""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'data/manifests/seven100-v1-review1.json'
SOURCE = ROOT / 'data/annotations/seven100-v1/proposals.json'
OUT = ROOT / 'data/annotations/seven100-v1-review1'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(record, drafts):
    decisions = record['decisions']
    frames = drafts['frames']
    if set(decisions) != {f['frame_id'] for f in frames}:
        raise ValueError('Review record must decide every seven100-v1 frame exactly once')
    if set(decisions.values()) - {'accepted_unchanged'}:
        raise ValueError('Only accepted_unchanged decisions are supported; corrected boxes need their own record')
    out = copy.deepcopy(drafts)
    out.update(revision=record['label_revision'], parent_revision=drafts['revision'],
               label_policy=('Human-reviewed labels. Each object is an AI proposal that the named reviewer '
                             'accepted unchanged; see the review record. No second review was performed.'),
               review_record=str(RECORD.relative_to(ROOT)))
    for frame in out['frames']:
        frame.update(annotation_status='human_reviewed', annotator=record['reviewer'],
                     review_date=record['review_date'], review_decision=decisions[frame['frame_id']],
                     second_review=record['second_review'], objects=copy.deepcopy(frame['proposed_objects']),
                     human_review_required=False, exclude_from_scoring=False,
                     reference_eligibility='human_reviewed', annotation_revision=record['label_revision'])
    return out


def main():
    record = json.loads(RECORD.read_text())
    if sha256(SOURCE) != record['source_proposals_sha256']:
        raise ValueError('proposals.json differs from the file the reviewer saw; do not apply this record')
    labels = build(record, json.loads(SOURCE.read_text()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'labels.json').write_text(json.dumps(labels, indent=2) + '\n')
    for split in ('train', 'validation'):
        view = {**{k: v for k, v in labels.items() if k != 'frames'},
                'frames': [f for f in labels['frames'] if f['split'] == split]}
        (OUT / f'{split}.json').write_text(json.dumps(view, indent=2) + '\n')
    digest = sha256(OUT / 'labels.json')
    print(json.dumps({'labels': str((OUT / 'labels.json').relative_to(ROOT)), 'sha256': digest,
                      'frames': len(labels['frames']),
                      'record_expects': record.get('labels_sha256')}, indent=2))


if __name__ == '__main__':
    main()
