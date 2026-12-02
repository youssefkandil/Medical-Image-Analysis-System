import pygame
import math
from measurements import count_cells
from canvas import Canvas
from algorithms.line_algorithms import drawDDA, drawBresenham
import numpy as np
from PIL import Image
import tkinter as tk
from tkinter import filedialog

pygame.init()

# ==========================================
# WINDOW
# ==========================================

WIDTH = 1200
HEIGHT = 780

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("MediScan | Medical Image Analysis")

clock = pygame.time.Clock()

# ==========================================
# PREMIUM COLOR PALETTE
# ==========================================

BG = (12, 18, 29)
HEADER = (18, 27, 42)
PANEL = (23, 34, 51)
CARD = (31, 45, 64)
CARD_HOVER = (39, 56, 77)

BORDER = (49, 69, 91)

WHITE = (242, 247, 255)
MUTED = (151, 170, 193)

TEAL = (36, 220, 194)
BLUE = (65, 145, 255)
PURPLE = (158, 113, 255)

RED = (255, 91, 105)
GREEN = (54, 205, 145)
YELLOW = (255, 190, 80)

# ==========================================
# FONTS
# ==========================================

font_title = pygame.font.Font(None, 34)
font_heading = pygame.font.Font(None, 27)
font_normal = pygame.font.Font(None, 22)
font_small = pygame.font.Font(None, 19)
font_tiny = pygame.font.Font(None, 17)

# ==========================================
# CANVAS
# ==========================================

CANVAS_WIDTH = 500
CANVAS_HEIGHT = 500

canvas = Canvas(CANVAS_WIDTH, CANVAS_HEIGHT)
loaded_image = None
cell_analysis_result = None
def load_test_image():
    global loaded_image, cell_analysis_result

    root = tk.Tk()
    root.withdraw()

    root.attributes("-topmost", True)

    file_path = filedialog.askopenfilename(
        title="Select Medical Image",
        filetypes=[
            ("Image Files", "*.png *.jpg *.jpeg *.bmp"),
            ("All Files", "*.*")
        ]
    )

    root.destroy()

    if not file_path:
        return

    try:
        image = Image.open(file_path).convert("RGB")

        loaded_image = np.array(image, dtype=np.uint8)

        cell_analysis_result = None

        canvas.setOriginalImage(loaded_image)

    except Exception as error:
        print("Error loading image:", error)


def analyze_cells():
    global cell_analysis_result

    if loaded_image is None:
        print("No image loaded. Please load an image first.")
        return

    result = count_cells(
        loaded_image,
        return_labels=True
    )

    cell_analysis_result = result

    labels = result["labels"]
    visualization = loaded_image.copy()

    colors = [
        (255, 90, 100),
        (50, 180, 255),
        (60, 220, 150),
        (180, 120, 255),
        (255, 190, 70),
    ]

    cell_ids = np.unique(labels)
    cell_ids = cell_ids[cell_ids > 0]

    for cell_id in cell_ids:
        mask = labels == cell_id
        color = colors[(int(cell_id) - 1) % len(colors)]
        visualization[mask] = color

    canvas.setOriginalImage(visualization)


def draw_cell_analysis_results():

    result_panel = pygame.Rect(855, 438, 310, 130)
    draw_panel(result_panel, CARD, 12)

    draw_section_title(
        "CELL ANALYSIS RESULTS", 870, 450
    )

    if cell_analysis_result is None:

        draw_text(
            "No analysis performed yet.",
            870, 485, font_tiny, MUTED
        )

        draw_text(
            "Load an image and click Analyze Cells.",
            870, 510, font_tiny, MUTED
        )

        return

    result = cell_analysis_result

    draw_text(
        f"Total Cells: {result['cell_count']}",
        870, 480, font_small, TEAL
    )

    y = 505
    max_visible = 2

    for index, area in enumerate(
        result["cell_areas"][:max_visible], start=1
    ):

        percentage = (
            area / (loaded_image.shape[0] * loaded_image.shape[1])
        ) * 100

        draw_text(
            f"Cell {index}: {area} px ({percentage:.1f}%)",
            870, y, font_tiny, WHITE
        )

        y += 22

    remaining = len(result["cell_areas"]) - max_visible

    if remaining > 0:

        draw_text(
            f"+ {remaining} more cells",
            870, y, font_tiny, MUTED
        )



canvas.show_grid = True

brush_color = RED
drawing = False
previous_point = None
selected_pixel = None

# Line measurement tool
line_mode = False
line_algorithm = "DDA"
line_start = None
line_length = None

# ==========================================
# LAYOUT
# ==========================================

LEFT_PANEL = pygame.Rect(20, 95, 170, 640)
CENTER_PANEL = pygame.Rect(205, 95, 620, 640)
RIGHT_PANEL = pygame.Rect(840, 95, 340, 640)

VIEW_AREA = pygame.Rect(220, 175, 590, 540)

buttons = {
    "clear": pygame.Rect(860, 182, 145, 34),
    "reset": pygame.Rect(1015, 182, 145, 34),
    "load_image": pygame.Rect(620, 105, 185, 30),
"analyze_cells": pygame.Rect(620, 140, 185, 30),
    "zoom_in": pygame.Rect(860, 250, 85, 34),
    "zoom_out": pygame.Rect(955, 250, 85, 34),
    "undo": pygame.Rect(1050, 250, 110, 34),

    "redo": pygame.Rect(860, 292, 85, 34),
    "grid": pygame.Rect(955, 292, 205, 34),

    "red": pygame.Rect(860, 388, 42, 34),
    "blue": pygame.Rect(916, 388, 42, 34),
    "green": pygame.Rect(972, 388, 42, 34),
}

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def draw_text(text, x, y, font, color=WHITE):

    surface = font.render(text, True, color)
    screen.blit(surface, (x, y))


def draw_panel(rect, color=PANEL, radius=13):

    pygame.draw.rect(
        screen, color, rect, border_radius=radius
    )

    pygame.draw.rect(
        screen, BORDER, rect, 1, border_radius=radius
    )


def draw_button(rect, label, active=False, accent=TEAL):

    color = CARD_HOVER if active else CARD

    pygame.draw.rect(
        screen, color, rect, border_radius=8
    )

    pygame.draw.rect(
        screen,
        accent if active else BORDER,
        rect,
        1,
        border_radius=8
    )

    label_surface = font_small.render(
        label, True, WHITE
    )

    screen.blit(
        label_surface,
        (
            rect.centerx - label_surface.get_width() // 2,
            rect.centery - label_surface.get_height() // 2
        )
    )


def draw_section_title(title, x, y):

    pygame.draw.rect(
        screen, TEAL,
        pygame.Rect(x, y + 2, 3, 17),
        border_radius=2
    )

    draw_text(title, x + 12, y, font_small, WHITE)


def draw_color_button(rect, color, selected):

    pygame.draw.rect(
        screen, color, rect, border_radius=8
    )

    pygame.draw.rect(
        screen,
        WHITE if selected else BORDER,
        rect,
        2 if selected else 1,
        border_radius=8
    )


def get_canvas_position():

    scaled_width = canvas.display_surface.get_width()
    scaled_height = canvas.display_surface.get_height()

    x = VIEW_AREA.centerx - scaled_width // 2
    y = VIEW_AREA.centery - scaled_height // 2

    return x, y


# ==========================================
# MAIN LOOP
# ==========================================

running = True

while running:

    canvas.updateSurface()

    canvas_x, canvas_y = get_canvas_position()

    # ======================================
    # EVENTS
    # ======================================

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            mods = pygame.key.get_mods()

            if event.key == pygame.K_l:

                line_mode = not line_mode
                line_start = None
                line_length = None
                drawing = False
                previous_point = None

            elif event.key == pygame.K_1:

                line_algorithm = "DDA"

            elif event.key == pygame.K_2:

                line_algorithm = "Bresenham"

            elif event.key == pygame.K_g:

                canvas.show_grid = not canvas.show_grid

            elif event.key == pygame.K_z and mods & pygame.KMOD_CTRL:

                canvas.undo()
                selected_pixel = None

            elif event.key == pygame.K_y and mods & pygame.KMOD_CTRL:

                canvas.redo()
                selected_pixel = None

            elif event.key in (pygame.K_EQUALS, pygame.K_PLUS):

                canvas.zoomIn()

            elif event.key == pygame.K_MINUS:

                canvas.zoomOut()

        if event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1:

                pos = event.pos

                if buttons["clear"].collidepoint(pos):

                    canvas.clear()
                    selected_pixel = None

                elif buttons["reset"].collidepoint(pos):

                    canvas.reset()
                    selected_pixel = None
                    
                elif buttons["load_image"].collidepoint(pos):
                    load_test_image()
                    selected_pixel = None

                elif buttons["analyze_cells"].collidepoint(pos):
                    analyze_cells()
                        
                elif buttons["zoom_in"].collidepoint(pos):

                    canvas.zoomIn()

                elif buttons["zoom_out"].collidepoint(pos):

                    canvas.zoomOut()

                elif buttons["undo"].collidepoint(pos):

                    canvas.undo()
                    selected_pixel = None

                elif buttons["redo"].collidepoint(pos):

                    canvas.redo()
                    selected_pixel = None

                elif buttons["grid"].collidepoint(pos):

                    canvas.show_grid = not canvas.show_grid

                elif buttons["red"].collidepoint(pos):

                    brush_color = RED

                elif buttons["blue"].collidepoint(pos):

                    brush_color = BLUE

                elif buttons["green"].collidepoint(pos):

                    brush_color = GREEN

                else:

                    point = canvas.screenToCanvas(
                        pos[0], pos[1],
                        canvas_x, canvas_y
                    )

                    if point is not None:

                        selected_pixel = point

                        if line_mode:

                            if line_start is None:

                                line_start = point
                                line_length = None

                            else:

                                x1, y1 = line_start
                                x2, y2 = point

                                # Save one undo state for the whole measured line.
                                canvas.saveState()

                                if line_algorithm == "DDA":
                                    drawDDA(
                                        canvas,
                                        x1, y1,
                                        x2, y2,
                                        brush_color
                                    )
                                else:
                                    drawBresenham(
                                        canvas,
                                        x1, y1,
                                        x2, y2,
                                        brush_color
                                    )

                                line_length = math.hypot(x2 - x1, y2 - y1)
                                line_start = None
                                canvas.updateSurface()

                        else:

                            canvas.saveState()

                            drawing = True
                            previous_point = point

                            canvas.setPixel(
                                point[0],
                                point[1],
                                brush_color
                            )

        if event.type == pygame.MOUSEBUTTONUP:

            if event.button == 1:

                drawing = False
                previous_point = None

        if event.type == pygame.MOUSEMOTION:

            if drawing:

                current_point = canvas.screenToCanvas(
                    event.pos[0], event.pos[1],
                    canvas_x, canvas_y
                )

                if current_point is not None:

                    if previous_point is not None:

                        canvas.drawLine(
                            previous_point[0],
                            previous_point[1],
                            current_point[0],
                            current_point[1],
                            brush_color
                        )

                    previous_point = current_point
                    selected_pixel = current_point

                else:

                    previous_point = None

    # ======================================
    # BACKGROUND
    # ======================================

    screen.fill(BG)

    # ======================================
    # HEADER
    # ======================================

    pygame.draw.rect(
        screen,
        HEADER,
        pygame.Rect(0, 0, WIDTH, 78)
    )

    pygame.draw.line(
        screen,
        BORDER,
        (0, 78),
        (WIDTH, 78),
        1
    )

    # Logo
    pygame.draw.circle(
        screen, TEAL, (42, 38), 19
    )

    draw_text("+", 34, 23, font_title, BG)

    draw_text(
        "MediScan",
        72, 17, font_title, WHITE
    )

    draw_text(
        "MEDICAL IMAGE ANALYSIS",
        74, 48, font_tiny, MUTED
    )

    # Header status
    pygame.draw.circle(
        screen, GREEN, (1010, 32), 5
    )

    draw_text(
        "SYSTEM READY",
        1023, 24, font_small, WHITE
    )

    draw_text(
        "SMART CANVAS",
        1023, 47, font_tiny, TEAL
    )

    # ======================================
    # LEFT PANEL
    # ======================================

    draw_panel(LEFT_PANEL)

    draw_text(
        "WORKSPACE",
        38, 117, font_heading
    )

    draw_text(
        "IMAGE LIBRARY",
        38, 158, font_tiny, MUTED
    )

    # Image cards
    for i, y in enumerate([190, 320]):

        card = pygame.Rect(32, y, 146, 112)

        draw_panel(card, CARD, 10)

        # Image placeholder
        preview = pygame.Rect(42, y + 10, 126, 66)

        pygame.draw.rect(
            screen, (42, 58, 77),
            preview,
            border_radius=6
        )

        # Decorative medical image indicator
        pygame.draw.circle(
            screen,
            TEAL if i == 0 else BLUE,
            (preview.centerx, preview.centery),
            12,
            2
        )

        draw_text(
            f"IMAGE 0{i + 1}",
            43, y + 82, font_tiny, WHITE
        )

    draw_text(
        "Current canvas",
        38, 450, font_tiny, MUTED
    )

    # Canvas information card
    info_rect = pygame.Rect(32, 485, 146, 170)

    draw_panel(info_rect, CARD, 10)

    draw_section_title(
        "CANVAS INFO", 43, 500
    )

    draw_text(
        "Width: 500 px",
        44, 535, font_tiny
    )

    draw_text(
        "Height: 500 px",
        44, 562, font_tiny
    )

    draw_text(
        "Format: RGB",
        44, 589, font_tiny
    )

    draw_text(
        "Pixel-based",
        44, 616, font_tiny, MUTED
    )

    # ======================================
    # CENTER VIEWER
    # ======================================

    draw_panel(CENTER_PANEL)

    draw_text(
        "IMAGE VIEWER",
        225, 112, font_heading
    )

    draw_text(
        "Medical Image Workspace",
        225, 143, font_tiny, MUTED
    )
    draw_button(
    buttons["load_image"],
    "Load Image",
    accent=BLUE
)
    draw_button(
    buttons["analyze_cells"],
    "Analyze Cells",
    accent=GREEN
)    
    # Canvas background
    pygame.draw.rect(
        screen,
        (16, 24, 36),
        VIEW_AREA,
        border_radius=8
    )

    # Canvas image
    screen.blit(
        canvas.display_surface,
        (canvas_x, canvas_y)
    )

    # Grid overlay
    canvas.drawGrid(
        screen,
        canvas_x,
        canvas_y
    )

    # Canvas border
    pygame.draw.rect(
        screen,
        TEAL,
        pygame.Rect(
            canvas_x,
            canvas_y,
            canvas.display_surface.get_width(),
            canvas.display_surface.get_height()
        ),
        1,
        border_radius=3
    )

    # ======================================
    # RIGHT PANEL
    # ======================================

    draw_panel(RIGHT_PANEL)

    draw_text(
        "TOOLS & CONTROLS",
        860, 108, font_heading
    )

    draw_text(
        "Manage your canvas",
        860, 134, font_tiny, MUTED
    )

    # Canvas actions
    draw_section_title(
        "CANVAS ACTIONS", 860, 156
    )

    draw_button(buttons["clear"], "Clear")
    draw_button(buttons["reset"], "Reset")
    

    # View controls
    draw_section_title(
        "VIEW CONTROLS", 860, 226
    )

    draw_button(buttons["zoom_in"], "Zoom +")
    draw_button(buttons["zoom_out"], "Zoom -")
    draw_button(buttons["undo"], "Undo")
    draw_button(buttons["redo"], "Redo")

    draw_button(
        buttons["grid"],
        "Grid: ON" if canvas.show_grid else "Grid: OFF",
        canvas.show_grid
    )

    # Zoom indicator
    draw_text(
        f"Zoom Level: {canvas.zoom:.2f}x",
        860, 335, font_small, TEAL
    )

    # Drawing colors
    draw_section_title(
        "DRAWING COLORS", 860, 362
    )

    draw_color_button(
        buttons["red"], RED, brush_color == RED
    )

    draw_color_button(
        buttons["blue"], BLUE, brush_color == BLUE
    )

    draw_color_button(
        buttons["green"], GREEN, brush_color == GREEN
    )

    draw_text(
        "Select brush color",
        1030, 398, font_tiny, MUTED
    )

# ==========================================
# CELL ANALYSIS RESULTS
# ==========================================
    draw_cell_analysis_results()
    # ======================================
    # PIXEL INSPECTOR
    # ======================================

    inspector = pygame.Rect(855, 580, 310, 140)

    draw_panel(inspector, CARD, 12)

    draw_text(
        "PIXEL INSPECTOR",
        875, 590, font_heading
    )

    pygame.draw.line(
        screen,
        BORDER,
        (875, 620),
        (1145, 620),
        1
    )

    if selected_pixel is not None:

        x, y = selected_pixel

        pixel_color = canvas.getPixel(x, y)

        if pixel_color is not None:

            r, g, b = [
                int(value) for value in pixel_color
            ]

            draw_text(
                f"X Coordinate: {x}",
                875, 630, font_small
            )

            draw_text(
                f"Y Coordinate: {y}",
                875, 653, font_small
            )

            draw_text(
                f"RED     {r}",
                875, 680, font_small, RED
            )

            draw_text(
                f"GREEN   {g}",
                875, 680, font_small, GREEN
            )

            draw_text(
                f"BLUE    {b}",
                875, 680, font_small, BLUE
            )

            # RGB preview
            pygame.draw.rect(
                screen,
                (r, g, b),
                pygame.Rect(1080, 630, 55, 35),
                border_radius=9
            )

            pygame.draw.rect(
                screen,
                WHITE,
                pygame.Rect(1080, 630, 55, 35),
                1,
                border_radius=9
            )

            draw_text(
                f"RGB ({r}, {g}, {b})",
                875, 700, font_tiny, MUTED
            )

    else:

        draw_text(
            "No pixel selected",
            875, 638, font_small, MUTED
        )

        draw_text(
            "Click on the image to inspect",
            875, 663, font_tiny, MUTED
        )

        draw_text(
            "coordinates and RGB values.",
            875, 685, font_tiny, MUTED
        )

    # Line measurement information
    if line_mode:
        draw_text(
            f"Line tool: {line_algorithm}",
            875, 650, font_tiny, TEAL
        )

    if line_length is not None:
        draw_text(
            f"Line length: {line_length:.2f} px",
            875, 700, font_small, TEAL
        )
    # ======================================
    # FOOTER
    # ======================================

    pygame.draw.line(
        screen,
        BORDER,
        (20, 750),
        (1180, 750),
        1
    )

    draw_text(
        "G : Grid",
        25, 757, font_tiny, MUTED
    )

    draw_text(
        "CTRL + Z : Undo",
        110, 757, font_tiny, MUTED
    )

    draw_text(
        "CTRL + Y : Redo",
        235, 757, font_tiny, MUTED
    )

    draw_text(
        "+ / - : Zoom",
        365, 757, font_tiny, MUTED
    )

    draw_text(
        "L: Line Tool | 1: DDA | 2: Bresenham",
        500, 757, font_tiny, MUTED
    )

    draw_text(
        "MEDISCAN  |  RGB PIXEL MODE",
        925, 757, font_tiny, TEAL
    )

    # ======================================
    # DISPLAY
    # ======================================

    pygame.display.flip()

    clock.tick(60)

pygame.quit()
