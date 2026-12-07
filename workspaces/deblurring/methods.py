"""Chi-Han Chiu's deblurring workspace; test labels never select a PSF."""
import os
from pathlib import Path

import cv2
import numpy as np
from ece253.processing import validate_rgb

ROOT = Path(__file__).resolve().parents[2]
ROI_CONF = 0.01        # proposal confidence for region-limited restoration (train-sweep-v2 PLAN.md)
ROI_MAX_BOXES = 20
_PROPOSER = {}


def _check_finish_params(params):
    strength = params.get('strength', 1.0)
    roi = params.get('roi', False)
    if isinstance(strength, bool) or not isinstance(strength, (int, float, np.integer, np.floating)) \
            or not np.isfinite(strength) or not 0 < strength <= 1:
        raise ValueError('strength must be in (0, 1]')
    if not isinstance(roi, bool):
        raise ValueError('roi must be true or false')
    return float(strength), roi


def candidate_boxes(image):
    """Ball proposals from the shared detector on the input frame only (never labels)."""
    if 'model' not in _PROPOSER:
        import yaml
        from ece253.detector import validate_checkpoint
        config = yaml.safe_load((ROOT / 'configs/detector.yaml').read_text())
        checkpoint, _ = validate_checkpoint(ROOT, config)
        os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / 'tmp/ultralytics'))
        os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp/matplotlib'))
        from ultralytics import YOLO
        _PROPOSER['model'], _PROPOSER['config'] = YOLO(str(checkpoint)), config
    model, config = _PROPOSER['model'], _PROPOSER['config']
    bgr = np.ascontiguousarray(image[:, :, ::-1])          # Ultralytics treats arrays as BGR, like cv2.imread
    result = model.predict(bgr, verbose=False, save=False, imgsz=config['imgsz'], conf=ROI_CONF, iou=config['iou'],
                           classes=config['classes'], max_det=ROI_MAX_BOXES, device=config['device'])[0]
    return result.boxes.xyxy.cpu().tolist()


def roi_mask(shape, boxes, length_px):
    """Feathered union of squares around the proposals; None when there is no proposal."""
    height, width = shape
    if not boxes:
        return None
    mask = np.zeros((height, width), dtype=np.float32)
    for x0, y0, x1, y1 in boxes:
        longer = max(x1 - x0, y1 - y0)
        half = max(3 * longer, longer + 8 * length_px) / 2
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        top, bottom = max(0, int(np.floor(cy - half))), min(height, int(np.ceil(cy + half)))
        left, right = max(0, int(np.floor(cx - half))), min(width, int(np.ceil(cx + half)))
        mask[top:bottom, left:right] = 1
    sigma = 8 * width / 3840
    return cv2.GaussianBlur(mask, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)


def _finish(image, restored, strength, roi, length_px):
    """Round restored (float, 0..255 scale) to uint8; blend with the input when strength < 1 or roi is on."""
    if strength == 1 and not roi:                       # exact v1 path
        return np.clip(np.rint(restored), 0, 255).astype(np.uint8)
    weight = strength
    if roi:
        mask = roi_mask(image.shape[:2], candidate_boxes(image), length_px)
        if mask is None:
            return image.copy()                         # identity fallback
        weight = strength * mask[:, :, None]
    source = image.astype(np.float64)
    return np.clip(np.rint(source + weight * (restored.astype(np.float64) - source)), 0, 255).astype(np.uint8)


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
    lam = float(params.get('regularization', 0.01))     # Wiener lambda; 'strength' is the blending parameter
    pad = params.get('pad', 16)
    if not np.isfinite(lam) or lam <= 0:
        raise ValueError('regularization must be positive and finite')
    if isinstance(pad, bool) or not isinstance(pad, (int, np.integer)) or pad < 0:
        raise ValueError('pad must be a nonnegative integer')
    blend, roi = _check_finish_params(params)
    length_px = params.get('length_px', 7)
    kernel = linear_motion_psf(length_px, params.get('angle_deg', 0))
    height, width = image.shape[:2]
    shape = (height + 2 * pad, width + 2 * pad)
    transfer = psf_to_otf(kernel, shape)
    inverse = transfer.conj() / (np.abs(transfer)**2 + lam)
    restored_all = np.empty(image.shape, dtype=np.float64)
    for channel in range(3):
        source = np.pad(image[:, :, channel].astype(np.float64), pad, mode='reflect') if pad else image[:, :, channel].astype(np.float64)
        restored = np.fft.irfft2(np.fft.rfft2(source) * inverse, s=shape)
        restored_all[:, :, channel] = restored[pad:pad + height, pad:pad + width]
    return _finish(image, restored_all, blend, roi, length_px)


def richardson_lucy(image, params):
    """Early-stopped RL on a reflected, periodically convolved padded domain.

    OpenCV filter2D is correlation: flip the PSF for the forward convolution,
    and use the unflipped real PSF for its adjoint. Wrap padding makes these
    exact adjoints on the finite periodic domain. No labels select the PSF.
    """
    validate_rgb(image)
    iterations = params.get('iterations', 20)
    pad = params.get('pad', 16)
    epsilon = float(params.get('epsilon', 1e-6))
    if isinstance(iterations, bool) or not isinstance(iterations, (int, np.integer)) or iterations < 1:
        raise ValueError('iterations must be a positive integer')
    if isinstance(pad, bool) or not isinstance(pad, (int, np.integer)) or pad < 0:
        raise ValueError('pad must be a nonnegative integer')
    if not np.isfinite(epsilon) or not 0 < epsilon < 1:
        raise ValueError('epsilon must be finite and between zero and one')
    blend, roi = _check_finish_params(params)
    length_px = params.get('length_px', 7)
    kernel = linear_motion_psf(length_px, params.get('angle_deg', 0)).astype(np.float32)
    radius = kernel.shape[0] // 2

    def periodic_filter(array, weights):
        if radius == 0:
            return array.copy()
        wrapped = cv2.copyMakeBorder(array, radius, radius, radius, radius, cv2.BORDER_WRAP)
        filtered = cv2.filter2D(wrapped, -1, weights, borderType=cv2.BORDER_CONSTANT)
        return filtered[radius:-radius, radius:-radius]

    height, width = image.shape[:2]
    observed = image.astype(np.float32) / np.float32(255)
    if pad:
        observed = np.pad(observed, ((pad, pad), (pad, pad), (0, 0)), mode='reflect')
    estimate = np.maximum(observed, epsilon)
    forward_kernel = kernel[::-1, ::-1]
    for _ in range(iterations):
        prediction = periodic_filter(estimate, forward_kernel)
        ratio = observed / np.maximum(prediction, epsilon)
        estimate *= periodic_filter(ratio, kernel)
    cropped = estimate[pad:pad + height, pad:pad + width]
    return _finish(image, cropped * 255, blend, roi, length_px)
