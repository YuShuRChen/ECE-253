"""Chi-Han Chiu's deblurring workspace; test labels never select a PSF."""
import cv2
import numpy as np
from ece253.processing import validate_rgb


def linear_motion_psf(length_px, angle_deg):
    """Unit-sum, odd-support straight-line PSF (0 horizontal, 90 vertical)."""
    if isinstance(length_px, bool) or not isinstance(length_px, (int, np.integer)) or length_px < 1 or length_px % 2 == 0:
        raise ValueError('length_px must be a positive odd integer')
    angle_deg = float(angle_deg)
    if not np.isfinite(angle_deg):
        raise ValueError('angle_deg must be finite')
    kernel = np.zeros((length_px, length_px), dtype=np.float64)
    middle = length_px // 2
    kernel[middle, :] = 1
    rotation = cv2.getRotationMatrix2D((middle, middle), angle_deg % 180, 1.0)
    kernel = cv2.warpAffine(kernel, rotation, (length_px, length_px), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    kernel /= kernel.sum()
    return kernel


def psf_to_otf(kernel, shape):
    """Move the PSF center to FFT origin; preserve odd/even image alignment."""
    height, width = shape
    kh, kw = kernel.shape
    if kh > height or kw > width:
        raise ValueError('PSF is larger than the processing image')
    padded = np.zeros((height, width), dtype=np.float64)
    padded[:kh, :kw] = kernel
    padded = np.roll(padded, (-(kh // 2), -(kw // 2)), axis=(0, 1))
    return np.fft.rfft2(padded)


def wiener(image, params):
    """Fixed-PSF H*/(|H|^2+lambda) restoration, reflect pad, native-size crop."""
    validate_rgb(image)
    strength = float(params.get('regularization', 0.01))
    pad = params.get('pad', 16)
    if not np.isfinite(strength) or strength <= 0:
        raise ValueError('regularization must be positive and finite')
    if isinstance(pad, bool) or not isinstance(pad, (int, np.integer)) or pad < 0:
        raise ValueError('pad must be a nonnegative integer')
    kernel = linear_motion_psf(params.get('length_px', 7), params.get('angle_deg', 0))
    height, width = image.shape[:2]
    shape = (height + 2 * pad, width + 2 * pad)
    transfer = psf_to_otf(kernel, shape)
    inverse = transfer.conj() / (np.abs(transfer)**2 + strength)
    output = np.empty_like(image)
    for channel in range(3):
        source = np.pad(image[:, :, channel].astype(np.float64), pad, mode='reflect') if pad else image[:, :, channel].astype(np.float64)
        restored = np.fft.irfft2(np.fft.rfft2(source) * inverse, s=shape)
        restored = restored[pad:pad + height, pad:pad + width]
        output[:, :, channel] = np.clip(np.rint(restored), 0, 255).astype(np.uint8)
    return output


def richardson_lucy(image, params):
    raise NotImplementedError('Richardson–Lucy deconvolution is pending implementation')
