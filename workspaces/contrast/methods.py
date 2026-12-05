"""Yuan Lin Huang's contrast workspace; preserve geometry and RGB order."""
import cv2
import numpy as np
from ece253.processing import validate_rgb

LAB_CHANNELS = {'L': 0, 'a': 1, 'b': 2}


def _fraction(params, key, default):
    value = float(params.get(key, default))
    if not np.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f'{key} must be in [0, 1]')
    return value


def clahe(image, params):
    """CLAHE on OpenCV uint8 Lab channels (default: L only).

    Optional adaptations (defaults reproduce the standard method exactly):
    - ``strength`` in [0, 1]: blend each processed Lab channel with its original
      value, ``(1 - s) * original + s * equalized``.
    - ``channels``: subset of ``['L', 'a', 'b']``. ``b`` (blue-yellow) targets
      yellow balls on similar-coloured backgrounds; chroma channels change hue.
    """
    validate_rgb(image)
    clip = float(params.get('clip_limit', 2.0))
    grid = params.get('tile_grid', [8, 8])
    strength = _fraction(params, 'strength', 1.0)
    channels = params.get('channels', ['L'])
    if not np.isfinite(clip) or clip <= 0:
        raise ValueError('clip_limit must be positive and finite')
    if len(grid) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, np.integer)) or v <= 0 for v in grid):
        raise ValueError('tile_grid must contain two positive integers')
    if not isinstance(channels, (list, tuple)) or not channels or len(set(channels)) != len(channels) \
            or any(c not in LAB_CHANNELS for c in channels):
        raise ValueError("channels must be a nonempty subset of ['L', 'a', 'b']")
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
    operator = cv2.createCLAHE(clipLimit=clip, tileGridSize=tuple(grid))
    for name in channels:
        index = LAB_CHANNELS[name]
        equalized = operator.apply(lab[:, :, index])
        if strength < 1.0:
            mixed = (1.0 - strength) * lab[:, :, index].astype(np.float32) + strength * equalized
            equalized = np.clip(np.rint(mixed), 0, 255).astype(np.uint8)
        lab[:, :, index] = equalized
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)


def decorrelation(image, params):
    """Regularized RGB decorrelation stretch (Gillespie et al., 1986).

    With RGB covariance ``Sigma = U diag(lam) U^T`` estimated over the whole input
    frame (never labels or boxes), each pixel z maps to
    ``z' = mu + U diag(g) U^T (z - mu)`` with ``g_i = target / sqrt(lam_i + delta)``,
    i.e. the proposal's ``alpha U (Lambda + delta I)^(-1/2) U^T`` with ``alpha = target``.

    Parameters (all optional):
    - ``target_sigma``: output standard deviation per principal axis in uint8 units;
      ``null`` uses the mean RGB channel standard deviation (MATLAB decorrstretch).
    - ``regularization``: ``delta`` as a fraction of the largest eigenvalue (>= 0).
    - ``max_gain``: cap on every ``g_i`` (``null`` = uncapped).
    - ``min_gain``: floor on every ``g_i``; 1.0 never compresses an axis, so the
      dominant (brightness-like) axis keeps its contrast (``null`` = no floor).
    - ``exclude_clipped`` (global only): estimate statistics without near-black or
      near-saturated pixels (lamps, sky), so they do not set the colour axes.
    - ``smooth_sigma``: Gaussian-smooth the change (output - input) in pixels, so
      amplified pixel noise in weak colour axes is not added.
    - ``strength`` in [0, 1]: blend with the input.
    - ``sample_step``: covariance uses every n-th pixel in each direction.
    - ``space``: ``rgb`` (standard) or ``lab_ab``, which stretches only the OpenCV
      Lab a*/b* chroma plane (2 x 2 covariance) and keeps lightness L unchanged.
    - ``tile_grid``: ``null`` (global statistics) or ``[rows, cols]``: fit one stretch per
      tile and interpolate means/matrices bilinearly between tile centres, like CLAHE.
      A tile without colour variance keeps an identity mapping.
    - ``preserve_luma`` (rgb space): after stretching, shift each pixel equally in
      R, G and B so its Rec. 601 luma equals the input's; only chroma changes.
    Output is clipped to [0, 255] and rounded. A near-uniform input (total variance
    below 1e-6) has no colour axes to stretch and is returned unchanged.
    """
    validate_rgb(image)
    target = params.get('target_sigma')
    reg = float(params.get('regularization', 1e-3))
    max_gain = params.get('max_gain')
    strength = _fraction(params, 'strength', 1.0)
    step = params.get('sample_step', 4)
    if target is not None:
        target = float(target)
        if not np.isfinite(target) or target <= 0:
            raise ValueError('target_sigma must be positive and finite or null')
    if not np.isfinite(reg) or reg < 0:
        raise ValueError('regularization must be nonnegative and finite')
    if max_gain is not None:
        max_gain = float(max_gain)
        if not np.isfinite(max_gain) or max_gain <= 0:
            raise ValueError('max_gain must be positive and finite or null')
    if isinstance(step, bool) or not isinstance(step, (int, np.integer)) or step <= 0:
        raise ValueError('sample_step must be a positive integer')
    min_gain = params.get('min_gain')
    if min_gain is not None:
        min_gain = float(min_gain)
        if not np.isfinite(min_gain) or min_gain <= 0 or (max_gain is not None and min_gain > max_gain):
            raise ValueError('min_gain must be positive, finite, at most max_gain, or null')

    space = params.get('space', 'rgb')
    if space not in ('rgb', 'lab_ab'):
        raise ValueError("space must be 'rgb' or 'lab_ab'")
    preserve_luma = params.get('preserve_luma', False)
    if not isinstance(preserve_luma, bool):
        raise ValueError('preserve_luma must be true or false')
    if space == 'rgb':
        work, channels = image, slice(0, 3)
    else:
        work, channels = cv2.cvtColor(image, cv2.COLOR_RGB2LAB), slice(1, 3)
    k = channels.stop - channels.start
    grid = params.get('tile_grid')
    if grid is not None and (len(grid) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, np.integer))
                                                   or v <= 0 for v in grid)):
        raise ValueError('tile_grid must be null or two positive integers')
    exclude_clipped = params.get('exclude_clipped', False)
    smooth_sigma = float(params.get('smooth_sigma', 0.0))
    if not isinstance(exclude_clipped, bool):
        raise ValueError('exclude_clipped must be true or false')
    if not np.isfinite(smooth_sigma) or smooth_sigma < 0:
        raise ValueError('smooth_sigma must be nonnegative and finite')
    plane = work[:, :, channels].astype(np.float32)
    if grid is None:
        sample = work[::step, ::step, channels].reshape(-1, k)
        if exclude_clipped:
            rgb_sample = image[::step, ::step].reshape(-1, 3)
            usable = (rgb_sample.min(axis=1) > 5) & (rgb_sample.max(axis=1) < 250)
            sample = sample[usable] if usable.sum() > 1 else sample
        fitted = _fit_stretch(sample, target, reg, max_gain, min_gain)
        if fitted is None:
            return image.copy()
        mean, transform = fitted
        stretched = (plane - mean) @ transform.T.astype(np.float32) + mean
    else:
        stretched = _tiled_stretch(plane, tuple(grid), step, target, reg, max_gain, min_gain)
    if smooth_sigma > 0:
        stretched = plane + cv2.GaussianBlur(stretched - plane, (0, 0), smooth_sigma)
    if strength < 1.0:
        stretched = (1.0 - strength) * plane + strength * stretched
    if preserve_luma and space == 'rgb':
        luma = np.array([0.299, 0.587, 0.114], dtype=np.float32)
        stretched = stretched + ((plane - stretched) @ luma)[..., None]
    result = work.copy()
    result[:, :, channels] = np.clip(np.rint(stretched), 0, 255).astype(np.uint8)
    return result if space == 'rgb' else cv2.cvtColor(result, cv2.COLOR_LAB2RGB)


def _fit_stretch(sample, target, reg, max_gain, min_gain=None):
    """Mean and stretch matrix for one region, or None when it has no colour variance."""
    sample = np.asarray(sample, dtype=np.float64)
    k = sample.shape[1]
    mean = sample.mean(axis=0)
    covariance = np.cov(sample, rowvar=False, bias=True).reshape(k, k) if len(sample) > 1 else np.zeros((k, k))
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    eigenvalues = np.clip(eigenvalues, 0.0, None)
    if eigenvalues.sum() < 1e-6:
        return None
    if target is None:
        target = float(np.sqrt(np.clip(np.diag(covariance), 0.0, None)).mean())
    floor = np.maximum(eigenvalues + reg * eigenvalues.max(), 1e-12)
    gains = target / np.sqrt(floor)
    if max_gain is not None:
        gains = np.minimum(gains, max_gain)
    if min_gain is not None:
        gains = np.maximum(gains, min_gain)
    return mean.astype(np.float32), (eigenvectors * gains) @ eigenvectors.T


def _tiled_stretch(plane, grid, step, target, reg, max_gain, min_gain=None):
    """Fit one stretch per tile, interpolate means and matrices bilinearly between tile centres."""
    height, width, k = plane.shape
    rows, cols = min(grid[0], height), min(grid[1], width)
    ys, xs = np.linspace(0, height, rows + 1).astype(int), np.linspace(0, width, cols + 1).astype(int)
    params = np.zeros((rows, cols, k + k * k), dtype=np.float32)
    for r in range(rows):
        for c in range(cols):
            tile = plane[ys[r]:ys[r + 1]:step, xs[c]:xs[c + 1]:step].reshape(-1, k)
            fitted = _fit_stretch(tile, target, reg, max_gain, min_gain)
            mean, transform = fitted if fitted is not None else (tile.mean(axis=0), np.eye(k))
            params[r, c, :k], params[r, c, k:] = mean, np.asarray(transform, dtype=np.float32).ravel()
    out = np.empty_like(plane)
    chunk = max(1, 4_000_000 // (width * (k + k * k)))
    for y0 in range(0, height, chunk):
        y1 = min(height, y0 + chunk)
        # Sample the tile-parameter grid at pixel-centre coordinates (tile centres at (i + 0.5) / n).
        gy = np.clip((np.arange(y0, y1) + 0.5) / height * rows - 0.5, 0, rows - 1)
        gx = np.clip((np.arange(width) + 0.5) / width * cols - 0.5, 0, cols - 1)
        y_lo, x_lo = np.floor(gy).astype(int), np.floor(gx).astype(int)
        y_hi, x_hi = np.minimum(y_lo + 1, rows - 1), np.minimum(x_lo + 1, cols - 1)
        wy, wx = (gy - y_lo)[:, None, None], (gx - x_lo)[None, :, None]
        local = ((1 - wy) * ((1 - wx) * params[y_lo][:, x_lo] + wx * params[y_lo][:, x_hi])
                 + wy * ((1 - wx) * params[y_hi][:, x_lo] + wx * params[y_hi][:, x_hi]))
        mean, matrix = local[..., :k], local[..., k:].reshape(y1 - y0, width, k, k)
        out[y0:y1] = np.einsum('hwij,hwj->hwi', matrix, plane[y0:y1] - mean) + mean
    return out


def clahe_decorrelation(image, params):
    """Experimental combination: run ``clahe`` and ``decorrelation`` in sequence.

    ``params`` holds ``clahe`` and ``decorrelation`` parameter mappings and ``order``
    (``clahe_first``, default, or ``decorrelation_first``). The two standalone methods
    are called unchanged.
    """
    validate_rgb(image)
    order = params.get('order', 'clahe_first')
    steps = {'clahe_first': (clahe, decorrelation), 'decorrelation_first': (decorrelation, clahe)}
    if order not in steps:
        raise ValueError("order must be 'clahe_first' or 'decorrelation_first'")
    first, second = steps[order]
    names = {clahe: 'clahe', decorrelation: 'decorrelation'}
    intermediate = first(image, dict(params.get(names[first], {})))
    return second(intermediate, dict(params.get(names[second], {})))
