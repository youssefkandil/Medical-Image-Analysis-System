from PIL import Image, ImageDraw

image = Image.new("RGB", (150, 150), "white")
draw = ImageDraw.Draw(image)

draw.ellipse((35, 35, 115, 115), fill=(130, 70, 180))

image.save("test_single_cell.png")
print("Saved: test_single_cell.png")