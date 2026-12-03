
import unittest
from pathlib import Path
import numpy as np
from PIL import Image

from analysis.measurements import count_cells


class TestCountCells(unittest.TestCase):

    def check_image(self, filename, expected_count, expected_areas):
        image_path = Path(__file__).resolve().parents[1] / "sample_images" / filename

        self.assertTrue(
            image_path.exists(),
            f"Test image not found: {filename}"
        )

        image = np.asarray(
            Image.open(image_path).convert("RGB")
        )

        result = count_cells(image)

        self.assertEqual(
            result["cell_count"],
            expected_count,
            f"Incorrect cell count for {filename}"
        )

        self.assertEqual(
            result["cell_areas"],
            expected_areas,
            f"Incorrect cell areas for {filename}"
        )

    def test_single_cell(self):
        self.check_image(
            "test_single_cell.png",
            1,
            [5145]
        )

    def test_separate_cells(self):
        self.check_image(
            "test_cells.png",
            5,
            [4511, 2025, 2025, 2025, 1012]
        )

    def test_multicolor_cells(self):
        self.check_image(
            "test_multicolor_cells.png",
            3,
            [5145, 5420, 3941]
        )

    def test_two_touching_cells(self):
        self.check_image(
            "test_touching_cells.png",
            2,
            [3697, 3697]
        )

    def test_three_touching_cells(self):
        self.check_image(
            "test_three_touching_cells.png",
            3,
            [3697, 3453, 3697]
        )

    def test_irregular_touching_cells(self):
        self.check_image(
            "test_irregular_touching_cells.png",
            3,
            [5062, 3775, 3138]
        )

    def test_varied_touching_cells(self):
        self.check_image(
            "test_varied_touching_cells.png",
            3,
            [6495, 3688, 2642]
        )

    def test_three_touching_sizes(self):
        self.check_image(
            "test_three_touching_sizes.png",
            3,
            [6293, 3671, 1097]
        )

    def test_corner_cell(self):
        self.check_image(
            "test_corner_cell.png",
            1,
            [6561]
        )

    def test_empty_image(self):
        self.check_image(
            "test_empty.png",
            0,
            []
        )


if __name__ == "__main__":
    unittest.main()


class TestCountCellsValidation(unittest.TestCase):

    def test_invalid_grayscale_image(self):
        image = np.zeros((100, 100), dtype=np.uint8)

        with self.assertRaises(ValueError):
            count_cells(image)

    def test_invalid_number_of_channels(self):
        image = np.zeros((100, 100, 4), dtype=np.uint8)

        with self.assertRaises(ValueError):
            count_cells(image)

    def test_invalid_image_dtypet(self):
        image = np.zeros((100, 100, 3), dtype=np.float32)

        with self.assertRaises(ValueError):
            count_cells(image)

    def test_invalid_connectivity(self):
        image = np.full((100, 100, 3), 255, dtype=np.uint8)

        for value in [5, 0, -1, 4.5, True]:
            with self.subTest(connectivity=value):
                with self.assertRaises(ValueError):
                    count_cells(image, connectivity=value)

    def test_valid_connectivity_values(self):
        image = np.full((100, 100, 3), 255, dtype=np.uint8)

        for value in [4, 8]:
            with self.subTest(connectivity=value):
                result = count_cells(image, connectivity=value)

                self.assertEqual(result["cell_count"], 0)
                self.assertEqual(result["cell_areas"], [])


    def test_invalid_min_cell_area(self):
        image = np.full((100, 100, 3), 255, dtype=np.uint8)

        for value in [-1, -2.5, True, float("inf"), float("nan")]:
            with self.subTest(min_cell_area=value):
                with self.assertRaises(ValueError):
                    count_cells(image, min_cell_area=value)

    def test_valid_min_cell_area(self):
        image = np.full((100, 100, 3), 255, dtype=np.uint8)

        for value in [0, 1, 20, 2.5]:
            with self.subTest(min_cell_area=value):
                result = count_cells(image, min_cell_area=value)

                self.assertEqual(result["cell_count"], 0)
                self.assertEqual(result["cell_areas"], [])


    def test_invalid_background_tolerance(self):
        image = np.full((100, 100, 3), 255, dtype=np.uint8)

        invalid_values = [
            -1,
            -2.5,
            True,
            float("inf"),
            float("-inf"),
            float("nan")
        ]

        for value in invalid_values:
            with self.subTest(background_tolerance=value):
                with self.assertRaises(ValueError):
                    count_cells(
                        image,
                        background_tolerance=value
                    )

    def test_valid_background_tolerance(self):
        image = np.full((100, 100, 3), 255, dtype=np.uint8)

        for value in [0, 10, 30, 2.5]:
            with self.subTest(background_tolerance=value):
                result = count_cells(
                    image,
                    background_tolerance=value
                )

                self.assertEqual(result["cell_count"], 0)
                self.assertEqual(result["cell_areas"], [])

    def test_zero_height_image(self):
        image = np.zeros((0, 100, 3), dtype=np.uint8)

        result = count_cells(image)

        self.assertEqual(result["cell_count"], 0)
        self.assertEqual(result["cell_areas"], [])

    def test_zero_width_image(self):
        image = np.zeros((100, 0, 3), dtype=np.uint8)

        result = count_cells(image)

        self.assertEqual(result["cell_count"], 0)
        self.assertEqual(result["cell_areas"], [])
