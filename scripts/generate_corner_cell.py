from PIL import Image, ImageDraw

if __package__:
    from .sample_output import save_sample
else:
    from sample_output import save_sample

image = Image.new("RGB", (150, 150), "white")
draw = ImageDraw.Draw(image)

draw.rectangle((0, 0, 80, 80), fill=(130, 70, 180))

save_sample(image, "test_corner_cell.png")
print("Top-left pixel:", image.getpixel((0, 0)))
