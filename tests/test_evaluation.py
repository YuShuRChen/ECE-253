import math

import pytest

from ece253.evaluation import average_precision, box_iou, center_error, match_frame, select_threshold


def test_iou_half_overlap():
    assert box_iou([0, 0, 2, 2], [1, 0, 3, 2]) == pytest.approx(2 / 6)
    assert box_iou([0, 0, 1, 1], [2, 2, 3, 3]) == 0.0


def test_matching_is_one_to_one_and_confidence_ordered():
    ref = [[0, 0, 10, 10]]
    boxes = [[0, 0, 10, 10], [1, 1, 10, 10]]
    preds, matches = match_frame(boxes, [0.4, 0.9], ref)
    # the higher-confidence box claims the only reference; the other is a false positive
    assert preds == [(0.9, True), (0.4, False)]
    assert matches[0][0] == 1


def test_matching_respects_iou_and_confidence_thresholds():
    ref = [[0, 0, 10, 10]]
    preds, _ = match_frame([[5, 5, 15, 15]], [0.9], ref)
    assert preds == [(0.9, False)]
    preds, _ = match_frame([[0, 0, 10, 10]], [0.2], ref, min_confidence=0.3)
    assert preds == []


def test_average_precision_known_values():
    assert average_precision([(0.9, True), (0.8, True)], 2) == pytest.approx(1.0)
    # TP, FP, TP with 2 references -> precision envelope 1.0 up to r=0.5, 2/3 up to r=1
    assert average_precision([(0.9, True), (0.8, False), (0.7, True)], 2) == pytest.approx(0.5 + 0.5 * 2 / 3)
    assert average_precision([], 1) == 0.0


def test_threshold_selection_prefers_best_f1_then_higher_threshold():
    ref = [[0, 0, 10, 10]]
    frames = [([[0, 0, 10, 10], [50, 50, 60, 60]], [0.8, 0.3], ref),
              ([[0, 0, 10, 10]], [0.6], ref)]
    thr, f1 = select_threshold(frames)
    assert thr == 0.6 and f1 == pytest.approx(1.0)


def test_center_error_is_normalised_by_diagonal():
    d, n = center_error([0, 0, 6, 8], [0, 0], 30, 40)
    assert d == pytest.approx(5.0) and n == pytest.approx(5 / 50)
    assert math.isclose(center_error([0, 0, 2, 2], [1, 1], 3, 4)[0], 0.0)
