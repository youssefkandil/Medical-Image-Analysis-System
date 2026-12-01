"""Medical-image loading and pixel preparation helpers.

Images returned by this module use NumPy's (height, width, channels) layout,
with RGB channel order and uint8 values from 0 to 255. The functions keep
the pixel data independent of the Pygame display so segmentation algorithms
can work directly on the same array.
"""

from pathlib import Path

import numpy as np
import pygame


SUPPORTED_IMAGE_FORMATS = {".png", ".jpg", ".jpeg", ".bmp"}


def _as_rgb_image(image):
    """Validate an image array and return an RGB uint8 copy."""
    array = np.asarray(image)

    if array.ndim == 2:
        array = np.repeat(array[:, :, None], 3, axis=2)
    elif array.ndim == 3 and array.shape[2] == 1:
        array = np.repeat(array, 3, axis=2)
    elif array.ndim == 3 and array.shape[2] == 4:
        # Composite transparent pixels against white, as medical viewers
        # typically do when displaying images without an alpha channel.
        rgba = array.astype(np.float64)
        alpha = rgba[:, :, 3:4] / 255.0
        array = rgba[:, :, :3] * alpha + 255.0 * (1.0 - alpha)
    elif array.ndim != 3 or array.shape[2] != 3:
        raise ValueError("image must have shape (H, W), (H, W, 1/3/4)")

    if array.shape[0] == 0 or array.shape[1] == 0:
        raise ValueError("image dimensions must be positive")

    if not np.issubdtype(array.dtype, np.number):
        raise TypeError("image pixels must be numeric")
    if not np.all(np.isfinite(array)):
        raise ValueError("image contains NaN or infinity")

    return np.clip(np.floor(array + 0.5), 0, 255).astype(np.uint8, copy=True)


def loadMedicalImage(path):
    """Load a PNG, JPG/JPEG, or BMP file as an ``(H, W, 3)`` RGB array.

    Pygame decodes the file; the returned NumPy array is a standalone copy,
    so callers may safely edit it without changing the loaded surface.
    """
    image_path = Path(path).expanduser()
    if image_path.suffix.lower() not in SUPPORTED_IMAGE_FORMATS:
        formats = ", ".join(sorted(SUPPORTED_IMAGE_FORMATS))
        raise ValueError(f"unsupported image format; expected one of: {formats}")
    if not image_path.is_file():
        raise FileNotFoundError(f"image file not found: {image_path}")

    try:
        surface = pygame.image.load(str(image_path))
    except pygame.error as error:
        raise ValueError(f"could not decode image: {image_path}") from error

    width, height = surface.get_size()
    rgba = np.frombuffer(
        pygame.image.tobytes(surface, "RGBA"), dtype=np.uint8
    ).reshape(height, width, 4)
    return _as_rgb_image(rgba)


def toGrayscale(image):
    """Convert grayscale, RGB, or RGBA pixels to uint8 grayscale.

    RGB luminance is computed as ``0.299 R + 0.587 G + 0.114 B``. This
    matches human brightness perception better than taking a simple mean.
    The input array is never modified.
    """
    rgb = _as_rgb_image(image).astype(np.float64)
    gray = (
        0.299 * rgb[:, :, 0]
        + 0.587 * rgb[:, :, 1]
        + 0.114 * rgb[:, :, 2]
    )
    return np.clip(np.floor(gray + 0.5), 0, 255).astype(np.uint8)


def grayscaleToRGB(image):
    """Expand a 2D grayscale image to an RGB array for the Canvas."""
    gray = np.asarray(image)
    if gray.ndim != 2:
        raise ValueError("grayscale image must have shape (H, W)")
    if gray.size == 0 or not np.issubdtype(gray.dtype, np.number):
        raise ValueError("grayscale image must contain numeric pixels")
    if not np.all(np.isfinite(gray)):
        raise ValueError("image contains NaN or infinity")
    gray = np.clip(np.floor(gray + 0.5), 0, 255).astype(np.uint8)
    return np.repeat(gray[:, :, None], 3, axis=2)


def loadImageIntoCanvas(canvas, path):
    """Load an image, install it as the Canvas's original image, and return it.

    The Canvas dimensions become the image dimensions. Its undo history is
    cleared because a newly opened file starts a new editing session.
    """
    image = loadMedicalImage(path)
    canvas.setOriginalImage(image)
    return image
