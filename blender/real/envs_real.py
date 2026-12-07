"""V4 "Night Shift" — the six industry vignettes, rebuilt on the detailed pipeline
(Poly Haven scans, robot6 posable arm, procedural paint/metal/cloth).

Usage:
  Blender -b --factory-startup -P blender/real/envs_real.py -- <key|all> [width] [samples] [out_dir]
keys: manufacturing electronics logistics retail hospitality agriculture
Camera override for look-dev: CAM='{"loc":[x,y,z],"tgt":[x,y,z],"lens":35,"fstop":4}'
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_src = open(os.path.join(HERE, "v4_scenes.py")).read().split("# ================================================================== build")[0]
exec(compile(_src, os.path.join(HERE, "v4_scenes.py"), "exec"))   # setup, world, desat, gearbox, cam_look, ...

import bmesh
SC = lambda: bpy.context.scene.collection
EARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
KEYS = ["manufacturing", "electronics", "logistics", "retail", "hospitality", "agriculture"]
CAM = json.loads(os.environ.get("CAM", "{}"))


# ------------------------------------------------------------------ small utilities
_PROTO = {}


def inst(name, loc, rot_z=0.0, scale=1.0, rot=None):
    """Poly Haven prop, imported once and then linked-duplicated (shared mesh data)."""
    if name not in _PROTO:
        r, objs = L.prop(name, loc, rot_z, scale, rot)
        _PROTO[name] = (r, objs)
        return r, objs
    r0, objs0 = _PROTO[name]
    r = r0.copy(); SC().objects.link(r)
    mp = {r0: r}; new = []
    for o in objs0:
        c = o.copy(); SC().objects.link(c); mp[o] = c; new.append(c)
    for o, c in zip(objs0, new):
        if o.parent in mp:
            c.parent = mp[o.parent]
    r.location = loc; r.rotation_euler = rot if rot else (0, 0, rot_z); r.scale = (scale,) * 3
    return r, new


def dup(o, loc=None, rot=None, scale=None):
    c = o.copy(); SC().objects.link(c)
    if loc is not None: c.location = loc
    if rot is not None: c.rotation_euler = rot
    if scale is not None: c.scale = scale
    return c


def root_empty(name):
    e = bpy.data.objects.new(name, None); SC().objects.link(e); return e


def under(root, objs):
    """Parent objects built at the origin to a root (identity parent inverse)."""
    for o in objs:
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
    return objs


def rb(name, size, loc, mat, bevel=0.004, segs=3, rot=(0, 0, 0)):
    """Rounded box with its own transform (not baked) — easy to parent and duplicate."""
    o = L.rounded_box(name, size, bevel, mat, segments=segs)
    o.location = loc; o.rotation_euler = rot
    return o


def cyl(name, r, depth, loc, mat, rot=(0, 0, 0), verts=32):
    o = L.cylinder(name, r, depth, mat, verts=verts); o.location = loc; o.rotation_euler = rot
    return o


def cloth(name, base, sheen=0.3, rough=0.85, fold=0.35, weave=600):
    m = MT.plastic(name, base, rough=rough, spec=0.25, bump=0.0)
    nt = m.node_tree; N = nt.nodes.new; Lk = nt.links.new; p = nt.nodes["Principled BSDF"]
    MT._set(p, "Sheen Weight", sheen); MT._set(p, "Sheen Roughness", 0.4)
    tc = N("ShaderNodeTexCoord")
    w1 = N("ShaderNodeTexWave"); w1.wave_type = "BANDS"; w1.bands_direction = "X"; w1.inputs["Scale"].default_value = weave
    w2 = N("ShaderNodeTexWave"); w2.wave_type = "BANDS"; w2.bands_direction = "Y"; w2.inputs["Scale"].default_value = weave
    fz = N("ShaderNodeTexNoise"); fz.inputs["Scale"].default_value = 7; fz.inputs["Detail"].default_value = 4; fz.inputs["Distortion"].default_value = 1.2
    for t in (w1, w2, fz):
        Lk(tc.outputs["Object"], t.inputs["Vector"])
    mx = N("ShaderNodeMath"); mx.operation = "MULTIPLY"; Lk(w1.outputs["Fac"], mx.inputs[0]); Lk(w2.outputs["Fac"], mx.inputs[1])
    b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.25; b.inputs["Distance"].default_value = 0.0004; Lk(mx.outputs[0], b.inputs["Height"])
    bf = N("ShaderNodeBump"); bf.inputs["Strength"].default_value = fold; bf.inputs["Distance"].default_value = 0.01; Lk(fz.outputs["Fac"], bf.inputs["Height"])
    Lk(bf.outputs["Normal"], b.inputs["Normal"]); Lk(b.outputs["Normal"], p.inputs["Normal"])
    return m


def soft(o, noise=0.006, size=0.08, subd=2):
    """Pillowy cloth objects: subdivide + low-frequency displacement."""
    s = o.modifiers.new("Sub", "SUBSURF"); s.levels = subd; s.render_levels = subd
    t = bpy.data.textures.new(o.name + "_n", "CLOUDS"); t.noise_scale = size; t.noise_depth = 2
    d = o.modifiers.new("Wr", "DISPLACE"); d.texture = t; d.strength = noise; d.mid_level = 0.5; d.texture_coords = "GLOBAL"
    return o


def stage(floor_tint="#6f6a64", wall_tint="#3b3834", wall_y=4.6, floor_scale=2.2, floor="concrete_floor_worn_001", rough=0.95):
    L.plane((40, 40), (0, 0, 0), L.tex_material("Floor", floor, scale=floor_scale, rough_mult=rough, tint=floor_tint), name="Floor")
    L.plane((40, 9), (0, wall_y, 4.5), L.tex_material("Wall", "painted_plaster_wall", scale=1.6, tint=wall_tint), rot=(R90, 0, 0), name="Wall")


def lamp(x, y, z=2.6, energy=40, color=(1.0, 0.8, 0.58), pool=0.0, pool_target=None, pool_angle=70):
    """Poly Haven hanging lamp with a warm bulb and an optional pool spot."""
    inst("hanging_industrial_lamp", (x, y, z + 1.34))
    p = bpy.data.lights.new("Bulb", "POINT"); p.energy = energy; p.color = color; p.shadow_soft_size = 0.05
    o = bpy.data.objects.new("Bulb", p); SC().objects.link(o); o.location = (x, y, z + 0.04)
    if pool:
        L.spot("Pool", (x, y, z - 0.02), pool, pool_angle, pool_target or (x, y, 0), "#FFE6CC", blend=0.9, radius=0.12)


def shoot(loc, tgt, lens, fstop=4.0, focus=None, up=(0, 0, 1)):
    loc = CAM.get("loc", loc); tgt = CAM.get("tgt", tgt); lens = CAM.get("lens", lens); fstop = CAM.get("fstop", fstop)
    focus = CAM.get("focus", focus) or tgt
    return cam_look(Vector(loc), Vector(tgt), Vector(up), lens, focus=Vector(focus), fstop=fstop)


def best_yaw(arm, tgt, axis, grip):
    """Tool yaw that lines the gripper's closing direction (J6 local Y) up with a world axis."""
    arm.reach(tgt, tool_yaw=0.0, grip=grip)
    fy = arm.j6.matrix_world.to_3x3() @ Vector((0, 1, 0))
    phi = math.atan2(fy.y, fy.x)
    ax = Vector(axis).normalized(); best = None
    for k in range(-8, 9):
        yaw = k * math.pi / 8
        arm.reach(tgt, tool_yaw=yaw, grip=grip)
        f2 = arm.j6.matrix_world.to_3x3() @ Vector((0, 1, 0))
        sc = abs(f2.dot(ax))
        if best is None or sc > best[0] + 1e-4:
            best = (sc, yaw)
    arm.reach(tgt, tool_yaw=best[1], grip=grip)
    return best[1]


def hold(objs, arm):
    L.parent_keep(objs, arm.j6)


# ------------------------------------------------------------------ robot accessories
def pedestal(M, x, y, h=0.34, size=0.5, name="Pedestal"):
    frame = MT.paint(name + "Paint", "#2c2e31", rough=0.5, wear=0.5, grime=0.55)
    steel = MT.metal(name + "Steel", "#8e8d89", rough=0.35)
    L.box((size, size, h - 0.03), (x, y, 0.015 + (h - 0.03) / 2), frame, bevel=0.01, name=name)
    L.box((size + 0.12, size + 0.12, 0.015), (x, y, 0.0075), steel, bevel=0.002, name=name + "Foot")
    L.box((size + 0.06, size + 0.06, 0.02), (x, y, h - 0.01), steel, bevel=0.002, name=name + "Top")
    for sx in (-1, 1):
        for sy in (-1, 1):
            R6.hexbolt(name + "Anchor", 0.026, SC(), None, M["black"], loc=(x + sx * (size / 2 + 0.02), y + sy * (size / 2 + 0.02), 0.015), mat_w=steel)
    return Vector((x, y, h))


def amr(M, name, x, y, yaw, Lg=0.9, Wd=0.62, Ht=0.36):
    """Autonomous mobile base: painted chassis, rubber bumper, lidar, depth cameras, orange status strips."""
    root = root_empty(name)
    body_m = MT.paint(name + "Body", "#25272a", rough=0.42, coat=0.2, wear=0.3, grime=0.45, metal_under="#7d7c78")
    parts = []
    parts.append(rb(name + "_body", (Lg, Wd, Ht - 0.1), (0, 0, 0.1 + (Ht - 0.1) / 2), body_m, bevel=0.05, segs=6))
    parts.append(rb(name + "_bumper", (Lg + 0.024, Wd + 0.024, 0.075), (0, 0, 0.085), M["rubber"], bevel=0.03, segs=5))
    parts.append(rb(name + "_deck", (Lg - 0.07, Wd - 0.07, 0.018), (0, 0, Ht + 0.009), M["alu_d"], bevel=0.006))
    for s in (1, -1):
        parts.append(rb(name + "_strip", (Lg * 0.62, 0.006, 0.012), (0.02, s * (Wd / 2 + 0.002), Ht - 0.06), M["led"], bevel=0.002))
        for k in range(6):
            parts.append(rb(name + "_vent", (0.07, 0.004, 0.008), (-Lg / 2 + 0.12, s * (Wd / 2 + 0.001), 0.17 + k * 0.022), M["black"], bevel=0.001))
        for sx in (1, -1):
            parts.append(rb(name + "_well", (0.2, 0.02, 0.1), (sx * (Lg / 2 - 0.16), s * (Wd / 2 - 0.004), 0.08), M["black"], bevel=0.006))
            parts.append(cyl(name + "_wheel", 0.075, 0.05, (sx * (Lg / 2 - 0.16), s * (Wd / 2 - 0.04), 0.075), M["rubber"], rot=(R90, 0, 0), verts=40))
    parts.append(rb(name + "_fstrip", (0.006, Wd * 0.56, 0.012), (Lg / 2 + 0.002, 0, Ht - 0.06), M["led"], bevel=0.002))
    # front sensor head: two depth cameras
    for s in (1, -1):
        parts.append(rb(name + "_cam", (0.02, 0.09, 0.03), (Lg / 2 + 0.006, s * 0.13, 0.22), M["black"], bevel=0.006))
        for k in (-1, 1):
            parts.append(cyl(name + "_lens", 0.007, 0.004, (Lg / 2 + 0.017, s * 0.13 + k * 0.025, 0.22), M["glass"], rot=(0, R90, 0), verts=20))
    # lidar puck
    lx = Lg / 2 - 0.1
    parts.append(R6.lathe(name + "_lidar", [(0, 0), (0.052, 0), (0.052, 0.02), (0.046, 0.024), (0.046, 0.05), (0.05, 0.054), (0.05, 0.07), (0, 0.07)],
                          SC(), None, M["black"], segs=48, loc=(lx, 0, Ht + 0.018)))
    parts.append(R6.lathe(name + "_lidarwin", [(0.0465, 0.026), (0.0475, 0.026), (0.0475, 0.048), (0.0465, 0.048)], SC(), None, M["glass"], segs=48, loc=(lx, 0, Ht + 0.018)))
    # e-stop at the rear corner
    estop_y = MT.plastic(name + "EstopY", "#d6a40c", rough=0.4, bump=0)
    estop_r = MT.plastic(name + "EstopR", "#b3140f", rough=0.3, coat=0.4, bump=0)
    parts.append(rb(name + "_esb", (0.07, 0.07, 0.03), (-Lg / 2 + 0.08, Wd / 2 - 0.08, Ht + 0.033), estop_y, bevel=0.008))
    parts.append(R6.lathe(name + "_es", [(0, 0), (0.012, 0), (0.012, 0.012), (0.026, 0.016), (0.026, 0.026), (0.02, 0.032), (0, 0.033)], SC(), None, estop_r,
                          segs=32, loc=(-Lg / 2 + 0.08, Wd / 2 - 0.08, Ht + 0.048)))
    # ID plate
    parts.append(rb(name + "_plate", (0.002, 0.1, 0.04), (-Lg / 2 - 0.001, 0, 0.24), M["white"], bevel=0.001))
    under(root, parts)
    root.location = (x, y, 0); root.rotation_euler = (0, 0, yaw)
    bpy.context.view_layer.update()
    for o in parts:
        o["grp"] = "robot"
    top = root.matrix_world @ Vector((-0.08, 0, Ht + 0.018))
    return root, top


def vacuum_tool(arm, span=(0.2, 0.13)):
    """Four bellows cups on a plate — for cartons."""
    n, c, J6, m = arm.name, arm.col, arm.j6, arm.m
    G = 0.012
    R6.lathe(n + "_ledring", [(0.036, G), (0.05, G), (0.05, G + 0.008), (0.036, G + 0.008)], c, J6, m["led"], segs=56, rot=(0, R90, 0))
    R6.lathe(n + "_adapter", [(0, G + 0.008), (0.045, G + 0.008), (0.045, G + 0.03), (0, G + 0.03)], c, J6, m["graphite"], segs=48, rot=(0, R90, 0), bevel=0.003)
    R6.rbox(n + "_vmast", (0.07, 0.07, 0.07), c, J6, m["alu_d"], loc=(G + 0.062, 0, 0), bevel=0.008)
    R6.rbox(n + "_vplate", (0.018, span[0] + 0.07, span[1] + 0.06), c, J6, m["alu"], loc=(G + 0.104, 0, 0), bevel=0.004)
    R6.rbox(n + "_vman", (0.03, 0.09, 0.035), c, J6, m["graphite"], loc=(G + 0.08, 0, 0.055), bevel=0.004)
    R6.rbox(n + "_vgen", (0.04, 0.05, 0.045), c, J6, m["black"], loc=(G + 0.07, 0.0, -0.06), bevel=0.006)
    bell = [(0, 0), (0.011, 0), (0.017, 0.006), (0.012, 0.013), (0.019, 0.02), (0.013, 0.027), (0.021, 0.034), (0.027, 0.044), (0.028, 0.047), (0.022, 0.047), (0, 0.047)]
    for sy in (-1, 1):
        for sz in (-1, 1):
            y, z = sy * span[0] / 2, sz * span[1] / 2
            R6.cyl(f"{n}_vstem", 0.008, 0.035, c, J6, m["steel"], loc=(G + 0.13, y, z), rot=(0, R90, 0), verts=20)
            R6.lathe(f"{n}_vcup", bell, c, J6, m["rubber"], segs=40, loc=(G + 0.143, y, z), rot=(0, R90, 0))
            R6.cyl(f"{n}_vhose", 0.004, 0.06, c, J6, m["cable"], loc=(G + 0.1, y * 0.6, z * 0.6 + 0.03), rot=(0, R90, 0), verts=12)


def nozzle_tool(arm):
    """Pick-and-place head: slim spindle and a vacuum nozzle, for electronics."""
    n, c, J6, m = arm.name, arm.col, arm.j6, arm.m
    G = 0.012
    R6.lathe(n + "_ledring", [(0.036, G), (0.05, G), (0.05, G + 0.008), (0.036, G + 0.008)], c, J6, m["led"], segs=56, rot=(0, R90, 0))
    R6.lathe(n + "_adapter", [(0, G + 0.008), (0.045, G + 0.008), (0.045, G + 0.03), (0, G + 0.03)], c, J6, m["graphite"], segs=48, rot=(0, R90, 0), bevel=0.003)
    R6.rbox(n + "_head", (0.09, 0.075, 0.075), c, J6, m["alu_d"], loc=(G + 0.075, 0, 0), bevel=0.01)
    R6.rbox(n + "_headcam", (0.05, 0.03, 0.035), c, J6, m["black"], loc=(G + 0.09, 0, 0.058), bevel=0.005)
    R6.lathe(n + "_headlens", [(0, 0), (0.01, 0), (0.01, 0.006), (0, 0.006)], c, J6, m["glass"], segs=24, loc=(G + 0.115, 0, 0.058), rot=(0, R90, 0))
    R6.lathe(n + "_spindle", [(0, 0), (0.014, 0), (0.014, 0.04), (0.009, 0.05), (0.005, 0.075), (0.0028, 0.082), (0, 0.082)], c, J6, m["steel"], segs=32,
             loc=(G + 0.12, 0, 0), rot=(0, R90, 0))
    # ring light around the spindle
    R6.lathe(n + "_ringlight", [(0.018, 0), (0.03, 0), (0.03, 0.006), (0.018, 0.006)], c, J6, m["led"], segs=40, loc=(G + 0.123, 0, 0), rot=(0, R90, 0))


# ------------------------------------------------------------------ shared set pieces
def conveyor(M, x0, x1, y, z=0.8, width=0.62, pitch=0.085, motor=True, name="Conv"):
    frame = MT.paint(name + "Frame", "#2b2d30", rough=0.5, coat=0.05, wear=0.45, grime=0.6, metal_under="#8a8984")
    roller = MT.metal(name + "Roller", "#b1b0ac", rough=0.22, aniso=0.5)
    alu = MT.metal(name + "Rail", "#bfc1c3", rough=0.28, aniso=0.4)
    Lc = x1 - x0; cx = (x0 + x1) / 2
    for s in (1, -1):
        L.box((Lc, 0.012, 0.12), (cx, y + s * (width / 2 + 0.006), z - 0.03), frame, bevel=0.002, name=name + "Side")
        L.box((Lc, 0.04, 0.008), (cx, y + s * (width / 2 - 0.008), z - 0.088), frame, bevel=0.001, name=name + "Lip")
        L.box((Lc, 0.02, 0.012), (cx, y + s * (width / 2 + 0.02), z + 0.075), alu, bevel=0.002, name=name + "Guide")
        k = 0; xx = x0 + 0.2
        while xx < x1 - 0.1:
            L.box((0.012, 0.012, 0.09), (xx, y + s * (width / 2 + 0.02), z + 0.03), alu, bevel=0.001, name=name + "GuidePost")
            xx += 0.6; k += 1
    r0 = cyl(name + "Roll", 0.028, width - 0.02, (x0 + pitch / 2, y, z), roller, rot=(R90, 0, 0), verts=28)
    xx = x0 + pitch / 2 + pitch
    while xx < x1 - pitch / 2:
        dup(r0, loc=(xx, y, z))
        xx += pitch
    legs = int(Lc / 1.2) + 1
    for i in range(legs + 1):
        xx = x0 + 0.06 + i * (Lc - 0.12) / legs
        for s in (1, -1):
            L.box((0.05, 0.05, z - 0.12), (xx, y + s * (width / 2 - 0.02), (z - 0.12) / 2 + 0.02), frame, bevel=0.003, name=name + "Leg")
            cyl(name + "Pad", 0.028, 0.012, (xx, y + s * (width / 2 - 0.02), 0.006), M["black"], verts=24)
        L.box((0.04, width - 0.06, 0.04), (xx, y, 0.22), frame, bevel=0.002, name=name + "Brace")
    if motor:
        R6.finned_motor(name + "Motor", 0.07, 0.22, SC(), None, M, loc=(x1 - 0.25, y - width / 2 - 0.13, z - 0.2), rot=(0, R90, 0), fins=7)
        L.box((0.16, 0.12, 0.16), (x1 - 0.08, y - width / 2 - 0.13, z - 0.2), frame, bevel=0.012, name=name + "Drive")
    # photo-eye on a bracket
    L.box((0.03, 0.04, 0.05), (cx + 0.6, y - width / 2 - 0.05, z + 0.1), M["black"], bevel=0.004, name=name + "Eye")
    L.box((0.006, 0.006, 0.006), (cx + 0.6, y - width / 2 - 0.027, z + 0.112), M["led"], bevel=0.0, name=name + "EyeLed")
    return z + 0.028


def fence(x0, x1, y, h=2.0, panel=1.25, name="Fence"):
    post_m = MT.paint(name + "Post", "#2a2c2f", rough=0.5, wear=0.4, grime=0.5)
    mesh_m = MT.metal(name + "Mesh", "#3a3b3d", rough=0.45)
    n = max(1, int(round((x1 - x0) / panel)))
    w = (x1 - x0) / n
    for i in range(n + 1):
        xx = x0 + i * w
        L.box((0.05, 0.05, h), (xx, y, h / 2), post_m, bevel=0.003, name=name + "Post")
        L.box((0.14, 0.14, 0.01), (xx, y, 0.005), post_m, bevel=0.002, name=name + "Foot")
    for i in range(n):
        xx = x0 + (i + 0.5) * w
        for zz in (0.17, h - 0.05):
            L.box((w - 0.05, 0.03, 0.03), (xx, y, zz), post_m, bevel=0.002, name=name + "Rail")
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=int((w - 0.06) / 0.05), y_subdivisions=int((h - 0.26) / 0.05), size=1,
                                        location=(xx, y, (0.19 + h - 0.07) / 2), rotation=(R90, 0, 0))
        g = bpy.context.active_object; g.scale = (w - 0.06, h - 0.26, 1); g.name = name + "Mesh"
        wf = g.modifiers.new("WF", "WIREFRAME"); wf.thickness = 0.0035; wf.use_boundary = True
        L.give(g, mesh_m)


def pallet(c, yaw=0.0, name="Pallet"):
    wood = L.tex_material(name + "Wood", os.path.join(TEX, "benchwood"), scale=(1 / 0.9, 1 / 0.12, 1 / 0.12), box=True, rough_mult=1.0, tint="#b9a688")
    root = root_empty(name); parts = []
    for i in range(7):
        parts.append(rb(name + "_top", (1.2, 0.1 if i % 3 else 0.14, 0.022), (0, -0.33 + i * 0.11, 0.133), wood, bevel=0.003))
    for j in (-1, 0, 1):
        parts.append(rb(name + "_str", (1.2, 0.145, 0.022), (0, j * 0.33, 0.1), wood, bevel=0.003))
        for i in (-1, 0, 1):
            parts.append(rb(name + "_blk", (0.145 if i else 0.1, 0.1 if j else 0.145, 0.078), (i * 0.525, j * 0.33, 0.05), wood, bevel=0.004))
    for i in (-1, 0, 1):
        parts.append(rb(name + "_bot", (0.1 if i else 0.145, 0.8, 0.022), (i * 0.525, 0, 0.011), wood, bevel=0.003))
    under(root, parts)
    root.location = (c[0], c[1], 0); root.rotation_euler = (0, 0, yaw)
    desat(parts[:1], sat=0.8, val=0.9)
    return root, 0.144


def setlights(key=None, rim=None, kick=None, wash=None, fill=None):
    if key: L.area("Key", key[0], key[2], key[3], key[4] if len(key) > 4 else "#FFF4EA", target=key[1])
    if rim: L.spot("Rim", rim[0], rim[2], rim[3], rim[1], "#D9E4F5", blend=0.75, radius=0.25)
    if kick: L.spot("Kick", kick[0], kick[2], kick[3], kick[1], "#DCE6F5", blend=0.75, radius=0.25)
    if wash: L.spot("Wash", wash[0], wash[2], wash[3], wash[1], "#E8D9C6", blend=1.0, radius=0.5)
    if fill: L.area("Fill", fill[0], fill[2], fill[3], "#FFE4C8", target=fill[1])


def drape(name, size, loc, mat, colliders, frames=40, thick=0.02, res=0.035):
    """Cloth-simulated sheet dropped onto colliders, then frozen to a mesh."""
    nx, ny = max(8, int(size[0] / res)), max(8, int(size[1] / res))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1, location=loc)
    g = bpy.context.active_object; g.name = name; g.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for c in colliders:
        if "Col" not in c.modifiers:
            c.modifiers.new("Col", "COLLISION")
            c.collision.thickness_outer = 0.006; c.collision.cloth_friction = 8.0
    cl = g.modifiers.new("Cloth", "CLOTH"); st = cl.settings
    st.quality = 7; st.mass = 0.5; st.air_damping = 2.0
    st.tension_stiffness = 12; st.compression_stiffness = 12; st.shear_stiffness = 6; st.bending_stiffness = 0.8 if thick > 0.015 else 0.25
    cl.collision_settings.distance_min = 0.006; cl.collision_settings.collision_quality = 4
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames + 1
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames + 1
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(g.evaluated_get(dg))
    g.modifiers.clear(); old = g.data; g.data = me; bpy.data.meshes.remove(old)
    sc.frame_set(1)
    sol = g.modifiers.new("Thick", "SOLIDIFY"); sol.thickness = thick; sol.offset = 1
    sub = g.modifiers.new("Sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    for f in g.data.polygons: f.use_smooth = True
    L.give(g, mat)
    return g


# ================================================================== 01 manufacturing
def cabinet(M, x, y, yaw=0.0, w=0.8, d=0.4, h=1.9, name="Cab"):
    paint = MT.paint(name + "Paint", "#303235", rough=0.45, coat=0.15, wear=0.35, grime=0.5)
    root = root_empty(name); parts = []
    parts.append(rb(name + "_body", (w, d, h), (0, 0, 0.1 + h / 2), paint, bevel=0.008))
    parts.append(rb(name + "_plinth", (w, d - 0.02, 0.1), (0, 0, 0.05), M["black"], bevel=0.004))
    parts.append(rb(name + "_door", (w - 0.04, 0.012, h - 0.04), (0, -d / 2 - 0.006, 0.1 + h / 2), paint, bevel=0.006))
    parts.append(rb(name + "_handle", (0.03, 0.03, 0.18), (w / 2 - 0.08, -d / 2 - 0.025, 0.1 + h * 0.55), M["black"], bevel=0.006))
    screen = MT.emissive(name + "HMI", "#1d2a33", 1.2, base="#0b1014")
    parts.append(rb(name + "_hmi_b", (0.3, 0.02, 0.22), (-0.1, -d / 2 - 0.016, 0.1 + h * 0.7), M["black"], bevel=0.008))
    parts.append(rb(name + "_hmi", (0.26, 0.004, 0.17), (-0.1, -d / 2 - 0.027, 0.1 + h * 0.7), screen, bevel=0.002))
    for k, colr in enumerate(("#1f8f3a", "#ff5a1f", "#9a9a9a")):
        lm = MT.emissive(name + f"Pilot{k}", colr, 6.0 if k < 2 else 0.0)
        parts.append(R6.lathe(name + "_pilot", [(0, 0), (0.016, 0), (0.016, 0.012), (0.012, 0.018), (0, 0.018)], SC(), None, lm, segs=24,
                              loc=(-0.18 + k * 0.08, -d / 2 - 0.012, 0.1 + h * 0.48), rot=(R90, 0, 0)))
    for k in range(5):
        parts.append(rb(name + "_label", (0.05, 0.002, 0.016), (-0.18 + k * 0.06, -d / 2 - 0.013, 0.1 + h * 0.42), M["white"], bevel=0.0))
    # stack light: amber lit, others dark
    z = 0.1 + h
    parts.append(cyl(name + "_slpole", 0.012, 0.12, (w / 2 - 0.1, 0, z + 0.06), M["alu"], verts=16))
    for k, (colr, on) in enumerate((("#2a8a3c", 0), ("#ff7a1a", 1), ("#c21a12", 0))):
        lm = MT.emissive(name + f"Stack{k}", colr, 18.0 if on else 0.0, base=colr)
        if not on:
            p = lm.node_tree.nodes["Principled BSDF"]; MT._set(p, "Transmission Weight", 0.6); MT._set(p, "Roughness", 0.25)
        parts.append(cyl(name + "_sl", 0.035, 0.06, (w / 2 - 0.1, 0, z + 0.15 + k * 0.064), lm, verts=32))
    parts.append(cyl(name + "_slcap", 0.035, 0.02, (w / 2 - 0.1, 0, z + 0.15 + 3 * 0.064 - 0.02), M["black"], verts=32))
    under(root, parts); root.location = (x, y, 0); root.rotation_euler = (0, 0, yaw)
    lp = bpy.data.lights.new(name + "Amber", "POINT"); lp.energy = 6; lp.color = (1.0, 0.45, 0.12); lp.shadow_soft_size = 0.04
    o = bpy.data.objects.new(name + "Amber", lp); SC().objects.link(o)
    o.location = root.matrix_world @ Vector((w / 2 - 0.1, 0, z + 0.214))


def scene_manufacturing():
    M = MT.robot_set()
    stage(floor_tint="#77726b", wall_tint="#3a3733")
    top = conveyor(M, -3.2, 2.6, 0.0, z=0.8)
    fixture = MT.metal("Fixture", "#9fa1a3", rough=0.32, aniso=0.3)
    gbs = []
    for i, x in enumerate((0.15, -1.55, 1.75)):
        L.box((0.44, 0.34, 0.02), (x, 0, top + 0.01), fixture, bevel=0.002, name="FixturePlate")
        for sx in (-1, 1):
            for sy in (-1, 1):
                R6.socket_screw("FixScrew", 0.01, SC(), None, M["black"], loc=(x + sx * 0.2, sy * 0.15, top + 0.02))
        gbs.append(gearbox((x, 0.0), top + 0.02))
    # station A: the robot lifts the inspection cover off
    gA = gbs[0]
    for p, objs in gA["bolts"]:
        for o in objs:
            if o: bpy.data.objects.remove(o, do_unlink=True)
    base = pedestal(M, 0.55, 0.92, h=0.46)
    armA = R6.Arm("RA", SC(), M, base_loc=base, base_yaw=math.radians(-118))
    cov = gA["cover"]; cov.location.z += 0.1
    best_yaw(armA, cov.location + Vector((0, 0, 0.02)), (0, 1, 0), 0.09)
    armA.cables()
    # station B: second arm hovering over the next housing, wrench-socket pass
    baseB = pedestal(M, -1.25, 0.92, h=0.46, name="PedB")
    armB = R6.Arm("RB", SC(), M, base_loc=baseB, base_yaw=math.radians(-60))
    best_yaw(armB, gbs[1]["center"] + Vector((0.06, 0.0, 0.2)), (1, 0, 0), 0.05)
    armB.cables()
    fence(-3.4, 3.4, 1.85)
    cabinet(M, -2.7, 1.35, yaw=math.radians(12))
    bay_back()
    lamp(0.2, -0.05, 2.75, 40, pool=520, pool_target=(0.15, 0.05, 0.8))
    lamp(-1.6, 0.0, 2.75, 30, pool=300, pool_target=(-1.55, 0.0, 0.8))
    setlights(key=((-2.2, -2.8, 2.6), (0.0, 0.0, 1.0), 220, 2.0),
              rim=((1.6, 2.2, 2.9), (0.2, 0.4, 1.2), 900, 40),
              kick=((-2.4, 1.6, 2.2), (-0.6, 0.3, 1.0), 420, 45),
              wash=((0.0, 1.2, 3.6), (0.0, 4.4, 1.0), 260, 80))
    shoot((1.75, -2.6, 2.0), (-0.25, 0.3, 1.0), 30, fstop=5.6, focus=(0.2, 0.1, 1.05))


def bay_back(xs=(-2.8, -2.2, 2.05, 2.65), y=3.4):
    """Steel racking out of focus along the back wall, with crates and cartons."""
    random.seed(11)
    for x in xs:
        inst("steel_frame_shelves_02", (x, y, 0))
    bpy.context.view_layer.update()
    for x in xs:
        for z in shelf_surfaces(x, y)[:5]:
            k = random.random()
            if k < 0.45:
                r, objs = inst("plastic_crate_01", (x, y, z), rot_z=math.radians(random.uniform(-4, 4)), scale=0.95)
            elif k < 0.85:
                inst("cardboard_box_01", (x + random.uniform(-0.04, 0.04), y, z), rot_z=math.radians(90 + random.uniform(-6, 6)), scale=0.62)
    if "plastic_crate_01" in _PROTO:
        desat(_PROTO["plastic_crate_01"][1])


# ================================================================== 03 logistics
BOX_S = 0.74          # cardboard_box_01 at this scale: ~0.29 x 0.38 x 0.25 m


def carton(x, y, z, yaw=0.0, s=BOX_S):
    """cardboard_box_01 placed by its footprint centre (the asset origin is off-centre in y)."""
    off = Vector((0.001, -0.033, 0.007)) * s
    c, sn = math.cos(yaw), math.sin(yaw)
    o = Vector((off.x * c - off.y * sn, off.x * sn + off.y * c, off.z))
    return inst("cardboard_box_01", (x - o.x, y - o.y, z + o.z), rot_z=yaw, scale=s)


def wrapped(objs_bounds, name="Wrap"):
    """Stretch film around a finished pallet load."""
    mn, mx = objs_bounds
    film = bpy.data.materials.new(name); film.use_nodes = True; p = film.node_tree.nodes["Principled BSDF"]
    MT._set(p, "Base Color", MT.lin("#dfe3e6")); MT._set(p, "Roughness", 0.12); MT._set(p, "Transmission Weight", 0.92); MT._set(p, "IOR", 1.4)
    MT._set(p, "Alpha", 0.55)
    film.blend_method = "BLEND" if hasattr(film, "blend_method") else None
    o = rb(name, (mx.x - mn.x + 0.012, mx.y - mn.y + 0.012, mx.z - mn.z - 0.02), ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2 + 0.01), film, bevel=0.02)
    soft(o, noise=0.006, size=0.05, subd=2)
    return o


def scene_logistics():
    M = MT.robot_set()
    stage(floor_tint="#75706a", wall_tint="#37342f", wall_y=5.0)
    # floor zone markings
    line = MT.paint("FloorLine", "#a9a399", rough=0.6, coat=0.0, wear=0.0, grime=0.0)
    for (x, y, w, d) in ((0.45, -0.32, 1.5, 0.05), (0.45, 0.92, 1.5, 0.05), (-0.3, 0.3, 0.05, 1.29), (1.2, 0.3, 0.05, 1.29)):
        L.box((w, d, 0.002), (x, y, 0.001), line, bevel=0.0, name="ZoneLine")
    # pallet being built: 2 full layers + 2 cartons of the third
    PX, PY = 0.45, 0.3
    pr, ph = pallet((PX, PY), 0.0)
    bw, bd, bh = 0.392 * BOX_S, 0.516 * BOX_S, 0.342 * BOX_S
    slots = [(PX + (i - 1.5) * (bw + 0.004), PY + (j - 0.5) * (bd + 0.004)) for j in range(2) for i in range(4)]
    for layer in range(3):
        for k, (x, y) in enumerate(slots):
            if layer == 2 and k not in (0, 1, 4):
                continue
            carton(x, y, ph + layer * bh, yaw=math.radians(random.uniform(-1.2, 1.2)))
    # infeed conveyor bringing cartons
    top = conveyor(M, -3.4, -0.85, 0.45, z=0.72, width=0.56, motor=True, name="Infeed")
    for x in (-1.3, -2.1, -2.75):
        carton(x, 0.45, top, yaw=R90 + math.radians(random.uniform(-3, 3)))
    # the palletiser: arm with vacuum cups carrying the next carton to slot 5 of layer 3
    base = pedestal(M, -0.4, -0.62, h=0.5)
    arm = R6.Arm("RL", SC(), M, base_loc=base, base_yaw=math.radians(60), gripper=False)
    vacuum_tool(arm)
    sx, sy = slots[5]
    tgt = Vector((sx - 0.12, sy - 0.18, ph + 3 * bh + 0.34))
    best_yaw(arm, tgt, (1, 0, 0), 0.04)
    yaw_box = math.atan2((arm.j6.matrix_world.to_3x3() @ Vector((0, 1, 0))).y, (arm.j6.matrix_world.to_3x3() @ Vector((0, 1, 0))).x)
    r, objs = carton(tgt.x, tgt.y, tgt.z - bh, yaw=yaw_box)
    hold([r], arm)
    arm.cables()
    # finished, wrapped pallet behind
    before = set(bpy.data.objects)
    pallet((2.6, 2.1), math.radians(8), name="Pallet2")
    for layer in range(3):
        for (x, y) in slots:
            dx, dy = x - PX, y - PY
            c, s_ = math.cos(math.radians(8)), math.sin(math.radians(8))
            carton(2.6 + dx * c - dy * s_, 2.1 + dx * s_ + dy * c, 0.144 + layer * bh, yaw=math.radians(8))
    bpy.context.view_layer.update()
    wrapped(L.bounds([o for o in new_objs(before) if o.type == "MESH" and "cardboard" in o.name]))
    # racking along the back and left
    bay_back(xs=(-3.0, -2.4, -1.8, 1.1, 1.7, 2.3, 2.9), y=3.3)
    lamp(0.1, 0.0, 2.9, 40, pool=560, pool_target=(0.1, 0.0, 0.5))
    lamp(-2.0, 0.0, 2.9, 25, pool=240, pool_target=(-2.0, 0.0, 0.7))
    setlights(key=((-2.0, -3.0, 2.8), (0.2, 0.0, 0.8), 240, 2.2),
              rim=((1.8, 2.4, 3.0), (0.2, 0.3, 1.0), 900, 40),
              kick=((-2.6, 1.8, 2.4), (-0.6, 0.3, 1.0), 420, 45),
              wash=((0.0, 1.5, 3.8), (0.0, 4.8, 1.0), 300, 80))
    shoot((1.55, -3.0, 2.05), (-0.15, 0.15, 0.95), 30, fstop=5.6, focus=(0.0, -0.2, 1.0))


# ================================================================== 02 electronics
def _mat_mask():
    m = MT.plastic("SolderMask", "#0b3a27", rough=0.3, coat=0.45, bump=0.08, scale=0.3)
    MT._set(m.node_tree.nodes["Principled BSDF"], "Coat Roughness", 0.08)
    return m


def pcb(cx, cy, zb, W=0.26, D=0.17, seed=3):
    """Populated board: mask, traces, vias, ENIG pads, QFP/SOIC/MLCC/electrolytics/headers, silkscreen.
    Returns the centre of the empty QFN footprint (top surface)."""
    rnd = random.Random(seed)
    mask = _mat_mask()
    gold = MT.metal("ENIG", "#d9ae58", rough=0.2)
    silk = MT.plastic("Silk", "#ecebe4", rough=0.6, bump=0)
    trace = MT.plastic("Trace", "#135a3e", rough=0.28, coat=0.45, bump=0)
    tin = MT.metal("Tin", "#c6c8ca", rough=0.24)
    epoxy = MT.plastic("Epoxy", "#131313", rough=0.5, bump=0.25, scale=0.15)
    mlcc = MT.plastic("MLCC", "#9a8464", rough=0.5, bump=0)
    resb = MT.plastic("ResBody", "#121212", rough=0.45, bump=0)
    alu = MT.metal("CapAlu", "#c3c5c7", rough=0.25, aniso=0.5)
    sleeve = MT.plastic("CapSleeve", "#1a2030", rough=0.35, coat=0.3, bump=0)
    blackp = MT.plastic("Header", "#0f0f0f", rough=0.5, bump=0)
    L.box((W, D, 0.0016), (cx, cy, zb - 0.0008), mask, bevel=0.0004, name="PCB")
    occ = []

    def free(x, y, w, d):
        for (a, b, c_, e) in occ:
            if abs(x - a) < (w + c_) / 2 + 0.0015 and abs(y - b) < (d + e) / 2 + 0.0015:
                return False
        return abs(x - cx) < W / 2 - w / 2 - 0.006 and abs(y - cy) < D / 2 - d / 2 - 0.006

    def claim(x, y, w, d):
        occ.append((x, y, w, d))

    def outline(x, y, w, d, t=0.0003):
        for (ox, oy, ww, dd) in ((0, d / 2 + 0.0012, w + 0.0024, t), (0, -d / 2 - 0.0012, w + 0.0024, t), (w / 2 + 0.0012, 0, t, d + 0.0024), (-w / 2 - 0.0012, 0, t, d + 0.0024)):
            L.box((ww, dd, 0.00003), (x + ox, y + oy, zb + 0.000015), silk, bevel=0, name="Silk")

    # traces first (components cover them)
    for i in range(90):
        x0 = cx + rnd.uniform(-W / 2 + 0.01, W / 2 - 0.01); y0 = cy + rnd.uniform(-D / 2 + 0.01, D / 2 - 0.01)
        lx = rnd.uniform(-0.06, 0.06); ly = rnd.uniform(-0.04, 0.04)
        x1 = max(cx - W / 2 + 0.006, min(cx + W / 2 - 0.006, x0 + lx)); y1 = max(cy - D / 2 + 0.006, min(cy + D / 2 - 0.006, y0 + ly))
        wd = rnd.choice((0.00035, 0.00035, 0.0005, 0.0009))
        L.box((abs(x1 - x0) + wd, wd, 0.00004), ((x0 + x1) / 2, y0, zb + 0.00002), trace, bevel=0, name="Trace")
        L.box((wd, abs(y1 - y0) + wd, 0.00004), (x1, (y0 + y1) / 2, zb + 0.00002), trace, bevel=0, name="Trace")
    via = cyl("Via", 0.00055, 0.00008, (cx, cy, zb + 0.00004), gold, verts=12)
    for i in range(80):
        dup(via, loc=(cx + rnd.uniform(-W / 2 + 0.006, W / 2 - 0.006), cy + rnd.uniform(-D / 2 + 0.006, D / 2 - 0.006), zb + 0.00004))
    # mounting holes
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx, hy = cx + sx * (W / 2 - 0.006), cy + sy * (D / 2 - 0.006)
            R6.lathe("MHole", [(0.0016, 0), (0.0032, 0), (0.0032, 0.00008), (0.0016, 0.00008)], SC(), None, gold, segs=32, loc=(hx, hy, zb))
            cyl("MHoleIn", 0.0016, 0.0017, (hx, hy, zb - 0.0008), MT.plastic("Hole", "#050505", rough=0.9, bump=0), verts=24)
            claim(hx, hy, 0.008, 0.008)
    # QFP processor
    qx, qy, qs = cx - 0.055, cy + 0.012, 0.028
    L.box((qs, qs, 0.0024), (qx, qy, zb + 0.0014), epoxy, bevel=0.0004, name="QFP")
    cyl("QFPdot", 0.0012, 0.0001, (qx - qs / 2 + 0.003, qy + qs / 2 - 0.003, zb + 0.00265), MT.plastic("Dot", "#202020", rough=0.3, bump=0), verts=16)
    lead = L.box((0.0028, 0.00028, 0.0005), (0, 0, 0), tin, bevel=0.00005, name="Lead")
    n = 20; pitch = (qs - 0.004) / (n - 1)
    for side in range(4):
        for k in range(n):
            t = -qs / 2 + 0.002 + k * pitch
            if side == 0: p, r = (qx + qs / 2 + 0.0012, qy + t, zb + 0.00035), 0
            elif side == 1: p, r = (qx - qs / 2 - 0.0012, qy + t, zb + 0.00035), 0
            elif side == 2: p, r = (qx + t, qy + qs / 2 + 0.0012, zb + 0.00035), R90
            else: p, r = (qx + t, qy - qs / 2 - 0.0012, zb + 0.00035), R90
            dup(lead, loc=p, rot=(0, 0, r))
    bpy.data.objects.remove(lead, do_unlink=True)
    outline(qx, qy, qs + 0.0056, qs + 0.0056); claim(qx, qy, qs + 0.008, qs + 0.008)
    # the empty QFN footprint the robot is about to fill
    fx, fy, fs = cx + 0.04, cy - 0.022, 0.012
    pad = L.box((0.0008, 0.00028, 0.00006), (0, 0, 0), gold, bevel=0, name="QFNpad")
    for side in range(4):
        for k in range(8):
            t = -fs / 2 + 0.0015 + k * (fs - 0.003) / 7
            if side == 0: p, r = (fx + fs / 2 - 0.0004, fy + t), 0
            elif side == 1: p, r = (fx - fs / 2 + 0.0004, fy + t), 0
            elif side == 2: p, r = (fx + t, fy + fs / 2 - 0.0004), R90
            else: p, r = (fx + t, fy - fs / 2 + 0.0004), R90
            dup(pad, loc=(p[0], p[1], zb + 0.00003), rot=(0, 0, r))
    bpy.data.objects.remove(pad, do_unlink=True)
    L.box((0.0065, 0.0065, 0.00006), (fx, fy, zb + 0.00003), gold, bevel=0, name="QFNthermal")
    outline(fx, fy, fs + 0.001, fs + 0.001)
    L.box((0.0012, 0.0012, 0.00003), (fx - fs / 2 - 0.0022, fy + fs / 2 + 0.0022, zb + 0.000015), silk, bevel=0, name="Pin1")
    claim(fx, fy, fs + 0.006, fs + 0.006)
    # SOICs
    sl = L.box((0.0011, 0.0004, 0.0004), (0, 0, 0), tin, bevel=0.00005, name="SOlead")
    for (sx_, sy_) in ((cx - 0.005, cy + 0.045), (cx + 0.02, cy + 0.045), (cx - 0.02, cy - 0.05), (cx + 0.085, cy + 0.03)):
        L.box((0.0049, 0.0039, 0.0015), (sx_, sy_, zb + 0.00085), epoxy, bevel=0.0002, name="SOIC")
        for k in range(4):
            for s in (-1, 1):
                dup(sl, loc=(sx_ + s * 0.003, sy_ - 0.0019 + k * 0.00127, zb + 0.0003))
        outline(sx_, sy_, 0.0072, 0.0045); claim(sx_, sy_, 0.009, 0.0065)
    bpy.data.objects.remove(sl, do_unlink=True)
    # electrolytics
    for (ex, ey) in ((cx + 0.095, cy - 0.045), (cx + 0.108, cy - 0.045), (cx - 0.1, cy - 0.055)):
        R6.lathe("Ecap", [(0, 0), (0.0041, 0), (0.0042, 0.0004), (0.0042, 0.0072), (0.0039, 0.0076), (0, 0.0076)], SC(), None, sleeve, segs=32, loc=(ex, ey, zb))
        R6.lathe("EcapTop", [(0, 0), (0.0037, 0), (0.0037, 0.00025), (0, 0.00025)], SC(), None, alu, segs=32, loc=(ex, ey, zb + 0.0076))
        L.box((0.0091, 0.0091, 0.0006), (ex, ey, zb + 0.0003), MT.plastic("EcapBase", "#1a1a1a", rough=0.6, bump=0), bevel=0.0002, name="EcapBase")
        claim(ex, ey, 0.0095, 0.0095)
    # 2x10 header + USB-C + crystal
    hx, hy = cx - 0.01, cy - D / 2 + 0.014
    L.box((0.0254, 0.0051, 0.0025), (hx, hy, zb + 0.00125), blackp, bevel=0.0002, name="Header")
    pin = L.box((0.00064, 0.00064, 0.006), (0, 0, 0), gold, bevel=0.00005, name="Pin")
    for k in range(10):
        for s in (-1, 1):
            dup(pin, loc=(hx - 0.01143 + k * 0.00254, hy + s * 0.00127, zb + 0.0042))
    bpy.data.objects.remove(pin, do_unlink=True)
    claim(hx, hy, 0.028, 0.008)
    L.box((0.009, 0.0075, 0.0032), (cx + W / 2 - 0.0045, cy + 0.035, zb + 0.0016), tin, bevel=0.0012, name="USBC")
    claim(cx + W / 2 - 0.0045, cy + 0.035, 0.01, 0.009)
    L.box((0.0108, 0.0045, 0.0035), (cx - 0.02, cy + 0.012, zb + 0.00175), tin, bevel=0.0016, name="Xtal")
    claim(cx - 0.02, cy + 0.012, 0.012, 0.006)
    # passives — dense rows of 0805 parts
    cap = L.box((0.002, 0.00125, 0.0008), (0, 0, 0), mlcc, bevel=0.0001, name="C0805")
    res = L.box((0.002, 0.00125, 0.0005), (0, 0, 0), resb, bevel=0.0001, name="R0805")
    for proto in (cap, res):
        for s in (-1, 1):
            e = L.box((0.0004, 0.00128, proto.dimensions.z + 0.00004), (s * 0.0008, 0, 0), tin, bevel=0.00005, name="Cap")
            e.select_set(True)
        proto.select_set(True); bpy.context.view_layer.objects.active = proto
        bpy.ops.object.join()
        for o in list(bpy.context.selected_objects):
            o.select_set(False)
    placed = 0; tries = 0
    while placed < 170 and tries < 4000:
        tries += 1
        x = cx + rnd.uniform(-W / 2, W / 2); y = cy + rnd.uniform(-D / 2, D / 2)
        rot = rnd.choice((0, R90))
        w, d = (0.0024, 0.0016) if rot == 0 else (0.0016, 0.0024)
        if not free(x, y, w, d):
            continue
        proto = cap if rnd.random() < 0.6 else res
        dup(proto, loc=(x, y, zb + proto.dimensions.z / 2), rot=(0, 0, rot)); claim(x, y, w, d); placed += 1
    for proto in (cap, res):
        bpy.data.objects.remove(proto, do_unlink=True)
    # refdes labels
    for txt, (x, y) in (("U1", (qx - 0.006, qy + 0.019)), ("U4", (fx - 0.002, fy + 0.0095)), ("J1", (hx - 0.016, hy + 0.001)),
                        ("C12", (cx + 0.092, cy - 0.036)), ("Y1", (cx - 0.02, cy + 0.0175)), ("U2", (cx - 0.005, cy + 0.0505))):
        R6.text_label("Ref" + txt, txt, 0.0022, SC(), None, silk, (x, y, zb + 0.00003), (0, 0, 0))
    return Vector((fx, fy, zb))


def scene_electronics():
    M = MT.robot_set()
    stage(floor_tint="#5d5955", wall_tint="#2f2d2a", wall_y=1.2)
    esd = MT.plastic("ESDMat", "#2b3640", rough=0.72, bump=0.35, scale=2.0)
    frame = MT.paint("BenchFrameE", "#2c2e31", rough=0.5, wear=0.4, grime=0.5)
    steel = MT.metal("BenchSteelE", "#9a9994", rough=0.3)
    z = 0.9
    L.box((1.8, 0.85, 0.035), (0, 0, z - 0.0175), frame, bevel=0.003, name="BenchTopE")
    L.box((1.78, 0.83, 0.003), (0, 0, z + 0.0015), esd, bevel=0.001, name="ESD")
    z += 0.003
    for x in (-0.86, 0.86):
        for y in (-0.38, 0.38):
            L.box((0.05, 0.05, z - 0.04), (x, y, (z - 0.04) / 2), frame, bevel=0.003, name="LegE")
    # riser shelf at the back with reels and bins
    L.box((1.8, 0.3, 0.02), (0, 0.33, z + 0.42), frame, bevel=0.003, name="Riser")
    for x in (-0.88, 0.88):
        L.box((0.03, 0.3, 0.42), (x, 0.33, z + 0.21), frame, bevel=0.002, name="RiserSide")
    reel_w = MT.plastic("ReelW", "#d8d9db", rough=0.35, bump=0); reel_b = MT.plastic("ReelB", "#1c3f6e", rough=0.35, bump=0)
    tape = MT.plastic("Tape", "#14110c", rough=0.4, bump=0)
    for k, x in enumerate((-0.7, -0.58, -0.46, -0.34)):
        for s in (-1, 1):
            cyl("ReelFlange", 0.09, 0.0015, (x + s * 0.005, 0.33, z + 0.43 + 0.09), reel_w if k % 2 else reel_b, rot=(0, R90, 0), verts=64)
        cyl("ReelTape", 0.07, 0.009, (x, 0.33, z + 0.43 + 0.09), tape, rot=(0, R90, 0), verts=64)
        cyl("ReelHub", 0.018, 0.013, (x, 0.33, z + 0.43 + 0.09), reel_w, rot=(0, R90, 0), verts=32)
    binm = MT.plastic("Bin", "#2a4f7a", rough=0.45, bump=0)
    desat_bins = []
    for k, x in enumerate((0.15, 0.32, 0.49, 0.66)):
        desat_bins.append(L.box((0.15, 0.24, 0.1), (x, 0.33, z + 0.48), binm, bevel=0.006, name="Bin"))
    desat(desat_bins, sat=0.45, val=0.8)
    # LED bar light under the riser
    L.box((1.4, 0.04, 0.01), (0, 0.24, z + 0.405), MT.emissive("LEDBar", "#fff3e6", 9.0), bevel=0.002, name="LEDBar")
    # fixture + board
    fix = MT.metal("FixAlu", "#a7a9ab", rough=0.3, aniso=0.4)
    L.box((0.32, 0.22, 0.012), (0.0, -0.06, z + 0.006), fix, bevel=0.002, name="Fixture")
    for sx in (-1, 1):
        L.box((0.02, 0.2, 0.01), (sx * 0.142, -0.06, z + 0.017), fix, bevel=0.002, name="FixRail")
    zb = z + 0.012 + 0.0016 + 0.004
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl("Standoff", 0.003, 0.004, (sx * 0.124, -0.06 + sy * 0.079, z + 0.014), steel, verts=16)
    fp = pcb(0.0, -0.06, zb)
    # JEDEC tray with QFNs
    tray = MT.plastic("JEDEC", "#121212", rough=0.7, bump=0.1)
    L.box((0.18, 0.12, 0.007), (0.27, -0.08, z + 0.0035), tray, bevel=0.001, name="Tray")
    qfn = MT.plastic("QFN", "#151515", rough=0.45, bump=0.15, scale=0.12)
    chip = L.box((0.012, 0.012, 0.0009), (0, 0, 0), qfn, bevel=0.0002, name="QFNchip")
    for i in range(8):
        for j in range(5):
            if (i, j) in ((0, 0), (1, 0)):
                continue
            L.box((0.016, 0.016, 0.002), (0.27 - 0.07 + i * 0.02, -0.08 - 0.04 + j * 0.02, z + 0.0065), MT.plastic("Pocket", "#070707", rough=0.8, bump=0), bevel=0.0004, name="Pocket")
            dup(chip, loc=(0.27 - 0.07 + i * 0.02, -0.08 - 0.04 + j * 0.02, z + 0.0077))
    # the small arm with a nozzle head, chip on the nozzle above the footprint
    sc_ = 0.36
    plinth = MT.paint("Plinth", "#2c2e31", rough=0.5, wear=0.4, grime=0.5)
    L.box((0.24, 0.24, 0.04), (0.3, 0.17, z + 0.02), plinth, bevel=0.004, name="Plinth")
    arm = R6.Arm("RE", SC(), M, base_loc=(0.3, 0.17, z + 0.04), base_yaw=math.radians(-140), scale=sc_, gripper=False)
    nozzle_tool(arm)
    tgt = fp + Vector((0, 0, 0.016))
    arm.reach(tgt, tool_yaw=math.radians(0))
    tip = arm.j6.matrix_world @ Vector((0.214, 0, 0))
    c2 = dup(chip, loc=tip - Vector((0, 0, 0.00045 + 0.0002)))
    c2.rotation_euler = (0, 0, 0)
    hold([c2], arm)
    arm.cables()
    # bench clutter
    inst("screwdrivers_02", (-0.32, -0.22, z + 0.014), rot_z=math.radians(-80))
    tw = MT.metal("Tweezer", "#bfc1c3", rough=0.2, aniso=0.6)
    for s in (-1, 1):
        L.box((0.12, 0.004, 0.0012), (0.16, -0.26 + s * 0.003, z + 0.0016), tw, bevel=0.0004, rot=(0, 0, math.radians(14 + s * 1.5)), name="Tweezer")
    # soldering station with orange readout
    st = MT.paint("Station", "#1d1e20", rough=0.4, coat=0.2, wear=0.2, grime=0.3)
    L.box((0.16, 0.14, 0.09), (-0.6, 0.12, z + 0.045), st, bevel=0.01, name="Station")
    L.box((0.07, 0.004, 0.03), (-0.6, 0.0485, z + 0.06), MT.emissive("Disp", "#2a0d02", 0.4, base="#050505"), bevel=0.001, name="Disp")
    R6.text_label("Temp", "350", 0.022, SC(), None, MT.emissive("Seg", "#ff5a1f", 14), (-0.6, 0.046, z + 0.06), (R90, 0, 0))
    R6.lathe("Iron", [(0, 0), (0.0015, 0), (0.002, 0.03), (0.004, 0.06), (0.009, 0.08), (0.011, 0.18), (0.007, 0.2), (0, 0.2)], SC(), None, st, segs=32,
             loc=(-0.45, 0.12, z + 0.06), rot=(math.radians(-60), 0, math.radians(30)))
    R6.lathe("IronStand", [(0, 0), (0.045, 0), (0.045, 0.02), (0.012, 0.03), (0.012, 0.06), (0, 0.06)], SC(), None, MT.metal("Stand", "#4a4b4d", rough=0.35), segs=40, loc=(-0.45, 0.12, z))
    lamp(0.0, -0.1, 2.5, 25)
    setlights(key=((-0.9, -1.3, 1.9), (0.0, -0.05, 0.92), 110, 1.2, "#FFF6EE"),
              rim=((0.7, 0.9, 1.7), (0.0, -0.05, 0.95), 360, 40),
              kick=((-1.1, 0.7, 1.5), (-0.1, 0.0, 0.95), 150, 45))
    shoot((-0.28, -1.0, 1.5), (0.07, 0.02, 0.9), 40, fstop=3.5, focus=(0.04, -0.08, 0.93))


# ================================================================== products (retail)
def _label_mat(name, base, band):
    """Printed tin/jar label: base colour with a lighter band and fine print noise (no text, no brands)."""
    m = MT.plastic(name, base, rough=0.42, coat=0.25, bump=0)
    nt = m.node_tree; N = nt.nodes.new; Lk = nt.links.new; p = nt.nodes["Principled BSDF"]
    tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Generated"], sep.inputs[0])
    b = N("ShaderNodeMapRange"); b.interpolation_type = "STEPPED"; b.inputs["Steps"].default_value = 1
    b.inputs["From Min"].default_value = 0.38; b.inputs["From Max"].default_value = 0.62
    ramp = N("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements; e[0].position = 0.0; e[0].color = MT.lin(base); e[1].position = 0.36; e[1].color = MT.lin(band)
    e2 = ramp.color_ramp.elements.new(0.64); e2.color = MT.lin(base)
    Lk(sep.outputs["Z"], ramp.inputs["Fac"]); Lk(ramp.outputs["Color"], p.inputs["Base Color"])
    return m


def product_protos():
    """A small library of generic grocery items (shared meshes), keyed by kind."""
    P = {}
    alu = MT.metal("TinAlu", "#c9cbcc", rough=0.22, aniso=0.4)
    gold = MT.metal("LidGold", "#b48a3c", rough=0.3)
    blk = MT.metal("LidBlack", "#1b1b1c", rough=0.35)
    jarg = bpy.data.materials.new("JarGlass"); jarg.use_nodes = True; pg = jarg.node_tree.nodes["Principled BSDF"]
    MT._set(pg, "Base Color", MT.lin("#e8ece9")); MT._set(pg, "Roughness", 0.03); MT._set(pg, "Transmission Weight", 1.0); MT._set(pg, "IOR", 1.5)
    labels = [("#7a1d16", "#e9dfcc"), ("#1f2f4a", "#e6e2d6"), ("#d9cdb4", "#6b2a1a"), ("#2f4a33", "#e8e1cf"), ("#c2a253", "#2a2a2a")]
    for i, (a, b) in enumerate(labels):
        lm = _label_mat(f"Lbl{i}", a, b)
        body = R6.lathe(f"P_tin{i}", [(0, 0), (0.036, 0), (0.0375, 0.004), (0.0375, 0.096), (0.036, 0.1), (0, 0.1)], SC(), None, lm, segs=40)
        top = R6.lathe(f"P_tintop{i}", [(0, 0.0995), (0.036, 0.0995), (0.0375, 0.102), (0.036, 0.103), (0.03, 0.1), (0, 0.1005)], SC(), None, alu, segs=40)
        top.parent = body
        P[f"tin{i}"] = (body, 0.0375)
    fills = [("#8e1b10", gold), ("#c57a12", blk), ("#3a4a1a", gold), ("#5a2a14", blk)]
    for i, (fc, lid) in enumerate(fills):
        jar = R6.lathe(f"P_jar{i}", [(0, 0), (0.033, 0), (0.035, 0.006), (0.035, 0.1), (0.03, 0.112), (0.028, 0.118), (0, 0.118)], SC(), None, jarg, segs=40)
        food = R6.lathe(f"P_jarfill{i}", [(0, 0.003), (0.032, 0.003), (0.033, 0.006), (0.033, 0.098), (0, 0.098)], SC(), None,
                        MT.plastic(f"Fill{i}", fc, rough=0.5, bump=0.3, scale=0.3), segs=32)
        lbl = R6.lathe(f"P_jarlbl{i}", [(0.0352, 0.03), (0.0353, 0.03), (0.0353, 0.075), (0.0352, 0.075)], SC(), None, _label_mat(f"JL{i}", "#ece6d8", fc), segs=40)
        cap = R6.lathe(f"P_jarcap{i}", [(0, 0.116), (0.03, 0.116), (0.0305, 0.118), (0.0305, 0.132), (0.029, 0.134), (0, 0.134)], SC(), None, lid, segs=40)
        for o in (food, lbl, cap):
            o.parent = jar
        P[f"jar{i}"] = (jar, 0.0355)
    boxes = [("#e2d7c0", "#8a2a1a"), ("#2d3b52", "#d9cfb8"), ("#b8562a", "#efe7d6")]
    for i, (a, b) in enumerate(boxes):
        bx = L.rounded_box(f"P_box{i}", (0.07, 0.19, 0.27), 0.002, _label_mat(f"BL{i}", a, b), segments=2)
        bx.data.transform(Matrix.Translation((0, 0, 0.135)))
        P[f"box{i}"] = (bx, 0.095)
    for k, (body, r) in P.items():
        body.location = (0, 0, -30)
    return P


def face_row(P, kind, x0, x1, y_front, z, depth=0.3, gap_at=None, rnd=None, rows=None):
    """Front-faced rows of one product along a shelf, a few deep; optional empty slot (the restock target)."""
    body, r = P[kind]
    pitch = 2 * r + 0.006 if not kind.startswith("box") else 0.075
    n = int((x1 - x0) / pitch)
    rows = rows or max(1, int(depth / (2 * r + 0.008 if not kind.startswith("box") else 0.2)))
    slot = None
    for i in range(n):
        x = x0 + pitch / 2 + i * pitch
        if gap_at is not None and i == gap_at:
            slot = Vector((x, y_front + r + 0.004, z)); continue
        for j in range(rows):
            y = y_front + r + 0.004 + j * (2 * r + 0.008 if not kind.startswith("box") else 0.2)
            o = dup(body, loc=(x + (rnd.uniform(-0.002, 0.002) if rnd else 0), y, z), rot=(0, 0, rnd.uniform(-0.25, 0.25) if rnd else 0))
            for ch in body.children:
                c = ch.copy(); SC().objects.link(c); c.parent = o
    return slot


# ================================================================== 04 retail
def gondola(x0, x1, y, h=1.62, depth=0.42, shelves=(0.12, 0.47, 0.82, 1.17), name="Gondola"):
    """Store shelving unit facing -y: back panel, uprights, shelves with price-rail strips."""
    paint = MT.paint(name + "Paint", "#2a2b2d", rough=0.45, coat=0.1, wear=0.2, grime=0.3)
    rail = MT.plastic(name + "Rail", "#d9d4c8", rough=0.5, bump=0)
    w = x1 - x0; cx = (x0 + x1) / 2
    L.box((w, 0.02, h), (cx, y + depth / 2, h / 2), perforated(name + "Back", "#2a2b2d", 0.025), bevel=0.002, name=name + "Back")
    for x in (x0, x1):
        L.box((0.03, depth, h), (x, y, h / 2), paint, bevel=0.002, name=name + "Upright")
    L.box((w, depth, 0.1), (cx, y, 0.05), paint, bevel=0.003, name=name + "Base")
    for z in shelves:
        L.box((w - 0.03, depth - 0.03, 0.018), (cx, y - 0.005, z + 0.1), paint, bevel=0.002, name=name + "Shelf")
        L.box((w - 0.03, 0.006, 0.032), (cx, y - depth / 2 + 0.006, z + 0.1 - 0.004), rail, bevel=0.001, name=name + "PriceRail")
    L.box((w, 0.06, 0.02), (cx, y + depth / 2 - 0.03, h), paint, bevel=0.002, name=name + "Top")
    return [z + 0.109 for z in shelves]


def scene_retail():
    M = MT.robot_set()
    stage(floor_tint="#8a857e", wall_tint="#2f2c29", wall_y=3.2, floor_scale=3.0, rough=0.55)
    P = product_protos(); rnd = random.Random(4)
    # aisle: two gondolas end to end facing the camera
    plan = [["tin0", "tin1", "tin2"], ["jar0", "jar1", "jar2", "jar3"], ["box0", "box1", "box2"], ["tin3", "tin4", "tin0"]]
    target = None
    for g, (x0, x1) in enumerate(((-1.55, -0.3), (-0.3, 0.95))):
        zs = gondola(x0, x1, 0.0, name=f"G{g}")
        for si, z in enumerate(zs):
            kinds = plan[(si + g) % len(plan)]
            seg = (x1 - x0 - 0.04) / len(kinds)
            for k, kind in enumerate(kinds):
                gap = None
                if g == 1 and si == 3 and k == 1:
                    gap = 2
                s = face_row(P, kind, x0 + 0.02 + k * seg, x0 + 0.02 + (k + 1) * seg - 0.01, -0.2, z, depth=0.36, gap_at=gap, rnd=rnd)
                if s is not None:
                    target = (s, kind)
    # top of the gondola: the restock target is on the top shelf, front row
    slot, kind = target
    body, r = P[kind]
    # mobile manipulator in the aisle, placing the missing item
    base_root, top = amr(M, "AMR_R", 0.95, -0.98, math.radians(200))
    arm = R6.Arm("RR", SC(), M, base_loc=top, base_yaw=math.radians(110), scale=0.8)
    item = dup(body, loc=(0, 0, 0))
    for ch in body.children:
        c = ch.copy(); SC().objects.link(c); c.parent = item
    tgt = slot + Vector((0, 0, 0.055 + 0.03 - 0.02 * 0.78))
    best_yaw(arm, tgt, (1, 0, 0), 0.0385 if r < 0.04 else 0.05)
    tcp = arm.j6.matrix_world @ Vector((0.202 - 0.02, 0, 0))
    item.location = tcp - Vector((0, 0, 0.055)); bpy.context.view_layer.update()
    hold([item], arm)
    arm.cables()
    # a crate of stock on the robot deck
    r_, objs = inst("plastic_crate_01", base_root.matrix_world @ Vector((-0.28, 0.12, 0.378)), rot_z=math.radians(170 + 90), scale=0.75)
    desat(objs, sat=0.2, val=0.55)
    # end cap: checkout counter in the background
    inst("CashRegister_01", (-2.4, 1.3, 0.9), rot_z=math.radians(200))
    cm = MT.paint("Counter", "#3a2f27", rough=0.5, wear=0.2, grime=0.3)
    L.box((1.4, 0.6, 0.9), (-2.4, 1.4, 0.45), cm, bevel=0.01, name="Counter")
    inst("potted_plant_01", (1.95, 1.0, 0), rot_z=0.6, scale=0.85)
    # store lighting: linear fixtures + accents
    lin_m = MT.emissive("LinearLED", "#fff1df", 14.0)
    for x in (-1.0, 0.6):
        L.box((1.4, 0.08, 0.03), (x, -0.9, 2.95), lin_m, bevel=0.004, name="Linear")
        L.area("LinearL", (x, -0.9, 2.93), 160, 1.4, "#FFF1DF", target=(x, -0.6, 0.0), size_y=0.12, shape="RECTANGLE")
    setlights(key=((-1.4, -2.6, 2.3), (0.1, 0.0, 1.0), 180, 2.0),
              rim=((1.9, 1.2, 2.8), (0.7, -0.6, 1.0), 650, 40),
              kick=((-2.2, 0.6, 2.2), (-0.4, -0.3, 1.0), 260, 45),
              wash=((0.0, -0.5, 3.4), (0.0, 3.0, 1.2), 140, 80))
    bpy.context.scene.view_settings.exposure = -0.6
    shoot((-1.05, -3.05, 1.55), (0.35, -0.1, 1.0), 32, fstop=4.0, focus=(0.6, -0.5, 1.15))


# ================================================================== 05 hospitality
def scene_hospitality():
    M = MT.robot_set()
    carpet = cloth("Carpet", "#3b3631", sheen=0.25, rough=0.95, fold=0.0, weave=900)
    L.plane((30, 30), (0, 0, 0), carpet, name="Floor")
    L.plane((30, 6), (0, 1.25, 3.0), L.tex_material("Wall", "painted_plaster_wall", scale=1.6, tint="#5b5046"), rot=(R90, 0, 0), name="Wall")
    L.plane((6, 6), (-1.9, 0, 3.0), L.tex_material("Wall2", "painted_plaster_wall", scale=1.6, tint="#4f463e"), rot=(R90, 0, R90), name="Wall2")
    wood = L.tex_material("Walnut", os.path.join(TEX, "benchwood"), scale=(1 / 0.9, 1 / 0.15, 1 / 0.15), box=True, rough_mult=0.7, tint="#5a4434")
    sheet = cloth("Sheet", "#ebe7df", sheen=0.35, rough=0.8, fold=0.45)
    duvet = cloth("Duvet", "#e4ded3", sheen=0.35, rough=0.82, fold=0.6)
    throw = cloth("Throw", "#4c4540", sheen=0.4, rough=0.9, fold=0.5, weave=300)
    uph = cloth("Headboard", "#6b6158", sheen=0.45, rough=0.9, fold=0.1, weave=500)
    towel = cloth("Towel", "#f1eee8", sheen=0.5, rough=0.95, fold=0.3, weave=1400)
    # bed: headboard against the wall, mattress, duvet folded back, pillows, throw
    bx, by, bw, bl = -0.35, 0.15, 1.6, 2.0          # bed spans y from by+... toward -y
    L.box((bw + 0.3, 0.08, 1.15), (bx, 1.2, 0.575), wood, bevel=0.006, name="HeadPanel")
    for k in range(6):
        rb("Channel", ((bw + 0.2) / 6 - 0.012, 0.06, 0.62), (bx - (bw + 0.2) / 2 + (k + 0.5) * (bw + 0.2) / 6, 1.14, 0.78), uph, bevel=0.025, segs=4)
    L.box((bw + 0.06, bl, 0.26), (bx, 1.15 - bl / 2, 0.13), wood, bevel=0.01, name="BedBase")
    mat_ = soft(rb("Mattress", (bw, bl - 0.04, 0.24), (bx, 1.13 - bl / 2, 0.38), sheet, bevel=0.06, segs=5), noise=0.006, size=0.15)
    base_ = bpy.data.objects["BedBase"]
    du = drape("Duvet", (bw + 0.5, bl * 0.72), (bx, 1.1 - bl + bl * 0.36 - 0.06, 0.62), duvet, [mat_, base_], frames=45, thick=0.03)
    soft(du, noise=0.012, size=0.12, subd=1)
    th = drape("Throw", (bw + 0.3, 0.55), (bx, 1.1 - bl + 0.34, 0.7), throw, [mat_, base_, du], frames=40, thick=0.008, res=0.03)
    for k, x in enumerate((-0.38, 0.38)):
        soft(rb("Pillow", (0.68, 0.46, 0.14), (bx + x, 0.92, 0.6), sheet, bevel=0.055, segs=6), noise=0.012, size=0.1).rotation_euler = (math.radians(-12), 0, math.radians(2 - 4 * k))
        soft(rb("PillowF", (0.62, 0.42, 0.13), (bx + x * 0.98, 0.76, 0.57), sheet, bevel=0.05, segs=6), noise=0.01, size=0.1).rotation_euler = (math.radians(-28), 0, math.radians(-3 + 6 * k))
    # nightstand + lamp
    ns = (bx + bw / 2 + 0.38, 1.0)
    inst("WoodenTable_02", (ns[0], ns[1], 0), rot_z=0.3, scale=1.3)
    cer = MT.plastic("Ceramic", "#d9d1c4", rough=0.3, coat=0.4, bump=0)
    R6.lathe("LampBase", [(0, 0), (0.06, 0), (0.075, 0.06), (0.06, 0.16), (0.012, 0.2), (0.008, 0.33), (0, 0.33)], SC(), None, cer, segs=48, loc=(ns[0], ns[1], 0.545))
    shade = cloth("Shade", "#efe6d6", sheen=0.2, rough=0.9, fold=0.0, weave=800)
    p = shade.node_tree.nodes["Principled BSDF"]; MT._set(p, "Transmission Weight", 0.0); MT._set(p, "Subsurface Weight", 0.6); MT._set(p, "Subsurface Radius", (0.4, 0.3, 0.2))
    MT._set(p, "Emission Color", MT.lin("#ffb46a")); MT._set(p, "Emission Strength", 1.6)
    R6.lathe("LampShade", [(0.15, 0.0), (0.152, 0.0), (0.112, 0.2), (0.11, 0.2)], SC(), None, shade, segs=64, loc=(ns[0], ns[1], 0.78))
    pl = bpy.data.lights.new("LampBulb", "POINT"); pl.energy = 30; pl.color = (1.0, 0.68, 0.38); pl.shadow_soft_size = 0.03
    o = bpy.data.objects.new("LampBulb", pl); SC().objects.link(o); o.location = (ns[0], ns[1], 0.88)
    inst("potted_plant_01", (-1.55, 0.85, 0), rot_z=2.2, scale=0.95)
    # robot: mobile base carrying a towel stack, the arm placing a folded towel on the bed
    base_root, top = amr(M, "AMR_H", 1.2, -0.35, math.radians(180))
    trayM = MT.paint("Tray", "#2a2b2d", rough=0.45, wear=0.2, grime=0.3)
    tp = base_root.matrix_world @ Vector((-0.12, 0.0, 0.385))
    tray = rb("Tray", (0.46, 0.4, 0.012), tp, trayM, bevel=0.003); tray.rotation_euler = (0, 0, math.radians(180))
    for k in range(3):
        t = soft(rb("Towel", (0.36, 0.26, 0.055), (0, 0, 0), towel, bevel=0.024, segs=4), noise=0.004, size=0.05)
        t.location = base_root.matrix_world @ Vector((-0.1, -0.02, 0.42 + k * 0.056)); t.rotation_euler = (0, 0, math.radians(180 + rnd_ang(k)))
    arm = R6.Arm("RH", SC(), M, base_loc=base_root.matrix_world @ Vector((0.28, 0.0, 0.378)), base_yaw=math.radians(180), scale=0.72)
    tw = soft(rb("TowelHeld", (0.36, 0.26, 0.055), (0, 0, 0), towel, bevel=0.024, segs=4), noise=0.004, size=0.05)
    tgt = Vector((bx + 0.55, -0.25, 0.68 + 0.055 + 0.1))
    best_yaw(arm, tgt, (1, 0, 0), 0.03)
    tcp = arm.j6.matrix_world @ Vector((0.202 - 0.02, 0, 0))
    fy = arm.j6.matrix_world.to_3x3() @ Vector((0, 1, 0))
    tw.location = tcp - Vector((0, 0, 0.0)); tw.rotation_euler = (0, 0, math.atan2(fy.y, fy.x) + R90)
    bpy.context.view_layer.update(); hold([tw], arm)
    arm.cables()
    # warm room light + cool window spill
    L.area("Window", (-1.85, -0.6, 1.5), 160, 1.6, "#C9D8F2", target=(0.0, -0.2, 0.6), size_y=1.2)
    setlights(key=((0.8, -2.6, 2.4), (0.0, 0.0, 0.6), 140, 2.0, "#FFE7CF"),
              rim=((0.8, 1.0, 2.5), (0.6, -0.8, 0.8), 380, 50),
              fill=((-0.5, -1.0, 2.6), (-0.3, 0.2, 0.4), 40, 1.6))
    bpy.context.scene.view_settings.exposure = -0.55
    shoot((-0.35, -3.1, 1.6), (0.35, 0.05, 0.72), 30, fstop=4.0, focus=(0.6, -0.3, 0.8))


def rnd_ang(k):
    return (-3, 2, -1)[k % 3]


# ================================================================== 06 agriculture
def leaflet_mesh(name, length=0.07, width=0.032, curl=0.012):
    bm = bmesh.new()
    nu, nv = 8, 4
    verts = []
    for i in range(nu + 1):
        u = i / nu
        hw = width / 2 * math.sin(math.pi * min(1.0, u * 1.08)) ** 0.8
        row = []
        for j in range(-nv, nv + 1):
            v = j / nv
            x = u * length; y = v * hw
            z = -curl * (v * v) - 0.4 * curl * u * u
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for i in range(nu):
        for j in range(2 * nv):
            bm.faces.new((verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    return bm


def leaf_material():
    m = bpy.data.materials.new("Leaf"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; Lk = nt.links.new
    p = nt.nodes["Principled BSDF"]
    oi = N("ShaderNodeObjectInfo"); ramp = N("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements; e[0].color = MT.lin("#2c4a1c"); e[1].color = MT.lin("#4f6b26")
    Lk(oi.outputs["Random"], ramp.inputs["Fac"]); Lk(ramp.outputs["Color"], p.inputs["Base Color"])
    MT._set(p, "Roughness", 0.5); MT._set(p, "Subsurface Weight", 0.25); MT._set(p, "Subsurface Radius", (0.3, 0.6, 0.15)); MT._set(p, "Coat Weight", 0.15)
    tc = N("ShaderNodeTexCoord"); vz = N("ShaderNodeTexVoronoi"); vz.inputs["Scale"].default_value = 120; vz.feature = "DISTANCE_TO_EDGE"
    Lk(tc.outputs["Object"], vz.inputs["Vector"])
    b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.2; Lk(vz.outputs["Distance"], b.inputs["Height"]); Lk(b.outputs["Normal"], p.inputs["Normal"])
    return m


def frond(name, mat, rnd):
    """Compound tomato leaf: rachis + 7 leaflets, one mesh."""
    bm = bmesh.new()
    Lr = 0.42
    for k in range(7):
        t = 0.2 + 0.8 * k / 6
        side = 1 if k % 2 == 0 else -1
        lf = leaflet_mesh("lf", length=0.1 + 0.04 * (1 - abs(t - 0.6)), width=0.065, curl=0.016)
        tmp = bpy.data.meshes.new("tmp"); lf.to_mesh(tmp); lf.free()
        ang = side * math.radians(60 + rnd.uniform(-12, 12)) if k < 6 else 0.0
        M_ = Matrix.Translation((t * Lr, 0, -0.06 * t * t)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(rnd.uniform(-0.3, 0.3), 4, "X")
        tmp.transform(M_); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); SC().objects.link(o)
    sol = o.modifiers.new("S", "SOLIDIFY"); sol.thickness = 0.0006
    for f in me.polygons: f.use_smooth = True
    me.materials.append(mat)
    # rachis
    cu = bpy.data.curves.new(name + "_r", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    for bp, t in zip(sp.bezier_points, (0.0, 0.5, 1.0)):
        bp.co = (t * Lr, 0, -0.06 * t * t); bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.bevel_depth = 0.0018; cu.bevel_resolution = 2
    r = bpy.data.objects.new(name + "_r", cu); SC().objects.link(r); r.parent = o
    cu.materials.append(mat)
    return o


def tomato_protos():
    ripe = bpy.data.materials.new("TomatoRipe"); ripe.use_nodes = True; nt = ripe.node_tree; N = nt.nodes.new; Lk = nt.links.new
    p = nt.nodes["Principled BSDF"]
    oi = N("ShaderNodeObjectInfo"); ramp = N("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements; e[0].position = 0.0; e[0].color = MT.lin("#8f150b"); e[1].position = 0.75; e[1].color = MT.lin("#c2300e")
    e3 = ramp.color_ramp.elements.new(0.9); e3.color = MT.lin("#d4561a"); e4 = ramp.color_ramp.elements.new(1.0); e4.color = MT.lin("#7d8a2a")
    Lk(oi.outputs["Random"], ramp.inputs["Fac"]); Lk(ramp.outputs["Color"], p.inputs["Base Color"])
    MT._set(p, "Roughness", 0.22); MT._set(p, "Coat Weight", 0.5); MT._set(p, "Coat Roughness", 0.12)
    MT._set(p, "Subsurface Weight", 0.3); MT._set(p, "Subsurface Radius", (1.0, 0.25, 0.1)); MT._set(p, "Subsurface Scale", 0.006)
    tc = N("ShaderNodeTexCoord"); nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 160
    Lk(tc.outputs["Object"], nz.inputs["Vector"]); b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.05
    Lk(nz.outputs["Fac"], b.inputs["Height"]); Lk(b.outputs["Normal"], p.inputs["Normal"])
    calyx_m = MT.plastic("Calyx", "#3c5a22", rough=0.5, bump=0)
    protos = []
    for k, r in enumerate((0.031, 0.034, 0.037)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=20, radius=r)
        for v in bm.verts:
            a = math.atan2(v.co.y, v.co.x); zn = v.co.z / r
            lobe = 1 + 0.035 * math.cos(5 * a + k) * (1 - abs(zn))
            v.co.x *= lobe; v.co.y *= lobe; v.co.z *= 0.84
            if zn > 0.85:
                v.co.z -= (zn - 0.85) * r * 0.5
        me = bpy.data.meshes.new(f"Tomato{k}"); bm.to_mesh(me); bm.free()
        for f in me.polygons: f.use_smooth = True
        me.materials.append(ripe)
        o = bpy.data.objects.new(f"Tomato{k}", me); SC().objects.link(o)
        # calyx: five sepals + stub
        bm = bmesh.new()
        for i in range(5):
            a = i * 2 * math.pi / 5 + 0.3 * k
            c_ = Vector((0, 0, r * 0.84 - 0.002))
            tip = c_ + Vector((math.cos(a) * 0.022, math.sin(a) * 0.022, -0.004))
            s1 = c_ + Vector((math.cos(a + 0.35) * 0.004, math.sin(a + 0.35) * 0.004, 0.0005))
            s2 = c_ + Vector((math.cos(a - 0.35) * 0.004, math.sin(a - 0.35) * 0.004, 0.0005))
            bm.faces.new((bm.verts.new(c_), bm.verts.new(s1), bm.verts.new(tip), bm.verts.new(s2)))
        cm = bpy.data.meshes.new(f"Calyx{k}"); bm.to_mesh(cm); bm.free(); cm.materials.append(calyx_m)
        co = bpy.data.objects.new(f"Calyx{k}", cm); SC().objects.link(co); co.parent = o
        co.modifiers.new("S", "SOLIDIFY").thickness = 0.0008
        st = cyl(f"Stub{k}", 0.0018, 0.008, (0, 0, r * 0.84 + 0.003), calyx_m, verts=10); st.parent = o
        o.location = (0, 0, -30)
        protos.append((o, r * 0.84))
    return protos


def place_tomato(protos, rnd, loc, rot=None):
    o0, hz = protos[rnd.randrange(len(protos))]
    o = dup(o0, loc=loc, rot=rot or (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 6.28)))
    for ch in o0.children:
        c = ch.copy(); SC().objects.link(c); c.parent = o
    return o, hz


def fill_crate(protos, rnd, c, z0, inner=(0.25, 0.36), layers=2, yaw=0.0):
    out = []
    ca, sa = math.cos(yaw), math.sin(yaw)
    for layer in range(layers):
        nx, ny = 3, 5
        for i in range(nx):
            for j in range(ny):
                lx = (i - (nx - 1) / 2) * inner[0] / nx + rnd.uniform(-0.008, 0.008) + (0.02 if layer else 0)
                ly = (j - (ny - 1) / 2) * inner[1] / ny + rnd.uniform(-0.008, 0.008) + (0.02 if layer else 0)
                if layer and (i == nx - 1 or j == ny - 1):
                    continue
                p = (c[0] + lx * ca - ly * sa, c[1] + lx * sa + ly * ca, z0 + 0.03 + layer * 0.052 + rnd.uniform(-0.004, 0.004))
                out.append(place_tomato(protos, rnd, p)[0])
    return out


def vine(protos, leaf_protos, rnd, x, y, h=2.3, bag=None):
    stem_m = MT.plastic("Stem", "#4a6a2a", rough=0.55, bump=0)
    pts = []
    for k in range(9):
        t = k / 8
        pts.append(Vector((x + 0.04 * math.sin(t * 7 + x * 3), y + 0.03 * math.cos(t * 5 + x), 0.32 + t * (h - 0.32))))
    cu = bpy.data.curves.new("Vine", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.bevel_depth = 0.007; cu.bevel_resolution = 3; cu.materials.append(stem_m)
    o = bpy.data.objects.new("Vine", cu); SC().objects.link(o)
    # support string to the overhead wire
    sm = MT.plastic("String", "#d7d2c4", rough=0.8, bump=0)
    s = cyl("String", 0.0012, h + 0.6 - 0.3, (x, y, 0.3 + (h + 0.3) / 2), sm, verts=8)
    # leaves
    for k in range(22):
        t = 0.1 + 0.88 * k / 21
        p = pts[0].lerp(pts[-1], t)
        f0 = leaf_protos[rnd.randrange(len(leaf_protos))]
        f = dup(f0, loc=p, rot=(rnd.uniform(-0.2, 0.2), math.radians(rnd.uniform(10, 40)), k * 2.4 + rnd.uniform(-0.3, 0.3)))
        f.scale = (rnd.uniform(0.8, 1.15),) * 3
        for ch in f0.children:
            c = ch.copy(); SC().objects.link(c); c.parent = f
    # trusses: lower ones ripe, upper ones green-ish (random ramp does the variation)
    for k, t in enumerate((0.22, 0.38, 0.55)):
        p = pts[0].lerp(pts[-1], t)
        a = rnd.uniform(0, 6.28)
        for i in range(5):
            q = p + Vector((math.cos(a) * (0.05 + 0.02 * i), math.sin(a) * (0.05 + 0.02 * i), -0.06 - 0.025 * i + rnd.uniform(-0.01, 0.01)))
            place_tomato(protos, rnd, q)
    if bag:
        L.box((0.9, 0.2, 0.12), (x, y, 0.3), bag, bevel=0.03, name="GrowBag")


def scene_agriculture():
    M = MT.robot_set()
    stage(floor_tint="#6a645c", wall_tint="#2e2b27", wall_y=6.5)
    rnd = random.Random(9)
    protos = tomato_protos()
    lm = leaf_material()
    leaf_protos = [frond(f"Frond{k}", lm, rnd) for k in range(3)]
    for f in leaf_protos:
        f.location = (0, 0, -30)
    bag = MT.plastic("GrowBag", "#2a2b2c", rough=0.6, bump=0.3)
    gutter = MT.metal("Gutter", "#a9abad", rough=0.3)
    # two rows of vines receding along +y, grow-bag gutters and heating pipes
    for row_x in (-1.15, 1.35):
        L.box((0.32, 7.0, 0.06), (row_x, 3.0, 0.22), gutter, bevel=0.004, name="Gutter")
        for s in (-1, 1):
            cyl("HeatPipe", 0.026, 7.0, (row_x + s * 0.34, 3.0, 0.1), MT.metal("Pipe", "#b9bbbd", rough=0.25), rot=(R90, 0, 0), verts=24)
        y = 0.4
        while y < 6.2:
            vine(protos, leaf_protos, rnd, row_x + rnd.uniform(-0.04, 0.04), y, h=rnd.uniform(2.1, 2.4), bag=bag if abs((y - 0.4) % 0.9) < 0.01 else None)
            y += 0.32
        cyl("Wire", 0.0015, 7.0, (row_x, 3.0, 2.75), gutter, rot=(R90, 0, 0), verts=8)
    # harvest trolley with crates in the aisle
    frame = MT.metal("Trolley", "#b4b6b8", rough=0.3)
    L.box((0.9, 0.6, 0.03), (0.15, 1.15, 0.62), frame, bevel=0.003, name="TrolleyDeck")
    for sx in (-1, 1):
        for sy in (-1, 1):
            L.box((0.03, 0.03, 0.6), (0.15 + sx * 0.42, 1.15 + sy * 0.27, 0.32), frame, bevel=0.002, name="TrolleyLeg")
            cyl("Caster", 0.05, 0.03, (0.15 + sx * 0.42, 1.15 + sy * 0.27, 0.05), M["rubber"], rot=(0, R90, 0), verts=24)
    crates = []
    for k, (cx_, cy_) in enumerate(((-0.08, 1.15), (0.38, 1.15))):
        r, objs = inst("plastic_crate_01", (cx_, cy_, 0.635), rot_z=math.radians(rnd.uniform(-2, 2)))
        crates.append((cx_, cy_))
    desat(_PROTO["plastic_crate_01"][1], sat=0.25, val=0.5)
    for (cx_, cy_) in crates:
        fill_crate(protos, rnd, (cx_, cy_), 0.635, layers=2 if cx_ < 0 else 1)
    # mobile manipulator picking from the left row, a tomato in the gripper headed for the crate
    base_root, top = amr(M, "AMR_A", 0.8, 0.4, math.radians(150))
    arm = R6.Arm("RG", SC(), M, base_loc=top, base_yaw=math.radians(150 + 20), scale=0.8)
    held, hz = place_tomato(protos, rnd, (0, 0, 0), rot=(0, 0, 0))
    tgt = Vector((0.38, 1.15, 0.635 + 0.27 + 0.12))
    best_yaw(arm, tgt, (0, 1, 0), 0.028)
    tcp = arm.j6.matrix_world @ Vector((0.202 - 0.02, 0, 0))
    held.location = tcp - Vector((0, 0, 0.012)); bpy.context.view_layer.update()
    hold([held], arm)
    arm.cables()
    # sodium-orange grow lights overhead along both rows
    for row_x in (-1.15, 1.35):
        for y in (0.6, 2.4, 4.2, 6.0):
            L.box((0.18, 0.45, 0.08), (row_x + 0.6 * (1 if row_x < 0 else -1), y, 3.05), MT.paint("Fixture", "#2b2c2e", rough=0.5), bevel=0.01, name="GrowFixture")
            L.box((0.14, 0.4, 0.01), (row_x + 0.6 * (1 if row_x < 0 else -1), y, 3.005), MT.emissive("Sodium", "#ff8a2a", 5.0), bevel=0.002, name="SodiumGlow")
            L.spot("Sodium", (row_x + 0.6 * (1 if row_x < 0 else -1), y, 2.98), 480, 95, (row_x, y, 0.8), "#FF9A45", blend=1.0, radius=0.15)
    setlights(key=((-1.0, -2.8, 2.4), (0.2, 0.0, 1.0), 200, 2.0, "#F4F7FF"),
              rim=((0.4, 2.4, 3.0), (0.3, -0.4, 1.0), 600, 40),
              kick=((2.4, -0.2, 2.0), (0.4, -0.4, 1.0), 220, 45))
    shoot((-0.75, -2.2, 1.6), (0.55, 0.85, 0.95), 30, fstop=4.0, focus=(0.5, 0.9, 1.0))


# ================================================================== run
def render_env(key, w=1600, spp=96, out_dir=None):
    h = int(round(w * 11 / 16))
    _PROTO.clear()
    setup(w, h, spp)
    world(strength=0.16, rot=40)
    globals()["scene_" + key]()
    sc = bpy.context.scene
    sc.render.use_persistent_data = False
    out_dir = out_dir or os.path.join(WEB, "env")
    ext = ".webp" if sc.render.image_settings.file_format == "WEBP" else ".png"
    out = os.path.join(out_dir, key + ext)
    if out_dir.endswith(".png"):
        sc.render.image_settings.file_format = "PNG"; out = out_dir.replace("{k}", key)
    if os.environ.get("PREVIEW"):
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
        sc.display.shading.show_shadows = True; sc.display.shading.show_cavity = True
        sc.view_settings.view_transform = "Standard"
        sc.render.image_settings.file_format = "PNG"; out = out.rsplit(".", 1)[0] + ".png"
    t0 = time.time()
    for attempt in range(4):               # shared GPU: wait and retry on Metal out-of-memory
        try:
            L.render(out); break
        except RuntimeError as e:
            print("RETRY", key, attempt, str(e)[:80], flush=True); time.sleep(30)
    print("RENDER_TIME", round(time.time() - t0, 1), out)


if __name__ == "__main__":
    key = EARGV[0] if EARGV else "manufacturing"
    w = int(EARGV[1]) if len(EARGV) > 1 else 1600
    spp = int(EARGV[2]) if len(EARGV) > 2 else 96
    out = EARGV[3] if len(EARGV) > 3 else None
    for k in (KEYS if key == "all" else key.split(",")):
        render_env(k, w, spp, out)
    print("DONE envs")
