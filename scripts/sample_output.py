"""Shared output helper for synthetic sample-image generators."""

from pathlib import Path


SAMPLE_IMAGE_DIRECTORY = Path(__file__).resolve().parents[1] / "sample_images"


def save_sample(image, filename):
    """Save a generated image into the repository's sample-image folder."""
    SAMPLE_IMAGE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    destination = SAMPLE_IMAGE_DIRECTORY / filename
    image.save(destination)
    print(f"Saved: {destination}")
    return destination
