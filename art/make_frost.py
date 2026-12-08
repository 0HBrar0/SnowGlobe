# Procedural window frost: feathery ice ferns growing in from the edges of a 1024x1024 RGBA image.
#   .venv/Scripts/python make_frost.py E:/void/snowglobe/assets/sprites/frost.png
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 1024
SS = 2                      # supersample
random.seed(41)
rng = np.random.default_rng(41)


def fern(layers, x, y, ang, length, width, depth, bend):
    """One frost feather: a slightly curved spine with paired barbs that are small feathers themselves."""
    steps = max(4, int(length / 7))
    px, py = x, y
    seg = length / steps
    for i in range(steps):
        t = i / steps
        ang += bend + random.uniform(-0.03, 0.03)
        nx, ny = px + math.cos(ang) * seg, py + math.sin(ang) * seg
        w = max(1.0, width * (1 - t) ** 0.7)
        layers[min(depth, 2)].line((px * SS, py * SS, nx * SS, ny * SS), fill=255, width=max(1, round(w * SS)))
        if depth < 3 and i > 0 and i % (2 if depth else 1) == 0:
            bl = length * (0.42 if depth == 0 else 0.36) * (1 - t) ** 0.8 * random.uniform(0.75, 1.1)
            if bl > 5:
                for side in (-1, 1):
                    fern(layers, nx, ny, ang + side * random.uniform(0.85, 1.1), bl, max(1.0, width * 0.55), depth + 1, side * random.uniform(-0.01, 0.03))
        px, py = nx, ny


def main(out):
    imgs = [Image.new("L", (N * SS, N * SS), 0) for _ in range(3)]
    layers = [ImageDraw.Draw(i) for i in imgs]
    # feathers rooted on the border, pointing inward; the corners get more and longer ones
    for side in range(4):
        k = 0
        pos = random.uniform(0, 40)
        while pos < N:
            corner = 1 - min(pos, N - pos) / (N / 2)            # 1 at a corner, 0 mid-edge
            length = random.uniform(70, 170) + 190 * corner ** 1.6 * random.uniform(0.5, 1.0)
            inward = (0.5 * math.pi) * side + math.pi / 2
            x, y = [(pos, -6), (N + 6, pos), (N - pos, N + 6), (-6, N - pos)][side]
            ang = inward + random.uniform(-0.55, 0.55)
            fern(layers, x, y, ang, length, random.uniform(2.6, 3.8), 0, random.uniform(-0.012, 0.012))
            pos += random.uniform(44, 95)
            k += 1
    # a few loose crystals drifting further in
    for i in range(14):
        a = random.uniform(0, math.tau)
        d = random.uniform(0.62, 0.9) * N / 2
        x, y = N / 2 + math.cos(a) * d * 1.25, N / 2 + math.sin(a) * d * 1.25
        x, y = min(max(x, 30), N - 30), min(max(y, 30), N - 30)
        for b in range(6):
            fern(layers, x, y, a + b * math.tau / 6, random.uniform(28, 60), 2.0, 1, 0.0)

    spine, barb, fine = [np.asarray(i.resize((N, N), Image.LANCZOS), dtype=np.float32) / 255 for i in imgs]
    crystal = np.clip(spine * 1.0 + barb * 0.85 + fine * 0.7, 0, 1)
    soft = np.asarray(Image.fromarray((crystal * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)), dtype=np.float32) / 255
    haze = np.asarray(Image.fromarray((crystal * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)), dtype=np.float32) / 255

    # misted glass near the edges, with fine grain
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    edge = np.minimum(np.minimum(xx, N - 1 - xx), np.minimum(yy, N - 1 - yy)) / (N / 2)       # 0 at the border, 1 in the centre
    low = Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)
    low = np.asarray(low, dtype=np.float32) / 255
    mist = np.clip(1 - (edge + (low - 0.5) * 0.2) / 0.3, 0, 1) ** 1.5
    grain = rng.random((N, N)).astype(np.float32)
    sparkle = (grain > 0.985).astype(np.float32) * mist

    alpha = np.clip(crystal * 0.9 + soft * 0.35 + haze * 0.3 * (0.3 + 0.7 * mist) + mist * (0.1 + 0.16 * grain) + sparkle * 0.5, 0, 1)
    alpha *= np.clip(1.08 - edge * 0.25, 0, 1)
    # ice is white with a little blue in the thin, misty parts
    whiteness = np.clip(crystal + soft * 0.5, 0, 1)
    r = 0.82 + 0.18 * whiteness
    g = 0.9 + 0.1 * whiteness
    b = np.ones_like(r)
    rgba = np.dstack([r, g, b, alpha])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(out)
    # preview on a dark window and on a bright one
    im = Image.open(out)
    prev = Image.new("RGB", (N, N // 2))
    for i, c in enumerate(((22, 30, 52), (150, 185, 225))):
        bgim = Image.new("RGBA", (N, N), c + (255,))
        bgim.alpha_composite(im)
        prev.paste(bgim.resize((N // 2, N // 2), Image.LANCZOS).convert("RGB"), (i * N // 2, 0))
    prev.save(out.replace("assets/sprites", "art/raw").replace(".png", "_preview.png"))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1])
