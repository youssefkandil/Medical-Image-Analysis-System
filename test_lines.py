
import unittest

from algorithms.line_algorithms import drawDDA, drawBresenham


class TestCanvas:
    """A simple canvas used to collect drawn pixels."""

    def __init__(self):
        self.pixels = set()

    def setPixel(self, x, y, color):
        self.pixels.add((x, y))


class TestLineAlgorithms(unittest.TestCase):

    def check_line_properties(self, algorithm, start, end):
        """Check endpoints, pixel count, and uniqueness."""
        canvas = TestCanvas()

        algorithm(
            canvas,
            start[0], start[1],
            end[0], end[1],
            (255, 0, 0)
        )

        dx = abs(end[0] - start[0])
        dy = abs(end[1] - start[1])
        expected_count = max(dx, dy) + 1

        self.assertIn(start, canvas.pixels)
        self.assertIn(end, canvas.pixels)
        self.assertEqual(len(canvas.pixels), expected_count)

        return canvas.pixels

    # ---------------- DDA Tests ----------------

    def test_dda_expected_pixels(self):
        canvas = TestCanvas()

        drawDDA(canvas, 2, 3, 8, 6, (255, 0, 0))

        expected = {
            (2, 3),
            (3, 4),
            (4, 4),
            (5, 5),
            (6, 5),
            (7, 6),
            (8, 6)
        }

        self.assertEqual(canvas.pixels, expected)

    def test_dda_negative_slope(self):
        self.check_line_properties(drawDDA, (2, 8), (8, 2))

    def test_dda_vertical_line(self):
        self.check_line_properties(drawDDA, (4, 1), (4, 8))

    def test_dda_horizontal_line(self):
        self.check_line_properties(drawDDA, (2, 4), (8, 4))

    def test_dda_steep_slope(self):
        self.check_line_properties(drawDDA, (2, 2), (5, 8))

    def test_dda_reversed_direction(self):
        self.check_line_properties(drawDDA, (8, 6), (2, 3))

    def test_dda_single_point(self):
        pixels = self.check_line_properties(drawDDA, (4, 4), (4, 4))
        self.assertEqual(pixels, {(4, 4)})

    # ---------------- Bresenham Tests ----------------

    def test_bresenham_expected_pixels(self):
        canvas = TestCanvas()

        drawBresenham(canvas, 2, 3, 8, 6, (255, 0, 0))

        expected = {
            (2, 3),
            (3, 4),
            (4, 4),
            (5, 5),
            (6, 5),
            (7, 6),
            (8, 6)
        }

        self.assertEqual(canvas.pixels, expected)

    def test_bresenham_negative_slope(self):
        self.check_line_properties(drawBresenham, (2, 8), (8, 2))

    def test_bresenham_vertical_line(self):
        self.check_line_properties(drawBresenham, (4, 1), (4, 8))

    def test_bresenham_horizontal_line(self):
        self.check_line_properties(drawBresenham, (2, 4), (8, 4))

    def test_bresenham_steep_slope(self):
        self.check_line_properties(drawBresenham, (2, 2), (5, 8))

    def test_bresenham_reversed_direction(self):
        self.check_line_properties(drawBresenham, (8, 6), (2, 3))

    def test_bresenham_single_point(self):
        pixels = self.check_line_properties(
            drawBresenham, (4, 4), (4, 4)
        )
        self.assertEqual(pixels, {(4, 4)})


if __name__ == "__main__":
    unittest.main(verbosity=2)
4, 4))
