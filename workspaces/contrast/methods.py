"""Yuan Lin Huang's contrast workspace; preserve geometry and RGB order."""
import cv2
import numpy as np
from ece253.processing import validate_rgb


def clahe(image, params):
    """CLAHE on OpenCV uint8 Lab L only; retain the encoded a/b channels."""
    validate_rgb(image)
    clip = float(params.get('clip_limit', 2.0))
    grid = params.get('tile_grid', [8, 8])
    if not np.isfinite(clip) or clip <= 0:
        raise ValueError('clip_limit must be positive and finite')
    if len(grid) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, np.integer)) or v <= 0 for v in grid):
        raise ValueError('tile_grid must contain two positive integers')
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
    lab[:, :, 0] = cv2.createCLAHE(clipLimit=clip, tileGridSize=tuple(grid)).apply(lab[:, :, 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)


def decorrelation(image, params):
    raise NotImplementedError('Color decorrelation stretching is pending implementation')
