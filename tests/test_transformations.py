"""
Tests for algorithms/transformations.py

Run from the project root:
    python -m tests.test_transformations
(or:  python -m pytest tests/test_transformations.py)
"""

import math

import numpy as np

from core import PixelBuffer
from algorithms.circle_algorithms import drawCircle
from algorithms.ellipse_algorithms import drawEllipse, drawRhombus
from algorithms.transformations import (
    identityMatrix, translationMatrix, scalingMatrix, rotationMatrix,
    composeMatrices, invertMatrix,
    transformPoint, transformPoints,
    translatePoints, scalePoints, rotatePoints,
    rhombusVertices, transformEllipse, transformCircle, ellipsePolygon,
    drawPolygon, drawTransformedPolygon, drawTransformedRhombus,
    drawTransformedCircle, drawTransformedEllipse,
    applyMatrixToImage, translateImage, scaleImage, rotateImage,
    translateCanvas, scaleCanvas, rotateCanvas, roundHalfUp,
)


# ----------------------------------------------------------
# Helpers
# ----------------------------------------------------------

class FakeCanvas:
    """Records the pixels that were drawn."""

    def __init__(self):
        self.pixels = set()

    def isInside(self, x, y):
        return True

    def setPixel(self, x, y, color):
        self.pixels.add((x, y))


class FakeProjectCanvas:
    """Same interface the real Canvas exposes, without pygame."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.buffer = PixelBuffer(width, height)
        self.undo_stack = []
        self.updated = 0

    def saveState(self):
        self.undo_stack.append(self.buffer.getImageCopy())

    def updateSurface(self):
        self.updated += 1


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


def pointsClose(a, b, tol=1e-9):
    return len(a) == len(b) and all(
        close(p[0], q[0], tol) and close(p[1], q[1], tol)
        for p, q in zip(a, b)
    )


def raises(exceptionType, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except exceptionType:
        return True
    return False


def randomImage(height, width, channels=3, seed=1):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, size=(height, width, channels), dtype=np.uint8)


# ----------------------------------------------------------
# Matrices and points
# ----------------------------------------------------------

def test_roundHalfUp():
    assert roundHalfUp(2.5) == 3
    assert roundHalfUp(3.5) == 4
    assert roundHalfUp(-0.5) == 0
    assert roundHalfUp(-1.5) == -1
    assert roundHalfUp(2.4999) == 2
    assert roundHalfUp(2.49999999999) == 2 or roundHalfUp(2.49999999999) == 3


def test_translation():
    assert translatePoints([(1, 2), (3, 4)], 5, -1) == [(6.0, 1.0), (8.0, 3.0)]
    assert translatePoints([], 5, 5) == []
    assert transformPoint(0, 0, translationMatrix(-3.5, 2)) == (-3.5, 2.0)


def test_scaling():
    assert scalePoints([(2, 2), (4, 4)], 2, 3, 2, 2) == [(2.0, 2.0), (6.0, 8.0)]
    # uniform when sy is omitted
    assert scalePoints([(1, 2)], 3) == [(3.0, 6.0)]
    # pivot stays fixed
    assert transformPoint(7, 9, scalingMatrix(5, 0.5, 7, 9)) == (7.0, 9.0)
    # mirror
    assert scalePoints([(2, 3)], -1, 1) == [(-2.0, 3.0)]
    assert raises(ValueError, scalingMatrix, 0)
    assert raises(ValueError, scalingMatrix, 1, 0)


def test_rotation():
    # counter-clockwise on screen: right -> up (y decreases)
    assert rotatePoints([(1, 0)], 90) == [(0.0, -1.0)]
    assert rotatePoints([(1, 0)], 180) == [(-1.0, 0.0)]
    assert rotatePoints([(1, 0)], 270) == [(0.0, 1.0)]
    assert rotatePoints([(1, 0)], -90) == rotatePoints([(1, 0)], 270)
    assert rotatePoints([(1, 0)], 360) == [(1.0, 0.0)]
    assert rotatePoints([(1, 0)], 450) == rotatePoints([(1, 0)], 90)
    # about a pivot
    assert rotatePoints([(6, 5)], 90, 5, 5) == [(5.0, 4.0)]
    pivot = rotatePoints([(5, 5)], 123, 5, 5)[0]
    assert close(pivot[0], 5) and close(pivot[1], 5)
    # 45 degrees
    r = rotatePoints([(1, 0)], 45)[0]
    assert close(r[0], math.sqrt(2) / 2) and close(r[1], -math.sqrt(2) / 2)
    # distances are preserved
    p = rotatePoints([(3, 4)], 37.5, 1, 2)[0]
    assert close(math.hypot(p[0] - 1, p[1] - 2), math.hypot(3 - 1, 4 - 2))
    # bad input
    assert raises(ValueError, rotationMatrix, float("nan"))
    assert raises(TypeError, rotationMatrix, "90")


def test_compose_and_invert():
    t = translationMatrix(1, 0)
    s = scalingMatrix(2)

    assert transformPoint(0, 0, composeMatrices(t, s)) == (2.0, 0.0)  # T then S
    assert transformPoint(0, 0, composeMatrices(s, t)) == (1.0, 0.0)  # S then T
    assert np.allclose(composeMatrices(), identityMatrix())

    m = composeMatrices(translationMatrix(3, -2), rotationMatrix(33, 4, 5), scalingMatrix(2, 0.5, 1, 1))
    assert np.allclose(m @ invertMatrix(m), np.eye(3))

    singular = np.array([[1, 2, 0], [2, 4, 0], [0, 0, 1]], dtype=float)
    assert raises(ValueError, invertMatrix, singular)
    assert raises(ValueError, invertMatrix, np.eye(2))
    assert raises(ValueError, transformPoint, 0, 0, np.array([[1, 0, 0], [0, 1, 0], [1, 1, 1]]))


def test_transformPoints_validation():
    assert raises(ValueError, transformPoints, [(1, 2, 3)], identityMatrix())
    assert raises(ValueError, transformPoints, [(1, float("inf"))], identityMatrix())


# ----------------------------------------------------------
# Ellipse / circle math
# ----------------------------------------------------------

def test_circle_transform_types():
    c = transformCircle(10, 20, 5, translationMatrix(3, -4))
    assert c["type"] == "circle" and c["cx"] == 13 and c["cy"] == 16 and close(c["r"], 5)

    c = transformCircle(10, 20, 5, rotationMatrix(77, 1, 1))
    assert c["type"] == "circle" and close(c["r"], 5)

    c = transformCircle(1, 1, 5, scalingMatrix(2))
    assert c["type"] == "circle" and close(c["r"], 10)

    # wider than tall
    e = transformCircle(0, 0, 5, scalingMatrix(2, 1))
    assert e["type"] == "ellipse"
    assert close(e["rx"], 10) and close(e["ry"], 5) and close(e["angle"], 0)

    # taller than wide -> major axis vertical
    e = transformCircle(0, 0, 5, scalingMatrix(1, 3))
    assert e["type"] == "ellipse"
    assert close(e["rx"], 15) and close(e["ry"], 5) and close(e["angle"], 90)


def test_ellipse_rotation_and_area():
    e = transformEllipse(0, 0, 8, 4, rotationMatrix(90))
    assert close(e["rx"], 8) and close(e["ry"], 4) and close(e["angle"], 90)

    e = transformEllipse(0, 0, 8, 4, rotationMatrix(30))
    assert close(e["angle"], 30) and close(e["rx"], 8) and close(e["ry"], 4)

    # rotating back returns to the original orientation
    back = transformEllipse(0, 0, e["rx"], e["ry"], rotationMatrix(-30), e["angle"])
    assert close(back["angle"], 0, 1e-6) and close(back["rx"], 8) and close(back["ry"], 4)

    # area = pi*rx*ry scales with |det|
    matrix = composeMatrices(scalingMatrix(2, 3), rotationMatrix(41), translationMatrix(5, 5))
    e = transformEllipse(0, 0, 6, 2, matrix, angle=17)
    assert close(e["rx"] * e["ry"], 6 * 2 * 6.0)

    # a mirror flips the orientation but keeps the size
    e = transformEllipse(0, 0, 8, 4, scalingMatrix(-1, 1), angle=30)
    assert close(e["rx"], 8) and close(e["ry"], 4) and close(e["angle"], 150)

    assert raises(ValueError, transformEllipse, 0, 0, 0, 4, identityMatrix())
    assert raises(ValueError, transformEllipse, 0, 0, 4, -1, identityMatrix())


def test_ellipse_points_follow_transform():
    """Points of the original ellipse land on the transformed ellipse."""
    matrix = composeMatrices(scalingMatrix(1.5, 0.7), rotationMatrix(25, 3, 4), translationMatrix(8, -3))
    original = ellipsePolygon(2, 3, 9, 4, 20, segments=360)
    moved = transformPoints(original, matrix)
    shape = transformEllipse(2, 3, 9, 4, matrix, 20)

    c, s = math.cos(math.radians(shape["angle"])), math.sin(math.radians(shape["angle"]))

    for x, y in moved:
        dx, dy = x - shape["cx"], y - shape["cy"]
        u = c * dx - s * dy      # along the major axis
        v = s * dx + c * dy      # along the minor axis
        value = (u / shape["rx"]) ** 2 + (v / shape["ry"]) ** 2
        assert close(value, 1.0, 1e-9), value


# ----------------------------------------------------------
# Drawing
# ----------------------------------------------------------

def test_draw_circle_matches_midpoint():
    for matrix, expected in [
        (identityMatrix(), (0, 0, 5)),
        (translationMatrix(10, -3), (10, -3, 5)),
        (rotationMatrix(33), (0, 0, 5)),
        (scalingMatrix(2), (0, 0, 10)),
    ]:
        a = FakeCanvas()
        drawTransformedCircle(a, 0, 0, 5, matrix, (1, 2, 3))

        b = FakeCanvas()
        drawCircle(b, *expected, (1, 2, 3))

        assert a.pixels == b.pixels, (matrix, expected)


def test_draw_ellipse_aligned():
    a = FakeCanvas()
    drawTransformedEllipse(a, 0, 0, 8, 4, rotationMatrix(90), (1, 2, 3))
    b = FakeCanvas()
    drawEllipse(b, 0, 0, 4, 8, (1, 2, 3))
    assert a.pixels == b.pixels

    a = FakeCanvas()
    drawTransformedEllipse(a, 0, 0, 8, 4, translationMatrix(20, 5), (1, 2, 3))
    b = FakeCanvas()
    drawEllipse(b, 20, 5, 8, 4, (1, 2, 3))
    assert a.pixels == b.pixels

    # circle scaled non-uniformly -> ellipse drawn with Midpoint Ellipse
    a = FakeCanvas()
    drawTransformedCircle(a, 0, 0, 5, scalingMatrix(2, 1), (1, 2, 3))
    b = FakeCanvas()
    drawEllipse(b, 0, 0, 10, 5, (1, 2, 3))
    assert a.pixels == b.pixels


def test_draw_tilted_ellipse_lies_on_curve():
    canvas = FakeCanvas()
    drawTransformedEllipse(canvas, 50, 50, 20, 8, rotationMatrix(30, 50, 50), (1, 2, 3))

    # perimeter of this ellipse is about 95 px
    assert 70 < len(canvas.pixels) < 130

    c, s = math.cos(math.radians(30)), math.sin(math.radians(30))

    for x, y in canvas.pixels:
        dx, dy = x - 50, y - 50
        u = c * dx - s * dy
        v = s * dx + c * dy
        distance = abs(math.sqrt((u / 20) ** 2 + (v / 8) ** 2) - 1)
        assert distance < 0.15, (x, y, distance)


def test_draw_rhombus():
    canvas = FakeCanvas()
    drawTransformedRhombus(canvas, 0, 0, 4, 3, identityMatrix(), (1, 2, 3))

    expected = FakeCanvas()
    drawRhombus(expected, 0, 0, 4, 3, (1, 2, 3))
    assert canvas.pixels == expected.pixels

    # translated rhombus = same shape shifted
    moved = FakeCanvas()
    drawTransformedRhombus(moved, 0, 0, 4, 3, translationMatrix(10, 20), (1, 2, 3))
    assert moved.pixels == {(x + 10, y + 20) for x, y in expected.pixels}

    # rotated by 90: vertices and extent swap
    rotated = FakeCanvas()
    drawTransformedRhombus(rotated, 0, 0, 4, 3, rotationMatrix(90), (1, 2, 3))
    xs = [p[0] for p in rotated.pixels]
    ys = [p[1] for p in rotated.pixels]
    assert (min(xs), max(xs), min(ys), max(ys)) == (-3, 3, -4, 4)
    for vertex in [(-3, 0), (0, -4), (3, 0), (0, 4)]:
        assert vertex in rotated.pixels

    assert raises(ValueError, drawTransformedRhombus, FakeCanvas(), 0, 0, 0, 3, identityMatrix(), (1, 1, 1))


def test_draw_polygon():
    canvas = FakeCanvas()
    drawTransformedPolygon(canvas, [(0, 0), (4, 0), (4, 4)], scalingMatrix(2), (1, 1, 1))
    for vertex in [(0, 0), (8, 0), (8, 8)]:
        assert vertex in canvas.pixels

    # closed vs open
    closed, opened = FakeCanvas(), FakeCanvas()
    drawPolygon(closed, [(0, 0), (4, 0), (4, 4)], (1, 1, 1), closed=True)
    drawPolygon(opened, [(0, 0), (4, 0), (4, 4)], (1, 1, 1), closed=False)
    assert opened.pixels < closed.pixels

    # single point and empty list
    one = FakeCanvas()
    drawPolygon(one, [(2.4, 3.5)], (1, 1, 1))
    assert one.pixels == {(2, 4)}
    drawPolygon(FakeCanvas(), [], (1, 1, 1))

    # absurd coordinates are rejected instead of freezing
    assert raises(ValueError, drawPolygon, FakeCanvas(), [(0, 0), (10 ** 9, 0)], (1, 1, 1))


# ----------------------------------------------------------
# Images
# ----------------------------------------------------------

def test_translate_image():
    image = randomImage(4, 5)
    out = translateImage(image, 1, 2, background=(9, 8, 7))

    assert out.shape == image.shape and out.dtype == image.dtype
    assert np.array_equal(out[2:, 1:], image[:2, :4])
    assert np.all(out[:2] == (9, 8, 7))
    assert np.all(out[:, :1] == (9, 8, 7))

    # negative shift
    out = translateImage(image, -2, -1, background=0)
    assert np.array_equal(out[:3, :3], image[1:, 2:])

    # input untouched, zero shift is identity
    copy = image.copy()
    assert np.array_equal(translateImage(image, 0, 0), image)
    assert np.array_equal(image, copy)

    # translating completely out gives only background
    assert np.all(translateImage(image, 100, 0, background=5) == 5)


def test_rotate_image_90_multiples_match_numpy():
    for h, w in [(6, 6), (5, 5)]:
        image = randomImage(h, w, seed=h)
        for angle, k in [(90, 1), (180, 2), (270, 3), (-90, 3), (360, 0)]:
            assert np.array_equal(rotateImage(image, angle), np.rot90(image, k)), (h, w, angle)

    # non-square needs expand to keep everything
    image = randomImage(4, 6, seed=3)
    out = rotateImage(image, 90, expand=True)
    assert out.shape == (6, 4, 3)
    assert np.array_equal(out, np.rot90(image, 1))
    assert np.array_equal(rotateImage(image, 270, expand=True), np.rot90(image, 3))
    assert np.array_equal(rotateImage(image, 180, expand=True), np.rot90(image, 2))


def test_rotate_image_arbitrary():
    image = np.zeros((51, 51, 3), dtype=np.uint8)
    image[25, 25] = (1, 2, 3)
    image[:] += 10
    image[25, 25] = (1, 2, 3)

    out = rotateImage(image, 45, background=(200, 200, 200))
    assert tuple(out[25, 25]) == (1, 2, 3)                # center is fixed
    assert tuple(out[0, 0]) == (200, 200, 200)            # corner rotated out
    assert out.shape == image.shape

    bigger = rotateImage(image, 45, expand=True, background=(200, 200, 200))
    assert bigger.shape[0] > 51 and bigger.shape[1] > 51
    assert abs(bigger.shape[0] - 51 * math.sqrt(2)) <= 2

    # all original colors survive in the expanded version (nothing cropped)
    assert (bigger == 10).all(axis=2).any()


def test_scale_image():
    image = randomImage(3, 3, seed=7)

    # exact 2x enlargement with expand: every pixel becomes a 2x2 block
    big = scaleImage(image, 2, expand=True)
    assert big.shape == (6, 6, 3)
    assert np.array_equal(big, np.repeat(np.repeat(image, 2, axis=0), 2, axis=1))

    # non-uniform
    wide = scaleImage(image, 3, 1, expand=True)
    assert wide.shape == (3, 9, 3)
    assert np.array_equal(wide, np.repeat(image, 3, axis=1))

    # scale down
    image = randomImage(4, 4, seed=8)
    small = scaleImage(image, 0.5, expand=True)
    assert small.shape == (2, 2, 3)
    assert np.array_equal(small, image[1::2, 1::2])

    # no expand: same size, center preserved, no crash on zoom out
    image = randomImage(5, 5, seed=9)
    zoomedOut = scaleImage(image, 0.5, background=0)
    assert zoomedOut.shape == image.shape
    assert np.array_equal(zoomedOut[2, 2], image[2, 2])
    assert np.all(zoomedOut[0, 0] == 0)

    # identity
    assert np.array_equal(scaleImage(image, 1), image)

    # mirror
    assert np.array_equal(scaleImage(image, -1, 1), image[:, ::-1])
    assert np.array_equal(scaleImage(image, 1, -1), image[::-1, :])


def test_image_types_and_errors():
    gray = np.arange(12, dtype=np.uint8).reshape(3, 4)
    out = translateImage(gray, 1, 0, background=99)
    assert out.shape == gray.shape and out.dtype == np.uint8
    assert np.array_equal(out[:, 1:], gray[:, :3]) and np.all(out[:, 0] == 99)

    # float image
    floats = np.linspace(0, 1, 12).reshape(3, 4)
    out = rotateImage(floats, 180, background=-1.0)
    assert np.array_equal(out, floats[::-1, ::-1])

    # 4 channels (RGBA)
    rgba = randomImage(4, 4, channels=4, seed=2)
    out = translateImage(rgba, 1, 1, background=(0, 0, 0, 0))
    assert out.shape == rgba.shape

    assert raises(ValueError, translateImage, rgba, 1, 1, (0, 0, 0))             # wrong length
    assert raises(ValueError, translateImage, gray, 1, 1, (1, 2, 3))             # 2D needs scalar
    assert raises(ValueError, translateImage, randomImage(2, 2), 1, 1, 300)      # out of uint8 range
    assert raises(ValueError, applyMatrixToImage, np.zeros((0, 3)), identityMatrix())
    assert raises(ValueError, applyMatrixToImage, np.zeros(5), identityMatrix())
    assert raises(ValueError, scaleImage, randomImage(2, 2), 0)
    assert raises(ValueError, applyMatrixToImage, randomImage(2, 2),
                  np.array([[1, 2, 0], [2, 4, 0], [0, 0, 1]], dtype=float))
    assert raises(ValueError, scaleImage, randomImage(100, 100), 10 ** 6, expand=True)


def test_combined_matrix_on_image():
    image = randomImage(7, 7, seed=11)
    matrix = composeMatrices(rotationMatrix(90, 3, 3), translationMatrix(1, 0))
    out = applyMatrixToImage(image, matrix, background=0)
    expected = translateImage(np.rot90(image, 1), 1, 0, background=0)
    assert np.array_equal(out, expected)


# ----------------------------------------------------------
# Canvas integration
# ----------------------------------------------------------

def test_canvas_integration():
    canvas = FakeProjectCanvas(6, 6)
    canvas.buffer.pixels[:] = randomImage(6, 6, seed=5)
    original = canvas.buffer.getImageCopy()

    rotateCanvas(canvas, 90)
    assert np.array_equal(canvas.buffer.pixels, np.rot90(original, 1))
    assert len(canvas.undo_stack) == 1 and canvas.updated == 1
    assert np.array_equal(canvas.undo_stack[0], original)       # undo restores

    translateCanvas(canvas, 1, 0)
    assert len(canvas.undo_stack) == 2

    scaleCanvas(canvas, 1.5)
    assert canvas.buffer.pixels.shape == original.shape
    assert len(canvas.undo_stack) == 3

    # failure must not touch the canvas or the undo stack
    before = canvas.buffer.getImageCopy()
    assert raises(ValueError, scaleCanvas, canvas, 0)
    assert len(canvas.undo_stack) == 3
    assert np.array_equal(canvas.buffer.pixels, before)


# ----------------------------------------------------------
# Runner
# ----------------------------------------------------------

if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items())
             if name.startswith("test_") and callable(fn)]

    failed = 0

    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as error:      # noqa: BLE001 - report every failure
            failed += 1
            print(f"FAIL  {name}: {type(error).__name__}: {error}")

    print("-" * 40)
    print(f"{len(tests) - failed}/{len(tests)} tests passed")
    raise SystemExit(1 if failed else 0)
