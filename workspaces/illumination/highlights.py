"""Input-only lamp-core protection shared by the two illumination adaptations."""
from dataclasses import asdict, dataclass, fields
from numbers import Real
import math

import cv2
import numpy as np
from ece253.processing import validate_rgb


@dataclass(frozen=True)
class HighlightOptions:
    # Initial diagnostic settings, not selected by validation accuracy.
    threshold: float = 0.95
    min_area_fraction: float = 0.00005
    feather_fraction: float = 0.005
    strength: float = 0.5

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
                raise ValueError(f'{field.name} must be a finite number')
            if not 0 <= value <= (0.1 if field.name == 'feather_fraction' else 1):
                raise ValueError(f'{field.name} is outside its allowed range')


def parse_options(value):
    if isinstance(value, HighlightOptions):
        return value
    if not isinstance(value, dict):
        raise ValueError('highlight_blend must be a parameter mapping')
    unknown = set(value) - {field.name for field in fields(HighlightOptions)}
    if unknown:
        raise ValueError(f'Unknown highlight parameters: {sorted(unknown)}')
    return HighlightOptions(**value)


def options_record(value):
    return {key: float(number) for key, number in asdict(parse_options(value)).items()}


def protection_mask(image, options):
    """Return float32 HxW protection: 1 in retained cores, 0 far outside.

    Brightness is BT.709-weighted encoded RGB, not a radiometric luminance
    estimate. Eight-connected bright components are gated by native-image area.
    A smoothstep of Euclidean distance feathers outwards while preserving the
    entire core at exactly one. No labels, boxes, or detector outputs are used.
    """
    validate_rgb(image)
    settings = parse_options(options)
    brightness = image.astype(np.float32) @ np.array([.2126, .7152, .0722], dtype=np.float32) / 255
    bright = (brightness >= settings.threshold).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(bright, connectivity=8)
    minimum = max(1, math.ceil(settings.min_area_fraction * image.shape[0] * image.shape[1]))
    keep = np.zeros(count, dtype=bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= minimum
    core = keep[labels]
    if not core.any():
        return np.zeros(image.shape[:2], dtype=np.float32)
    radius = settings.feather_fraction * max(image.shape[:2])
    if radius == 0 or core.all():
        return core.astype(np.float32)
    distance = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    t = np.clip(distance / radius, 0, 1)
    return (1 - t * t * (3 - 2 * t)).astype(np.float32)


def blend_with_mask(original, restored, mask, *, strength):
    validate_rgb(original); validate_rgb(restored)
    if original.shape != restored.shape:
        raise ValueError('Restored image must have the original shape')
    # Reuse the same numeric-domain validation for direct diagnostic callers.
    HighlightOptions(strength=strength)
    mask = np.asarray(mask)
    if mask.shape != original.shape[:2] or not np.issubdtype(mask.dtype, np.floating):
        raise ValueError('Protection mask must be floating HxW')
    if not np.isfinite(mask).all() or mask.min() < 0 or mask.max() > 1:
        raise ValueError('Protection mask must be finite in [0,1]')
    weight = (float(strength) * (1 - mask))[..., None]
    result = original.astype(np.float32) * (1 - weight) + restored.astype(np.float32) * weight
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


def protected_blend(original, restored, options):
    settings = parse_options(options)
    return blend_with_mask(original, restored, protection_mask(original, settings), strength=settings.strength)
