import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
im = im.crop((0, 22, 2560, 772))
im = im.resize((1600, int(750 * 1600 / 2560)), Image.LANCZOS)
im.save(sys.argv[2])
