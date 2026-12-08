# Six themed folder icons. All share one folder shape: back plate with a tab on the top-left, front flap leaning forward.


def round_poly(pts, r, n=6):
    """Round every corner of a 2D polygon [(x, z), ...]; r may be a list with one radius per corner."""
    P = [Vector((p[0], p[1])) for p in pts]
    m = len(P)
    out = []
    for i in range(m):
        rr = r[i] if isinstance(r, (list, tuple)) else r
        A, B, C = P[i - 1], P[i], P[(i + 1) % m]
        d1, d2 = (A - B).normalized(), (C - B).normalized()
        th = d1.angle(d2)
        if rr <= 0 or th > math.pi - 0.01:
            out.append((B.x, B.y))
            continue
        t = min(rr / math.tan(th / 2), (A - B).length * 0.49, (C - B).length * 0.49)
        rr = t * math.tan(th / 2)
        cen = B + (d1 + d2).normalized() * (rr / math.sin(th / 2))
        v0, v1 = (B + d1 * t) - cen, (B + d2 * t) - cen
        a0 = math.atan2(v0.y, v0.x)
        da = math.atan2(v1.y, v1.x) - a0
        while da > math.pi:
            da -= math.tau
        while da < -math.pi:
            da += math.tau
        for k in range(n + 1):
            a = a0 + da * k / n
            out.append((cen.x + rr * math.cos(a), cen.y + rr * math.sin(a)))
    return out


F_W, F_H, F_TAB, F_FRONT = 1.0, 0.68, 0.09, 0.6
F_TILT = 8.0


def folder_back(mat, depth=0.05):
    w = F_W / 2
    pts = [(-w, 0), (w, 0), (w, F_H), (-0.04, F_H), (-0.11, F_H + F_TAB), (-w, F_H + F_TAB)]
    return slab("f_back", round_poly(pts, [0.05, 0.05, 0.05, 0.03, 0.035, 0.05]), depth, mat, loc=(0, 0.05, 0), bevel=0.012, segs=3)


def folder_front(mat, depth=0.05, extra=None):
    """Builds the flap; extra() is called inside the flap's own tilted space (flap face at y=-depth/2)."""
    w = F_W / 2
    with group(Tr(0, -0.035, 0) @ Rx(deg(F_TILT))):
        ob = slab("f_front", round_poly([(-w, 0), (w, 0), (w, F_FRONT), (-w, F_FRONT)], 0.05), depth, mat, bevel=0.014, segs=3)
        if extra:
            extra()
    return ob


def folder_paper():
    paper = toy("sheet", (0.96, 0.96, 0.94), 0.6, 0.0)
    slab("sheet", round_poly([(-0.44, 0.05), (0.44, 0.05), (0.44, 0.655), (-0.44, 0.655)], 0.02), 0.012, paper, loc=(0.0, 0.0, 0.0), rot=Ry(deg(-2.5)))


def snow_line(name, segs, r=0.06, voxel=0.01, drips=0.25, zs=0.6, fluff=0.008):
    """segs: [(x0, y0, z0, x1, y1, z1), ...] lines to pile snow along."""
    balls = []
    for (x0, y0, z0, x1, y1, z1) in segs:
        L = math.dist((x0, y0, z0), (x1, y1, z1))
        n = max(2, int(L / (r * 0.55)))
        for i in range(n + 1):
            t = i / n
            rr = r * random.uniform(0.8, 1.25)
            p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + random.uniform(-0.01, 0.01), z0 + (z1 - z0) * t + rr * 0.15)
            balls.append((*p, rr, zs))
            if random.random() < drips:
                balls.append((p[0], p[1] - 0.02, p[2] - rr * 0.75, rr * 0.45, 1.5))
    return blobs(name, balls, snow_material(), voxel=voxel, fluff=fluff, fluff_scale=0.08)


def flap_top_y():
    """World y of the flap's top edge (it leans toward the viewer)."""
    return -0.035 - F_FRONT * math.sin(deg(F_TILT))


def folder_snowy():
    back = toy("fold_back", (0.8, 0.47, 0.08), 0.5, 0.15)
    front = toy("fold_front", (0.98, 0.7, 0.17), 0.45, 0.2)
    folder_back(back)
    folder_paper()
    folder_front(front)
    ty = flap_top_y()
    snow_line("fsnow", [(-0.47, 0.05, F_H + F_TAB + 0.01, -0.14, 0.05, F_H + F_TAB + 0.01),
                        (-0.02, 0.05, F_H + 0.01, 0.47, 0.05, F_H + 0.01)], r=0.075, drips=0.0)
    snow_line("fsnow2", [(-0.46, ty - 0.01, F_FRONT * math.cos(deg(F_TILT)) + 0.0, 0.46, ty - 0.01, F_FRONT * math.cos(deg(F_TILT)) + 0.0)], r=0.062, drips=0.3)


def folder_gift():
    col, dot, _ = PAPER["red"]
    paper = paper_material("fgift", col, dot)
    paper.node_tree.nodes["Voronoi Texture"].inputs["Scale"].default_value = 12.0
    back = paper_material("fgift_b", (0.42, 0.02, 0.025), (0.6, 0.12, 0.1))
    back.node_tree.nodes["Voronoi Texture"].inputs["Scale"].default_value = 12.0
    rib = ribbon_mat("gold")
    folder_back(back)

    def deco():
        box("vband", (0.12, 0.062, F_FRONT + 0.008), (0.17, 0, F_FRONT / 2), rib, bevel=0.012, segs=3)
        box("hband", (F_W + 0.008, 0.062, 0.12), (0, 0, 0.3), rib, bevel=0.012, segs=3)
        with group(Tr(0.17, -0.05, 0.3) @ Rx(deg(84)) @ S(0.62)):
            bow3d(rib)

    folder_front(paper, extra=deco)
    box("tabband", (0.12, 0.062, F_TAB + 0.012), (-0.3, 0.05, F_H + F_TAB / 2 + 0.002), rib, bevel=0.012, segs=3)


def folder_gingerbread():
    gb = gingerbread_mat()
    gb.node_tree.nodes["Noise Texture"].inputs["Scale"].default_value = 3.0
    ic = icing_mat()
    folder_back(gb, depth=0.07)

    def deco():
        y = -0.04
        # piped icing: scallops under the top edge, a wavy line above the bottom
        pts = []
        n = 9
        for i in range(n * 8 + 1):
            u = i / (n * 8)
            pts.append((-0.42 + 0.84 * u, y, F_FRONT - 0.075 - 0.045 * abs(math.sin(math.pi * u * n))))
        tube("scallop", pts, 0.017, ic, segs=8, sub=1)
        pts = [(-0.42 + 0.84 * i / 60, y, 0.085 + 0.022 * math.sin(i / 60 * math.tau * 6)) for i in range(61)]
        tube("wave", pts, 0.017, ic, segs=8, sub=1)
        for i in range(n + 1):
            ball("dot", (0.02, 0.014, 0.02), (-0.42 + 0.84 * i / n, y, F_FRONT - 0.04), ic, segs=10)
        for (x, c) in ((-0.2, (0.72, 0.03, 0.04)), (0.0, (0.03, 0.4, 0.12)), (0.2, (0.72, 0.03, 0.04))):
            ball("gum", (0.06, 0.04, 0.06), (x, y - 0.005, 0.3), toy("gum", c, 0.25, 0.9), segs=20)
            ball("gumdot", (0.016, 0.012, 0.016), (x + 0.1, y, 0.3), ic, segs=8)
        ball("gumdot", (0.016, 0.012, 0.016), (-0.3, y, 0.3), ic, segs=8)

    folder_front(gb, depth=0.07, extra=deco)
    # icing running along the top of the back and the tab
    balls = []
    for (x0, x1, z) in ((-0.46, -0.15, F_H + F_TAB), (-0.02, 0.46, F_H)):
        k = int((x1 - x0) / 0.035)
        for i in range(k + 1):
            x = x0 + (x1 - x0) * i / k
            balls.append((x, 0.05, z + 0.0, 0.045, 0.6))
            if i % 4 == 1:
                balls.append((x, 0.01, z - 0.045, 0.026, 1.6))
    blobs("icing_top", balls, ic, voxel=0.008, fluff=0.0)


def ice_mat(name="ice", base=(0.5, 0.75, 0.98), frost=(0.93, 0.97, 1.0), scale=16.0):
    m = principled(name, base, 0.12)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Subsurface Weight"].default_value = 0.5
    b.inputs["Subsurface Radius"].default_value = (0.2, 0.5, 1.0)
    b.inputs["Subsurface Scale"].default_value = 0.05
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 8
    tex.inputs["Roughness"].default_value = 0.7
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.47
    ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].position = 0.74
    ramp.color_ramp.elements[1].color = (*frost, 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    r2 = nt.nodes.new("ShaderNodeMapRange")
    r2.inputs["From Min"].default_value = 0.42
    r2.inputs["From Max"].default_value = 0.68
    r2.inputs["To Min"].default_value = 0.08
    r2.inputs["To Max"].default_value = 0.6
    nt.links.new(tex.outputs["Fac"], r2.inputs["Value"])
    nt.links.new(r2.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.25
    nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def folder_frosted():
    back = ice_mat("ice_back", (0.08, 0.28, 0.75), (0.5, 0.72, 1.0))
    front = ice_mat("ice_front", (0.2, 0.5, 0.95), (0.85, 0.94, 1.0))
    icy = toy("icicle", (0.75, 0.9, 1.0), 0.05, 1.0)
    icy.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.6
    icy.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (0.3, 0.6, 1.0)
    icy.node_tree.nodes["Principled BSDF"].inputs["Subsurface Scale"].default_value = 0.05
    folder_back(back)
    folder_paper()

    def deco():
        random.seed(12)
        x = -0.44
        while x < 0.45:
            ln = random.uniform(0.07, 0.2)
            rr = 0.02 + ln * 0.07
            lathe("icicle", [(rr * 0.9, 0.0), (rr, -0.01), (rr * 0.55, -ln * 0.5), (0.0, -ln)], icy, segs=12, loc=(x, -0.045, F_FRONT - 0.01), sharp=180)
            x += random.uniform(0.06, 0.11)
        # a raised ice crystal on the flap
        fm = toy("flake_ice", (0.93, 0.97, 1.0), 0.25, 0.6)
        c = Vector((0.0, -0.035, 0.25))
        for k in range(6):
            a = math.tau * k / 6 + math.pi / 2
            d = Vector((math.cos(a), 0, math.sin(a)))
            tube("fl_arm", [c, c + d * 0.17], 0.016, fm, segs=8, sub=1)
            for (u, ln) in ((0.5, 0.065), (0.76, 0.045)):
                for sg in (-1, 1):
                    b = Vector((math.cos(a + sg * math.pi / 3), 0, math.sin(a + sg * math.pi / 3)))
                    tube("fl_barb", [c + d * 0.17 * u, c + d * 0.17 * u + b * ln], 0.012, fm, segs=6, sub=1)
        ball("fl_hub", (0.03, 0.02, 0.03), tuple(c), fm, segs=12)

    folder_front(front, extra=deco)
    ty = flap_top_y()
    random.seed(5)
    snow_line("fsnow", [(-0.47, 0.05, F_H + F_TAB + 0.005, -0.14, 0.05, F_H + F_TAB + 0.005),
                        (-0.02, 0.05, F_H + 0.005, 0.47, 0.05, F_H + 0.005)], r=0.05, drips=0.0)
    snow_line("fsnow2", [(-0.47, ty - 0.012, F_FRONT * math.cos(deg(F_TILT)), 0.47, ty - 0.012, F_FRONT * math.cos(deg(F_TILT)))], r=0.045, drips=0.0)


def sweater_mat(name, base, c1, c2, zig=0.035):
    """Fair-isle knit: horizontal colour bands that zigzag, with stitch ribs."""
    m = principled(name, base, 0.95)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Sheen Weight"].default_value = 0.8
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    def math_node(op, a=None, bv=None, va=None, vb=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        if a is not None:
            nt.links.new(a, n.inputs[0])
        elif va is not None:
            n.inputs[0].default_value = va
        if bv is not None:
            nt.links.new(bv, n.inputs[1])
        elif vb is not None:
            n.inputs[1].default_value = vb
        return n.outputs[0]

    fx = math_node('FRACT', math_node('MULTIPLY', sep.outputs["X"], vb=8.0))
    tri = math_node('ABSOLUTE', math_node('SUBTRACT', fx, vb=0.5))            # 0..0.5
    zz = math_node('ADD', sep.outputs["Z"], math_node('MULTIPLY', tri, vb=zig * 2))
    fz = math_node('FRACT', math_node('MULTIPLY', zz, vb=1.0 / 0.3))
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    stops = [(0.0, base), (0.14, c1), (0.24, base), (0.32, c2), (0.56, c1), (0.62, c2), (0.86, base), (0.9, c1), (0.96, base)]
    ramp.color_ramp.elements[0].color = (*stops[0][1], 1)
    ramp.color_ramp.elements[1].position = stops[1][0]
    ramp.color_ramp.elements[1].color = (*stops[1][1], 1)
    for pos, c in stops[2:]:
        e = ramp.color_ramp.elements.new(pos)
        e.color = (*c, 1)
    nt.links.new(fz, ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    # stitches: little V shapes in columns
    sx = math_node('FRACT', math_node('MULTIPLY', sep.outputs["X"], vb=42.0))
    vx = math_node('ABSOLUTE', math_node('SUBTRACT', sx, vb=0.5))
    sz = math_node('FRACT', math_node('ADD', math_node('MULTIPLY', sep.outputs["Z"], vb=34.0), math_node('MULTIPLY', vx, vb=1.2)))
    hgt = math_node('MULTIPLY', math_node('SINE', math_node('MULTIPLY', sz, vb=math.pi)), math_node('SUBTRACT', vx, va=1.0))
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.9
    bp.inputs["Distance"].default_value = 0.02
    nt.links.new(hgt, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def folder_sweater():
    red, grn, crm = (0.58, 0.025, 0.03), (0.02, 0.24, 0.08), (0.92, 0.89, 0.82)
    front = sweater_mat("sw_front", red, crm, grn)
    back = sweater_mat("sw_back", grn, crm, red)
    cuff = knit("sw_cuff", [crm, (0.8, 0.77, 0.7)], stripe=3.2, rows=3.2)
    folder_back(back, depth=0.06)

    def deco():
        box("cuff", (F_W + 0.012, 0.075, 0.085), (0, 0, F_FRONT - 0.04), cuff, bevel=0.03, segs=4)
        box("hem", (F_W + 0.012, 0.075, 0.06), (0, 0, 0.03), cuff, bevel=0.025, segs=4)

    folder_front(front, depth=0.06, extra=deco)


def folder_cabin():
    logm = wood_material("log", (0.13, 0.06, 0.03), (0.4, 0.21, 0.1))
    endm = noisy("fl_end", (0.35, 0.2, 0.08), (0.66, 0.45, 0.22), scale=20.0, rough=0.8, bump=0.2)
    roofm = wood_material("roof", (0.07, 0.035, 0.025), (0.2, 0.1, 0.06))
    frame = toy("frame", (0.9, 0.85, 0.75), 0.5, 0.1)
    pane = emission("pane", (1.0, 0.5, 0.1), 2.4)
    folder_back(roofm, depth=0.06)

    def deco():
        n = 6
        r = F_FRONT / (2 * n)
        for i in range(n):
            z = r + i * 2 * r
            ln = F_W - 0.02 + (0.03 if i % 2 else 0.0)
            cyl("log", r * 1.07, r * 1.07, ln, (0, -0.01, z), logm, Ry(math.pi / 2), segs=20)
            for sx in (-1, 1):
                cyl("end", r * 0.82, r * 0.82, 0.01, (sx * ln / 2, -0.01, z), endm, Ry(math.pi / 2), segs=16)
        y = -0.062
        wx, wz, ws = 0.2, 0.31, 0.25
        box("wframe", (ws, 0.04, ws), (wx, y, wz), frame, bevel=0.012, segs=3)
        g = 0.022
        p = (ws - 0.05 - g) / 2
        for ix in (-1, 1):
            for iz in (-1, 1):
                box("pane", (p, 0.02, p), (wx + ix * (p + g) / 2, y - 0.018, wz + iz * (p + g) / 2), pane)
        box("sill", (ws + 0.06, 0.07, 0.03), (wx, y - 0.02, wz - ws / 2 - 0.005), frame, bevel=0.008, segs=2)
        box("door", (0.2, 0.035, 0.36), (-0.22, y, 0.18), toy("door", (0.55, 0.03, 0.035), 0.4, 0.3), bevel=0.012, segs=3)
        ball("knob", 0.016, (-0.15, y - 0.022, 0.18), gold_mat(), segs=12)
        point("winlamp", (wx, y - 0.2, wz), 0.5, (1.0, 0.6, 0.25), 0.05)
        balls = [(wx - ws / 2 + ws * i / 5, y - 0.03, wz - ws / 2 + 0.018, random.uniform(0.022, 0.03), 0.7) for i in range(6)]
        blobs("sillsnow", balls, snow_material(), voxel=0.006, fluff=0.0)
        for i in range(9):
            x = -0.44 + 0.88 * i / 8
            ball("bulb", 0.02, (x, y + 0.0, F_FRONT - 0.035 - 0.02 * (i % 2)), emission("fb%d" % i, BULBS[i % len(BULBS)], 7.0), segs=12)

    folder_front(logm, depth=0.05, extra=deco)
    ty = flap_top_y()
    random.seed(9)
    snow_line("fsnow", [(-0.47, 0.05, F_H + F_TAB + 0.01, -0.14, 0.05, F_H + F_TAB + 0.01),
                        (-0.02, 0.05, F_H + 0.01, 0.47, 0.05, F_H + 0.01)], r=0.07, drips=0.0)
    snow_line("fsnow2", [(-0.47, ty - 0.02, F_FRONT * math.cos(deg(F_TILT)) + 0.01, 0.47, ty - 0.02, F_FRONT * math.cos(deg(F_TILT)) + 0.01)], r=0.058, drips=0.25)


def folder_scene(fn):
    def make():
        random.seed(2)
        fn()
        sprite_lights(1.0, 0.55, rim=200)
        view_cam(1024, 1024, azim=13, elev=9, margin=0.03)
    return make


MODES.update({
    "folder_snowy": folder_scene(folder_snowy), "folder_gift": folder_scene(folder_gift),
    "folder_gingerbread": folder_scene(folder_gingerbread), "folder_frosted": folder_scene(folder_frosted),
    "folder_sweater": folder_scene(folder_sweater), "folder_cabin": folder_scene(folder_cabin),
})
