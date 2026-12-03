import os
from pathlib import Path
import tempfile
import unittest

import numpy as np

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
try:
    import pygame
    from gui.app import MedicalImageAnalysisApp
except ModuleNotFoundError:
    pygame = None
    MedicalImageAnalysisApp = None


@unittest.skipIf(pygame is None, "Pygame is not installed")
class TestInterfaceIntegration(unittest.TestCase):
    def setUp(self):
        self.app = MedicalImageAnalysisApp((1100, 780))

    def tearDown(self):
        pygame.quit()

    def test_image_to_screen_coordinates_survive_zoom_and_pan(self):
        point = (300, 200)
        fitted_screen_point = self.app._image_to_screen(point)
        fitted_point = self.app._screen_to_image(fitted_screen_point)
        self.assertLessEqual(abs(fitted_point[0] - point[0]), 1)
        self.assertLessEqual(abs(fitted_point[1] - point[1]), 1)

        self.app.zoom = 1.5
        self.app.canvas.zoom = self.app.zoom
        self.app.canvas.updateSurface()
        self.app._layout()
        screen_point = self.app._image_to_screen(point)
        self.assertEqual(self.app._screen_to_image(screen_point), point)

        self.app._zoom_at(screen_point, 1.4)
        self.assertLessEqual(abs(self.app._image_to_screen(point)[0] - screen_point[0]), 1)
        self.assertLessEqual(abs(self.app._image_to_screen(point)[1] - screen_point[1]), 1)
        self.assertEqual(self.app._screen_to_image(screen_point), point)

        self.app.pan_x += 18
        self.app.pan_y -= 12
        self.app._layout()
        moved_screen_point = self.app._image_to_screen(point)
        self.assertEqual(self.app._screen_to_image(moved_screen_point), point)

    def test_undo_and_redo_restore_working_image(self):
        before = self.app.canvas.buffer.pixels.copy()
        edited = before.copy()
        edited[10, 12] = (7, 80, 120)
        self.app._apply_image_edit(edited, {"kind": "processing", "tool": "Test edit"})

        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, edited))
        self.app._undo()
        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, before))
        self.app._redo()
        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, edited))

    def test_flood_fill_keeps_the_loaded_source_for_reset(self):
        image = np.full((8, 8, 3), 255, dtype=np.uint8)
        image[4, :] = 0
        self.app.canvas.setOriginalImage(image)
        self.app.brush_color = (20, 90, 150)

        self.app._fill_region(0, 0)

        self.assertTrue(np.array_equal(self.app.canvas.original_image, image))
        self.assertEqual(tuple(self.app.canvas.getPixel(0, 0)), self.app.brush_color)
        self.app._undo()
        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, image))

    def test_area_selection_is_a_non_mutating_overlay(self):
        image = np.full((8, 8, 3), 255, dtype=np.uint8)
        image[4, :] = 0
        self.app.canvas.setOriginalImage(image)
        before = self.app.canvas.buffer.pixels.copy()

        self.app._select_region(0, 0)

        self.assertEqual(self.app.region_result.count, 32)
        self.assertTrue(self.app.region_overlay_enabled)
        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, before))

    def test_annotated_image_composite_can_be_saved_without_changing_source(self):
        image = np.full((8, 8, 3), 255, dtype=np.uint8)
        image[4, :] = 0
        self.app.canvas.setOriginalImage(image)
        self.app.brush_color = (20, 90, 150)
        self.app._select_region(0, 0)

        composite = self.app._composite_surface()
        self.assertNotEqual(tuple(composite.get_at((0, 0))[:3]), tuple(image[0, 0]))
        self.assertEqual(tuple(composite.get_at((0, 7))[:3]), tuple(image[0, 7]))
        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, image))

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "annotated.png"
            pygame.image.save(composite, path)
            saved = pygame.image.load(path)
            self.assertNotEqual(tuple(saved.get_at((0, 0))[:3]), tuple(image[0, 0]))
            self.assertEqual(tuple(saved.get_at((0, 7))[:3]), tuple(image[0, 7]))

    def test_drawing_tools_call_the_existing_algorithms(self):
        operations = (
            ("dda", (300, 200), (340, 230)),
            ("bresenham", (300, 200), (340, 230)),
            ("circle", (300, 200), (312, 200)),
            ("ellipse", (300, 200), (340, 230)),
            ("rhombus", (300, 200), (340, 230)),
        )
        for tool, start, end in operations:
            image = np.full((480, 640, 3), 255, dtype=np.uint8)
            self.app.canvas.setOriginalImage(image)
            self.app.action_history.clear()
            self.app.redo_actions.clear()
            self.app.zoom = 1.0
            self.app.canvas.zoom = 1.0
            self.app.canvas.updateSurface()
            self.app.active_tool = tool
            self.app.drag_start = start
            self.app.drag_current = end
            before = self.app.canvas.buffer.pixels.copy()

            self.app._finish_drawing(self.app._image_to_screen(end))

            self.assertTrue(
                np.any(self.app.canvas.buffer.pixels != before),
                f"{tool} did not draw on the Canvas",
            )
            self.assertEqual(len(self.app.canvas.undo_stack), 1)

    def test_transform_controls_apply_and_undo(self):
        image = np.full((40, 40, 3), 255, dtype=np.uint8)
        image[20, 20] = (40, 80, 120)
        self.app.canvas.setOriginalImage(image)
        self.app.active_tool = "translate"
        self.app.fields["tx"] = "3"
        self.app.fields["ty"] = "0"

        self.app._apply_transform()

        self.assertEqual(tuple(self.app.canvas.getPixel(23, 20)), (40, 80, 120))
        self.assertEqual(self.app._effective_transformations()[0]["name"], "Translation")
        self.app._undo()
        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, image))

    def test_translation_moves_only_the_selected_region(self):
        image = np.full((12, 20, 3), 255, dtype=np.uint8)
        image[4:6, 2:6] = (180, 30, 40)
        image[4:6, 15:17] = (20, 60, 190)
        self.app.canvas.setOriginalImage(image)

        self.app._select_region(2, 4)
        self.app.active_tool = "translate"
        self.app.fields["tx"] = "6"
        self.app.fields["ty"] = "0"
        self.app._apply_transform()

        working = self.app.canvas.buffer.pixels
        self.assertTrue(np.all(working[4:6, 2:6] == 255))
        self.assertTrue(np.all(working[4:6, 8:12] == (180, 30, 40)))
        self.assertTrue(np.all(working[4:6, 15:17] == (20, 60, 190)))
        self.assertTrue(np.array_equal(self.app.canvas.original_image, image))
        self.assertEqual(self.app.region_result.count, 8)
        self.app._undo()
        self.assertTrue(np.array_equal(self.app.canvas.buffer.pixels, image))

    def test_scale_and_rotation_can_target_the_selected_region(self):
        for tool, values in (
            ("scale", {"sx": "1.5", "sy": "1.5"}),
            ("rotate", {"angle": "90"}),
        ):
            image = np.full((12, 20, 3), 255, dtype=np.uint8)
            image[4:6, 2:6] = (180, 30, 40)
            image[4:6, 15:17] = (20, 60, 190)
            self.app.canvas.setOriginalImage(image)
            self.app.region_result = None
            self.app.action_history.clear()
            self.app.redo_actions.clear()
            self.app._select_region(2, 4)
            self.app.active_tool = tool
            self.app.fields.update(values)

            self.app._apply_transform()

            working = self.app.canvas.buffer.pixels
            self.assertTrue(np.any(np.all(working == (180, 30, 40), axis=2)))
            self.assertTrue(np.all(working[4:6, 15:17] == (20, 60, 190)))
            self.assertTrue(np.array_equal(self.app.canvas.original_image, image))
            self.assertIsNotNone(self.app.region_result)
            self.assertGreater(self.app.region_result.count, 0)

    def test_transform_fields_accept_keyboard_numbers_and_negative_values(self):
        self.app._set_tool("translate")
        self.app._draw()
        field = self.app.field_rects["tx"]
        self.app._handle_click(field.center)

        self.app._handle_key(pygame.event.Event(
            pygame.KEYDOWN,
            key=pygame.K_a,
            unicode="a",
            mod=pygame.KMOD_CTRL,
        ))
        self.app._handle_key(pygame.event.Event(
            pygame.KEYDOWN, key=pygame.K_MINUS, unicode="-", mod=0
        ))
        self.app._handle_key(pygame.event.Event(
            pygame.KEYDOWN, key=pygame.K_2, unicode="2", mod=0
        ))

        self.assertEqual(self.app.fields["tx"], "-2")

    def test_grayscale_action_preserves_original_source(self):
        image = np.full((8, 8, 3), (200, 50, 20), dtype=np.uint8)
        self.app.canvas.setOriginalImage(image)

        self.app._apply_grayscale()

        pixel = self.app.canvas.getPixel(2, 2)
        self.assertEqual(int(pixel[0]), int(pixel[1]))
        self.assertEqual(int(pixel[1]), int(pixel[2]))
        self.assertTrue(np.array_equal(self.app.canvas.original_image, image))

    def test_selection_and_tool_panels_render_headlessly(self):
        self.app._draw()
        self.app._set_tool("area")
        self.app._draw()
        self.app._set_tool("translate")
        self.app._draw()

    def test_cell_analysis_displays_backend_shape_without_assuming_labels(self):
        from PIL import Image

        image_path = Path(__file__).resolve().parents[1] / "sample_images" / "test_single_cell.png"
        image = np.asarray(Image.open(image_path).convert("RGB"), dtype=np.uint8)
        self.app.canvas.setOriginalImage(image)
        self.app._analyze_cells()

        self.assertIsNotNone(self.app.cell_result)
        self.assertIn("cell_count", self.app.cell_result)
        self.assertIn("cell_areas", self.app.cell_result)
        self.assertNotIn("labels", self.app.cell_result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
