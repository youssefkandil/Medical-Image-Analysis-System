import numpy as np


class PixelBuffer:

    def __init__(self, width, height):

        self.width = width
        self.height = height

        # Create white RGB image
        self.pixels = np.full(
            (height, width, 3),
            255,
            dtype=np.uint8
        )

    # Set pixel color
    def setPixel(self, x, y, color):

        if self.isInside(x, y):
            self.pixels[y, x] = color

    # Get pixel color
    def getPixel(self, x, y):

        if self.isInside(x, y):
            return self.pixels[y, x].copy()

        return None

    # Check image boundaries
    def isInside(self, x, y):

        return (
            0 <= x < self.width and
            0 <= y < self.height
        )

    # Clear image
    def clear(self, color=(255, 255, 255)):

        self.pixels[:] = color

    # Get image dimensions
    def getDimensions(self):

        return self.width, self.height

    # Return a copy of the pixel matrix
    def getImageCopy(self):

        return self.pixels.copy()

    # Restore pixel matrix
    def restoreImage(self, image):

        if image.shape == self.pixels.shape:
            self.pixels[:] = image