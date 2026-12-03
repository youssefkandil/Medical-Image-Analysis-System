import math
from algorithms.circle_algorithms import *


class FakeCanvas:

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.pixels = set()

    def isInside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def setPixel(self, x, y, color):
        self.pixels.add((x, y))


def test_radius_error():
    c = FakeCanvas(200, 200)
    for r in [1, 2, 5, 10, 37, 80]:
        c.pixels.clear()
        drawCircle(c, 100, 100, r, (255, 0, 0))
        for x, y in c.pixels:
            assert abs(math.hypot(x - 100, y - 100) - r) < 0.75


def test_symmetry():
    c = FakeCanvas(200, 200)
    drawCircle(c, 100, 100, 30, (0, 0, 0))
    for x, y in c.pixels:
        assert (200 - x, y) in c.pixels
        assert (x, 200 - y) in c.pixels


def test_zero_radius():
    c = FakeCanvas(50, 50)
    drawCircle(c, 10, 10, 0, (0, 0, 0))
    assert c.pixels == {(10, 10)}


def test_outside_clipped():
    c = FakeCanvas(50, 50)
    drawCircle(c, 0, 0, 20, (0, 0, 0))
    assert all(0 <= x < 50 and 0 <= y < 50 for x, y in c.pixels)


def test_measures():
    assert circleDiameter(5) == 10
    assert abs(circleArea(10) - 314.159) < 0.01
    assert abs(circleCircumference(10) - 62.831) < 0.01
    assert getRadius(0, 0, 3, 4) == 5


if __name__ == "__main__":
    for f in [test_radius_error, test_symmetry, test_zero_radius,
              test_outside_clipped, test_measures]:
        f()
    print("ALL OK")
