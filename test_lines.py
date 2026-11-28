
from algorithms.line_algorithms import drawDDA, drawBresenham


class TestCanvas:
    def __init__(self):
        self.pixels = set()

    def setPixel(self, x, y, color):
        self.pixels.add((x, y))


def test_line(algorithm, start, end):
    canvas = TestCanvas()

    algorithm(
        canvas,
        start[0], start[1],
        end[0], end[1],
        (255, 0, 0)
    )

    print(f"Start: {start}, End: {end}")
    print(f"Pixels: {sorted(canvas.pixels)}")
    print(f"Pixel count: {len(canvas.pixels)}")
    print("-" * 40)


# DDA tests
test_line(drawDDA, (2, 3), (8, 6))
test_line(drawDDA, (2, 8), (8, 2))
test_line(drawDDA, (4, 1), (4, 8))

# Bresenham tests
test_line(drawBresenham, (2, 3), (8, 6))
test_line(drawBresenham, (2, 8), (8, 2))
test_line(drawBresenham, (4, 1), (4, 8))

# Additional tests: horizontal, steep slopes, reversed direction, and one point
test_line(drawDDA, (2, 4), (8, 4))
test_line(drawDDA, (2, 2), (5, 8))
test_line(drawDDA, (8, 6), (2, 3))
test_line(drawDDA, (4, 4), (4, 4))

test_line(drawBresenham, (2, 4), (8, 4))
test_line(drawBresenham, (2, 2), (5, 8))
test_line(drawBresenham, (8, 6), (2, 3))
test_line(drawBresenham, (4, 4), (4, 4))