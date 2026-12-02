
from PIL import Image, ImageDraw

image = Image.new("RGB", (220, 150), "white")
draw = ImageDraw.Draw(image)

# Three overlapping cells with the same color
draw.ellipse((20, 35, 90, 105), fill=(130, 70, 180))
draw.ellipse((75, 35, 145, 105), fill=(130, 70, 180))
draw.ellipse((130, 35, 200, 105), fill=(130, 70, 180))

image.save("test_three_touching_cells.png")
print("Saved: test_three_touching_cells.png")
