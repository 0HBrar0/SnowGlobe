# Shared helpers for the Instagram pictures (1080 x 1350).
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
FONT = "../assets/fonts/Fredoka.ttf"
BODY = "../assets/fonts/Nunito.ttf"


def font(size, weight=600, path=FONT):
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([weight] if path == BODY else [weight, 100])
    except Exception:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def backdrop(inner, outer, cy=0.42, size=(W, H)):
    w, h = size
    small = Image.new("RGB", (w // 8, h // 8))
    px = small.load()
    for y in range(small.height):
        for x in range(small.width):
            d = min(1, (((x - small.width / 2) / (small.width * 0.75)) ** 2 + ((y - small.height * cy) / (small.height * 0.75)) ** 2) ** 0.5)
            px[x, y] = tuple(int(inner[i] + (outer[i] - inner[i]) * d) for i in range(3))
    return small.resize(size, Image.BICUBIC).convert("RGBA")


def snow(img, n=170, seed=3, big=9):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = random.Random(seed)
    for _ in range(n):
        x, y, s = r.uniform(0, img.width), r.uniform(0, img.height), r.choice([2, 2, 3, 3, 4, 5, big])
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, r.randint(60, 210)))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1.5)))


def text(img, xy, s, f, fill=(255, 255, 255), anchor="mm", shadow=(40, 0, 0, 150)):
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((xy[0], xy[1] + 5), s, font=f, fill=shadow, anchor=anchor)
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, anchor=anchor)


def pill(img, cx, cy, s, f, fill=(255, 255, 255), ink=(120, 16, 20), pad=(34, 16)):
    d = ImageDraw.Draw(img)
    l, t, r, b = d.textbbox((0, 0), s, font=f)
    w, h = r - l + pad[0] * 2, b - t + pad[1] * 2
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=h / 2, fill=fill)
    d.text((cx, cy), s, font=f, fill=ink, anchor="mm")


def paste(img, path, cx, bottom, width, shadow=True, angle=0):
    im = Image.open(path).convert("RGBA")
    box = im.getchannel("A").getbbox()
    if box:
        im = im.crop(box)
    h = int(width * im.height / im.width)
    im = im.resize((int(width), h), Image.LANCZOS)
    if angle:
        im = im.rotate(angle, expand=True, resample=Image.BICUBIC)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((cx - im.width * 0.42, bottom - im.height * 0.05, cx + im.width * 0.42, bottom + im.height * 0.06), fill=(20, 0, 0, 150))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(bottom - im.height)))


def snow_floor(img, y, color=(255, 255, 255)):
    """A soft uneven snow bank across the bottom."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = random.Random(11)
    pts = [(-60, img.height)]
    x = -40
    while x < img.width + 40:
        pts.append((x, y + r.uniform(-16, 16)))
        x += r.uniform(50, 110)
    pts.append((img.width + 60, img.height))
    d.polygon(pts, fill=color + (255,))
    for (px, py) in pts[1:-1]:
        rad = r.uniform(46, 80)
        d.ellipse((px - rad, py - rad * 0.55, px + rad, py + rad), fill=color + (255,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2)))
