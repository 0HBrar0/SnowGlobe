# Overlay sprites: presents, snowball, snowman parts, plough.

RED = (0.62, 0.025, 0.03)
GREEN = (0.02, 0.26, 0.09)
GOLD = (0.95, 0.6, 0.17)
CREAM = (0.93, 0.9, 0.82)

PAPER = {
    "red": ((0.6, 0.03, 0.035), (0.8, 0.2, 0.18), "gold"),
    "green": ((0.03, 0.27, 0.11), (0.1, 0.44, 0.2), "red"),
    "gold": ((0.85, 0.5, 0.1), (0.98, 0.75, 0.3), "red"),
    "blue": ((0.05, 0.16, 0.5), (0.2, 0.36, 0.75), "cream"),
}


def ribbon_mat(kind):
    if kind == "gold":
        return toy("ribbon", (0.95, 0.66, 0.22), 0.3, 0.3, 0.6)
    if kind == "cream":
        return toy("ribbon", CREAM, 0.35, 0.3, 0.1)
    return toy("ribbon", (0.7, 0.03, 0.035), 0.3, 0.4, 0.2)


def present(kind="red", w=1.0, d=1.0, h=0.78, lid=True, bow=True, opened=False):
    """Gift box sitting on z=0, centred on the origin."""
    col, dot, rk = PAPER[kind]
    paper = paper_material("paper_" + kind, col, dot)
    paper.node_tree.nodes["Voronoi Texture"].inputs["Scale"].default_value = 7.0
    rib = ribbon_mat(rk)
    rw = 0.19 * min(w, d)
    if not opened:
        box("gift", (w, d, h), (0, 0, h / 2), paper, bevel=0.035, segs=4)
    else:
        t = 0.045
        inner = toy("inner", (0.75, 0.42, 0.2), 0.7, 0.0)
        box("floor", (w, d, t), (0, 0, t / 2), paper)
        for (sx, sy, px, py) in ((w, t, 0, -d / 2 + t / 2), (w, t, 0, d / 2 - t / 2), (t, d, -w / 2 + t / 2, 0), (t, d, w / 2 - t / 2, 0)):
            box("wall", (sx, sy, h), (px, py, h / 2), paper, bevel=0.012, segs=2)
        box("lining", (w - 2 * t, d - 2 * t, 0.02), (0, 0, h * 0.2), inner)
        # tissue paper and the warm light inside
        tissue = principled("tissue", (1.0, 0.86, 0.6), 0.6)
        tb = tissue.node_tree.nodes["Principled BSDF"]
        tb.inputs["Emission Color"].default_value = (1.0, 0.62, 0.2, 1)
        tb.inputs["Emission Strength"].default_value = 3.5
        balls = [(random.uniform(-0.3, 0.3) * w, random.uniform(-0.3, 0.3) * d, h * 0.62, 0.2, 0.5) for i in range(14)]
        blobs("tissue", balls, tissue, voxel=0.02, fluff=0.03, fluff_scale=0.12)
        point("glow", (0, 0, h * 0.95), 26.0, (1.0, 0.6, 0.2), 0.12)
        star = glow_mat("spark", (1.0, 0.8, 0.35), 9.0)
        for (x, y, z, r) in ((-0.2, -0.1, h + 0.28, 0.07), (0.16, 0.05, h + 0.46, 0.055), (0.02, -0.2, h + 0.66, 0.04)):
            for R in (I4, Ry(deg(90)), Rx(deg(90))):
                ball("spark", (r, r * 0.16, r * 0.16), (x, y, z), star, rot=R @ Ry(deg(45)), segs=12)
    for (sx, sy) in ((rw, d + 0.012), (w + 0.012, rw)):
        if not opened:
            box("band", (sx, sy, h + 0.006), (0, 0, h / 2), rib, bevel=0.02, segs=3)
        else:
            if sx < sy:
                for py in (-d / 2 - 0.002, d / 2 + 0.002):
                    box("band", (rw, 0.012, h), (0, py, h / 2), rib)
            else:
                for px in (-w / 2 - 0.002, w / 2 + 0.002):
                    box("band", (0.012, rw, h), (px, 0, h / 2), rib)

    def lid_piece():
        lh, ov = 0.2, 0.09
        box("lid", (w + ov, d + ov, lh), (0, 0, lh / 2), paper, bevel=0.03, segs=4)
        box("lband", (rw, d + ov + 0.012, lh + 0.012), (0, 0, lh / 2), rib, bevel=0.02, segs=3)
        box("lband", (w + ov + 0.012, rw, lh + 0.012), (0, 0, lh / 2), rib, bevel=0.02, segs=3)
        if bow:
            with group(Tr(0, 0, lh) @ Rz(deg(-18)) @ S(1.25 * min(w, d))):
                bow3d(rib)

    if lid and not opened:
        with group(Tr(0, 0, h - 0.07)):
            lid_piece()
    elif lid and opened:
        # lid leaning against the left side
        with group(Tr(-w / 2 - 0.34, 0.1, 0.02) @ Ry(deg(-68)) @ Tr(-(w + 0.09) / 2, 0, 0)):
            with group(Tr((w + 0.09) / 2, 0, 0)):
                lid_piece()


def make_present(kind, opened=False):
    random.seed(4)
    present(kind, opened=opened)
    sprite_lights(1.0, 0.7)
    view_cam(512, 512, azim=30, elev=20, margin=0.03)


def snowball(r=1.0, lumps=0.07):
    m = principled("snowball", (0.94, 0.965, 1.0), 0.6)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.6
    b.inputs["Subsurface Radius"].default_value = (0.3, 0.5, 0.9)
    b.inputs["Subsurface Scale"].default_value = 0.08 * r
    b.inputs["Sheen Weight"].default_value = 0.3
    # blue-grey toward the silhouette so it still reads on white
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs["Color1"].default_value = (0.94, 0.965, 1.0, 1)
    mix.inputs["Color2"].default_value = (0.42, 0.56, 0.8, 1)
    nt.links.new(lw.outputs["Facing"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 40 / r
    tex.inputs["Detail"].default_value = 5
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.02 * r
    nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    ob = lump("snowball", r, (0, 0, 0), m, strength=lumps * r, scale=0.45 * r, sub=5)
    tex2 = bpy.data.textures.new("sb2", 'CLOUDS')
    tex2.noise_scale = 0.13 * r
    d2 = ob.modifiers.new("fine", 'DISPLACE')
    d2.texture = tex2
    d2.strength = 0.03 * r
    d2.texture_coords = 'GLOBAL'
    return ob


def make_snowball():
    snowball()
    bg.inputs["Color"].default_value = (0.45, 0.58, 0.85, 1)
    bg.inputs["Strength"].default_value = 0.35
    area("key", (-3.2, -4.5, 4.5), (0, 0, 0), 5.0, 420, (1.0, 0.98, 0.95))
    area("fill", (4.5, -4.0, -1.5), (0, 0, 0), 6.0, 45, (0.6, 0.75, 1.0))
    area("rim", (2.5, 4.0, 3.0), (0, 0, 0), 4.0, 120, (0.75, 0.85, 1.0))
    view_cam(512, 512, margin=0.04)


# ------------------------------------------------------------------ snowman parts
def coal_mat():
    return noisy("coal", (0.012, 0.012, 0.016), (0.07, 0.07, 0.085), scale=6.0, rough=0.38, bump=0.6, coat=0.3)


def make_hat():
    blk = toy("hatfelt", (0.012, 0.012, 0.016), 0.62, 0.0)
    blk.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.25
    lathe("brim", [(0.0, 0.0), (0.6, 0.0), (0.66, 0.012), (0.68, 0.04), (0.66, 0.07), (0.4, 0.085), (0.0, 0.085)], blk, segs=64, sharp=70)
    lathe("crown", [(0.39, 0.06), (0.39, 0.3), (0.42, 0.74), (0.425, 0.78), (0.4, 0.815), (0.3, 0.83), (0.0, 0.83)], blk, segs=64, sharp=70)
    lathe("band", [(0.398, 0.085), (0.405, 0.09), (0.412, 0.25), (0.405, 0.255)], toy("hatband", (0.7, 0.03, 0.035), 0.45, 0.2), segs=64, sharp=70)
    gm = gold_mat()
    box("buckle", (0.16, 0.03, 0.15), (0.12, -0.4, 0.17), gm, bevel=0.02, segs=2, rot=Rz(deg(17)))
    box("buckle_in", (0.085, 0.034, 0.075), (0.12, -0.4, 0.17), toy("hb", (0.5, 0.02, 0.025), 0.5), rot=Rz(deg(17)))
    balls = [(-0.16 + 0.1 * i + random.uniform(-.03, .03), random.uniform(-0.12, 0.1), 0.84, random.uniform(0.09, 0.14), 0.45) for i in range(5)]
    balls += [(-0.52 + 0.07 * i, -0.2 + random.uniform(-.05, .05), 0.09, random.uniform(0.05, 0.085), 0.5) for i in range(4)]
    blobs("hatsnow", balls, snow_material(), voxel=0.012, fluff=0.012, fluff_scale=0.12)
    sprite_lights(0.9, 0.6, rim=300)
    view_cam(512, 400, azim=0, elev=13, margin=0.03)


def knit(name, cols, stripe=2.2, rows=38.0, axis='X', rib_axis=None):
    """Striped knitted wool: colour bands along one object axis, fine ribs across."""
    m = principled(name, cols[0], 0.92)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Sheen Weight"].default_value = 0.8
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = axis
    wave.wave_profile = 'SAW'
    wave.inputs["Scale"].default_value = stripe
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    n = len(cols)
    ramp.color_ramp.elements[0].color = (*cols[0], 1)
    ramp.color_ramp.elements[1].position = 1.0 / n
    ramp.color_ramp.elements[1].color = (*cols[1], 1)
    for i in range(2, n):
        e = ramp.color_ramp.elements.new(i / n)
        e.color = (*cols[i], 1)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    rib = nt.nodes.new("ShaderNodeTexWave")
    rib.wave_type = 'BANDS'
    rib.bands_direction = rib_axis or axis
    rib.inputs["Scale"].default_value = rows
    rib.inputs["Distortion"].default_value = 0.6
    rib.inputs["Detail"].default_value = 1.0
    rib.inputs["Detail Scale"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], rib.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.6
    bp.inputs["Distance"].default_value = 0.02
    nt.links.new(rib.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def make_scarf():
    cols = [(0.6, 0.03, 0.035), (0.9, 0.87, 0.8), (0.03, 0.27, 0.1), (0.9, 0.87, 0.8)]
    wool = knit("scarf", cols, stripe=0.62, rows=9, rib_axis='Z')
    wool_z = knit("scarf_end", cols, stripe=0.62, rows=9, axis='Z', rib_axis='X')
    # front of a ring around the neck; it thins out where it goes round the back
    R = 0.78
    pts = []
    for i in range(33):
        a = deg(-205 + 230 * i / 32)
        pts.append((R * math.cos(a), R * math.sin(a) * 0.9, 0.1 * math.sin(a) + 0.02 * math.cos(a * 3)))
    tube("ring", pts, lambda t: 0.15 * min(1.0, 0.12 + 4.5 * min(t, 1 - t)), wool, segs=20, sub=3, flat=(1.25, 0.7), up=(0, 0, 1))
    # the loose end: over the ring at the front-right, hanging down
    hang = [(0.36, -0.66, 0.13), (0.42, -0.77, 0.03), (0.46, -0.8, -0.14), (0.5, -0.79, -0.32), (0.52, -0.77, -0.47)]
    tube("end", hang, 0.15, wool_z, segs=20, sub=5, flat=(0.4, 1.15), up=(0, -1, 0))
    fr = principled("fringe", (0.9, 0.87, 0.8), 0.9)
    for i in range(8):
        x = 0.52 - 0.16 + 0.32 * i / 7
        tube("fr", [(x, -0.77, -0.47), (x + random.uniform(-.02, .02), -0.76, -0.6 + random.uniform(-.02, .02))], 0.02, fr, segs=6, sub=1)
    sprite_lights(1.0, 0.7, rim=200)
    view_cam(600, 320, azim=-5, elev=15, margin=0.02)


def carrot(length=0.6, r=0.09):
    m = noisy("carrot", (0.75, 0.2, 0.01), (1.0, 0.36, 0.03), scale=3.0, rough=0.5, bump=0.3, coat=0.2)
    m.node_tree.nodes["Noise Texture"].inputs["Scale"].default_value = 2.0
    prof = [(0.0, 0.0), (r * 0.8, 0.0), (r, 0.04)]
    n = 9
    for i in range(1, n + 1):
        t = i / n
        rr = r * (1 - t) ** 0.8
        z = 0.04 + (length - 0.04) * t
        prof.append((rr * (1.0 if i % 2 else 0.93) + (0.012 if i < n else 0.0), z))
    return lathe("carrot", prof, m, segs=28, sharp=180, subsurf=1)


def make_face():
    coal = coal_mat()
    for sx in (-1, 1):
        lump("eye", (0.085, 0.07, 0.09), (sx * 0.25, 0, 0.26), coal, strength=0.04, scale=0.09, sub=3)
    for i in range(6):
        t = -1 + 2 * i / 5
        lump("mouth", 0.047, (t * 0.3, 0, -0.34 + 0.13 * t * t), coal, strength=0.022, scale=0.06, sub=3)
    d = Vector((0.62, -0.74, -0.1)).normalized()
    with group(Tr(0.0, -0.02, -0.02) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()):
        carrot(0.62, 0.1)
    sprite_lights(1.0, 0.5, rim=160)
    view_cam(400, 400, margin=0.03)


def make_arm():
    bark = noisy("bark", (0.07, 0.035, 0.018), (0.26, 0.14, 0.07), scale=14.0, rough=0.8, bump=0.8)
    tube("arm", [(0, 0, 0), (0.45, 0, 0.07), (0.9, 0.02, 0.05), (1.3, 0, 0.16)], lambda t: 0.075 - 0.025 * t, bark, segs=10, sub=6)
    for (x0, z0, ang, ln, r) in ((1.3, 0.16, 52, 0.42, 0.04), (1.3, 0.16, 8, 0.48, 0.044), (1.3, 0.16, -38, 0.36, 0.037), (0.62, 0.06, 48, 0.32, 0.038)):
        a = deg(ang)
        tube("twig", [(x0 - 0.03, 0, z0), (x0 + ln * 0.5 * math.cos(a), 0.01, z0 + ln * 0.5 * math.sin(a) + 0.02),
                      (x0 + ln * math.cos(a), 0, z0 + ln * math.sin(a))], lambda t, r=r: r * (1 - 0.5 * t), bark, segs=8, sub=5)
    balls = [(0.2 + 0.16 * i, 0.0, 0.07 + 0.03 * (i % 2), 0.05, 0.5) for i in range(4)] + [(1.5, 0, 0.26, 0.04, 0.6), (1.62, 0, 0.5, 0.035, 0.6)]
    blobs("armsnow", balls, snow_material(), voxel=0.008, fluff=0.006, fluff_scale=0.08)
    sprite_lights(1.1, 0.6, rim=200)
    view_cam(400, 160, margin=0.02)


# ------------------------------------------------------------------ plough truck
def wheel(x, y, r=0.3, w=0.24):
    tire = principled("tire", (0.02, 0.02, 0.024), 0.75)
    hub = toy("hub", (0.82, 0.83, 0.86), 0.35, 0.3, 0.6)
    with group(Tr(x, y, r) @ Rx(deg(90))):
        cyl("tire", r, r, w, (0, 0, 0), tire, segs=48, bevel=0.07)
        cyl("hub", r * 0.55, r * 0.55, w + 0.02, (0, 0, 0), hub, segs=32, bevel=0.03)
        cyl("cap", r * 0.2, r * 0.2, w + 0.07, (0, 0, 0), gold_mat(), segs=20, bevel=0.02)
        for i in range(12):
            a = math.tau * i / 12
            box("tread", (0.07, 0.035, w * 0.94), ((r + 0.004) * math.cos(a), (r + 0.004) * math.sin(a), 0), tire, bevel=0.012, segs=2, rot=Rz(a + math.pi / 2))


def plough_truck():
    red = toy("truck_red", (0.7, 0.025, 0.03), 0.3, 0.6)
    dark = toy("truck_dark", (0.05, 0.05, 0.06), 0.5, 0.2)
    glass = toy("truck_glass", (0.2, 0.36, 0.55), 0.08, 1.0)
    steel = toy("steel", (0.75, 0.77, 0.8), 0.3, 0.3, 0.7)
    yel = toy("blade", (0.98, 0.62, 0.08), 0.35, 0.5)
    box("chassis", (2.3, 0.86, 0.16), (-0.05, 0, 0.4), dark, bevel=0.04, segs=3)
    box("hood", (0.78, 0.98, 0.46), (0.68, 0, 0.7), red, bevel=0.1, segs=6)
    box("cab", (0.86, 1.0, 0.95), (-0.08, 0, 0.94), red, bevel=0.13, segs=6)
    box("bed", (0.9, 0.98, 0.42), (-0.93, 0, 0.68), red, bevel=0.07, segs=5)
    box("bedrail", (0.94, 1.02, 0.07), (-0.93, 0, 0.9), dark, bevel=0.025, segs=3)
    # windows
    for sy in (-1, 1):
        box("win", (0.56, 0.03, 0.4), (-0.06, sy * 0.495, 1.1), glass, bevel=0.012, segs=3)
        box("handle", (0.1, 0.03, 0.03), (-0.3, sy * 0.505, 0.8), steel, bevel=0.01, segs=2)
    box("windshield", (0.03, 0.78, 0.4), (0.345, 0, 1.1), glass, bevel=0.012, segs=3)
    # grille, lamps, bumper
    box("grille", (0.03, 0.56, 0.2), (1.07, 0, 0.72), dark, bevel=0.01, segs=2)
    lamp = glow_mat("headlamp", (1.0, 0.82, 0.45), 4.0)
    for sy in (-1, 1):
        ball("lamp", (0.05, 0.09, 0.09), (1.06, sy * 0.37, 0.74), lamp, segs=20)
    box("bumper", (0.1, 1.04, 0.1), (1.1, 0, 0.47), steel, bevel=0.03, segs=3)
    for (x, r) in ((0.66, 0.31), (-0.82, 0.31)):
        for sy in (-1, 1):
            wheel(x, sy * 0.43, r)
            # mudguard
            pts = [(x + 0.4 * math.cos(deg(a)), sy * 0.43, 0.31 + 0.4 * math.sin(deg(a))) for a in range(0, 181, 20)]
            tube("guard", pts, 0.05, dark, segs=8, sub=2, flat=(2.7, 0.6), up=(0, 1, 0))
    # beacon
    cyl("beacon_base", 0.09, 0.09, 0.05, (-0.08, 0, 1.44), dark, segs=24, bevel=0.01)
    amber = glow_mat("beacon", (1.0, 0.5, 0.05), 7.0, base=(1.0, 0.45, 0.05), rough=0.15)
    lathe("beacon", [(0.075, 1.46), (0.078, 1.56), (0.06, 1.61), (0.0, 1.625)], amber, segs=24, loc=(-0.08, 0, 0), sharp=80)
    point("beacon_l", (-0.08, -0.25, 1.75), 5.0, (1.0, 0.55, 0.1), 0.1)
    # exhaust stack
    cyl("stack", 0.045, 0.045, 0.6, (-0.56, 0.4, 1.2), steel, segs=16, bevel=0.01)
    # blade: curved, on two arms
    R0, R1 = 0.5, 0.555
    outline = [(R0 * math.cos(deg(a)), R0 * math.sin(deg(a))) for a in range(118, 243, 8)]
    outline += [(R1 * math.cos(deg(a)), R1 * math.sin(deg(a))) for a in range(242, 117, -8)]
    with group(Tr(1.9, 0, 0.62)):
        slab("blade", outline, 1.2, yel, bevel=0.012, segs=2)
        slab("edge", [(R0 * math.cos(deg(a)), R0 * math.sin(deg(a))) for a in range(226, 247, 4)] +
             [((R1 + 0.02) * math.cos(deg(a)), (R1 + 0.02) * math.sin(deg(a))) for a in range(246, 225, -4)], 1.23, steel, bevel=0.008, segs=2)
        for sy in (-1, 1):
            slab("rib", [(R1 * math.cos(deg(a)), R1 * math.sin(deg(a))) for a in range(125, 236, 10)] +
                 [((R1 + 0.06) * math.cos(deg(a)), (R1 + 0.06) * math.sin(deg(a))) for a in range(235, 124, -10)], 0.06, dark, loc=(0, sy * 0.36, 0))
    for sy in (-1, 1):
        tube("arm", [(1.0, sy * 0.3, 0.42), (1.38, sy * 0.36, 0.5)], 0.045, dark, segs=10, sub=1)
        tube("ram", [(1.05, sy * 0.3, 0.62), (1.4, sy * 0.36, 0.85)], 0.03, steel, segs=10, sub=1)
    # snow riding along
    balls = [(-0.08 + random.uniform(-0.3, 0.3), random.uniform(-0.35, 0.35), 1.42, random.uniform(0.13, 0.19), 0.4) for i in range(10)]
    balls += [(0.7 + random.uniform(-0.25, 0.22), random.uniform(-0.35, 0.35), 0.94, random.uniform(0.11, 0.16), 0.4) for i in range(8)]
    balls += [(-0.93 + random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 0.95 + random.uniform(0, 0.12), random.uniform(0.16, 0.26), 0.6) for i in range(14)]
    blobs("trucksnow", balls, snow_material(), voxel=0.016, fluff=0.02, fluff_scale=0.15)


def make_plough():
    random.seed(8)
    plough_truck()
    sprite_lights(1.0, 1.3, rim=180)
    view_cam(1024, 600, azim=17, elev=7, margin=0.02)


MODES.update({
    "present_red": lambda: make_present("red"), "present_green": lambda: make_present("green"),
    "present_gold": lambda: make_present("gold"), "present_open": lambda: make_present("red", True),
    "snowball": make_snowball, "snowman_hat": make_hat, "snowman_scarf": make_scarf,
    "snowman_face": make_face, "snowman_arm": make_arm, "plough": make_plough,
})
