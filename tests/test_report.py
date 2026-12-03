import csv
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from reports.report import export_report_csv


class TestReportExport(unittest.TestCase):
    def test_exports_only_supplied_results(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.csv"
            result = export_report_csv(
                path,
                image_filename="sample_cells.png",
                image_shape=(100, 200, 3),
                cell_result={"cell_count": 2, "cell_areas": [31, 42]},
                region_result={
                    "success": True,
                    "area": 12,
                    "percentage": 0.06,
                    "bounding_box": (4, 5, 7, 8),
                    "tolerance": 3,
                    "connectivity": 8,
                },
                measurement={"type": "Distance", "value": 5.0, "points": [(0, 0), (3, 4)]},
                transformations=[{
                    "name": "Translation",
                    "parameters": {"tx": 4, "ty": -2, "unit": "px"},
                }],
                analyzed_at=datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc),
            )

            self.assertEqual(result, path)
            with path.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.reader(stream))

        content = "\n".join(",".join(row) for row in rows)
        self.assertIn("Detected cells,2,cells", content)
        self.assertIn("Cell 2 area,42,px^2", content)
        self.assertIn("Selected region area,12,px^2", content)
        self.assertIn("Distance,5.0,px", content)
        self.assertIn("1. tx,4", content)
        self.assertNotIn("Segmentation", content)

    def test_rejects_invalid_dimensions(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                export_report_csv(Path(directory) / "bad.csv", image_shape=(0, 10, 3))


if __name__ == "__main__":
    unittest.main(verbosity=2)
