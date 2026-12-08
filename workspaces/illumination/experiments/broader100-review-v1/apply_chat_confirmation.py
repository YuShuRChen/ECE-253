"""Apply the user's explicit chat acceptance of this fixed packet's ball boxes.

This route records chat confirmation honestly; it does not manufacture browser
checkbox actions, full-frame coverage or human review of artifact suggestions.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import runpy

from ece253.data import sha256

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / 'data/annotations/broader100-review-v1/review-1.json'


def main():
    source = HERE/'review-selection.json'
    record_path = HERE/'chat-confirmation.json'
    record = json.loads(record_path.read_text())
    selection = json.loads(source.read_text())
    if sha256(source) != record['review_selection_sha256']:
        raise ValueError('Packet differs from the proposals the user confirmed')
    decisions = record['decisions']
    if set(decisions) != {r['review_id'] for r in selection['frames']}:
        raise ValueError('Confirmation must account for all 100 packet rows')
    validate_boxes = runpy.run_path(str(HERE.parent/'illumination-review-v1/import_review.py'))['validate_boxes']
    rows = []
    for item in selection['frames']:
        f = item['frame']; decision = decisions[item['review_id']]
        if sha256(ROOT/f['path']) != f['sha256']:
            raise ValueError('Source image changed')
        accepted = decision == 'accepted_boxes_unchanged'
        if accepted != (item['proposed_ball_state'] == 'visible'):
            raise ValueError('Only the 72 proposed-ball frames were accepted')
        if not accepted and decision != 'deferred_unreviewed':
            raise ValueError('Unexpected decision')
        objects = None
        if accepted:
            objects = [{k:deepcopy(o[k]) for k in ['bbox_xyxy','center_xy','visibility','blur_length_px','blur_angle_degrees']}
                       for o in item['proposed_objects']]
            validate_boxes(objects,f['width'],f['height'])
        rows.append({**deepcopy(f),'source_split':f['split'],'review_id':item['review_id'],
            'objects':objects,'annotation_status':'human_reviewed' if accepted else 'unreviewed',
            'ball_state':'visible' if accepted else 'not_assessed',
            'review_decision':decision,'reviewer':record['reviewer'] if accepted else None,
            'review_date':record['review_date'] if accepted else None,
            'review_method':'explicit_chat_confirmation' if accepted else None,
            'approved_fields':['objects'] if accepted else [],
            'issues':{k:None for k in ['illumination_glare','motion_blur','background_similarity']},
            'local_illumination_impairment':None,'artifact_regions':None,
            'artifact_flags_human_reviewed':False,'complete_frame_checked':False,
            'label_scope':'selected_reference_only' if accepted else 'no_ball_annotation',
            'deferred':not accepted,'second_review':None,'eligible_for_scoring':False,
            'proposal_source':{'path':str(source.relative_to(ROOT)),'sha256':sha256(source)}})
    accepted = [r for r in rows if r['annotation_status']=='human_reviewed']
    assert len(accepted)==72 and sum(len(r['objects']) for r in accepted)==78
    assert sum(r['deferred'] for r in rows)==28
    assert all(r['split']=='unassigned' and r['session_id'] in ['session-003','session-004'] for r in rows)
    doc = {'version':'broader100-review-v1','revision':'review-1',
        'status':'72 frames: proposed ball boxes human-confirmed unchanged in chat; 28 deferred',
        'review_record':str(record_path.relative_to(ROOT)),'review_record_sha256':sha256(record_path),
        'selection_sha256':sha256(source),'approved_fields':['objects'],
        'review_method':'explicit_chat_confirmation; no browser-export attestation inferred',
        'label_policy':'Selected-reference ball boxes only; artifact flags and exhaustive coverage unconfirmed. Evaluation requires a separate recorded protocol.',
        'frames':rows}
    content = json.dumps(doc,indent=2)+'\n'
    if OUTPUT.exists() and OUTPUT.read_text()!=content:
        raise FileExistsError('Never overwrite a different human annotation revision')
    OUTPUT.parent.mkdir(parents=True,exist_ok=True); OUTPUT.write_text(content)
    verification = {'status':'passed','reviewed_frames':72,'reviewed_ball_boxes':78,'deferred_frames':28,
        'reviewed_sessions':dict(Counter(r['session_id'] for r in accepted)),
        'reviewed_clips':len({r['video_id'] for r in accepted}),
        'source_image_hashes_verified':True,'native_geometry_verified':True,
        'unapproved_flags_remain_null':True,'full_frame_coverage_inferred':False,
        'deferred_frames_remain_unreviewed':True,'splits_preserved':True,
        'accuracy_metrics_computed':False,'labels_path':str(OUTPUT.relative_to(ROOT)),
        'labels_sha256':sha256(OUTPUT),'confirmation_sha256':sha256(record_path),
        'selection_sha256':sha256(source),'builder_sha256':sha256(Path(__file__))}
    (HERE/'confirmation-record.json').write_text(json.dumps(verification,indent=2)+'\n')
    print(json.dumps(verification,indent=2))


if __name__=='__main__':main()
