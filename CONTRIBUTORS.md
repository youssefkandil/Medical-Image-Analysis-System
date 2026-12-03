# Contributors

The initials below are the team-provided labels used to organize responsibilities. They are not inferred from filenames, and they are not inserted into code identifiers. Git history is useful evidence of who uploaded or revised a file, but an upload author is not automatically the original implementation author.

## Team responsibility map

| Member label | Project area | Responsibilities |
|---|---|---|
| **[MN]** | Canvas and core | Pixel buffer, canvas data, pixel access, coordinates, boundaries, and shared canvas infrastructure. |
| **[MQ]** | Line algorithms | DDA and Bresenham drawing, line directions/slopes, and line algorithm checks. |
| **[M]** | Circle algorithm | Midpoint circle drawing, eight-way symmetry, radius, diameter, area, and circumference. |
| **[S]** | Ellipse and rhombus | Midpoint ellipse drawing, ellipse symmetry, and rhombus drawing with Bresenham edges. |
| **[H]** | Geometric transformations | Translation, scaling, rotation, and transformations of points, shapes, images, and canvas data. |
| **[Y]** | Image loading and processing | JPG/PNG/BMP loading, RGB and grayscale conversion, and image-array preparation. |
| **[A]** | Region filling | Iterative flood fill, seed selection, tolerance, 4/8 connectivity, region masks, and pixel counts. |
| **[N]** | Measurements and cell analysis | Area and percentage calculations, diameter, connected cell analysis, cell counts, and individual areas. |
| **[K]** | GUI and integration | Pygame application, connecting backend operations, user feedback, results display, report export, and application checks. |

## Git history and attribution notes

The local project directory supplied for this task contains no `.git` directory, so local `git log`, `git blame`, and file-follow history are unavailable. The public GitHub history was inspected read-only. Its first commit grouped many modules together under account `maryamNasef`; this verifies the initial repository upload, not original authorship of every implementation.

Later repository commits support the following file-history observations:

| GitHub account | History evidence |
|---|---|
| `MayarQutb` | Added and later revised DDA/Bresenham code; also committed a line-tool integration in the GUI. |
| `Eng-memo53` | Revised the circle algorithm and added circle checks. |
| `salma17102005-ops` | Revised the ellipse implementation. |
| `K4r4m0x0` | Added the flood-fill implementation and its tests. |
| `nouranalamir16` | Added cell measurements, synthetic test fixtures, and a GUI cell-analysis integration. |
| `Hany-Talaat` | A history entry records removal of the transformations module; the module is present in the current local snapshot and in the remote default branch. |
| `maryamNasef` | Authored the initial repository snapshot and later GUI edits. This does not establish original authorship of every bundled file. |

The bracket labels and area ownership above follow the team's supplied role mapping. The available Git data does not reliably prove that each GitHub account is the same person as a particular initial, nor that a commit author wrote every line in a file. Where that cannot be verified, responsibility is marked as team-provided rather than Git-verified.
