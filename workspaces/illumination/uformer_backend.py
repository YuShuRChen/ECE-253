"""Lazy, checksum-pinned Flare7K++ inference with native-resolution tiling."""
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path

import numpy as np
from ece253.data import sha256
from ece253.processing import validate_rgb
from .checkpoints import DEFAULT_MANIFEST, read_manifest, verify_checkpoint
from .tiling import restore_tiled, tile_starts


def _torch():
    try:
        import torch
        import timm  # Ensure the pinned architecture dependencies are available.
        import einops
    except ImportError as error:
        raise RuntimeError('Uformer needs the optional illumination dependencies: uv sync --extra illumination') from error
    return torch


def resolve_device(requested='auto'):
    torch = _torch()
    if requested == 'auto':
        return 'cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'
    if requested not in ('cpu', 'mps', 'cuda'):
        raise ValueError('device must be auto, cpu, mps, or cuda')
    if requested == 'mps' and not torch.backends.mps.is_available():
        raise RuntimeError('MPS was requested but is unavailable; explicitly select cpu')
    if requested == 'cuda' and not torch.cuda.is_available():
        raise RuntimeError('CUDA was requested but is unavailable; explicitly select cpu')
    return requested


def _settings(params):
    unknown = set(params) - {'checkpoint_manifest', 'device', 'tile_size', 'overlap', 'highlight_blend', 'inference_policy'}
    if unknown:
        raise ValueError(f'Unknown Uformer parameters: {sorted(unknown)}')
    policy = params.get('inference_policy', 'native_tiles')
    if policy not in ('native_tiles', 'upstream_large'):
        raise ValueError('inference_policy must be native_tiles or upstream_large')
    if policy == 'upstream_large':
        if 'tile_size' in params or 'overlap' in params:
            raise ValueError('upstream_large fixes reference scale/segments; omit native tile parameters')
        return 512, 256
    tile = params.get('tile_size', 512)
    overlap = params.get('overlap', 64)
    if tile != 512 or isinstance(tile, bool):
        raise ValueError('The released Uformer requires native 512-pixel tiles')
    tile_starts(1, tile, overlap)
    return tile, overlap


@lru_cache(maxsize=1)
def _load_model(checkpoint, weight_sha256, manifest_sha256, manifest_path, device):
    torch = _torch()
    _, record = read_manifest(manifest_path)
    architecture = Path(__file__).parent / 'vendor/flare7k/uformer_arch.py'
    if sha256(architecture) != record['upstream']['vendored_architecture_sha256']:
        raise ValueError('Vendored Uformer architecture differs from its pinned manifest')
    from .vendor.flare7k.uformer_arch import Uformer
    loaded = torch.load(checkpoint, map_location='cpu', weights_only=True)
    if not isinstance(loaded, dict):
        raise ValueError('Expected a tensor state dictionary in the released checkpoint')
    key = 'params_ema' if 'params_ema' in loaded else 'params' if 'params' in loaded else None
    state = loaded[key] if key else loaded
    if not isinstance(state, dict) or not state or not all(isinstance(k, str) and torch.is_tensor(v) for k, v in state.items()):
        raise ValueError('Checkpoint does not contain an unambiguous tensor state dictionary')
    model = Uformer(**record['architecture'])
    model.load_state_dict(state, strict=True)
    model.float().eval().requires_grad_(False).to(device)
    details = {
        'checkpoint': record['path'], 'checkpoint_sha256': weight_sha256,
        'checkpoint_bytes': record['bytes'], 'checkpoint_manifest_sha256': manifest_sha256,
        'state_dict_key': key or 'root', 'upstream': record['upstream'],
        'architecture': record['architecture'], 'device': device, 'dtype': 'float32',
        'packages': {name: version(name) for name in ('torch', 'torchvision', 'timm', 'einops')},
        'output_policy': record['output_policy'],
        'gradients_enabled': False, 'model_training': False,
    }
    return model, details


def _verified_model(params):
    tile, overlap = _settings(params)
    manifest = params.get('checkpoint_manifest', DEFAULT_MANIFEST)
    checkpoint, record, manifest_sha = verify_checkpoint(manifest)
    manifest_path, _ = read_manifest(manifest)
    device = resolve_device(params.get('device', 'auto'))
    model, details = _load_model(str(checkpoint.resolve()), record['sha256'], manifest_sha, str(manifest_path.resolve()), device)
    return model, details, tile, overlap


def _tile_predictor(model, details):
    torch = _torch()
    device = details['device']

    def predict(array):
        tensor = torch.from_numpy(np.ascontiguousarray(array)).permute(2, 0, 1).unsqueeze(0)
        tensor = tensor.to(device=device, dtype=torch.float32) / 255.0
        with torch.inference_mode():
            output = model(tensor)
        if output.shape != (1, 6, 512, 512) or not bool(torch.isfinite(output).all()):
            raise ValueError('Released Uformer returned an invalid six-channel prediction')
        # Matches the authors' --flare7kpp six-channel interpretation. Gamma is
        # used upstream to reconstruct the optional combined/flare diagnostic,
        # not applied to the restored first three channels.
        return output[0, :3].clamp(0, 1).permute(1, 2, 0).contiguous().cpu().numpy()

    return predict


def restore(image, params):
    validate_rgb(image)
    model, details, tile, overlap = _verified_model(params)
    predict = _tile_predictor(model, details)
    if params.get('inference_policy', 'native_tiles') == 'upstream_large':
        from .uformer_context import restore_reference
        return restore_reference(image, predict)
    return restore_tiled(image, predict, tile_size=tile, overlap=overlap)


def runtime_metadata(params):
    _, details, tile, overlap = _verified_model(params)
    if params.get('inference_policy', 'native_tiles') == 'upstream_large':
        return {**details, 'inference_policy': 'upstream_large', 'tile_size': 512,
                'reference_stride': 256, 'reference_short_side': 512,
                'geometry_policy': 'Aspect-preserving short-side resize to 512; sequential overlapping segments; absolute residual transferred back to native raster',
                'reference_departure': 'Same first-three-channel policy and PIL reconstruction; float32 NumPy segment blending instead of Torch blending, device MPS/CPU supported',
                'quantization': 'Floor restored low-resolution RGB to uint8 before absolute residual; PIL bicubic residual resize; absolute native-image difference'}
    return {**details, 'tile_size': tile, 'overlap': overlap,
            'geometry_policy': 'Native pixel grid; reflected short-axis padding; normalized overlap-add; crop to original shape',
            'reference_departure': 'Authors test_large.py resizes the short side to 512; this adapter does not resize',
            'quantization': 'Clip [0,1], round once after tile assembly, RGB uint8'}


def clear_model_cache():
    _load_model.cache_clear()
