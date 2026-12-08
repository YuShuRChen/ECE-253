"""Selected-reference evaluation using canonical one-to-one box matching."""
from statistics import mean

from ece253.evaluation import average_precision, box_iou, match_frame


def evaluate(labels, predictions, ids, threshold=.25):
    details, scored = [], []
    kept = matched = total = all_matched = 0
    for fid in ids:
        objects = labels[fid]['objects']
        refs = [obj['bbox_xyxy'] for obj in objects]
        pred = predictions[fid]
        boxes, conf = pred['boxes_xyxy'], pred['confidence']
        diagnostic, low = match_frame(boxes, conf, refs, min_confidence=.05)
        operating, high = match_frame(boxes, conf, refs, min_confidence=threshold)
        scored.extend(diagnostic)
        kept += len(operating); matched += len(high); total += len(refs)
        all_matched += len(high) == len(refs)
        low_by_ref = {j: (conf[i], u) for i, j, u in low}
        high_by_ref = {j: (i, conf[i], u) for i, j, u in high}
        for j, obj in enumerate(objects):
            c, u = low_by_ref.get(j, (0., 0.))
            at = high_by_ref.get(j)
            # Independent existence check: an unmatched reference can still have
            # a qualifying box already assigned to a different reference.
            any_box = any(c0 >= threshold and box_iou(b, refs[j]) >= .5
                          for b, c0 in zip(boxes, conf))
            details.append({'frame_id': fid, 'reference_index': j,
                            'reference_key': f'{fid}:{j}', 'matched': bool(at),
                            'prediction_index': at[0] if at else None,
                            'confidence': at[1] if at else None,
                            'iou': at[2] if at else None,
                            'S_ref': c*u, 'any_qualifying_box': any_box})
    return {
        'frames': len(ids), 'balls': total, 'matched': matched,
        'reference_recall': round(matched/total, 4),
        'all_references_matched_frames': all_matched,
        'S_ref': round(mean(x['S_ref'] for x in details), 4),
        'mean_iou_matched': round(mean(x['iou'] for x in details if x['matched']), 4) if matched else 0.,
        'kept_predictions': kept,
        'precision_against_known_references_lower_bound': round(matched/kept, 4) if kept else None,
        'unmatched_predictions_not_verified_false_positives': kept-matched,
        'selected_reference_ap50_diagnostic': round(average_precision(scored, total), 4),
    }, details
