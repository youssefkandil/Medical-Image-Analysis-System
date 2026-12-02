
from PIL import Image, ImageDraw

image = Image.new("RGB", (220, 160), "white")
draw = ImageDraw.Draw(image)

purple = (130, 70, 180)

# Large cell on the left
draw.ellipse((21, 61, 89, 129), fill=purple)

# Larger cell in the middle, shifted upward
draw.ellipse((69, 22, 155, 108), fill=purple)

# Smaller cell on the right, shifted downward
draw.ellipse((140, 65, 200, 125), fill=purple)

image.save("test_irregular_touching_cells.png")

print("Saved: test_irregular_touching_cells.png")
