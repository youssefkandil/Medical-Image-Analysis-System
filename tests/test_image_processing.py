import os
import tempfile
import unittest

import numpy as np

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
try:
    import pygame
    from processing.image_processing import grayscaleToRGB, loadMedicalImage, toGrayscale
except ModuleNotFoundError:
    pygame = None


@unittest.skipIf(pygame is None, "Pygame is not installed")
class TestImageProcessing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_load_png_and_jpg(self):
        with tempfile.TemporaryDirectory() as directory:
            surface = pygame.Surface((8, 5))
            surface.fill((90, 120, 160))
            for extension in ("png", "jpg"):
                path = os.path.join(directory, f"sample.{extension}")
                pygame.image.save(surface, path)
                image = loadMedicalImage(path)
                self.assertEqual(image.shape, (5, 8, 3))
                self.assertEqual(image.dtype, np.uint8)

    def test_grayscale_conversion_and_rgb_expansion(self):
        image = np.array([[[255, 0, 0], [0, 255, 0]]], dtype=np.uint8)
        gray = toGrayscale(image)
        self.assertEqual(gray.shape, (1, 2))
        self.assertEqual(gray.tolist(), [[76, 150]])
        rgb = grayscaleToRGB(gray)
        self.assertEqual(rgb.shape, (1, 2, 3))
        self.assertTrue(np.array_equal(rgb[0, 0], [76, 76, 76]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
