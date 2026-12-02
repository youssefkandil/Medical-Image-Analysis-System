"""
Tests for algorithms/filling.py (Person 7 - Flood Fill).

Run from the project root:
    python -m unittest algorithms.test_filling -v
(or:  python -m pytest algorithms/test_filling.py)
"""

import os
import sys
import unittest

import numpy as np

# Allow "python algorithms/test_filling.py" from anywhere
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import PixelBuffer
from algorithms.filling import (
    FillResult, floodFill, findFloodRegion, colorDistance,
    CONNECTIVITY_4, CONNECTIVITY_8,
)


WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)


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

    def getPixel(self, x, y):
        return self.buffer.getPixel(x, y)


def drawRect(canvas, x0, y0, x1, y1, color):
    """Fill the inclusive rectangle on the canvas buffer."""
    canvas.buffer.pixels[y0:y1 + 1, x0:x1 + 1] = color


def drawBox(canvas, x0, y0, x1, y1, color):
    """Draw a 1-pixel rectangle outline (inclusive corners)."""
    p = canvas.buffer.pixels
    p[y0, x0:x1 + 1] = color
    p[y1, x0:x1 + 1] = color
    p[y0:y1 + 1, x0] = color
    p[y0:y1 + 1, x1] = color


def pixel(canvas, x, y):
    return tuple(int(v) for v in canvas.buffer.pixels[y, x])


class TestFloodFill(unittest.TestCase):

    # 1. Simple rectangular region
    def test_fill_rectangular_region(self):
        c = FakeProjectCanvas(20, 20)
        drawBox(c, 4, 4, 13, 11, BLACK)          # box 10 x 8, interior 8 x 6

        r = floodFill(c, 8, 8, RED)

        self.assertTrue(r.success)
        self.assertTrue(r.changed)
        self.assertEqual(r.count, 8 * 6)
        self.assertEqual(r.bounding_box, (5, 5, 12, 10))
        for y in range(5, 11):
            for x in range(5, 13):
                self.assertEqual(pixel(c, x, y), RED)
        # the border itself and the outside are untouched
        self.assertEqual(pixel(c, 4, 4), BLACK)
        self.assertEqual(pixel(c, 0, 0), WHITE)

    # 2. 4-connected must not leak through a diagonal gap
    def test_four_connected_does_not_cross_diagonal(self):
        c = FakeProjectCanvas(5, 5)
        # Anti-diagonal wall of black pixels splits the image in two
        for i in range(5):
            c.buffer.setPixel(i, 4 - i, BLACK)

        r = floodFill(c, 0, 0, RED, connectivity=4)

        # Upper-left triangle (above the wall) = 10 pixels
        self.assertEqual(r.count, 10)
        self.assertEqual(pixel(c, 4, 4), WHITE)  # other side not filled
        self.assertEqual(pixel(c, 3, 3), WHITE)

    # 3. 8-connected crosses diagonal neighbours
    def test_eight_connected_fills_diagonal_pixels(self):
        # Two white pixels touching only at a corner, on a black background
        c = FakeProjectCanvas(4, 4)
        c.buffer.clear(BLACK)
        c.buffer.setPixel(1, 1, WHITE)
        c.buffer.setPixel(2, 2, WHITE)

        r4 = findFloodRegion(c.buffer.pixels, 1, 1, 0, CONNECTIVITY_4)
        self.assertEqual(r4.count, 1)

        r8 = floodFill(c, 1, 1, RED, connectivity=CONNECTIVITY_8)
        self.assertEqual(r8.count, 2)
        self.assertEqual(pixel(c, 1, 1), RED)
        self.assertEqual(pixel(c, 2, 2), RED)
        self.assertEqual(pixel(c, 0, 0), BLACK)

    def test_eight_connected_crosses_one_pixel_diagonal_wall(self):
        # The same 1-pixel anti-diagonal wall: 4-connected is blocked by it
        # (10 pixels), 8-connected slips through the diagonal (25 - 5 = 20)
        c = FakeProjectCanvas(5, 5)
        for i in range(5):
            c.buffer.setPixel(i, 4 - i, BLACK)

        r4 = findFloodRegion(c.buffer.pixels, 0, 0, 0, CONNECTIVITY_4)
        r8 = floodFill(c, 0, 0, RED, connectivity=CONNECTIVITY_8)

        self.assertEqual(r4.count, 10)
        self.assertEqual(r8.count, 20)
        self.assertEqual(pixel(c, 4, 4), RED)
        self.assertEqual(pixel(c, 2, 2), BLACK)    # wall itself untouched

    # 4. tolerance = 0 is an exact match
    def test_tolerance_zero_exact_match(self):
        c = FakeProjectCanvas(6, 1)
        c.buffer.setPixel(3, 0, (254, 255, 255))   # 1 level off white

        r = floodFill(c, 0, 0, RED, tolerance=0)

        self.assertEqual(r.count, 3)               # x = 0, 1, 2 only
        self.assertEqual(pixel(c, 3, 0), (254, 255, 255))
        self.assertEqual(pixel(c, 4, 0), WHITE)    # beyond the barrier

    # 5. non-zero tolerance
    def test_nonzero_tolerance(self):
        c = FakeProjectCanvas(6, 1)
        c.buffer.setPixel(3, 0, (250, 255, 255))   # distance 5 from white

        below = findFloodRegion(c.buffer.pixels, 0, 0, tolerance=4.9)
        exact = findFloodRegion(c.buffer.pixels, 0, 0, tolerance=5)
        self.assertEqual(below.count, 3)
        self.assertEqual(exact.count, 6)           # d <= tolerance is inclusive

        r = floodFill(c, 0, 0, RED, tolerance=5)
        self.assertEqual(r.count, 6)
        self.assertEqual(pixel(c, 3, 0), RED)

    def test_tolerance_uses_seed_color_not_neighbour(self):
        # Gradient 0, 3, 6, 9 ...: each step is 3 but seed distance grows
        c = FakeProjectCanvas(5, 1)
        for x in range(5):
            c.buffer.setPixel(x, 0, (3 * x, 3 * x, 3 * x))

        r = findFloodRegion(c.buffer.pixels, 0, 0, tolerance=7)
        # d(0, 3)=5.2 ok ; d(0, 6)=10.4 stops
        self.assertEqual(r.count, 2)

    def test_colorDistance(self):
        self.assertEqual(colorDistance((0, 0, 0), (3, 4, 0)), 5.0)
        self.assertAlmostEqual(colorDistance(BLACK, WHITE), 441.6729559, 5)
        self.assertEqual(colorDistance(RED, RED), 0.0)

    # 6. Seed outside the image
    def test_seed_outside_image(self):
        c = FakeProjectCanvas(10, 8)
        before = c.buffer.getImageCopy()

        for seed in [(-1, 0), (0, -1), (10, 0), (0, 8), (100, 100)]:
            r = floodFill(c, seed[0], seed[1], RED)
            self.assertFalse(r.success)
            self.assertEqual(r.count, 0)
            self.assertFalse(r.changed)
            self.assertEqual(r.mask.shape, (8, 10))
            self.assertFalse(r.mask.any())
            self.assertIsNone(r.seed)
            self.assertNotEqual(r.reason, "")

        self.assertTrue(np.array_equal(c.buffer.pixels, before))
        self.assertEqual(c.undo_stack, [])
        self.assertEqual(c.updated, 0)

    # 7. Seed pixel already has the fill colour
    def test_seed_matches_fill_color(self):
        c = FakeProjectCanvas(8, 8)
        before = c.buffer.getImageCopy()

        r = floodFill(c, 3, 3, WHITE)

        self.assertTrue(r.success)
        self.assertFalse(r.changed)
        self.assertEqual(r.count, 64)              # region is still reported
        self.assertTrue(np.array_equal(c.buffer.pixels, before))
        self.assertEqual(c.undo_stack, [])         # no pointless undo step
        self.assertEqual(c.updated, 0)

    def test_matching_fill_color_with_tolerance_still_fills_neighbours(self):
        c = FakeProjectCanvas(3, 1)
        c.buffer.setPixel(2, 0, (250, 255, 255))
        r = floodFill(c, 0, 0, WHITE, tolerance=10)
        self.assertTrue(r.changed)                 # pixel 2 becomes white
        self.assertEqual(pixel(c, 2, 0), WHITE)

    # 8. Region touching image boundaries
    def test_region_touching_boundaries(self):
        c = FakeProjectCanvas(10, 10)
        drawRect(c, 0, 0, 3, 3, BLACK)             # top-left corner block

        r = floodFill(c, 9, 9, RED)

        self.assertEqual(r.count, 100 - 16)
        self.assertTrue(r.touches_border)
        self.assertEqual(r.bounding_box, (0, 0, 9, 9))
        self.assertEqual(pixel(c, 0, 9), RED)
        self.assertEqual(pixel(c, 9, 0), RED)
        self.assertEqual(pixel(c, 0, 0), BLACK)

    def test_interior_region_does_not_touch_border(self):
        c = FakeProjectCanvas(12, 12)
        drawBox(c, 2, 2, 9, 9, BLACK)
        r = floodFill(c, 5, 5, RED)
        self.assertFalse(r.touches_border)

    def test_single_pixel_image_and_corner_seeds(self):
        c = FakeProjectCanvas(1, 1)
        r = floodFill(c, 0, 0, RED)
        self.assertEqual(r.count, 1)
        self.assertEqual(pixel(c, 0, 0), RED)

    # 9. Pixels outside the connected region stay unchanged
    def test_pixels_outside_region_unchanged(self):
        c = FakeProjectCanvas(20, 20)
        drawBox(c, 2, 2, 9, 9, BLACK)
        drawRect(c, 12, 12, 17, 17, WHITE)         # white, but not connected
        c.buffer.setPixel(15, 3, BLUE)
        before = c.buffer.getImageCopy()

        r = floodFill(c, 5, 5, RED)                # fill inside the box

        changed = np.any(c.buffer.pixels != before, axis=2)
        self.assertTrue(np.array_equal(changed, r.mask))
        self.assertEqual(r.count, 6 * 6)
        # same-coloured but disconnected area remains white
        self.assertEqual(pixel(c, 14, 14), WHITE)

    # 10. Count and mask dimensions
    def test_count_and_mask_dimensions(self):
        c = FakeProjectCanvas(30, 17)              # non-square on purpose
        drawBox(c, 5, 4, 14, 10, BLACK)

        r = floodFill(c, 8, 7, RED)

        self.assertIsInstance(r, FillResult)
        self.assertEqual(r.mask.shape, (17, 30))   # (height, width)
        self.assertEqual(r.mask.dtype, bool)
        self.assertEqual(r.count, int(r.mask.sum()))
        self.assertEqual(r.count, r.area)
        self.assertEqual(r.count, 8 * 5)
        self.assertTrue(r.mask[7, 8])              # mask[y, x]
        self.assertFalse(r.mask[0, 0])
        self.assertEqual(r.seed, (8, 7))
        self.assertEqual(r.seed_color, WHITE)
        self.assertEqual(r.fill_color, RED)
        self.assertEqual(r.connectivity, 4)

    # ---------------- Validation ----------------

    def test_invalid_tolerance(self):
        c = FakeProjectCanvas(4, 4)
        for bad in (-1, -0.001, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                floodFill(c, 0, 0, RED, tolerance=bad)
        for bad in ("5", None, True):
            with self.assertRaises(TypeError):
                floodFill(c, 0, 0, RED, tolerance=bad)

    def test_invalid_fill_color(self):
        c = FakeProjectCanvas(4, 4)
        before = c.buffer.getImageCopy()
        for bad in [(1, 2), (1, 2, 3, 4), (256, 0, 0), (-1, 0, 0), []]:
            with self.assertRaises(ValueError):
                floodFill(c, 0, 0, bad)
        for bad in [None, "red", 5, (1.5, 2, 3), ("a", 0, 0), (True, 0, 0)]:
            with self.assertRaises(TypeError):
                floodFill(c, 0, 0, bad)
        self.assertTrue(np.array_equal(c.buffer.pixels, before))

    def test_invalid_seed_coordinates(self):
        c = FakeProjectCanvas(4, 4)
        for bad in (1.5, "1", None, True):
            with self.assertRaises(TypeError):
                floodFill(c, bad, 0, RED)
            with self.assertRaises(TypeError):
                floodFill(c, 0, bad, RED)

    def test_invalid_connectivity(self):
        c = FakeProjectCanvas(4, 4)
        for bad in (0, 3, 6, "4", None):
            with self.assertRaises(ValueError):
                floodFill(c, 0, 0, RED, connectivity=bad)

    def test_invalid_image_and_canvas(self):
        for bad in (None,):
            with self.assertRaises(ValueError):
                findFloodRegion(bad, 0, 0)
        with self.assertRaises(ValueError):
            findFloodRegion(np.zeros((0, 5, 3), dtype=np.uint8), 0, 0)
        with self.assertRaises(ValueError):
            findFloodRegion(np.zeros((5, 0, 3), dtype=np.uint8), 0, 0)
        with self.assertRaises(ValueError):
            findFloodRegion(np.zeros((5, 5), dtype=np.uint8), 0, 0)
        with self.assertRaises(ValueError):
            findFloodRegion(np.zeros((5, 5, 3), dtype=np.float64), 0, 0)
        with self.assertRaises(TypeError):
            findFloodRegion([[1, 2, 3]], 0, 0)
        with self.assertRaises(TypeError):
            floodFill(object(), 0, 0, RED)
        with self.assertRaises(TypeError):
            floodFill(None, 0, 0, RED)

    def test_numpy_integer_inputs_accepted(self):
        c = FakeProjectCanvas(6, 6)
        r = floodFill(c, np.int64(2), np.int32(3), np.array(RED, dtype=np.uint8),
                      tolerance=np.float64(0))
        self.assertTrue(r.success)
        self.assertEqual(r.count, 36)

    # ---------------- Integration behaviour ----------------

    def test_undo_state_saved_once_and_display_refreshed(self):
        c = FakeProjectCanvas(10, 10)
        before = c.buffer.getImageCopy()

        floodFill(c, 0, 0, RED)

        self.assertEqual(len(c.undo_stack), 1)
        self.assertEqual(c.updated, 1)
        self.assertTrue(np.array_equal(c.undo_stack[0], before))

    def test_save_undo_and_update_display_can_be_disabled(self):
        c = FakeProjectCanvas(10, 10)
        floodFill(c, 0, 0, RED, save_undo=False, update_display=False)
        self.assertEqual(c.undo_stack, [])
        self.assertEqual(c.updated, 0)
        self.assertEqual(pixel(c, 5, 5), RED)

    def test_find_region_does_not_modify_image(self):
        c = FakeProjectCanvas(10, 10)
        drawBox(c, 1, 1, 8, 8, BLACK)
        before = c.buffer.getImageCopy()

        r = findFloodRegion(c.buffer.pixels, 4, 4)

        self.assertTrue(np.array_equal(c.buffer.pixels, before))
        self.assertEqual(r.count, 36)
        self.assertIsNone(r.fill_color)
        self.assertFalse(r.changed)

    def test_fill_does_not_depend_on_fill_color(self):
        # Filling with the colour of the surrounding wall must not leak
        c = FakeProjectCanvas(12, 12)
        drawBox(c, 2, 2, 9, 9, BLACK)
        r = floodFill(c, 5, 5, BLACK)
        self.assertEqual(r.count, 36)
        self.assertEqual(pixel(c, 0, 0), WHITE)

    def test_large_image_no_recursion_error(self):
        c = FakeProjectCanvas(600, 600)            # 360,000 connected pixels
        r = floodFill(c, 0, 0, RED)
        self.assertEqual(r.count, 600 * 600)
        self.assertTrue(r.mask.all())

    def test_snake_region_visits_each_pixel_once(self):
        # Long winding corridor: a worst case for a naive recursive fill
        c = FakeProjectCanvas(41, 41)
        c.buffer.clear(BLACK)
        for y in range(0, 41, 2):
            c.buffer.pixels[y, :] = WHITE
        for i, y in enumerate(range(1, 40, 2)):
            c.buffer.setPixel(40 if i % 2 == 0 else 0, y, WHITE)
        expected = int(np.all(c.buffer.pixels == WHITE, axis=2).sum())

        r = floodFill(c, 0, 0, RED)

        self.assertEqual(r.count, expected)
        self.assertEqual(int(np.all(c.buffer.pixels == RED, axis=2).sum()),
                         expected)

    def test_person8_can_use_mask_and_count(self):
        c = FakeProjectCanvas(20, 20)
        drawBox(c, 3, 3, 12, 12, BLACK)
        r = floodFill(c, 7, 7, RED)
        ys, xs = np.nonzero(r.mask)
        # area, centroid and extent are all derivable from the result
        self.assertEqual(r.count, len(xs))
        self.assertEqual((xs.mean(), ys.mean()), (7.5, 7.5))
        self.assertEqual(r.bounding_box, (4, 4, 11, 11))


class TestWithRealCanvas(unittest.TestCase):
    """Runs against the real Canvas when pygame is installed."""

    def test_real_canvas(self):
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        try:
            import pygame  # noqa: F401
            from canvas import Canvas
        except Exception as error:
            self.skipTest(f"pygame/Canvas not available: {error}")

        canvas = Canvas(30, 20)
        drawBox(canvas, 5, 5, 14, 12, BLACK)

        result = floodFill(canvas, 8, 8, RED)

        self.assertEqual(result.count, 8 * 6)
        self.assertEqual(tuple(canvas.getPixel(8, 8)), RED)
        self.assertEqual(len(canvas.undo_stack), 1)
        canvas.undo()
        self.assertEqual(tuple(canvas.getPixel(8, 8)), WHITE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
