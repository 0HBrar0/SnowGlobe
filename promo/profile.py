# Profile picture: the snow globe icon on a deep red backdrop with soft snow.
import random
from PIL import Image, ImageDraw, ImageFilter
S = 1080
bg = Image.new("RGB", (S, S))
px = bg.load()
for y in range(S):
    for x in range(S):
        d = ((x - S / 2) ** 2 + (y - S * 0.46) ** 2) ** 0.5 / (S * 0.72)
        d = min(1, d)
        px[x, y] = (int(176 - 96 * d), int(30 - 18 * d), int(34 - 18 * d))
snow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
dr = ImageDraw.Draw(snow)
random.seed(7)
for _ in range(150):
    x, y, r = random.uniform(0, S), random.uniform(0, S), random.choice([2, 3, 3, 4, 5, 7])
    dr.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, random.randint(70, 200)))
snow = snow.filter(ImageFilter.GaussianBlur(1.6))
bg = bg.convert("RGBA"); bg.alpha_composite(snow)
icon = Image.open("../assets/icon/icon_1024.png").convert("RGBA")
icon = icon.resize((800, 800), Image.LANCZOS)
sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(sh).ellipse((250, 850, 830, 930), fill=(30, 0, 0, 150))
bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
bg.alpha_composite(icon, (140, 130))
bg.convert("RGB").save("profile.jpg", quality=92)
bg.convert("RGB").resize((320, 320), Image.LANCZOS).save("profile_320.jpg", quality=80)
