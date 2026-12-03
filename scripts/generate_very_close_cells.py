from PIL import Image, ImageDraw

if __package__:
    from .sample_output import save_sample
else:
    from sample_output import save_sample

image = Image.new("RGB", (240, 190), "white")
draw = ImageDraw.Draw(image)

purple = (130, 70, 180)

# Very small cell
draw.ellipse((15, 75, 45, 105), fill=purple)

# Medium cell
draw.ellipse((43, 55, 113, 125), fill=purple)

# Large cell
draw.ellipse((110, 35, 200, 125), fill=purple)

save_sample(image, "test_three_touching_sizes.png")
