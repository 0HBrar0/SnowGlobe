# Renders the SnowGlobe artwork with Blender (headless).
#   blender -b -P render_art.py -- icon   E:/abs/out/icon_1024.png [samples]
#   blender -b -P render_art.py -- header E:/abs/out/header.png
#   blender -b -P render_art.py -- strip  E:/abs/out/snow_strip.png
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index("--") + 1:]
WHAT = argv[0]
OUT = os.path.abspath(argv[1])
SAMPLES = int(argv[2]) if len(argv) > 2 else 160
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type in ('OPTIX', 'CUDA')
    scene.cycles.device = 'GPU'
except Exception as e:
    print("GPU setup failed, using CPU:", e)
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.filepath = OUT

world = bpy.data.worlds.new("w")
world.use_nodes = True
scene.world = world
bg = world.node_tree.nodes["Background"]

CUR = Matrix.Identity(4)   # transform of the group being built
I4 = Matrix.Identity(4)


def Rx(a): return Matrix.Rotation(a, 4, 'X')
def Ry(a): return Matrix.Rotation(a, 4, 'Y')
def Rz(a): return Matrix.Rotation(a, 4, 'Z')
def Tr(x, y, z): return Matrix.Translation((x, y, z))


def new_obj(name, mesh, local=I4):
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob.matrix_world = CUR @ local
    return ob


def principled(name, color, rough=0.5, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


_cache = {}


def snow_material():
    if "snow" in _cache:
        return _cache["snow"]
    m = principled("snow", (0.93, 0.96, 1.0), 0.55)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 1.0
    b.inputs["Subsurface Radius"].default_value = (0.35, 0.55, 0.9)
    b.inputs["Subsurface Scale"].default_value = 0.1
    b.inputs["Sheen Weight"].default_value = 0.4
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 260
    tex.inputs["Detail"].default_value = 4
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    _cache["snow"] = m
    return m


def wood_material(name, dark, light, scale=9.0):
    if name in _cache:
        return _cache[name]
    m = principled(name, light, 0.72)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 6
    tex.inputs["Distortion"].default_value = 1.2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.4
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    _cache[name] = m
    return m


def emission(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    return m


def smooth(me):
    for p in me.polygons:
        p.use_smooth = True


def box(name, size, loc, mat, bevel=0.0, segs=6, rot=I4):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, Tr(*loc) @ rot)
    me.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new("bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = segs
        mod.harden_normals = True
        smooth(me)
    return ob


def cyl(name, r1, r2, depth, loc, mat, rot=I4, segs=40, bevel=0.0, subsurf=0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, Tr(*loc) @ rot)
    me.materials.append(mat)
    smooth(me)
    if bevel:
        mod = ob.modifiers.new("bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 4
        mod.harden_normals = True
    else:
        es = ob.modifiers.new("split", 'EDGE_SPLIT')
        es.split_angle = math.radians(50)
    if subsurf:
        ss = ob.modifiers.new("ss", 'SUBSURF')
        ss.levels = ss.render_levels = subsurf
    return ob


def sphere(name, r, loc, mat, segs=48, keep=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r)
    if keep:
        dead = [f for f in bm.faces if not keep(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me, Tr(*loc))
    me.materials.append(mat)
    smooth(me)
    return ob


def blobs(name, balls, mat, voxel=0.02, fluff=0.03, fluff_scale=0.22, cut=None):
    """balls: (x, y, z, radius, zscale) in group space; unions into one soft snow mass."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for (x, y, z, r, zs) in balls:
        mtx = Tr(x, y, z) @ Matrix.Diagonal((r, r, r * zs, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=mtx)
    bm.to_mesh(me)
    bm.free()
    ob = new_obj(name, me)
    me.materials.append(mat)
    rm = ob.modifiers.new("remesh", 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = voxel
    rm.use_smooth_shade = True
    sm = ob.modifiers.new("smooth", 'SMOOTH')
    sm.factor = 1.0
    sm.iterations = 10
    tex = bpy.data.textures.new(name + "_t", 'CLOUDS')
    tex.noise_scale = fluff_scale
    tex.noise_depth = 3
    dp = ob.modifiers.new("fluff", 'DISPLACE')
    dp.texture = tex
    dp.strength = fluff
    if cut is not None:
        bo = ob.modifiers.new("cut", 'BOOLEAN')
        bo.operation = 'INTERSECT'
        bo.object = cut
        bo.solver = 'EXACT'
    return ob


def area(name, loc, target, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size = size
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def point(name, loc, power, color, radius=0.05):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = power
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.matrix_world = CUR @ Tr(*loc)
    return ob


def camera(loc, target, lens):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    ob = bpy.data.objects.new("cam", cd)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = ob
    return ob


BULBS = [(1.0, 0.55, 0.15), (1.0, 0.12, 0.08), (1.0, 0.75, 0.3), (0.2, 0.9, 0.35), (1.0, 0.5, 0.12)]


def cabin(T, glow=3.0, lamp=30.0, bulbs=10.0):
    """Log cabin about 2.4 wide, 2.3 tall, front facing -Y, sitting on z=0."""
    global CUR
    CUR = T
    W, D, H, RISE = 2.0, 1.5, 1.1, 0.75
    logm = wood_material("log", (0.13, 0.06, 0.03), (0.36, 0.19, 0.09))
    dark = principled("dark", (0.05, 0.03, 0.02), 0.8)
    roofm = wood_material("roof", (0.08, 0.04, 0.03), (0.2, 0.1, 0.06))
    frame = principled("frame", (0.86, 0.8, 0.7), 0.5)
    door = principled("door", (0.45, 0.04, 0.04), 0.4)
    stone = principled("stone", (0.3, 0.29, 0.28), 0.9)
    pane = emission("pane", (1.0, 0.5, 0.12), glow)
    snow = snow_material()
    balls = []

    box("body", (W - 0.06, D - 0.06, H), (0, 0, H / 2), dark)
    n = 7
    r = H / (2 * n)
    for i in range(n):
        z = r + i * 2 * r
        for y in (-D / 2, D / 2):
            cyl("log", r * 1.06, r * 1.06, W + 0.24, (0, y, z), logm, Ry(math.pi / 2), segs=20)
        for x in (-W / 2, W / 2):
            cyl("log", r * 1.06, r * 1.06, D + 0.24, (x, 0, z), logm, Rx(math.pi / 2), segs=20)

    # gable prism under the roof
    me = bpy.data.meshes.new("gable")
    bm = bmesh.new()
    hw = W / 2 - 0.02
    pts = [(-hw, -D / 2, H), (-hw, D / 2, H), (-hw, 0, H + RISE), (hw, -D / 2, H), (hw, D / 2, H), (hw, 0, H + RISE)]
    v = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)):
        bm.faces.new([v[k] for k in f])
    bm.to_mesh(me)
    bm.free()
    new_obj("gable", me)
    me.materials.append(logm)

    # roof slabs + snow
    a = math.atan2(RISE, D / 2)
    over = 0.3
    L = (D / 2 + over) / math.cos(a)
    for side in (-1, 1):
        ey, ez = side * (D / 2 + over), H + RISE - (D / 2 + over) * math.tan(a)
        cy, cz = ey / 2, (ez + H + RISE) / 2
        M = Tr(0, cy, cz + 0.03) @ Rx(-side * a)
        box("roof", (W + 0.5, L, 0.07), (0, 0, 0), roofm, rot=M)
        if side == -1:
            nu, nv = 17, 8
            for iu in range(nu):
                for iv in range(nv):
                    u = -(W + 0.5) / 2 + (W + 0.5) * iu / (nu - 1)
                    vv = -L / 2 + L * iv / (nv - 1)
                    p = M @ Vector((u + random.uniform(-.06, .06), vv + random.uniform(-.06, .06), 0.1 + random.uniform(-.02, .03)))
                    rr = random.uniform(0.16, 0.24) * (1.1 if iv == nv - 1 else 1.0)
                    balls.append((p.x, p.y, p.z, rr, 0.5))
            eave_y, eave_z = ey, ez
    for iu in range(18):  # ridge
        u = -(W + 0.5) / 2 + (W + 0.5) * iu / 17
        balls.append((u, 0.03, H + RISE + 0.1, random.uniform(0.15, 0.21), 0.6))
        balls.append((u, 0.25, H + RISE - 0.12, random.uniform(0.13, 0.18), 0.6))

    # chimney
    box("chimney", (0.3, 0.3, 0.8), (0.62, 0.3, H + RISE - 0.05), stone, bevel=0.02, segs=2)
    balls.append((0.62, 0.3, H + RISE + 0.38, 0.19, 0.5))

    # window and door on the front wall
    fy = -D / 2 - r
    wx, wz, ws = 0.45, 0.6, 0.52
    box("wframe", (ws, 0.06, ws), (wx, fy, wz), frame, bevel=0.015, segs=3)
    g = 0.035
    p = (ws - 0.07 - g) / 2
    for ix in (-1, 1):
        for iz in (-1, 1):
            box("pane", (p, 0.02, p), (wx + ix * (p + g) / 2, fy - 0.03, wz + iz * (p + g) / 2), pane)
    box("sill", (ws + 0.1, 0.12, 0.04), (wx, fy - 0.04, wz - ws / 2 - 0.01), frame)
    for i in range(7):
        balls.append((wx - ws / 2 + ws * i / 6, fy - 0.06, wz - ws / 2 + 0.03, random.uniform(0.045, 0.065), 0.7))
    box("door", (0.42, 0.05, 0.82), (-0.48, fy, 0.41), door, bevel=0.01, segs=2)
    box("knob", (0.04, 0.04, 0.04), (-0.34, fy - 0.04, 0.42), principled("gold", (0.9, 0.6, 0.2), 0.3, Metallic=1.0), bevel=0.015)
    if lamp:
        point("lamp", (wx, fy - 0.45, wz - 0.05), lamp, (1.0, 0.55, 0.2), 0.12)
        point("lamp2", (-0.48, fy - 0.3, 1.0), lamp * 0.25, (1.0, 0.6, 0.3), 0.05)

    # fairy lights along the eave
    nb = 11
    for i in range(nb):
        x = -(W + 0.4) / 2 + (W + 0.4) * i / (nb - 1)
        dz = -0.07 - 0.05 * math.sin(math.pi * ((i * 1.0) % 2))
        me_b = bpy.data.meshes.new("bulb")
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=2, radius=0.04)
        b.to_mesh(me_b)
        b.free()
        new_obj("bulb", me_b, Tr(x, eave_y - 0.03, eave_z + dz))
        me_b.materials.append(emission("eb%d" % i, BULBS[i % len(BULBS)], bulbs))

    blobs("cabin_snow", balls, snow, voxel=0.018, fluff=0.03, fluff_scale=0.2)
    CUR = I4


def pine(T, tiers=5):
    """Snowy pine about 2.8 tall on z=0."""
    global CUR
    CUR = T
    green = principled("pine", (0.02, 0.11, 0.05), 0.75)
    trunk = principled("trunk", (0.1, 0.05, 0.03), 0.8)
    tex = bpy.data.textures.new("pine_t", 'CLOUDS')
    tex.noise_scale = 0.12
    cyl("trunk", 0.08, 0.06, 0.5, (0, 0, 0.25), trunk, segs=12)
    balls = []
    for i in range(tiers):
        z0 = 0.35 + i * 0.42
        R = 0.8 - i * 0.14
        depth = 0.78
        ob = cyl("tier", R, 0.0, depth, (0, 0, z0 + depth / 2), green, segs=28, subsurf=0)
        for m in list(ob.modifiers):
            ob.modifiers.remove(m)
        sd = ob.modifiers.new("sd", 'SUBSURF')
        sd.subdivision_type = 'SIMPLE'
        sd.levels = sd.render_levels = 3
        dp = ob.modifiers.new("dp", 'DISPLACE')
        dp.texture = tex
        dp.strength = 0.14
        for k in range(9 - i):
            ang = random.uniform(0, math.tau)
            t = random.uniform(0.3, 0.9)
            rad = R * t * 0.92
            balls.append((rad * math.cos(ang), rad * math.sin(ang), z0 + depth * (1 - t) + 0.04,
                          0.08 + 0.1 * t * R / 0.8, 0.5))
    balls.append((0, 0, 0.35 + (tiers - 1) * 0.42 + 0.74, 0.07, 0.8))
    blobs("pine_snow", balls, snow_material(), voxel=0.02, fluff=0.025, fluff_scale=0.15)
    CUR = I4


def flakes(n, box_min, box_max, rmin, rmax, glow=0.6):
    m = principled("flake", (1, 1, 1), 0.6)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (0.85, 0.9, 1, 1)
    b.inputs["Emission Strength"].default_value = glow
    me = bpy.data.meshes.new("flakes")
    bm = bmesh.new()
    for i in range(n):
        p = [random.uniform(box_min[k], box_max[k]) for k in range(3)]
        yield_ok = True
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(rmin, rmax), matrix=Tr(*p))
    bm.to_mesh(me)
    bm.free()
    new_obj("flakes", me)
    me.materials.append(m)


def make_icon():
    """A snow globe: cabin and pines under glass, on a red and gold base."""
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.render.film_transparent = True
    bg.inputs["Color"].default_value = (0.5, 0.58, 0.75, 1)
    bg.inputs["Strength"].default_value = 0.35

    # night sky behind the scene (back half of the globe)
    sky = bpy.data.materials.new("sky")
    sky.use_nodes = True
    nt = sky.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value = -0.9
    mp.inputs["From Max"].default_value = 0.95
    ramp.color_ramp.elements[0].color = (0.16, 0.3, 0.62, 1)
    ramp.color_ramp.elements[1].color = (0.015, 0.035, 0.13, 1)
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], e.inputs["Color"])
    e.inputs["Strength"].default_value = 1.0
    nt.links.new(e.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    sphere("sky", 0.965, (0, 0, 0), sky, keep=lambda c: c.y > 0.02)

    # glass that does not block light
    glass = bpy.data.materials.new("glass")
    glass.use_nodes = True
    nt = glass.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.06
    b.inputs["Roughness"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(b.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], nt.nodes["Material Output"].inputs["Surface"])
    sphere("glass", 1.0, (0, 0, 0), glass, segs=96)

    # base
    red = principled("red", (0.72, 0.03, 0.04), 0.25)
    red.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.7
    gold = principled("gold2", (0.95, 0.62, 0.2), 0.28, Metallic=1.0)
    cyl("base", 0.86, 0.68, 0.46, (0, 0, -1.1), red, segs=96, bevel=0.03)
    cyl("band1", 0.875, 0.875, 0.07, (0, 0, -1.3), gold, segs=96, bevel=0.015)
    cyl("band2", 0.7, 0.7, 0.06, (0, 0, -0.875), gold, segs=96, bevel=0.015)

    # snowy ground cut to fit inside the glass
    cutter = sphere("cutter", 0.955, (0, 0, 0), principled("c", (1, 1, 1)))
    cutter.hide_render = True
    cutter.hide_viewport = True
    ground = [(0, 0, -0.78, 1.25, 0.34), (-0.45, -0.35, -0.62, 0.4, 0.4), (0.5, -0.3, -0.64, 0.38, 0.38),
              (0.1, -0.6, -0.68, 0.4, 0.35), (-0.1, 0.3, -0.56, 0.5, 0.35)]
    blobs("ground", ground, snow_material(), voxel=0.014, fluff=0.02, fluff_scale=0.25, cut=cutter)

    s = 0.34
    cabin(Tr(-0.16, 0.12, -0.5) @ Rz(math.radians(24)) @ Matrix.Scale(s, 4), glow=3.0, lamp=0.6, bulbs=6.0)
    pine(Tr(0.52, 0.22, -0.52) @ Matrix.Scale(0.3, 4))
    pine(Tr(-0.66, 0.3, -0.5) @ Matrix.Scale(0.2, 4), tiers=4)
    flakes(90, (-0.75, -0.55, -0.25), (0.75, 0.45, 0.75), 0.008, 0.017, glow=1.2)

    area("key", (-3.5, -5.0, 5.0), (0, 0, 0), 5.0, 330, (0.9, 0.95, 1.0))
    area("fill", (4.5, -4.0, 0.5), (0, 0, -0.3), 5.0, 90, (1.0, 0.9, 0.8))
    area("rim", (2.5, 3.5, 3.0), (0, 0, 0), 3.0, 260, (0.7, 0.85, 1.0))
    camera((0.0, -7.9, 0.45), (0, 0, -0.17), 100)


def make_header():
    """Warm cabin at night, snow drift in front for the countdown."""
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 480
    scene.render.film_transparent = False
    bg.inputs["Color"].default_value = (0.012, 0.02, 0.05, 1)
    bg.inputs["Strength"].default_value = 1.0

    me = bpy.data.meshes.new("land")
    bm = bmesh.new()
    nx, ny = 360, 240
    X0, X1, Y0, Y1 = -7, 7, -5.5, 9
    verts = []
    for j in range(ny):
        for i in range(nx):
            x = X0 + (X1 - X0) * i / (nx - 1)
            y = Y0 + (Y1 - Y0) * j / (ny - 1)
            h = 0.09 * noise.noise(Vector((x * 0.5, y * 0.5, 0.0)))
            h += 0.03 * noise.noise(Vector((x * 2.0, y * 2.0, 3.0)))
            h += 0.75 * math.exp(-((x + 2.6) ** 2) / 3.0) * math.exp(-((y + 3.6) ** 2) / 1.5)
            h += 0.28 * math.exp(-((x - 2.6) ** 2) / 2.0) * math.exp(-((y + 2.9) ** 2) / 0.8)
            h += 0.5 * max(0.0, (y - 4.5)) * 0.25
            verts.append(bm.verts.new((x, y, h)))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            f = bm.faces.new((verts[a], verts[a + 1], verts[a + nx + 1], verts[a + nx]))
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    new_obj("land", me)
    me.materials.append(snow_material())

    cabin(Tr(1.25, 1.4, -0.06) @ Rz(math.radians(-18)) @ Matrix.Scale(0.95, 4), glow=6.0, lamp=110.0, bulbs=16.0)
    pine(Tr(-2.6, 2.6, 0.0) @ Matrix.Scale(1.0, 4))
    pine(Tr(-1.3, 4.2, 0.1) @ Matrix.Scale(1.25, 4))
    pine(Tr(-4.0, 3.6, 0.05) @ Matrix.Scale(1.15, 4))
    pine(Tr(3.6, 3.4, 0.05) @ Matrix.Scale(1.2, 4))
    pine(Tr(4.9, 2.2, 0.0) @ Matrix.Scale(0.9, 4), tiers=4)
    pine(Tr(0.3, 5.5, 0.3) @ Matrix.Scale(1.4, 4))
    flakes(420, (-4.5, -3.5, 0.1), (4.5, 4.0, 3.4), 0.006, 0.014, glow=0.8)

    area("moon", (-6, -3.0, 7), (0, 1.0, 0.3), 5.0, 330, (0.5, 0.68, 1.0))
    area("front", (0, -7, 3.0), (0, 0.5, 0.5), 8.0, 22, (0.6, 0.75, 1.0))
    cam = camera((-0.7, -7.2, 1.15), (0.2, 1.5, 1.3), 36)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 8.6
    cam.data.dof.aperture_fstop = 1.6


def make_strip():
    """A long cap of snow, used on top of the panel and buttons."""
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 240
    scene.render.film_transparent = True
    bg.inputs["Color"].default_value = (0.6, 0.7, 0.9, 1)
    bg.inputs["Strength"].default_value = 0.5
    balls = []
    n = 46
    for i in range(n):
        x = -3.05 + 6.1 * i / (n - 1)
        r = random.uniform(0.2, 0.3)
        balls.append((x, 0, 0.02 + random.uniform(-0.03, 0.05), r, 0.6))
        if random.random() < 0.35:
            balls.append((x + 0.05, 0.0, 0.16, random.uniform(0.14, 0.22), 0.6))
        if random.random() < 0.22:   # little drips hanging off the edge
            balls.append((x, -0.05, -0.16, random.uniform(0.06, 0.1), 1.3))
    blobs("strip", balls, snow_material(), voxel=0.014, fluff=0.03, fluff_scale=0.2)
    area("top", (-1.5, -3.0, 4.0), (0, 0, 0), 6.0, 150, (0.95, 0.97, 1.0))
    area("under", (0, -4.0, -1.5), (0, 0, 0), 6.0, 60, (0.6, 0.75, 1.0))
    cam = camera((0, -8, 0.06), (0, 0, 0.06), 50)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 6.3



# ---------------------------------------------------------------- UI pieces
def ortho_cam(width, res_x, res_y, zc=0.0, xc=0.0):
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = True
    cam = camera((xc, -8, zc), (xc, 0, zc), 50)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    return cam


def ui_lights(k=1.0):
    bg.inputs["Color"].default_value = (0.75, 0.78, 0.85, 1)
    bg.inputs["Strength"].default_value = 0.35 * k
    area("key", (-3.0, -5.0, 4.0), (0, 0, 0), 6.0, 380 * k, (1.0, 0.96, 0.9))
    area("fill", (4.0, -5.0, -1.0), (0, 0, 0), 6.0, 90 * k, (0.85, 0.9, 1.0))


def paper_material(name, color, dot):
    m = principled(name, color, 0.42)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = 0.25
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 9.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (*dot, 1)
    ramp.color_ramp.elements[1].position = 0.11
    ramp.color_ramp.elements[1].color = (*color, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def plank_material(name, dark, light, sx=0.5):
    m = principled(name, light, 0.62)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (sx, 5.0, 14.0)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = 'ADD'
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 3.0
    tex.inputs["Detail"].default_value = 8
    tex.inputs["Distortion"].default_value = 2.2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], add.inputs[0])
    nt.links.new(oi.outputs["Location"], add.inputs[1])
    nt.links.new(add.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = 'MULTIPLY'
    mul.inputs["Fac"].default_value = 1.0
    val = nt.nodes.new("ShaderNodeMapRange")
    val.inputs["To Min"].default_value = 0.7
    val.inputs["To Max"].default_value = 1.12
    comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(oi.outputs["Random"], val.inputs["Value"])
    for k in ("Red", "Green", "Blue"):
        nt.links.new(val.outputs["Result"], comb.inputs[k])
    nt.links.new(ramp.outputs["Color"], mul.inputs["Color1"])
    nt.links.new(comb.outputs["Color"], mul.inputs["Color2"])
    nt.links.new(mul.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_wood():
    W = 4.0
    rx, ry = 744, 1320
    Hh = W * ry / rx
    ortho_cam(W, rx, ry)
    scene.render.film_transparent = False
    bg.inputs["Color"].default_value = (0.2, 0.12, 0.08, 1)
    bg.inputs["Strength"].default_value = 0.5
    m = plank_material("plank", (0.085, 0.036, 0.016), (0.25, 0.125, 0.055))
    box("back", (W + 1, 0.05, Hh + 1), (0, 0.1, 0), principled("bk", (0.01, 0.005, 0.003), 0.9))
    ph = 0.52
    n = int(Hh / ph) + 2
    for i in range(n):
        z = -Hh / 2 - 0.3 + i * ph
        box("plank", (W + 3, 0.1, ph - 0.012), (random.uniform(-1.2, 1.2), random.uniform(-0.006, 0.006), z), m, bevel=0.012, segs=2)
    area("key", (-2.5, -3.5, 3.5), (0, 0, 0.5), 5.0, 240, (1.0, 0.82, 0.6))
    area("fire", (2.5, -2.5, -3.5), (0.5, 0, -2.0), 3.0, 120, (1.0, 0.55, 0.25))


def bow(x, y, z, mat, s=1.0):
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.2 * s, minor_radius=0.055 * s, major_segments=40, minor_segments=14)
        o = bpy.context.object
        o.matrix_world = Tr(x + sgn * 0.21 * s, y, z + 0.03 * s) @ Ry(sgn * math.radians(-18)) @ Rx(math.pi / 2) @ Matrix.Diagonal((1.0, 0.62, 1.3, 1))
        o.data.materials.append(mat)
        smooth(o.data)
        box("tail", (0.09 * s, 0.03, 0.3 * s), (x + sgn * 0.1 * s, y, z - 0.2 * s), mat, bevel=0.01, segs=2, rot=Ry(sgn * math.radians(-24)))
    sphere("knot", 0.085 * s, (x, y - 0.03, z), mat, segs=24)


def make_gift(color, dot, ribbon, Wd, with_bow=True, res_x=900):
    Ht = 1.0
    pad = 1.06
    ortho_cam(Wd * pad, res_x, int(res_x * (Ht * 1.12) / (Wd * pad)))
    ui_lights()
    paper = paper_material("paper", color, dot)
    rib = principled("ribbon", ribbon, 0.3, Metallic=0.55)
    box("gift", (Wd, 0.5, Ht), (0, 0, 0), paper, bevel=0.16, segs=10)
    bx = Wd / 2 - 0.62
    box("band", (0.46, 0.53, Ht + 0.025), (bx, 0, 0), rib, bevel=0.16, segs=10)
    if with_bow:
        bow(bx, -0.33, 0.0, rib, 0.9)


def make_tag(kind):
    Wd, Ht = 3.2, 1.0
    ortho_cam(Wd * 1.05, 480, int(480 * Ht * 1.1 / (Wd * 1.05)))
    ui_lights()
    if kind == "red":
        m = plank_material("tagr", (0.42, 0.02, 0.02), (0.62, 0.05, 0.045), sx=0.4)
    elif kind == "snow":
        m = plank_material("tags", (0.78, 0.76, 0.72), (0.97, 0.95, 0.9), sx=0.4)
    else:
        m = plank_material("tagw", (0.3, 0.16, 0.07), (0.55, 0.33, 0.16), sx=0.4)
    box("tag", (Wd, 0.2, Ht), (0, 0, 0), m, bevel=0.14, segs=8)


def make_candy():
    L = 6.0
    ortho_cam(L * 1.03, 1240, 72)
    ui_lights(1.1)
    m = principled("candy", (1, 1, 1), 0.18)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs["Scale"].default_value = 2.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (0.95, 0.94, 0.9, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (0.72, 0.02, 0.03, 1)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    r = 0.13
    cyl("cane", r, r, L - 2 * r, (0, 0, 0), m, Ry(math.pi / 2), segs=40)
    sphere("e1", r, (-(L / 2 - r), 0, 0), m, segs=32)
    sphere("e2", (r), ((L / 2 - r), 0, 0), m, segs=32)


def make_bauble(color):
    ortho_cam(1.1, 220, 250, zc=0.06)
    ui_lights()
    m = principled("bauble", color, 0.12, Metallic=0.35)
    m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    gold = principled("cap", (0.95, 0.65, 0.22), 0.25, Metallic=1.0)
    sphere("ball", 0.44, (0, 0, 0), m, segs=64)
    cyl("cap", 0.11, 0.1, 0.12, (0, 0, 0.46), gold, segs=32, bevel=0.01)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.014)
    o = bpy.context.object
    o.matrix_world = Tr(0, 0, 0.56) @ Rx(math.pi / 2)
    o.data.materials.append(gold)
    smooth(o.data)


def make_bulb(on):
    ortho_cam(0.9, 180, 230, zc=0.05)
    ui_lights(0.8)
    if on:
        m = principled("bulb", (1.0, 0.42, 0.06), 0.12)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.12, 1)
        b.inputs["Emission Strength"].default_value = 0.55
    else:
        m = principled("bulb", (0.34, 0.25, 0.2), 0.12)
        m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    me = bpy.data.meshes.new("bulb")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=0.3)
    for v in bm.verts:
        t = (v.co.z + 0.3) / 0.6          # 0 bottom .. 1 top
        v.co.z = v.co.z * 1.25 - 0.08
        k = 1.0 - 0.38 * max(0.0, 0.5 - t) * 2   # narrower toward the tip
        v.co.x *= k
        v.co.y *= k
    bm.to_mesh(me)
    bm.free()
    new_obj("bulb", me)
    me.materials.append(m)
    smooth(me)
    green = principled("socket", (0.03, 0.2, 0.08), 0.4)
    cyl("socket", 0.15, 0.13, 0.22, (0, 0, 0.36), green, segs=32, bevel=0.015)


def make_garland():
    ortho_cam(6.4, 1560, 320, zc=0.02)
    ui_lights(1.0)

    def zc(x):
        f = (((x + 3.2) / 6.4) * 3) % 1.0
        return 0.2 - 0.3 * (1 - (2 * f - 1) ** 2)

    g = principled("needle", (0.03, 0.2, 0.07), 0.6)
    nt = g.node_tree
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 14
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.01, 0.07, 0.03, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.08, 0.3, 0.1, 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    me = bpy.data.meshes.new("needles")
    bm = bmesh.new()
    for i in range(9000):
        x = random.uniform(-3.25, 3.25)
        base = Vector((x, random.uniform(-0.06, 0.06), zc(x) + random.uniform(-0.05, 0.05)))
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 0.4), random.uniform(-1, 1)))
        if d.length < 0.2:
            continue
        d.normalize()
        Ln = random.uniform(0.12, 0.22)
        M = Tr(*(base + d * Ln / 2)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=4, radius1=0.011, radius2=0.0, depth=Ln, matrix=M)
    bm.to_mesh(me)
    bm.free()
    new_obj("needles", me)
    me.materials.append(g)

    k = 0
    x = -3.0
    while x < 3.05:
        me_b = bpy.data.meshes.new("gb")
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=2, radius=0.058)
        b.to_mesh(me_b)
        b.free()
        new_obj("gb", me_b, Tr(x, -0.16, zc(x) - 0.06 + random.uniform(-.03, .03)))
        me_b.materials.append(emission("gbm%d" % k, BULBS[k % len(BULBS)], 5.0))
        k += 1
        x += 0.5
    berry = principled("berry", (0.7, 0.02, 0.03), 0.15)
    berry.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    for cx in (-2.7, -1.6, -0.55, 0.55, 1.65, 2.75):
        for j in range(3):
            sphere("berry", 0.05, (cx + random.uniform(-.07, .07), -0.17, zc(cx) + 0.03 + random.uniform(-.06, .06)), berry, segs=20)
    balls = []
    for i in range(70):
        x = random.uniform(-3.2, 3.2)
        balls.append((x, -0.02, zc(x) + 0.1 + random.uniform(-0.02, 0.03), random.uniform(0.04, 0.085), 0.6))
    blobs("gsnow", balls, snow_material(), voxel=0.012, fluff=0.012, fluff_scale=0.1)


MODES = {
    "icon": make_icon, "header": make_header, "strip": make_strip,
    "wood": make_wood, "candy": make_candy, "garland": make_garland,
    "gift_wide": lambda: make_gift((0.6, 0.03, 0.035), (0.8, 0.2, 0.18), (0.95, 0.68, 0.25), 7.6, True, 1100),
    "gift_green": lambda: make_gift((0.03, 0.26, 0.11), (0.1, 0.42, 0.2), (0.75, 0.05, 0.05), 3.8, False, 560),
    "gift_red": lambda: make_gift((0.55, 0.03, 0.035), (0.78, 0.2, 0.18), (0.93, 0.9, 0.82), 3.8, False, 560),
    "tag_wood": lambda: make_tag("wood"), "tag_red": lambda: make_tag("red"), "tag_snow": lambda: make_tag("snow"),
    "bauble_red": lambda: make_bauble((0.7, 0.02, 0.03)), "bauble_gold": lambda: make_bauble((0.9, 0.55, 0.12)),
    "bulb_on": lambda: make_bulb(True), "bulb_off": lambda: make_bulb(False),
}
# More modes (sprites, icons, folders, wallpapers) live in art/modes_*.py. Each file is
# run in this namespace, so it can use the helpers above and add entries to MODES.
import glob
POST = []   # callables run after the scene is built, just before rendering
for _f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modes_*.py"))):
    with open(_f, encoding="utf-8") as _fh:
        exec(compile(_fh.read(), _f, "exec"), globals())

if WHAT == "list":
    print("MODES", " ".join(sorted(MODES)))
    sys.exit(0)
MODES[WHAT]()
for _p in POST:
    _p()

bpy.ops.render.render(write_still=True)
print("WROTE", OUT)
