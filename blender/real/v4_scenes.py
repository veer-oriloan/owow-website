"""V4 "Night Shift" — detailed renders (MakeHuman technician, Poly Haven props, posable robot).

Usage:
  Blender -b --factory-startup -P blender/real/v4_scenes.py -- <job> [opts]
jobs:
  still <human|robot> <t> <out.png> [width] [samples]   one hero frame for look-dev
  hero  <human|robot> [first] [last]                     hero film frames -> web/public/renders/hero/<who>_NN.webp
  pov                                                    head-camera view  -> pov.webp + pov.json
  hand                                                   macro of the gripping hand -> hand.webp + hand.json
"""
import sys, os, math, random, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mh_lib as L
import mats as MT
import robot6 as R6
import bpy
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

WEB = "/Users/veer/OWOW/web/public/renders"
TEX = os.path.join(HERE, "tex")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
JOB = argv[0] if argv else "still"
WHO = argv[1] if len(argv) > 1 else "human"
N_HERO = 48
R90 = math.pi / 2


# ------------------------------------------------------------------ render setup
def setup(w, h, samples):
    sc = L.reset_scene(w, h / w, samples)
    sc.render.resolution_y = h
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    try:
        sc.view_settings.look = "None"
    except Exception:
        pass
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.max_bounces = 8
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 24
    sc.render.image_settings.file_format = "WEBP"
    sc.render.image_settings.quality = 84
    sc.cycles.use_auto_tile = True; sc.cycles.tile_size = 1024     # smaller GPU working set (shared machine)
    return sc


def world(strength=0.16, rot=40, bg="#0c0c0b"):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; Lk = nt.links.new
    out = N("ShaderNodeOutputWorld")
    env = N("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(L.PH, "hdri", "studio_small_09_2k.exr"))
    mp = N("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    tc = N("ShaderNodeTexCoord"); Lk(tc.outputs["Generated"], mp.inputs["Vector"]); Lk(mp.outputs["Vector"], env.inputs["Vector"])
    bg1 = N("ShaderNodeBackground"); bg1.inputs["Strength"].default_value = strength; Lk(env.outputs["Color"], bg1.inputs["Color"])
    bg2 = N("ShaderNodeBackground"); bg2.inputs["Color"].default_value = MT.lin(bg); bg2.inputs["Strength"].default_value = 1.0
    lp = N("ShaderNodeLightPath"); ms = N("ShaderNodeMixShader")
    Lk(lp.outputs["Is Camera Ray"], ms.inputs["Fac"]); Lk(bg1.outputs[0], ms.inputs[1]); Lk(bg2.outputs[0], ms.inputs[2])
    Lk(ms.outputs[0], out.inputs["Surface"])


def drop(root, objs, z):
    """Move a prop root so its lowest evaluated vertex sits at height z (works for rigged props too)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); zmin = 1e9
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        mw = o.matrix_world
        for v in me.vertices:
            zmin = min(zmin, (mw @ v.co).z)
        ev.to_mesh_clear()
    if zmin < 1e8:
        root.location.z += z - zmin
    bpy.context.view_layer.update()


def desat(objs, sat=0.15, val=0.6):
    """Mute a prop's colour (e.g. red crates -> graphite) by inserting Hue/Sat after its base colour."""
    done = set()
    for o in objs:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes or m.name in done:
                continue
            done.add(m.name)
            nt = m.node_tree; p = nt.nodes.get("Principled BSDF")
            if not p or not p.inputs["Base Color"].links:
                continue
            src = p.inputs["Base Color"].links[0].from_socket
            hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
            nt.links.new(src, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], p.inputs["Base Color"])


def tag(objs, group):
    for o in objs:
        o["grp"] = group


def new_objs(before):
    return [o for o in bpy.data.objects if o not in before]


# ------------------------------------------------------------------ the bay
def shelf_surfaces(x, y, z_top=2.3):
    dg = bpy.context.evaluated_depsgraph_get(); out = []; z = z_top
    while z > 0.05:
        hit, loc, nor, idx, obj, mat = bpy.context.scene.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)))
        if not hit or loc.z < 0.05:
            break
        if nor.z > 0.7:
            out.append(loc.z)
        z = loc.z - 0.04
    return out


def bay():
    L.plane((40, 40), (0, 0, 0), L.tex_material("Floor", "concrete_floor_worn_001", scale=2.2, rough_mult=0.95, tint="#7b766f"), name="Floor")
    L.plane((40, 9), (0, 4.6, 4.5), L.tex_material("Wall", "painted_plaster_wall", scale=1.6, tint="#45413c"), rot=(R90, 0, 0), name="Wall")
    # racking along the back, out of focus
    random.seed(7)
    XS = (0.55, 1.15, 1.75, 2.35, -2.9)
    for x in XS:
        root, objs = L.prop("steel_frame_shelves_02", (x, 3.1, 0), rot_z=0)
    bpy.context.view_layer.update()
    for x in XS:
        for z in shelf_surfaces(x, 3.1)[:5]:
            k = random.random()
            if k < 0.45:
                desat(L.prop("plastic_crate_01", (x, 3.1, z), rot_z=math.radians(random.uniform(-4, 4)), scale=0.95)[1])
            elif k < 0.85:
                L.prop("cardboard_box_01", (x + random.uniform(-0.04, 0.04), 3.1, z), rot_z=math.radians(90 + random.uniform(-6, 6)), scale=0.62)
    # stacked crates on the floor
    for i, (x, y, r) in enumerate(((3.05, 2.6, 8), (3.08, 2.62, -4), (-0.2, 2.75, 20))):
        desat(L.prop("plastic_crate_01", (x, y, 0.0 if i != 1 else 0.265), rot_z=math.radians(r))[1])
    # distant hanging lamps: small warm glints in the dark
    for x, y, zz in ((-2.2, 2.4, 3.0), (2.4, 2.0, 3.1)):
        root, objs = L.prop("hanging_industrial_lamp", (x, y, zz + 1.34))
        p = bpy.data.lights.new("FarBulb", "POINT"); p.energy = 25; p.color = (1.0, 0.78, 0.55); p.shadow_soft_size = 0.04
        o = bpy.data.objects.new("FarBulb", p); bpy.context.scene.collection.objects.link(o); o.location = (x, y, zz + 0.05)


def perforated(name, base="#2b2d30", hole=0.025):
    m = MT.paint(name, base, rough=0.55, coat=0.0, wear=0.25, grime=0.35)
    nt = m.node_tree; N = nt.nodes.new; Lk = nt.links.new; p = nt.nodes["Principled BSDF"]
    tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Object"], sep.inputs[0])
    def op(o, a, b=None, v=None):
        n = N("ShaderNodeMath"); n.operation = o
        Lk(a, n.inputs[0])
        if b is not None: Lk(b, n.inputs[1])
        elif v is not None: n.inputs[1].default_value = v
        return n.outputs[0]
    sx = op("FRACT", op("MULTIPLY", sep.outputs["X"], v=1 / hole)); sz = op("FRACT", op("MULTIPLY", sep.outputs["Z"], v=1 / hole))
    dx = op("SUBTRACT", sx, v=0.5); dz = op("SUBTRACT", sz, v=0.5)
    r = op("SQRT", op("ADD", op("MULTIPLY", dx, dx), op("MULTIPLY", dz, dz)))
    holef = op("LESS_THAN", r, v=0.2)
    # darken holes on top of the painted colour
    bc = p.inputs["Base Color"].links[0].from_socket
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; Lk(holef, mx.inputs["Factor"]); Lk(bc, mx.inputs[6]); mx.inputs[7].default_value = MT.lin("#050505")
    Lk(mx.outputs[2], p.inputs["Base Color"])
    b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.8; b.invert = True
    Lk(holef, b.inputs["Height"]); Lk(b.outputs["Normal"], p.inputs["Normal"])
    return m


def plank_wood(name, folder, plank=0.09, length=0.95, tint="#a99f92"):
    """Butcher-block top from a non-tiling wood strip: every block gets its own random section of the
    texture's clean region (staggered joints, no repeating checkerboard). Planks run along object X."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; Lk = nt.links.new
    p = nt.nodes["Principled BSDF"]
    def op(o, a, b=None, v=None):
        n = N("ShaderNodeMath"); n.operation = o
        Lk(a, n.inputs[0])
        if b is not None: Lk(b, n.inputs[1])
        elif v is not None: n.inputs[1].default_value = v
        return n.outputs[0]
    tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Object"], sep.inputs[0])
    py = op("DIVIDE", sep.outputs["Y"], v=plank); pid = op("FLOOR", py); fr = op("FRACT", py)
    w1 = N("ShaderNodeTexWhiteNoise"); w1.noise_dimensions = "1D"; Lk(pid, w1.inputs["W"])
    # only the clean right part of the strip (u 0.47-0.90) is used: the left half carries dark block joints.
    U0, UW = 0.47, 0.43
    seg = op("ADD", op("DIVIDE", sep.outputs["X"], v=length * UW), op("MULTIPLY", w1.outputs["Value"], v=7.0))
    sid = op("FLOOR", seg); sfr = op("FRACT", seg)
    key = op("ADD", op("MULTIPLY", pid, v=7.13), op("MULTIPLY", sid, v=1.37))
    w2 = N("ShaderNodeTexWhiteNoise"); w2.noise_dimensions = "1D"; Lk(key, w2.inputs["W"])
    w3 = N("ShaderNodeTexWhiteNoise"); w3.noise_dimensions = "1D"; Lk(op("ADD", key, v=31.7), w3.inputs["W"])
    u = op("ADD", op("MULTIPLY", sfr, v=UW), v=U0)
    half = op("MULTIPLY", op("GREATER_THAN", w2.outputs["Value"], v=0.5), v=0.53)
    vv = op("ADD", op("ADD", op("MULTIPLY", fr, v=0.36), op("MULTIPLY", w3.outputs["Value"], v=0.05)), op("ADD", half, v=0.035))
    cv = N("ShaderNodeCombineXYZ"); Lk(u, cv.inputs["X"]); Lk(vv, cv.inputs["Y"])
    files = {k: os.path.join(folder, f) for f in os.listdir(folder) for k in ("diff", "arm", "nor_gl") if k in f}
    def img(k, cs):
        n = N("ShaderNodeTexImage"); n.image = bpy.data.images.load(files[k], check_existing=True); n.image.colorspace_settings.name = cs
        n.interpolation = "Cubic"; Lk(cv.outputs[0], n.inputs["Vector"]); return n
    dif = img("diff", "sRGB")
    tintc = N("ShaderNodeMix"); tintc.data_type = "RGBA"; tintc.blend_type = "MULTIPLY"; tintc.inputs["Factor"].default_value = 1.0
    tintc.inputs[7].default_value = MT.lin(tint); Lk(dif.outputs["Color"], tintc.inputs[6])
    # per-plank tone variation
    tone = N("ShaderNodeMapRange"); tone.inputs["To Min"].default_value = 0.9; tone.inputs["To Max"].default_value = 1.06
    Lk(w3.outputs["Value"], tone.inputs["Value"])
    tc3 = N("ShaderNodeCombineColor"); [Lk(tone.outputs[0], tc3.inputs[i]) for i in range(3)]
    tv = N("ShaderNodeMix"); tv.data_type = "RGBA"; tv.blend_type = "MULTIPLY"; tv.inputs["Factor"].default_value = 1.0
    Lk(tintc.outputs[2], tv.inputs[6]); Lk(tc3.outputs[0], tv.inputs[7]); Lk(tv.outputs[2], p.inputs["Base Color"])
    arm = img("arm", "Non-Color"); sp = N("ShaderNodeSeparateColor"); Lk(arm.outputs["Color"], sp.inputs["Color"])
    Lk(op("MULTIPLY", sp.outputs["Green"], v=0.8), p.inputs["Roughness"])
    nn = img("nor_gl", "Non-Color"); nm = N("ShaderNodeNormalMap"); Lk(nn.outputs["Color"], nm.inputs["Color"]); Lk(nm.outputs["Normal"], p.inputs["Normal"])
    MT._set(p, "Coat Weight", 0.12); MT._set(p, "Coat Roughness", 0.3)
    return m


def workbench(cx=0.0, cy=-0.55, length=1.7, depth=0.72, top_z=0.92):
    frame = MT.paint("BenchFrame", "#2f3134", rough=0.55, coat=0.05, wear=0.55, grime=0.6, metal_under="#8a8984")
    wood = plank_wood("BenchTop", os.path.join(TEX, "benchwood"))
    steel = MT.metal("BenchSteel", "#9a9994", rough=0.3)
    black = MT.plastic("Black", "#151515", rough=0.6)
    alu = MT.metal("HandleAlu", "#c6c8ca", rough=0.22, aniso=0.4)
    label = MT.plastic("LabelCard", "#e7e1d4", rough=0.7, bump=0)
    x0, x1 = cx - length / 2, cx + length / 2
    y0, y1 = cy - depth / 2, cy + depth / 2
    top = L.box((length, depth, 0.045), (cx, cy, top_z - 0.0225), wood, bevel=0.003, name="BenchTop")
    desat([top], sat=0.72, val=0.72)
    for yy in (y0 - 0.003, y1 + 0.003):
        L.box((length + 0.006, 0.006, 0.052), (cx, yy, top_z - 0.026), steel, bevel=0.001, name="BenchTrim")
    leg_h = top_z - 0.045
    for x in (x0 + 0.05, x1 - 0.05):
        for y in (y0 + 0.05, y1 - 0.05):
            L.box((0.05, 0.05, leg_h - 0.04), (x, y, 0.04 + (leg_h - 0.04) / 2), frame, bevel=0.004, name="BenchLeg")
            L.cylinder("Leveler", 0.026, 0.012, black).location = (x, y, 0.006)
            L.cylinder("LevelerThread", 0.007, 0.03, steel).location = (x, y, 0.025)
        L.box((0.04, depth - 0.1, 0.04), (x, cy, 0.2), frame, bevel=0.003, name="BenchRail")
        L.box((0.04, depth - 0.1, 0.06), (x, cy, top_z - 0.09), frame, bevel=0.003, name="BenchRail")
    for y in (y0 + 0.05, y1 - 0.05):
        L.box((length - 0.1, 0.04, 0.07), (cx, y, top_z - 0.085), frame, bevel=0.003, name="BenchApron")
    L.box((length - 0.14, depth - 0.12, 0.016), (cx, cy, 0.23), frame, bevel=0.002, name="BenchShelf")
    # drawer unit under the right-hand end (camera side is -y)
    dx0, dx1 = x1 - 0.58, x1 - 0.1
    L.box((dx1 - dx0, depth - 0.14, top_z - 0.31), ((dx0 + dx1) / 2, cy + 0.01, 0.24 + (top_z - 0.31) / 2), frame, bevel=0.004, name="DrawerUnit")
    hz = [0.3, 0.47, 0.66]
    for i, z in enumerate(hz):
        hh = (0.15, 0.17, 0.18)[i]
        L.box((dx1 - dx0 - 0.03, 0.02, hh), ((dx0 + dx1) / 2, y1 - 0.06, z + hh / 2), frame, bevel=0.003, name="Drawer")
        L.box((0.24, 0.022, 0.016), ((dx0 + dx1) / 2, y1 - 0.04, z + hh - 0.035), alu, bevel=0.004, name="DrawerHandle")
        L.box((0.07, 0.004, 0.03), ((dx0 + dx1) / 2 - 0.17, y1 - 0.049, z + hh - 0.04), label, bevel=0.0, name="DrawerLabel")
    # vice and toolbox
    L.prop("bench_vice_01", (x0 + 0.16, cy + 0.02, top_z), rot_z=math.radians(90))   # rigged: frame bottom == root
    r, objs = L.prop("metal_toolbox", (x0 + 0.42, cy - 0.02, 0.24), rot_z=math.radians(4))
    drop(r, objs, 0.238)
    # loose tools
    L.prop("screwdrivers_02", (cx - 0.5, cy - 0.12, top_z + 0.014), rot_z=math.radians(-62))
    L.prop("pliers", (cx + 0.55, cy + 0.12, top_z + 0.009), rot=(R90, 0, math.radians(30)))
    L.prop("cross_pein_hammer", (cx - 0.42, cy + 0.14, top_z + 0.012), rot=(R90, 0, math.radians(-70)))
    return top_z


# ------------------------------------------------------------------ gearbox
def gearbox(c, top_z):
    """Cast reducer on the bench. Returns dict with the housing, cover parts and bolt positions."""
    cast = MT.paint("GearboxCast", "#36404a", rough=0.5, coat=0.08, wear=0.7, grime=0.75, metal_under="#9b9a95")
    steel = MT.metal("ShaftSteel", "#b7b6b2", rough=0.18, aniso=0.6)
    black = MT.metal("Oxide", "#202021", rough=0.4)
    plate = MT.metal("PlateAlu", "#c9c7c2", rough=0.35)
    engr = MT.plastic("Engrave", "#2a2a2a", rough=0.6, bump=0)
    glass_amber = MT.emissive("OilGlass", "#c27a1c", 0.4, base="#4a2a08")
    cx, cy = c
    W, D, H = 0.25, 0.2, 0.16
    z0 = top_z
    col = []
    def add(o, nm=None):
        if nm: o.name = nm
        col.append(o); return o
    add(L.box((W + 0.08, D + 0.04, 0.022), (cx, cy, z0 + 0.011), cast, bevel=0.004), "GbFeet")
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = add(L.cylinder("GbFootBolt", 0.011, 0.012, black, verts=6)); b.location = (cx + sx * (W / 2 + 0.025), cy + sy * (D / 2 - 0.01), z0 + 0.028)
    housing = add(L.box((W, D, H), (cx, cy, z0 + 0.022 + H / 2), cast, bevel=0.022), "gearbox")
    for i in range(5):
        for sy in (-1, 1):
            add(L.box((0.008, 0.016, H - 0.03), (cx - W / 2 + 0.05 + i * 0.038, cy + sy * (D / 2 + 0.006), z0 + 0.022 + H / 2), cast, bevel=0.003), "GbRib")
    # input shaft (-x) and output flange (+x)
    zc = z0 + 0.022 + H * 0.5
    a = add(R6.lathe("GbInCap", [(0, 0), (0.055, 0), (0.055, 0.016), (0.045, 0.02), (0.03, 0.026), (0, 0.026)], bpy.context.scene.collection, None, cast, segs=48,
                     loc=(cx - W / 2, cy, zc), rot=(0, -R90, 0)))
    add(R6.lathe("GbShaft", [(0, 0), (0.017, 0), (0.017, 0.11), (0.015, 0.113), (0, 0.113)], bpy.context.scene.collection, None, steel, segs=32,
                 loc=(cx - W / 2 - 0.02, cy, zc), rot=(0, -R90, 0)))
    add(L.box((0.06, 0.006, 0.005), (cx - W / 2 - 0.1, cy, zc + 0.0165), black, bevel=0.0), "GbKey")
    add(R6.lathe("GbOutFlange", [(0, 0), (0.075, 0), (0.075, 0.018), (0.05, 0.024), (0.05, 0.05), (0.03, 0.05), (0.03, 0.03), (0, 0.03)],
                 bpy.context.scene.collection, None, cast, segs=56, loc=(cx + W / 2, cy, zc), rot=(0, R90, 0)))
    for i in range(6):
        ang = math.radians(30 + 60 * i)
        b = add(L.cylinder("GbFlBolt", 0.008, 0.01, black, verts=6)); b.rotation_euler = (0, R90, 0)
        b.location = (cx + W / 2 + 0.023, cy + math.cos(ang) * 0.06, zc + math.sin(ang) * 0.06)
    # oil sight glass + name plate on the camera face (-y)
    sg = add(R6.lathe("GbSight", [(0, 0), (0.022, 0), (0.022, 0.006), (0.016, 0.008), (0, 0.008)], bpy.context.scene.collection, None, steel, segs=32,
                      loc=(cx + 0.07, cy - D / 2, zc - 0.025), rot=(R90, 0, 0)))
    g = add(L.cylinder("GbSightGlass", 0.014, 0.004, glass_amber, verts=32)); g.rotation_euler = (R90, 0, 0); g.location = (cx + 0.07, cy - D / 2 - 0.008, zc - 0.025)
    add(L.box((0.09, 0.003, 0.05), (cx - 0.05, cy - D / 2 - 0.0015, zc + 0.01), plate, bevel=0.001), "GbPlate")
    for k in range(4):
        add(L.box((0.06 - (k % 2) * 0.02, 0.0008, 0.003), (cx - 0.055 - (k % 2) * 0.01, cy - D / 2 - 0.0032, zc + 0.024 - k * 0.009), engr, bevel=0), "GbPlateText")
    for sx in (-1, 1):
        for sz in (-1, 1):
            r_ = add(L.cylinder("GbRivet", 0.0025, 0.002, steel, verts=12)); r_.rotation_euler = (R90, 0, 0)
            r_.location = (cx - 0.05 + sx * 0.04, cy - D / 2 - 0.003, zc + 0.01 + sz * 0.02)
    # top inspection cover with six bolts — the part being serviced
    cz = z0 + 0.022 + H
    cover_root = bpy.data.objects.new("CoverRoot", None); bpy.context.scene.collection.objects.link(cover_root); cover_root.location = (cx, cy, cz)
    cov = L.box((0.2, 0.15, 0.014), (cx, cy, cz + 0.007), cast, bevel=0.004); cov.name = "GbCover"
    br = L.cylinder("GbBreather", 0.011, 0.02, black, verts=6); br.location = (cx + 0.05, cy + 0.03, cz + 0.024)
    eye = R6.lathe("GbEye", [(0, 0), (0.012, 0), (0.012, 0.012), (0, 0.012)], bpy.context.scene.collection, None, steel, segs=24, loc=(cx - 0.04, cy + 0.02, cz + 0.014))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.018, minor_radius=0.0055, location=(cx - 0.04, cy + 0.02, cz + 0.044), rotation=(R90, 0, 0))
    ring = bpy.context.active_object; ring.name = "GbEyeRing"; L.give(ring, steel)
    for o in (cov, br, eye, ring):
        L.parent_keep([o], cover_root); col.append(o)
    bolts = []
    for i, (bx, by) in enumerate(((-0.085, -0.06), (0.0, -0.06), (0.085, -0.06), (-0.085, 0.06), (0.0, 0.06), (0.085, 0.06))):
        p = Vector((cx + bx, cy + by, cz + 0.014))
        h = R6.hexbolt(f"GbCoverBolt{i}", 0.017, bpy.context.scene.collection, None, black, loc=p, mat_w=steel)
        bolts.append((p, [h, bpy.data.objects.get(f"GbCoverBolt{i}_w")]))
    return {"housing": housing, "center": Vector((cx, cy, z0 + 0.022 + H / 2)), "cover": cover_root, "bolts": bolts, "top": cz + 0.014, "objs": col}


def parts_tray(c, top_z, n_bolts=0):
    tray = MT.paint("TrayPaint", "#2a2b2d", rough=0.5, wear=0.4, grime=0.5)
    black = MT.metal("Oxide2", "#202021", rough=0.4); steel = MT.metal("NutSteel", "#a9a8a4", rough=0.3)
    x, y = c
    L.box((0.18, 0.12, 0.004), (x, y, top_z + 0.002), tray, bevel=0.001, name="Tray")
    for sx, sy, w_, d_ in ((-1, 0, 0.004, 0.12), (1, 0, 0.004, 0.12), (0, -1, 0.18, 0.004), (0, 1, 0.18, 0.004)):
        L.box((w_, d_, 0.03), (x + sx * 0.088, y + sy * 0.058, top_z + 0.015), tray, bevel=0.001, name="TrayWall")
    random.seed(5)
    for i in range(7):
        o = L.cylinder("TrayNut", 0.008, 0.007, steel, verts=6); o.location = (x - 0.05 + (i % 4) * 0.032 + random.uniform(-0.006, 0.006), y - 0.025 + (i // 4) * 0.04, top_z + 0.008)
        o.rotation_euler.z = random.uniform(0, 1)
    for i in range(n_bolts):
        R6.hexbolt(f"TrayBolt{i}", 0.017, bpy.context.scene.collection, None, black,
                   loc=(x - 0.04 + (i % 3) * 0.04, y + 0.02 - (i // 3) * 0.035, top_z + 0.004), rot=(R90 * (0.95 + 0.1 * (i % 2)), 0, random.uniform(0, 3)))


def wrench_on(bolt, direction, lift=0.0):
    """Poly Haven combination wrench lying flat, ring end around `bolt`, handle along `direction` (xy)."""
    before = set(bpy.data.objects)
    root, objs = L.prop("combination_wrench", (0, 0, 0))
    bpy.context.view_layer.update()
    # find which end is the closed ring: the open end has no geometry on the centre line at its tip
    vs = []
    for o in objs:
        if o.type == "MESH":
            vs += [o.matrix_world @ v.co for v in o.data.vertices]
    ys = [v.y for v in vs]; ymin, ymax = min(ys), max(ys)
    def solid_tip(sign):
        tip = ymax if sign > 0 else ymin
        return any(abs(v.y - tip) < 0.006 and abs(v.x) < 0.004 for v in vs)
    ring_sign = 1 if solid_tip(1) and not solid_tip(-1) else -1
    zs = [v.z for v in vs]; zmid = (min(zs) + max(zs)) / 2
    ring_y = (ymax if ring_sign > 0 else ymin) - ring_sign * 0.026      # ring centre ~ 26 mm in from the tip
    d = Vector((direction[0], direction[1], 0)).normalized()
    yaw = math.atan2(d.y, d.x) - math.atan2(-ring_sign, 0)
    for o in objs:
        if o.parent == root:
            o.location -= Vector((0, ring_y, zmid))
    root.rotation_euler = (0, 0, yaw)
    root.location = Vector(bolt) + Vector((0, 0, lift))
    bpy.context.view_layer.update()
    handle_end = root.matrix_world @ Vector((0, -ring_sign * 0.27, 0))
    jaw = root.matrix_world @ Vector((0, -ring_sign * (ymax - ymin - 0.04), 0))
    for o in new_objs(before):
        o["grp"] = "human"
    return root, handle_end, jaw


# ------------------------------------------------------------------ technician
def fingers(rig, side, curl=30, thumb=15, spread=0.0):
    for f in range(2, 6):
        for k in (1, 2, 3):
            b = f"finger{f}-{k}.{side}"
            if b in rig.pose.bones:
                L.rot(rig, b, x=curl * (0.75 if k == 1 else 1.0), z=spread * (f - 3.5) * (1 if k == 1 else 0))
    for k in (1, 2, 3):
        b = f"finger1-{k}.{side}"
        if b in rig.pose.bones:
            L.rot(rig, b, x=thumb)


def child(rig, suffix):
    for o in bpy.data.objects:
        if o.name.startswith(rig.name + ".") and suffix in o.name:
            return o


def swap_texture(rig, cloth_key, image_path):
    img = bpy.data.images.load(image_path, check_existing=True)
    for o in bpy.data.objects:
        if o.name.startswith(rig.name + ".") and cloth_key in o.name:
            for slot in o.material_slots:
                if slot.material and slot.material.use_nodes:
                    for n in slot.material.node_tree.nodes:
                        if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower():
                            n.image = img


HAND_GROUPS = ("wrist", "metacarpal", "finger")
ARM_GROUPS = ("lowerarm", "upperarm")


def shell(body, name, groups, offset, thick, mat, thresh=0.35):
    """A garment cut from the skin mesh (vertices weighted to `groups`), pushed out by `offset`, deformed by the same rig."""
    g = body.copy(); g.data = body.data.copy(); g.name = name
    for c in body.users_collection:
        c.objects.link(g)
    g.parent = body.parent; g.matrix_world = body.matrix_world.copy()
    idx = {vg.index: vg.name for vg in g.vertex_groups}
    me = g.data
    keep = set()
    for v in me.vertices:
        w = sum(gr.weight for gr in v.groups if idx.get(gr.group, "").startswith(groups))
        if w > thresh:
            keep.add(v.index)
    import bmesh as _bm
    bm = _bm.new(); bm.from_mesh(me)
    _bm.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    bm.to_mesh(me); bm.free()
    for m in list(g.modifiers):
        if m.type not in {"ARMATURE", "SUBSURF", "MASK"}:      # keep the masks: no garment where clothes already cover skin
            g.modifiers.remove(m)
    d = g.modifiers.new("Puff", "DISPLACE"); d.strength = offset; d.mid_level = 0.0
    so = g.modifiers.new("Shell", "SOLIDIFY"); so.thickness = thick; so.offset = 1
    for m in list(g.modifiers):
        if m.type == "ARMATURE":
            g.modifiers.move(g.modifiers.find(m.name), 0)
    g.data.materials.clear(); g.data.materials.append(mat)
    g["grp"] = "human"
    return g


def knit(name, base="#18191b"):
    """Waffle-knit thermal: crossed rib bump, cloth sheen, soft stretched folds."""
    m = MT.plastic(name, base, rough=0.86, spec=0.3, bump=0.0)
    nt = m.node_tree; N = nt.nodes.new; Lk = nt.links.new; p = nt.nodes["Principled BSDF"]
    MT._set(p, "Sheen Weight", 0.14); MT._set(p, "Sheen Roughness", 0.5); MT._set(p, "Sheen Tint", MT.lin("#6c6e72"))
    MT._set(p, "Specular IOR Level", 0.18)
    tc = N("ShaderNodeTexCoord")
    wa = N("ShaderNodeTexWave"); wa.wave_type = "BANDS"; wa.bands_direction = "X"; wa.inputs["Scale"].default_value = 260
    wb = N("ShaderNodeTexWave"); wb.wave_type = "BANDS"; wb.bands_direction = "Z"; wb.inputs["Scale"].default_value = 260
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 420; nz.inputs["Detail"].default_value = 4
    fold = N("ShaderNodeTexNoise"); fold.inputs["Scale"].default_value = 14; fold.inputs["Detail"].default_value = 3; fold.inputs["Distortion"].default_value = 0.6
    for t in (wa, wb, nz, fold):
        Lk(tc.outputs["Object"], t.inputs["Vector"])
    mx = N("ShaderNodeMath"); mx.operation = "MULTIPLY"; Lk(wa.outputs["Fac"], mx.inputs[0]); Lk(wb.outputs["Fac"], mx.inputs[1])
    mx2 = N("ShaderNodeMath"); mx2.operation = "MULTIPLY_ADD"; mx2.inputs[1].default_value = 0.35
    Lk(nz.outputs["Fac"], mx2.inputs[0]); Lk(mx.outputs[0], mx2.inputs[2])
    b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.45; b.inputs["Distance"].default_value = 0.0006
    Lk(mx2.outputs[0], b.inputs["Height"])
    bf = N("ShaderNodeBump"); bf.inputs["Strength"].default_value = 0.5; bf.inputs["Distance"].default_value = 0.006
    Lk(fold.outputs["Fac"], bf.inputs["Height"]); Lk(bf.outputs["Normal"], b.inputs["Normal"])
    Lk(b.outputs["Normal"], p.inputs["Normal"])
    return m


def fabricize(rig, tee="#3a3d42"):
    """The work suit's flat-coloured tee gets jersey knit, folds and cloth sheen; the canvas gets a little sheen too."""
    for o in bpy.data.objects:
        if not (o.name.startswith(rig.name + ".") and "worksuit" in o.name):
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes:
                continue
            nt = m.node_tree; N = nt.nodes.new; Lk = nt.links.new
            p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            img = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower()), None)
            if not p or not img:
                continue
            bw = N("ShaderNodeRGBToBW"); Lk(img.outputs["Color"], bw.inputs["Color"])
            mask = N("ShaderNodeMapRange"); mask.inputs["From Min"].default_value = 0.035; mask.inputs["From Max"].default_value = 0.075
            mask.inputs["To Min"].default_value = 1.0; mask.inputs["To Max"].default_value = 0.0
            Lk(bw.outputs[0], mask.inputs["Value"])
            tc = N("ShaderNodeTexCoord")
            jer = N("ShaderNodeTexWave"); jer.wave_type = "BANDS"; jer.bands_direction = "Z"; jer.inputs["Scale"].default_value = 420; jer.inputs["Distortion"].default_value = 1.2
            nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 500; nz.inputs["Detail"].default_value = 4
            fold = N("ShaderNodeTexNoise"); fold.inputs["Scale"].default_value = 9; fold.inputs["Detail"].default_value = 3; fold.inputs["Distortion"].default_value = 0.8
            for t in (jer, nz, fold):
                Lk(tc.outputs["Object"], t.inputs["Vector"])
            ad = N("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.5
            Lk(nz.outputs["Fac"], ad.inputs[0]); Lk(jer.outputs["Fac"], ad.inputs[2])
            sm = N("ShaderNodeMath"); sm.operation = "MULTIPLY"; sm.inputs[1].default_value = 0.45; Lk(mask.outputs[0], sm.inputs[0])
            fm = N("ShaderNodeMath"); fm.operation = "MULTIPLY"; fm.inputs[1].default_value = 0.6; Lk(mask.outputs[0], fm.inputs[0])
            bk = N("ShaderNodeBump"); bk.inputs["Distance"].default_value = 0.0005; Lk(sm.outputs[0], bk.inputs["Strength"]); Lk(ad.outputs[0], bk.inputs["Height"])
            bf = N("ShaderNodeBump"); bf.inputs["Distance"].default_value = 0.008; Lk(fm.outputs[0], bf.inputs["Strength"]); Lk(fold.outputs["Fac"], bf.inputs["Height"])
            if p.inputs["Normal"].links:
                Lk(p.inputs["Normal"].links[0].from_socket, bf.inputs["Normal"])
            Lk(bf.outputs["Normal"], bk.inputs["Normal"]); Lk(bk.outputs["Normal"], p.inputs["Normal"])
            # colour: the tee region is replaced by a real charcoal with slight variation
            src = p.inputs["Base Color"].links[0].from_socket if p.inputs["Base Color"].links else None
            if src is not None:
                cv = N("ShaderNodeMix"); cv.data_type = "RGBA"; Lk(mask.outputs[0], cv.inputs["Factor"])
                Lk(src, cv.inputs[6]); cv.inputs[7].default_value = MT.lin(tee); Lk(cv.outputs[2], p.inputs["Base Color"])
            sh = N("ShaderNodeMapRange"); sh.inputs["To Min"].default_value = 0.1; sh.inputs["To Max"].default_value = 0.14
            Lk(mask.outputs[0], sh.inputs["Value"]); Lk(sh.outputs[0], p.inputs["Sheen Weight"])
            MT._set(p, "Sheen Roughness", 0.45)
            rg = N("ShaderNodeMapRange"); rg.inputs["To Min"].default_value = 0.72; rg.inputs["To Max"].default_value = 0.88
            Lk(mask.outputs[0], rg.inputs["Value"]); Lk(rg.outputs[0], p.inputs["Roughness"])


def tame_skin(body):
    """Less red, shallower subsurface: the MakeHuman default (1, .2, .1) glows orange under warm light."""
    for slot in body.material_slots:
        m = slot.material
        if not m or not m.use_nodes:
            continue
        for nt in [m.node_tree] + [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]:
            for p in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
                r = p.inputs["Subsurface Radius"]
                if not r.links:
                    r.default_value = (0.85, 0.42, 0.28)
                MT._set(p, "Subsurface Scale", 0.0035)


def sleeve_folds(g, rig):
    """Bunched rings across each forearm: an anisotropic noise space aligned to the posed forearm,
    stronger toward the wrist (weights from the rest-pose skinning)."""
    tex = bpy.data.textures.new("SleeveRings", "CLOUDS"); tex.noise_scale = 0.05; tex.noise_depth = 1; tex.noise_basis = "BLENDER_ORIGINAL"
    idx = {vg.index: vg.name for vg in g.vertex_groups}
    for side in ("L", "R"):
        e = L.bone_world(rig, f"lowerarm01.{side}", "head"); w = L.bone_world(rig, f"wrist.{side}", "head")
        ax = (w - e).normalized()
        emp = bpy.data.objects.new(f"FoldSpace.{side}", None); bpy.context.scene.collection.objects.link(emp)
        emp.matrix_world = Matrix.LocRotScale(e, ax.to_track_quat("X", "Z"), Vector((0.3, 3.0, 3.0)))
        vg = g.vertex_groups.new(name=f"fold_{side}")
        for v in g.data.vertices:
            a = b = 0.0
            for gr in v.groups:
                n = idx.get(gr.group, "")
                if n == f"lowerarm02.{side}": a += gr.weight
                elif n == f"lowerarm01.{side}": b += gr.weight
            wt = min(1.0, a + 0.45 * b)
            if wt > 0.02:
                vg.add([v.index], wt, "REPLACE")
        d = g.modifiers.new(f"Rings{side}", "DISPLACE"); d.texture = tex; d.texture_coords = "OBJECT"; d.texture_coords_object = emp
        d.vertex_group = vg.name; d.strength = 0.009; d.mid_level = 0.3
        g.modifiers.move(g.modifiers.find(d.name), g.modifiers.find("Puff"))


def make_gloves(body, rig):
    return shell(body, "Tech.gloves", HAND_GROUPS, 0.0016, 0.0012, MT.plastic("Nitrile", "#232427", rough=0.5, coat=0.1, bump=0.55, scale=0.6))


def make_sleeves(body, rig):
    g = shell(body, "Tech.sleeves", ARM_GROUPS, 0.0042, 0.0014, knit("SleeveKnit"), thresh=0.4)
    # compression folds: subdivide after the pose, then push out a soft cloud pattern
    ss = g.modifiers.new("Dense", "SUBSURF"); ss.levels = 1; ss.render_levels = 2
    tex = bpy.data.textures.new("SleeveFolds", "CLOUDS"); tex.noise_scale = 0.035; tex.noise_depth = 2; tex.noise_basis = "BLENDER_ORIGINAL"
    d = g.modifiers.new("Folds", "DISPLACE"); d.texture = tex; d.texture_coords = "GLOBAL"; d.strength = 0.002; d.mid_level = 0.35
    names = [m.name for m in g.modifiers]
    # order: Armature, (masks), Dense, Folds, Puff, Shell
    g.modifiers.move(g.modifiers.find("Dense"), names.index("Puff"))
    g.modifiers.move(g.modifiers.find("Folds"), names.index("Puff") + 1)
    return g


def skin_detail(body):
    """Pores and less red scatter on the exposed skin."""
    for slot in body.material_slots:
        m = slot.material
        if not m or not m.use_nodes:
            continue
        for nt in [m.node_tree] + [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]:
            for p in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
                sw = p.inputs["Subsurface Weight"]
                if sw.links:
                    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.45
                    src = sw.links[0].from_socket; nt.links.new(src, mul.inputs[0]); nt.links.new(mul.outputs[0], sw)
                else:
                    sw.default_value = min(sw.default_value, 0.12)
                tc = nt.nodes.new("ShaderNodeTexCoord")
                nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1400; nz.inputs["Detail"].default_value = 6
                nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
                b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.12; b.inputs["Distance"].default_value = 0.0003
                nt.links.new(nz.outputs["Fac"], b.inputs["Height"])
                if p.inputs["Normal"].links:
                    nt.links.new(p.inputs["Normal"].links[0].from_socket, b.inputs["Normal"])
                nt.links.new(b.outputs["Normal"], p.inputs["Normal"])


def darken_hair(rig, color="#0a0807", amount=1.0):
    for o in bpy.data.objects:
        if o.name.startswith(rig.name + ".") and ("short" in o.name or "eyebrow" in o.name):
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.use_nodes:
                    continue
                for nt in [m.node_tree] + [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]:
                    for n in list(nt.nodes):
                        if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower():
                            for link in list(n.outputs["Color"].links):
                                to = link.to_socket
                                mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MIX"
                                mx.inputs["Factor"].default_value = amount; mx.inputs[7].default_value = MT.lin(color)
                                nt.links.remove(link); nt.links.new(n.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], to)
                    for n in nt.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            n.inputs["Roughness"].default_value = 0.8
                            MT._set(n, "Specular IOR Level", 0.2); MT._set(n, "Coat Weight", 0.0); MT._set(n, "Sheen Weight", 0.0)


def wrist_imu(rig, body, side, surface=None):
    """Elastic band + IMU puck just above the wrist, LED facing up; parented to the forearm bone."""
    bpy.context.view_layer.update()
    w = L.bone_world(rig, f"wrist.{side}", "head")
    e = L.bone_world(rig, f"lowerarm02.{side}", "head")
    ax = (w - e).normalized()
    c = w - ax * 0.035
    up = Vector((0, 0, 1)); up = (up - ax * up.dot(ax)).normalized()
    s2 = ax.cross(up).normalized()
    strap = L.strap_material("#E0400A")
    band = L._strip_mesh(f"IMUBand.{side}", c, up, s2, ax, 0.05, 0.024)
    surf = surface or body
    sw = band.modifiers.new("SW", "SHRINKWRAP"); sw.target = surf; sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.offset = 0.0018
    so = band.modifiers.new("SO", "SOLIDIFY"); so.thickness = 0.0028; so.offset = 1
    band.modifiers.new("SM", "SMOOTH").iterations = 3
    L.give(band, strap)
    # where the band sits on top of the wrist
    dg = bpy.context.evaluated_depsgraph_get(); bev = surf.evaluated_get(dg)
    ok, loc, nor, _ = bev.closest_point_on_mesh(surf.matrix_world.inverted() @ (c + up * 0.08))
    top = surf.matrix_world @ loc
    X = ax; Z = up; Y = Z.cross(X).normalized()
    R = Matrix((X, Y, Z)).transposed().to_4x4()
    puck = L.rounded_box(f"imu_{side.lower()}", (0.04, 0.032, 0.013), 0.005, MT.plastic("IMUShell", "#1d1e20", rough=0.42, coat=0.3))
    puck.matrix_world = Matrix.Translation(top + up * 0.0095) @ R
    led = L.rounded_box(f"imu_led_{side.lower()}", (0.006, 0.006, 0.002), 0.001, MT.emissive("IMULed", "#ff5a1f", 30))
    led.matrix_world = Matrix.Translation(top + up * 0.0165 + X * 0.012) @ R
    stripe = L.rounded_box(f"imu_stripe_{side.lower()}", (0.003, 0.03, 0.0015), 0.0005, MT.plastic("IMUStripe", "#ff5a1f", rough=0.4, bump=0))
    stripe.matrix_world = Matrix.Translation(top + up * 0.0162 - X * 0.012) @ R
    objs = [band, puck, led, stripe]
    L.parent_bone(objs, rig, f"lowerarm02.{side}")
    tag(objs, "human")
    return puck


def technician(gb, handle_end, top_z):
    before = set(bpy.data.objects)
    body, rig = L.human("Tech", sex="male", age=0.55, weight=0.56, muscle=0.62, height=0.55, race=(0.62, 0.18, 0.2),
                        skin="middleage_african_male", hair="short02", eyebrows="eyebrow006", clothes=("male_worksuit01", "shoes03"))
    swap_texture(rig, "worksuit", os.path.join(TEX, "worksuit_v4_diffuse.png"))
    L.brown_eyes(rig)
    L.tint_skin(body, "#8c6e5e", 0.75)
    skin_detail(body)
    tame_skin(body)
    fabricize(rig)
    darken_hair(rig)
    make_gloves(body, rig)
    sleeves = make_sleeves(body, rig)
    L.place(rig, (0.0, 0.1, 0), 0)
    # lean over the bench, eyes on the cover bolts
    L.rot(rig, "spine03", x=7); L.rot(rig, "spine02", x=11); L.rot(rig, "spine01", x=11)
    L.rot(rig, "neck02", x=9); L.rot(rig, "head", x=16, y=-6)
    gx, gy = gb["center"].x, gb["center"].y
    # right hand on the wrench handle, left hand steadying the housing
    hR = handle_end + Vector((0.0, 0.05, 0.05))
    hL = Vector((gx + 0.13, gy + 0.11, gb["top"] + 0.035))
    tR = L.ik(rig, "lowerarm02.R", hR, pole_loc=(-0.75, 0.6, 0.9), chain=4, name="Tech_R")
    tL = L.ik(rig, "lowerarm02.L", hL, pole_loc=(0.75, 0.6, 0.9), chain=4, name="Tech_L")
    L.rot(rig, "wrist.R", x=-25, y=0, z=12); L.rot(rig, "wrist.L", x=-28, z=-12)
    fingers(rig, "R", 62, 28); fingers(rig, "L", 22, 10, spread=4)
    bpy.context.view_layer.update()
    sleeve_folds(sleeves, rig)
    bpy.context.view_layer.update()
    eyes = child(rig, "high-poly")
    b2 = set(bpy.data.objects)
    lens, axis = L.headmount(rig, body, eyes, tilt=14, phone_down=30, strap_color="#E0400A")
    mount = new_objs(b2)
    L.parent_bone(mount, rig, "head")
    imu_r = wrist_imu(rig, body, "R", sleeves); imu_l = wrist_imu(rig, body, "L", sleeves)
    for o in new_objs(before):
        o["grp"] = "human"
    for o in mount:
        o["grp"] = "human"; o["mount"] = 1
    return body, rig, lens, axis, mount


# ------------------------------------------------------------------ robot
def robot(gb, top_z):
    col = bpy.data.collections.new("Robot"); bpy.context.scene.collection.children.link(col)
    M = MT.robot_set()
    ped_h = 0.34
    frame = MT.paint("PedestalPaint", "#2c2e31", rough=0.5, wear=0.5, grime=0.55)
    steel = MT.metal("PedSteel", "#8e8d89", rough=0.35)
    base = Vector((0.34, 0.4, ped_h))
    ped = L.box((0.5, 0.5, ped_h - 0.03), (base.x, base.y, 0.015 + (ped_h - 0.03) / 2), frame, bevel=0.01, name="Pedestal")
    L.box((0.62, 0.62, 0.015), (base.x, base.y, 0.0075), steel, bevel=0.002, name="PedFoot")
    L.box((0.56, 0.56, 0.02), (base.x, base.y, ped_h - 0.01), steel, bevel=0.002, name="PedTop")
    for sx in (-1, 1):
        for sy in (-1, 1):
            R6.hexbolt("PedAnchor", 0.026, bpy.context.scene.collection, None, M["black"], loc=(base.x + sx * 0.27, base.y + sy * 0.27, 0.015), mat_w=steel)
    arm = R6.Arm("RA", col, M, base_loc=base, base_yaw=math.radians(-112))
    # the robot lifts the inspection cover off: gripper on the cover's long edges
    cov = gb["cover"]
    lift = 0.085
    cov.location.z += lift
    tgt = cov.location + Vector((0, 0, 0.02))
    arm.reach(tgt, tool_yaw=0.0, grip=0.09)
    # turn the tool so the fingers close across the cover's short side (world Y)
    fy = arm.j6.matrix_world.to_3x3() @ Vector((0, 1, 0))
    phi = math.atan2(fy.y, fy.x)
    best = None
    for yaw in (phi - R90, R90 - phi, phi + R90, -phi - R90):
        arm.reach(tgt, tool_yaw=yaw, grip=0.09)
        f2 = arm.j6.matrix_world.to_3x3() @ Vector((0, 1, 0))
        if best is None or abs(f2.y) > best[0]:
            best = (abs(f2.y), yaw)
    arm.reach(tgt, tool_yaw=best[1], grip=0.09)
    print("TOOL_YAW", round(math.degrees(best[1]), 1), round(best[0], 3))
    arm.cables()
    for o in col.all_objects:
        o["grp"] = "robot"
    for o in (ped,):
        o["grp"] = "robot"
    return arm


# ------------------------------------------------------------------ lights
def lights_main(top_z, bench_c):
    cx, cy = bench_c
    root, objs = L.prop("hanging_industrial_lamp", (cx + 0.05, cy + 0.05, 2.38 + 1.34))
    p = bpy.data.lights.new("LampBulb", "POINT"); p.energy = 45; p.color = (1.0, 0.84, 0.64); p.shadow_soft_size = 0.05
    o = bpy.data.objects.new("LampBulb", p); bpy.context.scene.collection.objects.link(o); o.location = (cx + 0.05, cy + 0.05, 2.42)
    L.spot("Pool", (cx + 0.05, cy + 0.05, 2.36), 480, 70, (cx, cy + 0.15, 0.0), "#FFEBD4", blend=0.9, radius=0.12)
    L.area("Key", (-1.7, -2.3, 2.5), 170, 1.6, "#FFF7F0", target=(0.0, -0.3, 1.1))
    L.spot("Rim", (1.5, 1.6, 2.5), 700, 40, (0.0, 0.1, 1.35), "#D9E4F5", blend=0.75, radius=0.25)
    L.spot("Kick", (-1.7, 1.3, 2.1), 320, 42, (-0.1, 0.1, 1.2), "#DCE6F5", blend=0.75, radius=0.25)
    L.spot("BackWash", (0.0, 0.8, 3.4), 190, 75, (0.0, 3.2, 1.0), "#E8D9C6", blend=1.0, radius=0.5)
    L.area("FloorBounce", (0.0, -1.0, 0.05), 25, 2.0, "#FFE4C8", target=(0.0, -0.5, 1.0))


# ------------------------------------------------------------------ cameras
HC = dict(tx=0.0, ty=-0.32, tz=1.24, az0=-80, az1=-40, r0=2.6, r1=2.75, h0=0.36, h1=0.24, lens=38, off=0.46, fstop=3.2)
HC.update(json.loads(os.environ.get("HC", "{}")))


def hero_cam(t, top_z):
    t = max(0.0, min(1.0, t))
    e = t * t * (3 - 2 * t) * 0.35 + t * 0.65
    tgt = Vector((HC["tx"], HC["ty"], HC["tz"]))
    az = math.radians(HC["az0"] + (HC["az1"] - HC["az0"]) * e)
    r = HC["r0"] + (HC["r1"] - HC["r0"]) * e
    loc = tgt + Vector((math.cos(az) * r, math.sin(az) * r, HC["h0"] + (HC["h1"] - HC["h0"]) * e))
    fwd = (tgt - loc).normalized(); side = fwd.cross(Vector((0, 0, 1))).normalized()
    aim = tgt - side * HC["off"]
    return L.camera(tuple(loc), tuple(aim), HC["lens"], focus=(HC["tx"], HC["ty"] - 0.1, HC["tz"]), fstop=HC["fstop"])


def cam_look(loc, target, up_hint, lens, focus=None, fstop=8.0):
    """Camera at loc looking at target with image-up as close as possible to up_hint (no arbitrary roll)."""
    cam = L.camera(tuple(loc), tuple(target), lens, focus=focus, fstop=fstop)
    f = (Vector(target) - Vector(loc)).normalized()
    u = Vector(up_hint); u = (u - f * u.dot(f)).normalized()
    r = f.cross(u).normalized()
    cam.matrix_world = Matrix.Translation(Vector(loc)) @ Matrix((r, u, -f)).transposed().to_4x4()
    return cam


def anchors(points, path):
    sc = bpy.context.scene; cam = sc.camera; out = {}
    for k, p in points.items():
        v = world_to_camera_view(sc, cam, Vector(p))
        out[k] = [round(v.x, 4), round(1 - v.y, 4)]
    json.dump(out, open(path, "w"), indent=1)
    print("ANCHORS", out)


def obj_center(o):
    return sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8


def hide_grp(g, hidden=True):
    for o in bpy.data.objects:
        if o.get("grp") == g:
            o.hide_render = hidden


# ================================================================== build
def build(who):
    world()
    bay()
    top_z = workbench()
    gb = gearbox((-0.05, -0.52), top_z)
    parts_tray((0.3, -0.5), top_z, n_bolts=2 if who == "human" else 6)
    out = {"top_z": top_z, "gb": gb}
    if who == "human":
        bolt_p = gb["bolts"][0][0]                 # front-left cover bolt (camera side)
        wroot, handle_end, jaw = wrench_on(bolt_p + Vector((0, 0, 0.012)), (-0.86, 0.5))
        out.update(wrench=wroot, handle=handle_end, jaw=jaw, bolt=bolt_p)
        body, rig, lens, axis, mount = technician(gb, handle_end, top_z)
        out.update(body=body, rig=rig, lens=lens, axis=axis, mount=mount)
        # two bolts already out, in the tray
        for p, objs in gb["bolts"][4:]:
            for o in objs:
                if o: bpy.data.objects.remove(o, do_unlink=True)
    else:
        for p, objs in gb["bolts"]:
            for o in objs:
                if o: bpy.data.objects.remove(o, do_unlink=True)
        out["arm"] = robot(gb, top_z)
    lights_main(top_z, (0.0, -0.55))
    return out


if JOB == "still":
    ts = [float(x) for x in (argv[2] if len(argv) > 2 else "0.5").split(",")]
    path = argv[3] if len(argv) > 3 else f"/tmp/still_{WHO}_{{t}}.png"
    w = int(argv[4]) if len(argv) > 4 else 960
    smp = int(argv[5]) if len(argv) > 5 else 32
    sc = setup(w, int(w * 9 / 16), smp)
    sc.render.image_settings.file_format = "PNG"
    S = build(WHO)
    for t in ts:
        hero_cam(t, S["top_z"])
        t0 = time.time(); L.render(path.replace("{t}", str(t))); print("RENDER_TIME", round(time.time() - t0, 1))

elif JOB == "hero":
    a = int(argv[2]) if len(argv) > 2 else 0
    b = int(argv[3]) if len(argv) > 3 else N_HERO - 1
    sc = setup(1600, 900, 56)
    sc.render.use_persistent_data = True
    S = build(WHO)
    os.makedirs(f"{WEB}/hero", exist_ok=True)
    t0 = time.time()
    for i in range(a, b + 1):
        hero_cam(i / (N_HERO - 1), S["top_z"])
        for attempt in range(4):           # the GPU is shared: wait and retry on Metal out-of-memory
            try:
                L.render(f"{WEB}/hero/{WHO}_{i:02d}.webp"); break
            except RuntimeError as e:
                print("RETRY", WHO, i, attempt, str(e)[:80], flush=True); time.sleep(30)
        else:
            raise RuntimeError(f"frame {i} failed after retries")
        print("FRAME", WHO, i, round(time.time() - t0, 1), flush=True)

elif JOB == "pov":
    sc = setup(1600, 900, 72)
    if len(argv) > 1 and argv[1] == "png":
        sc.render.image_settings.file_format = "PNG"
    S = build("human")
    for o in S["mount"]:
        o.hide_render = True
    tgt = S["gb"]["center"] + Vector((-0.04, 0.05, 0.05))
    sc.view_settings.exposure = -0.35
    cam = cam_look(S["lens"] + S["axis"] * 0.012, tgt, (0.0, -1.0, 0.25), 13, focus=tuple(tgt), fstop=8)
    rig = S["rig"]
    pts = {
        "gearbox": S["gb"]["center"],
        "tool_head": S["bolt"] + Vector((0, 0, 0.02)),
        "hand_l": L.bone_world(rig, "metacarpal2.L", "tail"), "hand_r": L.bone_world(rig, "metacarpal2.R", "tail"),
        "index_l": L.bone_world(rig, "finger2-3.L", "tail"), "index_r": L.bone_world(rig, "finger2-3.R", "tail"),
        "imu_l": obj_center(bpy.data.objects["imu_l"]), "imu_r": obj_center(bpy.data.objects["imu_r"]),
    }
    out = argv[2] if len(argv) > 2 else f"{WEB}/pov.webp"
    L.render(out)
    anchors(pts, os.path.splitext(out)[0] + ".json")

elif JOB == "hand":
    sc = setup(1600, 1200, 96)
    if len(argv) > 1 and argv[1] == "png":
        sc.render.image_settings.file_format = "PNG"
    S = build("human")
    rig = S["rig"]
    wr = L.bone_world(rig, "wrist.R", "head"); knuck = L.bone_world(rig, "finger3-1.R", "head")
    fist = (wr + knuck) / 2
    imu = obj_center(bpy.data.objects["imu_r"])
    bolt = S["bolt"]
    aim = fist * 0.5 + bolt * 0.3 + imu * 0.2
    d = Vector(json.loads(os.environ.get("MACRO_DIR", "[-0.35, -0.85, 0.55]"))).normalized()
    dist = float(os.environ.get("MACRO_DIST", "0.82"))
    L.camera(tuple(aim + d * dist), tuple(aim), float(os.environ.get("MACRO_LENS", "50")), focus=tuple(fist), fstop=5.0)
    focus = fist
    for nm in ("Key", "Rim", "Kick", "BackWash", "Pool", "FloorBounce"):
        o = bpy.data.objects.get(nm)
        if o: o.data.energy *= 0.35
    L.spot("MacroKey", tuple(focus + Vector((-0.35, -0.5, 0.6))), 60, 25, tuple(focus), "#FFF0E0", blend=0.8, radius=0.08)
    L.spot("MacroRim", tuple(focus + Vector((0.45, 0.4, 0.3))), 70, 25, tuple(focus), "#D9E4F5", blend=0.8, radius=0.05)
    tips = {n: L.bone_world(rig, f"finger{i}-3.R", "tail") for i, n in enumerate(("thumb_j3", "index_j3", "middle_j3", "ring_j3", "pinky_j3"), start=1)}
    pts = {"bolt_main": S["bolt"] + Vector((0, 0, 0.02)), "wrench_ring": S["bolt"] + Vector((0, 0, 0.012)), "wrench_jaw_head": S["jaw"],
           "imu_module": obj_center(bpy.data.objects["imu_r"]), **tips}
    out = argv[2] if len(argv) > 2 else f"{WEB}/hand.webp"
    L.render(out)
    anchors(pts, os.path.splitext(out)[0] + ".json")

print("DONE", JOB, WHO)
