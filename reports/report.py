"""CSV report export for results computed during the current session."""

import csv
from datetime import datetime
from pathlib import Path


PROJECT_NAME = "Medical Image Analysis System"


def export_report_csv(
    path,
    *,
    image_filename=None,
    image_shape=None,
    cell_result=None,
    region_result=None,
    measurement=None,
    transformations=None,
    analyzed_at=None,
):
    """Write a CSV report containing only supplied, computed results.

    Args:
        path: Destination CSV path.
        image_filename: Source image name, or ``None`` for a blank canvas.
        image_shape: Image shape in NumPy order (height, width[, channels]).
        cell_result: Mapping returned by ``count_cells``.
        region_result: Computed region summary, if one exists.
        measurement: Current measurement or shape measurements.
        transformations: Transformation operations still in the undo history.
        analyzed_at: Optional datetime for deterministic export/testing.

    Returns:
        The destination path as a ``Path``.
    """
    destination = Path(path).expanduser()
    if destination.suffix.lower() != ".csv":
        destination = destination.with_suffix(".csv")

    if image_shape is not None:
        if len(image_shape) < 2:
            raise ValueError("image_shape must contain height and width")
        height, width = int(image_shape[0]), int(image_shape[1])
        if height <= 0 or width <= 0:
            raise ValueError("image dimensions must be positive")
    else:
        height = width = None

    timestamp = analyzed_at or datetime.now().astimezone()
    if not isinstance(timestamp, datetime):
        raise TypeError("analyzed_at must be a datetime")

    rows = [
        ("Project", "Name", PROJECT_NAME, ""),
        ("Image", "Filename", Path(image_filename).name if image_filename else "Untitled canvas", ""),
        ("Analysis", "Generated at", timestamp.astimezone().isoformat(timespec="seconds"), ""),
    ]
    if width is not None:
        rows.extend([
            ("Image", "Width", width, "px"),
            ("Image", "Height", height, "px"),
        ])

    if cell_result is not None:
        if "cell_count" not in cell_result or "cell_areas" not in cell_result:
            raise ValueError("cell_result must contain cell_count and cell_areas")
        rows.append(("Cell analysis", "Detected cells", int(cell_result["cell_count"]), "cells"))
        for index, area in enumerate(cell_result["cell_areas"], start=1):
            rows.append(("Cell analysis", f"Cell {index} area", int(area), "px^2"))

    if region_result is not None:
        if region_result.get("success", True):
            for key, label, unit in (
                ("area", "Selected region area", "px^2"),
                ("percentage", "Image area percentage", "%"),
                ("bounding_box", "Bounding box (x_min, y_min, x_max, y_max)", "px"),
                ("tolerance", "RGB tolerance", ""),
                ("connectivity", "Connectivity", "neighbors"),
            ):
                if key in region_result:
                    rows.append(("Region selection", label, region_result[key], unit))
        else:
            rows.append(("Region selection", "Status", "Seed outside the image", ""))

    if measurement is not None:
        measurement_type = measurement.get("type")
        has_value = "value" in measurement
        if measurement_type and has_value:
            rows.append(("Measurement", measurement_type, measurement["value"], "px"))
        elif measurement_type:
            rows.append(("Measurement", "Type", measurement_type, ""))
        for key, value in measurement.items():
            if key in ("type", "value"):
                continue
            if key == "points":
                value = "; ".join(f"({x}, {y})" for x, y in value)
                rows.append(("Measurement", "Points", value, "px"))
            elif key in ("radius", "diameter", "circumference", "rx", "ry", "rhombus_rx", "rhombus_ry"):
                unit = "px"
                rows.append(("Measurement", key.replace("_", " ").title(), value, unit))
            elif key == "area":
                rows.append(("Measurement", "Area", value, "px^2"))
            else:
                rows.append(("Measurement", key.replace("_", " ").title(), value, ""))

    for index, operation in enumerate(transformations or [], start=1):
        name = operation.get("name", f"Transformation {index}")
        rows.append(("Transformation", f"{index}. Type", name, ""))
        for key, value in operation.get("parameters", {}).items():
            rows.append(("Transformation", f"{index}. {key}", value, ""))

    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(("Category", "Item", "Value", "Unit"))
        writer.writerows(rows)

    return destination
