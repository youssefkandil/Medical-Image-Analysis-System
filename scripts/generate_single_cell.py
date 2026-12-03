from PIL import Image, ImageDraw

if __package__:
    from .sample_output import save_sample
else:
    from sample_output import save_sample

image = Image.new("RGB", (150, 150), "white")
draw = ImageDraw.Draw(image)

draw.ellipse((35, 35, 115, 115), fill=(130, 70, 180))

save_sample(image, "test_single_cell.png")
