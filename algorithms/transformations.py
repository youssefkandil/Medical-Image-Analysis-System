"""
Geometric transformations: Translation, Scaling and Rotation.

Applies to points, shapes (polygon, rhombus, circle, ellipse), images
(NumPy arrays) and the project's Canvas.

Conventions
-----------
* Image coordinates: x grows to the right, y grows DOWNWARD.
  Integer coordinates are pixel centers.
* A positive rotation angle (in degrees) turns the shape
  COUNTER-CLOCKWISE as seen on the screen.
* Every transformation is a 3x3 homogeneous matrix (NumPy array) that is
  applied to a column vector [x, y, 1]. Matrices can be combined with
  composeMatrices().
"""

import math

import numpy as np

from algorithms.line_algorithms import drawBresenham
from algorithms.circle_algorithms import drawCircle
from algorithms.ellipse_algorithms import drawEllipse


# Tolerance used to absorb floating point noise
_EPS = 1e-9

# Safety limits (they prevent absurd values from freezing the program)
MAX_COORDINATE = 100000
MAX_IMAGE_PIXELS = 50_000_000


# ==========================================================
# Small helpers
# ==========================================================

def roundHalfUp(value):
    """
    Round to the nearest integer, with .5 always going up.

    Python's round() rounds halves to the nearest EVEN number
    (round(2.5) == 2 but round(3.5) == 4), which produces uneven
    results in pixel algorithms. This function avoids that.
    """
    return int(math.floor(value + 0.5 + _EPS))


def _requireFinite(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise TypeError(f"{name} must be a number, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}")
    return float(value)


def _cosSin(angle):
    """Cosine and sine of an angle in degrees (exact for multiples of 90)."""
    angle = _requireFinite("angle", angle) % 360.0

    if angle == 0.0:
        return 1.0, 0.0
    if angle == 90.0:
        return 0.0, 1.0
    if angle == 180.0:
        return -1.0, 0.0
    if angle == 270.0:
        return 0.0, -1.0

    radians = math.radians(angle)
    return math.cos(radians), math.sin(radians)


def _validateMatrix(matrix):
    """Return the matrix as a float 3x3 array, or raise ValueError."""
    m = np.asarray(matrix, dtype=float)

    if m.shape != (3, 3):
        raise ValueError(f"Transformation matrix must be 3x3, got {m.shape}")

    if not np.all(np.isfinite(m)):
        raise ValueError("Transformation matrix contains NaN or infinity")

    if not np.allclose(m[2], [0.0, 0.0, 1.0]):
        raise ValueError("Only affine matrices (last row [0, 0, 1]) are supported")

    return m


def _checkCoordinate(value):
    if abs(value) > MAX_COORDINATE:
        raise ValueError(
            f"Coordinate {value} is outside the allowed range "
            f"(+/-{MAX_COORDINATE})"
        )


# ==========================================================
# Transformation matrices
# ==========================================================

def identityMatrix():
    return np.eye(3)


def translationMatrix(tx, ty):
    """Move by (tx, ty)."""
    tx = _requireFinite("tx", tx)
    ty = _requireFinite("ty", ty)

    return np.array([
        [1.0, 0.0, tx],
        [0.0, 1.0, ty],
        [0.0, 0.0, 1.0],
    ])


def scalingMatrix(sx, sy=None, cx=0.0, cy=0.0):
    """
    Scale by sx horizontally and sy vertically (sy = sx when omitted),
    around the pivot point (cx, cy). Negative factors mirror the shape.
    """
    sx = _requireFinite("sx", sx)
    sy = sx if sy is None else _requireFinite("sy", sy)
    cx = _requireFinite("cx", cx)
    cy = _requireFinite("cy", cy)

    if sx == 0.0 or sy == 0.0:
        raise ValueError("Scale factors must not be zero")

    return np.array([
        [sx, 0.0, cx - sx * cx],
        [0.0, sy, cy - sy * cy],
        [0.0, 0.0, 1.0],
    ])


def rotationMatrix(angle, cx=0.0, cy=0.0):
    """
    Rotate by `angle` degrees around the pivot point (cx, cy).
    Positive angle = counter-clockwise on the screen.
    """
    c, s = _cosSin(angle)
    cx = _requireFinite("cx", cx)
    cy = _requireFinite("cy", cy)

    # Image coordinates have y pointing down, so a counter-clockwise
    # rotation on screen uses [[c, s], [-s, c]].
    return np.array([
        [c, s, cx - (c * cx + s * cy)],
        [-s, c, cy - (-s * cx + c * cy)],
        [0.0, 0.0, 1.0],
    ])


def composeMatrices(*matrices):
    """
    Combine transformations. The FIRST matrix given is applied FIRST.

        composeMatrices(translationMatrix(5, 0), rotationMatrix(90))
        = translate, then rotate.
    """
    result = np.eye(3)

    for matrix in matrices:
        result = _validateMatrix(matrix) @ result

    return result


def invertMatrix(matrix):
    """Inverse transformation. Raises ValueError if it does not exist."""
    m = _validateMatrix(matrix)

    determinant = m[0, 0] * m[1, 1] - m[0, 1] * m[1, 0]

    if abs(determinant) < 1e-12:
        raise ValueError("Transformation is not invertible (determinant is 0)")

    return np.linalg.inv(m)


# ==========================================================
# Points
# ==========================================================

def transformPoint(x, y, matrix):
    """Apply a matrix to one point. Returns (x', y') as floats."""
    m = _validateMatrix(matrix)
    x = _requireFinite("x", x)
    y = _requireFinite("y", y)

    return (
        float(m[0, 0] * x + m[0, 1] * y + m[0, 2]),
        float(m[1, 0] * x + m[1, 1] * y + m[1, 2]),
    )


def transformPoints(points, matrix):
    """Apply a matrix to a list of (x, y) points."""
    m = _validateMatrix(matrix)

    if len(points) == 0:
        return []

    array = np.asarray(points, dtype=float)

    if array.ndim != 2 or array.shape[1] != 2:
        raise ValueError("points must be a list of (x, y) pairs")

    if not np.all(np.isfinite(array)):
        raise ValueError("points contain NaN or infinity")

    x = m[0, 0] * array[:, 0] + m[0, 1] * array[:, 1] + m[0, 2]
    y = m[1, 0] * array[:, 0] + m[1, 1] * array[:, 1] + m[1, 2]

    return [(float(a), float(b)) for a, b in zip(x, y)]


def translatePoints(points, tx, ty):
    """Translation of a list of points."""
    return transformPoints(points, translationMatrix(tx, ty))


def scalePoints(points, sx, sy=None, cx=0.0, cy=0.0):
    """Scaling of a list of points around (cx, cy)."""
    return transformPoints(points, scalingMatrix(sx, sy, cx, cy))


def rotatePoints(points, angle, cx=0.0, cy=0.0):
    """Rotation of a list of points around (cx, cy), angle in degrees."""
    return transformPoints(points, rotationMatrix(angle, cx, cy))


# ==========================================================
# Shapes
# ==========================================================

def rhombusVertices(cx, cy, rx, ry):
    """
    Vertices of a rhombus in the same order drawRhombus() uses:
    top, right, bottom, left.
    """
    return [
        (cx, cy - ry),
        (cx + rx, cy),
        (cx, cy + ry),
        (cx - rx, cy),
    ]


def transformPolygon(vertices, matrix):
    """Apply a matrix to polygon vertices."""
    return transformPoints(vertices, matrix)


def transformEllipse(cx, cy, rx, ry, matrix, angle=0.0):
    """
    Apply a matrix to an ellipse with semi-axes rx, ry that is rotated
    by `angle` degrees (same convention as rotationMatrix).

    The result is always exact because the image of an ellipse under an
    affine map is another ellipse. Returns a dict:

        {"type": "circle",  "cx", "cy", "r"}
        {"type": "ellipse", "cx", "cy", "rx", "ry", "angle"}

    with rx >= ry and angle in [0, 180).
    """
    m = _validateMatrix(matrix)
    cx = _requireFinite("cx", cx)
    cy = _requireFinite("cy", cy)
    rx = _requireFinite("rx", rx)
    ry = _requireFinite("ry", ry)

    if rx <= 0.0 or ry <= 0.0:
        raise ValueError("Ellipse radii must be positive")

    c, s = _cosSin(angle)
    rotation = np.array([[c, s], [-s, c]])

    # Shape of the ellipse after the transformation, as a linear map of
    # the unit circle.
    linear = m[:2, :2] @ rotation @ np.diag([rx, ry])

    u, singular, _ = np.linalg.svd(linear)
    major = float(singular[0])
    minor = float(singular[1])

    if minor <= _EPS * max(1.0, major):
        raise ValueError("Transformation collapses the shape (not invertible)")

    newCx, newCy = transformPoint(cx, cy, m)

    if major - minor <= 1e-9 * max(1.0, major):
        return {"type": "circle", "cx": newCx, "cy": newCy, "r": major}

    # Direction of the major axis in image coordinates (y down) converted
    # to the "counter-clockwise on screen" angle.
    newAngle = math.degrees(math.atan2(-u[1, 0], u[0, 0])) % 180.0

    if abs(newAngle - 180.0) < 1e-7:
        newAngle = 0.0

    return {
        "type": "ellipse",
        "cx": newCx,
        "cy": newCy,
        "rx": major,
        "ry": minor,
        "angle": newAngle,
    }


def transformCircle(cx, cy, r, matrix):
    """
    Apply a matrix to a circle. The result stays a circle for translation,
    rotation and uniform scaling, and becomes an ellipse for non-uniform
    scaling (same dict format as transformEllipse).
    """
    return transformEllipse(cx, cy, r, r, matrix)


def ellipsePolygon(cx, cy, rx, ry, angle=0.0, segments=None):
    """
    Approximate a (possibly rotated) ellipse with a closed polygon whose
    sides are about one pixel long.
    """
    cx = _requireFinite("cx", cx)
    cy = _requireFinite("cy", cy)
    rx = _requireFinite("rx", rx)
    ry = _requireFinite("ry", ry)

    if rx <= 0.0 or ry <= 0.0:
        raise ValueError("Ellipse radii must be positive")

    if segments is None:
        # Ramanujan's approximation of the perimeter
        h = ((rx - ry) ** 2) / ((rx + ry) ** 2)
        perimeter = math.pi * (rx + ry) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))
        segments = int(min(max(16, math.ceil(perimeter)), 20000))

    c, s = _cosSin(angle)
    points = []

    for k in range(segments):
        t = 2.0 * math.pi * k / segments
        lx = rx * math.cos(t)
        ly = ry * math.sin(t)

        points.append((
            cx + c * lx + s * ly,
            cy - s * lx + c * ly,
        ))

    return points


# ==========================================================
# Drawing transformed shapes (uses the project's own algorithms)
# ==========================================================

def drawPolygon(canvas, vertices, color, closed=True):
    """Draw a polygon with Bresenham lines. Vertices may be floats."""
    points = []

    for x, y in vertices:
        _checkCoordinate(x)
        _checkCoordinate(y)
        points.append((roundHalfUp(x), roundHalfUp(y)))

    if not points:
        return

    if len(points) == 1:
        canvas.setPixel(points[0][0], points[0][1], color)
        return

    for i in range(len(points) - 1):
        drawBresenham(
            canvas,
            points[i][0], points[i][1],
            points[i + 1][0], points[i + 1][1],
            color
        )

    if closed and len(points) > 2:
        drawBresenham(
            canvas,
            points[-1][0], points[-1][1],
            points[0][0], points[0][1],
            color
        )


def drawEllipseShape(canvas, shape, color):
    """
    Draw the dict returned by transformEllipse / transformCircle.

    * circle               -> Midpoint Circle
    * axis-aligned ellipse -> Midpoint Ellipse
    * tilted ellipse       -> closed polygon of Bresenham lines
    """
    cx = shape["cx"]
    cy = shape["cy"]

    _checkCoordinate(cx)
    _checkCoordinate(cy)

    if shape["type"] == "circle":
        _checkCoordinate(shape["r"])
        drawCircle(
            canvas,
            roundHalfUp(cx), roundHalfUp(cy),
            roundHalfUp(shape["r"]),
            color
        )
        return

    rx = shape["rx"]
    ry = shape["ry"]
    angle = shape["angle"]

    _checkCoordinate(rx)
    _checkCoordinate(ry)

    if angle < 1e-6 or angle > 180.0 - 1e-6:
        radiusX, radiusY = rx, ry
        aligned = True
    elif abs(angle - 90.0) < 1e-6:
        radiusX, radiusY = ry, rx
        aligned = True
    else:
        radiusX = radiusY = 0.0
        aligned = False

    if aligned and roundHalfUp(radiusX) > 0 and roundHalfUp(radiusY) > 0:
        drawEllipse(
            canvas,
            roundHalfUp(cx), roundHalfUp(cy),
            roundHalfUp(radiusX), roundHalfUp(radiusY),
            color
        )
        return

    drawPolygon(
        canvas,
        ellipsePolygon(cx, cy, rx, ry, angle),
        color,
        closed=True
    )


def drawTransformedPolygon(canvas, vertices, matrix, color, closed=True):
    drawPolygon(canvas, transformPolygon(vertices, matrix), color, closed)


def drawTransformedRhombus(canvas, cx, cy, rx, ry, matrix, color):
    if rx <= 0 or ry <= 0:
        raise ValueError("Rhombus radii must be positive")

    drawPolygon(
        canvas,
        transformPoints(rhombusVertices(cx, cy, rx, ry), matrix),
        color,
        closed=True
    )


def drawTransformedCircle(canvas, cx, cy, r, matrix, color):
    drawEllipseShape(canvas, transformCircle(cx, cy, r, matrix), color)


def drawTransformedEllipse(canvas, cx, cy, rx, ry, matrix, color, angle=0.0):
    drawEllipseShape(
        canvas,
        transformEllipse(cx, cy, rx, ry, matrix, angle),
        color
    )


# ==========================================================
# Images
# ==========================================================

def _expandedMatrix(m, width, height):
    """
    Matrix and output size that contain the WHOLE transformed image,
    so nothing is cropped.
    """
    # The image covers the area from pixel edge to pixel edge
    corners = [
        (-0.5, -0.5),
        (width - 0.5, -0.5),
        (width - 0.5, height - 0.5),
        (-0.5, height - 0.5),
    ]

    moved = transformPoints(corners, m)

    xs = [p[0] for p in moved]
    ys = [p[1] for p in moved]

    minX, maxX = min(xs), max(xs)
    minY, maxY = min(ys), max(ys)

    outWidth = max(1, int(math.ceil(maxX - minX - _EPS)))
    outHeight = max(1, int(math.ceil(maxY - minY - _EPS)))

    if outWidth * outHeight > MAX_IMAGE_PIXELS:
        raise ValueError(
            f"Result would be {outWidth}x{outHeight} pixels, which is too large"
        )

    shift = translationMatrix(-(minX + 0.5), -(minY + 0.5))

    return shift @ m, outWidth, outHeight


def applyMatrixToImage(image, matrix, background=(255, 255, 255), expand=False,
                       *, output_size=None):
    """
    Transform an image (NumPy array, shape HxW or HxWxC) and return a NEW
    array of the same dtype. The input is never modified.

    Uses inverse mapping with nearest-neighbour sampling: every output
    pixel looks up its source pixel, so there are no holes and no new
    colors are invented (important for flood fill with tolerance).

    expand=False keeps the original size (parts may be cropped);
    expand=True enlarges the output so the whole image fits.
    Pixels that come from outside the image get `background`.
    Pass output_size=(width, height) for an explicit destination size.
    """
    source = np.asarray(image)

    if source.ndim not in (2, 3):
        raise ValueError("image must have shape HxW or HxWxC")

    height, width = source.shape[:2]

    if height == 0 or width == 0:
        raise ValueError("image is empty")

    m = _validateMatrix(matrix)

    if output_size is not None:
        if expand:
            raise ValueError("Use either expand or output_size.")
        outWidth, outHeight = output_size
        if min(outWidth, outHeight) <= 0 or outWidth * outHeight > MAX_IMAGE_PIXELS:
            raise ValueError("Destination image size is outside supported limits.")
    elif expand:
        m, outWidth, outHeight = _expandedMatrix(m, width, height)
    else:
        outWidth, outHeight = width, height

    inverse = invertMatrix(m)

    # Background color
    bg = np.asarray(background)

    if source.ndim == 3:
        channels = source.shape[2]

        if bg.ndim == 0:
            bg = np.full(channels, bg)

        if bg.shape != (channels,):
            raise ValueError(f"background must have {channels} values")
    else:
        if bg.shape == (1,):
            bg = bg[0]

        if bg.ndim != 0:
            raise ValueError("background must be a single value for a 2D image")

    if np.issubdtype(source.dtype, np.integer):
        limits = np.iinfo(source.dtype)

        if bg.min() < limits.min or bg.max() > limits.max:
            raise ValueError("background is outside the range of the image dtype")

    output = np.empty((outHeight, outWidth) + source.shape[2:], dtype=source.dtype)
    output[...] = bg

    ys, xs = np.mgrid[0:outHeight, 0:outWidth]

    sourceX = inverse[0, 0] * xs + inverse[0, 1] * ys + inverse[0, 2]
    sourceY = inverse[1, 0] * xs + inverse[1, 1] * ys + inverse[1, 2]

    sourceX = np.floor(sourceX + 0.5 + _EPS)
    sourceY = np.floor(sourceY + 0.5 + _EPS)

    inside = (
        (sourceX >= 0) & (sourceX < width) &
        (sourceY >= 0) & (sourceY < height)
    )

    output[inside] = source[
        sourceY[inside].astype(np.int64),
        sourceX[inside].astype(np.int64)
    ]

    return output


def _imageCenter(image):
    array = np.asarray(image)

    if array.ndim not in (2, 3):
        raise ValueError("image must have shape HxW or HxWxC")

    height, width = array.shape[:2]

    return (width - 1) / 2.0, (height - 1) / 2.0


def translateImage(image, tx, ty, background=(255, 255, 255), expand=False):
    """Translate an image by (tx, ty) pixels."""
    return applyMatrixToImage(
        image, translationMatrix(tx, ty), background, expand
    )


def scaleImage(image, sx, sy=None, cx=None, cy=None,
               background=(255, 255, 255), expand=False):
    """
    Scale an image. The pivot defaults to the image center.
    With expand=True the output is resized to hold the scaled image.
    """
    centerX, centerY = _imageCenter(image)

    cx = centerX if cx is None else cx
    cy = centerY if cy is None else cy

    return applyMatrixToImage(
        image, scalingMatrix(sx, sy, cx, cy), background, expand
    )


def rotateImage(image, angle, cx=None, cy=None,
                background=(255, 255, 255), expand=False):
    """
    Rotate an image by `angle` degrees counter-clockwise. The pivot
    defaults to the image center. Use expand=True to avoid cropping.
    """
    centerX, centerY = _imageCenter(image)

    cx = centerX if cx is None else cx
    cy = centerY if cy is None else cy

    return applyMatrixToImage(
        image, rotationMatrix(angle, cx, cy), background, expand
    )


# ==========================================================
# Canvas integration (undo/redo aware)
# ==========================================================

def applyTransformToCanvas(canvas, matrix, background=(255, 255, 255)):
    """
    Transform everything on the canvas. One undo step is saved, and the
    canvas keeps its size (content that leaves the canvas is cropped).
    """
    m = _validateMatrix(matrix)
    invertMatrix(m)  # fail before touching the canvas if not invertible

    result = applyMatrixToImage(canvas.buffer.pixels, m, background)

    canvas.saveState()
    canvas.buffer.restoreImage(result)
    canvas.updateSurface()


def translateCanvas(canvas, tx, ty, background=(255, 255, 255)):
    applyTransformToCanvas(canvas, translationMatrix(tx, ty), background)


def scaleCanvas(canvas, sx, sy=None, cx=None, cy=None,
                background=(255, 255, 255)):
    cx = (canvas.width - 1) / 2.0 if cx is None else cx
    cy = (canvas.height - 1) / 2.0 if cy is None else cy

    applyTransformToCanvas(canvas, scalingMatrix(sx, sy, cx, cy), background)


def rotateCanvas(canvas, angle, cx=None, cy=None, background=(255, 255, 255)):
    cx = (canvas.width - 1) / 2.0 if cx is None else cx
    cy = (canvas.height - 1) / 2.0 if cy is None else cy

    applyTransformToCanvas(canvas, rotationMatrix(angle, cx, cy), background)
