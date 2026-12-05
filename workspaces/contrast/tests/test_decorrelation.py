import numpy as np
import pytest
from workspaces.contrast.methods import clahe, decorrelation


def correlated_image(seed=0):
    rng = np.random.default_rng(seed)
    base = rng.normal(120, 30, (64, 64))
    small = rng.normal(0, 3, (64, 64, 3))
    rgb = np.stack([base, base * 0.95 + 5, base * 0.9 + 10], axis=2) + small
    return np.clip(rgb, 0, 255).astype(np.uint8)


def test_decorrelation_contract_and_input_immutable():
    image = correlated_image(); before = image.copy()
    out = decorrelation(image, {})
    assert out.shape == image.shape and out.dtype == np.uint8
    np.testing.assert_array_equal(image, before)
    assert not np.array_equal(out, image)


def test_decorrelation_reduces_channel_correlation():
    image = correlated_image()
    out = decorrelation(image, {'sample_step': 1})
    before = np.corrcoef(image.reshape(-1, 3).T.astype(float))
    after = np.corrcoef(out.reshape(-1, 3).T.astype(float))
    assert np.abs(after[0, 1]) < np.abs(before[0, 1]) - 0.3


def test_decorrelation_uniform_and_single_color_inputs_unchanged():
    uniform = np.full((16, 16, 3), 77, dtype=np.uint8)
    np.testing.assert_array_equal(decorrelation(uniform, {}), uniform)
    pixel = np.array([[[10, 200, 30]]], dtype=np.uint8)
    np.testing.assert_array_equal(decorrelation(pixel, {}), pixel)


def test_decorrelation_gray_input_stays_finite():
    gray = np.repeat(np.tile(np.arange(0, 256, 4, dtype=np.uint8), (8, 1))[:, :, None], 3, axis=2)
    out = decorrelation(gray, {'max_gain': 4.0})
    assert out.dtype == np.uint8 and np.isfinite(out).all()


def test_decorrelation_strength_zero_is_identity():
    image = correlated_image(1)
    np.testing.assert_array_equal(decorrelation(image, {'strength': 0.0}), image)


@pytest.mark.parametrize('params', [{'target_sigma': 0}, {'regularization': -1}, {'max_gain': 0},
                                    {'strength': 1.5}, {'sample_step': 0}, {'sample_step': True}])
def test_decorrelation_rejects_invalid_parameters(params):
    with pytest.raises(ValueError):
        decorrelation(correlated_image(), params)


def test_clahe_defaults_unchanged_and_strength_zero_identity_on_L():
    image = correlated_image(2)
    explicit = clahe(image, {'clip_limit': 2.0, 'tile_grid': [8, 8], 'strength': 1.0, 'channels': ['L']})
    np.testing.assert_array_equal(clahe(image, {}), explicit)
    import cv2
    roundtrip = cv2.cvtColor(cv2.cvtColor(image, cv2.COLOR_RGB2LAB), cv2.COLOR_LAB2RGB)
    np.testing.assert_array_equal(clahe(image, {'strength': 0.0}), roundtrip)


@pytest.mark.parametrize('params', [{'strength': -0.1}, {'channels': []}, {'channels': ['H']}, {'channels': ['L', 'L']}])
def test_clahe_rejects_invalid_adaptation_parameters(params):
    with pytest.raises(ValueError):
        clahe(correlated_image(), params)


def test_decorrelation_lab_ab_keeps_lightness_and_changes_chroma():
    import cv2
    rng = np.random.default_rng(3)
    image = np.clip(rng.normal([120, 130, 60], [20, 22, 10], (48, 48, 3)), 0, 255).astype(np.uint8)
    out = decorrelation(image, {'space': 'lab_ab', 'max_gain': 3.0})
    lab_in, lab_out = cv2.cvtColor(image, cv2.COLOR_RGB2LAB), cv2.cvtColor(out, cv2.COLOR_RGB2LAB)
    assert out.shape == image.shape and out.dtype == np.uint8
    assert np.mean(np.abs(lab_in[:, :, 0].astype(int) - lab_out[:, :, 0])) < 2.0
    assert lab_out[:, :, 1:].astype(float).std() > lab_in[:, :, 1:].astype(float).std()


def test_decorrelation_rejects_unknown_space():
    with pytest.raises(ValueError):
        decorrelation(correlated_image(), {'space': 'hsv'})


def test_tiled_decorrelation_contract_and_uniform_tiles():
    image = correlated_image(4); before = image.copy()
    out = decorrelation(image, {'tile_grid': [4, 4], 'max_gain': 2.0, 'sample_step': 1})
    assert out.shape == image.shape and out.dtype == np.uint8 and not np.array_equal(out, image)
    np.testing.assert_array_equal(image, before)
    uniform = np.full((32, 32, 3), 50, dtype=np.uint8)
    np.testing.assert_array_equal(decorrelation(uniform, {'tile_grid': [4, 4]}), uniform)


def test_tiled_decorrelation_one_tile_matches_global():
    image = correlated_image(5)
    tiled = decorrelation(image, {'tile_grid': [1, 1], 'sample_step': 1}).astype(int)
    global_ = decorrelation(image, {'sample_step': 1}).astype(int)
    assert np.max(np.abs(tiled - global_)) <= 1


@pytest.mark.parametrize('grid', [[0, 4], [4], [2.5, 4]])
def test_tiled_decorrelation_rejects_bad_grid(grid):
    with pytest.raises(ValueError):
        decorrelation(correlated_image(), {'tile_grid': grid})


def test_clahe_decorrelation_matches_sequential_calls():
    from workspaces.contrast.methods import clahe_decorrelation
    image = correlated_image(6); before = image.copy()
    c, d = {'clip_limit': 1.0, 'tile_grid': [4, 4], 'channels': ['L', 'b'], 'strength': 0.5}, {'max_gain': 2.0, 'strength': 0.25}
    np.testing.assert_array_equal(clahe_decorrelation(image, {'clahe': c, 'decorrelation': d}), decorrelation(clahe(image, c), d))
    np.testing.assert_array_equal(clahe_decorrelation(image, {'clahe': c, 'decorrelation': d, 'order': 'decorrelation_first'}),
                                  clahe(decorrelation(image, d), c))
    np.testing.assert_array_equal(image, before)
    with pytest.raises(ValueError):
        clahe_decorrelation(image, {'order': 'both'})


def test_decorrelation_preserve_luma_keeps_luma():
    image = correlated_image(7)
    out = decorrelation(image, {'max_gain': 2.0, 'preserve_luma': True, 'sample_step': 1})
    luma = np.array([0.299, 0.587, 0.114])
    unclipped = (out > 0).all(axis=2) & (out < 255).all(axis=2)
    diff = np.abs(out.astype(float) @ luma - image.astype(float) @ luma)[unclipped]
    assert diff.max() <= 1.0 and not np.array_equal(out, image)
    with pytest.raises(ValueError):
        decorrelation(image, {'preserve_luma': 'yes'})


def test_decorrelation_min_gain_never_compresses_main_axis():
    image = correlated_image(8)
    out = decorrelation(image, {'min_gain': 1.0, 'max_gain': 2.0, 'sample_step': 1})
    flat_in, flat_out = image.reshape(-1, 3).astype(float), out.reshape(-1, 3).astype(float)
    axis = np.linalg.eigh(np.cov(flat_in, rowvar=False))[1][:, -1]
    assert (flat_out @ axis).std() >= 0.97 * (flat_in @ axis).std()
    with pytest.raises(ValueError):
        decorrelation(image, {'min_gain': 3.0, 'max_gain': 2.0})


def test_decorrelation_exclude_clipped_and_smoothing_options():
    image = correlated_image(9); image[:8] = 255
    out = decorrelation(image, {'exclude_clipped': True, 'smooth_sigma': 2.0, 'min_gain': 1.0, 'max_gain': 2.0})
    assert out.shape == image.shape and out.dtype == np.uint8 and not np.array_equal(out, image)
    np.testing.assert_array_equal(decorrelation(image, {'smooth_sigma': 0.0}), decorrelation(image, {}))
    for bad in ({'exclude_clipped': 1}, {'smooth_sigma': -1}):
        with pytest.raises(ValueError):
            decorrelation(image, bad)
