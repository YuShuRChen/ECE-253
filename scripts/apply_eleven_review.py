#!/usr/bin/env python3
"""Build the human-reviewed eleven-v1 label revision from the AI drafts and the review record.

The review record (data/manifests/eleven-v1-review1.json, tracked in Git) gives one human decision
per eleven-v1 frame: `accepted_unchanged`, `corrected` (a replacement box, optionally a new
visibility) or `excluded` (with a reason). This script applies exactly those decisions and writes
data/annotations/eleven-v1-review1/{labels,train,validation}.json (local, like all bulk labels).
The record's `ai_suggestion` entries are provenance only and are never applied; nothing is inferred.
"""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'data/manifests/eleven-v1-review1.json'
SOURCE = ROOT / 'data/annotations/eleven-v1/proposals.json'
OUT = ROOT / 'data/annotations/eleven-v1-review1'
ACTIONS = {'accepted_unchanged', 'corrected', 'excluded'}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reviewed_objects(frame, decision):
    """The reviewed object list: the single proposed object, with a corrected box if decided."""
    obj = copy.deepcopy(frame['proposed_objects'][0])
    if decision['action'] == 'corrected':
        x1, y1, x2, y2 = decision['bbox_xyxy']
        if not (0 <= x1 < x2 <= frame['width'] and 0 <= y1 < y2 <= frame['height']):
            raise ValueError(f"{frame['frame_id']}: corrected box {decision['bbox_xyxy']} is outside the frame")
        obj['bbox_xyxy'] = [x1, y1, x2, y2]
        obj['center_xy'] = [(x1 + x2) / 2, (y1 + y2) / 2]
        if 'visibility' in decision:
            obj['visibility'] = decision['visibility']
    return [obj]


def build(record, drafts):
    decisions = record['decisions']
    frames = drafts['frames']
    if set(decisions) != {f['frame_id'] for f in frames}:
        raise ValueError('Review record must decide every eleven-v1 frame exactly once')
    if not record.get('reviewer') or not record.get('review_date'):
        raise ValueError('Review record is incomplete: reviewer and review_date must be set')
    kept, excluded = [], []
    for frame in frames:
        decision = decisions[frame['frame_id']]['human_decision']
        if not decision:
            raise ValueError(f"{frame['frame_id']} has no human decision; the review is not complete")
        action = decision['action']
        if action not in ACTIONS:
            raise ValueError(f"{frame['frame_id']}: unknown decision {action!r}")
        if len(frame['proposed_objects']) != 1:
            raise ValueError(f"{frame['frame_id']}: expected exactly one proposed object")
        if action == 'excluded':
            excluded.append({'frame_id': frame['frame_id'], 'order': frame['order'], 'split': frame['split'],
                             'reason': decision['reason'], 'review_date': decision['date']})
            continue
        out = copy.deepcopy(frame)
        out.update(annotation_status='human_reviewed', annotator=record['reviewer'], review_date=decision['date'],
                   review_decision=action, review_decision_note=decision.get('note'),
                   second_review=record['second_review'], objects=reviewed_objects(frame, decision),
                   human_review_required=False, exclude_from_scoring=False,
                   reference_eligibility='human_reviewed', annotation_revision=record['label_revision'],
                   eligible_for_training=True,
                   eligibility_reason='Human-reviewed label; see the review record.')
        kept.append(out)
    labels = {k: copy.deepcopy(v) for k, v in drafts.items() if k != 'frames'}
    labels.update(revision=record['label_revision'], parent_revision=drafts['revision'],
                  dataset_revision=record['hf_dataset_revision'],
                  label_policy=('Human-reviewed labels. Each object is an AI proposal that the named reviewer '
                                'accepted unchanged or corrected (box, and visibility where given); excluded '
                                'frames are listed with their reasons. See the review record. No second review '
                                'was performed.'),
                  review_record=str(RECORD.relative_to(ROOT)), excluded_frames=excluded, frames=kept)
    return labels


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
    counts = {s: sum(f['split'] == s for f in labels['frames']) for s in ('train', 'validation')}
    print(json.dumps({'labels': str((OUT / 'labels.json').relative_to(ROOT)), 'sha256': sha256(OUT / 'labels.json'),
                      'frames': len(labels['frames']), 'split_counts': counts,
                      'excluded': [e['frame_id'] for e in labels['excluded_frames']],
                      'record_expects': record.get('labels_sha256')}, indent=2))


if __name__ == '__main__':
    main()
