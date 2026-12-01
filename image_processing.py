"""Load medical images and prepare their pixel data."""

from pathlib import Path

import numpy as np
import pygame


SUPPORTED_IMAGE_FORMATS = {".png", ".jpg", ".jpeg", ".bmp"}


def _as_rgb_image(image):
    """Return a validated RGB uint8 copy of an image array."""
    array = np.asarray(image)

    if array.ndim == 2:
        array = np.repeat(array[:, :, None], 3, axis=2)
    elif array.ndim == 3 and array.shape[2] == 1:
        array = np.repeat(array, 3, axis=2)
    elif array.ndim == 3 and array.shape[2] == 4:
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
    """Load a PNG, JPG/JPEG, or BMP file as an RGB NumPy array."""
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
    """Convert a grayscale, RGB, or RGBA image to uint8 grayscale."""
    rgb = _as_rgb_image(image).astype(np.float64)
    gray = (
        0.299 * rgb[:, :, 0]
        + 0.587 * rgb[:, :, 1]
        + 0.114 * rgb[:, :, 2]
    )
    return np.clip(np.floor(gray + 0.5), 0, 255).astype(np.uint8)


def grayscaleToRGB(image):
    """Expand a grayscale image to three RGB channels."""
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
    """Load an image into a Canvas and return its RGB array."""
    image = loadMedicalImage(path)
    canvas.setOriginalImage(image)
    return image
