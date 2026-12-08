"""Yu-Shu Chen's illumination workspace. MSR reference equations: Jobson et al., 1997."""
import cv2
import numpy as np
from ece253.processing import validate_rgb


def _msr_baseline(image, params):
    """Equal-weight RGB MSR with one documented common percentile output mapping.

    Sigmas are native-frame pixels. This is not MSRCR. Reflected Gaussian
    boundaries and a shared-channel output range are part of this baseline.
    """
    validate_rgb(image)
    sigmas = np.asarray(params.get('sigmas', [5, 15, 45]), dtype=float)
    epsilon = float(params.get('epsilon', 1.0))
    percentiles = np.asarray(params.get('percentiles', [1, 99]), dtype=float)
    if sigmas.ndim != 1 or sigmas.size == 0 or not np.isfinite(sigmas).all() or np.any(sigmas <= 0):
        raise ValueError('sigmas must be a nonempty sequence of positive finite values')
    if not np.isfinite(epsilon) or epsilon <= 0:
        raise ValueError('epsilon must be positive and finite')
    if percentiles.shape != (2,) or not np.isfinite(percentiles).all() or not 0 <= percentiles[0] < percentiles[1] <= 100:
        raise ValueError('percentiles must be increasing values between 0 and 100')
    source = image.astype(np.float32)
    log_source = np.log(source + epsilon)
    response = np.zeros_like(source)
    for sigma in sigmas:
        surround = cv2.GaussianBlur(source, (0, 0), sigmaX=float(sigma), sigmaY=float(sigma), borderType=cv2.BORDER_REFLECT_101)
        response += (log_source - np.log(surround + epsilon)) / sigmas.size
    low, high = np.percentile(response, percentiles)
    if high - low < 1e-6:
        return image.copy()
    return np.clip(np.rint((response - low) * (255.0 / (high - low))), 0, 255).astype(np.uint8)


def _highlight_options(params):
    if 'highlight_blend' not in params:
        return None
    from .highlights import parse_options
    return parse_options(params['highlight_blend'])


def _finish(image, restored, options):
    if options is None:
        return restored
    from .highlights import protected_blend
    return protected_blend(image, restored, options)


def msr(image, params):
    """Existing MSR, optionally followed by the explicitly configured adaptation."""
    validate_rgb(image)
    options = _highlight_options(params)
    return _finish(image, _msr_baseline(image, params), options)


def uformer(image, params):
    """Released Flare7K++ weights; default native tiles or explicit scale audit."""
    validate_rgb(image)
    options = _highlight_options(params)
    from .uformer_backend import restore
    return _finish(image, restore(image, params), options)


def resize_roundtrip(image, params):
    """Explicit scale-audit control, with no model or adaptation."""
    if params:
        raise ValueError('The resize-only reference control takes no parameters')
    from .uformer_context import resize_roundtrip as resize
    return resize(image)


def describe_runtime(method, params):
    """Optional shared-runner hook; MSR never loads the learned-model stack."""
    options = _highlight_options(params)
    if method == 'uformer':
        from .uformer_backend import runtime_metadata
        result = runtime_metadata(params)
    elif method == 'msr':
        result = {'baseline': 'Equal-weight RGB MSR; common percentile output mapping'}
    elif method == 'resize_roundtrip':
        if params:
            raise ValueError('The resize-only reference control takes no parameters')
        result = {'baseline': 'PIL short-side 512 resize followed by bicubic native-size reconstruction', 'learned_inference': False}
    else:
        raise ValueError(f'Unknown illumination method: {method}')
    if options is not None:
        from .highlights import options_record
        result = {**result, 'highlight_blend': options_record(options),
                  'mask_policy': 'Input-only encoded-RGB brightness; 8-connected area gate; outward smoothstep distance feather',
                  'blend_policy': 'w=strength*(1-protection); output=(1-w)*input+w*baseline'}
    return result
