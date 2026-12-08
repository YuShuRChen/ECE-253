"""Immutable RGB input and same-geometry output contract for every method."""
from importlib import import_module
import numpy as np


def validate_rgb(image):
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3 or min(image.shape[:2]) == 0:
        raise ValueError('Expected nonempty H x W x 3 RGB uint8 image')


def apply_method(image, config):
    validate_rgb(image)
    entry = config['entrypoint']
    if entry == 'identity':
        return image.copy()
    module, separator, name = entry.partition(':')
    if not separator or module not in {'workspaces.illumination.methods', 'workspaces.deblurring.methods', 'workspaces.contrast.methods'}:
        raise ValueError('Method entrypoint must belong to one of the three workspaces')
    output = getattr(import_module(module), name)(image.copy(), dict(config.get('params', {})))
    validate_rgb(output)
    if output.shape != image.shape:
        raise ValueError('Method output shape must equal input shape; geometric transforms are not part of this interface')
    return output


def describe_method_runtime(config):
    """Collect optional backend/weight metadata without requiring it of every method."""
    if config['entrypoint'] == 'identity':
        return {}
    module, _, function = config['entrypoint'].partition(':')
    hook = getattr(import_module(module), 'describe_runtime', None)
    if hook is None:
        return {}
    # Describe the callable actually executed, even if a display label is stale.
    result = hook(function, dict(config.get('params', {})))
    if not isinstance(result, dict):
        raise ValueError('Method runtime metadata must be a mapping')
    return result
