# Weather particles: autumn leaves and a cherry petal.


def leaf_surface(name, outline, mat, curl, thickness=0.012, rings=10, centre=None):
    """Fan a 2D outline [(x, z)] out from a centre point in rings and bend it with curl(x, z) -> y.
    The outline must be visible from the centre (star-shaped)."""
    if centre is None:
        centre = (0.0, (min(p[1] for p in outline) + max(p[1] for p in outline)) / 2)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cx, cz = centre
    c = bm.verts.new((cx, curl(cx, cz), cz))
    n = len(outline)
    grid = []
    for k in range(1, rings + 1):
        t = k / rings
        row = []
        for (x, z) in outline:
            px, pz = cx + (x - cx) * t, cz + (z - cz) * t
            row.append(bm.verts.new((px, curl(px, pz), pz)))
        grid.append(row)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((c, grid[0][i], grid[0][j]))
        for k in range(rings - 1):
            bm.faces.new((grid[k][i], grid[k + 1][i], grid[k + 1][j], grid[k][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me)
    me.materials.append(mat)
    smooth(me)
    so = ob.modifiers.new("solid", 'SOLIDIFY')
    so.thickness = thickness
    so.offset = 0.0
    return ob


def radial_outline(ctrl, centre, step=3.0):
    """ctrl: [(angle_deg, r), ...] for the right half from straight down (-90) to straight up (90); mirrored."""
    pts = []
    for (a0, r0), (a1, r1) in zip(ctrl, ctrl[1:]):
        k = max(1, int((a1 - a0) / step))
        for i in range(k):
            t = i / k
            a, r = deg(a0 + (a1 - a0) * t), r0 + (r1 - r0) * t
            pts.append((centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)))
    pts.append((centre[0], centre[1] + ctrl[-1][1]))
    return mirror_outline(pts)


def mirror_outline(half):
    """half: right side from bottom to top (x >= 0); returns the closed outline."""
    left = [(-x, z) for (x, z) in reversed(half) if x > 1e-6]
    return half + left


def leaf_mat(name, a, b, c):
    m = noisy(name, a, b, scale=2.2, rough=0.55, bump=0.0, coat=0.15, p0=0.3, p1=0.75)
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 9.0
    tex.inputs["Detail"].default_value = 6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.55
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (*c, 1)
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = 'MULTIPLY'
    mul.inputs["Fac"].default_value = 0.8
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(bs.inputs["Base Color"].links[0].from_socket, mul.inputs["Color1"])
    nt.links.new(ramp.outputs["Color"], mul.inputs["Color2"])
    nt.links.new(mul.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Subsurface Weight"].default_value = 0.25
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.3
    nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return m


def veins(curl, tips, vein_mat, stem=(0.0, -0.22), base=(0.0, 0.16), r=0.012):
    def P(x, z, lift=0.012):
        return (x, curl(x, z) - lift, z)
    tube("stem", [P(stem[0], stem[1], 0.0), P(0.01, base[1] * 0.3, 0.0), P(0, base[1])], lambda t: r * 1.7 - r * 0.6 * t, vein_mat, segs=8, sub=5)
    for (tx, tz, z0) in tips:
        n = 6
        pts = [P(tx * i / n, z0 + (tz - z0) * (i / n) ** 0.9) for i in range(n + 1)]
        tube("vein", pts, lambda t: r * (1 - 0.8 * t), vein_mat, segs=6, sub=2, round_ends=False)


def leaf_maple():
    cen = (0.0, 0.42)
    ctrl = [(-90, 0.26), (-72, 0.3), (-52, 0.36), (-40, 0.56), (-30, 0.4), (-22, 0.44), (-12, 0.3), (-2, 0.5), (8, 0.56), (17, 0.76),
            (26, 0.56), (33, 0.6), (42, 0.33), (52, 0.5), (60, 0.62), (67, 0.48), (73, 0.5), (78, 0.36), (84, 0.56), (90, 0.74)]
    curl = lambda x, z: 0.3 * x * x - 0.1 * (z - 0.6) ** 2 + 0.04 * math.sin(4 * x + 2 * z)
    m = leaf_mat("maple", (0.75, 0.12, 0.01), (1.0, 0.38, 0.03), (0.55, 0.12, 0.02))
    leaf_surface("leaf", radial_outline(ctrl, cen), m, curl, centre=cen)
    vm = toy("vein", (0.5, 0.1, 0.01), 0.5, 0.1)
    tips = []
    for (a, r) in ((90, 0.7), (17, 0.72), (60, 0.58), (-40, 0.52)):
        for sx in ((1,) if a == 90 else (1, -1)):
            tips.append((sx * r * math.cos(deg(a)), cen[1] + r * math.sin(deg(a)), 0.2))
    veins(curl, tips, vm, base=(0.0, 0.2))


def leaf_oval(col_a, col_b, col_c, vein_col, teeth=9, width=0.33, name="oval"):
    half = [(0.0, 0.0)]
    n = teeth * 2
    for i in range(1, n):
        t = i / n
        w = width * math.sin(math.pi * t ** 0.8) ** 0.85
        w *= 1.0 if i % 2 else 0.9
        half.append((w, t * 1.05 + (0.012 if i % 2 else 0)))
    half.append((0.0, 1.1))
    curl = lambda x, z: 0.55 * x * x + 0.12 * (z - 0.5) ** 2 - 0.06 * math.sin(3 * z + 3 * x)
    m = leaf_mat(name, col_a, col_b, col_c)
    leaf_surface("leaf", mirror_outline(half), m, curl)
    vm = toy("vein_" + name, vein_col, 0.5, 0.1)
    tips = [(0.0, 1.07, 0.0)]
    for i in range(1, 6):
        z0 = 0.12 + 0.15 * i
        w = width * math.sin(math.pi * min(1, (z0 + 0.14) / 1.05) ** 0.8) ** 0.85 * 0.85
        tips += [(w, z0 + 0.14, z0), (-w, z0 + 0.14, z0)]
    veins(curl, tips, vm, stem=(0.0, -0.2), base=(0.0, 0.02), r=0.01)


def leaf_spade():
    half = [(0.0, 0.0), (0.16, 0.02), (0.36, 0.1), (0.47, 0.24), (0.5, 0.4), (0.44, 0.44), (0.45, 0.56), (0.37, 0.6), (0.36, 0.72),
            (0.27, 0.76), (0.24, 0.88), (0.15, 0.92), (0.1, 1.02), (0.0, 1.12)]
    curl = lambda x, z: -0.35 * x * x + 0.2 * (z - 0.45) ** 2 + 0.05 * math.sin(5 * x)
    m = leaf_mat("spade", (0.9, 0.5, 0.02), (1.0, 0.8, 0.08), (0.75, 0.4, 0.05))
    leaf_surface("leaf", mirror_outline(half), m, curl)
    vm = toy("vein_s", (0.7, 0.4, 0.03), 0.5, 0.1)
    tips = [(0.0, 1.08, 0.0), (0.44, 0.38, 0.04), (-0.44, 0.38, 0.04), (0.4, 0.56, 0.2), (-0.4, 0.56, 0.2), (0.3, 0.74, 0.4), (-0.3, 0.74, 0.4)]
    veins(curl, tips, vm, stem=(0.02, -0.26), base=(0.0, 0.02), r=0.011)


def petal():
    half = [(0.0, 0.0), (0.05, 0.03), (0.16, 0.2), (0.28, 0.45), (0.33, 0.68), (0.3, 0.86), (0.2, 0.98), (0.1, 0.99), (0.04, 0.93), (0.0, 0.88)]
    half = [(p.x, p.z) for p in smooth_path([(x, 0, z) for (x, z) in half], 4)]
    curl = lambda x, z: 0.9 * x * x + 0.25 * (z - 0.5) ** 2
    m = principled("petal", (1.0, 0.6, 0.72), 0.5)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.2
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.5)
    b.inputs["Subsurface Scale"].default_value = 0.08
    b.inputs["Sheen Weight"].default_value = 0.5
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.9, 0.16, 0.36, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (1.0, 0.6, 0.72, 1)
    e = ramp.color_ramp.elements.new(0.3)
    e.color = (1.0, 0.36, 0.55, 1)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    leaf_surface("petal", mirror_outline(half), m, curl, thickness=0.02)


def leaf_scene(fn, rot, res=384):
    def make():
        with group(rot):
            fn()
        sprite_lights(1.0, 0.6, rim=260)
        view_cam(res, res, margin=0.03)
    return make


MODES.update({
    "leaf_1": leaf_scene(leaf_maple, Ry(deg(20)) @ Rx(deg(18)) @ Rz(deg(14))),
    "leaf_2": leaf_scene(lambda: leaf_oval((0.5, 0.03, 0.02), (0.85, 0.1, 0.03), (0.45, 0.05, 0.03), (0.35, 0.03, 0.02), name="red"),
                         Ry(deg(-32)) @ Rx(deg(-18)) @ Rz(deg(-10))),
    "leaf_3": leaf_scene(leaf_spade, Ry(deg(40)) @ Rx(deg(28)) @ Rz(deg(-16))),
    "petal": leaf_scene(petal, Ry(deg(-28)) @ Rx(deg(30)) @ Rz(deg(15)), 256),
})
