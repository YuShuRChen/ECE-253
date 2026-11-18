"""Independent numerical checks for the proposed standard RL implementation."""
import numpy as np
import pytest

from workspaces.deblurring.methods import richardson_lucy


def test_one_iteration_matches_independent_periodic_three_tap_update():
    # Catches inverse filtering substituted for RL, a wrong axis or wrong update.
    image = np.tile(np.array([30, 45, 90, 210, 150, 60, 30], dtype=np.uint8)[None, :, None], (5, 1, 3))
    y = image.astype(float) / 255
    forward = (np.roll(y, -1, axis=1) + y + np.roll(y, 1, axis=1)) / 3
    ratio = y / forward
    expected = y * (np.roll(ratio, -1, axis=1) + ratio + np.roll(ratio, 1, axis=1)) / 3
    expected = np.clip(np.rint(expected * 255), 0, 255).astype(np.uint8)
    out = richardson_lucy(image, {'length_px': 3, 'iterations': 1, 'pad': 0})
    np.testing.assert_allclose(out.astype(float), expected, atol=1)


def test_known_blur_restoration_improves_error_without_mutating_rgb_input():
    # Catches identity/placeholders, geometric shifts and input mutation.
    clean = np.full((64, 80, 3), 20.0)
    clean[16:48, 20:60] = [160, 200, 120]
    blurred = sum(np.roll(clean, offset, axis=1) for offset in range(-3, 4)) / 7
    image = np.rint(blurred).astype(np.uint8)
    before = image.copy()
    out = richardson_lucy(image, {'length_px': 7, 'iterations': 20, 'pad': 0})
    assert np.mean((out.astype(float)-clean)**2) < np.mean((image.astype(float)-clean)**2)
    np.testing.assert_array_equal(image, before)
    assert out.shape == image.shape and out.dtype == np.uint8


@pytest.mark.parametrize('level', [0, 80, 255])
def test_constant_inputs_have_no_periodic_boundary_halos(level):
    # Catches zero divisions and incorrect boundary handling of a constant field.
    image = np.full((17, 19, 3), level, dtype=np.uint8)
    out = richardson_lucy(image, {'length_px': 7, 'iterations': 20, 'pad': 16})
    np.testing.assert_array_equal(out, image)


def test_delta_psf_preserves_all_rgb_values():
    # Catches channel mixing, contrast rescaling and inappropriate rounding.
    image = np.arange(255, dtype=np.uint8).reshape(5, 17, 3)
    out = richardson_lucy(image, {'length_px': 1, 'iterations': 3, 'pad': 0})
    np.testing.assert_array_equal(out, image)


@pytest.mark.parametrize('params', [
    {'iterations': 0}, {'iterations': True}, {'iterations': 1.5},
    {'epsilon': 0}, {'epsilon': float('nan')}, {'pad': -1}, {'pad': True},
    {'length_px': 4}, {'angle_deg': float('inf')},
])
def test_rejects_invalid_numerical_parameters(params):
    with pytest.raises(ValueError):
        richardson_lucy(np.zeros((16, 16, 3), dtype=np.uint8), params)
