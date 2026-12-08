# Tree ornaments (each 160x180 in the app).

BAUBLE = {
    "red": ((0.72, 0.02, 0.03), 0.3), "gold": ((0.95, 0.58, 0.12), 0.75), "blue": ((0.03, 0.16, 0.62), 0.35),
    "green": ((0.02, 0.33, 0.1), 0.35), "silver": ((0.82, 0.84, 0.88), 0.8),
}


def bauble(kind="red", r=0.44):
    col, metal = BAUBLE[kind]
    m = toy("bauble_" + kind, col, 0.14, 1.0, metal)
    gm = gold_mat("cap")
    sphere("ball", r, (0, 0, 0), m, segs=64)
    cyl("cap", r * 0.25, r * 0.23, r * 0.27, (0, 0, r * 1.04), gm, segs=32, bevel=r * 0.03)
    torus("ring", r * 0.115, r * 0.03, gm, Tr(0, 0, r * 1.27) @ Rx(math.pi / 2), 24, 8)


def star(R=0.5, r=0.215, depth=0.2):
    gm = toy("star", (0.98, 0.66, 0.14), 0.25, 0.5, 0.7)
    outline = []
    for i in range(10):
        a = math.pi / 2 + math.tau * i / 10
        rr = R if i % 2 == 0 else r
        outline.append((rr * math.cos(a), rr * math.sin(a)))
    # faceted: each point rises to a ridge in the middle
    me = bpy.data.meshes.new("star")
    bm = bmesh.new()
    ring = [bm.verts.new((x, 0, z)) for (x, z) in outline]
    f = bm.verts.new((0, -depth, 0))
    k = bm.verts.new((0, depth, 0))
    for i in range(10):
        j = (i + 1) % 10
        bm.faces.new((ring[i], ring[j], f))
        bm.faces.new((ring[j], ring[i], k))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj("star", me)
    me.materials.append(gm)
    bv = ob.modifiers.new("bevel", 'BEVEL')
    bv.width = 0.02
    bv.segments = 3
    return ob


def candy_cane(h=1.0, r=0.075):
    m = striped("cane", (0.95, 0.94, 0.9), (0.74, 0.02, 0.03), scale=1.6, rough=0.16)
    hr = 0.2
    pts = [(0, 0, 0), (0, 0, h * 0.4), (0, 0, h - hr)]
    for a in range(160, -41, -20):
        pts.append((hr + hr * math.cos(deg(a)), 0, h - hr + hr * math.sin(deg(a))))
    tube("cane", pts, r, m, segs=20, sub=4)


def bell():
    gm = toy("bellgold", (0.98, 0.64, 0.15), 0.22, 0.5, 0.75)
    prof = [(0.0, 0.62), (0.07, 0.61), (0.15, 0.56), (0.2, 0.46), (0.23, 0.3), (0.28, 0.15), (0.37, 0.04), (0.45, 0.0),
            (0.46, -0.035), (0.42, -0.05), (0.36, -0.02), (0.0, 0.0)]
    lathe("bell", prof, gm, segs=56, sharp=180, subsurf=1)
    torus("lip", 0.44, 0.03, gm, Tr(0, 0, -0.02), 56, 10)
    ball("clapper", 0.085, (0.03, -0.05, -0.1), toy("clapper", (0.8, 0.45, 0.1), 0.3, 0.3, 0.8), segs=24)
    torus("loop", 0.07, 0.022, gm, Tr(0, 0, 0.74) @ Rx(math.pi / 2), 24, 8)
    with group(Tr(0, -0.17, 0.56) @ Rx(deg(78)) @ S(0.82)):
        bow3d(toy("bellbow", (0.72, 0.03, 0.035), 0.32, 0.5))


def gingerbread_mat():
    m = noisy("ginger", (0.3, 0.12, 0.03), (0.52, 0.25, 0.08), scale=5.0, rough=0.85, bump=0.0)
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 70
    tex.inputs["Detail"].default_value = 4
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.5
    bp.inputs["Distance"].default_value = 0.01
    nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def icing_mat():
    m = toy("icing", (0.97, 0.96, 0.93), 0.35, 0.3)
    m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.3
    return m


def gingerbread_man():
    gb = gingerbread_mat()
    balls = [(0, 0, 0.6, 0.23, 1.0)]
    for i in range(6):
        balls.append((0, 0, 0.36 - 0.1 * i, 0.2, 1.0))
    for sx in (-1, 1):
        for i in range(6):
            t = i / 5
            balls.append((sx * (0.12 + 0.34 * t), 0, 0.3 + 0.07 * t, 0.115, 1.0))      # arm
            balls.append((sx * (0.1 + 0.16 * t), 0, -0.2 - 0.32 * t, 0.125, 1.0))      # leg
    ob = blobs("cookie", balls, gb, voxel=0.012, fluff=0.0, fluff_scale=0.2)
    ob.matrix_world = CUR @ S3(1, 0.42, 1)
    ic = icing_mat()
    y = -0.085

    def zig(x0, z0, x1, z1, n=5, amp=0.035):
        pts = []
        d = Vector((x1 - x0, 0, z1 - z0))
        nrm = Vector((-d.z, 0, d.x)).normalized()
        for i in range(n + 1):
            p = Vector((x0, 0, z0)) + d * i / n + nrm * (amp if i % 2 else -amp)
            pts.append((p.x, y, p.z))
        tube("icing", pts, 0.02, ic, segs=8, sub=4)

    for sx in (-1, 1):
        zig(sx * 0.4, 0.28, sx * 0.4, 0.44, 4, 0.03)
        zig(sx * 0.15, -0.44, sx * 0.34, -0.5, 4, 0.03)
        ball("eye", (0.035, 0.02, 0.035), (sx * 0.085, y - 0.005, 0.65), ic, segs=12)
    tube("smile", [(-0.09, y - 0.005, 0.56), (-0.05, y - 0.008, 0.525), (0.0, y - 0.01, 0.51), (0.05, y - 0.008, 0.525), (0.09, y - 0.005, 0.56)],
         0.018, ic, segs=8, sub=5)
    for z, c in ((0.3, (0.72, 0.03, 0.04)), (0.16, (0.03, 0.4, 0.12)), (0.02, (0.72, 0.03, 0.04))):
        ball("button", (0.045, 0.03, 0.045), (0, y - 0.005, z), toy("gum", c, 0.25, 0.8), segs=16)


def orn_scene(fn, azim=0, elev=0, k=1.0, s=0.6):
    def make():
        random.seed(3)
        fn()
        sprite_lights(k, s, rim=180)
        view_cam(480, 540, azim=azim, elev=elev, margin=0.03)
    return make


def minigift():
    present("blue", h=0.8)


MODES.update({
    "orn_bauble_red": orn_scene(lambda: bauble("red")), "orn_bauble_gold": orn_scene(lambda: bauble("gold")),
    "orn_bauble_blue": orn_scene(lambda: bauble("blue")), "orn_bauble_green": orn_scene(lambda: bauble("green")),
    "orn_bauble_silver": orn_scene(lambda: bauble("silver")),
    "orn_star": orn_scene(star), "orn_candycane": orn_scene(candy_cane), "orn_bell": orn_scene(bell, elev=8),
    "orn_gingerbread": orn_scene(gingerbread_man), "orn_minigift": orn_scene(minigift, azim=30, elev=20, s=0.7),
})
