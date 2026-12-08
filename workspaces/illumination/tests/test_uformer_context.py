import ast
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops
import pytest

from workspaces.illumination.uformer_context import reference_resize, reference_segments, reconstruct_reference, resize_roundtrip


@pytest.mark.parametrize('shape', [(64, 113), (113, 64), (64, 64), (1, 2)])
def test_resize_control_preserves_native_geometry_and_input(shape):
    image = np.random.default_rng(7).integers(0, 256, (*shape, 3), dtype=np.uint8)
    before = image.copy()
    result = resize_roundtrip(image)
    assert result.shape == image.shape and result.dtype == np.uint8
    np.testing.assert_array_equal(image, before)
    assert min(reference_resize(Image.fromarray(image)).size) == 512


@pytest.mark.parametrize('shape', [(512, 910), (910, 512), (512, 512), (512, 1024), (512, 768)])
def test_reference_stitch_matches_pinned_upstream_class(shape):
    torch = pytest.importorskip('torch')
    transforms = pytest.importorskip('torchvision.transforms')
    upstream = Path(__file__).resolve().parents[3] / 'tmp/uformer-setup/upstream/test_large.py'
    if not upstream.exists():
        pytest.skip('Optional local pinned-upstream oracle is unavailable')
    from ece253.data import sha256
    assert sha256(upstream) == '09925b8a961e053718ed675fc2beb6ffda81337a9a9e1bb9493b5b096147623e'
    tree = ast.parse(upstream.read_text())
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'ImageProcessor')
    namespace = {'torch': torch, 'transforms': transforms}
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<pinned upstream class>', 'exec'), namespace)
    # A tile-position-dependent transform exercises overlap blending, not only identity.
    def transform(tensor):
        ramp = torch.linspace(0, .15, 512).reshape(1, 1, 1, 512)
        restored = (tensor * .7 + ramp).clamp(0, 1)
        return torch.cat([restored, torch.zeros_like(restored)], dim=1)
    image = np.random.default_rng(11).integers(0, 256, (*shape, 3), dtype=np.uint8)
    processor = namespace['ImageProcessor'](transform)
    processor.device = torch.device('cpu')
    expected = processor.process_image(Image.fromarray(image))[:3].permute(1, 2, 0).numpy()
    def callback(tile):
        tensor = transforms.ToTensor()(Image.fromarray(tile)).unsqueeze(0)
        return transform(tensor)[0, :3].permute(1, 2, 0).numpy()
    actual = reference_segments(image, callback)
    np.testing.assert_allclose(actual, expected, atol=2e-7, rtol=0)


def test_reconstruction_matches_absolute_pil_reference_and_preserves_input():
    original = Image.fromarray(np.array([[[20, 50, 100], [200, 50, 5]], [[10, 200, 50], [50, 50, 50]]], dtype=np.uint8))
    low = np.full((512, 512, 3), .3, dtype=np.float32)
    result, restored, residual = reconstruct_reference(original, low)
    expected_restored = Image.fromarray((low * 255).astype(np.uint8))
    expected_residual = ImageChops.difference(original.resize(expected_restored.size), expected_restored)
    expected = ImageChops.difference(original, expected_residual.resize(original.size, resample=Image.Resampling.BICUBIC))
    np.testing.assert_array_equal(result, np.array(expected))
    np.testing.assert_array_equal(restored, np.array(expected_restored))
    np.testing.assert_array_equal(residual, np.array(expected_residual))


def test_reference_policy_rejects_ambiguous_or_unknown_settings():
    from workspaces.illumination.uformer_backend import _settings
    assert _settings({'inference_policy': 'upstream_large'}) == (512, 256)
    for params in [{'inference_policy': 'unknown'}, {'inference_policy': 'upstream_large', 'overlap': 64}, {'inference_policy': 'upstream_large', 'tile_size': 512}]:
        with pytest.raises(ValueError):
            _settings(params)
