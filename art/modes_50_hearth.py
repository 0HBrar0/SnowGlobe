# Fireplace and the big Christmas tree.

FP_W, FP_H = 3.0, 2.6            # world size of the 600x520 fireplace canvas
FP_OPEN = dict(w=1.3, z0=0.14, spring=0.9, rise=0.26)


def stocking(col, flip=1):
    m = felt("stock", col, 0.2)
    balls = [(0, 0, -0.04 - 0.06 * i, 0.115, 1.0) for i in range(7)]
    balls += [(flip * 0.05 * i, 0, -0.43 - 0.012 * i, 0.115 - 0.004 * i, 1.0) for i in range(1, 6)]
    ob = blobs("stocking", balls, m, voxel=0.01, fluff=0.0)
    ob.matrix_world = CUR @ S3(1, 0.5, 1)
    fur = fur_white()
    box("cuff", (0.3, 0.16, 0.13), (0, 0, 0.02), fur, bevel=0.05, segs=4)
    ball("toe", (0.075, 0.062, 0.085), (flip * 0.29, 0, -0.485), fur, segs=16)
    torus("loop", 0.045, 0.013, m, Tr(-flip * 0.1, 0, 0.11) @ Rx(deg(90)), 20, 8)


def candle(h=0.3, r=0.055):
    wax = toy("wax", (0.93, 0.88, 0.76), 0.5, 0.1)
    wax.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.4
    cyl("candle", r, r, h, (0, 0, h / 2), wax, segs=24, bevel=0.012)
    cyl("dish", r * 1.9, r * 1.5, 0.025, (0, 0, 0.012), gold_mat(), segs=24, bevel=0.008)
    cyl("wick", 0.006, 0.006, 0.04, (0, 0, h + 0.02), principled("wick", (0.02, 0.02, 0.02), 0.8), segs=6)
    fl = glow_mat("flame", (1.0, 0.5, 0.1), 3.0, base=(1.0, 0.7, 0.2))
    lathe("flame", [(0.0, h + 0.025), (0.02, h + 0.04), (0.026, h + 0.065), (0.016, h + 0.1), (0.0, h + 0.14)], fl, segs=16, sharp=180)
    point("candle_l", (0, -0.1, h + 0.12), 1.2, (1.0, 0.6, 0.2), 0.03)


def swag(x0, x1, y, z_top, drop, n_swags, needles_n, bulbs=True, bows=True, bulb_power=5.0, lmax=0.2):
    """Pine garland hanging in swags between tie points."""
    span = (x1 - x0) / n_swags

    def zc(x):
        f = ((x - x0) / span) % 1.0
        return z_top - drop * (1 - (2 * f - 1) ** 2)

    g = needle_mat()

    def pf():
        x = random.uniform(x0, x1)
        return Vector((x, y + random.uniform(-0.05, 0.05), zc(x) + random.uniform(-0.045, 0.045))), None

    needles("swag", pf, needles_n, g, 0.08, lmax, 0.011)
    berry = toy("berry", (0.7, 0.02, 0.03), 0.15, 1.0)
    k = 0
    x = x0 + 0.12
    while x < x1 - 0.05:
        if bulbs:
            me_b = bpy.data.meshes.new("gb")
            b = bmesh.new()
            bmesh.ops.create_icosphere(b, subdivisions=2, radius=0.04)
            b.to_mesh(me_b)
            b.free()
            new_obj("gb", me_b, Tr(x, y - 0.12, zc(x) - 0.03 + random.uniform(-.03, .03)))
            smooth(me_b)
            me_b.materials.append(emission("gbm%d" % k, BULBS[k % len(BULBS)], bulb_power))
        if k % 2 == 0:
            for j in range(3):
                ball("berry", 0.035, (x + 0.12 + random.uniform(-.05, .05), y - 0.12, zc(x + 0.12) + random.uniform(-.04, .05)), berry, segs=14)
        k += 1
        x += 0.24
    if bows:
        rb = toy("swagbow", (0.72, 0.03, 0.035), 0.32, 0.5)
        for i in range(n_swags + 1):
            if 0 < i < n_swags or n_swags == 1:
                continue
        for xb in (x0 + 0.02, x1 - 0.02):
            with group(Tr(xb, y - 0.12, z_top - 0.02) @ Rx(deg(80)) @ S(0.42)):
                bow3d(rb)


def stone_mat():
    stone = noisy("stone", (0.21, 0.19, 0.17), (0.54, 0.49, 0.43), scale=3.5, rough=0.9, bump=0.5, per_object=True)
    tint_by_object(stone, 0.6, 1.15)
    return stone


def stone_courses(x0, x1, zlo, zhi, yf, stone, half=None, row=0.2):
    """Rows of rounded stones between x0..x1 and zlo..zhi; half(z) gives the half-width of a centred opening."""
    z, r = zlo, 0
    while z < zhi - 1e-6:
        h = min(row * random.uniform(0.88, 1.12), zhi - z)
        if zhi - (z + h) < 0.08:
            h = zhi - z
        x = x0 - (random.uniform(0.08, 0.22) if r % 2 else 0.0)
        cut = max(half(z + 0.01), half(z + h * 0.5)) if half else 0.0
        while x < x1:
            w = random.uniform(0.24, 0.44)
            a, b = max(x, x0), min(x + w, x1)
            if x1 - b < 0.1:
                b = x1
                w = 10
            parts = ((a, min(b, -cut)), (max(a, cut), b)) if cut > 0 else ((a, b),)
            for (c, d) in parts:
                if d - c > 0.07:
                    dp = 0.14 + random.uniform(0, 0.06)
                    box("stone", (d - c - 0.022, dp, h - 0.022), ((c + d) / 2, yf - dp / 2 + 0.07, z + h / 2), stone, bevel=0.03, segs=3)
            x += w
        z += h
        r += 1


def fireplace(embers=True, stockings=True, garland=True, candles=True):
    """Stone fireplace, front at about y=-0.15, floor at z=0. Opening per FP_OPEN."""
    ow, z0, spring, rise = FP_OPEN["w"], FP_OPEN["z0"], FP_OPEN["spring"], FP_OPEN["rise"]
    hw = ow / 2
    WX, top = 1.25, 1.9
    stone = stone_mat()
    mortar = principled("mortar", (0.09, 0.085, 0.08), 0.95)
    soot = noisy("soot", (0.004, 0.004, 0.004), (0.022, 0.018, 0.015), scale=9.0, rough=0.95, bump=0.3)

    Rc = (hw * hw + rise * rise) / (2 * rise)      # circle through the two springing points and the crown
    cz = spring + rise - Rc
    phi = math.asin(hw / Rc)

    def half(z):
        if z < spring:
            return hw
        return math.sqrt(max(0.0, Rc * Rc - (z - cz) ** 2)) if z < spring + rise else 0.0

    # backing wall with the opening cut out of it
    arch = [(Rc * math.sin(phi - 2 * phi * i / 20), cz + Rc * math.cos(phi - 2 * phi * i / 20)) for i in range(21)]
    outline = [(-WX, z0), (-WX, top), (WX, top), (WX, z0), (hw, z0)] + arch + [(-hw, z0)]
    slab("backing", outline, 0.36, mortar, loc=(0, 0.1, 0))
    # hearth slab and firebox
    box("hearth", (2.86, 1.0, z0), (0, -0.2, z0 / 2), stone, bevel=0.035, segs=3)
    box("fb_back", (ow + 0.3, 0.05, 1.3), (0, 0.62, z0 + 0.6), soot)
    box("fb_floor", (ow + 0.3, 0.9, 0.02), (0, 0.2, z0 + 0.005), soot)
    for sx in (-1, 1):
        box("fb_side", (0.05, 0.75, 1.3), (sx * (hw + 0.14), 0.3, z0 + 0.6), soot)
    box("fb_top", (ow + 0.3, 0.75, 0.05), (0, 0.3, spring + rise + 0.06), soot)

    random.seed(17)
    yf = -0.1
    stone_courses(-WX, WX, z0, top, yf, stone, half)
    # arch stones, radial around the arch's centre
    n = 9
    for i in range(n):
        a = -phi + 2 * phi * (i + 0.5) / n          # angle from straight up
        tk = 0.27 if i == n // 2 else 0.21
        rad = Rc + tk / 2 - 0.012
        seg = 2 * phi * (Rc + tk / 2) / n
        box("voussoir", (seg - 0.02, 0.25, tk), (rad * math.sin(a), yf - 0.065, cz + rad * math.cos(a)), stone, bevel=0.03, segs=3, rot=Ry(a))

    # grate and logs
    iron = toy("iron", (0.012, 0.012, 0.014), 0.5, 0.2)
    for i in range(6):
        x = -0.4 + 0.16 * i
        tube("bar", [(x, -0.02, z0 + 0.14), (x, 0.0, z0 + 0.07), (x, 0.42, z0 + 0.07), (x, 0.44, z0 + 0.16)], 0.014, iron, segs=6, sub=1)
    for sx in (-1, 1):
        tube("foot", [(sx * 0.44, 0.0, z0), (sx * 0.44, 0.0, z0 + 0.07), (sx * 0.44, 0.42, z0 + 0.07), (sx * 0.44, 0.42, z0)], 0.016, iron, segs=6, sub=1)
    bark = noisy("logbark", (0.035, 0.018, 0.01), (0.22, 0.11, 0.05), scale=7.0, rough=0.85, bump=0.9, per_object=True)
    endm = noisy("logend", (0.3, 0.17, 0.07), (0.62, 0.42, 0.2), scale=18.0, rough=0.8, bump=0.2)
    for (r_, ln, loc, rz, ry) in ((0.095, 0.86, (-0.02, 0.26, z0 + 0.18), 6, 0), (0.085, 0.8, (0.03, 0.09, z0 + 0.17), -7, 0),
                                  (0.08, 0.7, (0.0, 0.17, z0 + 0.33), 14, 6)):
        with group(Tr(*loc) @ Rz(deg(rz)) @ Ry(deg(90 + ry))):
            cyl("log", r_, r_ * 0.94, ln, (0, 0, 0), bark, segs=20, bevel=0.012)
            for sz in (-1, 1):
                cyl("logend", r_ * 0.8, r_ * 0.8, 0.012, (0, 0, sz * ln / 2), endm, segs=20)
    if embers:
        em = glow_mat("ember", (1.0, 0.22, 0.02), 1.6, base=(0.5, 0.08, 0.02), rough=0.8)
        for i in range(26):
            lump("ember", random.uniform(0.012, 0.028), (random.uniform(-0.34, 0.34), random.uniform(0.0, 0.3), z0 + 0.035), em, strength=0.01, scale=0.05, sub=2)
        point("ember_l", (0, 0.1, z0 + 0.1), 4.0, (1.0, 0.4, 0.1), 0.15)

    # mantel
    wood = plank_material("mantel", (0.1, 0.045, 0.02), (0.34, 0.17, 0.075), sx=0.35)
    box("mantel", (2.9, 0.62, 0.2), (0, -0.07, top + 0.1), wood, bevel=0.035, segs=3)
    box("mantel_lip", (2.7, 0.5, 0.07), (0, -0.05, top - 0.03), wood, bevel=0.02, segs=3)
    for sx in (-1, 1):
        box("corbel", (0.16, 0.3, 0.26), (sx * 1.08, -0.16, top - 0.15), wood, bevel=0.04, segs=3)
    mt = top + 0.2
    if garland:
        swag(-1.3, 1.3, -0.22, mt + 0.085, 0.05, 3, 6500, lmax=0.15)
    if stockings:
        for (x, col, fl) in ((-1.0, (0.62, 0.025, 0.03), 1), (1.0, (0.02, 0.27, 0.09), -1)):
            with group(Tr(x, -0.42, top - 0.1) @ Rz(deg(-fl * 8)) @ S(0.85)):
                stocking(col, fl)
    if candles:
        for (x, h) in ((-0.62, 0.34), (-0.45, 0.25), (0.55, 0.32)):
            with group(Tr(x, -0.02, mt)):
                candle(h)


def make_fireplace():
    fireplace()
    bg.inputs["Color"].default_value = (0.72, 0.78, 0.9, 1)
    bg.inputs["Strength"].default_value = 0.3
    area("key", (-3.5, -6.0, 5.0), (0, 0, 1.2), 6.0, 620, (1.0, 0.93, 0.84))
    area("fill", (5.0, -6.0, 0.5), (0, 0, 1.0), 6.0, 150, (0.82, 0.88, 1.0))
    ortho_cam(FP_W, 1200, 1040, zc=FP_H / 2)
    o = FP_OPEN
    sx, sy = 600 / FP_W, 520 / FP_H
    x = (FP_W / 2 - o["w"] / 2) * sx
    y = (FP_H - (o["spring"] + o["rise"])) * sy
    w = o["w"] * sx
    h = (o["spring"] + o["rise"] - o["z0"]) * sy
    with open(OUT.replace(".png", "_meta.txt"), "w") as f:
        f.write("# fireplace.png is 600x520. Firebox opening where the app draws flames (pixels, origin top-left).\n")
        f.write("# The top of the opening is an arch: it is full width up to y=%d, then curves in.\n" % round((FP_H - o["spring"]) * sy))
        f.write("# Logs sit on a grate; their tops are near y=%d, the firebox floor is at y=%d.\n" % (round((FP_H - o["z0"] - 0.42) * sy), round((FP_H - o["z0"]) * sy)))
        f.write("opening=%d,%d,%d,%d\n" % (round(x), round(y), round(w), round(h)))
        f.write("x=%d\ny=%d\nw=%d\nh=%d\n" % (round(x), round(y), round(w), round(h)))


# ------------------------------------------------------------------ big tree
def big_tree(height=4.7, snow=True, pot=True, seed=5, needle_density=620, tiers=12, spread=1.3):
    random.seed(seed)
    g = needle_mat("tree_needle", (0.006, 0.05, 0.022), (0.05, 0.26, 0.08), 9)
    core = toy("tree_core", (0.01, 0.06, 0.025), 0.9, 0.0)
    bark = noisy("tree_bark", (0.05, 0.025, 0.012), (0.2, 0.1, 0.05), scale=12.0, rough=0.85, bump=0.6)
    z_low = 1.0 if pot else 0.75
    tube("trunk", [(0, 0, 0.3), (0, 0, height * 0.5), (0, 0, height - 0.25)], lambda t: 0.13 - 0.1 * t, bark, segs=14, sub=4)
    lathe("core", [(0.0, z_low - 0.25), (spread * 0.5, z_low - 0.12), (spread * 0.34, z_low + 0.8), (0.04, height - 1.3), (0.0, height - 1.2)], core, segs=24, sharp=180)
    paths = []
    snow_balls = []
    tips, mids = [], []
    _cache["tree_tips"], _cache["tree_mids"], _cache["tree_height"] = tips, mids, height
    for i in range(tiers):
        t = i / (tiers - 1)
        z = z_low + (height - z_low - 0.4) * t ** 0.88
        R = spread * (1 - t) ** 0.9 + 0.2
        nb = int(round(15 - 7 * t))
        droop = 0.4 - 0.12 * t
        for k in range(nb):
            ang = math.tau * (k + random.uniform(-0.25, 0.25)) / nb + i * 0.55
            L = R * random.uniform(0.86, 1.06)
            ca, sa = math.cos(ang), math.sin(ang)

            def P(s, ca=ca, sa=sa, L=L, z=z, droop=droop):
                return Vector((s * L * ca, s * L * sa, z + 0.1 * L * math.sin(math.pi * min(1, s * 1.2)) - droop * L * s ** 1.6))

            main = [P(0.08 + 0.92 * j / 7) for j in range(8)]
            tips.append(P(1.0))
            mids.append(P(random.uniform(0.45, 0.8)))
            paths.append((main, 0.075))
            tube("bough", main, lambda u, L=L: (0.11 - 0.085 * u) * min(1.0, L), core, segs=8, sub=2, flat=(0.55, 1.5), up=(0, 0, 1))
            # side sprays
            for (s0, da) in ((0.35, 0.6), (0.35, -0.6), (0.6, 0.5), (0.6, -0.5)):
                if L < 0.55 and s0 > 0.5:
                    continue
                b = P(s0)
                l2 = L * (0.42 if s0 < 0.5 else 0.3)
                c2, s2 = math.cos(ang + da), math.sin(ang + da)
                side = [b + Vector((c2 * l2 * j / 4, s2 * l2 * j / 4, -0.2 * l2 * (j / 4) ** 1.5)) for j in range(5)]
                paths.append((side, 0.06))
            if snow and random.random() < 0.62:
                s = random.uniform(0.3, 0.5)
                while s < 0.97:
                    p = P(s)
                    rr = (0.075 + 0.07 * (1 - s)) * min(1.0, L + 0.3) * random.uniform(0.85, 1.2)
                    snow_balls.append((p.x + random.uniform(-.07, .07), p.y + random.uniform(-.07, .07), p.z + 0.07, rr * random.uniform(0.8, 1.5), 0.42))
                    s += 0.075 / L
    # leader
    top = [Vector((0, 0, height - 0.5 + 0.1 * j)) for j in range(6)]
    paths.append((top, 0.05))
    for a in range(5):
        an = math.tau * a / 5
        paths.append(([Vector((0.04 * math.cos(an), 0.04 * math.sin(an), height - 0.5)) + Vector((math.cos(an), math.sin(an), 0.35)) * 0.07 * j for j in range(5)], 0.05))
    lens = []
    for pts, jit in paths:
        lens.append(sum((pts[j + 1] - pts[j]).length for j in range(len(pts) - 1)))
    total = sum(lens)
    cum = []
    acc = 0.0
    for l in lens:
        acc += l
        cum.append(acc)
    import bisect

    def pf():
        i = bisect.bisect_left(cum, random.uniform(0, total))
        pts, jit = paths[min(i, len(paths) - 1)]
        j = random.randrange(len(pts) - 1)
        u = random.random()
        p = pts[j].lerp(pts[j + 1], u)
        tg = (pts[j + 1] - pts[j]).normalized()
        return p + Vector((random.uniform(-jit, jit), random.uniform(-jit, jit), random.uniform(-jit, jit) * 0.6)), tg * 1.3 + Vector((0, 0, 0.1))

    needles("tree_needles", pf, int(total * needle_density), g, 0.08, 0.15, 0.011)
    if snow:
        snow_balls.append((0, 0, height - 0.02, 0.07, 0.9))
        blobs("tree_snow", snow_balls, snow_material(), voxel=0.022, fluff=0.02, fluff_scale=0.14)
    if pot:
        red = toy("pot", (0.68, 0.025, 0.03), 0.3, 0.6)
        lathe("pot", [(0.0, 0.0), (0.34, 0.0), (0.37, 0.03), (0.47, 0.5), (0.5, 0.52), (0.5, 0.62), (0.47, 0.64), (0.4, 0.62), (0.0, 0.6)], red, segs=48, sharp=35)
        torus("pot_band", 0.505, 0.035, gold_mat(), Tr(0, 0, 0.57), 48, 10)
        torus("pot_band2", 0.365, 0.025, gold_mat(), Tr(0, 0, 0.035), 48, 10)
        balls = [(random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), 0.62, 0.16, 0.45) for i in range(12)]
        blobs("pot_snow", balls, snow_material(), voxel=0.018, fluff=0.015, fluff_scale=0.15)


def make_tree():
    big_tree()
    sprite_lights(1.0, 2.4, rim=220)
    view_cam(1350, 1950, azim=0, elev=5, margin=0.01)


MODES.update({"fireplace": make_fireplace, "tree": make_tree})
