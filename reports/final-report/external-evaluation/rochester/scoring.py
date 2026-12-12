"""Point metrics for the single in-play ball; no box overlap is inferred."""

import math


CONFIDENCE = 0.25
RADIUS = 0.0075 * math.hypot(1920, 1080)


def score_frame(reference, prediction):
    if prediction['image_shape'] != [1080, 1920]:
        raise ValueError('Predictions must use the native raster')
    boxes, confidence = prediction['boxes_xyxy'], prediction['confidence']
    if len(boxes) != len(confidence):
        raise ValueError('Prediction box/confidence lengths differ')
    if any(len(b) != 4 or not all(math.isfinite(v) for v in b) or
           not (0 <= b[0] <= b[2] <= 1920 and 0 <= b[1] <= b[3] <= 1080)
           for b in boxes):
        raise ValueError('Invalid native box coordinates')
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in confidence):
        raise ValueError('Invalid confidence')
    kept = [i for i, value in enumerate(confidence) if value >= CONFIDENCE]
    top = max(kept, key=lambda i: confidence[i]) if kept else None
    centers = {i: [(boxes[i][0] + boxes[i][2]) / 2,
                   (boxes[i][1] + boxes[i][3]) / 2] for i in kept}
    visible = reference['ball_present']
    truth = reference['center_pixels']
    if visible and (truth is None or not all(math.isfinite(v) for v in truth)):
        raise ValueError('Visible reference requires a finite center')
    error = math.dist(centers[top], truth) if visible and top is not None else None
    hit = error is not None and error <= RADIUS
    return dict(
        frame_id=reference['frame_id'], frame_index=reference['frame_index'],
        visible=visible, predicted=top is not None, top_index=top,
        top_confidence=confidence[top] if top is not None else None,
        predicted_center=centers[top] if top is not None else None,
        center_error_pixels=error, hit=hit,
        false_positive=top is not None and not hit,
        false_negative=visible and not hit,
        true_negative=not visible and top is None,
        wrong_location=visible and top is not None and not hit,
        visible_abstention=visible and top is None,
        absent_false_alarm=not visible and top is not None,
        kept_boxes=len(kept), extra_boxes=max(0, len(kept) - 1),
        any_box_hit=visible and any(math.dist(c, truth) <= RADIUS for c in centers.values()),
        hit_half_radius=error is not None and error <= RADIUS / 2,
        hit_double_radius=error is not None and error <= RADIUS * 2,
    )


def summarize(rows):
    count = lambda key: sum(bool(row[key]) for row in rows)
    divide = lambda numerator, denominator: numerator / denominator if denominator else None
    tp, fp, fn = count('hit'), count('false_positive'), count('false_negative')
    visible, absent = count('visible'), len(rows) - count('visible')
    if tp + fn != visible:
        raise ValueError('Visible targets lost from recall denominator')
    return dict(frames=len(rows), visible=visible, absent=absent,
                hits=tp, false_positives=fp, false_negatives=fn,
                true_negatives=count('true_negative'),
                location_recall=divide(tp, visible),
                point_precision=divide(tp, tp + fp),
                point_f1=divide(2 * tp, 2 * tp + fp + fn),
                frame_correctness=divide(tp + count('true_negative'), len(rows)),
                wrong_locations=count('wrong_location'),
                visible_abstentions=count('visible_abstention'),
                absent_false_alarms=count('absent_false_alarm'),
                absent_false_alarm_rate=divide(count('absent_false_alarm'), absent),
                retained_boxes=sum(row['kept_boxes'] for row in rows),
                extra_boxes=sum(row['extra_boxes'] for row in rows),
                any_box_recall=divide(count('any_box_hit'), visible),
                recall_half_radius=divide(count('hit_half_radius'), visible),
                recall_double_radius=divide(count('hit_double_radius'), visible))
