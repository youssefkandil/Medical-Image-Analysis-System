from PIL import Image, ImageDraw

image = Image.new("RGB", (240, 190), "white")
draw = ImageDraw.Draw(image)

purple = (130, 70, 180)

# Very small cell
draw.ellipse((15, 75, 45, 105), fill=purple)

# Medium cell
draw.ellipse((43, 55, 113, 125), fill=purple)

# Large cell
draw.ellipse((110, 35, 200, 125), fill=purple)

image.save("test_three_touching_sizes.png")
print("Saved: test_three_touching_sizes.png")