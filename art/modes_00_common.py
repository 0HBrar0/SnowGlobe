# Shared helpers for the sprite / icon / folder / wallpaper modes.
# Runs inside render_art.py's namespace (see the loader at the bottom of that file).


class group:
    """with group(T): everything built inside is placed in T (nests)."""
    def __init__(self, T):
        self.T = T

    def __enter__(self):
        global CUR
        self.prev = CUR
        CUR = CUR @ self.T
        return self

    def __exit__(self, *a):
        global CUR
        CUR = self.prev


def S(k):
    return Matrix.Scale(k, 4)


def S3(x, y, z):
    return Matrix.Diagonal((x, y, z, 1))


def deg(a):
    return math.radians(a)


def placed(fn, T, *a, **kw):
    """Call one of the old builders (cabin, pine) that take an absolute transform."""
    global CUR
    prev = CUR
    fn(prev @ T, *a, **kw)
    CUR = prev


# ------------------------------------------------------------------ materials
def toy(name, color, rough=0.4, coat=0.35, metallic=0.0, **kw):
    m = principled(name, color, rough, **kw)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Metallic"].default_value = metallic
    return m


def gold_mat(name="gold_m", rough=0.26):
    return toy(name, (0.95, 0.6, 0.17), rough, 0.3, 0.85)


def felt(name, color, bump=0.25, scale=180.0):
    m = principled(name, color, 0.9)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Sheen Weight"].default_value = 0.7
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 3
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.01
    nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def noisy(name, dark, light, scale=8.0, rough=0.7, bump=0.4, detail=5, coat=0.0, p0=0.35, p1=0.7, per_object=False):
    """Two-tone noise material; per_object shifts the pattern per object so repeated pieces differ."""
    m = principled(name, light, rough)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = coat
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    if per_object:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        add = nt.nodes.new("ShaderNodeVectorMath")
        nt.links.new(tc.outputs["Object"], add.inputs[0])
        nt.links.new(oi.outputs["Location"], add.inputs[1])
        nt.links.new(add.outputs["Vector"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = p0
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = p1
    ramp.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def tint_by_object(m, lo=0.75, hi=1.15):
    """Multiply a material's base colour by a random per-object value."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    val = nt.nodes.new("ShaderNodeMapRange")
    val.inputs["To Min"].default_value = lo
    val.inputs["To Max"].default_value = hi
    nt.links.new(oi.outputs["Random"], val.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = 'MULTIPLY'
    mul.inputs["Fac"].default_value = 1.0
    src = b.inputs["Base Color"]
    if src.links:
        nt.links.new(src.links[0].from_socket, mul.inputs["Color1"])
    else:
        mul.inputs["Color1"].default_value = src.default_value[:]
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        nt.links.new(val.outputs["Result"], comb.inputs[k])
    nt.links.new(comb.outputs["Color"], mul.inputs["Color2"])
    nt.links.new(mul.outputs["Color"], b.inputs["Base Color"])
    return m


def glow_mat(name, color, strength, base=None, rough=0.3):
    """Shaded surface that also glows (reads as a lit lamp rather than a flat patch)."""
    m = principled(name, base or color, rough)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def striped(name, col_a, col_b, scale=3.0, direction='DIAGONAL', rough=0.2, coat=1.0, split=0.5, bump=0.0):
    m = principled(name, col_a, rough)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = coat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = direction
    wave.inputs["Scale"].default_value = scale
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (*col_a, 1)
    ramp.color_ramp.elements[1].position = split
    ramp.color_ramp.elements[1].color = (*col_b, 1)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


# ------------------------------------------------------------------ meshes
def ball(name, size, loc, mat, rot=I4, segs=32):
    """Ellipsoid with radii size=(rx, ry, rz)."""
    if isinstance(size, (int, float)):
        size = (size, size, size)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(8, segs // 2), radius=1.0, matrix=S3(*size))
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, Tr(*loc) @ rot)
    me.materials.append(mat)
    smooth(me)
    return ob


def lump(name, size, loc, mat, rot=I4, strength=0.08, scale=0.4, sub=4):
    """Lumpy ball (coal, snowball, sack)."""
    if isinstance(size, (int, float)):
        size = (size, size, size)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=S3(*size))
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, Tr(*loc) @ rot)
    me.materials.append(mat)
    smooth(me)
    tex = bpy.data.textures.new(name + "_t", 'CLOUDS')
    tex.noise_scale = scale
    tex.noise_depth = 2
    dp = ob.modifiers.new("lump", 'DISPLACE')
    dp.texture = tex
    dp.strength = strength
    dp.texture_coords = 'GLOBAL'
    return ob


def lathe(name, prof, mat, segs=48, loc=(0, 0, 0), rot=I4, sharp=40, subsurf=0):
    """Spin a profile [(r, z), ...] around Z."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for (r, z) in prof:
        r = max(r, 1e-5)
        rings.append([bm.verts.new((r * math.cos(math.tau * i / segs), r * math.sin(math.tau * i / segs), z)) for i in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, Tr(*loc) @ rot)
    me.materials.append(mat)
    smooth(me)
    if subsurf:
        ss = ob.modifiers.new("ss", 'SUBSURF')
        ss.levels = ss.render_levels = subsurf
    else:
        es = ob.modifiers.new("split", 'EDGE_SPLIT')
        es.split_angle = math.radians(sharp)
    return ob


def smooth_path(pts, sub=6):
    P = [Vector(p) for p in pts]
    if len(P) < 3 or sub <= 1:
        return P
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return out


def tube(name, pts, r, mat, segs=12, sub=6, flat=(1.0, 1.0), round_ends=True, up=None, closed=False):
    """Sweep a circle (or ellipse) along a smoothed path. r: number or f(t) for t in 0..1."""
    P = smooth_path(pts, sub)
    if closed:
        P = P[:-1] if (P[0] - P[-1]).length < 1e-6 else P
    n = len(P)
    rf = r if callable(r) else (lambda t: r)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    tang = []
    for i in range(n):
        if closed:
            t = P[(i + 1) % n] - P[i - 1]
        else:
            t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        tang.append(t.normalized())
    N = Vector(up) if up else Vector((0, 0, 1))
    if abs(N.dot(tang[0])) > 0.9:
        N = Vector((0, 1, 0)) if not up else Vector((1, 0, 0))
    rings = []

    def ring(p, T, rad):
        nonlocal N
        N = (N - T * N.dot(T)).normalized()
        B = T.cross(N)
        return [bm.verts.new(p + (N * math.cos(math.tau * k / segs) * flat[0] + B * math.sin(math.tau * k / segs) * flat[1]) * rad)
                for k in range(segs)]

    if round_ends and not closed:
        r0 = rf(0.0)
        for a in (80, 55, 30):
            rings.append(ring(P[0] - tang[0] * r0 * math.sin(deg(a)) * min(flat), tang[0], r0 * math.cos(deg(a))))
    for i in range(n):
        rings.append(ring(P[i], tang[i], rf(i / (n - 1) if n > 1 else 0)))
    if round_ends and not closed:
        r1 = rf(1.0)
        for a in (30, 55, 80):
            rings.append(ring(P[-1] + tang[-1] * r1 * math.sin(deg(a)) * min(flat), tang[-1], r1 * math.cos(deg(a))))
    pairs = list(zip(rings, rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    for a, b in pairs:
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((a[k], a[j], b[j], b[k]))
    if not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me)
    me.materials.append(mat)
    smooth(me)
    return ob


def torus(name, R, r, mat, local=I4, seg=48, mseg=16):
    """Torus around local Z."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        u = math.tau * i / seg
        rings.append([bm.verts.new(((R + r * math.cos(math.tau * k / mseg)) * math.cos(u),
                                    (R + r * math.cos(math.tau * k / mseg)) * math.sin(u),
                                    r * math.sin(math.tau * k / mseg))) for k in range(mseg)])
    for i in range(seg):
        a, b = rings[i], rings[(i + 1) % seg]
        for k in range(mseg):
            j = (k + 1) % mseg
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, local)
    me.materials.append(mat)
    smooth(me)
    return ob


def slab(name, outline, depth, mat, loc=(0, 0, 0), rot=I4, bevel=0.0, segs=4, subsurf=0):
    """Extrude a 2D outline [(x, z), ...] along Y (centred), with an optional rounded edge."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    f = [bm.verts.new((x, -depth / 2, z)) for (x, z) in outline]
    k = [bm.verts.new((x, depth / 2, z)) for (x, z) in outline]
    n = len(outline)
    bm.faces.new(f)
    bm.faces.new(k)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f[i], f[j], k[j], k[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, Tr(*loc) @ rot)
    me.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new("bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = segs
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(50)
        mod.harden_normals = True
        smooth(me)
    return ob


def rounded_rect(w, h, r, n=8, x0=0.0, z0=0.0):
    """Outline of a rounded rectangle centred on (x0, z0). r may be 4 radii (bl, br, tr, tl)."""
    rs = r if isinstance(r, (tuple, list)) else (r, r, r, r)
    cs = [(-w / 2, -h / 2, 180), (w / 2, -h / 2, 270), (w / 2, h / 2, 0), (-w / 2, h / 2, 90)]
    out = []
    for (cx, cz, a0), rr in zip(cs, rs):
        sx = 1 if cx > 0 else -1
        sz = 1 if cz > 0 else -1
        if rr <= 0:
            out.append((x0 + cx, z0 + cz))
            continue
        for i in range(n + 1):
            a = deg(a0 + 90 * i / n)
            out.append((x0 + cx - sx * rr + rr * math.cos(a), z0 + cz - sz * rr + rr * math.sin(a)))
    return out


def bow3d(mat, s=1.0, loops=0.24, tails=True, knot_mat=None):
    """Ribbon bow lying on top of something: loops rise to the left and right (X), tails droop to the front (-Y)."""
    for sgn in (-1, 1):
        M = Tr(sgn * 0.2 * s, 0, 0.11 * s) @ Ry(sgn * deg(-28)) @ Rx(math.pi / 2) @ S3(1.0, 0.6, 1.5)
        torus("loop", loops * s * 0.8, 0.045 * s, mat, M, 36, 12)
        if tails:
            tube("tail", [(sgn * 0.03 * s, -0.03 * s, 0.05 * s), (sgn * 0.14 * s, -0.2 * s, 0.03 * s), (sgn * 0.26 * s, -0.36 * s, 0.0)],
                 0.05 * s, mat, segs=10, flat=(0.3, 1.0), up=(0, 0, 1))
    ball("knot", (0.085 * s, 0.085 * s, 0.075 * s), (0, 0, 0.07 * s), knot_mat or mat, segs=24)


def needles(name, pts_fn, n, mat, lmin=0.12, lmax=0.22, rad=0.011, bias=(0, 0, 0)):
    """n thin needle cones; pts_fn() returns (base Vector, preferred direction Vector or None)."""
    bz = Vector(bias)
    verts, faces = [], []
    for i in range(n):
        base, pref = pts_fn()
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if d.length < 0.2:
            continue
        d.normalize()
        if pref is not None:
            d = (d + pref).normalized()
        d = (d + bz).normalized()
        Ln = random.uniform(lmin, lmax)
        a = d.orthogonal().normalized() * rad
        b = d.cross(a)
        k = len(verts)
        verts += [base + a, base + b, base - a, base - b, base + d * Ln]
        faces += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = new_obj(name, me)
    me.materials.append(mat)
    return ob


def needle_mat(name="needle2", dark=(0.01, 0.07, 0.03), light=(0.08, 0.3, 0.1), scale=14):
    if name in _cache:
        return _cache[name]
    m = noisy(name, dark, light, scale=scale, rough=0.6, bump=0)
    _cache[name] = m
    return m


# ------------------------------------------------------------------ camera and light
def view_cam(res_x, res_y, azim=0.0, elev=0.0, margin=0.05, persp=None):
    """Orthographic camera that frames every renderable mesh.
    azim: degrees the camera swings toward +X (0 = straight front, looking along +Y). elev: degrees above."""
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = True
    a, e = deg(azim), deg(elev)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam = camera(d * 40, (0, 0, 0), 50)
    cam.data.type = 'ORTHO'
    cam.data.clip_end = 200
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    M = cam.matrix_world
    right, upv = M.col[0].xyz.normalized(), M.col[1].xyz.normalized()
    us, vs = [], []
    for ob in scene.objects:
        if ob.type != 'MESH' or ob.hide_render:
            continue
        eo = ob.evaluated_get(dg)
        for c in eo.bound_box:
            p = eo.matrix_world @ Vector(c)
            us.append(p.dot(right))
            vs.append(p.dot(upv))
    cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    w, h = max(us) - min(us), max(vs) - min(vs)
    aspect = res_x / res_y
    need_w = max(w, h * aspect) * (1 + 2 * margin)
    cam.data.ortho_scale = need_w if aspect >= 1 else need_w / aspect
    cam.location = right * cu + upv * cv + d * 40
    return cam


def sprite_lights(k=1.0, s=1.0, world=0.35, key=(1.0, 0.96, 0.9), rim=120.0):
    """Soft warm key from the upper left, cool fill from the right, cool rim from behind. s = scene size."""
    bg.inputs["Color"].default_value = (0.72, 0.78, 0.9, 1)
    bg.inputs["Strength"].default_value = world * k
    q = s * s
    area("key", (-3.0 * s, -5.0 * s, 4.5 * s), (0, 0, 0), 6.0 * s, 400 * k * q, key)
    area("fill", (4.5 * s, -5.0 * s, -0.5 * s), (0, 0, 0), 6.0 * s, 95 * k * q, (0.82, 0.88, 1.0))
    if rim:
        area("rim", (2.5 * s, 4.0 * s, 4.0 * s), (0, 0, 0), 4.0 * s, rim * k * q, (0.75, 0.85, 1.0))
