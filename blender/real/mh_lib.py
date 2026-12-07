"""Shared toolkit for the realistic O'WOW scenes (Blender, headless).

Loads MPFB (MakeHuman for Blender) straight from 3d/vendor without installing it into Blender's
preferences, builds dressed, rigged humans, poses them with IK, imports Poly Haven CC0 props and
lights scenes with a studio HDRI plus area lights.
"""
import bpy, os, sys, math
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, "vendor")
PH = os.path.join(VENDOR, "polyhaven")
MH_HOME = os.path.join(VENDOR, "makehuman")

_mpfb = None


def load_mpfb():
    global _mpfb
    if _mpfb:
        return _mpfb
    real = bpy.utils.extension_path_user

    def fake(package, path="", create=False):
        if "mpfb" in package:
            p = os.path.join(MH_HOME, path) if path else MH_HOME
            os.makedirs(p, exist_ok=True)
            return p
        return real(package, path=path, create=create)

    bpy.utils.extension_path_user = fake
    sys.path.insert(0, os.path.join(VENDOR, "mpfb", "src"))
    import mpfb
    # MPFB reads its add-on preferences; not being installed, hand it the declared defaults instead.
    defaults = {}
    try:
        from mpfb import _preferences as P
        for cls in vars(P).values():
            ann = getattr(cls, "__annotations__", None)
            if isinstance(cls, type) and ann:
                for k, v in ann.items():
                    kw = getattr(v, "keywords", None)
                    if kw is not None:
                        defaults[k] = kw.get("default")
    except Exception as e:
        print("prefs defaults not read:", e)
    defaults.update({"mpfb_user_data": MH_HOME, "mh_user_data": "", "mh_auto_user_data": False})
    mpfb.get_preference = lambda name: defaults.get(name)
    mpfb.register()
    from mpfb.services.humanservice import HumanService
    _mpfb = HumanService
    return HumanService


def lin(hexs):
    h = hexs.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


def reset_scene(width, aspect, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 16
    try:
        sc.cycles.device = "GPU"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
    except Exception:
        pass
    sc.render.resolution_x = width
    sc.render.resolution_y = int(width * aspect)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return sc


def world_hdri(strength=0.6, rot=0.0, tint="#FFFFFF"):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(PH, "hdri", "studio_small_09_2k.exr"))
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
    mix.inputs[7].default_value = lin(tint)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], mix.inputs[6]); nt.links.new(mix.outputs[2], bg.inputs["Color"])
    # camera sees a dark backdrop, lighting still comes from the HDRI
    lp = nt.nodes.new("ShaderNodeLightPath"); dark = nt.nodes.new("ShaderNodeBackground")
    dark.inputs["Color"].default_value = lin("#121211"); dark.inputs["Strength"].default_value = 1.0
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], ms.inputs["Fac"])
    nt.links.new(bg.outputs[0], ms.inputs[1]); nt.links.new(dark.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])


def area(name, loc, energy, size, color="#FFFFFF", target=(0, 0, 1), shape="RECTANGLE", size_y=None):
    d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.color = lin(color)[:3]
    d.shape = shape; d.size = size
    if size_y: d.size_y = size_y
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def spot(name, loc, energy, angle, target, color="#FFFFFF", blend=0.6, radius=0.2):
    d = bpy.data.lights.new(name, "SPOT"); d.energy = energy; d.spot_size = math.radians(angle); d.spot_blend = blend
    d.color = lin(color)[:3]; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def camera(loc, target, lens, focus=None, fstop=4.0, shift_x=0.0, shift_y=0.0, sensor=36):
    cd = bpy.data.cameras.new("C"); cd.lens = lens; cd.sensor_width = sensor; cd.shift_x = shift_x; cd.shift_y = shift_y
    c = bpy.data.objects.new("C", cd); bpy.context.scene.collection.objects.link(c); c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = c
    if focus is not None:
        cd.dof.use_dof = True; cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length; cd.dof.aperture_fstop = fstop
    return c


# ------------------------------------------------------------------ materials
def pbr(name, base, rough=0.5, metal=0.0, coat=0.0, sheen=0.0, sss=0.0, emission=None, estr=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    def s(k, v):
        if k in p.inputs: p.inputs[k].default_value = v
    s("Base Color", lin(base)); s("Roughness", rough); s("Metallic", metal); s("Coat Weight", coat)
    s("Sheen Weight", sheen); s("Subsurface Weight", sss); s("Specular IOR Level", spec)
    if emission: s("Emission Color", lin(emission)); s("Emission Strength", estr)
    return m


def tex_material(name, folder, scale=1.0, rough_mult=1.0, tint=None, box=False):
    """PBR material from a Poly Haven texture folder (diff / rough or arm / nor_gl at 2k).
    box=True maps by object coordinates with box projection (for primitive meshes without good UVs)."""
    d = folder if os.path.isabs(folder) else os.path.join(PH, folder)
    files = []
    for root_, _, fs in os.walk(d):
        files += [os.path.join(root_, f) for f in fs if f.lower().endswith((".jpg", ".png"))]
    def pick(key):
        for f in files:
            if key in os.path.basename(f).lower():
                return f
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale, scale, scale)
    nt.links.new(tc.outputs["Object" if box else "UV"], mp.inputs["Vector"])
    def img(path, cs):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True); n.image.colorspace_settings.name = cs
        if box:
            n.projection = "BOX"; n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    dif = img(pick("diff"), "sRGB")
    if tint:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        mx.inputs[7].default_value = lin(tint); nt.links.new(dif.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], p.inputs["Base Color"])
    else:
        nt.links.new(dif.outputs["Color"], p.inputs["Base Color"])
    r = pick("rough"); arm = pick("_arm")
    if r or arm:
        rn = img(r or arm, "Non-Color")
        src = rn.outputs["Color"]
        if not r:
            sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(rn.outputs["Color"], sp.inputs["Color"]); src = sp.outputs["Green"]
        mth = nt.nodes.new("ShaderNodeMath"); mth.operation = "MULTIPLY"; mth.inputs[1].default_value = rough_mult
        nt.links.new(src, mth.inputs[0]); nt.links.new(mth.outputs[0], p.inputs["Roughness"])
    n = pick("nor_gl")
    if n:
        nn = img(n, "Non-Color"); nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    return m


def give(o, m):
    if o.data and hasattr(o.data, "materials"):
        o.data.materials.clear(); o.data.materials.append(m)
    return o


def active():
    return bpy.context.view_layer.objects.active


def box(size, loc, m, bevel=0.004, rot=(0, 0, 0), name="Box"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = active(); o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new("B", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    for f in o.data.polygons: f.use_smooth = True
    try:
        o.data.shade_auto_smooth() if hasattr(o.data, "shade_auto_smooth") else None
    except Exception:
        pass
    return give(o, m)


def plane(size, loc, m, rot=(0, 0, 0), name="Plane"):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = active(); o.name = name; o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.cube_project(cube_size=1.0); bpy.ops.object.mode_set(mode="OBJECT")
    return give(o, m)


# ------------------------------------------------------------------ Poly Haven props
def prop(name, loc=(0, 0, 0), rot_z=0.0, scale=1.0, rot=None):
    """Import a Poly Haven glTF asset; returns a parent empty placed at loc."""
    d = os.path.join(PH, name)
    gl = [f for f in os.listdir(d) if f.endswith(".gltf")][0]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(d, gl))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + "_root", None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.location = loc; root.rotation_euler = rot if rot else (0, 0, rot_z); root.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    return root, new


def bounds(objs):
    pts = []
    for o in objs:
        if o.type == "MESH":
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


# ------------------------------------------------------------------ humans
SKIN_TINTS = {}


def human(name, sex="male", age=0.45, weight=0.5, muscle=0.55, height=0.5, race=(0.25, 0.55, 0.2),
          skin="young_caucasian_male", hair="short02", eyebrows="eyebrow001", clothes=("male_casualsuit01", "shoes01"),
          eyes_color="brown", proportions=0.6, subdiv=1):
    HS = load_mpfb()
    info = HS._create_default_human_info_dict()
    info["name"] = name
    info["phenotype"].update({"gender": 1.0 if sex == "male" else 0.0, "age": age, "weight": weight, "muscle": muscle,
                              "height": height, "proportions": proportions,
                              "race": {"african": race[0], "caucasian": race[1], "asian": race[2]}})
    info["rig"] = "default"
    info["eyes"] = "high-poly.mhclo"
    info["eyebrows"] = eyebrows + ".mhclo"
    info["eyelashes"] = "eyelashes01.mhclo"
    info["teeth"] = "teeth_base.mhclo"
    info["tongue"] = "tongue01.mhclo"
    info["hair"] = (hair + ".mhclo") if hair else ""
    info["clothes"] = [c + ".mhclo" for c in clothes]
    info["skin_mhmat"] = skin + ".mhmat"
    info["skin_material_type"] = "ENHANCED_SSS"
    info["eyes_material_type"] = "PROCEDURAL_EYES"
    info["clothes_material_type"] = "MAKESKIN"
    st = HS.get_default_deserialization_settings()
    st["subdiv_levels"] = subdiv
    st["scale"] = 0.1
    basemesh = HS.deserialize_from_dict(info, st)
    rig = basemesh.parent if basemesh.parent and basemesh.parent.type == "ARMATURE" else None
    if rig is None:
        for o in bpy.data.objects:
            if o.type == "ARMATURE" and o.name.startswith(name):
                rig = o
    return basemesh, rig


def place(rig, loc, yaw_deg):
    rig.location = loc
    rig.rotation_euler = (0, 0, math.radians(yaw_deg))
    bpy.context.view_layer.update()


def bone_names(rig):
    return [b.name for b in rig.data.bones]


def ik(rig, bone, target_loc, pole_loc=None, chain=2, name=None):
    """IK on `bone` (e.g. lowerarm02.L / hand.L) reaching an empty at target_loc (world)."""
    t = bpy.data.objects.new(name or (rig.name + "_ik_" + bone), None); bpy.context.scene.collection.objects.link(t)
    t.location = target_loc; t.empty_display_size = 0.03
    pb = rig.pose.bones[bone]
    c = pb.constraints.new("IK"); c.target = t; c.chain_count = chain
    if pole_loc is not None:
        p = bpy.data.objects.new((name or bone) + "_pole", None); bpy.context.scene.collection.objects.link(p); p.location = pole_loc
        c.pole_target = p; c.pole_angle = math.radians(-90)
    return t


def look_at(rig, bone, target_loc, influence=1.0):
    t = bpy.data.objects.new(rig.name + "_look", None); bpy.context.scene.collection.objects.link(t); t.location = target_loc
    c = rig.pose.bones[bone].constraints.new("DAMPED_TRACK"); c.target = t; c.track_axis = "TRACK_Y"; c.influence = influence
    return t


def rot(rig, bone, x=0, y=0, z=0):
    pb = rig.pose.bones[bone]; pb.rotation_mode = "XYZ"
    pb.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))


def bone_world(rig, bone, at="head"):
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    return rig.matrix_world @ (pb.head if at == "head" else pb.tail)


def render(out, retries=4):
    """Render a still; on a Metal out-of-memory error (shared GPU) wait and try again."""
    import time
    bpy.context.scene.render.filepath = out
    for attempt in range(retries):
        try:
            bpy.ops.render.render(write_still=True)
            return
        except RuntimeError as e:
            print("RETRY", out, attempt, str(e)[:80], flush=True)
            time.sleep(30)
    raise RuntimeError("render failed after retries: " + out)


# ------------------------------------------------------------------ head mount + phone
import bmesh


def strap_material(color="#E5561F"):
    m = bpy.data.materials.new("Strap"); m.use_nodes = True; nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = lin(color); p.inputs["Roughness"].default_value = 0.82
    p.inputs["Sheen Weight"].default_value = 0.08; p.inputs["Sheen Roughness"].default_value = 0.5
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.inputs["Scale"].default_value = 420; wave.inputs["Distortion"].default_value = 1.5
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 900
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = "ADD"
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"]); nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix.inputs[0]); nt.links.new(noise.outputs["Fac"], mix.inputs[1])
    nt.links.new(mix.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


PLASTIC = None


def _mats():
    global PLASTIC
    if PLASTIC is None:
        PLASTIC = {
            "plastic": pbr("MountPlastic", "#18181A", rough=0.45, spec=0.4),
            "rubber": pbr("Rubber", "#101011", rough=0.8),
            "frame": pbr("PhoneFrame", "#9A9893", rough=0.28, metal=1.0),
            "back": pbr("PhoneBack", "#2A2B2E", rough=0.18, coat=1.0),
            "glass": pbr("LensGlass", "#030303", rough=0.02, coat=1.0, spec=1.0),
            "ring": pbr("LensRing", "#5F5E5A", rough=0.2, metal=1.0),
            "flash": pbr("Flash", "#E9E4D6", rough=0.3, emission="#FFF6E0", estr=0.0),
            "screen": pbr("Screen", "#050506", rough=0.05, coat=1.0),
            "led": pbr("RecLED", "#FF3B2F", rough=0.3, emission="#FF3B2F", estr=8.0),
        }
    return PLASTIC


def rounded_box(name, size, bevel, mat, segments=8):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = active(); o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new("B", "BEVEL"); b.width = bevel; b.segments = segments; b.limit_method = "NONE"
    for f in o.data.polygons: f.use_smooth = True
    o.modifiers.new("WN", "WEIGHTED_NORMAL")
    return give(o, mat)


def cylinder(name, r, depth, mat, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    o = active(); o.name = name
    b = o.modifiers.new("B", "BEVEL"); b.width = min(r, depth) * 0.25; b.segments = 3
    for f in o.data.polygons: f.use_smooth = True
    return give(o, mat)


def phone(M, name="Phone"):
    """A modern phone in landscape. M: world matrix, local X = long side, Z = back (camera side) normal."""
    mt = _mats(); parts = []
    L_, W_, T_ = 0.147, 0.0715, 0.0082
    body = rounded_box(name + "_frame", (L_, W_, T_), 0.0035, mt["frame"]); parts.append(body)
    back = rounded_box(name + "_back", (L_ - 0.003, W_ - 0.003, 0.0012), 0.0025, mt["back"]); back.location = (0, 0, T_ / 2); parts.append(back)
    scr = rounded_box(name + "_screen", (L_ - 0.004, W_ - 0.004, 0.0008), 0.004, mt["screen"]); scr.location = (0, 0, -T_ / 2); parts.append(scr)
    bump = rounded_box(name + "_bump", (0.036, 0.036, 0.0022), 0.008, mt["back"]); bump.location = (L_ / 2 - 0.026, W_ / 2 - 0.024, T_ / 2 + 0.0012); parts.append(bump)
    for i, (dx, dy) in enumerate(((-0.0085, 0.0085), (-0.0085, -0.0085), (0.0085, 0.0))):
        cx, cy = L_ / 2 - 0.026 + dx, W_ / 2 - 0.024 + dy
        ring = cylinder(name + f"_ring{i}", 0.0062, 0.0024, mt["ring"]); ring.location = (cx, cy, T_ / 2 + 0.0026); parts.append(ring)
        gl = cylinder(name + f"_lens{i}", 0.0046, 0.0026, mt["glass"]); gl.location = (cx, cy, T_ / 2 + 0.0029); parts.append(gl)
    fl = cylinder(name + "_flash", 0.0022, 0.0015, mt["flash"]); fl.location = (L_ / 2 - 0.0125, W_ / 2 - 0.040, T_ / 2 + 0.0024); parts.append(fl)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for p_ in parts: p_.parent = root
    root.matrix_world = M
    return root


def _strip_mesh(name, center, a, b, n_axis, radius, width, arc=(0, 2 * math.pi), segs=96):
    """Closed (or open) strip of quads around `center` in the plane spanned by a, b; width along n_axis."""
    bm = bmesh.new(); rows = []
    closed = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
    count = segs if closed else segs + 1
    for i in range(count):
        t = arc[0] + (arc[1] - arc[0]) * i / segs
        p = center + (a * math.cos(t) + b * math.sin(t)) * radius
        rows.append((bm.verts.new(p - n_axis * width / 2), bm.verts.new(p + n_axis * width / 2)))
    for i in range(len(rows) - (0 if closed else 1)):
        a0, a1 = rows[i]; b0, b1 = rows[(i + 1) % len(rows)]
        bm.faces.new((a0, b0, b1, a1))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for f in o.data.polygons: f.use_smooth = True
    return o


def headmount(rig, body, eyes, tilt=12.0, phone_down=24.0, strap_color="#E5561F", offset=0.009, with_phone=True, led=True):
    """Elastic head strap (band + over-the-top strap), front plate, clamp and phone on the wearer's forehead."""
    dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    pb = rig.pose.bones["head"]
    h0 = rig.matrix_world @ pb.head; h1 = rig.matrix_world @ pb.tail
    up = (h1 - h0).normalized()
    ev = eyes.evaluated_get(dg); me = ev.to_mesh()
    ec = sum((eyes.matrix_world @ v.co for v in me.vertices), Vector()) / max(1, len(me.vertices)); ev.to_mesh_clear()
    fwd = (ec - h0); fwd = (fwd - up * fwd.dot(up)).normalized()
    side = fwd.cross(up).normalized()
    t = math.radians(tilt)
    n = (up * math.cos(t) - fwd * math.sin(t)).normalized()
    f2 = (fwd - n * fwd.dot(n)).normalized(); s2 = n.cross(f2).normalized()
    eye_h = (ec - h0).dot(up)
    C = h0 + up * (eye_h + 0.052)
    smat = strap_material(strap_color)
    band = _strip_mesh("StrapBand", C, f2, s2, n, 0.16, 0.03)
    sw = band.modifiers.new("SW", "SHRINKWRAP"); sw.target = body; sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.offset = offset
    so = band.modifiers.new("SO", "SOLIDIFY"); so.thickness = 0.0032; so.offset = 1
    band.modifiers.new("SM", "SMOOTH").iterations = 4
    give(band, smat)
    top = _strip_mesh("StrapTop", C + n * 0.0, s2, n, f2, 0.16, 0.026, arc=(0.08, math.pi - 0.08), segs=64)
    sw = top.modifiers.new("SW", "SHRINKWRAP"); sw.target = body; sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.offset = offset + 0.002
    so = top.modifiers.new("SO", "SOLIDIFY"); so.thickness = 0.0032; so.offset = 1
    top.modifiers.new("SM", "SMOOTH").iterations = 4
    give(top, smat)
    # forehead point on the evaluated skin
    bev = body.evaluated_get(dg)
    probe = body.matrix_world.inverted() @ (C + f2 * 0.25)
    ok, loc, nor, _ = bev.closest_point_on_mesh(probe)
    P = body.matrix_world @ loc
    N = (body.matrix_world.to_3x3() @ nor).normalized()
    N = (N - n * N.dot(n) * 0.5).normalized()
    mt = _mats()
    # front plate (on the band) and buckle
    X = s2; Z = N; Y = Z.cross(X).normalized(); X = Y.cross(Z).normalized()
    R = Matrix((X, Y, Z)).transposed().to_4x4()
    plate = rounded_box("MountPlate", (0.062, 0.038, 0.007), 0.003, mt["plastic"])
    plate.matrix_world = Matrix.Translation(P + N * (offset + 0.0065)) @ R
    hinge = cylinder("MountHinge", 0.0065, 0.03, mt["plastic"])
    hinge.matrix_world = Matrix.Translation(P + N * (offset + 0.015) - Y * 0.012) @ R @ Matrix.Rotation(math.radians(90), 4, "Y")
    if not with_phone:
        return P, N
    # phone tilted down toward the hands
    d = math.radians(phone_down)
    Zp = (N * math.cos(d) - Y * math.sin(d)).normalized()   # camera side, tilted down
    Xp = X; Yp = Zp.cross(Xp).normalized(); Xp = Yp.cross(Zp).normalized()
    Rp = Matrix((Xp, Yp, Zp)).transposed().to_4x4()
    centre = P + N * (offset + 0.034) + Y * 0.022
    arm = rounded_box("MountArm", (0.012, 0.03, 0.012), 0.003, mt["plastic"])
    arm.matrix_world = Matrix.Translation(P + N * (offset + 0.02) + Y * 0.008) @ R
    clamp = rounded_box("Clamp", (0.06, 0.082, 0.012), 0.004, mt["plastic"])
    clamp.matrix_world = Matrix.Translation(centre - Zp * 0.009) @ Rp
    for sgn in (-1, 1):
        jaw = rounded_box("ClampJaw", (0.03, 0.008, 0.016), 0.002, mt["rubber"])
        jaw.matrix_world = Matrix.Translation(centre + Yp * sgn * 0.0395 - Zp * 0.002) @ Rp
    ph = phone(Matrix.Translation(centre + Zp * 0.0005) @ Rp)
    if led:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.0018)
        l = active(); give(l, mt["led"]); l.location = P + N * (offset + 0.011) + X * 0.024 + Y * 0.012
    lens_pos = centre + Zp * 0.008 + Xp * (0.147 / 2 - 0.026) + Yp * (0.0715 / 2 - 0.024)
    return lens_pos, Zp


def tint_skin(body, color="#C89A74", amount=0.55):
    """Warm the skin: multiply-mix the skin diffuse texture toward a tan tone (body material only)."""
    for slot in body.material_slots:
        m = slot.material
        if not m or not m.use_nodes:
            continue
        trees = [m.node_tree] + [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]
        for nt in trees:
          for n in list(nt.nodes):
            if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower():
                for link in list(n.outputs["Color"].links):
                    to = link.to_socket
                    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
                    mx.inputs["Factor"].default_value = amount; mx.inputs[7].default_value = lin(color)
                    nt.links.remove(link)
                    nt.links.new(n.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], to)


def brown_eyes(rig, major="#3B2416", minor="#6B4423"):
    """Set procedural iris colors on the character's eyes to brown."""
    for o in bpy.data.objects:
        if o.name.startswith(rig.name + ".") and "high-poly" in o.name:
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.use_nodes:
                    continue
                stack = [m.node_tree]
                while stack:
                    nt = stack.pop()
                    for n in nt.nodes:
                        for inp in n.inputs:
                            nm = inp.name.lower()
                            if "iris" in nm and "color" in nm and inp.type == "RGBA":
                                inp.default_value = lin(minor if "minor" in nm else major)
                        if n.type == "GROUP" and n.node_tree:
                            stack.append(n.node_tree)


def local(rig, v):
    bpy.context.view_layer.update()
    return rig.matrix_world @ Vector(v)


def held_mount(center, toward, strap_color="#E5561F"):
    """A head mount held in the hand: strap loop, over-the-top strap, front plate, clamp and phone facing `toward`."""
    toward = Vector(toward).normalized()
    up = Vector((0, 0, 1))
    tilt = math.radians(28)                         # loop tilted so the viewer sees it open
    n = (up * math.cos(tilt) + toward * math.sin(tilt)).normalized()   # loop normal
    f = (toward - n * toward.dot(n)).normalized()   # front of the loop (phone side)
    s = n.cross(f).normalized()
    smat = strap_material(strap_color)
    loop = _strip_mesh("HeldLoop", Vector(center), f, s, n, 0.1, 0.03)
    loop.scale = (1, 1, 1)
    so = loop.modifiers.new("SO", "SOLIDIFY"); so.thickness = 0.0032
    give(loop, smat)
    # squash into a head-shaped oval
    for v in loop.data.vertices:
        d = v.co - Vector(center)
        v.co = Vector(center) + f * d.dot(f) * 1.1 + s * d.dot(s) * 0.92 + n * d.dot(n)
    top = _strip_mesh("HeldTop", Vector(center), s, n, f, 0.092, 0.024, arc=(0.0, math.pi), segs=48)
    so = top.modifiers.new("SO", "SOLIDIFY"); so.thickness = 0.0032
    give(top, smat)
    mt = _mats()
    P = Vector(center) + f * 0.11
    X = s; Z = f; Y = Z.cross(X).normalized(); X = Y.cross(Z).normalized()
    R = Matrix((X, Y, Z)).transposed().to_4x4()
    plate = rounded_box("HeldPlate", (0.062, 0.038, 0.007), 0.003, mt["plastic"]); plate.matrix_world = Matrix.Translation(P + f * 0.004) @ R
    d = math.radians(15)
    Zp = (f * math.cos(d) - Y * math.sin(d)).normalized(); Yp = Zp.cross(X).normalized(); Xp = Yp.cross(Zp).normalized()
    Rp = Matrix((Xp, Yp, Zp)).transposed().to_4x4()
    centre = P + f * 0.03 + Y * 0.018
    arm = rounded_box("HeldArm", (0.012, 0.03, 0.012), 0.003, mt["plastic"]); arm.matrix_world = Matrix.Translation(P + f * 0.016 + Y * 0.008) @ R
    clamp = rounded_box("HeldClamp", (0.06, 0.082, 0.012), 0.004, mt["plastic"]); clamp.matrix_world = Matrix.Translation(centre - Zp * 0.009) @ Rp
    for sgn in (-1, 1):
        jaw = rounded_box("HeldJaw", (0.03, 0.008, 0.016), 0.002, mt["rubber"]); jaw.matrix_world = Matrix.Translation(centre + Yp * sgn * 0.0395 - Zp * 0.002) @ Rp
    phone(Matrix.Translation(centre + Zp * 0.0005) @ Rp, name="HeldPhone")
    return P


def relaxed_arms(rig, spread=0.21, z=0.86, fwd=-0.04, sides=("L", "R")):
    out = []
    for side in sides:
        sx = 1 if side == "L" else -1
        t = local(rig, (sx * spread, fwd, z)); p = local(rig, (sx * 0.35, 0.35, 1.1))
        out.append(ik(rig, f"lowerarm02.{side}", t, pole_loc=p, chain=4, name=f"{rig.name}_{side}_relax"))
    return out


def parent_bone(objs, rig, bone):
    """Parent top-level objects to a pose bone, keeping where they are now (so they follow the animation)."""
    bpy.context.view_layer.update()
    for o in objs:
        if o.parent is None and o.type != "ARMATURE":
            mw = o.matrix_world.copy()
            o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone
            bpy.context.view_layer.update()
            o.matrix_world = mw


def parent_keep(objs, parent):
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = parent
        bpy.context.view_layer.update()
        o.matrix_world = mw


# ------------------------------------------------------------------ looping motion
MOTION = []


def wave(t, amp, cycles=1, phase=0.0):
    return amp * math.sin(2 * math.pi * (cycles * t + phase))


def move(obj, fn):
    """fn(t) -> (dx, dy, dz) world offset, t in [0, 1) over the loop."""
    MOTION.append(("loc", obj, Vector(obj.location), fn))


def turn(obj, fn):
    """fn(t) -> (rx, ry, rz) degrees added to the object's rotation."""
    MOTION.append(("rot", obj, Vector(obj.rotation_euler), fn))


def sway(rig, bone, fn):
    """fn(t) -> (x, y, z) degrees added to the bone's current rotation."""
    pb = rig.pose.bones[bone]; pb.rotation_mode = "XYZ"
    MOTION.append(("bone", pb, Vector(pb.rotation_euler), fn, rig))


def bake_motion(frames):
    for f in range(frames):
        t = f / frames
        for m in MOTION:
            kind = m[0]
            if kind == "loc":
                _, o, base, fn = m; o.location = base + Vector(fn(t)); o.keyframe_insert("location", frame=f + 1)
            elif kind == "rot":
                _, o, base, fn = m; d = fn(t)
                o.rotation_euler = (base.x + math.radians(d[0]), base.y + math.radians(d[1]), base.z + math.radians(d[2]))
                o.keyframe_insert("rotation_euler", frame=f + 1)
            else:
                _, pb, base, fn, rig = m; d = fn(t)
                pb.rotation_euler = (base.x + math.radians(d[0]), base.y + math.radians(d[1]), base.z + math.radians(d[2]))
                pb.keyframe_insert("rotation_euler", frame=f + 1)
    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = frames; sc.frame_set(1)


def render_anim(out_dir, frames, fps=24):
    sc = bpy.context.scene
    bake_motion(frames)
    sc.render.fps = fps
    sc.render.use_persistent_data = True
    os.makedirs(out_dir, exist_ok=True)
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(out_dir, "f_")
    bpy.ops.render.render(animation=True)
