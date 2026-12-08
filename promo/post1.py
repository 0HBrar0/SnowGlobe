# Post 1: the announcement.
from post_lib import *

img = backdrop((186, 34, 38), (70, 8, 14), cy=0.5)
snow(img, 190, seed=5)
snow_floor(img, 1225)
paste(img, "../assets/icon/icon_1024.png", W / 2, 1065, 560)
text(img, (W / 2, 140), "SnowGlobe", font(150, 700))
text(img, (W / 2, 258), "Real snow for your desktop", font(54, 500), fill=(255, 232, 214))
pill(img, W / 2, 1150, "Free  ·  Open source  ·  Windows + Mac", font(40, 600))
ImageDraw.Draw(img).text((W / 2, 1290), "github.com/0HBrar0/SnowGlobe", font=font(36, 600), fill=(150, 30, 34), anchor="mm")
img.convert("RGB").save("post1.jpg", quality=90)
