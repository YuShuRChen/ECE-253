"""Yu-Shu Chen's illumination workspace. MSR reference equations: Jobson et al., 1997."""
import cv2
import numpy as np
from ece253.processing import validate_rgb


def msr(image, params):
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


def uformer(image, params):
    raise NotImplementedError('Pretrained Flare7K++ Uformer integration is pending')
