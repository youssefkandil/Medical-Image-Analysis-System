"""Pygame interface and integration layer for the image-analysis tools."""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

import numpy as np
import pygame

from algorithms.circle_algorithms import (
    circleArea,
    circleCircumference,
    circleDiameter,
    drawCircle,
    getRadius,
)
from algorithms.ellipse_algorithms import drawEllipse, drawRhombus
from algorithms.filling import CONNECTIVITY_4, CONNECTIVITY_8, findFloodRegion, floodFill
from algorithms.line_algorithms import drawBresenham, drawDDA
from algorithms.transformations import (
    applyMatrixToImage,
    rotationMatrix,
    scalingMatrix,
    translationMatrix,
)
from core import Canvas
from processing.image_processing import grayscaleToRGB, loadMedicalImage, toGrayscale
from processing.selection_layer import SelectionLayer
from analysis.measurements import (
    calculate_area,
    calculate_area_percentage,
    calculate_diameter,
    count_cells,
)
from reports.report import export_report_csv


class MedicalImageAnalysisApp:
    """Desktop application that connects the existing graphics modules."""

    WINDOW_SIZE = (1440, 900)
    HEADER_HEIGHT = 66
    FOOTER_HEIGHT = 34
    LEFT_WIDTH = 226
    RIGHT_WIDTH = 304

    BG = (12, 18, 29)
    HEADER = (18, 27, 42)
    PANEL = (23, 34, 51)
    CANVAS_BG = (31, 45, 64)
    INK = (242, 247, 255)
    MUTED = (151, 170, 193)
    BORDER = (49, 69, 91)
    TEAL = (36, 220, 194)
    TEAL_LIGHT = (32, 61, 70)
    BLUE = (65, 145, 255)
    ORANGE = (255, 190, 80)
    RED = (255, 91, 105)
    GREEN = (54, 205, 145)

    TOOL_GROUPS = (
        ("DRAWING ALGORITHMS", (
            ("DDA Line", "dda"),
            ("Bresenham Line", "bresenham"),
            ("Circle", "circle"),
            ("Ellipse", "ellipse"),
            ("Rhombus", "rhombus"),
        )),
        ("SELECTION & PROCESSING", (
            ("Flood Fill", "fill"),
            ("Grayscale", "grayscale"),
            ("Cell Analysis", "cells"),
        )),
        ("TRANSFORMATIONS", (
            ("Translation", "translate"),
            ("Scaling", "scale"),
            ("Rotation", "rotate"),
        )),
        ("MEASUREMENTS", (
            ("Distance", "distance"),
            ("Area Selection", "area"),
            ("Diameter", "diameter"),
        )),
    )

    TRANSFORM_TOOLS = {"translate", "scale", "rotate"}
    DRAW_TOOLS = {"dda", "bresenham", "circle", "ellipse", "rhombus"}
    MEASURE_TOOLS = {"distance", "diameter"}

    def __init__(self, window_size=None):
        pygame.init()
        pygame.display.set_caption("Medical Image Analysis System")
        flags = pygame.RESIZABLE
        self.screen = pygame.display.set_mode(window_size or self.WINDOW_SIZE, flags)
        self.clock = pygame.time.Clock()
        self.canvas = Canvas(640, 480)
        self.canvas.show_grid = False

        self.running = True
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.panning = False
        self.pan_anchor = None
        self.mouse_pos = (0, 0)
        self.current_filename = None
        self.status = "Open an image or draw on the blank canvas."
        self.active_tool = "inspect"
        self.brush_color = self.TEAL
        self.tolerance_text = "0"
        self.connectivity = CONNECTIVITY_4
        self.fields = {
            "tx": "10",
            "ty": "10",
            "sx": "1.10",
            "sy": "1.10",
            "angle": "15",
        }
        self.focus_field = None

        self.selected_pixel = None
        self.drag_start = None
        self.drag_current = None
        self.measurement_points = []
        self.measurement_result = None
        self.circle_result = None
        self.ellipse_result = None
        self.region_result = None
        self.region_overlay_enabled = False
        self.layer_state = None
        self.cell_result = None
        self.action_history = []
        self.redo_actions = []

        self.top_buttons = {}
        self.tool_buttons = {}
        self.right_buttons = {}
        self.field_rects = {}
        self.color_buttons = {}
        self.center_buttons = {}
        self._next_right_buttons = {}
        self._next_field_rects = {}
        self._layout()
        self._fit_image_to_view()

    def run(self):
        """Run the Pygame event and rendering loop."""
        try:
            while self.running:
                self._layout()
                for event in pygame.event.get():
                    self._handle_event(event)
                self._draw()
                pygame.display.flip()
                self.clock.tick(60)
        finally:
            pygame.quit()

    def _layout(self):
        width, height = self.screen.get_size()
        side_height = max(300, height - self.HEADER_HEIGHT - self.FOOTER_HEIGHT - 20)
        self.left_panel = pygame.Rect(12, self.HEADER_HEIGHT + 10, self.LEFT_WIDTH, side_height)
        self.right_panel = pygame.Rect(
            width - self.RIGHT_WIDTH - 12,
            self.HEADER_HEIGHT + 10,
            self.RIGHT_WIDTH,
            side_height,
        )
        center_left = self.left_panel.right + 10
        center_width = max(300, self.right_panel.left - center_left - 10)
        self.center_panel = pygame.Rect(
            center_left,
            self.HEADER_HEIGHT + 10,
            center_width,
            side_height,
        )
        self.view_rect = pygame.Rect(
            self.center_panel.left + 12,
            self.center_panel.top + 52,
            max(1, self.center_panel.width - 24),
            max(1, self.center_panel.height - 64),
        )
        image_width = max(1, round(self.canvas.width * self.zoom))
        image_height = max(1, round(self.canvas.height * self.zoom))
        self.display_rect = pygame.Rect(
            round(self.view_rect.centerx - image_width / 2 + self.pan_x),
            round(self.view_rect.centery - image_height / 2 + self.pan_y),
            image_width,
            image_height,
        )

    def _fit_image_to_view(self):
        if not hasattr(self, "view_rect"):
            return
        fit = min(
            self.view_rect.width / max(1, self.canvas.width),
            self.view_rect.height / max(1, self.canvas.height),
        )
        max_fit = 2.0 if self.current_filename else 1.0
        self.zoom = min(max_fit, fit)
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.canvas.zoom = self.zoom
        self.canvas.updateSurface()
        self._layout()

    def _handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.VIDEORESIZE:
            self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
            self._layout()
            return

        if event.type == pygame.TEXTINPUT:
            # Numeric entry is handled from KEYDOWN so it is consistent across
            # pygame/SDL builds with different TEXTINPUT event behavior.
            return

        if event.type == pygame.KEYDOWN:
            self._handle_key(event)
            return

        if event.type == pygame.MOUSEWHEEL:
            position = pygame.mouse.get_pos()
            self.mouse_pos = position
            if self.view_rect.collidepoint(position):
                self._zoom_at(position, 1.12 if event.y > 0 else 1 / 1.12)
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            self.mouse_pos = event.pos
            if event.button == 2 and self.view_rect.collidepoint(event.pos):
                self.panning = True
                self.pan_anchor = (event.pos, self.pan_x, self.pan_y)
                return
            if event.button == 1:
                self._handle_click(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONUP:
            self.mouse_pos = event.pos
            if event.button == 2:
                self.panning = False
                self.pan_anchor = None
            elif event.button == 1 and self.drag_start is not None:
                self._finish_drawing(event.pos)
            return

        if event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            if self.panning and self.pan_anchor:
                anchor_pos, anchor_x, anchor_y = self.pan_anchor
                self.pan_x = anchor_x + event.pos[0] - anchor_pos[0]
                self.pan_y = anchor_y + event.pos[1] - anchor_pos[1]
                self._layout()
            elif self.drag_start is not None:
                point = self._screen_to_image(event.pos)
                if point is not None:
                    self.drag_current = point

    def _handle_key(self, event):
        if self.focus_field:
            modifiers = getattr(event, "mod", pygame.key.get_mods())
            if event.key == pygame.K_a and modifiers & pygame.KMOD_CTRL:
                self._set_field_value(self.focus_field, "")
            elif event.key == pygame.K_BACKSPACE:
                value = self._field_value(self.focus_field)
                self._set_field_value(self.focus_field, value[:-1])
            elif event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                self.focus_field = None
                pygame.key.stop_text_input()
            else:
                self._handle_text_input(getattr(event, "unicode", ""))
            return

        modifiers = pygame.key.get_mods()
        if event.key == pygame.K_z and modifiers & pygame.KMOD_CTRL:
            self._undo()
        elif event.key == pygame.K_y and modifiers & pygame.KMOD_CTRL:
            self._redo()
        elif event.key in (pygame.K_EQUALS, pygame.K_PLUS):
            self._zoom_at(self.view_rect.center, 1.12)
        elif event.key == pygame.K_MINUS:
            self._zoom_at(self.view_rect.center, 1 / 1.12)
        elif event.key == pygame.K_g:
            self.canvas.show_grid = not self.canvas.show_grid

    def _handle_text_input(self, text):
        if not self.focus_field:
            return
        if any(char not in "0123456789.-+" for char in text):
            return
        value = self._field_value(self.focus_field)
        self._set_field_value(self.focus_field, value + text)

    def _field_value(self, name):
        return self.tolerance_text if name == "tolerance" else self.fields[name]

    def _set_field_value(self, name, value):
        if name == "tolerance":
            self.tolerance_text = value
        else:
            self.fields[name] = value

    def _handle_click(self, position):
        if self.focus_field and not any(
            rect.collidepoint(position) for rect in self.field_rects.values()
        ):
            self.focus_field = None
            pygame.key.stop_text_input()

        for name, rect in self.top_buttons.items():
            if rect.collidepoint(position):
                self._run_top_action(name)
                return

        for tool, rect in self.tool_buttons.items():
            if rect.collidepoint(position):
                self._set_tool(tool)
                return

        for name, rect in self.color_buttons.items():
            if rect.collidepoint(position):
                colors = {
                    "teal": self.TEAL,
                    "blue": self.BLUE,
                    "orange": self.ORANGE,
                    "red": self.RED,
                }
                self.brush_color = colors[name]
                return

        if self.center_buttons:
            for name, rect in self.center_buttons.items():
                if rect.collidepoint(position):
                    if name == "zoom_in":
                        self._zoom_at(self.view_rect.center, 1.12)
                    elif name == "zoom_out":
                        self._zoom_at(self.view_rect.center, 1 / 1.12)
                    elif name == "grid":
                        self.canvas.show_grid = not self.canvas.show_grid
                    return

        for name, rect in self.field_rects.items():
            if rect.collidepoint(position):
                self.focus_field = name
                pygame.key.start_text_input()
                return

        for name, rect in self.right_buttons.items():
            if rect.collidepoint(position):
                if name == "connectivity":
                    self.connectivity = (
                        CONNECTIVITY_8 if self.connectivity == CONNECTIVITY_4
                        else CONNECTIVITY_4
                    )
                    return
                if name == "apply_transform":
                    self._apply_transform()
                    return

        point = self._screen_to_image(position)
        if point is not None:
            self._handle_canvas_click(point)
        elif self.view_rect.collidepoint(position):
            self.status = "Click on the displayed image area."

    def _run_top_action(self, action):
        if action == "open":
            self._open_image()
        elif action == "save":
            self._save_image()
        elif action == "undo":
            self._undo()
        elif action == "redo":
            self._redo()
        elif action == "reset":
            self._reset_image()
        elif action == "report":
            self._export_report()

    def _set_tool(self, tool):
        self.active_tool = tool
        self.drag_start = None
        self.drag_current = None
        self.measurement_points = []
        self.measurement_result = None
        self.circle_result = None
        self.ellipse_result = None
        labels = {
            "dda": "DDA line: drag between two points.",
            "bresenham": "Bresenham line: drag between two points.",
            "circle": "Circle: drag from the center to its edge.",
            "ellipse": "Ellipse: drag across its bounding box.",
            "rhombus": "Rhombus: drag across its horizontal and vertical radii.",
            "fill": "Flood Fill: click a seed pixel to fill its connected region.",
            "grayscale": "Grayscale: apply the conversion to the working image.",
            "cells": "Cell Analysis: count cells and report their measured areas.",
            "translate": "Enter X/Y offsets. Select Area Selection first to move one region; otherwise the full image moves.",
            "scale": "Enter scale factors. Select an area first to transform one region; otherwise the full image scales.",
            "rotate": "Enter an angle. Select an area first to transform one region; otherwise the full image rotates.",
            "distance": "Distance: click two points on the image.",
            "area": "Area Selection: click a seed to measure its connected region.",
            "diameter": "Diameter: click two points across the object.",
            "inspect": "Inspect: move over the image to read pixel coordinates and RGB.",
        }
        self.status = labels.get(tool, "Tool selected.")

        if tool == "grayscale":
            self._apply_grayscale()
        elif tool == "cells":
            self._analyze_cells()

    def _screen_to_image(self, position):
        self._layout()
        if not self.view_rect.collidepoint(position) or not self.display_rect.collidepoint(position):
            return None
        return self.canvas.screenToCanvas(
            position[0],
            position[1],
            self.display_rect.left,
            self.display_rect.top,
        )

    def _handle_canvas_click(self, point):
        x, y = point
        self.selected_pixel = point
        if self.active_tool == "inspect":
            pixel = self.canvas.getPixel(x, y)
            self.status = f"Pixel ({x}, {y}): RGB {tuple(int(v) for v in pixel)}."
        elif self.active_tool == "fill":
            self._fill_region(x, y)
        elif self.active_tool == "area":
            self._select_region(x, y)
        elif self.active_tool in self.MEASURE_TOOLS:
            self._measure_point(point)
        elif self.active_tool in self.DRAW_TOOLS:
            self.drag_start = point
            self.drag_current = point

    def _finish_drawing(self, screen_position):
        start = self.drag_start
        end = self._screen_to_image(screen_position) or self.drag_current
        self.drag_start = None
        self.drag_current = None
        if start is None or end is None:
            return
        try:
            self.canvas.saveState()
            self._record_action({"kind": "drawing", "tool": self.active_tool})
            self._invalidate_results()
            x1, y1 = start
            x2, y2 = end
            if self.active_tool == "dda":
                drawDDA(self.canvas, x1, y1, x2, y2, self.brush_color)
                self.status = "DDA line drawn."
            elif self.active_tool == "bresenham":
                drawBresenham(self.canvas, x1, y1, x2, y2, self.brush_color)
                self.status = "Bresenham line drawn."
            elif self.active_tool == "circle":
                radius = getRadius(x1, y1, x2, y2)
                drawCircle(self.canvas, x1, y1, radius, self.brush_color)
                self.circle_result = {
                    "radius": radius,
                    "diameter": circleDiameter(radius),
                    "area": circleArea(radius),
                    "circumference": circleCircumference(radius),
                }
                self.status = f"Circle drawn with radius {radius} px."
            elif self.active_tool == "ellipse":
                rx = max(1, abs(x2 - x1) // 2)
                ry = max(1, abs(y2 - y1) // 2)
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                drawEllipse(self.canvas, cx, cy, rx, ry, self.brush_color)
                self.ellipse_result = {"rx": rx, "ry": ry}
                self.status = f"Ellipse drawn with radii {rx} × {ry} px."
            elif self.active_tool == "rhombus":
                rx = max(1, abs(x2 - x1) // 2)
                ry = max(1, abs(y2 - y1) // 2)
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                drawRhombus(self.canvas, cx, cy, rx, ry, self.brush_color)
                self.ellipse_result = {"rhombus_rx": rx, "rhombus_ry": ry}
                self.status = f"Rhombus drawn with radii {rx} × {ry} px."
            self.canvas.updateSurface()
        except (TypeError, ValueError, IndexError) as error:
            self.canvas.undo()
            if self.action_history:
                self.action_history.pop()
            self.status = f"Could not draw shape: {error}"

    def _measure_point(self, point):
        self.measurement_points.append(point)
        if len(self.measurement_points) < 2:
            self.status = "Select the second point to finish the measurement."
            return
        first, second = self.measurement_points[:2]
        value = calculate_diameter(first, second)
        kind = "Diameter" if self.active_tool == "diameter" else "Distance"
        self.measurement_result = {
            "type": kind,
            "value": value,
            "points": [first, second],
        }
        self.measurement_points = []
        self.status = f"{kind}: {value:.2f} px."

    def _fill_region(self, x, y):
        try:
            background = self._image_background(self.canvas.buffer.pixels)
            result = floodFill(
                self.canvas,
                x,
                y,
                self.brush_color,
                tolerance=self._tolerance_value(),
                connectivity=self.connectivity,
            )
            if not result.success:
                self.status = result.reason or "Seed is outside the image."
                return
            layer = SelectionLayer.extract(
                self.canvas.buffer.pixels, result.mask, result.bounding_box, background,
            )
            state = (layer, result)
            if result.changed:
                self._record_action({"kind": "fill", "tool": "Flood Fill", "layer_after": state})
                self._invalidate_results(keep_region=True)
            self.selected_pixel = (x, y)
            self.layer_state = state
            self.region_result = result
            self.region_overlay_enabled = True
            self.status = f"{result.count} pixels selected. Transforms move this filled region."
        except (TypeError, ValueError) as error:
            self.status = f"Flood Fill failed: {error}"

    def _select_region(self, x, y):
        try:
            if (
                self.layer_state is not None and self.canvas.isInside(x, y)
                and self.layer_state[1].mask[y, x]
            ):
                self.region_result = self.layer_state[1]
                self.region_overlay_enabled = True
                self.status = "Moving selection is active."
                return
            selection_image = self.canvas.buffer.pixels
            result = findFloodRegion(
                selection_image,
                x,
                y,
                tolerance=self._tolerance_value(),
                connectivity=self.connectivity,
            )
            if self.layer_state is not None and result.success:
                self.layer_state = None
            self.region_result = result
            self.region_overlay_enabled = result.success
            self.status = (
                f"Selected {result.count} connected pixels."
                if result.success else result.reason
            )
        except (TypeError, ValueError) as error:
            self.status = f"Area selection failed: {error}"

    def _tolerance_value(self):
        value = float(self.tolerance_text)
        if not math.isfinite(value) or value < 0:
            raise ValueError("Tolerance must be a finite, non-negative number.")
        return value

    def _apply_grayscale(self):
        try:
            gray = toGrayscale(self.canvas.buffer.pixels)
            rgb = grayscaleToRGB(gray)
            self._apply_image_edit(rgb, {"kind": "processing", "tool": "Grayscale"})
            self.status = "Grayscale conversion applied. The source image remains the reset baseline."
        except (TypeError, ValueError) as error:
            self.status = f"Grayscale conversion failed: {error}"

    def _analyze_cells(self):
        try:
            result = count_cells(self.canvas.buffer.pixels.copy())
            self.cell_result = {
                "cell_count": int(result["cell_count"]),
                "cell_areas": [int(area) for area in result["cell_areas"]],
            }
            self.status = (
                f"Cell analysis complete: {self.cell_result['cell_count']} cells. "
                "The backend returns counts and areas, not segmentation labels."
            )
        except (TypeError, ValueError, KeyError) as error:
            self.cell_result = None
            self.status = f"Cell analysis failed: {error}"

    def _apply_transform(self):
        try:
            selected = self.layer_state is not None or (
                self.region_result is not None
                and self.region_overlay_enabled
                and self.region_result.success
                and bool(self.region_result.mask.any())
            )
            transformed_mask = None
            next_layer = None
            center = self._selection_center() if selected else (
                (self.canvas.width - 1) / 2, (self.canvas.height - 1) / 2,
            )
            if self.active_tool == "translate":
                tx, ty = float(self.fields["tx"]), float(self.fields["ty"])
                matrix = translationMatrix(tx, ty)
                operation = {
                    "kind": "transform",
                    "name": "Translation",
                    "parameters": {
                        "tx": tx,
                        "ty": ty,
                        "unit": "px",
                        "target": "selected region" if selected else "whole image",
                    },
                }
            elif self.active_tool == "scale":
                sx, sy = float(self.fields["sx"]), float(self.fields["sy"])
                matrix = scalingMatrix(sx, sy, *center)
                operation = {
                    "kind": "transform",
                    "name": "Scaling",
                    "parameters": {
                        "sx": sx,
                        "sy": sy,
                        "target": "selected region" if selected else "whole image",
                    },
                }
            elif self.active_tool == "rotate":
                angle = float(self.fields["angle"])
                matrix = rotationMatrix(angle, *center)
                operation = {
                    "kind": "transform",
                    "name": "Rotation",
                    "parameters": {
                        "angle": angle,
                        "unit": "degrees",
                        "target": "selected region" if selected else "whole image",
                    },
                }
            else:
                return
            if selected:
                image, transformed_mask, next_layer = self._transform_selected_region(matrix)
            else:
                previous = self.action_history[-1] if self.action_history else {}
                state = previous.get("whole_transform")
                if state is None:
                    source = self.canvas.buffer.getImageCopy()
                    background = self._image_background(source)
                else:
                    source, previous_matrix, background = state
                    matrix = matrix @ previous_matrix
                image = applyMatrixToImage(source, matrix, background=background)
                operation["whole_transform"] = (source, matrix, background)
            self._apply_image_edit(image, operation, keep_region=selected)
            if selected and transformed_mask is not None:
                self._update_selected_region(transformed_mask)
                self.layer_state = (next_layer, self.region_result)
                operation["layer_after"] = self.layer_state
            target = "selected region" if selected else "whole image"
            self.status = f"{operation['name']} applied to the {target}."
            if next_layer is not None and not transformed_mask.any():
                self.status += " Selection is outside the image. Move it back or undo."
        except (TypeError, ValueError, OverflowError) as error:
            self.status = f"Transformation failed: {error}"

    def _transform_selected_region(self, matrix):
        if self.layer_state is not None:
            layer, _ = self.layer_state
        else:
            source = self.canvas.buffer.pixels
            mask = self.region_result.mask
            layer = SelectionLayer.extract(
                source, mask, self.region_result.bounding_box, self._image_background(source),
            )
        return layer.transform(matrix)

    def _selection_center(self):
        if self.layer_state is not None:
            return self.layer_state[0].center
        x0, y0, x1, y1 = self.region_result.bounding_box
        return (x0 + x1) / 2, (y0 + y1) / 2

    @staticmethod
    def _image_background(image):
        """Estimate the image's outside color from the most common border pixel."""
        border = np.concatenate((image[0], image[-1], image[:, 0], image[:, -1]))
        colors, counts = np.unique(border, axis=0, return_counts=True)
        return tuple(int(channel) for channel in colors[int(np.argmax(counts))])

    def _update_selected_region(self, mask):
        ys, xs = np.nonzero(mask)
        bounds = None
        if len(xs):
            bounds = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        self.region_result = replace(
            self.region_result, mask=mask, count=len(xs),
            bounding_box=bounds,
        )
        self.region_overlay_enabled = True

    def _apply_image_edit(self, image, operation, keep_region=False):
        pixels = np.asarray(image)
        if pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3:
            raise ValueError("Image operation did not return RGB uint8 pixels.")
        self.canvas.saveState()
        old_size = self.canvas.buffer.getDimensions()
        self.canvas.buffer.restoreImage(pixels)
        self.canvas.updateSurface()
        self._record_action(operation)
        self._invalidate_results(keep_region=keep_region)
        if self.canvas.buffer.getDimensions() != old_size:
            self._fit_image_to_view()

    def _record_action(self, operation):
        if self.layer_state is not None:
            operation["layer_before"] = self.layer_state
        self.action_history.append(operation)
        if len(self.action_history) > 30:
            expired = self.action_history[-31]
            expired.pop("layer_before", None)
            expired.pop("layer_after", None)
            expired.pop("whole_transform", None)
        self.redo_actions.clear()

    def _invalidate_results(self, keep_region=False):
        self.cell_result = None
        self.measurement_result = None
        self.measurement_points = []
        self.circle_result = None
        self.ellipse_result = None
        if not keep_region:
            self.layer_state = None
            self.region_result = None
            self.region_overlay_enabled = False

    def _undo(self):
        if not self.canvas.undo_stack:
            self.status = "Nothing to undo."
            return
        old_size = self.canvas.buffer.getDimensions()
        self.canvas.undo()
        action = {}
        if self.action_history:
            action = self.action_history.pop()
            self.redo_actions.append(action)
        self._invalidate_results()
        self._restore_layer(action.get("layer_before"))
        if self.canvas.buffer.getDimensions() != old_size:
            self._fit_image_to_view()
        self.status = "Last image edit undone."

    def _redo(self):
        if not self.canvas.redo_stack:
            self.status = "Nothing to redo."
            return
        old_size = self.canvas.buffer.getDimensions()
        self.canvas.redo()
        action = {}
        if self.redo_actions:
            action = self.redo_actions.pop()
            self.action_history.append(action)
        self._invalidate_results()
        self._restore_layer(action.get("layer_after"))
        if self.canvas.buffer.getDimensions() != old_size:
            self._fit_image_to_view()
        self.status = "Image edit restored."

    def _restore_layer(self, state):
        if state is not None:
            self.layer_state = state
            self.region_result = state[1]
            self.region_overlay_enabled = True

    def _reset_image(self):
        if self.canvas.original_image is None:
            self.status = "There is no source image to reset."
            return
        self.canvas.reset()
        self._record_action({"kind": "reset", "name": "Reset to source"})
        self._invalidate_results()
        self._fit_image_to_view()
        self.status = "Working image reset to the loaded source."

    def _open_image(self):
        root = None
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.askopenfilename(
                title="Open medical image",
                filetypes=[("Supported images", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")],
            )
            if not path:
                self.status = "Image open cancelled."
                return
            image = loadMedicalImage(path)
            self.canvas.setOriginalImage(image)
            self.current_filename = Path(path).name
            self.zoom = 1.0
            self.action_history.clear()
            self.redo_actions.clear()
            self._invalidate_results()
            self._fit_image_to_view()
            self.status = f"Loaded {self.current_filename} ({image.shape[1]} × {image.shape[0]} px)."
        except Exception as error:
            self.status = f"Could not open image: {error}"
        finally:
            if root is not None:
                root.destroy()

    def _save_image(self):
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            default_name = Path(self.current_filename or "analysis.png").stem + "_annotated.png"
            path = filedialog.asksaveasfilename(
                title="Save image",
                defaultextension=".png",
                initialfile=default_name,
                filetypes=[("PNG image", "*.png"), ("JPEG image", "*.jpg *.jpeg"), ("BMP image", "*.bmp")],
            )
            root.destroy()
            if not path:
                self.status = "Image save cancelled."
                return
            pygame.image.save(self._composite_surface(), path)
            self.status = f"Saved annotated image to {Path(path).name}."
        except Exception as error:
            self.status = f"Could not save image: {error}"

    def _export_report(self):
        root = None
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.asksaveasfilename(
                title="Export analysis report",
                defaultextension=".csv",
                initialfile="medical_image_analysis_report.csv",
                filetypes=[("CSV report", "*.csv")],
            )
            if not path:
                self.status = "Report export cancelled."
                return
            region = None
            if self.region_result is not None:
                region = {
                    "success": self.region_result.success,
                    "area": calculate_area(self.region_result),
                    "percentage": calculate_area_percentage(
                        self.region_result, self.canvas.buffer.pixels
                    ),
                    "bounding_box": self.region_result.bounding_box,
                    "tolerance": self.region_result.tolerance,
                    "connectivity": self.region_result.connectivity,
                }
            export_report_csv(
                path,
                image_filename=self.current_filename,
                image_shape=self.canvas.buffer.pixels.shape,
                cell_result=self.cell_result,
                region_result=region,
                measurement=self.measurement_result or self.circle_result or self.ellipse_result,
                transformations=self._effective_transformations(),
            )
            self.status = f"Report exported to {Path(path).name}."
        except Exception as error:
            self.status = f"Could not export report: {error}"
        finally:
            if root is not None:
                root.destroy()

    def _effective_transformations(self):
        since_reset = []
        for action in self.action_history:
            if action.get("kind") == "reset":
                since_reset.clear()
            elif action.get("kind") == "transform":
                since_reset.append(action)
        return since_reset

    def _zoom_at(self, position, factor):
        self._layout()
        old_zoom = self.zoom
        fit = min(self.view_rect.width / self.canvas.width,
                  self.view_rect.height / self.canvas.height)
        new_zoom = max(min(0.05, fit), min(8.0, old_zoom * factor))
        if new_zoom == old_zoom:
            return
        image_x = (position[0] - self.display_rect.left) / old_zoom
        image_y = (position[1] - self.display_rect.top) / old_zoom
        self.zoom = new_zoom
        self.canvas.zoom = new_zoom
        self.canvas.updateSurface()
        width = self.canvas.width * new_zoom
        height = self.canvas.height * new_zoom
        self.pan_x = position[0] - (self.view_rect.centerx - width / 2 + image_x * new_zoom)
        self.pan_y = position[1] - (self.view_rect.centery - height / 2 + image_y * new_zoom)
        self._layout()

    def _composite_surface(self):
        pixels = self.canvas.buffer.pixels.copy()
        if self.layer_state is None and self.region_overlay_enabled and self.region_result.success:
            mask = self.region_result.mask
            alpha = 0.42
            color = np.asarray(self.brush_color, dtype=np.float64)
            pixels[mask] = np.clip(
                pixels[mask].astype(np.float64) * (1 - alpha) + color * alpha,
                0,
                255,
            ).astype(np.uint8)
        surface = pygame.surfarray.make_surface(pixels.swapaxes(0, 1))
        if self.measurement_result and len(self.measurement_result.get("points", [])) == 2:
            p1, p2 = self.measurement_result["points"]
            pygame.draw.line(surface, self.ORANGE, p1, p2, 2)
            pygame.draw.circle(surface, self.ORANGE, p1, 4)
            pygame.draw.circle(surface, self.ORANGE, p2, 4)
        return surface

    def _draw(self):
        self._layout()
        self.screen.fill(self.BG)
        self._draw_header()
        self._draw_left_panel()
        self._draw_center_panel()
        self._draw_right_panel()
        self._draw_footer()

    def _draw_header(self):
        width = self.screen.get_width()
        pygame.draw.rect(self.screen, self.HEADER, pygame.Rect(0, 0, width, self.HEADER_HEIGHT))
        title_font = pygame.font.SysFont("segoeui", 21, bold=True)
        subtitle_font = pygame.font.SysFont("segoeui", 11)
        self._text("MEDICAL IMAGE ANALYSIS", 18, 11, title_font, (255, 255, 255))
        self._text("COMPUTER GRAPHICS WORKSPACE", 19, 38, subtitle_font, (182, 216, 210))

        actions = (("open", "Open"), ("save", "Save Image"), ("undo", "Undo"),
                   ("redo", "Redo"), ("reset", "Reset"), ("report", "Export CSV"))
        widths = {"open": 68, "save": 92, "undo": 68, "redo": 68, "reset": 72, "report": 96}
        x = width - 14
        self.top_buttons = {}
        for name, label in reversed(actions):
            button_width = widths[name]
            x -= button_width
            rect = pygame.Rect(x, 16, button_width, 34)
            self.top_buttons[name] = rect
            active = name in ("open", "report")
            self._button(rect, label, active=active, dark=True)
            x -= 8

    def _draw_left_panel(self):
        self._panel(self.left_panel)
        self._text("Tools", self.left_panel.x + 14, self.left_panel.y + 13, self.font(18, True), self.INK)
        self._text("Select an operation", self.left_panel.x + 14, self.left_panel.y + 36, self.font(12), self.MUTED)

        self.tool_buttons = {}
        y = self.left_panel.y + 62
        for group, tools in self.TOOL_GROUPS:
            self._text(group, self.left_panel.x + 14, y, self.font(10, True), self.TEAL)
            y += 21
            for label, tool in tools:
                rect = pygame.Rect(self.left_panel.x + 10, y, self.left_panel.width - 20, 28)
                self.tool_buttons[tool] = rect
                self._button(rect, label, active=self.active_tool == tool, compact=True)
                y += 31
            y += 7

        y += 3
        self._text("ANNOTATION COLOR", self.left_panel.x + 14, y, self.font(10, True), self.MUTED)
        y += 20
        self.color_buttons = {}
        for name, color in (("teal", self.TEAL), ("blue", self.BLUE), ("orange", self.ORANGE), ("red", self.RED)):
            rect = pygame.Rect(self.left_panel.x + 16 + len(self.color_buttons) * 43, y, 32, 22)
            self.color_buttons[name] = rect
            pygame.draw.rect(self.screen, color, rect, border_radius=5)
            border = (24, 55, 54) if self.brush_color == color else self.BORDER
            pygame.draw.rect(self.screen, border, rect, 2 if self.brush_color == color else 1, border_radius=5)

    def _draw_center_panel(self):
        self._panel(self.center_panel)
        self._text("Image Workspace", self.center_panel.x + 14, self.center_panel.y + 12, self.font(16, True), self.INK)
        name = self.current_filename or "Untitled canvas"
        self._text(name, self.center_panel.x + 165, self.center_panel.y + 15, self.font(11), self.MUTED)

        self.center_buttons = {}
        controls = (("zoom_out", "−", 32), ("zoom_in", "+", 32), ("grid", "Grid", 54))
        x = self.center_panel.right - 12
        for key, label, button_width in controls:
            x -= button_width
            rect = pygame.Rect(x, self.center_panel.y + 10, button_width, 30)
            self.center_buttons[key] = rect
            self._button(rect, label, active=(key == "grid" and self.canvas.show_grid), compact=True)
            x -= 6

        self._text(f"{self.zoom * 100:.0f}%", x - 42, self.center_panel.y + 17, self.font(11, True), self.TEAL)

        pygame.draw.rect(self.screen, self.CANVAS_BG, self.view_rect, border_radius=6)
        old_clip = self.screen.get_clip()
        self.screen.set_clip(self.view_rect)
        if self.region_overlay_enabled or self.measurement_result:
            base_surface = self._composite_surface()
            display = pygame.transform.scale(base_surface, self.display_rect.size)
        else:
            display = self.canvas.display_surface
        self.screen.blit(display, self.display_rect.topleft)

        if self.canvas.show_grid:
            self.canvas.drawGrid(self.screen, self.display_rect.left, self.display_rect.top)

        pygame.draw.rect(self.screen, (174, 196, 193), self.display_rect, 1)
        self._draw_preview()
        self.screen.set_clip(old_clip)

        image_h, image_w = self.canvas.buffer.pixels.shape[:2]
        footer = f"{image_w} × {image_h} px    •    Middle-drag to pan    •    Wheel to zoom"
        self._text(footer, self.center_panel.x + 15, self.center_panel.bottom - 22, self.font(10), self.MUTED)

    def _draw_preview(self):
        if self.drag_start is None:
            return
        start = self._image_to_screen(self.drag_start)
        end = self._image_to_screen(self.drag_current or self.drag_start)
        if self.active_tool in ("dda", "bresenham"):
            pygame.draw.line(self.screen, self.brush_color, start, end, 2)
        elif self.active_tool == "circle":
            radius = int(math.hypot(end[0] - start[0], end[1] - start[1]))
            pygame.draw.circle(self.screen, self.brush_color, start, radius, 1)
        else:
            rect = pygame.Rect(start, (end[0] - start[0], end[1] - start[1]))
            rect.normalize()
            if self.active_tool == "ellipse":
                pygame.draw.ellipse(self.screen, self.brush_color, rect, 1)
            elif self.active_tool == "rhombus":
                points = ((rect.centerx, rect.top), (rect.right, rect.centery),
                          (rect.centerx, rect.bottom), (rect.left, rect.centery))
                pygame.draw.polygon(self.screen, self.brush_color, points, 1)

    def _image_to_screen(self, point):
        return (
            round(self.display_rect.left + point[0] * self.zoom),
            round(self.display_rect.top + point[1] * self.zoom),
        )

    def _draw_right_panel(self):
        self._panel(self.right_panel)
        self._next_field_rects = {}
        self._next_right_buttons = {}
        x = self.right_panel.x + 14
        y = self.right_panel.y + 13
        self._text("Properties & Results", x, y, self.font(17, True), self.INK)
        y += 33
        y = self._section_label("IMAGE", x, y)
        h, w = self.canvas.buffer.pixels.shape[:2]
        y = self._property(f"Dimensions", f"{w} × {h} px", x, y)
        y = self._property("Zoom", f"{self.zoom * 100:.0f}%", x, y)
        y = self._property("Source", self.current_filename or "Unsaved canvas", x, y, wrap=True)

        y += 8
        has_tool_controls = self.active_tool in ("fill", "area") or self.active_tool in self.TRANSFORM_TOOLS
        if has_tool_controls or (self.active_tool == "cells" and self.cell_result is None):
            y = self._section_label(self._tool_title(), x, y)
        if self.active_tool in ("fill", "area"):
            y = self._draw_field("tolerance", "RGB tolerance", x, y, 70)
            rect = pygame.Rect(x, y, self.right_panel.width - 28, 29)
            self._next_right_buttons["connectivity"] = rect
            self._button(rect, f"Connectivity: {self.connectivity}-connected", compact=True)
            y += 37
        elif self.active_tool in self.TRANSFORM_TOOLS:
            if self.active_tool == "translate":
                y = self._draw_field("tx", "Horizontal (px)", x, y, 68)
                y = self._draw_field("ty", "Vertical (px)", x, y, 68)
                self._text(
                    "+X right, -X left; +Y down, -Y up",
                    x,
                    y + 1,
                    self.font(10),
                    self.MUTED,
                )
                y += 18
            elif self.active_tool == "scale":
                y = self._draw_field("sx", "Horizontal factor", x, y, 68)
                y = self._draw_field("sy", "Vertical factor", x, y, 68)
            else:
                y = self._draw_field("angle", "Angle (degrees)", x, y, 68)
            target_hint = (
                "Target: selected region (moves over the image)"
                if self.region_overlay_enabled
                else "Target: whole image; select an area to isolate one cell"
            )
            self._text(target_hint, x, y + 1, self.font(9), self.MUTED)
            y += 14
            self._text("Click a value; Ctrl+A replaces it; Enter finishes.", x, y, self.font(9), self.MUTED)
            y += 14
            rect = pygame.Rect(x, y + 1, self.right_panel.width - 28, 31)
            self._next_right_buttons["apply_transform"] = rect
            self._button(rect, "Apply to working image", active=True, compact=True)
            y += 40

        if self.region_result is not None:
            y += 7
            y = self._section_label("REGION RESULT", x, y)
            area = calculate_area(self.region_result)
            percent = calculate_area_percentage(self.region_result, self.canvas.buffer.pixels)
            y = self._property("Selected pixels / area", f"{area} px²", x, y)
            y = self._property("Image percentage", f"{percent:.2f}%", x, y)
            y = self._property("Bounding box", str(self.region_result.bounding_box or "—"), x, y, wrap=True)
            y = self._property("Tolerance / connectivity", f"{self.region_result.tolerance:g} / {self.region_result.connectivity}", x, y)

        if self.cell_result is not None:
            y += 7
            y = self._section_label("CELL ANALYSIS", x, y)
            y = self._property("Detected cells", str(self.cell_result["cell_count"]), x, y)
            areas = self.cell_result["cell_areas"]
            if areas:
                y = self._property("Cell areas", ", ".join(f"{a} px²" for a in areas[:7]), x, y, wrap=True)
                if len(areas) > 7:
                    y = self._property("Additional areas", str(len(areas) - 7), x, y)
            else:
                y = self._property("Cell areas", "No cells detected", x, y)
            y = self._property("Segmentation overlay", "Not returned by backend", x, y, wrap=True)

        if self.measurement_result is not None:
            y += 7
            y = self._section_label("MEASUREMENT", x, y)
            y = self._property(self.measurement_result["type"], f"{self.measurement_result['value']:.2f} px", x, y)

        if self.circle_result is not None:
            y += 7
            y = self._section_label("CIRCLE", x, y)
            y = self._property("Radius", f"{self.circle_result['radius']} px", x, y)
            y = self._property("Diameter", f"{self.circle_result['diameter']} px", x, y)
            y = self._property("Area", f"{self.circle_result['area']:.2f} px²", x, y)
            y = self._property("Circumference", f"{self.circle_result['circumference']:.2f} px", x, y)

        if self.ellipse_result is not None:
            y += 7
            y = self._section_label("SHAPE", x, y)
            if "rx" in self.ellipse_result:
                y = self._property("Horizontal radius", f"{self.ellipse_result['rx']} px", x, y)
                y = self._property("Vertical radius", f"{self.ellipse_result['ry']} px", x, y)
            else:
                y = self._property("Rhombus radii", f"{self.ellipse_result['rhombus_rx']} × {self.ellipse_result['rhombus_ry']} px", x, y)

        y += 8
        if self.selected_pixel is not None:
            px = self.canvas.getPixel(*self.selected_pixel)
            if px is not None:
                y = self._section_label("PIXEL", x, y)
                y = self._property("Coordinates", f"({self.selected_pixel[0]}, {self.selected_pixel[1]})", x, y)
                y = self._property("RGB", str(tuple(int(v) for v in px)), x, y)

        self.field_rects = self._next_field_rects
        self.right_buttons = self._next_right_buttons

    def _tool_title(self):
        names = {
            "inspect": "IMAGE INSPECTOR", "dda": "DDA LINE", "bresenham": "BRESENHAM LINE",
            "circle": "CIRCLE TOOL", "ellipse": "ELLIPSE TOOL", "rhombus": "RHOMBUS TOOL",
            "fill": "FLOOD FILL", "area": "AREA SELECTION", "grayscale": "GRAYSCALE",
            "cells": "CELL ANALYSIS", "translate": "TRANSLATION", "scale": "SCALING",
            "rotate": "ROTATION", "distance": "DISTANCE", "diameter": "DIAMETER",
        }
        return names.get(self.active_tool, "PROPERTIES")

    def _draw_field(self, name, label, x, y, width):
        self._text(label, x, y + 3, self.font(11), self.MUTED)
        rect = pygame.Rect(self.right_panel.right - width - 14, y, width, 27)
        pygame.draw.rect(self.screen, self.PANEL, rect, border_radius=4)
        pygame.draw.rect(
            self.screen,
            self.TEAL if self.focus_field == name else self.BORDER,
            rect,
            1,
            border_radius=4,
        )
        value = self._field_value(name)
        self._text(value or "", rect.x + 7, rect.y + 5, self.font(11), self.INK)
        self._next_field_rects[name] = rect
        return y + 33

    def _section_label(self, title, x, y):
        pygame.draw.line(self.screen, self.BORDER, (x, y + 7), (self.right_panel.right - 14, y + 7), 1)
        self._text(title, x, y + 12, self.font(10, True), self.TEAL)
        return y + 31

    def _property(self, label, value, x, y, wrap=False):
        self._text(label, x, y, self.font(10), self.MUTED)
        if wrap:
            lines = self._wrap(value, self.font(11), self.right_panel.width - 34)
            for index, line in enumerate(lines[:2]):
                self._text(line, x + 1, y + 13 + index * 13, self.font(11), self.INK)
            return y + 16 + min(len(lines), 2) * 13
        self._text(value, self.right_panel.right - 14, y, self.font(11, True), self.INK, right=True)
        return y + 27

    def _draw_footer(self):
        height = self.screen.get_height()
        pygame.draw.rect(self.screen, self.HEADER, pygame.Rect(0, height - self.FOOTER_HEIGHT, self.screen.get_width(), self.FOOTER_HEIGHT))
        footer_font = self.font(11)
        status = f"{self._tool_title()}  •  {self.status}"
        status = self._fit_text(status, footer_font, self.screen.get_width() - 360)
        self._text(status, 13, height - 24, footer_font, (239, 248, 246))
        point = self._screen_to_image(self.mouse_pos)
        if point is not None:
            pixel = self.canvas.getPixel(*point)
            rgb = tuple(int(v) for v in pixel) if pixel is not None else None
            info = f"x {point[0]}   y {point[1]}   RGB {rgb}"
        else:
            info = "No pixel under cursor"
        self._text(info, self.screen.get_width() - 14, height - 24, self.font(11), (204, 226, 222), right=True)

    def _panel(self, rect):
        pygame.draw.rect(self.screen, self.PANEL, rect, border_radius=8)
        pygame.draw.rect(self.screen, self.BORDER, rect, 1, border_radius=8)

    def _button(self, rect, label, active=False, compact=False, dark=False):
        if dark:
            fill = (23, 101, 94) if active else (31, 49, 66)
            border = (74, 137, 137)
            color = self.INK
        else:
            fill = self.TEAL_LIGHT if active else (31, 45, 64)
            border = self.TEAL if active else self.BORDER
            color = self.TEAL if active else self.INK
        pygame.draw.rect(self.screen, fill, rect, border_radius=5)
        pygame.draw.rect(self.screen, border, rect, 1, border_radius=5)
        font = self.font(11 if compact else 12, active)
        surface = font.render(label, True, color)
        self.screen.blit(surface, surface.get_rect(center=rect.center))

    def _text(self, value, x, y, font, color, right=False):
        surface = font.render(str(value), True, color)
        rect = surface.get_rect()
        if right:
            rect.topright = (x, y)
        else:
            rect.topleft = (x, y)
        self.screen.blit(surface, rect)

    @staticmethod
    def font(size, bold=False):
        return pygame.font.SysFont("segoeui", size, bold=bold)

    @staticmethod
    def _wrap(value, font, max_width):
        words = str(value).split()
        lines = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and font.size(candidate)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines

    @staticmethod
    def _fit_text(value, font, max_width):
        value = str(value)
        if font.size(value)[0] <= max_width:
            return value
        suffix = "…"
        while value and font.size(value + suffix)[0] > max_width:
            value = value[:-1]
        return value.rstrip() + suffix


def main():
    """Create and run the desktop application."""
    MedicalImageAnalysisApp().run()


if __name__ == "__main__":
    main()
