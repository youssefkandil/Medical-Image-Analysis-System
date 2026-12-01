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

        image = np.asarray(image)

        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("image must have shape (height, width, 3)")
        if image.dtype != np.uint8:
            raise ValueError("image must use uint8 RGB values")

        height, width = image.shape[:2]
        if height == 0 or width == 0:
            raise ValueError("image dimensions must be positive")

        if image.shape != self.pixels.shape:
            self.width = width
            self.height = height
            self.pixels = image.copy()
        else:
            self.pixels[:] = image
