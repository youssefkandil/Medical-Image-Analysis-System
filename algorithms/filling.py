"""
Flood Fill (Person 7).

Fills the connected region around a seed point, using an iterative
breadth-first search (collections.deque, no recursion, so large images
cannot overflow the call stack).

Conventions
-----------
* Pixels are stored as pixels[y, x] (RGB, uint8), exactly like
  PixelBuffer / Canvas.buffer.pixels. Seed points are given as (x, y).
* 4-connected: up, down, left, right.
  8-connected: the same four plus the four diagonals.
* Colour distance is the Euclidean distance in RGB space:

      d = sqrt((R1-R2)^2 + (G1-G2)^2 + (B1-B2)^2)

  A pixel belongs to the region when d(pixel, seed_color) <= tolerance.
  The distance is always measured against the ORIGINAL SEED colour (never
  against a neighbour), so the region cannot "drift" across a smooth
  gradient. tolerance = 0 means exact RGB match; the largest possible
  distance is about 441.67 (black to white), so any tolerance >= 442
  selects every pixel that is connected to the seed.
* The region is computed on the image as it was BEFORE filling, so the
  result never depends on the fill colour.

Error handling
--------------
* Programming errors raise: TypeError / ValueError for an invalid canvas
  or image, seed coordinates that are not integers, an invalid fill
  colour, a negative / non-finite tolerance, or an unknown connectivity.
* A seed that is simply outside the image (for example a mouse click
  beyond the edge) does NOT raise. A FillResult with success=False,
  count=0 and an all-False mask is returned, and nothing is modified.
"""

from collections import deque
from dataclasses import dataclass
from numbers import Integral, Real

import numpy as np


# Supported connectivity modes
CONNECTIVITY_4 = 4
CONNECTIVITY_8 = 8

# (dx, dy) offsets
_NEIGHBORS_4 = ((0, -1), (0, 1), (-1, 0), (1, 0))
_NEIGHBORS_8 = _NEIGHBORS_4 + ((-1, -1), (1, -1), (-1, 1), (1, 1))


# ==========================================================
# Result object
# ==========================================================

@dataclass
class FillResult:
    """
    Result of a flood fill / region search.

    success        False only when the seed was outside the image.
    mask           Boolean array, shape (height, width): True for every pixel
                   of the connected region (the seed included). Same size as
                   the image, indexed mask[y, x].
    count          Number of pixels in the region (== mask.sum()).
                   This is the region AREA IN PIXELS (for Person 8).
    seed           (x, y) seed point, or None if it was not valid.
    seed_color     Original RGB colour of the seed pixel as a (r, g, b) tuple.
    fill_color     RGB colour used for filling (None for findFloodRegion).
    tolerance      Tolerance that was used.
    connectivity   4 or 8.
    changed        True if at least one canvas pixel actually changed colour.
    bounding_box   (x_min, y_min, x_max, y_max), inclusive, or None if empty.
    reason         Short text explaining a failure ("" on success).
    """

    success: bool
    mask: np.ndarray
    count: int
    seed: tuple = None
    seed_color: tuple = None
    fill_color: tuple = None
    tolerance: float = 0
    connectivity: int = CONNECTIVITY_4
    changed: bool = False
    bounding_box: tuple = None
    reason: str = ""

    @property
    def area(self):
        """Region area in pixels (same as count)."""
        return self.count

    @property
    def touches_border(self):
        """True if the region touches any edge of the image."""
        if self.bounding_box is None:
            return False
        x0, y0, x1, y1 = self.bounding_box
        height, width = self.mask.shape
        return x0 == 0 or y0 == 0 or x1 == width - 1 or y1 == height - 1


# ==========================================================
# Validation helpers
# ==========================================================

def _checkInteger(name, value):
    """Return value as a Python int; reject bool, floats, strings, None."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(
            value, (Integral, np.integer)):
        raise TypeError(f"{name} must be an integer, got {value!r}")
    return int(value)


def _checkColor(color):
    """Return color as a validated (r, g, b) tuple of ints in 0..255."""
    if isinstance(color, (str, bytes)):
        raise TypeError("fill color must be an (r, g, b) sequence")

    try:
        channels = tuple(color)
    except TypeError:
        raise TypeError("fill color must be an (r, g, b) sequence") from None

    if len(channels) != 3:
        raise ValueError("fill color must have exactly 3 channels (r, g, b)")

    result = []
    for channel in channels:
        value = _checkInteger("fill color channel", channel)
        if not 0 <= value <= 255:
            raise ValueError("fill color channels must be in 0..255")
        result.append(value)

    return tuple(result)


def _checkTolerance(tolerance):
    """Return tolerance as a non-negative finite float."""
    if isinstance(tolerance, (bool, np.bool_)) or not isinstance(
            tolerance, (Real, np.number)):
        raise TypeError(f"tolerance must be a number, got {tolerance!r}")

    value = float(tolerance)

    if not np.isfinite(value):
        raise ValueError("tolerance must be finite")
    if value < 0:
        raise ValueError("tolerance must not be negative")

    return value


def _checkConnectivity(connectivity):
    if isinstance(connectivity, (bool, np.bool_)) or connectivity not in (
            CONNECTIVITY_4, CONNECTIVITY_8):
        raise ValueError("connectivity must be 4 or 8")
    return int(connectivity)


def _checkImage(image):
    """Validate an RGB uint8 image array of shape (H, W, 3)."""
    if image is None:
        raise ValueError("image is empty (None)")

    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")

    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("image must have shape (height, width, 3)")

    if image.shape[0] == 0 or image.shape[1] == 0:
        raise ValueError("image is empty (zero width or height)")

    if image.dtype != np.uint8:
        raise ValueError("image must use uint8 RGB values")

    return image


def _canvasPixels(canvas):
    """Return the validated pixel array of a Canvas (canvas.buffer.pixels)."""
    buffer = getattr(canvas, "buffer", None)
    pixels = getattr(buffer, "pixels", None)

    if pixels is None:
        raise TypeError("canvas must provide canvas.buffer.pixels")

    return _checkImage(pixels)


# ==========================================================
# Colour distance
# ==========================================================

def colorDistance(color1, color2):
    """Euclidean RGB distance between two (r, g, b) colours."""
    dr = int(color1[0]) - int(color2[0])
    dg = int(color1[1]) - int(color2[1])
    db = int(color1[2]) - int(color2[2])
    return float(np.sqrt(dr * dr + dg * dg + db * db))


# ==========================================================
# Region search (does not modify anything)
# ==========================================================

def findFloodRegion(image, seed_x, seed_y, tolerance=0,
                    connectivity=CONNECTIVITY_4):
    """
    Find the connected region around a seed WITHOUT modifying the image.

    image         NumPy array (height, width, 3), uint8 RGB,
                  e.g. canvas.buffer.pixels.
    seed_x/_y     Integer pixel coordinates of the seed.
    tolerance     Maximum RGB distance from the seed colour (>= 0).
    connectivity  4 (default) or 8.

    Returns a FillResult (fill_color is None, changed is False). See the
    module docstring for how invalid input is handled.
    """
    image = _checkImage(image)
    seed_x = _checkInteger("seed_x", seed_x)
    seed_y = _checkInteger("seed_y", seed_y)
    tolerance = _checkTolerance(tolerance)
    connectivity = _checkConnectivity(connectivity)

    height, width = image.shape[:2]

    # Seed outside the image: documented failure result, no exception
    if not (0 <= seed_x < width and 0 <= seed_y < height):
        return FillResult(
            success=False,
            mask=np.zeros((height, width), dtype=bool),
            count=0,
            seed=None,
            tolerance=tolerance,
            connectivity=connectivity,
            reason=(f"seed ({seed_x}, {seed_y}) is outside the "
                    f"{width}x{height} image"),
        )

    seed_color = tuple(int(c) for c in image[seed_y, seed_x])

    # Which pixels have a similar enough colour? (squared distance avoids
    # square roots and keeps tolerance = 0 an exact integer comparison)
    difference = image.astype(np.int32) - np.array(seed_color, dtype=np.int32)
    squared_distance = np.sum(difference * difference, axis=2)
    matches = squared_distance <= tolerance * tolerance

    # Breadth-first search. region doubles as the "visited" mask, because
    # a pixel is marked the moment it is queued, so no pixel is queued or
    # processed twice.
    region = np.zeros((height, width), dtype=bool)
    region[seed_y, seed_x] = True

    queue = deque([(seed_x, seed_y)])
    neighbors = _NEIGHBORS_8 if connectivity == CONNECTIVITY_8 else _NEIGHBORS_4

    while queue:
        x, y = queue.popleft()

        for dx, dy in neighbors:
            nx = x + dx
            ny = y + dy

            if (0 <= nx < width and 0 <= ny < height
                    and matches[ny, nx] and not region[ny, nx]):
                region[ny, nx] = True
                queue.append((nx, ny))

    ys, xs = np.nonzero(region)

    return FillResult(
        success=True,
        mask=region,
        count=int(region.sum()),
        seed=(seed_x, seed_y),
        seed_color=seed_color,
        tolerance=tolerance,
        connectivity=connectivity,
        bounding_box=(int(xs.min()), int(ys.min()),
                      int(xs.max()), int(ys.max())),
    )


# ==========================================================
# Flood fill on the project's Canvas
# ==========================================================

def floodFill(canvas, seed_x, seed_y, fill_color, tolerance=0,
              connectivity=CONNECTIVITY_4, save_undo=True,
              update_display=True):
    """
    Flood fill the connected region around (seed_x, seed_y) on a Canvas.

    canvas          Canvas object (uses canvas.buffer.pixels, and
                    canvas.saveState() / canvas.updateSurface() if present).
    seed_x, seed_y  Integer pixel coordinates of the seed (x right, y down).
    fill_color      (r, g, b), integers 0..255.
    tolerance       Maximum RGB distance from the seed colour, default 0
                    (exact match). Must be >= 0.
    connectivity    4 (default) or 8 (also fills diagonal neighbours).
    save_undo       Save ONE undo step (canvas.saveState()) before changing
                    pixels. Not saved when the seed is invalid or when no
                    pixel changes.
    update_display  Call canvas.updateSurface() after changing pixels.

    Returns a FillResult with the Boolean mask and the pixel count. When
    the seed is outside the image the result has success=False and the
    canvas is left untouched. When every pixel of the region already has
    fill_color the result is successful but changed=False (nothing is
    modified, no undo step is saved).
    """
    pixels = _canvasPixels(canvas)
    fill_color = _checkColor(fill_color)

    result = findFloodRegion(
        pixels, seed_x, seed_y, tolerance, connectivity
    )
    result.fill_color = fill_color

    if not result.success:
        return result

    # Does the fill change anything?
    new_color = np.array(fill_color, dtype=np.uint8)
    result.changed = bool(np.any(pixels[result.mask] != new_color))

    if not result.changed:
        return result

    if save_undo and callable(getattr(canvas, "saveState", None)):
        canvas.saveState()

    pixels[result.mask] = new_color

    if update_display and callable(getattr(canvas, "updateSurface", None)):
        canvas.updateSurface()

    return result
