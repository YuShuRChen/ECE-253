"""Scale/context policies from pinned Flare7K test_large.py; no model loading.

Reference: ykdai/Flare7K d1fb66ecb3c75fb3f4bfa715c49ef9265892d56f,
test_large.py ImageProcessor and --flare7kpp residual reconstruction.
"""
import numpy as np
from PIL import Image, ImageChops

from ece253.processing import validate_rgb


def reference_resize(image):
    """Match upstream RGB PIL resize: short axis 512, aspect ratio floor."""
    width, height = image.size
    ratio = width / height
    size = (512, int(512 / ratio)) if width < height else (int(512 * ratio), 512)
    return image.resize(size)


def reference_segments(image, predict_tile):
    """Match upstream sequential, endpoint-inclusive overlap blending.

    Input is the resized RGB uint8 image, with a short axis exactly 512.
    The callback returns float32 HWC restored channels in [0,1].
    """
    validate_rgb(image)
    height, width = image.shape[:2]
    if min(height, width) != 512:
        raise ValueError('Reference segments require a short side of exactly 512')
    horizontal = width > 512
    length = width if horizontal else height
    ends = [min(end, length) for end in range(512, length + 256, 256)]
    segments = []
    for end in ends:
        tile = image[:, end - 512:end] if horizontal else image[end - 512:end, :]
        value = np.asarray(predict_tile(tile.copy()))
        if value.shape != (512, 512, 3) or value.dtype != np.float32 or not np.isfinite(value).all() or value.min() < 0 or value.max() > 1:
            raise ValueError('Expected finite float32 512x512 restored RGB in [0,1]')
        segments.append(value.copy())
    overlaps = [0] + [previous - current + 512 for previous, current in zip(ends[:-1], ends[1:])]
    for index in range(1, len(segments)):
        overlap = overlaps[index]
        alpha = np.linspace(0, 1, overlap, dtype=np.float32)
        if horizontal:
            alpha = alpha[None, :, None]
            segments[index][:, :overlap] = alpha * segments[index][:, :overlap] + (1 - alpha) * segments[index - 1][:, -overlap:]
        else:
            alpha = alpha[:, None, None]
            segments[index][:overlap] = alpha * segments[index][:overlap] + (1 - alpha) * segments[index - 1][-overlap:]
    if horizontal:
        parts = [segment[:, :-overlap] for segment, overlap in zip(segments[:-1], overlaps[1:])] + [segments[-1]]
        return np.concatenate(parts, axis=1)
    parts = [segment[:-overlap] for segment, overlap in zip(segments[:-1], overlaps[1:])] + [segments[-1]]
    return np.concatenate(parts, axis=0)


def reconstruct_reference(original, low_resolution_restored):
    """Match upstream floor quantization and both absolute ImageChops differences.

    This is not signed residual subtraction. Preserve that distinction rather
    than silently correcting the authors' reconstruction in a reference arm.
    """
    restored = Image.fromarray((np.clip(low_resolution_restored, 0, 1) * 255).astype(np.uint8))
    residual = ImageChops.difference(original.resize(restored.size), restored)
    result = ImageChops.difference(original, residual.resize(original.size, resample=Image.Resampling.BICUBIC))
    return np.array(result), np.array(restored), np.array(residual)


def restore_reference(image, predict_tile):
    validate_rgb(image)
    original = Image.fromarray(image)
    resized = np.array(reference_resize(original))
    restored = reference_segments(resized, predict_tile)
    return reconstruct_reference(original, restored)[0]


def resize_roundtrip(image):
    """Smoothing diagnostic: same PIL resize path, no learned restoration."""
    validate_rgb(image)
    original = Image.fromarray(image)
    return np.array(reference_resize(original).resize(original.size, resample=Image.Resampling.BICUBIC))
