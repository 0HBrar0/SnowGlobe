# Packs the app icons: .ico, .icns, tray PNGs and the macOS menu-bar template.
import os, shutil
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
ROOT = os.path.dirname(HERE)
ICON = ROOT + "/assets/icon"
RAW = HERE + "/raw"


def resize(im, size):
    return im.convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")


def square(im, pad=0.0):
    """Crop to the art and centre it on a square canvas; pad = empty border as a fraction of the side."""
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox())
    side = round(max(im.size) / (1 - 2 * pad))
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return out


def small(src, size):
    """Downscale for tray / small icon sizes: Lanczos, then a light sharpen that gets weaker as the size grows."""
    im = resize(src, size)
    if size <= 48:
        amount = {16: 90, 20: 80, 24: 70, 32: 60, 40: 45, 48: 35}.get(size, 40)
        rgb = im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.6, percent=amount, threshold=0))
        a = im.getchannel("A")
        im = Image.merge("RGBA", (*rgb.split(), a))
    return im


def main():
    os.makedirs(ICON, exist_ok=True)
    shutil.copyfile(HERE + "/out/icon_1024.png", ICON + "/icon_1024.png")
    detailed = square(Image.open(HERE + "/out/icon_1024.png").convert("RGBA"), 0.01)
    simple = square(Image.open(RAW + "/icon_small.png").convert("RGBA"), 0.0)

    # Windows app icon
    imgs = {s: small(simple, s) for s in (16, 20, 24, 32, 40, 48)}
    imgs.update({s: resize(detailed, s) for s in (64, 128, 256)})
    order = sorted(imgs, reverse=True)
    imgs[256].save(ICON + "/SnowGlobe.ico", format="ICO", sizes=[(s, s) for s in order],
                   append_images=[imgs[s] for s in order if s != 256])

    # tray
    tray = {s: small(simple, s) for s in (16, 20, 24, 32, 48, 64)}
    for s, im in tray.items():
        im.save("%s/tray_%d.png" % (ICON, s))
    order = sorted(tray, reverse=True)
    tray[64].save(ICON + "/tray.ico", format="ICO", sizes=[(s, s) for s in order],
                  append_images=[tray[s] for s in order if s != 64])

    # macOS: art fills about 80% of the canvas
    mac = resize(square(Image.open(HERE + "/out/icon_1024.png").convert("RGBA"), 0.10), 1024)
    mac.save(ICON + "/SnowGlobe.icns", format="ICNS")

    # menu-bar template: black, alpha = how much of the rendered silhouette covers the pixel
    t = Image.open(RAW + "/icon_template.png").convert("RGBA")
    cover = Image.composite(t.convert("L"), Image.new("L", t.size, 0), t.getchannel("A"))
    cover = cover.point(lambda v: min(255, int(v * 1.6)))
    box = cover.getbbox()
    cover = cover.crop(box)
    side = max(cover.size) + 2 * round(max(cover.size) * 0.03)
    sq = Image.new("L", (side, side), 0)
    sq.paste(cover, ((side - cover.width) // 2, (side - cover.height) // 2))
    for s, name in ((36, "menubar_template.png"), (72, "menubar_template@2x.png")):
        a = sq.resize((s, s), Image.LANCZOS)
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        im.putalpha(a)
        im.save("%s/%s" % (ICON, name))

    # review sheet: every small size, enlarged, on dark and light
    cells = [(s, tray.get(s) or imgs[s]) for s in (16, 20, 24, 32, 40, 48, 64)]
    cells += [(36, Image.open(ICON + "/menubar_template.png")), (72, Image.open(ICON + "/menubar_template@2x.png"))]
    W = sum(c[1].width * 4 + c[1].width + 30 for c in cells) + 10
    sheet = Image.new("RGB", (W, 620), (30, 34, 44))
    sheet.paste(Image.new("RGB", (W, 310), (236, 238, 242)), (0, 310))
    for row in (0, 1):
        x = 10
        for s, im in cells:
            big = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
            sheet.paste(big, (x, row * 310 + 10), big)
            sheet.paste(im, (x + big.width + 8, row * 310 + 10), im)
            x += big.width + im.width + 30
    sheet.save(RAW + "/_icons_sheet.png")
    for f in sorted(os.listdir(ICON)):
        print(f, os.path.getsize(ICON + "/" + f))


if __name__ == "__main__":
    main()
