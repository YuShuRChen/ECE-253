"""Protect lab-book calculations from background boxes and stale references."""
import hashlib
import importlib.util
from pathlib import Path
import pytest
import numpy as np

spec = importlib.util.spec_from_file_location('build_labbook', Path(__file__).resolve().parents[1] / 'scripts/build_labbook.py')
book = importlib.util.module_from_spec(spec)
spec.loader.exec_module(book)


@pytest.mark.parametrize('box,reference,expected', [
    ([0, 0, 2, 2], [0, 0, 2, 2], 1),
    ([0, 0, 2, 2], [1, 0, 3, 2], 1/3),
    ([0, 0, 2, 2], [3, 3, 4, 4], 0),
])
def test_iou_uses_intersection_over_union(box, reference, expected):
    assert book.box_iou(box, reference) == pytest.approx(expected)


def test_conditional_mean_does_not_silently_count_missing_predictions_as_zero():
    assert book.mean_present([0.8, None, 0.6]) == pytest.approx(0.7)
    assert book.mean_present([None]) is None


def test_reference_drift_is_rejected(tmp_path):
    path = tmp_path/'annotation.json'
    path.write_bytes(b'original')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    book.verify_reference_digest(path, digest)
    path.write_bytes(b'revised')
    with pytest.raises(ValueError, match='reference'):
        book.verify_reference_digest(path, digest)


def test_high_confidence_background_does_not_replace_low_confidence_ball():
    frame = {'boxes_xyxy': [[10, 10, 12, 12], [0, 0, 2, 2]], 'confidence': [0.9, 0.2]}
    matched = book.matched_target(frame, [0, 0, 2, 2])
    assert matched['confidence'] == 0.2 and matched['iou'] == 1
    assert book.matched_target(frame, [20, 20, 22, 22]) is None


def test_local_change_metrics_do_not_charge_unchanged_background():
    original = np.full((10, 10, 3), 100, dtype=np.uint8)
    restored = original.copy()
    restored[3:5, 3:5] += 20
    metrics = book.image_effects(original, restored, [3, 3, 5, 5], ring_width=2)
    assert metrics['roi_rgb_mae'] == 20
    assert metrics['outside_rgb_mae'] == 0
    assert metrics['full_rgb_mae'] == pytest.approx(0.8)
    assert metrics['changed_pixel_fraction'] == pytest.approx(0.04)
    assert metrics['roi_gradient_energy_gain'] is None
    assert metrics['full_endpoint_fraction_delta'] == 0


def test_clipping_proxy_reports_new_range_endpoint_pixels():
    original = np.full((10, 10, 3), 100, dtype=np.uint8)
    restored = original.copy()
    restored[3:5, 3:5] = 255
    metrics = book.image_effects(original, restored, [3, 3, 5, 5], ring_width=2)
    assert metrics['roi_endpoint_fraction'] == 1
    assert metrics['full_endpoint_fraction_delta'] == pytest.approx(0.04)


def test_box_geometry_preserves_center_units_and_missing_references():
    metrics = book.prediction_geometry([1, 0, 5, 2], [0, 0, 2, 2], [0, 1], (6, 8))
    assert metrics['box_area_ratio'] == 2
    assert metrics['center_error_px'] == 3
    assert metrics['center_error_diagonal'] == pytest.approx(0.3)
    assert book.prediction_geometry([1, 0, 5, 2], [0, 0, 2, 2], None, (6, 8))['center_error_px'] is None


def test_ring_gradients_see_neighbors_outside_the_measurement_ring():
    # A derivative at the ring boundary needs the next image pixel; reflecting
    # the cropped ring instead would incorrectly report unchanged edge energy.
    original = np.repeat(np.tile(np.arange(10, dtype=np.uint8)*5+100, (10, 1))[:, :, None], 3, axis=2)
    restored = original.copy()
    restored[:, 7] += 40
    metrics = book.image_effects(original, restored, [3, 3, 5, 5], ring_width=2)
    assert metrics['ring_gradient_energy_gain'] > 2


def test_local_contrast_increase_is_measured_with_a_fixed_ring():
    gray = np.tile((np.arange(10) % 2)*10+100, (10, 1)).astype(np.uint8)
    original = np.repeat(gray[:, :, None], 3, axis=2)
    restored = original.copy()
    restored[3:5, 3:5] += 20
    raw = book.image_effects(original, original, [3, 3, 5, 5], ring_width=2)
    processed = book.image_effects(original, restored, [3, 3, 5, 5], ring_width=2)
    assert raw['roi_ring_luma_cnr'] == pytest.approx(0)
    assert processed['roi_ring_luma_cnr'] == pytest.approx(20/(50**0.5), rel=1e-4)
    assert processed['roi_ring_lab_distance'] > raw['roi_ring_lab_distance']


def test_reblur_residual_distinguishes_a_matching_latent_from_double_blur():
    latent = np.zeros((15, 21, 3), dtype=np.uint8)
    latent[:, 10] = 210
    observed = np.zeros_like(latent)
    observed[:, 7:14] = 30  # independent exact 7-tap forward blur
    recovered = book.image_effects(observed, latent, [6, 4, 15, 11], ring_width=2)
    unchanged = book.image_effects(observed, observed, [6, 4, 15, 11], ring_width=2)
    assert recovered['roi_reblur_rmse'] == pytest.approx(0, abs=1e-4)
    assert unchanged['roi_reblur_rmse'] > 0
