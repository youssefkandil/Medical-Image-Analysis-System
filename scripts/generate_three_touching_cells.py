
from PIL import Image, ImageDraw

if __package__:
    from .sample_output import save_sample
else:
    from sample_output import save_sample

image = Image.new("RGB", (220, 150), "white")
draw = ImageDraw.Draw(image)

# Three overlapping cells with the same color
draw.ellipse((20, 35, 90, 105), fill=(130, 70, 180))
draw.ellipse((75, 35, 145, 105), fill=(130, 70, 180))
draw.ellipse((130, 35, 200, 105), fill=(130, 70, 180))

save_sample(image, "test_three_touching_cells.png")
