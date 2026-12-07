"""Detailed six-axis industrial arm for the V4 renders — posable.

Every link hangs off an empty (J1..J6) so the arm can be posed with angles, and `reach()` solves the
angles analytically for a tool pointing straight down. Cast links are tapered "stadium" slabs with
rounded edges; joints carry bolt circles, finned servo motors, seals and axis labels; a cable dress
pack is routed through clamps after posing.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler

R90 = math.pi / 2


# ------------------------------------------------------------------ geometry helpers
def _link(o, parent, col):
    col.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def _finish(o, mat, smooth=True, bevel=None, segs=3, angle=None, wn=True):
    if bevel:
        b = o.modifiers.new("B", "BEVEL"); b.width = bevel; b.segments = segs
        b.limit_method = "ANGLE"
        if angle: b.angle_limit = angle
        b.harden_normals = False
    if smooth:
        for f in o.data.polygons: f.use_smooth = True
    if wn:
        w = o.modifiers.new("WN", "WEIGHTED_NORMAL"); w.keep_sharp = True
    if mat:
        o.data.materials.append(mat)
    return o


def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return bpy.data.objects.new(name, me)


def lathe(name, prof, col, parent=None, mat=None, segs=64, loc=(0, 0, 0), rot=(0, 0, 0), bevel=None):
    """Surface of revolution about local Z from a (r, z) profile (closed at the axis if r == 0)."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for i in range(segs): bm.faces.new((a[0], b[i], b[(i + 1) % segs]))
        elif len(b) == 1:
            for i in range(segs): bm.faces.new((a[i], b[0], a[(i + 1) % segs]))
        else:
            for i in range(segs): bm.faces.new((a[i], b[i], b[(i + 1) % segs], a[(i + 1) % segs]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _link(mesh_obj(name, bm), parent, col); o.location = loc; o.rotation_euler = rot
    return _finish(o, mat, bevel=bevel, segs=2)


def rbox(name, size, col, parent=None, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.01, segs=4):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = _link(mesh_obj(name, bm), parent, col); o.location = loc; o.rotation_euler = rot
    return _finish(o, mat, bevel=bevel, segs=segs)


def cyl(name, r, depth, col, parent=None, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), verts=48, bevel=None, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r2 if r2 is not None else r, depth=depth)
    o = _link(mesh_obj(name, bm), parent, col); o.location = loc; o.rotation_euler = rot
    return _finish(o, mat, bevel=bevel if bevel is not None else min(r, depth) * 0.12, segs=2, angle=math.radians(40))


def hexbolt(name, s, col, parent=None, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), washer=True, mat_w=None):
    """Hex head (across flats ~ s) with chamfer and an optional washer; axis = local Z, head up."""
    h = cyl(name, s * 0.58, s * 0.62, col, parent, mat, loc=loc, rot=rot, verts=6, bevel=s * 0.08)
    h.location = Vector(loc) + (Euler(rot).to_matrix() @ Vector((0, 0, s * 0.31 + (s * 0.08 if washer else 0))))
    if washer:
        cyl(name + "_w", s * 0.85, s * 0.12, col, parent, mat_w or mat, loc=Vector(loc) + (Euler(rot).to_matrix() @ Vector((0, 0, s * 0.06))), rot=rot, verts=32)
    return h


def socket_screw(name, s, col, parent=None, mat=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Socket-head cap screw seen from above: low cylinder with a dark hex recess."""
    lathe(name, [(0, s * 0.4), (s * 0.28, s * 0.4), (s * 0.28, s * 0.47), (s * 0.5, s * 0.5), (s * 0.52, s * 0.45), (s * 0.52, 0.0), (0, 0.0)],
          col, parent, mat, segs=24, loc=loc, rot=rot)


def bolt_ring(prefix, col, parent, mat, center, rot, radius, n, s, phase=0.0, kind="socket"):
    M = Euler(rot).to_matrix()
    for i in range(n):
        a = phase + 2 * math.pi * i / n
        p = Vector(center) + M @ Vector((math.cos(a) * radius, math.sin(a) * radius, 0))
        if kind == "socket":
            socket_screw(f"{prefix}{i}", s, col, parent, mat, loc=p, rot=rot)
        else:
            hexbolt(f"{prefix}{i}", s, col, parent, mat, loc=p, rot=rot)


def stadium(name, L, r0, r1, thick, col, parent=None, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.02, segs=40):
    """Tapered slab: two circles (r0 at x=0, r1 at x=L) joined by tangents, extruded along Y by `thick`."""
    s = (r0 - r1) / L
    c = math.sqrt(max(0.0, 1 - s * s))
    a_up = math.atan2(c, s)
    pts = []
    for i in range(segs + 1):            # circle 0, CCW from a_up through pi to 2pi - a_up
        a = a_up + (2 * math.pi - 2 * a_up) * i / segs
        pts.append((r0 * math.cos(a), r0 * math.sin(a)))
    for i in range(segs + 1):            # circle 1, CCW from -a_up through 0 to a_up
        a = -a_up + (2 * a_up) * i / segs
        pts.append((L + r1 * math.cos(a), r1 * math.sin(a)))
    bm = bmesh.new()
    vs = [bm.verts.new((x, -thick / 2, z)) for x, z in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y += thick
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _link(mesh_obj(name, bm), parent, col); o.location = loc; o.rotation_euler = rot
    return _finish(o, mat, bevel=bevel, segs=5, angle=math.radians(50))


def finned_motor(name, r, length, col, parent, mats, loc, rot, fins=8):
    """Servo motor along local Z: finned housing, end cap with encoder, square flange + screws, connector."""
    M = Euler(rot).to_matrix(); P = Vector(loc)
    at = lambda z: P + M @ Vector((0, 0, z))
    rbox(name + "_flange", (r * 2.3, r * 2.3, r * 0.35), col, parent, mats["graphite"], loc=at(r * 0.17), rot=rot, bevel=r * 0.18)
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        socket_screw(f"{name}_fs{i}", r * 0.22, col, parent, mats["black"], loc=P + M @ Vector((x * r * 0.86, y * r * 0.86, r * 0.35)), rot=rot)
    body = [(0, r * 0.35), (r, r * 0.35)]
    span = length - r * 0.9
    for k in range(fins):
        z0 = r * 0.4 + span * k / fins
        body += [(r, z0), (r * 1.12, z0 + span * 0.12), (r * 1.12, z0 + span * 0.5 / fins * 1.6), (r, z0 + span / fins * 0.95)]
    body += [(r, length - r * 0.45), (r * 0.94, length - r * 0.2), (r * 0.78, length), (0, length)]
    lathe(name, body, col, parent, mats["graphite"], segs=48, loc=loc, rot=rot)
    lathe(name + "_enc", [(0, length), (r * 0.62, length), (r * 0.62, length + r * 0.25), (r * 0.5, length + r * 0.32), (0, length + r * 0.32)],
          col, parent, mats["black"], segs=40, loc=loc, rot=rot)
    # power connector on the side with a short cable stub
    side = M @ Vector((1, 0, 0))
    cp = at(length * 0.72) + side * r * 1.05
    crot = (M @ Euler((0, R90, 0)).to_matrix()).to_euler()
    lathe(name + "_conn", [(0, 0), (r * 0.32, 0), (r * 0.32, r * 0.35), (r * 0.36, r * 0.38), (r * 0.36, r * 0.62), (r * 0.26, r * 0.66), (0, r * 0.66)],
          col, parent, mats["alu"], segs=24, loc=cp, rot=crot)


def text_label(name, txt, size, col, parent, mat, loc, rot):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = txt; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.extrude = 0.0003
    o = bpy.data.objects.new(name, cu); _link(o, parent, col); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mat)
    return o


def warning_tri(name, size, col, parent, mats, loc, rot):
    bm = bmesh.new()
    pts = [(0, size * 0.6), (-size * 0.52, -size * 0.3), (size * 0.52, -size * 0.3)]
    f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts])
    bmesh.ops.inset_region(bm, faces=[f], thickness=size * 0.09)
    o = _link(mesh_obj(name, bm), parent, col); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mats["yellow"]); o.data.materials.append(mats["black"])
    for p in o.data.polygons:
        p.material_index = 0 if p.index == 0 else 1          # inner face yellow, border black
    # exclamation mark
    M = Euler(rot).to_matrix()
    rbox(name + "_bar", (size * 0.07, size * 0.26, 0.0006), col, parent, mats["black"], loc=Vector(loc) + M @ Vector((0, size * 0.06, 0.0004)), rot=rot, bevel=0)
    rbox(name + "_dot", (size * 0.07, size * 0.07, 0.0006), col, parent, mats["black"], loc=Vector(loc) + M @ Vector((0, -size * 0.15, 0.0004)), rot=rot, bevel=0)
    return o


def empty(name, col, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.05
    _link(e, parent, col); e.location = loc
    return e


# ------------------------------------------------------------------ the arm
class Arm:
    # kinematic constants (metres, before `scale`)
    H1 = 0.15      # base top (J1 bearing)
    A1 = 0.15      # J2 forward offset
    H2 = 0.31      # J2 height above J1 bearing
    L2 = 0.64      # lower arm
    L3 = 0.62      # forearm (J3 -> J5)
    D6 = 0.11      # J5 -> tool flange
    TOOL = 0.19    # flange -> fingertip centre

    def __init__(self, name, col, mats, base_loc=(0, 0, 0), base_yaw=0.0, scale=1.0, gripper=True, payload=None):
        self.name, self.col, self.m, self.scale = name, col, mats, scale
        self.root = empty(name, col, None, base_loc)
        self.root.rotation_euler = (0, 0, base_yaw); self.root.scale = (scale,) * 3
        self.anchors = []      # (empty, side-offset) cable route points, in order
        self._build_base()
        self._build_turret()
        self._build_lower()
        self._build_elbow()
        self._build_wrist(gripper, payload)
        self.pose(0, 0, 0, 0, 0, 0)

    # ---------------- base (fixed)
    def _build_base(self):
        n, c, m, R = self.name, self.col, self.m, self.root
        lathe(n + "_foot", [(0, 0), (0.27, 0), (0.27, 0.028), (0.255, 0.034), (0.235, 0.034), (0.225, 0.05), (0.215, 0.11), (0.205, 0.13),
                            (0.2, self.H1), (0, self.H1)], c, R, m["orange"], segs=96)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            hexbolt(f"{n}_anchor{i}", 0.04, c, R, m["black"], loc=(math.cos(a) * 0.248, math.sin(a) * 0.248, 0.034), mat_w=m["steel"])
        # rear connector panel + plugs + cables to the floor
        rbox(n + "_cpanel", (0.07, 0.17, 0.09), c, R, m["graphite"], loc=(-0.215, 0, 0.075), bevel=0.012)
        for i, y in enumerate((-0.045, 0.045)):
            lathe(f"{n}_plug{i}", [(0, 0), (0.03, 0), (0.03, 0.02), (0.034, 0.024), (0.034, 0.06), (0.024, 0.07), (0.018, 0.09), (0, 0.09)],
                  c, R, m["alu"] if i == 0 else m["graphite"], segs=32, loc=(-0.25, y, 0.075), rot=(0, -R90, 0))
        text_label(n + "_lblJ1", "J1", 0.032, c, R, m["white"], (0.0, -0.2165, 0.085), (R90, 0, 0)).rotation_euler = (R90, 0, 0)
        self.base_cables = [Vector((-0.34, -0.045, 0.075)), Vector((-0.34, 0.045, 0.075))]

    # ---------------- turret (J1)
    def _build_turret(self):
        n, c, m = self.name, self.col, self.m
        self.j1 = J = empty(n + "_J1", c, self.root, (0, 0, self.H1))
        lathe(n + "_ring", [(0, 0), (0.205, 0), (0.205, 0.035), (0.195, 0.045), (0, 0.045)], c, J, m["graphite"], segs=96)
        lathe(n + "_turret", [(0, 0.045), (0.19, 0.045), (0.19, 0.06), (0.175, 0.08), (0, 0.08)], c, J, m["orange"], segs=96)
        # cast turret body that carries the shoulder
        st = stadium(n + "_tbody", self.A1 + 0.04, 0.17, 0.155, 0.3, c, J, m["orange"], loc=(-0.04, 0, self.H2), rot=(0, 0, 0), bevel=0.03)
        rbox(n + "_tneck", (0.3, 0.3, self.H2 - 0.06), c, J, m["orange"], loc=(0.0, 0, 0.06 + (self.H2 - 0.06) / 2 - 0.02), bevel=0.06, segs=6)
        # J2 bearing housings either side
        for s, side in ((1, "l"), (-1, "r")):
            lathe(f"{n}_j2house_{side}", [(0, 0), (0.15, 0), (0.15, 0.03), (0.14, 0.04), (0.105, 0.045), (0, 0.045)], c, J, m["orange"],
                  segs=72, loc=(self.A1, s * 0.15, self.H2), rot=(-s * R90, 0, 0))
        # J1 motor at the back, J2 motor on the right side
        finned_motor(n + "_m1", 0.058, 0.17, c, J, m, loc=(-0.2, 0.08, 0.16), rot=(0, 0, 0), fins=6)
        finned_motor(n + "_m2", 0.072, 0.2, c, J, m, loc=(self.A1, -0.2, self.H2), rot=(R90, 0, 0), fins=7)
        bolt_ring(n + "_j2b", c, J, m["black"], (self.A1, 0.195, self.H2), (-R90, 0, 0), 0.125, 10, 0.016)
        warning_tri(n + "_warn1", 0.07, c, J, m, (0.11, 0.0, self.H2 + 0.165), (0, 0, 0))
        self.anchors.append(empty(n + "_ca0", c, J, (-0.17, 0.0, 0.22)))

    # ---------------- lower arm (J2)
    def _build_lower(self):
        n, c, m = self.name, self.col, self.m
        self.j2 = J = empty(n + "_J2", c, self.j1, (self.A1, 0, self.H2))
        J.rotation_mode = "XYZ"
        # link runs along local +Z
        stadium(n + "_upper", self.L2, 0.135, 0.11, 0.2, c, J, m["orange"], rot=(0, -R90, 0), bevel=0.035)
        # recessed side covers + screws, both sides
        for s, side in ((1, "l"), (-1, "r")):
            stadium(f"{n}_ucover_{side}", self.L2 * 0.62, 0.07, 0.06, 0.012, c, J, m["orange_d"], loc=(0, s * 0.104, self.L2 * 0.2), rot=(0, -R90, 0), bevel=0.004)
            for k in range(4):
                z = self.L2 * 0.2 + (k // 2) * self.L2 * 0.62 + (-0.045 if k % 2 == 0 else 0.045) * 0
                xx = (-0.045, 0.045)[k % 2]
                socket_screw(f"{n}_ucs_{side}{k}", 0.012, c, J, m["black"], loc=(xx * 0.0 + (0.05 if k % 2 else -0.05), s * 0.111, self.L2 * 0.2 + (k // 2) * self.L2 * 0.62),
                             rot=(-s * R90, 0, 0))
            lathe(f"{n}_j2cap_{side}", [(0, 0), (0.12, 0), (0.12, 0.012), (0.1, 0.022), (0, 0.022)], c, J, m["graphite"], segs=72,
                  loc=(0, s * 0.1, 0), rot=(-s * R90, 0, 0))
        bolt_ring(n + "_j2cb", c, J, m["black"], (0, 0.122, 0), (-R90, 0, 0), 0.085, 8, 0.012, phase=0.2)
        text_label(n + "_lblJ2", "J2", 0.045, c, J, m["white"], (0.0, 0.1235, 0.0), (-R90, 0, R90 * 2)).rotation_euler = (R90, 0, R90 * 2)
        text_label(n + "_lblJ3", "J3", 0.036, c, J, m["white"], (0.0, 0.1125, self.L2 * 0.62), (R90, R90, R90 * 2))
        warning_tri(n + "_warn2", 0.06, c, J, m, (-0.125, 0.0, self.L2 * 0.45), (0, -R90, 0))
        self.anchors.append(empty(n + "_ca1", c, J, (-0.11, 0.06, self.L2 * 0.28)))
        self.anchors.append(empty(n + "_ca2", c, J, (-0.1, 0.05, self.L2 * 0.78)))

    # ---------------- elbow + forearm (J3, J4)
    def _build_elbow(self):
        n, c, m = self.name, self.col, self.m
        self.j3 = J = empty(n + "_J3", c, self.j2, (0, 0, self.L2))
        J.rotation_mode = "XYZ"
        lathe(n + "_j3hub", [(0, -0.12), (0.112, -0.12), (0.112, 0.12), (0, 0.12)], c, J, m["orange"], segs=72, rot=(R90, 0, 0), bevel=0.012)
        for s, side in ((1, "l"), (-1, "r")):
            lathe(f"{n}_j3cap_{side}", [(0, 0), (0.095, 0), (0.095, 0.01), (0.08, 0.02), (0, 0.02)], c, J, m["graphite"], segs=64,
                  loc=(0, s * 0.12, 0), rot=(-s * R90, 0, 0))
        bolt_ring(n + "_j3b", c, J, m["black"], (0, 0.14, 0), (-R90, 0, 0), 0.065, 6, 0.01)
        # housing behind the elbow carrying the wrist motors
        rbox(n + "_ehouse", (0.3, 0.2, 0.19), c, J, m["orange"], loc=(-0.11, 0, 0.0), bevel=0.06, segs=6)
        for k, (y, z) in enumerate(((-0.055, 0.04), (0.055, 0.04), (0.0, -0.045))):
            finned_motor(f"{n}_mw{k}", 0.042, 0.13, c, J, m, loc=(-0.26, y, z), rot=(0, -R90, 0), fins=5)
        finned_motor(n + "_m3", 0.06, 0.15, c, J, m, loc=(0, -0.14, 0), rot=(R90, 0, 0), fins=6)
        # forearm (roll axis J4 along +X)
        self.j4 = J4 = empty(n + "_J4", c, J, (0.1, 0, 0))
        J4.rotation_mode = "XYZ"
        lathe(n + "_j4seal", [(0, -0.012), (0.098, -0.012), (0.098, 0.012), (0, 0.012)], c, J4, m["graphite"], segs=72, rot=(0, R90, 0))
        L = self.L3 - 0.1
        prof = [(0, 0.012), (0.095, 0.012), (0.095, 0.05), (0.088, 0.09)]
        for k in range(3):
            z0 = 0.11 + k * (L - 0.22) / 3
            prof += [(0.088 - k * 0.006, z0), (0.081 - k * 0.006, z0 + 0.006), (0.084 - k * 0.006, z0 + 0.012)]
        prof += [(0.07, L - 0.1), (0.07, L - 0.08), (0, L - 0.08)]
        lathe(n + "_forearm", prof, c, J4, m["orange"], segs=72, rot=(0, R90, 0))
        text_label(n + "_lblJ4", "J4", 0.03, c, J4, m["white"], (0.16, 0, 0.0885), (0, 0, 0))
        self.anchors.append(empty(n + "_ca3", c, J, (-0.05, 0.0, 0.13)))
        self.anchors.append(empty(n + "_ca4", c, J4, (L * 0.5, 0.0, 0.105)))

    # ---------------- wrist (J5) + flange (J6) + tool
    def _build_wrist(self, gripper, payload):
        n, c, m = self.name, self.col, self.m
        L = self.L3 - 0.1
        self.j5 = J = empty(n + "_J5", c, self.j4, (L, 0, 0))
        J.rotation_mode = "XYZ"
        for s, side in ((1, "l"), (-1, "r")):
            stadium(f"{n}_fork_{side}", 0.1, 0.072, 0.065, 0.028, c, self.j4, m["orange"], loc=(L - 0.1, s * 0.064, 0), rot=(0, 0, 0), bevel=0.01)
        lathe(n + "_j5hub", [(0, -0.05), (0.06, -0.05), (0.06, 0.05), (0, 0.05)], c, J, m["graphite"], segs=56, rot=(R90, 0, 0), bevel=0.006)
        # tool axis along local +X
        lathe(n + "_wbody", [(0, 0.0), (0.058, 0.0), (0.056, 0.06), (0.05, 0.08), (0.05, self.D6 - 0.012), (0, self.D6 - 0.012)], c, J, m["orange"],
              segs=56, rot=(0, R90, 0))
        self.j6 = J6 = empty(n + "_J6", c, J, (self.D6 - 0.012, 0, 0))
        J6.rotation_mode = "XYZ"
        lathe(n + "_flange", [(0, 0), (0.052, 0), (0.052, 0.012), (0, 0.012)], c, J6, m["alu"], segs=56, rot=(0, R90, 0), bevel=0.002)
        bolt_ring(n + "_flb", c, J6, m["black"], (0.012, 0, 0), (0, R90, 0), 0.038, 6, 0.008)
        self.tcp = empty(n + "_TCP", c, J6, (0.012 + self.TOOL, 0, 0))
        if not gripper:
            return
        G = 0.012
        # status LED ring between flange and gripper (the deployment glow)
        lathe(n + "_ledring", [(0.036, G), (0.05, G), (0.05, G + 0.008), (0.036, G + 0.008)], c, J6, m["led"], segs=56, rot=(0, R90, 0))
        lathe(n + "_adapter", [(0, G + 0.008), (0.045, G + 0.008), (0.045, G + 0.03), (0, G + 0.03)], c, J6, m["graphite"], segs=48, rot=(0, R90, 0), bevel=0.003)
        rbox(n + "_gbody", (0.07, 0.14, 0.075), c, J6, m["alu_d"], loc=(G + 0.065, 0, 0), bevel=0.008)
        rbox(n + "_grail", (0.012, 0.16, 0.05), c, J6, m["black"], loc=(G + 0.104, 0, 0), bevel=0.003)
        # wrist camera
        rbox(n + "_cam", (0.04, 0.03, 0.05), c, J6, m["black"], loc=(G + 0.06, 0, 0.065), bevel=0.006)
        lathe(n + "_camlens", [(0, 0), (0.011, 0), (0.011, 0.008), (0.008, 0.01), (0, 0.01)], c, J6, m["glass"], segs=32,
              loc=(G + 0.08, 0, 0.065), rot=(0, R90, 0))
        # pneumatic fittings
        for s in (1, -1):
            cyl(f"{n}_fit{s}", 0.006, 0.02, c, J6, m["alu"], loc=(G + 0.05, s * 0.05, -0.045), rot=(0, 0, 0), verts=16)
        self.fingers = []
        for s, side in ((1, "a"), (-1, "b")):
            fe = empty(f"{n}_finger_{side}", c, J6, (G + 0.11, s * 0.04, 0))
            rbox(f"{n}_fcar_{side}", (0.02, 0.034, 0.05), c, fe, m["alu"], loc=(0.0, 0, 0), bevel=0.004)
            rbox(f"{n}_fing_{side}", (0.085, 0.014, 0.034), c, fe, m["alu"], loc=(0.05, -s * 0.004, 0), bevel=0.004)
            rbox(f"{n}_fpad_{side}", (0.05, 0.004, 0.03), c, fe, m["rubber"], loc=(0.065, -s * 0.0125, 0), bevel=0.0015)
            self.fingers.append((fe, s))
        self.anchors.append(empty(n + "_ca5", c, J, (0.03, 0.0, 0.075)))

    # ---------------- posing
    def pose(self, a1, a2, a3, a4, a5, a6, grip=0.04):
        self.j1.rotation_euler = (0, 0, a1)
        self.j2.rotation_euler = (0, a2, 0)
        self.j3.rotation_euler = (0, a3, 0)
        self.j4.rotation_euler = (a4, 0, 0)
        self.j5.rotation_euler = (0, a5, 0)
        self.j6.rotation_euler = (a6, 0, 0)
        for fe, s in getattr(self, "fingers", []):
            fe.location.y = s * grip
        bpy.context.view_layer.update()

    def reach(self, target, tool_yaw=0.0, grip=0.04, elbow_up=True):
        """Tool pointing straight down with the fingertip centre at world `target`."""
        bpy.context.view_layer.update()
        Minv = self.root.matrix_world.inverted()
        t = Minv @ Vector(target)                                  # in base frame (unscaled units)
        wc = t + Vector((0, 0, self.D6 - 0.012 + 0.012 + self.TOOL))  # wrist centre above the target
        a1 = math.atan2(wc.y, wc.x)
        r = math.hypot(wc.x, wc.y) - self.A1
        z = wc.z - (self.H1 + self.H2)
        D = math.hypot(r, z)
        L2, L3 = self.L2, self.L3
        D = min(D, L2 + L3 - 1e-4)
        alpha = math.atan2(z, r) + (1 if elbow_up else -1) * math.acos(max(-1, min(1, (L2 * L2 + D * D - L3 * L3) / (2 * L2 * D))))
        beta = math.pi - math.acos(max(-1, min(1, (L2 * L2 + L3 * L3 - D * D) / (2 * L2 * L3))))
        if not elbow_up:
            beta = -beta
        a2 = R90 - alpha
        a3 = beta - alpha - a2 + R90 - R90       # forearm elevation = alpha - beta
        # J3 frame: forearm built along +X; elevation of +X after J2 is -a2 => need -a2 - a3 = alpha - beta
        a3 = -(alpha - beta) - a2
        a5 = (alpha - beta) + R90
        self.pose(a1, a2, a3, 0.0, a5, tool_yaw, grip)
        return self.tcp.matrix_world.translation.copy()

    # ---------------- cable dress pack, built after posing
    def cables(self, extra_end=None):
        bpy.context.view_layer.update()
        n, c, m = self.name, self.col, self.m
        pts = [self.root.matrix_world @ p for p in (self.base_cables[0] + Vector((0.0, 0, 0)),)]
        pts = [self.root.matrix_world @ Vector((-0.42, 0.0, 0.0)), self.root.matrix_world @ Vector((-0.31, 0.0, 0.04))]
        pts += [a.matrix_world.translation for a in self.anchors]
        sc = self.scale
        for k, (r, off) in enumerate(((0.024, 0.0), (0.016, 0.03))):
            cu = bpy.data.curves.new(f"{n}_cable{k}", "CURVE"); cu.dimensions = "3D"
            sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
            for bp, p in zip(sp.bezier_points, pts):
                bp.co = p + Vector((0, 0, off * sc)); bp.handle_left_type = bp.handle_right_type = "AUTO"
            cu.bevel_depth = r * sc; cu.bevel_resolution = 4; cu.resolution_u = 24; cu.use_fill_caps = True
            o = bpy.data.objects.new(f"{n}_cable{k}", cu); self.col.objects.link(o)
            o.data.materials.append(m["cable"] if k == 0 else m["rubber"])
        # clamps at each anchor, aligned to the route
        for k, a in enumerate(self.anchors):
            p = a.matrix_world.translation
            i = k + 2
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            q = d.to_track_quat("Z", "Y")
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=False, segments=28, radius1=0.036 * sc, radius2=0.036 * sc, depth=0.026 * sc)
            bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.006 * sc)
            o = mesh_obj(f"{n}_clamp{k}", bm); self.col.objects.link(o)
            o.matrix_world = Matrix.Translation(p) @ q.to_matrix().to_4x4()
            _finish(o, m["black"], bevel=None)
