"""Validate an explicit human export; never convert AI drafts into approvals."""
import argparse
import json
import math
from pathlib import Path

from ece253.data import sha256

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent


def validate_boxes(objects, width, height):
    if not isinstance(objects, list):
        raise ValueError('Reviewed boxes must be a list')
    for obj in objects:
        box = obj.get('bbox_xyxy')
        if not isinstance(box, list) or len(box) != 4 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in box):
            raise ValueError('Invalid box numbers')
        left, top, right, bottom = box
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError('Box exceeds native geometry or has no area')
        center = obj.get('center_xy')
        if center is not None and (not isinstance(center, list) or len(center) != 2 or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in center) or not left <= center[0] <= right or not top <= center[1] <= bottom):
            raise ValueError('Invalid center or center outside reviewed box')


def validate_export(selection, selection_sha256, export):
    if export.get('selection_sha256') != selection_sha256 or export.get('version') != selection['version']:
        raise ValueError('Review belongs to another selection')
    originals = {r['review_id']: r for r in selection['frames']}
    rows = export.get('frames')
    if not isinstance(rows, list) or len(rows) != len(originals) or len({r.get('review_id') for r in rows}) != len(originals):
        raise ValueError('Review must cover the fixed selection exactly once')
    approved = []
    for row in rows:
        source = originals.get(row.get('review_id'))
        if source is None:
            raise ValueError('Unknown frame')
        frame = source['frame']
        for key in ['frame_id', 'sha256', 'width', 'height', 'session_id']:
            if row.get(key) != frame[key]:
                raise ValueError(f'Frame identity/geometry mismatch: {key}')
        if row.get('source_split') != frame['split']:
            raise ValueError('Review cannot change a source split')
        status = row.get('annotation_status', 'unreviewed')
        if status == 'unreviewed':
            continue
        if status not in {'human_reviewed', 'artifact_reviewed', 'human_reviewed_excluded'}:
            raise ValueError('Unsupported review status')
        if row.get('human_attestation') is not True or not isinstance(row.get('reviewer'), str) or not row['reviewer'].strip() or not isinstance(row.get('review_date'), str) or not row['review_date'].strip():
            raise ValueError('Explicit reviewer identity, date and personal attestation are required')
        issues = row.get('issues', {})
        if type(issues.get('illumination_glare')) is not bool:
            raise ValueError('Glare issue must be human reviewed')
        state = row.get('ball_state')
        if state == 'visible':
            if status != 'human_reviewed' or not row.get('objects') or any(type(issues.get(k)) is not bool for k in ['motion_blur', 'background_similarity']):
                raise ValueError('Visible reference requires boxes and reviewed issue fields')
            validate_boxes(row['objects'], frame['width'], frame['height'])
        elif state == 'absent':
            if status != 'human_reviewed' or row.get('objects') != [] or row.get('complete_frame_checked') is not True:
                raise ValueError('Ball absence requires explicit complete-frame confirmation')
        elif state in {'not_assessed', 'ambiguous'}:
            if row.get('objects') is not None or status != ('artifact_reviewed' if state == 'not_assessed' else 'human_reviewed_excluded'):
                raise ValueError('Unknown/ambiguous balls must remain null and excluded')
        else:
            raise ValueError('Unsupported ball-review state')
        validate_boxes(row.get('artifact_regions', []), frame['width'], frame['height'])
        # Human annotations alone do not select an evaluation split or protocol.
        scope = ('no_ball_annotation' if state in {'not_assessed', 'ambiguous'} else
                 'whole_frame_negative' if state == 'absent' else
                 'all_visible_balls' if row.get('complete_frame_checked') else 'selected_reference_only')
        approved.append({**row, 'eligible_for_scoring': False, 'label_scope': scope})
    if not approved:
        raise ValueError('No explicit human reviews; AI drafts cannot be imported as reviewed labels')
    return approved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--selection', type=Path, default=HERE / 'selection.json')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Never overwrite a previous human-review import')
    selection_path = args.selection
    selection = json.loads(selection_path.read_text())
    export = json.loads(args.review.read_text())
    rows = validate_export(selection, sha256(selection_path), export)
    for row in selection['frames']:
        if sha256(ROOT / row['frame']['path']) != row['frame']['sha256']:
            raise ValueError('Source image changed')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'version': selection['version'], 'selection_sha256': sha256(selection_path),
        'human_export_sha256': sha256(args.review), 'importer_sha256': sha256(Path(__file__)),
        'status': 'human-reviewed annotations; evaluation requires a separate dated protocol and session split',
        'frames': rows}, indent=2) + '\n')
    print(f'Imported {len(rows)} explicitly reviewed frames to {args.output}')


if __name__ == '__main__':
    main()
