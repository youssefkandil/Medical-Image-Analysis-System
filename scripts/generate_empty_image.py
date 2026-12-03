from PIL import Image

if __package__:
    from .sample_output import save_sample
else:
    from sample_output import save_sample

image = Image.new("RGB", (150, 150), "white")

save_sample(image, "test_empty.png")
