from PIL import Image, ImageDraw

image = Image.new("RGB", (150, 150), "white")
draw = ImageDraw.Draw(image)

draw.rectangle((0, 0, 80, 80), fill=(130, 70, 180))

image.save("test_corner_cell.png")

print("Saved: test_corner_cell.png")
print("Top-left pixel:", image.getpixel((0, 0)))