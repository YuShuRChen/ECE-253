"""Check reference identity and score semantics, including multiple balls."""
from pathlib import Path
import runpy

evaluate = runpy.run_path(str(Path(__file__).with_name('evaluate.py')))['evaluate']


def inputs(refs, boxes, confidence):
    return {'f':{'objects':[{'bbox_xyxy':r} for r in refs]}}, {
        'f':{'boxes_xyxy':boxes,'confidence':confidence}}


def test_one_prediction_cannot_match_two_overlapping_references():
    lab,pred=inputs([[0,0,10,10],[5,0,15,10]],[[0,0,15,10]],[.9])
    result,detail=evaluate(lab,pred,['f'])
    assert result['matched']==1 and result['balls']==2
    assert result['reference_recall']==.5
    assert sum(x['matched'] for x in detail)==1
    assert result['all_references_matched_frames']==0
    assert result['precision_against_known_references_lower_bound']==1.


def test_subthreshold_aligned_box_affects_score_but_not_operating_recall():
    lab,pred=inputs([[0,0,10,10]],[[0,0,10,10]],[.1])
    result,detail=evaluate(lab,pred,['f'])
    assert result['matched']==0 and result['S_ref']==.1
    assert result['precision_against_known_references_lower_bound'] is None
    assert detail[0]['iou'] is None


def test_empty_predictions_keep_all_reference_denominators():
    lab,pred=inputs([[0,0,10,10],[20,20,30,30]],[],[])
    result,detail=evaluate(lab,pred,['f'])
    assert result['balls']==2 and result['matched']==0
    assert result['S_ref']==result['mean_iou_matched']==0
    assert len(detail)==2


def test_duplicate_detections_reduce_precision_without_changing_recall():
    lab,pred=inputs([[0,0,10,10]],[[0,0,10,10],[0,0,10,10]],[.9,.8])
    result,_=evaluate(lab,pred,['f'])
    assert result['matched']==1 and result['reference_recall']==1.
    assert result['kept_predictions']==2
    assert result['precision_against_known_references_lower_bound']==.5
