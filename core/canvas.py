import math

import pygame
from .pixel_buffer import PixelBuffer


class Canvas:

    def __init__(self, width, height):

        self.width = width
        self.height = height

        self.buffer = PixelBuffer(width, height)

        # Original image
        self.original_image = self.buffer.getImageCopy()

        # Zoom settings
        self.zoom = 1.0
        self.min_zoom = 0.5
        self.max_zoom = 1.25
        self.zoom_step = 0.25

        # Grid settings
        self.show_grid = True
        self.grid_size = 25

        # Undo and Redo
        self.undo_stack = []
        self.redo_stack = []

        self.updateSurface()

    # Update displayed image
    def updateSurface(self):

        self.width, self.height = self.buffer.getDimensions()
        self.surface = pygame.surfarray.make_surface(
            self.buffer.pixels.swapaxes(0, 1)
        )

        scaled_width = max(1, round(self.width * self.zoom))
        scaled_height = max(1, round(self.height * self.zoom))

        self.display_surface = pygame.transform.scale(
            self.surface,
            (scaled_width, scaled_height)
        )

    # Set pixel
    def setPixel(self, x, y, color):

        self.buffer.setPixel(x, y, color)

    # Get pixel
    def getPixel(self, x, y):

        return self.buffer.getPixel(x, y)

    # Check boundaries
    def isInside(self, x, y):

        return self.buffer.isInside(x, y)

    # Save state before modification
    def saveState(self):

        self.undo_stack.append(
            self.buffer.getImageCopy()
        )

        self.redo_stack.clear()

        # Limit history size
        if len(self.undo_stack) > 30:
            self.undo_stack.pop(0)

    # Undo
    def undo(self):

        if self.undo_stack:

            self.redo_stack.append(
                self.buffer.getImageCopy()
            )

            previous_image = self.undo_stack.pop()

            self.buffer.restoreImage(previous_image)

            self.updateSurface()

    # Redo
    def redo(self):

        if self.redo_stack:

            self.undo_stack.append(
                self.buffer.getImageCopy()
            )

            next_image = self.redo_stack.pop()

            self.buffer.restoreImage(next_image)

            self.updateSurface()

    # Reset to original image
    def reset(self):

        self.saveState()

        self.buffer.restoreImage(self.original_image)

        self.updateSurface()

    # Set original image
    def setOriginalImage(self, image):

        self.buffer.restoreImage(image)
        self.width = self.buffer.width
        self.height = self.buffer.height

        self.original_image = self.buffer.getImageCopy()

        self.undo_stack.clear()
        self.redo_stack.clear()

        self.updateSurface()

    # Clear canvas
    def clear(self):

        self.saveState()

        self.buffer.clear()

        self.updateSurface()

    # Zoom In
    def zoomIn(self):

        self.zoom = min(
            self.zoom + self.zoom_step,
            self.max_zoom
        )

        self.updateSurface()

    # Zoom Out
    def zoomOut(self):

        self.zoom = max(
            self.zoom - self.zoom_step,
            self.min_zoom
        )

        self.updateSurface()

    # Convert screen coordinates to image coordinates
    def screenToCanvas(self, mouseX, mouseY, canvasX, canvasY):

        offset_x = mouseX - canvasX
        offset_y = mouseY - canvasY
        display_width, display_height = self.display_surface.get_size()

        # Reject screen positions before rounding so a click just outside
        # the image cannot be pulled back onto its first row or column.
        if not (0 <= offset_x < display_width and 0 <= offset_y < display_height):
            return None

        # Use the actual integer display size, not only the requested zoom
        # ratio. pygame scales surfaces to rounded pixel dimensions.
        x = math.floor((offset_x + 0.5) * self.width / display_width)
        y = math.floor((offset_y + 0.5) * self.height / display_height)

        if self.isInside(x, y):
            return x, y

        return None

    # Draw line between two points
    def drawLine(self, x1, y1, x2, y2, color):

        dx = x2 - x1
        dy = y2 - y1

        steps = max(abs(dx), abs(dy))

        if steps == 0:

            self.setPixel(x1, y1, color)
            return

        x_increment = dx / steps
        y_increment = dy / steps

        x = x1
        y = y1

        for i in range(steps + 1):

            self.setPixel(
                round(x),
                round(y),
                color
            )

            x += x_increment
            y += y_increment

    # Draw grid overlay
    def drawGrid(self, screen, canvasX, canvasY):

        if not self.show_grid:
            return

        grid_color = (190, 190, 190)

        spacing = self.grid_size * self.zoom

        # Vertical lines
        for x in range(self.grid_size, self.width, self.grid_size):

            position = canvasX + round(x * self.zoom)

            pygame.draw.line(
                screen,
                grid_color,
                (position, canvasY),
                (
                    position,
                    canvasY + round(self.height * self.zoom)
                ),
                1
            )

        # Horizontal lines
        for y in range(self.grid_size, self.height, self.grid_size):

            position = canvasY + round(y * self.zoom)

            pygame.draw.line(
                screen,
                grid_color,
                (canvasX, position),
                (
                    canvasX + round(self.width * self.zoom),
                    position
                ),
                1
            )
