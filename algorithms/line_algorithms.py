import math

def drawDDA(canvas, x1, y1, x2, y2, color):
    """
    Draw a line using the DDA algorithm.

    canvas: Canvas object
    x1, y1: Starting point
    x2, y2: Ending point
    color: RGB color tuple
    """

    dx = x2 - x1
    dy = y2 - y1

    steps = max(abs(dx), abs(dy))

    # Special case: start and end are the same point
    if steps == 0:
        canvas.setPixel(x1, y1, color)
        return

    x_increment = dx / steps
    y_increment = dy / steps

    x = x1
    y = y1

    for _ in range(steps + 1):

        canvas.setPixel(
            math.floor(x + 0.5),
            math.floor(y + 0.5),
            color
        )

        x += x_increment
        y += y_increment


def drawBresenham(canvas, x1, y1, x2, y2, color):
    """
    Draw a line using Bresenham's Line Algorithm.

    Supports all line directions and slopes.
    Uses integer calculations only.
    """

    dx = abs(x2 - x1)
    dy = abs(y2 - y1)

    # Direction of movement
    sx = 1 if x1 < x2 else -1
    sy = 1 if y1 < y2 else -1

    # Initial decision parameter
    error = dx - dy

    x = x1
    y = y1

    while True:

        # Draw current pixel
        canvas.setPixel(x, y, color)

        # Stop after drawing the ending point
        if x == x2 and y == y2:
            break

        e2 = 2 * error

        # Move in the x direction
        if e2 > -dy:
            error -= dy
            x += sx

        # Move in the y direction
        if e2 <= dx:
            error += dx
            y += sy
