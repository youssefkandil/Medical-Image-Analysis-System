
from PIL import Image, ImageDraw

image = Image.new("RGB", (260, 200), "white")
draw = ImageDraw.Draw(image)

purple = (130, 70, 180)

# Two small touching cells on the left
draw.ellipse((26, 31, 94, 99), fill=purple)
draw.ellipse((26, 91, 94, 159), fill=purple)

# One large cell on the right
draw.ellipse((67, 37, 183, 153), fill=purple)

image.save("test_close_small_cells.png")

print("Saved: test_close_small_cells.png")
