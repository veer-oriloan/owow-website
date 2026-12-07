# V4 "Night Shift" — cinematic Cycles renders of the O'WOW models.
#   Blender -b --factory-startup --python blender/render_v4.py -- <job> [args]
# Builds the models, applies studio materials and lighting, and renders stills
# or image sequences (WEBP) into web/public/renders/.
import sys, os, math, importlib, json
sys.path.insert(0, "/Users/veer/OWOW/blender")
for m in ["robot_arm", "hand_wrench", "worker_bench", "environments"]:
    exec(open(f"/Users/veer/OWOW/blender/{m}.py").read())
import bpy
from mathutils import Vector, Matrix, Euler
import lib
importlib.reload(lib)

OUT = "/Users/veer/OWOW/web/public/renders"
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
JOB = argv[0] if argv else "test"
sc = lib.scene()

# ------------------------------------------------------------------ deployment scene (same as drawings.py)
HUMAN = ("leg_", "knee_pad", "cargo_pocket", "boot", "torso", "collar", "zip", "chest_pocket", "vest_", "belt",
         "buckle", "pouch", "arm_", "cuff_", "glove_", "ratchet", "imu_", "head", "jaw", "nose", "ear", "glasses",
         "hardhat", "hat_", "headcam", "chest_pack")
wb = bpy.data.collections["WorkerBench"]
human = lib.collection("Human")
bench = lib.collection("Bench")
for o in list(wb.objects):
    (human if o.name.startswith(HUMAN) else bench).objects.link(o)
robot = bpy.data.collections["RobotArm"]
s_, T = 0.6, Vector((-0.42, 0.0, 0.55))
M = Matrix.Translation(T) @ Matrix.Scale(s_, 4)
for o in list(robot.objects):
    o.matrix_world = M @ o.matrix_world
lib.box("deploy_pedestal", robot, (0.98, 0.98, 0.55), loc=(T.x, 0, 0.275), bevel=0.012, segs=2)
lib.box("deploy_pedestal_plate", robot, (1.06, 1.06, 0.03), loc=(T.x, 0, 0.015))

# ------------------------------------------------------------------ materials
def mat(name, base, rough=0.5, metal=0.0, coat=0.0, emit=None, strength=0.0, spec=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = coat
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

M_CLAY = mat("clay", srgb("#d8d4cb"), rough=0.62)
M_CLAY_D = mat("clay_dark", srgb("#8f8b83"), rough=0.6)
M_GRAPH = mat("graphite", srgb("#1c1c1e"), rough=0.38, metal=0.6)
M_STEEL = mat("steel", srgb("#5d5f63"), rough=0.32, metal=0.9)
M_ALU = mat("alu", srgb("#c9cbce"), rough=0.26, metal=1.0)
M_ORANGE = mat("robot_orange", srgb("#ff4208"), rough=0.34, coat=0.22)
M_RUBBER = mat("rubber", srgb("#121212"), rough=0.7)
M_LED = mat("led", srgb("#ff5a1f"), rough=0.4, emit=srgb("#ff5a1f"), strength=60)
M_LENS = mat("lens", srgb("#050505"), rough=0.05, spec=1.0)
M_FLOOR = mat("floor", srgb("#151514"), rough=0.42)
M_VEST = mat("vest_reflect", srgb("#e9e7e1"), rough=0.18, metal=0.4)
M_WOOD = mat("bench_top", srgb("#2e2b27"), rough=0.5)
M_BOARD = mat("pegboard", srgb("#242422"), rough=0.7)
M_CARD = mat("cardboard", srgb("#6b5a45"), rough=0.75)

def assign(o, m):
    if o.type not in {"MESH", "CURVE"}: return
    o.data.materials.clear(); o.data.materials.append(m)

def material_for(n):
    # robot
    if n.startswith(("j1_motor", "j2_motor", "j3_motor", "wrist_motor")): return M_GRAPH
    if "_fin" in n or n.endswith("_cap") or "bolt" in n or n.startswith(("anchor", "flange_bolt", "panel_screw")): return M_GRAPH
    if n.startswith(("gripper", "finger", "tool_flange", "workpiece")): return M_ALU
    if n.startswith(("cable", "hose", "spring_rod", "inlet_conn")): return M_RUBBER
    if n.startswith(("spring_body", "spring_band", "spring_eye", "j2_gearbox", "j1_gearhead", "counterweight", "cw_rib", "turret_seal", "j4_seam", "forearm_ring")): return M_GRAPH
    if n.startswith(("base", "turret", "shoulder", "j2_hub", "j3_hub", "j5_hub", "upper_", "forearm", "j4_roll", "wrist_", "j2_cap", "j3_cap", "inlet_box")): return M_ORANGE
    if n.startswith(("plinth", "deploy_pedestal")): return M_STEEL
    # sensors
    if n.startswith(("headcam_lens", "imu_lens")): return M_LENS
    if n.startswith(("headcam_led", "chest_pack_led", "imu_led")): return M_LED
    if n.startswith(("headcam", "imu", "chest_pack")): return M_GRAPH
    if n.startswith("headcam_cable"): return M_RUBBER
    # human
    if n.startswith("vest_band"): return M_VEST
    if n.startswith(("boot", "belt", "buckle", "glasses")): return M_RUBBER
    if n.startswith("ratchet"): return M_STEEL
    # bench + props
    if n.startswith("bench_top"): return M_WOOD
    if n.startswith(("bench_leg", "bench_foot", "bench_apron", "bench_shelf", "drawer", "pegboard_frame", "vise", "lamp_arm", "lamp_joint")): return M_STEEL
    if n.startswith(("gear", "shaft", "cover_bolt", "loose_bolt", "pb_wrench", "pb_driver", "parts_tray")): return M_STEEL
    if n.startswith(("lamp_head", "lamp_base")): return M_GRAPH
    if n.startswith(("pegboard", "pb_clipboard", "pb_clip")): return M_BOARD
    if n.startswith(("pb_",)): return M_STEEL
    if n.startswith(("crate", "drawer_unit")): return M_GRAPH
    return M_CLAY

for o in bpy.data.objects:
    assign(o, material_for(o.name))
# a faceless mannequin reads better than a toy face in a cinematic render
for nm in ("jaw", "nose", "ear1", "ear-1"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ studio
def studio():
    # floor + world
    if "floor" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
        fl = bpy.context.active_object; fl.name = "floor"; assign(fl, M_FLOOR)
        for c in list(fl.users_collection): c.objects.unlink(fl)
        sc.collection.objects.link(fl)
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (*srgb("#0a0a09"), 1); bg.inputs["Strength"].default_value = 1.0
    def area(name, loc, rot, size, power, color):
        L = bpy.data.lights.get(name) or bpy.data.lights.new(name, "AREA")
        L.shape = 'RECTANGLE'; L.size, L.size_y = size; L.energy = power; L.color = color
        o = bpy.data.objects.get(name) or bpy.data.objects.new(name, L)
        if o.name not in sc.collection.objects: sc.collection.objects.link(o)
        o.location = loc; o.rotation_euler = rot
        return o
    area("key", (-1.8, -2.8, 3.4), (math.radians(45), 0, math.radians(-33)), (2.2, 1.4), 520, (1.0, 0.92, 0.84))
    area("rim", (2.4, 2.6, 2.8), (math.radians(-58), 0, math.radians(138)), (1.6, 2.4), 1500, (0.84, 0.9, 1.0))
    area("fill", (-3.5, -1.0, 1.4), (math.radians(80), 0, math.radians(-75)), (3.0, 2.0), 40, (1.0, 0.95, 0.9))
    for n in ("top",):
        o = bpy.data.objects.get(n)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    S = bpy.data.lights.get("pool") or bpy.data.lights.new("pool", "SPOT")
    S.energy = 2600; S.spot_size = math.radians(58); S.spot_blend = 0.75; S.shadow_soft_size = 0.35; S.color = (1.0, 0.95, 0.88)
    so = bpy.data.objects.get("pool") or bpy.data.objects.new("pool", S)
    if so.name not in sc.collection.objects: sc.collection.objects.link(so)
    so.location = (0.35, -0.2, 3.6); so.rotation_euler = (math.radians(4), 0, 0)
    # the capture rig's status LED throws a faint orange light
    P = bpy.data.lights.get("rig_glow") or bpy.data.lights.new("rig_glow", "POINT")
    P.energy = 1.6; P.color = srgb("#ff5a1f"); P.shadow_soft_size = 0.02
    po = bpy.data.objects.get("rig_glow") or bpy.data.objects.new("rig_glow", P)
    if po.name not in human.objects: human.objects.link(po)
    hc = bpy.data.objects.get("headcam_body")
    if hc: po.location = hc.matrix_world.translation + Vector((0.07, 0, 0.0))

def cycles(res=(1600, 900), samples=64):
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = 'GPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = 'Khronos PBR Neutral'
    except TypeError:
        sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'WEBP'
    sc.render.image_settings.quality = 82

def camera(loc, target, lens=40, focus=None, fstop=2.8):
    cam = bpy.data.objects.get("Cam4")
    if cam is None:
        cam = bpy.data.objects.new("Cam4", bpy.data.cameras.new("Cam4")); sc.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = focus or d.length
    cam.data.dof.aperture_fstop = fstop
    sc.camera = cam
    return cam

def show(*cols):
    for c in sc.collection.children:
        lc = bpy.context.view_layer.layer_collection.children.get(c.name)
        if lc: lc.exclude = c.name not in cols

def render(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

studio()

if JOB == "test":
    import time
    cycles((1200, 675), 40)
    camera((-0.9, -3.1, 1.75), (0.55, 0.05, 1.0), lens=42)
    show("Human", "Bench")
    t = time.time(); render(f"{OUT}/test_human.webp"); print("RENDER_TIME human", round(time.time() - t, 1))
    show("RobotArm", "Bench")
    t = time.time(); render(f"{OUT}/test_robot.webp"); print("RENDER_TIME robot", round(time.time() - t, 1))


# ------------------------------------------------------------------ hero: one camera arc, rendered twice
def hero_cam(t):
    """t in 0..1 -> camera on a slow arc around the bench, subject framed right of centre."""
    az = math.radians(-118 + 46 * t)
    r = 4.6 - 0.5 * t
    tgt = Vector((0.15, 0.0, 0.92))
    loc = tgt + Vector((math.cos(az) * r, math.sin(az) * r, 0.0)) + Vector((0, 0, 0.95 - 0.2 * t))
    # aim a little to the left of the subject so it sits in the right part of the frame
    fwd = (tgt - loc).normalized()
    side = fwd.cross(Vector((0, 0, 1))).normalized()
    aim = tgt - side * 0.8
    gear = bpy.data.objects.get("gearbox").matrix_world.translation
    return camera(loc, aim, lens=34, focus=(gear - loc).length, fstop=4.0)

if JOB in ("herotest", "hero"):
    n = 48 if JOB == "hero" else 3
    res = (1600, 900) if JOB == "hero" else (960, 540)
    cycles(res, 48 if JOB == "hero" else 32)
    os.makedirs(f"{OUT}/hero", exist_ok=True)
    import time
    t0 = time.time()
    for who, cols in (("human", ("Human", "Bench")), ("robot", ("RobotArm", "Bench"))):
        show(*cols)
        for i in range(n):
            hero_cam(i / (n - 1))
            render(f"{OUT}/hero/{who}_{i:02d}.webp")
    print("RENDER_TIME hero", round(time.time() - t0, 1))


# ------------------------------------------------------------------ helpers for stills
from bpy_extras.object_utils import world_to_camera_view

def anchors_json(path, names):
    cam = sc.camera
    out = {}
    for nm in names:
        o = bpy.data.objects.get(nm)
        if o is None: continue
        c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
        v = world_to_camera_view(sc, cam, c)
        out[nm] = [round(v.x, 4), round(1 - v.y, 4)]
    json.dump(out, open(path, "w"), indent=1)

def hide(names_prefix, hidden=True):
    for o in bpy.data.objects:
        if o.name.startswith(names_prefix):
            o.hide_render = hidden

def fit_camera(col_name, direction, lens=40, pad=1.12, aim_offset=(0, 0, 0), fstop=5.6):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in bpy.data.collections[col_name].all_objects:
        if o.type not in {"MESH", "CURVE"}: continue
        pts += [o.matrix_world @ Vector(b) for b in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2 + Vector(aim_offset)
    r = (mx - mn).length / 2
    fov = 2 * math.atan(36 / 2 / lens)
    dist = r / math.sin(fov / 2) * pad * 0.8
    d = Vector(direction).normalized()
    return camera(c + d * dist, c, lens=lens, focus=dist, fstop=fstop)

# ------------------------------------------------------------------ egocentric view from the head camera
if JOB == "pov":
    cycles((1600, 900), 64)
    show("Human", "Bench")
    hc = bpy.data.objects["headcam_body"]
    eye = hc.matrix_world.translation + Vector((0.02, 0, -0.01))
    gear = bpy.data.objects["gearbox"].matrix_world.translation
    cam = camera(eye, gear + Vector((0.08, -0.02, -0.02)), lens=13, focus=(gear - eye).length, fstop=8)
    for pre in ("headcam", "hardhat", "hat_", "head", "glasses", "rig_glow"):
        hide(pre)
    render(f"{OUT}/pov.webp")
    anchors_json(f"{OUT}/pov.json", ["glove_l_palm", "glove_r_palm", "glove_l_f1b", "glove_r_f1b", "imu_l", "imu_r", "gearbox", "ratchet_head", "gear_cover", "shaft"])
    print("RENDER_DONE pov")

# ------------------------------------------------------------------ hand macro (senses)
if JOB == "hand":
    cycles((1600, 1200), 96)
    show("HandWrench")
    fl = bpy.data.objects.get("floor")
    if fl: fl.hide_render = True
    M_GLOVE = mat("glove", srgb("#cfcac0"), rough=0.75)
    M_STEEL_D = mat("steel_dark", srgb("#3c3e42"), rough=0.36, metal=0.9)
    for o in bpy.data.collections["HandWrench"].objects:
        n = o.name
        if n.startswith(("glove", "index", "middle", "ring", "pinky", "thumb")): assign(o, M_GLOVE)
        elif n.startswith("forearm"): assign(o, M_CLAY)
        elif n.startswith("wrench"): assign(o, M_ALU)
        elif n.startswith(("flange", "pipe", "nut", "thread")): assign(o, M_STEEL_D)
        elif n.startswith("bolt"): assign(o, M_STEEL)
        elif n.startswith("imu_led"): assign(o, M_LED)
        elif n.startswith("imu_lens"): assign(o, M_LENS)
        elif n.startswith("imu"): assign(o, M_GRAPH)
    # small-scale lighting for a macro shot
    for nm in ("key", "rim", "fill", "pool"):
        o = bpy.data.objects.get(nm)
        if o: o.hide_render = True
    def a(name, loc, size, power, color):
        L = bpy.data.lights.new(name, "AREA"); L.size = size; L.energy = power; L.color = color
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((-0.05, -0.03, 0.06)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    a("m_key", (0.35, 0.55, 0.45), 0.35, 60, (1.0, 0.93, 0.86))
    a("m_rim", (-0.4, -0.35, 0.35), 0.3, 90, (0.84, 0.9, 1.0))
    a("m_fill", (0.6, 0.1, -0.1), 0.5, 8, (1.0, 0.95, 0.9))
    P = bpy.data.lights.new("imu_glow", "POINT"); P.energy = 0.25; P.color = srgb("#ff5a1f"); P.shadow_soft_size = 0.005
    po = bpy.data.objects.new("imu_glow", P); sc.collection.objects.link(po)
    po.location = bpy.data.objects["imu_led"].matrix_world.translation + Vector((0, -0.01, 0))
    tgt = Vector((-0.07, -0.03, 0.03))
    d = Vector((0.42, 0.88, 0.2)).normalized()
    camera(tgt + d * 0.9, tgt, lens=70, focus=(Vector((0.0, -0.026, 0.06)) - (tgt + d * 0.9)).length, fstop=5.6)
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*srgb("#121210"), 1)
    render(f"{OUT}/hand.webp")
    anchors_json(f"{OUT}/hand.json", ["bolt_main", "wrench_ring", "wrench_jaw_head", "imu_module", "index_j3", "middle_j3", "ring_j3", "pinky_j3", "thumb_j3", "glove_plate"])
    print("RENDER_DONE hand")

# ------------------------------------------------------------------ industries
ENV_VIEW = {
    "EnvManufacturing": (1.0, -1.05, 0.62), "EnvElectronics": (1.0, -1.0, 0.85), "EnvLogistics": (1.0, -1.1, 0.55),
    "EnvRetail": (0.75, -1.0, 0.45), "EnvHospitality": (1.0, -1.0, 0.7), "EnvAgriculture": (0.45, -1.0, 0.33),
}
def env_material(env, n):
    if env == "EnvManufacturing":
        if n.startswith(("ra_", "rb_")):
            if any(k in n for k in ("grip", "finger", "bbolt", "fin", "_cap")): return M_GRAPH
            return M_ORANGE
        if n.startswith(("block", "head", "timing", "rib", "crank", "bore")): return M_CLAY_D
        if n.startswith(("headbolt",)): return M_STEEL
        if n.startswith(("stack_lamp",)): return M_LED
        if n.startswith(("cabinet", "cab_")): return M_GRAPH
        return M_STEEL
    if env == "EnvElectronics":
        if n.startswith(("pcb", "mount")): return mat("pcb", srgb("#1d2a22"), rough=0.45)
        if n.startswith("trace"): return mat("copper", srgb("#c77b4a"), rough=0.3, metal=1.0)
        if n.startswith(("cpu", "mem", "header", "usb", "power_jack", "smd", "conn")): return M_GRAPH
        if n.startswith(("pin", "hpin")): return M_ALU
        if n.startswith(("cap",)): return M_CLAY_D
        if n.startswith(("bridge", "head", "rail")): return M_ORANGE
        if n.startswith(("nozzle", "picked_chip")): return M_ALU
        if n.startswith(("reel",)): return M_CLAY
        return M_STEEL
    if env == "EnvLogistics":
        if n.startswith("beam"): return M_ORANGE
        if n.startswith(("upright", "perf", "brace", "deck")): return M_GRAPH
        if n.startswith(("rbox", "pbox")): return M_CARD
        if n.startswith(("rtape", "ptape")): return M_CLAY_D
        if n.startswith(("rlabel",)): return M_CLAY
        if n.startswith(("pa_", "pb_")): return mat("pallet_wood", srgb("#a38a66"), rough=0.8)
        if n.startswith(("jack_body", "jack_handle", "jack_grip")): return M_ORANGE
        return M_STEEL
    if env == "EnvRetail":
        if n.startswith(("bottle",)): return mat("glassish", srgb("#9aa39a"), rough=0.15)
        if n.startswith(("can",)): return M_ALU
        if n.startswith(("cereal",)): return M_CLAY
        if n.startswith(("jar",)): return M_CLAY_D
        if n.startswith(("basket",)): return M_ORANGE
        if n.startswith(("pricestrip", "tag")): return M_CLAY
        return M_GRAPH
    if env == "EnvHospitality":
        if n.startswith(("mattress", "duvet", "pillow", "towel")): return M_CLAY
        if n.startswith(("quilt", "mattress_seam")): return M_CLAY_D
        if n.startswith(("headboard", "hb_", "nightstand", "ns_", "bed_base")): return M_WOOD
        if n.startswith(("lamp_shade",)): return mat("shade", srgb("#ffd9b0"), rough=0.6, emit=srgb("#ffb27a"), strength=6)
        if n.startswith(("cloche", "plate", "trolley", "cup")): return M_ALU
        return M_GRAPH
    if env == "EnvAgriculture":
        if "apple" in n and "stem" not in n: return mat("apple", srgb("#b8321c"), rough=0.35)
        if n.startswith(("tr_",)):
            if any(k in n for k in ("rear", "front")) and "fender" not in n: return M_RUBBER
            if n.startswith(("tr_roof", "tr_post", "tr_seat", "tr_column", "tr_wheel", "tr_exhaust", "tr_grille", "tr_hitch")): return M_GRAPH
            return M_ORANGE
        if n.startswith(("canopy",)): return mat("leaf", srgb("#6f7c5c"), rough=0.75)
        if n.startswith(("lettuce",)): return mat("leaf_light", srgb("#93a179"), rough=0.7)
        if n.startswith(("apple",)): return mat("apple", srgb("#b8321c"), rough=0.35)
        if n.startswith(("tree",)): return mat("bark", srgb("#4a3f33"), rough=0.85)
        if n.startswith(("crate", "ladder")): return mat("crate_wood", srgb("#a38a66"), rough=0.8)
        if n.startswith(("furrow",)): return mat("soil", srgb("#3a3129"), rough=0.95)
        return M_CLAY

if JOB in ("env", "envtest"):
    which = argv[1:] or list(ENV_VIEW)
    cycles((1600, 1100) if JOB == "env" else (800, 550), 64 if JOB == "env" else 24)
    os.makedirs(f"{OUT}/env", exist_ok=True)
    for env in which:
        show(env)
        for o in bpy.data.collections[env].all_objects:
            m = env_material(env, o.name)
            if m: assign(o, m)
            # organic shapes read better smooth-shaded
            if o.type == "MESH" and o.name.startswith(("canopy", "lettuce", "apple", "fruit", "leaf", "pillow", "mattress", "duvet")):
                for poly in o.data.polygons: poly.use_smooth = True
        # light rig follows the scene's footprint
        fit_camera(env, ENV_VIEW[env], lens=38, pad={"EnvManufacturing": 0.78}.get(env, 1.0))
        render(f"{OUT}/env/{env[3:].lower()}.webp")
        print("RENDER_DONE", env)
