
import unittest
from types import SimpleNamespace
from analysis.measurements import _extract_foreground
from analysis.measurements import _validate_connectivity
from analysis.measurements import _validate_non_negative
import numpy as np

from analysis.measurements import (
    calculate_area,
    calculate_area_percentage,
    calculate_diameter
)


class TestCalculateArea(unittest.TestCase):

    def test_successful_fill(self):
        result = SimpleNamespace(success=True, count=150)

        self.assertEqual(calculate_area(result), 150)

    def test_failed_fill(self):
        result = SimpleNamespace(success=False, count=0)

        self.assertEqual(calculate_area(result), 0)


class TestCalculateAreaPercentage(unittest.TestCase):

    def test_successful_fill(self):
        result = SimpleNamespace(success=True, count=25)
        image = np.zeros((10, 10, 3), dtype=np.uint8)

        self.assertEqual(
            calculate_area_percentage(result, image),
            25.0
        )

    def test_failed_fill(self):
        result = SimpleNamespace(success=False, count=25)
        image = np.zeros((10, 10, 3), dtype=np.uint8)

        self.assertEqual(
            calculate_area_percentage(result, image),
            0.0
        )

    def test_empty_image(self):
        result = SimpleNamespace(success=True, count=10)
        image = np.zeros((0, 10, 3), dtype=np.uint8)

        self.assertEqual(
            calculate_area_percentage(result, image),
            0.0
        )

    def test_invalid_image_dimensions(self):
        result = SimpleNamespace(success=True, count=10)
        image = np.array([1, 2, 3])

        with self.assertRaises(ValueError):
            calculate_area_percentage(result, image)


class TestCalculateDiameter(unittest.TestCase):

    def test_horizontal_distance(self):
        self.assertEqual(
            calculate_diameter((0, 0), (5, 0)),
            5.0
        )

    def test_vertical_distance(self):
        self.assertEqual(
            calculate_diameter((0, 0), (0, 7)),
            7.0
        )

    def test_diagonal_distance(self):
        self.assertEqual(
            calculate_diameter((0, 0), (3, 4)),
            5.0
        )

    def test_same_point(self):
        self.assertEqual(
            calculate_diameter((4, 4), (4, 4)),
            0.0
        )


if __name__ == "__main__":
    unittest.main()

class TestExtractForeground(unittest.TestCase):

    def test_valid_rgb_image(self):
        image = np.full((10, 10, 3), 255, dtype=np.uint8)
        image[3:7, 3:7] = [100, 0, 100]

        result = _extract_foreground(image)

        self.assertEqual(result.shape, (10, 10))
        self.assertEqual(result.dtype, np.bool_)
        self.assertEqual(np.count_nonzero(result), 16)

    def test_invalid_grayscale_image(self):
        image = np.zeros((10, 10), dtype=np.uint8)

        with self.assertRaises(ValueError):
            _extract_foreground(image)

    def test_invalid_number_of_channels(self):
        image = np.zeros((10, 10, 4), dtype=np.uint8)

        with self.assertRaises(ValueError):
            _extract_foreground(image)

    def test_invalid_image_dtype(self):
        image = np.zeros((10, 10, 3), dtype=np.float32)

        with self.assertRaises(ValueError):
            _extract_foreground(image)

    def test_negative_background_tolerance(self):
        image = np.zeros((10, 10, 3), dtype=np.uint8)

        with self.assertRaises(ValueError):
            _extract_foreground(image, background_tolerance=-1)

    def test_boolean_background_tolerance(self):
        image = np.zeros((10, 10, 3), dtype=np.uint8)

        with self.assertRaises(ValueError):
            _extract_foreground(image, background_tolerance=True)

    def test_empty_image(self):
        image = np.zeros((0, 10, 3), dtype=np.uint8)

        result = _extract_foreground(image)

        self.assertEqual(result.shape, (0, 10))
        self.assertEqual(result.dtype, np.bool_)

class TestValidateConnectivity(unittest.TestCase):

    def test_valid_four_connectivity(self):
        self.assertIsNone(_validate_connectivity(4))

    def test_valid_eight_connectivity(self):
        self.assertIsNone(_validate_connectivity(8))

    def test_invalid_connectivity(self):
        for value in [5, 6, 0, -1, 4.5, "8", True]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    _validate_connectivity(value)

class TestValidateNonNegative(unittest.TestCase):

    def test_valid_zero(self):
        self.assertIsNone(_validate_non_negative(0, "Value"))

    def test_valid_positive_integer(self):
        self.assertIsNone(_validate_non_negative(10, "Value"))

    def test_valid_positive_float(self):
        self.assertIsNone(_validate_non_negative(2.5, "Value"))

    def test_invalid_values(self):
        invalid_values = [-1, -2.5, True, "10", float("inf"), float("-inf"), float("nan")]

        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    _validate_non_negative(value, "Value")
