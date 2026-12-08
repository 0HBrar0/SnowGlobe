# Builds the SnowGlobe artwork: renders each asset with Blender, then crops / fits / packs it with Pillow.
#   .venv/Scripts/python build.py render present_red snowball   (render + finish)
#   .venv/Scripts/python build.py finish present_red            (redo only the Pillow step)
#   .venv/Scripts/python build.py sheet out.png name name ...   (contact sheet for review)
#   .venv/Scripts/python build.py icons                         (ico / icns / tray / menubar)
#   .venv/Scripts/python build.py all                           (everything that has no finished file yet)
import os, subprocess, sys, json
from PIL import Image, ImageFilter, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
ROOT = os.path.dirname(HERE)
ASSETS_DIR = ROOT + "/assets"
RAW = HERE + "/raw"
BLENDER = "E:/void/.tools/blender/blender-4.5.16-windows-x64/blender.exe"

# name: mode, out (under assets/), size, samples, fit margins (l, t, r, b) and alignment
A = {}


def add(name, out, size, mode=None, samples=96, margin=(6, 6, 6, 6), align="center", fit=True, bloom=None, jpg=False):
    A[name] = dict(mode=mode or name, out=out, size=size, samples=samples, margin=margin, align=align, fit=fit, bloom=bloom, jpg=jpg)


add("icon_small", "icon/icon_small_256.png", (256, 256), samples=160, margin=(4, 4, 4, 4))
add("icon_template", "", (576, 576), samples=32, fit=False)
for c in ("red", "green", "gold"):
    add("present_" + c, "sprites/present_%s.png" % c, (256, 256), margin=(10, 8, 10, 8), align="bottom")
add("present_open", "sprites/present_open.png", (256, 256), margin=(8, 6, 8, 8), align="bottom", bloom=(0.9, 14, 0.55))
add("snowball", "sprites/snowball.png", (256, 256), margin=(8, 8, 8, 8))
add("snowman_hat", "sprites/snowman_hat.png", (256, 200), margin=(4, 4, 4, 4))
add("snowman_scarf", "sprites/snowman_scarf.png", (300, 160), margin=(4, 4, 4, 4))
add("snowman_face", "sprites/snowman_face.png", (200, 200), margin=(6, 6, 6, 6))
add("snowman_arm", "sprites/snowman_arm.png", (200, 80), margin=(3, 3, 3, 3))
add("plough", "sprites/plough.png", (512, 300), margin=(6, 6, 6, 6), align="bottom", bloom=(0.93, 10, 0.5))
add("santa", "sprites/santa.png", (1200, 480), samples=128, margin=(10, 10, 10, 10))
add("fireplace", "sprites/fireplace.png", (600, 520), samples=128, fit=False)
add("tree", "sprites/tree.png", (900, 1300), samples=128, margin=(10, 10, 10, 8), align="bottom")
for n in ("bauble_red", "bauble_gold", "bauble_blue", "bauble_green", "bauble_silver", "star", "candycane", "bell", "gingerbread", "minigift"):
    add("orn_" + n, "sprites/orn_%s.png" % n, (160, 180), margin=(6, 6, 6, 6))
for n in ("leaf_1", "leaf_2", "leaf_3"):
    add(n, "sprites/%s.png" % n, (96, 96), margin=(4, 4, 4, 4))
add("petal", "sprites/petal.png", (64, 64), margin=(4, 4, 4, 4))
for n in ("snowy", "gift", "gingerbread", "frosted", "sweater", "cabin"):
    add("folder_" + n, "folders/%s.png" % n, (512, 512), samples=128, margin=(14, 14, 14, 14),
        bloom=(0.92, 12, 0.45) if n == "cabin" else None)
for n in ("cabin_night", "snowy_forest", "fireside"):
    add("wall_" + n, "wallpapers/%s.jpg" % n, (3840, 2160), samples=200, fit=False, jpg=True)


def raw_path(name):
    return "%s/%s.png" % (RAW, name)


def render(name, samples=None):
    a = A[name]
    os.makedirs(RAW, exist_ok=True)
    out = raw_path(name)
    if os.path.exists(out):
        os.remove(out)
    cmd = [BLENDER, "-b", "-P", HERE + "/render_art.py", "--", a["mode"], out, str(samples or a["samples"])]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if not os.path.exists(out):
        tail = (r.stdout + "\n" + r.stderr).strip().splitlines()[-25:]
        print("RENDER FAILED", name)
        print("\n".join(tail))
        return False
    return True


def resize(im, size):
    """Lanczos resize that does not fringe at transparent edges."""
    if im.mode == "RGBA":
        return im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    return im.resize(size, Image.LANCZOS)


def fit_canvas(im, size, margin, align):
    W, H = size
    l, t, r, b = margin
    box = im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
    im = im.crop(box)
    k = min((W - l - r) / im.width, (H - t - b) / im.height)
    nw, nh = max(1, round(im.width * k)), max(1, round(im.height * k))
    im = resize(im, (nw, nh))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    x = l + (W - l - r - nw) // 2
    y = (H - b - nh) if align == "bottom" else t + (H - t - b - nh) // 2
    out.paste(im, (x, y))
    return out


def add_bloom(im, thresh, radius, strength):
    """Soft glow around the brightest warm pixels (lamp, window, open present)."""
    rgb = im.convert("RGB")
    a = im.getchannel("A")
    r, g, b = rgb.split()
    hot = r.point(lambda v: 255 if v >= thresh * 255 else 0)
    warm = ImageChops.subtract(r, b).point(lambda v: 255 if v > 70 else 0)   # lamps are amber; snow is not
    lum = ImageChops.multiply(ImageChops.multiply(hot, warm), a)
    glow_a = lum.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * 2.2 * strength)))
    glow = Image.new("RGBA", im.size, (255, 196, 110, 0))
    glow.putalpha(glow_a)
    out = Image.alpha_composite(glow, im)       # glow behind the object ...
    front = glow.copy()
    front.putalpha(glow_a.point(lambda v: int(v * 0.45)))
    return Image.alpha_composite(out, front)    # ... and a little over it


def finish(name):
    a = A[name]
    if not a["out"]:
        return
    im = Image.open(raw_path(name)).convert("RGBA")
    dst = "%s/%s" % (ASSETS_DIR, a["out"])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if a["jpg"]:
        rgb = im.convert("RGB")
        note = "native"
        if rgb.size != tuple(a["size"]):
            note = "upscaled from %dx%d" % rgb.size
            rgb = rgb.resize(a["size"], Image.LANCZOS)
        rgb.save(dst, quality=90, subsampling=0)
        rgb.resize((480, 270), Image.LANCZOS).save(dst.replace(".jpg", "_thumb.jpg"), quality=88)
        print("wrote", dst, note)
        return
    if a["bloom"]:
        im = add_bloom(im, *a["bloom"])
    if a["fit"]:
        im = fit_canvas(im, a["size"], a["margin"], a["align"])
    else:
        im = resize(im, a["size"])
    im.save(dst)
    meta = raw_path(name).replace(".png", "_meta.txt")
    if os.path.exists(meta):
        with open(meta) as f, open(dst.replace(".png", "_meta.txt"), "w") as g:
            g.write(f.read())
    print("wrote", dst, im.size)


def sheet(out, names, cell=None):
    """Each asset on dark, mid and white backgrounds at its real size (or scaled down to fit cell)."""
    ims = []
    for n in names:
        p = "%s/%s" % (ASSETS_DIR, A[n]["out"]) if n in A and A[n]["out"] else n
        if n in A and not os.path.exists(p):
            p = raw_path(n)
        im = Image.open(p).convert("RGBA")
        if cell and (im.width > cell or im.height > cell):
            k = min(cell / im.width, cell / im.height)
            im = resize(im, (round(im.width * k), round(im.height * k)))
        ims.append(im)
    bgs = [(24, 30, 48), (120, 130, 150), (250, 250, 250)]
    W = sum(i.width for i in ims) + 8 * (len(ims) + 1)
    Hc = max(i.height for i in ims) + 8
    canvas = Image.new("RGB", (W, Hc * len(bgs)), (0, 0, 0))
    for r, c in enumerate(bgs):
        canvas.paste(Image.new("RGB", (W, Hc), c), (0, r * Hc))
        x = 8
        for im in ims:
            canvas.paste(im, (x, r * Hc + 4), im)
            x += im.width + 8
    canvas.save(out)
    print("sheet", out, canvas.size)


def main():
    cmd = sys.argv[1]
    if cmd == "render":
        samples = None
        names = sys.argv[2:]
        if names and names[-1].isdigit():
            samples = int(names.pop())
        for n in names:
            if render(n, samples):
                finish(n)
    elif cmd == "finish":
        for n in sys.argv[2:]:
            finish(n)
    elif cmd == "sheet":
        cell = None
        names = sys.argv[3:]
        if names and names[-1].isdigit():
            cell = int(names.pop())
        sheet(sys.argv[2], names, cell)
    elif cmd == "icons":
        import pack_icons
        pack_icons.main()
    elif cmd == "all":
        for n, a in A.items():
            if a["out"] and not os.path.exists("%s/%s" % (ASSETS_DIR, a["out"])):
                if render(n):
                    finish(n)


if __name__ == "__main__":
    main()
