# Three 16:9 wallpapers. Rendered at the size in SG_WALL_RES (default 1920x1080); build.py scales to 3840x2160.


def wall_setup():
    rx, ry = (int(v) for v in os.environ.get("SG_WALL_RES", "1920x1080").split("x"))
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.render.film_transparent = False
    scene.cycles.max_bounces = 6


def sky_world(horizon, zenith, strength=1.0, top=0.35):
    nt = world.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value = -0.02
    mp.inputs["From Max"].default_value = top
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*horizon, 1)
    ramp.color_ramp.elements[1].color = (*zenith, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def add_glare(threshold=1.0, strength=0.5, size=0.5):
    """Soft bloom around lamps, windows and the moon."""
    try:
        scene.use_nodes = True
        nt = scene.node_tree
        rl = next(n for n in nt.nodes if n.type == 'R_LAYERS')
        comp = next(n for n in nt.nodes if n.type == 'COMPOSITE')
        g = nt.nodes.new("CompositorNodeGlare")
        try:
            g.glare_type = 'BLOOM'
        except Exception:
            g.glare_type = 'FOG_GLOW'
        for k, v in (("Threshold", threshold), ("Strength", strength), ("Size", size)):
            if k in g.inputs:
                g.inputs[k].default_value = v
        for k, v in (("threshold", threshold), ("size", 8), ("mix", strength - 1.0)):
            try:
                setattr(g, k, v)
            except Exception:
                pass
        nt.links.new(rl.outputs["Image"], g.inputs["Image"])
        nt.links.new(g.outputs["Image"], comp.inputs["Image"])
    except Exception as e:
        print("glare skipped:", e)


def snow_land(hfn, x0, x1, y0, y1, nx=420, ny=420):
    me = bpy.data.meshes.new("land")
    verts, faces = [], []
    for j in range(ny):
        y = y0 + (y1 - y0) * (j / (ny - 1)) ** 1.6          # finer near the camera
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            verts.append((x, y, hfn(x, y)))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    me.from_pydata(verts, [], faces)
    me.update()
    smooth(me)
    ob = new_obj("land", me)
    me.materials.append(snow_material())
    return ob


def stars(n, az0, az1, el0, el1, origin, dist=140.0, seed=3):
    rnd = random.Random(seed)
    m = emission("star_e", (0.85, 0.9, 1.0), 4.0)
    me = bpy.data.meshes.new("stars")
    bm = bmesh.new()
    for i in range(n):
        az, el = deg(rnd.uniform(az0, az1)), deg(rnd.uniform(el0, el1))
        p = Vector(origin) + Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * dist
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd.uniform(0.03, 0.09) * dist / 100 * (2.2 if rnd.random() < 0.06 else 1.0), matrix=Tr(*p))
    bm.to_mesh(me)
    bm.free()
    new_obj("stars", me)
    me.materials.append(m)


def scatter_pines(hfn, n, xr, yr, keep, seed, smin=0.95, smax=1.7, min_gap=1.5):
    rnd = random.Random(seed)
    placed_ = []
    tries = 0
    while len(placed_) < n and tries < 4000:
        tries += 1
        x, y = rnd.uniform(*xr), rnd.uniform(*yr)
        if not keep(x, y) or any((x - a) ** 2 + (y - b) ** 2 < min_gap ** 2 for a, b, _ in placed_):
            continue
        placed_.append((x, y, rnd.uniform(smin, smax)))
    for (x, y, sc) in placed_:
        placed(pine, Tr(x, y, hfn(x, y) - 0.06) @ Rz(rnd.uniform(0, 6)) @ S(sc), tiers=5 if sc > 1.05 else 4)
    return placed_


def snowman():
    """Three snowballs with the hat, scarf, coal and carrot; about 2.6 tall, facing -Y."""
    for (r, z) in ((0.75, 0.62), (0.55, 1.6), (0.4, 2.33)):
        with group(Tr(0, 0, z)):
            snowball(r, 0.04)
    coal = coal_mat()
    hz = 2.33
    for sx in (-1, 1):
        lump("eye", 0.05, (sx * 0.14, -0.36, hz + 0.1), coal, strength=0.02, scale=0.06, sub=3)
    for i in range(5):
        t = -1 + 2 * i / 4
        lump("mouth", 0.03, (t * 0.17, -0.37 + 0.04 * t * t, hz - 0.14 + 0.06 * t * t), coal, strength=0.012, scale=0.05, sub=3)
    for z in (1.45, 1.7):
        lump("button", 0.045, (0, -0.55, z), coal, strength=0.02, scale=0.06, sub=3)
    d = Vector((0.2, -1.0, -0.05)).normalized()
    with group(Tr(0.0, -0.36, hz) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()):
        carrot(0.4, 0.065)
    blk = toy("sm_hat", (0.012, 0.012, 0.016), 0.62, 0.0)
    with group(Tr(0, 0.02, hz + 0.3) @ Ry(deg(8)) @ S(0.75)):
        lathe("brim", [(0.0, 0.0), (0.6, 0.0), (0.66, 0.012), (0.68, 0.04), (0.66, 0.07), (0.4, 0.085), (0.0, 0.085)], blk, segs=48, sharp=70)
        lathe("crown", [(0.39, 0.06), (0.39, 0.3), (0.42, 0.7), (0.4, 0.75), (0.3, 0.77), (0.0, 0.77)], blk, segs=48, sharp=70)
        lathe("band", [(0.398, 0.085), (0.405, 0.09), (0.412, 0.25), (0.405, 0.255)], toy("sm_band", (0.7, 0.03, 0.035), 0.45, 0.2), segs=48, sharp=70)
        balls = [(-0.16 + 0.1 * i, random.uniform(-0.12, 0.1), 0.78, random.uniform(0.1, 0.15), 0.45) for i in range(5)]
        blobs("sm_hatsnow", balls, snow_material(), voxel=0.02, fluff=0.012, fluff_scale=0.12)
    wool = knit("sm_scarf", [(0.6, 0.03, 0.035), (0.9, 0.87, 0.8), (0.03, 0.27, 0.1), (0.9, 0.87, 0.8)], stripe=0.9, rows=9, rib_axis='Z')
    torus("scarf", 0.36, 0.1, wool, Tr(0, 0, 2.02) @ S3(1, 1, 1.2), 40, 12)
    tube("scarf_end", [(0.2, -0.36, 2.05), (0.26, -0.5, 1.9), (0.3, -0.56, 1.6)], 0.1, wool, segs=14, sub=5, flat=(0.4, 1.1), up=(0, -1, 0))
    bark = noisy("sm_bark", (0.07, 0.035, 0.018), (0.26, 0.14, 0.07), scale=14.0, rough=0.8, bump=0.8)
    for sx in (-1, 1):
        tube("arm", [(sx * 0.45, 0, 1.7), (sx * 0.9, -0.05, 1.95), (sx * 1.25, -0.1, 2.25)], lambda t: 0.045 - 0.02 * t, bark, segs=8, sub=5)
        tube("twig", [(sx * 1.05, -0.07, 2.08), (sx * 1.2, -0.1, 2.02), (sx * 1.35, -0.12, 2.05)], 0.018, bark, segs=6, sub=4)


def make_wall_cabin():
    wall_setup()
    random.seed(11)
    sky_world((0.03, 0.06, 0.17), (0.004, 0.008, 0.035), 1.0)

    def h(x, y):
        v = 0.1 * noise.noise(Vector((x * 0.35, y * 0.35, 0.0))) + 0.035 * noise.noise(Vector((x * 1.4, y * 1.4, 3.0)))
        v += 0.05 * max(0.0, y - 7.0) ** 1.25                                   # the land rises behind the cabin
        v += 0.35 * math.exp(-((x - 7.5) ** 2) / 6.0) * math.exp(-((y + 2.5) ** 2) / 3.0)   # a drift on the right
        return v

    snow_land(h, -26, 26, -8, 46)
    cx, cy = 2.6, 2.4
    placed(cabin, Tr(cx, cy, h(cx, cy) - 0.05) @ Rz(deg(-17)) @ S(1.3), glow=3.2, lamp=150.0, bulbs=14.0)
    with group(Tr(5.9, 0.3, h(5.9, 0.3) - 0.04) @ Rz(deg(-28)) @ S(0.62)):
        snowman()

    def keep(x, y):
        if abs(x - cx) < 3.3 and y < cy + 2.2:        # nothing on or in front of the cabin
            return False
        if x < -1.0 and y < 5.0:                      # calm lower-left for desktop icons
            return False
        if abs(x) < 3 and y < 1.0:
            return False
        return True

    scatter_pines(h, 30, (-17, 17), (2.2, 30), keep, 5)
    for (x, y, sc) in ((8.6, 1.2, 1.5), (-4.6, 6.3, 1.45), (0.2, 6.6, 1.55), (6.2, 5.2, 1.4)):
        placed(pine, Tr(x, y, h(x, y) - 0.06) @ S(sc))
    cam_pos = Vector((-1.2, -9.6, 1.55))
    # moon, up and to the left
    az, el, dist = deg(-12), deg(14.5), 150.0
    mdir = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    mm = emission("moon_e", (0.9, 0.93, 1.0), 1.0)
    mnt = mm.node_tree
    mtex = mnt.nodes.new("ShaderNodeTexNoise")
    mtex.inputs["Scale"].default_value = 4.0
    mtex.inputs["Detail"].default_value = 3
    mramp = mnt.nodes.new("ShaderNodeValToRGB")
    mramp.color_ramp.elements[0].position = 0.42
    mramp.color_ramp.elements[0].color = (0.62, 0.68, 0.82, 1)
    mramp.color_ramp.elements[1].position = 0.6
    mramp.color_ramp.elements[1].color = (0.95, 0.96, 1.0, 1)
    mnt.links.new(mtex.outputs["Fac"], mramp.inputs["Fac"])
    mnt.links.new(mramp.outputs["Color"], mnt.nodes["Emission"].inputs["Color"])
    moon = sphere("moon", 4.4, tuple(cam_pos + mdir * dist), mm, segs=48)
    moon.visible_shadow = False
    stars(380, -42, 42, 3, 34, cam_pos)
    flakes(900, (-9, -7.5, 0.1), (10, 9, 5.5), 0.007, 0.016, glow=0.9)
    area("moon_l", (-10, 16, 10), (1.5, 2.0, 0.4), 7.0, 2600, (0.5, 0.68, 1.0))
    area("front", (0, -9, 4.0), (0, 1.0, 0.5), 10.0, 60, (0.55, 0.7, 1.0))
    cam = camera(tuple(cam_pos), (1.0, 2.0, 2.0), 30)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 12.6
    cam.data.dof.aperture_fstop = 2.2
    add_glare(1.2, 0.35, 0.45)


def lamp_post(power=520.0):
    iron = toy("lamp_iron", (0.015, 0.016, 0.02), 0.45, 0.4)
    cyl("post", 0.07, 0.05, 2.5, (0, 0, 1.25), iron, segs=16)
    cyl("foot", 0.14, 0.09, 0.3, (0, 0, 0.15), iron, segs=16, bevel=0.02)
    torus("collar", 0.07, 0.025, iron, Tr(0, 0, 2.2), 20, 8)
    z = 2.5
    quiet = [cyl("tray", 0.2, 0.14, 0.06, (0, 0, z + 0.03), iron, segs=6)]
    glass = principled("lamp_glass", (1.0, 0.7, 0.35), 0.3)
    gb = glass.node_tree.nodes["Principled BSDF"]
    gb.inputs["Emission Color"].default_value = (1.0, 0.55, 0.16, 1)
    gb.inputs["Emission Strength"].default_value = 9.0
    quiet.append(cyl("glass", 0.15, 0.2, 0.42, (0, 0, z + 0.27), glass, segs=6))
    for i in range(6):
        a = math.tau * i / 6
        tube("bar", [(0.15 * math.cos(a), 0.15 * math.sin(a), z + 0.06), (0.2 * math.cos(a), 0.2 * math.sin(a), z + 0.48)], 0.014, iron, segs=6, sub=1)
    quiet.append(torus("collar2", 0.07, 0.025, iron, Tr(0, 0, z - 0.02), 20, 8))
    for o in quiet:
        o.visible_shadow = False            # let the lamp light the snow below it
    cyl("cap", 0.27, 0.03, 0.2, (0, 0, z + 0.58), iron, segs=6)
    ball("finial", 0.04, (0, 0, z + 0.71), iron, segs=12)
    balls = [(0.1 * math.cos(i * 1.3), 0.1 * math.sin(i * 1.3), z + 0.6 + 0.02 * (i % 3), 0.13, 0.5) for i in range(7)] + [(0, 0, z + 0.7, 0.09, 0.7)]
    blobs("lamp_snow", balls, snow_material(), voxel=0.016, fluff=0.015, fluff_scale=0.1)
    point("lamp_light", (0, 0, z + 0.27), power, (1.0, 0.55, 0.2), 0.14)


def make_wall_forest():
    wall_setup()
    random.seed(23)
    sky_world((0.2, 0.2, 0.36), (0.025, 0.055, 0.17), 0.8, top=0.3)

    def px(y):
        return 1.3 * math.sin(y * 0.26 + 0.4) + 0.3 * math.sin(y * 0.8) - 0.4

    def h(x, y):
        d = x - px(y)
        v = 0.14 * noise.noise(Vector((x * 0.3, y * 0.3, 5.0))) + 0.04 * noise.noise(Vector((x * 1.3, y * 1.3, 1.0)))
        v -= 0.42 * math.exp(-(d / 0.55) ** 2)                      # the trodden path
        v += 0.14 * math.exp(-((abs(d) - 1.15) / 0.45) ** 2)          # banks beside it
        v += 0.035 * max(0.0, y - 10.0) ** 1.2
        return v

    snow_land(h, -26, 26, -9, 50, 460, 460)
    scatter_pines(h, 66, (-20, 20), (-1.5, 40), lambda x, y: abs(x - px(y)) > 1.7 + 0.03 * y and not (y < 1.5 and abs(x) < 6), 9, 1.0, 2.1, 1.45)
    for (x, y, sc) in ((-5.2, -0.6, 1.8), (5.3, -0.4, 1.9), (-2.6, 5.0, 1.6), (2.9, 9.0, 1.7)):
        placed(pine, Tr(x, y, h(x, y) - 0.06) @ S(sc))
    ly = 3.4
    lx = px(ly) + 1.15
    with group(Tr(lx, ly, h(lx, ly) - 0.05) @ S(1.2)):
        lamp_post()
    cam_pos = Vector((px(-7.5) + 0.15, -7.6, 1.5))
    stars(160, -40, 40, 12, 34, cam_pos, seed=8)
    flakes(1100, (-8, -6, 0.1), (8, 10, 5.5), 0.007, 0.016, glow=0.5)
    area("sky_l", (-4, 2, 14), (0, 4, 0), 14.0, 500, (0.45, 0.6, 1.0))
    area("back", (8, 26, 9), (0, 6, 0.5), 10.0, 1300, (0.55, 0.6, 0.95))
    cam = camera(tuple(cam_pos), (px(4.0) + 0.3, 4.0, 1.75), 28)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 11.2
    cam.data.dof.aperture_fstop = 2.4
    add_glare(1.3, 0.4, 0.5)


def flames(n=9, width=0.8, height=0.75, power=420.0):
    """Stylised fire: glowing tongues, hottest at the base. Origin = middle of the fire bed."""
    m = bpy.data.materials.new("flame_m")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Max"].default_value = height
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (1.0, 0.85, 0.4, 1)
    ramp.color_ramp.elements[1].color = (0.9, 0.1, 0.01, 1)
    e = ramp.color_ramp.elements.new(0.4)
    e.color = (1.0, 0.42, 0.04, 1)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 7.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 0.55
    fade.inputs["From Max"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(mp.outputs["Result"], fade.inputs["Value"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(fade.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], nt.nodes["Material Output"].inputs["Surface"])
    for i in range(n):
        x = -width / 2 + width * (i + 0.5) / n + random.uniform(-0.03, 0.03)
        y = random.uniform(-0.1, 0.12)
        hh = height * (0.45 + 0.55 * math.sin(math.pi * (i + 0.5) / n)) * random.uniform(0.75, 1.1)
        ph = random.uniform(0, 6)
        pts = [(x + 0.05 * math.sin(ph + j * 1.1) * (j / 5), y, hh * j / 5) for j in range(6)]
        w = random.uniform(0.07, 0.11)
        tube("flame", pts, lambda t, w=w: w * (0.35 + 2.2 * t) * (1 - t) ** 0.9 * 1.6 + 0.004, m, segs=12, sub=5, flat=(1.0, 0.55), up=(1, 0, 0))
    point("fire_a", (0, -0.1, 0.5), power * 0.42, (1.0, 0.42, 0.1), 0.22)
    point("fire_b", (0, -0.8, 0.45), power * 0.42, (1.0, 0.45, 0.12), 0.3)


def wreath(R=0.42):
    g = needle_mat()

    def pf():
        a = random.uniform(0, math.tau)
        rr = R + random.uniform(-0.05, 0.05)
        return Vector((rr * math.cos(a), random.uniform(-0.05, 0.03), rr * math.sin(a))), Vector((-math.sin(a), 0, math.cos(a))) * 0.6

    needles("wreath", pf, 5200, g, 0.08, 0.17, 0.011)
    berry = toy("berry", (0.7, 0.02, 0.03), 0.15, 1.0)
    for i in range(14):
        a = math.tau * i / 14 + 0.2
        if i % 2:
            ball("berry", 0.035, (R * math.cos(a), -0.1, R * math.sin(a)), berry, segs=14)
        else:
            ball("wbulb", 0.03, ((R + 0.02) * math.cos(a), -0.1, (R + 0.02) * math.sin(a)), emission("wb%d" % i, BULBS[i % len(BULBS)], 5.0), segs=12)
    with group(Tr(0, -0.12, -R) @ Rx(deg(82)) @ S(0.75)):
        bow3d(toy("wbow", (0.72, 0.03, 0.035), 0.32, 0.5))


def window(w=1.5, h2=2.0):
    """Window unit standing proud of the wall: a small lit diorama of a snowy night behind the glass."""
    frame = wood_material("winframe", (0.16, 0.08, 0.04), (0.42, 0.24, 0.11), scale=6.0)
    night = bpy.data.materials.new("night")
    night.use_nodes = True
    nt = night.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value = -h2 / 2
    mp.inputs["From Max"].default_value = h2 / 2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.08, 0.16, 0.42, 1)
    ramp.color_ramp.elements[1].color = (0.01, 0.025, 0.1, 1)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], e.inputs["Color"])
    e.inputs["Strength"].default_value = 1.6
    nt.links.new(e.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    box("night", (w, 0.02, h2), (0, 0.5, 0), night)
    box("recess_t", (w + 0.1, 0.6, 0.05), (0, 0.22, h2 / 2 + 0.02), frame)
    for sx in (-1, 1):
        box("recess_s", (0.05, 0.6, h2), (sx * (w / 2 + 0.02), 0.22, 0), frame)
    # outside: drift on the sill, two little pines, falling snow
    balls = [(-w / 2 + w * i / 11, 0.3 + random.uniform(-.05, .05), -h2 / 2 + 0.05 + 0.1 * math.sin(i * 0.9) ** 2, 0.2, 0.6) for i in range(12)]
    blobs("win_drift", balls, snow_material(), voxel=0.02, fluff=0.02, fluff_scale=0.15)
    for (x, sc) in ((-0.38, 0.5), (0.3, 0.36)):
        with group(Tr(x, 0.38, -h2 / 2 + 0.12) @ S(sc)):
            chunky_pine(tiers=3, height=2.2 if sc > 0.4 else 2.0, width=0.75, green=(0.01, 0.1, 0.06))
    fm = emission("win_flake", (0.8, 0.88, 1.0), 2.5)
    me = bpy.data.meshes.new("win_flakes")
    bm = bmesh.new()
    for i in range(70):
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.012, 0.024),
                                   matrix=Tr(random.uniform(-w / 2, w / 2), random.uniform(0.08, 0.45), random.uniform(-h2 / 2, h2 / 2)))
    bm.to_mesh(me)
    bm.free()
    new_obj("win_flakes", me)
    me.materials.append(fm)
    point("win_moon", (0.2, 0.15, h2 / 2 - 0.3), 6.0, (0.5, 0.7, 1.0), 0.2)
    # frame and glazing bars
    t = 0.12
    box("f_top", (w + 2 * t, 0.16, t), (0, -0.04, h2 / 2 + t / 2), frame, bevel=0.02, segs=3)
    box("f_bot", (w + 2 * t + 0.16, 0.3, t), (0, -0.1, -h2 / 2 - t / 2), frame, bevel=0.02, segs=3)
    for sx in (-1, 1):
        box("f_side", (t, 0.16, h2 + 2 * t), (sx * (w / 2 + t / 2), -0.04, 0), frame, bevel=0.02, segs=3)
    box("bar_v", (0.05, 0.06, h2), (0, -0.02, 0), frame, bevel=0.012, segs=2)
    for z in (-h2 / 6, h2 / 6):
        box("bar_h", (w, 0.06, 0.05), (0, -0.02, z), frame, bevel=0.012, segs=2)
    balls = [(-w / 2 + w * i / 9, -0.02, -h2 / 2 + 0.03, random.uniform(0.04, 0.07), 0.6) for i in range(10)]
    blobs("win_sill_snow", balls, snow_material(), voxel=0.012, fluff=0.008, fluff_scale=0.1)


def decorated_tree(scale=0.8):
    with group(S(scale)):
        big_tree(snow=False, pot=True, seed=5)
        tips, mids, H = _cache["tree_tips"], _cache["tree_mids"], _cache["tree_height"]
        rnd = random.Random(7)
        kinds = ["red", "gold", "blue", "green", "silver", "red", "gold"]
        k = 0
        for p in tips:
            if p.y > 0.25 or p.z < 1.15 or rnd.random() < 0.3:          # skip the far side and thin them out
                continue
            with group(Tr(p.x * 0.97, p.y * 0.97, p.z - 0.2) @ S(0.3)):
                bauble(kinds[k % len(kinds)])
            k += 1
        for i, p in enumerate(mids):
            if p.y > 0.4:
                continue
            ball("tbulb", 0.04, (p.x, p.y, p.z + 0.1), emission("tb%d" % i, BULBS[i % len(BULBS)], 9.0), segs=12)
        with group(Tr(0, -0.02, H + 0.14) @ S(0.56)):
            star()
        point("star_l", (0, -0.5, H + 0.1), 12.0, (1.0, 0.75, 0.3), 0.1)
        point("tree_l", (0, -2.2, 2.0), 60.0, (1.0, 0.7, 0.4), 0.6)


def make_wall_fireside():
    wall_setup()
    random.seed(31)
    bg.inputs["Color"].default_value = (0.02, 0.014, 0.012, 1)
    bg.inputs["Strength"].default_value = 1.0
    WY = 1.5                     # back wall
    wallm = plank_material("wallplank", (0.085, 0.036, 0.016), (0.27, 0.135, 0.06))
    ph = 0.52
    wx, ww = -3.85, 1.45                      # window: three plank rows high
    for i in range(11):
        z = 0.26 + i * ph
        if 3 <= i <= 5:
            for (a, b) in ((-9.0, wx - ww / 2), (wx + ww / 2, 9.0)):
                box("wallplank", (b - a, 0.1, ph - 0.012), ((a + b) / 2, WY + random.uniform(-0.006, 0.006), z), wallm, bevel=0.012, segs=2)
        else:
            box("wallplank", (18, 0.1, ph - 0.012), (random.uniform(-0.8, 0.8), WY + random.uniform(-0.006, 0.006), z), wallm, bevel=0.012, segs=2)
    floorm = plank_material("floorplank", (0.06, 0.028, 0.013), (0.2, 0.1, 0.045))
    for i in range(22):
        box("floorplank", (16, 0.5 - 0.01, 0.1), (random.uniform(-1.5, 1.5), WY - 0.25 - i * 0.5, -0.05 + random.uniform(-0.004, 0.004)), floorm, bevel=0.012, segs=2)
    box("skirting", (16, 0.06, 0.22), (0, WY - 0.08, 0.11), wood_material("skirt", (0.07, 0.03, 0.015), (0.2, 0.1, 0.045)), bevel=0.015, segs=2)

    # fireplace on a chimney breast
    fx = -1.15
    with group(Tr(fx, WY - 0.72, 0)):
        fireplace(embers=True)
        stone = stone_mat()
        random.seed(40)
        stone_courses(-1.25, 1.25, 2.12, 5.4, 0.24, stone, row=0.24)
        box("breast", (2.5, 0.5, 3.4), (0, 0.52, 3.8), principled("mortar2", (0.09, 0.085, 0.08), 0.95))
        with group(Tr(0, 0.03, 3.05)):
            wreath(0.44)
        with group(Tr(0, 0.16, FP_OPEN["z0"] + 0.12)):
            flames()

    # window to the left, tree and presents to the right
    with group(Tr(wx, WY, 2.34)):
        window(ww, 3 * ph)
    area("win_spill", (wx, WY - 0.5, 2.4), (-2.6, -3.0, 0.0), 1.4, 90, (0.45, 0.62, 1.0))
    tx, ty = 2.75, -0.35
    with group(Tr(tx, ty, 0)):
        decorated_tree(0.8)
    for (kind, dx, dy, sc, rz, hh) in (("red", -1.05, -0.75, 0.62, 20, 0.78), ("green", -0.35, -1.25, 0.5, -15, 0.6),
                                        ("gold", 0.8, -1.6, 0.56, 35, 0.9), ("blue", 1.6, -0.95, 0.44, -30, 0.7),
                                        ("green", -1.5, -0.1, 0.4, 50, 1.0)):
        with group(Tr(tx + dx, ty + dy, 0) @ Rz(deg(rz)) @ S(sc)):
            present(kind, h=hh)

    # rug in front of the fire
    rug = felt("rug", (0.13, 0.006, 0.008), 0.5, 60)
    rug2 = felt("rug2", (0.25, 0.2, 0.13), 0.5, 60)
    with group(Tr(fx + 0.1, -1.35, 0) @ S3(1.25, 0.72, 1)):
        lathe("rug", [(0.0, 0.0), (1.5, 0.0), (1.52, 0.015), (1.5, 0.03), (0.0, 0.03)], rug2, segs=64)
        lathe("rug_in", [(0.0, 0.03), (1.3, 0.03), (1.3, 0.036), (0.0, 0.036)], rug, segs=64)
        lathe("rug_ring", [(0.0, 0.036), (1.0, 0.036), (1.0, 0.041), (0.0, 0.041)], rug2, segs=64)
        lathe("rug_mid", [(0.0, 0.041), (0.88, 0.041), (0.88, 0.046), (0.0, 0.046)], rug, segs=64)

    # garland along the top of the wall
    swag(-6.0, 6.0, WY - 0.12, 4.35, 0.34, 6, 15000, bows=False, bulb_power=7.0)

    area("room", (-2, -8, 6), (0, 0, 1.5), 9.0, 120, (1.0, 0.72, 0.5))
    camera((0.75, -7.6, 1.55), (0.55, 0.8, 1.8), 30)
    add_glare(1.4, 0.45, 0.5)


MODES.update({"wall_cabin_night": make_wall_cabin, "wall_snowy_forest": make_wall_forest, "wall_fireside": make_wall_fireside})
