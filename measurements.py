
import math
import heapq
import numbers
import numpy as np

from algorithms.filling import findFloodRegion


def _validate_connectivity(connectivity):
    """Validate pixel connectivity."""
    if (
        isinstance(connectivity, bool)
        or not isinstance(connectivity, numbers.Integral)
        or connectivity not in (4, 8)
    ):
        raise ValueError("Connectivity must be 4 or 8.")


def _validate_non_negative(value, name):
    """Validate a finite, non-negative numeric value."""
    if (
        isinstance(value, bool)
        or not isinstance(value, numbers.Real)
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite non-negative number.")


def _get_neighbors(connectivity):
    """Return neighboring pixel offsets and their movement costs."""
    _validate_connectivity(connectivity)

    neighbors = [
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (0, -1, 1.0),
        (0, 1, 1.0)
    ]

    if connectivity == 8:
        diagonal_cost = math.sqrt(2)

        neighbors.extend([
            (-1, -1, diagonal_cost),
            (1, -1, diagonal_cost),
            (-1, 1, diagonal_cost),
            (1, 1, diagonal_cost)
        ])

    return neighbors


def _extract_foreground(image, background_tolerance=30):
    """
    Separate foreground pixels from the estimated background.

    The background color is estimated using the most frequent
    color among the pixels on the four image borders.
    """

    image = np.asarray(image)

    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Image must be an RGB image.")

    if image.dtype != np.uint8:
        raise ValueError("Image must have uint8 data type.")

    _validate_non_negative(
        background_tolerance,
        "Background tolerance"
    )

    height, width = image.shape[:2]

    if height == 0 or width == 0:
        return np.zeros((height, width), dtype=bool)

    border_pixels = np.concatenate([
        image[0, :, :],
        image[-1, :, :],
        image[:, 0, :],
        image[:, -1, :]
    ])

    colors, counts = np.unique(
        border_pixels,
        axis=0,
        return_counts=True
    )

    background_color = colors[np.argmax(counts)].astype(np.int16)

    differences = np.linalg.norm(
        image.astype(np.int16) - background_color,
        axis=2
    )

    foreground = differences > background_tolerance

    return foreground


def _calculate_distance_transform(foreground, connectivity=8):
    """
    Calculate the distance from each foreground pixel
    to the nearest background pixel.

    Image borders are treated as background boundaries.
    """

    foreground = np.asarray(foreground, dtype=bool)

    if foreground.ndim != 2:
        raise ValueError("Foreground must be a 2D array.")

    neighbors = _get_neighbors(connectivity)

    height, width = foreground.shape

    distances = np.full(
        (height, width),
        np.inf,
        dtype=np.float64
    )

    queue = []

    # Initialize foreground pixels next to background
    # or next to the image borders.
    for y in range(height):
        for x in range(width):

            if not foreground[y, x]:
                distances[y, x] = 0.0
                continue

            for dx, dy, cost in neighbors:
                nx, ny = x + dx, y + dy

                if not (0 <= nx < width and 0 <= ny < height):
                    distances[y, x] = min(
                        distances[y, x],
                        cost
                    )

                elif not foreground[ny, nx]:
                    distances[y, x] = min(
                        distances[y, x],
                        cost
                    )

            if np.isfinite(distances[y, x]):
                queue.append((distances[y, x], x, y))

    heapq.heapify(queue)

    # Propagate distances inside the foreground.
    while queue:
        current, x, y = heapq.heappop(queue)

        if current > distances[y, x]:
            continue

        for dx, dy, cost in neighbors:
            nx, ny = x + dx, y + dy

            if not (0 <= nx < width and 0 <= ny < height):
                continue

            if not foreground[ny, nx]:
                continue

            new_distance = current + cost

            if new_distance < distances[ny, nx]:
                distances[ny, nx] = new_distance

                heapq.heappush(
                    queue,
                    (new_distance, nx, ny)
                )

    return distances


def _detect_cell_markers(
    foreground,
    distance,
    threshold_ratio=0.30,
    min_distance=35
):
    """
    Detect approximate cell centers using local maxima
    and non-maximum suppression.
    """

    foreground = np.asarray(foreground, dtype=bool)
    distance = np.asarray(distance, dtype=np.float64)

    if foreground.ndim != 2 or distance.ndim != 2:
        raise ValueError("Foreground and distance must be 2D arrays.")

    if foreground.shape != distance.shape:
        raise ValueError("Distance dimensions must match foreground.")

    _validate_non_negative(threshold_ratio, "Threshold ratio")
    _validate_non_negative(min_distance, "Minimum distance")

    if threshold_ratio > 1:
        raise ValueError("Threshold ratio must not exceed 1.")

    finite_values = distance[
        foreground & np.isfinite(distance)
    ]

    if finite_values.size == 0:
        return []

    max_distance = float(finite_values.max())

    if max_distance <= 0:
        return []

    threshold = max_distance * threshold_ratio

    height, width = foreground.shape

    candidates = []

    # Search for local maxima, including image borders.
    for y in range(height):
        for x in range(width):

            value = distance[y, x]

            if not foreground[y, x]:
                continue

            if not np.isfinite(value) or value < threshold:
                continue

            y_start = max(0, y - 2)
            y_end = min(height, y + 3)

            x_start = max(0, x - 2)
            x_end = min(width, x + 3)

            neighborhood = distance[
                y_start:y_end,
                x_start:x_end
            ]

            if value >= np.max(neighborhood):
                candidates.append((value, x, y))

    candidates.sort(reverse=True)

    markers = []

    # Keep strong markers separated from one another.
    for value, x, y in candidates:

        too_close = any(
            math.hypot(x - mx, y - my) < min_distance
            for mx, my in markers
        )

        if not too_close:
            markers.append((x, y))

    return markers


def _calculate_geodesic_distance(
    foreground,
    seed,
    connectivity=8
):
    """
    Calculate shortest-path distances from a marker
    to all reachable foreground pixels using Dijkstra.
    """

    foreground = np.asarray(foreground, dtype=bool)

    if foreground.ndim != 2:
        raise ValueError("Foreground must be a 2D array.")

    neighbors = _get_neighbors(connectivity)

    height, width = foreground.shape

    distances = np.full(
        (height, width),
        np.inf,
        dtype=np.float64
    )

    if len(seed) != 2:
        raise ValueError("Seed must contain x and y coordinates.")

    sx, sy = seed

    if (
        isinstance(sx, bool)
        or isinstance(sy, bool)
        or not isinstance(sx, numbers.Integral)
        or not isinstance(sy, numbers.Integral)
    ):
        raise ValueError("Seed coordinates must be integers.")

    sx, sy = int(sx), int(sy)

    if not (0 <= sx < width and 0 <= sy < height):
        raise ValueError("Marker is outside image bounds.")

    if not foreground[sy, sx]:
        raise ValueError("Marker is outside foreground.")

    distances[sy, sx] = 0.0

    queue = [(0.0, sx, sy)]

    while queue:
        current, x, y = heapq.heappop(queue)

        if current > distances[y, x]:
            continue

        for dx, dy, cost in neighbors:
            nx, ny = x + dx, y + dy

            if not (0 <= nx < width and 0 <= ny < height):
                continue

            if not foreground[ny, nx]:
                continue

            new_distance = current + cost

            if new_distance < distances[ny, nx]:
                distances[ny, nx] = new_distance

                heapq.heappush(
                    queue,
                    (new_distance, nx, ny)
                )

    return distances


def _assign_cells(all_distances, foreground):
    """
    Assign each reachable foreground pixel to its nearest marker.

    Pixels with equal finite distances become boundary pixels.
    Pixels unreachable from every marker remain unassigned.
    """

    all_distances = np.asarray(all_distances, dtype=np.float64)
    foreground = np.asarray(foreground, dtype=bool)

    if all_distances.ndim != 3:
        raise ValueError("Distances must be a 3D array.")

    if foreground.ndim != 2:
        raise ValueError("Foreground must be a 2D array.")

    if all_distances.shape[1:] != foreground.shape:
        raise ValueError("Distance dimensions must match foreground.")

    if all_distances.shape[0] == 0:
        raise ValueError("At least one marker is required.")

    if np.any(np.isnan(all_distances)):
        raise ValueError("Distances must not contain NaN values.")

    marker_count = all_distances.shape[0]

    sorted_distances = np.sort(all_distances, axis=0)

    nearest_distances = sorted_distances[0]

    reachable = (
        foreground
        & np.isfinite(nearest_distances)
    )

    labels = np.argmin(all_distances, axis=0) + 1

    # A boundary exists only when the two nearest
    # finite distances are equal.
    if marker_count > 1:
        second_nearest = sorted_distances[1]

        boundary = (
            reachable
            & np.isfinite(second_nearest)
            & np.isclose(
                nearest_distances,
                second_nearest,
                rtol=0,
                atol=1e-9
            )
        )
    else:
        boundary = np.zeros_like(foreground, dtype=bool)

    labels[~reachable] = 0
    labels[boundary] = 0

    cell_areas = [
        int(np.count_nonzero(labels == index + 1))
        for index in range(marker_count)
    ]

    return {
        "labels": labels,
        "boundary": boundary,
        "cell_areas": cell_areas,
        "cell_count": sum(area > 0 for area in cell_areas)
    }


def calculate_area(fill_result):
    """
    Calculate the area of a connected region in pixels.

    Args:
        fill_result: Result returned by findFloodRegion.

    Returns:
        Number of pixels in the region.
    """

    if not fill_result.success:
        return 0

    return fill_result.count


def calculate_area_percentage(fill_result, image):
    """
    Calculate the percentage of the image occupied by a region.
    """

    if not fill_result.success:
        return 0.0

    image = np.asarray(image)

    if image.ndim < 2:
        raise ValueError("Image must have at least two dimensions.")

    image_height, image_width = image.shape[:2]

    image_area = image_width * image_height

    if image_area == 0:
        return 0.0

    return (fill_result.count / image_area) * 100


def calculate_diameter(point1, point2):
    """
    Calculate the Euclidean distance between two points in pixels.

    Args:
        point1: First point (x, y).
        point2: Second point (x, y).

    Returns:
        Distance between the two points in pixels.
    """

    x1, y1 = point1
    x2, y2 = point2

    return math.hypot(x2 - x1, y2 - y1)


def count_cells(
    image,
    tolerance=0,
    connectivity=8,
    min_cell_area=20,
    background_tolerance=30
):
    """
    Detect and measure cells using:

    1. Foreground extraction.
    2. Distance Transform.
    3. Marker detection.
    4. Geodesic distance calculation.
    5. Geodesic cell partitioning.

    Args:
        image: RGB image as a NumPy uint8 array.
        tolerance: Retained for backward compatibility.
                   It is not currently used by this algorithm.
        connectivity: Pixel connectivity (4 or 8).
        min_cell_area: Minimum accepted cell area in pixels.
        background_tolerance: Color distance threshold
                              used for background removal.

    Returns:
        Dictionary containing cell_count and cell_areas.
    """

    image = np.asarray(image)

    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Image must be an RGB image.")

    if image.dtype != np.uint8:
        raise ValueError("Image must have uint8 data type.")

    _validate_connectivity(connectivity)
    _validate_non_negative(min_cell_area, "Minimum cell area")
    _validate_non_negative(
        background_tolerance,
        "Background tolerance"
    )

    height, width = image.shape[:2]

    if height == 0 or width == 0:
        return {
            "cell_count": 0,
            "cell_areas": []
        }

    # Step 1: Extract foreground pixels.
    foreground = _extract_foreground(
        image,
        background_tolerance
    )

    if not np.any(foreground):
        return {
            "cell_count": 0,
            "cell_areas": []
        }

    # Step 2: Calculate the Distance Transform.
    distance = _calculate_distance_transform(
        foreground,
        connectivity=connectivity
    )

    # Step 3: Detect cell center markers.
    markers = _detect_cell_markers(
        foreground,
        distance
    )

    if not markers:
        return {
            "cell_count": 0,
            "cell_areas": []
        }

    # Step 4: Calculate Geodesic distances from each marker.
    all_distances = np.array([
        _calculate_geodesic_distance(
            foreground,
            marker,
            connectivity=connectivity
        )
        for marker in markers
    ])

    # Step 5: Assign foreground pixels to their nearest markers.
    result = _assign_cells(
        all_distances,
        foreground
    )

    # Step 6: Remove regions smaller than the minimum area.
    cell_areas = [
        area
        for area in result["cell_areas"]
        if area >= min_cell_area
    ]

    return {
        "cell_count": len(cell_areas),
        "cell_areas": cell_areas
    }
