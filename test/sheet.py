# Stacks screenshots name0.png.. into one sheet: sheet.py name count [crop l t r b]
import sys
from PIL import Image
name, n = sys.argv[1], int(sys.argv[2])
box = tuple(int(v) for v in sys.argv[3:7]) if len(sys.argv) >= 7 else None
ims = []
for i in range(n):
    im = Image.open(f"{name}{i}.png").convert("RGB")
    ims.append(im.crop(box) if box else im)
w, h = ims[0].size
out = Image.new("RGB", (w, h * n + 4 * (n - 1)), (255, 0, 255))
for i, im in enumerate(ims):
    out.paste(im, (0, i * (h + 4)))
out.save(f"{name}_sheet.png")
