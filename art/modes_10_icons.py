# Small-size app icon and the macOS menu-bar template source.


def chunky_pine(tiers=3, height=1.0, width=0.62, green=(0.03, 0.3, 0.1), snow=True, star=False):
    """Toy pine made of a few fat cones, base on z=0."""
    g = toy("cpine", green, 0.55, 0.15)
    trunk = toy("ctrunk", (0.16, 0.07, 0.03), 0.7, 0.0)
    cyl("trunk", width * 0.16, width * 0.14, height * 0.2, (0, 0, height * 0.1), trunk, segs=20)
    balls = []
    z = height * 0.14
    step = (height - z) / (tiers + 0.55)
    for i in range(tiers):
        R = width * (1.0 - 0.24 * i)
        h = step * 1.75
        prof = [(0.0, z - 0.02 * height), (R * 0.75, z - 0.02 * height), (R, z + 0.035 * height), (R * 0.93, z + 0.09 * height), (0.0, z + h)]
        lathe("tier", prof, g, segs=40, sharp=80)
        if snow:
            nb = 12 - 2 * i
            for k in range(nb):
                ang = math.tau * k / nb + i * 0.6
                rr = R * 0.8
                balls.append((rr * math.cos(ang), rr * math.sin(ang), z + 0.1 * h, R * random.uniform(0.2, 0.27), 0.6))
        z += step
    if snow:
        balls.append((0, 0, z + step * 0.72, width * 0.2, 0.9))
        blobs("cpine_snow", balls, snow_material(), voxel=height * 0.016, fluff=height * 0.012, fluff_scale=0.2)


def globe_shell(sky_lo=(0.16, 0.3, 0.62), sky_hi=(0.015, 0.035, 0.13), base_h=0.46, band=0.07, base_r=(0.86, 0.68)):
    """Glass ball, night-sky backdrop and the red and gold base (ball radius 1, centred on the origin)."""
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
    ramp.color_ramp.elements[0].color = (*sky_lo, 1)
    ramp.color_ramp.elements[1].color = (*sky_hi, 1)
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], e.inputs["Color"])
    nt.links.new(e.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    sphere("sky", 0.965, (0, 0, 0), sky, keep=lambda c: c.y > 0.02)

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

    red = principled("red", (0.78, 0.025, 0.035), 0.25)
    red.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.7
    gold = principled("gold2", (0.98, 0.64, 0.2), 0.28, Metallic=1.0)
    top = -0.875
    zc = top - base_h / 2 - 0.0
    cyl("base", base_r[0], base_r[1], base_h, (0, 0, zc), red, segs=96, bevel=0.03)
    cyl("band1", base_r[0] + 0.02, base_r[0] + 0.02, band, (0, 0, zc - base_h / 2 + band * 0.4), gold, segs=96, bevel=band * 0.2)
    cyl("band2", base_r[1] + 0.03, base_r[1] + 0.03, band * 0.9, (0, 0, top), gold, segs=96, bevel=band * 0.2)


def make_icon_small():
    """Simplified globe for 16-48 px: big base, one fat pine on a mound, no flakes."""
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.render.film_transparent = True
    bg.inputs["Color"].default_value = (0.5, 0.58, 0.75, 1)
    bg.inputs["Strength"].default_value = 0.4
    globe_shell(sky_lo=(0.2, 0.42, 0.85), sky_hi=(0.03, 0.09, 0.32), base_h=0.6, band=0.12, base_r=(0.95, 0.74))
    cutter = sphere("cutter", 0.955, (0, 0, 0), principled("c", (1, 1, 1)))
    cutter.hide_render = True
    cutter.hide_viewport = True
    ground = [(0, 0, -0.8, 1.25, 0.42), (-0.4, -0.3, -0.6, 0.45, 0.4), (0.45, -0.3, -0.62, 0.42, 0.4), (0.0, -0.1, -0.5, 0.5, 0.4)]
    blobs("ground", ground, snow_material(), voxel=0.014, fluff=0.012, fluff_scale=0.3, cut=cutter)
    with group(Tr(0, 0.0, -0.5)):
        chunky_pine(tiers=3, height=1.3, width=0.58, green=(0.008, 0.17, 0.045))
    area("key", (-3.5, -5.0, 5.0), (0, 0, 0), 5.0, 380, (0.95, 0.97, 1.0))
    area("fill", (4.5, -4.0, 0.5), (0, 0, -0.3), 5.0, 110, (1.0, 0.9, 0.8))
    area("rim", (2.5, 3.5, 3.0), (0, 0, 0), 3.0, 260, (0.7, 0.85, 1.0))
    cam = camera((0.0, -7.9, 0.3), (0, 0, -0.28), 100)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.72


def make_icon_template():
    """White-on-nothing silhouette of the globe; the build script turns its coverage into a black template image."""
    white = emission("w", (1, 1, 1), 1.0)
    torus("ring", 1.0, 0.085, white, Rx(math.pi / 2), 96, 12)
    lathe("base", [(0.0, -1.62), (0.98, -1.62), (0.98, -1.5), (0.78, -1.16), (0.0, -1.16)], white, segs=64)
    # snow mound inside, clipped by the ring
    lathe("mound", [(0.0, -0.93), (0.36, -0.93), (0.64, -0.72), (0.5, -0.66), (0.0, -0.58)], white, segs=64)
    with group(Tr(0, 0, -0.66)):
        for i, (R, z0, h) in enumerate(((0.44, 0.1, 0.5), (0.35, 0.42, 0.46), (0.25, 0.72, 0.44))):
            lathe("t", [(0.0, z0), (R, z0), (0.0, z0 + h)], white, segs=32)
        cyl("trunk", 0.07, 0.07, 0.16, (0, 0, 0.05), white, segs=12)
    bg.inputs["Strength"].default_value = 0.0
    scene.render.resolution_x = scene.render.resolution_y = 576
    scene.render.film_transparent = True
    scene.cycles.use_denoising = False
    cam = camera((0, -8, -0.27), (0, 0, -0.27), 50)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.9


MODES.update({"icon_small": make_icon_small, "icon_template": make_icon_template})
