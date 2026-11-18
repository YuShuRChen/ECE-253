"""Detection scoring against reviewed labels (see results/seven100-v1-review1/EVALUATION_PLAN.md).

Pure functions: one-to-one IoU matching, frozen-threshold selection, AP50 and
localisation errors. Callers are responsible for checking that compared runs are
paired (same inputs, model, detector settings and code).
"""
import math


def box_iou(box, reference):
    ix = max(0.0, min(box[2], reference[2]) - max(box[0], reference[0]))
    iy = max(0.0, min(box[3], reference[3]) - max(box[1], reference[1]))
    inter = ix * iy
    union = (box[2] - box[0]) * (box[3] - box[1]) + (reference[2] - reference[0]) * (reference[3] - reference[1]) - inter
    return inter / union if union > 0 else 0.0


def match_frame(boxes, confidences, references, iou_threshold=0.5, min_confidence=0.0):
    """Greedy one-to-one matching in descending confidence.

    Returns (predictions, matches): predictions is a list of (confidence, is_true_positive)
    for every kept prediction; matches is a list of (prediction_index, reference_index, iou).
    """
    if len(boxes) != len(confidences):
        raise ValueError('Inconsistent prediction arrays')
    order = sorted((i for i, c in enumerate(confidences) if c >= min_confidence), key=lambda i: -confidences[i])
    used, predictions, matches = set(), [], []
    for i in order:
        best, best_iou = None, iou_threshold
        for j, ref in enumerate(references):
            if j in used:
                continue
            iou = box_iou(boxes[i], ref)
            if iou >= best_iou:
                best, best_iou = j, iou
        if best is None:
            predictions.append((confidences[i], False))
        else:
            used.add(best)
            predictions.append((confidences[i], True))
            matches.append((i, best, best_iou))
    return predictions, matches


def average_precision(scored, n_references):
    """All-point interpolated AP from pooled (confidence, is_tp) pairs."""
    if n_references <= 0:
        raise ValueError('AP needs at least one reference')
    ranked = sorted(scored, key=lambda item: -item[0])
    tp = fp = 0
    recalls, precisions = [0.0], [1.0]
    for _, is_tp in ranked:
        tp += is_tp
        fp += not is_tp
        recalls.append(tp / n_references)
        precisions.append(tp / (tp + fp))
    for k in range(len(precisions) - 2, -1, -1):
        precisions[k] = max(precisions[k], precisions[k + 1])
    return sum((recalls[k] - recalls[k - 1]) * precisions[k] for k in range(1, len(recalls)))


def select_threshold(frames, iou_threshold=0.5):
    """Confidence maximising F1 over frames [(boxes, confidences, references)]; ties -> higher threshold."""
    candidates = sorted({c for _, confs, _ in frames for c in confs}, reverse=True)
    if not candidates:
        raise ValueError('No predictions to select a threshold from')
    n_ref = sum(len(refs) for _, _, refs in frames)
    best = None
    for thr in candidates:
        tp = n_pred = 0
        for boxes, confs, refs in frames:
            preds, _ = match_frame(boxes, confs, refs, iou_threshold, thr)
            tp += sum(p for _, p in preds)
            n_pred += len(preds)
        f1 = 2 * tp / (n_pred + n_ref) if n_pred + n_ref else 0.0
        if best is None or f1 > best[1] + 1e-12:
            best = (thr, f1)
    return best


def center_error(box, reference_center, width, height):
    """Native-pixel and diagonal-normalised distance from a box center to a reference center."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    distance = math.hypot(cx - reference_center[0], cy - reference_center[1])
    return distance, distance / math.hypot(width, height)
