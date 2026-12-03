
from PIL import Image, ImageDraw

if __package__:
    from .sample_output import save_sample
else:
    from sample_output import save_sample

image = Image.new("RGB", (260, 200), "white")
draw = ImageDraw.Draw(image)

purple = (130, 70, 180)

# Two small touching cells on the left
draw.ellipse((26, 31, 94, 99), fill=purple)
draw.ellipse((26, 91, 94, 159), fill=purple)

# One large cell on the right
draw.ellipse((67, 37, 183, 153), fill=purple)

save_sample(image, "test_close_small_cells.png")
