from pathlib import Path
import runpy

import pytest

VALIDATE = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'experiments/illumination-review-v1/import_review.py'))['validate_export']


def fixture_review():
    frame = {'frame_id': 'frame_a', 'sha256': 'abc', 'width': 100, 'height': 60, 'session_id': 'session-003', 'split': 'unassigned'}
    selection = {'version': 'review-v1', 'frames': [{'review_id': 'I01', 'frame': frame}]}
    row = {k: frame[k] for k in ['frame_id', 'sha256', 'width', 'height', 'session_id']}
    row.update(review_id='I01', source_split='unassigned', annotation_status='human_reviewed', human_attestation=True,
               reviewer='Human reviewer', review_date='2026-12-06', ball_state='visible',
               objects=[{'bbox_xyxy': [10, 15, 30, 25], 'center_xy': [20, 20]}], artifact_regions=[],
               issues={'illumination_glare': True, 'motion_blur': False, 'background_similarity': False})
    return selection, {'version': 'review-v1', 'selection_sha256': 'selection', 'frames': [row]}


def test_explicit_review_preserves_unknown_split_and_does_not_authorize_scoring():
    selection, export = fixture_review()
    result = VALIDATE(selection, 'selection', export)
    assert result[0]['source_split'] == 'unassigned' and result[0]['eligible_for_scoring'] is False
    assert result[0]['label_scope'] == 'selected_reference_only'


@pytest.mark.parametrize('mutation', ['draft', 'no_reviewer', 'no_attestation', 'wrong_split', 'bad_box', 'bad_center', 'wrong_selection'])
def test_proposals_and_invalid_reviews_cannot_be_promoted(mutation):
    selection, export = fixture_review(); row = export['frames'][0]
    if mutation == 'draft': row['annotation_status'] = 'unreviewed'
    if mutation == 'no_reviewer': row['reviewer'] = ''
    if mutation == 'no_attestation': row['human_attestation'] = False
    if mutation == 'wrong_split': row['source_split'] = 'test'
    if mutation == 'bad_box': row['objects'][0]['bbox_xyxy'][2] = 101
    if mutation == 'bad_center': row['objects'][0]['center_xy'] = [99, 59]
    if mutation == 'wrong_selection': export['selection_sha256'] = 'different'
    with pytest.raises(ValueError): VALIDATE(selection, 'selection', export)


def test_artifact_only_review_never_becomes_ball_absence():
    selection, export = fixture_review(); row = export['frames'][0]
    row.update(annotation_status='artifact_reviewed', ball_state='not_assessed', objects=None)
    result = VALIDATE(selection, 'selection', export)
    assert result[0]['objects'] is None and not result[0]['eligible_for_scoring']
    assert result[0]['label_scope'] == 'no_ball_annotation'
    row['objects'] = []
    with pytest.raises(ValueError): VALIDATE(selection, 'selection', export)


def test_negative_frame_requires_whole_frame_confirmation():
    selection, export = fixture_review(); row = export['frames'][0]
    row.update(ball_state='absent', objects=[])
    with pytest.raises(ValueError): VALIDATE(selection, 'selection', export)
    row['complete_frame_checked'] = True
    result = VALIDATE(selection, 'selection', export)[0]
    assert result['objects'] == [] and result['label_scope'] == 'whole_frame_negative'
