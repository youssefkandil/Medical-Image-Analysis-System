from PIL import Image

image = Image.new("RGB", (150, 150), "white")

image.save("test_empty.png")

print("Saved: test_empty.png")