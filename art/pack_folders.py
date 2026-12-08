# Packs each folder PNG into a Windows .ico (16, 24, 32, 48, 64, 128, 256) and writes a small-size review sheet.
import os
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
FOLD = os.path.dirname(HERE) + "/assets/folders"
NAMES = ("snowy", "gift", "gingerbread", "frosted", "sweater", "cabin")
SIZES = (16, 24, 32, 48, 64, 128, 256)


def small(src, size):
    im = src.convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")
    if size <= 48:
        amount = {16: 90, 24: 70, 32: 60, 48: 35}[size]
        rgb = im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.6, percent=amount, threshold=0))
        im = Image.merge("RGBA", (*rgb.split(), im.getchannel("A")))
    return im


def tight(im):
    """Small sizes use the whole canvas: crop the 512 art to its content and centre it on a square."""
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox())
    side = max(im.size)
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return out


def main():
    sheet = Image.new("RGB", (len(NAMES) * 330, 2 * 150), (28, 32, 44))
    sheet.paste(Image.new("RGB", (sheet.width, 150), (238, 240, 244)), (0, 150))
    for i, n in enumerate(NAMES):
        src = tight(Image.open("%s/%s.png" % (FOLD, n)).convert("RGBA"))
        imgs = {s: small(src, s) for s in SIZES}
        order = sorted(imgs, reverse=True)
        imgs[256].save("%s/%s.ico" % (FOLD, n), format="ICO", sizes=[(s, s) for s in order],
                       append_images=[imgs[s] for s in order if s != 256])
        for row in (0, 1):
            x = i * 330 + 6
            for s in (16, 24, 32, 48):
                sheet.paste(imgs[s], (x, row * 150 + 8), imgs[s])
                x += s + 6
            big = imgs[32].resize((128, 128), Image.NEAREST)
            sheet.paste(big, (i * 330 + 150, row * 150 + 8), big)
            big = imgs[16].resize((48, 48), Image.NEAREST)
            sheet.paste(big, (i * 330 + 6, row * 150 + 64), big)
        print(n + ".ico", os.path.getsize("%s/%s.ico" % (FOLD, n)))
    sheet.save(HERE + "/raw/_folders_sheet.png")


if __name__ == "__main__":
    main()
