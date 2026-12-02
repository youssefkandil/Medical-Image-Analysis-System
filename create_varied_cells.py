
from PIL import Image, ImageDraw

image = Image.new("RGB", (260, 180), "white")
draw = ImageDraw.Draw(image)

purple = (130, 70, 180)

# Large cell
draw.ellipse((65, 35, 165, 135), fill=purple)

# Small cell on the left
draw.ellipse((20, 80, 70, 130), fill=purple)

# Medium cell on the right
draw.ellipse((150, 65, 214, 129), fill=purple)

image.save("test_varied_touching_cells.png")

print("Saved: test_varied_touching_cells.png")
