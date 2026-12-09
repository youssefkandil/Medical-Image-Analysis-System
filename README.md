# Medical Image Analysis System

A Python and Pygame desktop application for exploring medical and microscopy images with Computer Graphics and image-processing algorithms. It brings the team's drawing, region selection, measurement, transformation, and cell-counting work into one interactive workspace.

This is an educational graphics application. It does not diagnose disease and does not use an AI diagnosis model.

## Objectives

- Demonstrate raster graphics algorithms on image pixels.
- Let a user load and inspect an image, select connected regions, draw shapes, and measure geometry.
- Connect independent team implementations through one desktop interface.
- Show computed results and export a session report without presenting unperformed analysis as fact.

## Features

- Open PNG, JPG/JPEG, and BMP images.
- Inspect image dimensions, pixel coordinates, and RGB values.
- Draw lines with DDA or Bresenham, midpoint circles and ellipses, and rhombi.
- Flood-fill a connected region using configurable RGB tolerance and 4- or 8-connectivity.
- Select a connected region without editing the image and view its pixel area, image percentage, and bounding box.
- Convert the working image to grayscale.
- Count cells and report individual areas using the existing cell-analysis implementation.
- Measure point-to-point distance or diameter in pixels.
- Translate, scale, and rotate the working image with undo/redo support.
- Zoom and pan the canvas, show a pixel grid, and inspect the image with the mouse.
- Undo, redo, reset to the loaded source image, save an annotated PNG/JPG/BMP, and export a CSV report.

Cell analysis currently returns a cell count and a list of cell areas. The backend does not return cell labels or per-cell masks, so the application does not draw or claim a segmentation overlay. Measurements are in pixels because image calibration is not implemented.

## Technologies

- Python 3.10 or newer
- Pygame Community Edition (`pygame-ce`) for the desktop interface and image display. It retains the `pygame` import used by the code and its upstream release notes list Python 3.15 support ([release notes](https://github.com/pygame-community/pygame-ce/releases)).
- NumPy for image arrays and processing
- Pillow for synthetic test-image generation
- Tkinter for native file dialogs (included with many Python installations)

## Architecture

The modules are grouped by team responsibility. The application code, tests, generated sample assets, and source image fixtures each have a dedicated package or directory.

| Area | Responsibility | Team label |
|---|---|---|
| Canvas and core | RGB pixel buffer, drawing surface, grid, zoom, and undo/redo | **[MN]** |
| Line algorithms | DDA and Bresenham | **[MQ]** |
| Circle algorithm | Midpoint circle and circle measures | **[M]** |
| Ellipse and rhombus | Midpoint ellipse and Bresenham rhombus | **[S]** |
| Transformations | Translation, scaling, and rotation | **[H]** |
| Image processing | Image loading and grayscale conversion | **[Y]** |
| Flood fill | Connected region mask, tolerance, and fill | **[A]** |
| Measurements and cell analysis | Region measurements, cell count, and cell areas | **[N]** |
| GUI and integration | Pygame application and CSV report workflow | **[K]** |

See [CONTRIBUTORS.md](CONTRIBUTORS.md) for the detailed responsibility map and Git-history attribution notes. Initials are documentation labels only; they are not part of filenames or Python identifiers.

## Directory structure

```text
Medical-Image-Analysis-System/
├── algorithms/                    # Drawing, filling, and geometric transformations
├── core/                          # PixelBuffer and Canvas
├── processing/                    # Image loading, grayscale conversion, and selection layers
├── analysis/                      # Measurements and cell analysis
├── gui/                           # Pygame application interface
├── reports/                       # CSV report export
├── tests/                         # Unit and integration tests
├── scripts/                       # Synthetic sample-image generators
├── sample_images/                 # Preserved sample and test fixtures
├── screenshots/overview-transforms.png       # Pygame UI with region translation
├── main.py                        # Application launcher
├── Start.cmd                      # Windows launcher after environment setup
├── Presentation.pptx              # Project presentation
├── requirements.txt
├── CONTRIBUTORS.md
├── PROJECT_AUDIT.md
├── LICENSE
└── README.md
```

The `core`, `processing`, `analysis`, `gui`, and `reports` directories are Python packages. `main.py` stays at the root as the simple launch command.

## Algorithms and processing

- **DDA line:** incremental floating-point line rasterization.
- **Bresenham line:** integer decision algorithm for line slopes and directions.
- **Midpoint circle:** eight-way symmetric circle plotting, radius, diameter, area, and circumference.
- **Midpoint ellipse:** two-region midpoint rasterization.
- **Rhombus:** four Bresenham edges.
- **Flood Fill:** breadth-first connected-region search with RGB tolerance and 4/8 connectivity. The non-mutating region search returns a `FillResult`; the fill operation saves one undo state when pixels change.
- **Geometric transforms:** homogeneous matrices for points, shapes, images, and Canvas data. The interface applies image-level transforms to a working copy and keeps the source image available for Reset.
- **Measurements and cell analysis:** pixel area, image-area percentage, Euclidean point distance, cell counts, and cell-area lists.
- **Image processing:** PNG/JPG/JPEG/BMP loading, RGB normalization, and grayscale conversion.

## Installation

Use Python 3.10 or newer. From the project directory, create and activate a virtual environment, then install the listed dependencies.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If the `py` launcher is unavailable, create the environment with `python -m venv .venv` using the Python installation you intend to use. Ensure that the installation includes Tkinter for native dialogs.

## Run the application

```powershell
.\.venv\Scripts\python.exe main.py
```

This explicit interpreter path makes sure the application uses the dependencies installed in `.venv`. If you activate the environment first, you can also run `python main.py`. On Windows, you can also double-click Start.cmd after setup. The dark workspace opens with a blank white canvas. Use **Open** to select an image. Closing the window exits the application.

## Using the workspace

1. **Open an image.** Choose PNG, JPG/JPEG, or BMP. The source image is retained as the reset baseline.
2. **Choose a tool.** Line tools, shapes, selection, processing, transformations, and measurements are grouped in the left panel.
3. **Draw or measure.** Drag for lines and shapes; click two image points for distance or diameter; click a seed for area selection or Flood Fill.
4. **Adjust region settings.** Flood Fill and Area Selection expose RGB tolerance and a 4/8-connectivity toggle in the properties panel.
5. **Move, scale, or rotate a selection.** Click a region with **Flood Fill** to color and select it, or use **Area Selection** to select its existing colors. Choose **Translation**, **Scaling**, or **Rotation**, enter the values, then click Apply. Positive X moves right and positive Y moves down. With no selection, the transform targets the whole image.
6. **Navigate and inspect.** Use the zoom controls or mouse wheel to zoom, middle-drag to pan, and Grid to toggle the pixel guide. Hover over image pixels to read their coordinates and RGB values in the status bar.
7. **Review and export.** The right panel displays values returned by the selected algorithm. Save Image exports the current image and visible region/measurement annotation; Export CSV writes only the results available in the session.

Try moving the colored center of a cell in `sample_images/test_multicolor_cells.png` across a neighboring cell. The original footprint fills with the most frequent image-border color. As the selection moves away, the pixels it covered reappear. On textured images the estimated color can leave a visible patch.

The canvas dimensions and zoom stay fixed during transforms. A selection retains its full pixels beyond the visible edges. Consecutive whole-image transforms also share a source, so reversing them can bring offscreen content back into view. Save Image exports the visible canvas. Reset restores the loaded image.

## Testing

Run the standard-library `unittest` suites from the project root:

```powershell
python -m unittest discover -s tests -v
```

The transformation and circle files also contain standalone assertion checks:

```powershell
python -m tests.test_transformations
python -m tests.test_circle
```

The fixtures in `sample_images/` include empty, single-cell, touching-cell, varied-size, and multicolor images. The optional real-Canvas flood-fill test uses Pygame's dummy video driver when no desktop display is available.

Generate or refresh an individual synthetic fixture from the project root with a command such as:

```powershell
python -m scripts.generate_single_cell
```

Generated images are written to `sample_images/` regardless of the current working directory.

## Screenshots

![Application workspace showing region selection and translation on a multicolor cell image](screenshots/overview-transforms.png)

The screenshot shows a selected region being translated on the bundled `test_multicolor_cells.png` image.

## Current limitations

- Cell analysis returns counts and areas, but not labels or per-cell masks for segmentation visualization.
- Calibration and real-world units are not implemented; all measurements are in pixels.
- PDF reports, DICOM loading, and edge detection are not implemented.
- The toolset focuses on 2D RGB images; it is not a clinical diagnostic product.

## License

This project is distributed under the MIT License. See [LICENSE](LICENSE).
