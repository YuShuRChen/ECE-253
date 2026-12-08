"""Native-raster overlap-add inference, independent of the learned backend."""
import numpy as np
from ece253.processing import validate_rgb


def tile_starts(length, tile_size, overlap):
    if any(isinstance(v, bool) or not isinstance(v, int) for v in (length, tile_size, overlap)):
        raise ValueError('Tile geometry must use integers')
    if length < 1 or tile_size < 1 or not 0 <= overlap < tile_size:
        raise ValueError('Require length/tile_size > 0 and 0 <= overlap < tile_size')
    starts = list(range(0, max(length - tile_size, 0) + 1, tile_size - overlap))
    last = max(length - tile_size, 0)
    if starts[-1] != last:
        starts.append(last)
    return starts


def restore_tiled(image, predict_tile, *, tile_size=512, overlap=64):
    """Run float RGB [0,1] predictions without resizing or changing coordinates.

    Reflected right/bottom padding is used only when an axis is shorter than a
    tile (edge repetition for a one-pixel axis). A positive linear taper and
    normalized overlap-add avoid uncovered pixels, including outer boundaries.
    Quantization happens once after stitching the restored first three channels.
    """
    validate_rgb(image)
    height, width = image.shape[:2]
    ys, xs = tile_starts(height, tile_size, overlap), tile_starts(width, tile_size, overlap)
    accumulator = np.zeros((height, width, 3), np.float32)
    normalization = np.zeros((height, width, 1), np.float32)
    axis = np.ones(tile_size, dtype=np.float32)
    feather = min(overlap, tile_size // 2)
    if feather:
        ramp = (np.arange(feather, dtype=np.float32) + 1) / (feather + 1)
        axis[:feather], axis[-feather:] = ramp, ramp[::-1]
    weights = (axis[:, None] * axis[None, :])[..., None]
    for y in ys:
        for x in xs:
            h, w = min(tile_size, height - y), min(tile_size, width - x)
            tile = image[y:y+h, x:x+w].copy()
            if h < tile_size or w < tile_size:
                tile = np.pad(tile, ((0, tile_size-h), (0, tile_size-w), (0, 0)),
                              mode='edge' if min(h, w) == 1 else 'reflect')
            prediction = np.asarray(predict_tile(tile))
            if prediction.shape != (tile_size, tile_size, 3) or not np.issubdtype(prediction.dtype, np.floating):
                raise ValueError('Tile backend must return tile_size x tile_size x 3 floating RGB')
            if not np.isfinite(prediction).all() or prediction.min() < 0 or prediction.max() > 1:
                raise ValueError('Tile backend must return finite RGB in [0,1]')
            weight = weights[:h, :w]
            accumulator[y:y+h, x:x+w] += prediction[:h, :w] * weight
            normalization[y:y+h, x:x+w] += weight
    if not np.all(normalization > 0):
        raise RuntimeError('Tile stitching left uncovered pixels')
    return np.rint(np.clip(accumulator / normalization, 0, 1) * 255).astype(np.uint8)
