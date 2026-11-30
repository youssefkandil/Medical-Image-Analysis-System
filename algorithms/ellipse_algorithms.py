
# Plot the 4 symmetric points of the ellipse
def plotEllipsePoints(canvas, cx, cy, x, y, color):

    points = [
        (cx + x, cy + y),
        (cx - x, cy + y),
        (cx + x, cy - y),
        (cx - x, cy - y)
    ]

    for px, py in points:
        if canvas.isInside(px, py):
            canvas.setPixel(px, py, color)


# Midpoint Ellipse Algorithm
def drawEllipse(canvas, cx, cy, rx, ry, color):

    if rx <= 0 or ry <= 0:
        return

    x = 0
    y = ry

    rx2 = rx * rx
    ry2 = ry * ry

    dx = 2 * ry2 * x
    dy = 2 * rx2 * y

    # Region 1 decision parameter
    p1 = ry2 - (rx2 * ry) + (0.25 * rx2)

    # Region 1
    while dx < dy:

        plotEllipsePoints(canvas, cx, cy, x, y, color)

        x += 1
        dx += 2 * ry2

        if p1 < 0:
            p1 += ry2 + dx
        else:
            y -= 1
            dy -= 2 * rx2
            p1 += ry2 + dx - dy

    # Region 2 decision parameter
    p2 = (
        ry2 * (x + 0.5) * (x + 0.5)
        + rx2 * (y - 1) * (y - 1)
        - rx2 * ry2
    )

    # Region 2
    while y >= 0:

        plotEllipsePoints(canvas, cx, cy, x, y, color)

        y -= 1
        dy -= 2 * rx2

        if p2 > 0:
            p2 += rx2 - dy
        else:
            x += 1
            dx += 2 * ry2
            p2 += rx2 - dy + dx


# Bresenham Line Algorithm
# Tie-break conditions match the proposal's example
def _drawLineBresenham(canvas, x1, y1, x2, y2, color):

    dx = abs(x2 - x1)
    dy = abs(y2 - y1)

    sx = 1 if x1 < x2 else -1
    sy = 1 if y1 < y2 else -1

    error = dx - dy

    while True:

        if canvas.isInside(x1, y1):
            canvas.setPixel(x1, y1, color)

        if x1 == x2 and y1 == y2:
            break

        e2 = 2 * error

        if e2 >= -dy:
            error -= dy
            x1 += sx

        if e2 <= dx:
            error += dx
            y1 += sy


# Rhombus using Bresenham Line Algorithm
def drawRhombus(canvas, cx, cy, rx, ry, color):

    if rx <= 0 or ry <= 0:
        return

    # Four vertices
    top = (cx, cy - ry)
    right = (cx + rx, cy)
    bottom = (cx, cy + ry)
    left = (cx - rx, cy)

    # Draw the four sides
    _drawLineBresenham(
        canvas, top[0], top[1],
        right[0], right[1], color
    )

    _drawLineBresenham(
        canvas, right[0], right[1],
        bottom[0], bottom[1], color
    )

    _drawLineBresenham(
        canvas, bottom[0], bottom[1],
        left[0], left[1], color
    )

    _drawLineBresenham(
        canvas, left[0], left[1],
        top[0], top[1], color
    )

