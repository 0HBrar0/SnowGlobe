# Santa, sleigh and two reindeer, flying to the right (+X).


def smooth_closed(pts, sub=5):
    P = [Vector((p[0], 0.0, p[1])) for p in pts]
    n = len(P)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for k in range(sub):
            t = k / sub
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append((q.x, q.z))
    return out


def fur_white(name="fur"):
    if name in _cache:
        return _cache[name]
    m = principled(name, (0.95, 0.95, 0.93), 0.95)
    m.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.6
    _cache[name] = m
    return m


def sleigh():
    red = toy("sleigh", (0.68, 0.025, 0.03), 0.28, 0.7)
    gm = gold_mat()
    W = 0.48
    raw = [(-1.0, 0.3), (-0.2, 0.26), (0.55, 0.3), (0.98, 0.45), (1.22, 0.75), (1.27, 1.05), (1.13, 1.22), (0.97, 1.12),
           (1.0, 0.93), (0.86, 0.8), (0.6, 0.74), (-0.3, 0.74), (-0.6, 0.92), (-0.82, 1.3), (-0.98, 1.58), (-1.17, 1.63),
           (-1.25, 1.42), (-1.2, 0.8)]
    outline = smooth_closed(raw, 5)
    slab("body", outline, 2 * W, red, bevel=0.035, segs=3)
    for sy in (-1, 1):
        tube("trim", [(x, sy * W, z) for (x, z) in outline], 0.04, gm, segs=10, sub=1, closed=True)
        # scroll on the side panel
        sc = [(-0.75 + 0.33 * math.cos(a) * (1 - a / 14), sy * (W + 0.005), 0.72 + 0.27 * math.sin(a) * (1 - a / 14)) for a in [i * 0.4 for i in range(26)]]
        tube("scroll", sc + [(0.0, sy * (W + 0.005), 0.5), (0.55, sy * (W + 0.005), 0.56)], 0.028, gm, segs=8, sub=2)
        run = [(-1.32, 0.2), (-1.18, 0.04), (-0.6, 0.0), (0.5, 0.0), (1.15, 0.04), (1.55, 0.26), (1.68, 0.6), (1.56, 0.84), (1.36, 0.8), (1.34, 0.62), (1.44, 0.56)]
        tube("runner", [(x, sy * 0.36, z) for (x, z) in run], 0.04, gm, segs=10, sub=5)
        for x in (-0.75, 0.0, 0.75):
            tube("strut", [(x, sy * 0.36, 0.0), (x, sy * 0.38, 0.32)], 0.03, gm, segs=8, sub=1)
    # seat cushion
    box("seat", (0.8, 0.8, 0.12), (0.12, 0, 0.78), toy("seat", (0.03, 0.22, 0.09), 0.7, 0.0), bevel=0.05, segs=4)


def sack():
    burlap = noisy("burlap", (0.2, 0.1, 0.04), (0.42, 0.25, 0.11), scale=30.0, rough=0.9, bump=0.5)
    lump("sack", (0.5, 0.44, 0.5), (0, 0, 0.42), burlap, strength=0.12, scale=0.35, sub=4)
    torus("rope", 0.34, 0.03, gold_mat(), Tr(0, 0, 0.78) @ Rx(deg(6)))
    lathe("mouth", [(0.3, 0.72), (0.36, 0.8), (0.42, 0.9), (0.4, 0.92), (0.3, 0.8)], burlap, segs=32, sharp=180)
    for (kind, T) in (("green", Tr(-0.12, -0.1, 0.78) @ Rz(deg(25)) @ Ry(deg(-14)) @ S(0.36)),
                      ("gold", Tr(0.16, 0.06, 0.82) @ Rz(deg(-20)) @ Ry(deg(16)) @ S(0.33)),
                      ("blue", Tr(-0.02, 0.2, 0.88) @ Rz(deg(50)) @ Rx(deg(12)) @ S(0.3))):
        with group(T):
            present(kind)
    with group(Tr(-0.3, -0.12, 0.74) @ Ry(deg(-22)) @ S(0.55)):
        candy_cane()


def santa():
    red = felt("suit", (0.66, 0.025, 0.03), 0.15)
    skin = toy("skin", (0.92, 0.6, 0.47), 0.55, 0.0)
    skin.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.3
    fur = fur_white()
    blk = toy("blk", (0.02, 0.02, 0.025), 0.4, 0.3)
    ball("torso", (0.36, 0.36, 0.42), (0, 0, 0.36), red)
    lathe("hem", [(0.3, 0.02), (0.37, 0.05), (0.38, 0.12), (0.33, 0.16)], fur, segs=40, sharp=180)
    torus("belt", 0.345, 0.045, blk, Tr(0, 0, 0.3) @ S3(1, 1, 1.5))
    box("buckle", (0.05, 0.16, 0.15), (0.375, 0, 0.3), gold_mat(), bevel=0.02, segs=2)
    tube("placket", [(0.335, 0, 0.36), (0.33, 0, 0.5), (0.25, 0, 0.66)], 0.05, fur, segs=10, sub=4)
    # head
    hz = 0.9
    ball("head", (0.21, 0.21, 0.2), (0.02, 0, hz), skin)
    balls = [(0.13, 0, hz - 0.12, 0.17, 1.0), (0.08, -0.13, hz - 0.1, 0.13, 1.0), (0.08, 0.13, hz - 0.1, 0.13, 1.0),
             (0.16, 0, hz - 0.22, 0.13, 1.0), (0.17, 0, hz - 0.3, 0.09, 1.1), (0.0, -0.19, hz - 0.02, 0.08, 1.0), (0.0, 0.19, hz - 0.02, 0.08, 1.0)]
    blobs("beard", balls, fur, voxel=0.012, fluff=0.02, fluff_scale=0.06)
    for sy in (-1, 1):
        ball("tash", (0.06, 0.1, 0.05), (0.215, sy * 0.07, hz - 0.045), fur, rot=Rx(sy * deg(-18)), segs=20)
        ball("eye", 0.027, (0.2, sy * 0.085, hz + 0.055), blk, segs=16)
        ball("brow", (0.03, 0.05, 0.018), (0.2, sy * 0.09, hz + 0.105), fur, rot=Rx(sy * deg(14)), segs=12)
        ball("cheek", 0.05, (0.165, sy * 0.13, hz - 0.005), toy("cheek", (0.95, 0.42, 0.36), 0.6, 0.0), segs=16)
    ball("nose", 0.05, (0.235, 0, hz + 0.0), toy("nose", (0.9, 0.35, 0.3), 0.4, 0.3), segs=20)
    # hat
    torus("hatbrim", 0.19, 0.06, fur, Tr(0.0, 0, hz + 0.12) @ Ry(deg(-10)), 40, 14)
    tube("hat", [(-0.02, 0, hz + 0.12), (-0.06, 0, hz + 0.33), (-0.22, 0.02, hz + 0.47), (-0.42, 0.04, hz + 0.42), (-0.5, 0.05, hz + 0.28)],
         lambda t: 0.19 * (1 - t) ** 0.8 + 0.035, red, segs=20, sub=6)
    ball("pom", 0.085, (-0.51, 0.05, hz + 0.22), fur, segs=20)
    # arms: one waving, one on the reins
    tube("arm_wave", [(0.0, -0.3, 0.55), (0.1, -0.52, 0.62), (0.16, -0.62, 0.88)], lambda t: 0.105 - 0.02 * t, red, segs=14, sub=6)
    ball("cuff", (0.11, 0.11, 0.06), (0.165, -0.63, 0.92), fur, rot=Rx(deg(-12)), segs=20)
    ball("mitt", (0.085, 0.07, 0.11), (0.18, -0.65, 1.03), toy("mitt", (0.03, 0.2, 0.08), 0.6, 0.1), segs=20)
    tube("arm_rein", [(0.05, 0.3, 0.55), (0.3, 0.36, 0.45), (0.52, 0.3, 0.5)], lambda t: 0.105 - 0.02 * t, red, segs=14, sub=6)
    ball("cuff", (0.06, 0.11, 0.11), (0.56, 0.3, 0.5), fur, segs=20)
    ball("mitt", (0.1, 0.075, 0.08), (0.65, 0.3, 0.51), toy("mitt", (0.03, 0.2, 0.08), 0.6, 0.1), segs=20)


def reindeer(red_nose=False):
    """Facing +X, body centred on the origin, about 1.4 long."""
    hide = noisy("hide", (0.25, 0.12, 0.05), (0.42, 0.23, 0.1), scale=2.5, rough=0.75, bump=0.0)
    cream = toy("cream", (0.85, 0.72, 0.52), 0.8, 0.0)
    dark = toy("hoof", (0.05, 0.03, 0.02), 0.45, 0.3)
    antler = toy("antler", (0.7, 0.52, 0.3), 0.6, 0.1)
    red = toy("harness", (0.7, 0.03, 0.035), 0.4, 0.3)
    gm = gold_mat()
    ball("body", (0.48, 0.23, 0.26), (0, 0, 0), hide)
    ball("belly", (0.36, 0.19, 0.15), (0.0, 0, -0.125), cream)
    ball("chest", (0.13, 0.165, 0.17), (0.33, 0, -0.07), cream)
    tube("tail", [(-0.44, 0, 0.14), (-0.56, 0, 0.26)], lambda t: 0.07 - 0.02 * t, cream, segs=10, sub=1)
    tube("neck", [(0.28, 0, 0.08), (0.42, 0, 0.3), (0.52, 0, 0.47)], lambda t: 0.15 - 0.04 * t, hide, segs=16, sub=5)
    with group(Tr(0.6, 0, 0.57) @ Ry(deg(12)) @ S(1.15)):
        ball("head", (0.2, 0.15, 0.155), (0, 0, 0), hide)
        ball("muzzle", (0.13, 0.11, 0.1), (0.17, 0, -0.03), cream)
        if red_nose:
            ball("nose", 0.062, (0.3, 0, 0.0), glow_mat("rnose", (1.0, 0.1, 0.05), 2.5, base=(0.9, 0.03, 0.03), rough=0.2), segs=20)
        else:
            ball("nose", (0.05, 0.06, 0.045), (0.295, 0, 0.0), dark, segs=20)
        for sy in (-1, 1):
            ball("eye", 0.036, (0.08, sy * 0.125, 0.045), toy("eye", (0.015, 0.012, 0.012), 0.15, 1.0), segs=16)
            ball("glint", 0.012, (0.1, sy * 0.15, 0.06), emission("glint", (1, 1, 1), 2.0), segs=8)
            ball("ear", (0.1, 0.03, 0.055), (-0.1, sy * 0.17, 0.1), hide, rot=Rz(sy * deg(-35)) @ Ry(deg(-25)), segs=16)
            ball("ear_in", (0.07, 0.02, 0.035), (-0.1, sy * 0.185, 0.1), cream, rot=Rz(sy * deg(-35)) @ Ry(deg(-25)), segs=12)
            base = [(-0.06, sy * 0.07, 0.12), (-0.14, sy * 0.15, 0.3), (-0.12, sy * 0.22, 0.5), (-0.04, sy * 0.25, 0.62)]
            tube("antler", base, lambda t: 0.04 - 0.014 * t, antler, segs=10, sub=6)
            tube("tine", [(-0.13, sy * 0.16, 0.32), (-0.02, sy * 0.19, 0.4), (0.06, sy * 0.2, 0.5)], lambda t: 0.03 - 0.01 * t, antler, segs=8, sub=5)
            tube("tine", [(-0.12, sy * 0.22, 0.5), (-0.2, sy * 0.27, 0.58), (-0.24, sy * 0.3, 0.7)], lambda t: 0.028 - 0.01 * t, antler, segs=8, sub=5)
    # legs in a gallop
    legs = (((0.3, -0.12), (0.52, -0.3), (0.84, -0.26)), ((0.27, -0.12), (0.5, -0.34), (0.5, -0.62)),
            ((-0.3, -0.1), (-0.56, -0.3), (-0.88, -0.36)), ((-0.28, -0.1), (-0.4, -0.38), (-0.66, -0.58)))
    for i, (a, b, c) in enumerate(legs):
        sy = -1 if i % 2 == 0 else 1
        tube("leg", [(a[0], sy * 0.13, a[1]), (b[0], sy * 0.13, b[1]), (c[0], sy * 0.13, c[1])], lambda t: 0.075 - 0.03 * t, hide, segs=12, sub=5)
        d = (Vector((c[0], 0, c[1])) - Vector((b[0], 0, b[1]))).normalized()
        ball("hoof", (0.06, 0.055, 0.055), (c[0] + d.x * 0.03, sy * 0.13, c[1] + d.z * 0.03), dark, segs=16)
    # harness
    nd = Vector((0.5, 0, 0.82)).normalized()
    torus("collar", 0.165, 0.04, red, Tr(0.36, 0, 0.2) @ nd.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 40, 12)
    ball("bell", 0.06, (0.5, 0, 0.06), gm, segs=20)
    torus("girth", 1.0, 0.1, red, Tr(-0.05, 0, 0) @ Ry(deg(90)) @ S3(0.262, 0.232, 0.6), 48, 12)
    for sy in (-1, 1):
        ball("stud", 0.03, (-0.05, sy * 0.25, 0.05), gm, segs=12)


def santa_scene():
    with group(Ry(deg(-4))):
        sleigh()
        with group(Tr(-0.72, 0, 0.74) @ S(0.95)):
            sack()
        with group(Tr(0.2, 0, 0.8) @ Rz(deg(-32)) @ S(1.02)):
            santa()
        d1 = Tr(2.6, 0.14, 1.02) @ Ry(deg(-5)) @ S(1.15)
        d2 = Tr(4.32, -0.14, 1.12) @ Ry(deg(-9)) @ S(1.15)
        with group(d1):
            reindeer(False)
        with group(d2):
            reindeer(True)
        rein = toy("rein", (0.3, 0.14, 0.05), 0.6, 0.1)
        h = Vector((0.82, 0.02, 1.36))
        c1 = d1 @ Vector((0.3, 0, 0.3))
        c1b = d1 @ Vector((-0.05, 0, 0.27))
        c2 = d2 @ Vector((0.3, 0, 0.3))
        c2b = d2 @ Vector((-0.05, 0, 0.27))
        for sy in (-1, 1):
            o = Vector((0, sy * 0.2, 0))
            tube("rein", [h, (h + c1b + o) / 2 + Vector((0, 0, -0.12)), c1b + o], 0.016, rein, segs=6, sub=8)
            tube("rein", [c1 + o, (c1 + c2b) / 2 + o + Vector((0, 0, -0.1)), c2b + o], 0.016, rein, segs=6, sub=8)
        # trace from the sleigh's nose to the harness
        tube("trace", [Vector((1.5, 0, 0.5)), d1 @ Vector((-0.45, 0, -0.2)), d1 @ Vector((0.0, 0, -0.27))], 0.022, gold_mat(), segs=8, sub=6)
        tube("trace", [d1 @ Vector((0.3, 0, -0.24)), d2 @ Vector((-0.45, 0, -0.2)), d2 @ Vector((0.0, 0, -0.27))], 0.022, gold_mat(), segs=8, sub=6)


def make_santa():
    random.seed(21)
    santa_scene()
    sprite_lights(1.05, 3.0, rim=170)
    view_cam(2400, 960, azim=13, elev=6, margin=0.01)


MODES.update({"santa": make_santa})
