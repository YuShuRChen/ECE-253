import importlib
import numpy as np
import pytest

from ece253.processing import apply_method, validate_rgb


def test_identity_preserves_pixels_without_aliasing():
    image = np.arange(60, dtype=np.uint8).reshape(4, 5, 3)
    result = apply_method(image, {"entrypoint": "identity", "params": {}})
    np.testing.assert_array_equal(result, image)
    assert not np.shares_memory(result, image)


@pytest.mark.parametrize('image', [np.zeros((4, 5), dtype=np.uint8), np.zeros((4, 5, 3)), np.zeros((0, 5, 3), dtype=np.uint8)])
def test_reject_invalid_rgb_inputs(image):
    with pytest.raises(ValueError):
        validate_rgb(image)


def test_research_entrypoints_fail_explicitly():
    for workspace, methods in {'illumination': ['msr', 'uformer'], 'deblurring': ['wiener', 'richardson_lucy'], 'contrast': ['clahe', 'decorrelation']}.items():
        for method in methods:
            with pytest.raises(NotImplementedError):
                apply_method(np.zeros((3, 4, 3), dtype=np.uint8), {'entrypoint': f'workspaces.{workspace}.methods:{method}', 'params': {}})


def test_reject_method_geometry_change(monkeypatch):
    module = importlib.import_module('workspaces.contrast.methods')
    monkeypatch.setattr(module, 'clahe', lambda image, params: image[:1])
    with pytest.raises(ValueError, match='shape'):
        apply_method(np.zeros((3, 4, 3), dtype=np.uint8), {'entrypoint': 'workspaces.contrast.methods:clahe', 'params': {}})
