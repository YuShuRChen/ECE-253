"""Strength blending and region-limited restoration (train-sweep-v2); defaults must not change v1 output."""
import numpy as np
import pytest

from workspaces.deblurring import methods
from workspaces.deblurring.methods import richardson_lucy, roi_mask, wiener

BACKENDS = [(wiener, {'length_px': 7, 'regularization': 0.01, 'pad': 4}),
            (richardson_lucy, {'length_px': 7, 'iterations': 5, 'pad': 4})]


def textured(seed=0, shape=(48, 64)):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, (*shape, 3), dtype=np.uint8)


@pytest.mark.parametrize('method,params', BACKENDS)
def test_strength_one_and_roi_off_equal_the_default_call(method, params):
    image = textured()
    np.testing.assert_array_equal(method(image, params), method(image, {**params, 'strength': 1.0, 'roi': False}))


@pytest.mark.parametrize('method,params', BACKENDS)
def test_strength_interpolates_between_input_and_full_restoration(method, params):
    image = textured(1)
    full = method(image, params).astype(float)
    half = method(image, {**params, 'strength': 0.5}).astype(float)
    tiny = method(image, {**params, 'strength': 1e-9})
    np.testing.assert_array_equal(tiny, image)
    # Half strength sits midway up to rounding of the unrounded restoration (plus clipping at 0/255).
    inside = (full > 0) & (full < 255)
    assert np.abs(half - (image + full) / 2)[inside].max() <= 1.0


@pytest.mark.parametrize('method,params', BACKENDS)
def test_roi_without_proposals_returns_the_input(method, params, monkeypatch):
    monkeypatch.setattr(methods, 'candidate_boxes', lambda image: [])
    image = textured(2); before = image.copy()
    out = method(image, {**params, 'roi': True})
    np.testing.assert_array_equal(out, image)
    np.testing.assert_array_equal(image, before)
    assert out.dtype == np.uint8 and out.shape == image.shape


@pytest.mark.parametrize('method,params', BACKENDS)
def test_roi_changes_only_near_the_proposal(method, params, monkeypatch):
    monkeypatch.setattr(methods, 'candidate_boxes', lambda image: [[60, 60, 64, 64]])
    image = textured(3, shape=(256, 384))
    out = method(image, {**params, 'roi': True})
    full = method(image, params)
    changed = np.any(out != image, axis=2)
    ys, xs = np.nonzero(changed)
    # Square side max(3*4, 4+8*7) = 60 around (62, 62), plus a feather of a few pixels.
    assert ys.min() >= 25 and ys.max() <= 99 and xs.min() >= 25 and xs.max() <= 99
    np.testing.assert_array_equal(out[62, 62], full[62, 62])


def test_roi_mask_is_one_inside_and_zero_far_away():
    mask = roi_mask((400, 600), [[100, 100, 120, 110]], 11)
    assert mask[105, 110] == pytest.approx(1.0) and mask[300, 500] == 0
    assert roi_mask((400, 600), [], 11) is None


@pytest.mark.parametrize('method,params', BACKENDS)
@pytest.mark.parametrize('bad', [{'strength': 0}, {'strength': 1.5}, {'strength': float('nan')}, {'strength': True},
                                 {'roi': 1}, {'roi': 'yes'}])
def test_invalid_blend_params_are_rejected(method, params, bad):
    with pytest.raises(ValueError):
        method(textured(), {**params, **bad})
