import math


# Plot the 8 symmetric points of the circle
def plotCirclePoints(canvas, cx, cy, x, y, color):

    points = [
        (cx + x, cy + y), (cx - x, cy + y),
        (cx + x, cy - y), (cx - x, cy - y),
        (cx + y, cy + x), (cx - y, cy + x),
        (cx + y, cy - x), (cx - y, cy - x),
    ]

    for px, py in points:

        if canvas.isInside(px, py):
            canvas.setPixel(px, py, color)


# Midpoint Circle Algorithm
def drawCircle(canvas, cx, cy, r, color):

    if r < 0:
        return

    x = 0
    y = r

    # Decision parameter
    d = 1 - r

    plotCirclePoints(canvas, cx, cy, x, y, color)

    while x < y:

        x += 1

        if d < 0:
            d += 2 * x + 1
        else:
            y -= 1
            d += 2 * (x - y) + 1

        plotCirclePoints(canvas, cx, cy, x, y, color)


# Radius from the center and a point on the edge
def getRadius(cx, cy, px, py):

    return round(math.hypot(px - cx, py - cy))


# Diameter
def circleDiameter(r):

    return 2 * r


# Area
def circleArea(r):

    return math.pi * r * r


# Circumference
def circleCircumference(r):

    return 2 * math.pi * r
