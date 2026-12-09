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

    def test_fill_then_move_and_rotate_without_area_selection(self):
        image = np.full((20, 30, 3), 255, dtype=np.uint8)
        image[0:3, 2:11] = (150, 80, 120)
        image[0:3, 14:23] = (30, 90, 210)
        self.app.canvas.setOriginalImage(image)
        self.app._set_tool("fill")
        self.app._handle_canvas_click((4, 1))
        self.app._set_tool("translate")
        self.app.fields.update(tx="12", ty="0")
        self.app._apply_transform()
        moved = self.app.canvas.buffer.getImageCopy()
        np.testing.assert_array_equal(moved[0, 4], [255, 255, 255])
        np.testing.assert_array_equal(moved[0, 16], self.app.brush_color)
        self.app._set_tool("rotate")
        self.app.fields["angle"] = "90"
        self.app._apply_transform()
        self.assertLess(self.app.region_result.count, 27)
        self.app.fields["angle"] = "-90"
        self.app._apply_transform()
        np.testing.assert_array_equal(self.app.canvas.buffer.pixels, moved)
        self.app._set_tool("translate")
        self.app.fields["tx"] = "30"
        self.app._apply_transform()
        expected = image.copy()
        expected[0:3, 2:11] = 255
        np.testing.assert_array_equal(self.app.canvas.buffer.pixels, expected)

    def test_consecutive_whole_rotations_restore_offscreen_content(self):
        image = np.arange(8 * 18 * 3, dtype=np.uint8).reshape(8, 18, 3)
        self.app.canvas.setOriginalImage(image)
        self.app._set_tool("rotate")
        self.app.fields["angle"] = "45"
        for _ in range(8):
            self.app._apply_transform()
        np.testing.assert_array_equal(self.app.canvas.buffer.pixels, image)

    def test_offscreen_lines_return_after_mixed_transforms(self):
        image = np.full((12, 20, 3), 255, dtype=np.uint8)
        image[2, :] = (9, 60, 120)
        image[:, 4] = (90, 5, 80)
        self.app.canvas.setOriginalImage(image)
        for tool, fields in (
            ("translate", {"tx": "40", "ty": "-30"}),
            ("scale", {"sx": "2", "sy": "2"}),
            ("rotate", {"angle": "45"}),
            ("rotate", {"angle": "-45"}),
            ("scale", {"sx": "0.5", "sy": "0.5"}),
            ("translate", {"tx": "-40", "ty": "30"}),
        ):
            self.app._set_tool(tool)
            self.app.fields.update(fields)
            self.app._apply_transform()
            if fields.get("tx") == "40":
                self.assertTrue(np.all(self.app.canvas.buffer.pixels == 255))
        np.testing.assert_array_equal(self.app.canvas.buffer.pixels, image)

    def test_whole_image_transform_uses_the_border_background(self):
        image = np.full((8, 8, 3), (12, 18, 29), dtype=np.uint8)
        image[2:6, 2:6] = (220, 230, 240)
        self.app.canvas.setOriginalImage(image)
        self.app.active_tool = "translate"
        self.app.fields["tx"] = "1"
        self.app.fields["ty"] = "0"

        self.app._apply_transform()

        self.assertTrue(np.array_equal(self.app.canvas.getPixel(0, 0), (12, 18, 29)))
        self.assertTrue(np.array_equal(self.app.canvas.getPixel(3, 3), (220, 230, 240)))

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

    def test_moving_selection_away_reveals_covered_pixels_after_redo(self):
        image = np.full((16, 24, 3), 255, dtype=np.uint8)
        image[5:8, 2:5] = (180, 30, 40)
        image[5:8, 8:11] = (20, 60, 190)
        self.app.canvas.setOriginalImage(image)
        self.app._select_region(2, 5)
        self.app.active_tool = "translate"
        self.app.fields.update(tx="6", ty="0")
        self.app._apply_transform()
        self.assertEqual(tuple(self.app.canvas.getPixel(8, 5)), (180, 30, 40))
        self.app._undo()
        self.app._redo()
        self.app._apply_transform()
        self.assertEqual(tuple(self.app.canvas.getPixel(8, 5)), (20, 60, 190))
        self.assertEqual(tuple(self.app.canvas.getPixel(14, 5)), (180, 30, 40))

    def test_rotating_edge_selection_keeps_view_fixed_and_recovers_hidden_pixels(self):
        image = np.full((12, 20, 3), 255, dtype=np.uint8)
        image[:3, :9] = (180, 30, 40)
        self.app.canvas.setOriginalImage(image)
        self.app._select_region(0, 0)
        self.app.active_tool = "rotate"
        self.app.fields["angle"] = "90"
        view = (self.app.zoom, self.app.pan_x, self.app.pan_y)
        self.app._apply_transform()
        self.assertEqual((self.app.canvas.width, self.app.canvas.height), (20, 12))
        self.assertLess(self.app.region_result.count, 27)
        self.assertEqual((self.app.zoom, self.app.pan_x, self.app.pan_y), view)
        self.app.fields["angle"] = "-90"
        self.app._apply_transform()
        self.assertEqual(self.app.region_result.count, 27)
        np.testing.assert_array_equal(self.app.canvas.buffer.pixels, image)

    def test_fully_hidden_layer_can_be_moved_back_into_view(self):
        image = np.full((12, 20, 3), 255, dtype=np.uint8)
        image[2:4, 2:4] = (180, 30, 40)
        self.app.canvas.setOriginalImage(image)
        self.app._select_region(2, 2)
        self.app.active_tool = "translate"
        self.app.fields.update(tx="-50", ty="0")
        self.app._apply_transform()
        self.assertEqual(self.app.region_result.count, 0)
        self.assertTrue(np.all(self.app.canvas.buffer.pixels == 255))
        self.app.fields["tx"] = "55"
        self.app._apply_transform()
        self.assertEqual(self.app.region_result.count, 4)
        self.assertEqual(tuple(self.app.canvas.getPixel(7, 2)), (180, 30, 40))

    def test_rotating_whole_image_keeps_canvas_size(self):
        image = np.full((6, 14, 3), 255, dtype=np.uint8)
        image[0, 0] = (180, 30, 40)
        self.app.canvas.setOriginalImage(image)
        self.app.active_tool = "rotate"
        self.app.fields["angle"] = "90"
        self.app._apply_transform()
        self.assertEqual((self.app.canvas.width, self.app.canvas.height), (14, 6))
        self.app._undo()
        self.assertEqual((self.app.canvas.width, self.app.canvas.height), (14, 6))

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
