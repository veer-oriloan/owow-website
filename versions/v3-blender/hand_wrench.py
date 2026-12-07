# A gloved right hand (wrist IMU band) gripping a combination wrench on a
# flange bolt — v2, detailed. Modelled in centimetres, scaled to metres at the end.
#
# Names the web app relies on (keep them): wrench_handle, wrench_ring,
# wrench_jaw_head, wrench_jaw_a, wrench_jaw_b, wrench_neck_ring, bolt_main,
# imu_module, <finger>_j3 (fingertip pads), forearm/glove/palm (moving hand).
import sys, math, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector, Euler

col = collection("HandWrench")
cut = collection("HandWrenchCutters")      # boolean cutters (never exported)
R90 = math.radians(90)
YAX = (R90, 0, 0)

def boolean(target, cutter, op='DIFFERENCE'):
    m = target.modifiers.new("bool", "BOOLEAN"); m.operation = op; m.object = cutter; m.solver = 'EXACT'
    cutter.hide_render = True; cutter.hide_viewport = True

# ---------------------------------------------------------------- layout
HY, HZ = -2.6, 9.0                 # wrench handle centre (y, z); handle runs along X
BX = -11.6                         # the bolt being turned (wrench ring centre, x)
FR = 5.6                           # flange bolt-circle radius
FX, FZ = BX - FR, HZ               # flange centre: bolt_main sits at angle 0 on the circle
FACE = -3.6                        # front face of the blind flange (y)

# ---------------------------------------------------------------- glove: one smooth skin
# skeleton (x, y, z), radius (rx, ry)
V, E, Rr = [], [], []
def vtx(p, r):
    V.append(p); Rr.append(r); return len(V) - 1
w0 = vtx((0.3, 0.6, -1.5), (2.7, 1.9))
w1 = vtx((0.3, 0.25, 1.2), (3.2, 1.55))
pm = vtx((0.3, -0.15, 4.4), (3.9, 1.45))
pt = vtx((0.1, -0.35, 7.0), (4.0, 1.35))
E += [(w0, w1), (w1, pm), (pm, pt)]
C = Vector((0, HY, HZ))
def arc(theta, r):
    t = math.radians(theta)
    return (C.y + r * math.cos(t), C.z + r * math.sin(t))
FINGERS = [  # name, x, arc radius, (mcp, pip, dip, tip) radii, angle set
    ("index", 2.85, 2.45, (1.02, 0.95, 0.86, 0.78), (82, 168, 226)),
    ("middle", 0.9, 2.5, (1.05, 0.97, 0.88, 0.8), (86, 172, 230)),
    ("ring", -1.05, 2.45, (1.0, 0.93, 0.85, 0.77), (90, 175, 232)),
    ("pinky", -2.85, 2.3, (0.88, 0.82, 0.75, 0.68), (96, 180, 236)),
]
tips = {}
for name, x, r, rad, angs in FINGERS:
    mcp = vtx((x * 0.97, -0.55, 8.5 - (0.5 if name == "pinky" else 0)), (rad[0], rad[0] * 0.92))
    E.append((pt, mcp))
    prev = mcp
    pts = []
    for k, a in enumerate(angs):
        y, z = arc(a, r)
        i = vtx((x, y, z), (rad[k + 1], rad[k + 1] * 0.94))
        E.append((prev, i)); prev = i; pts.append(Vector((x, y, z)))
    tips[name] = (pts, rad[-1])
# thumb: from the heel of the palm, around the front of the fist
t0 = vtx((2.6, -0.4, 2.6), (1.7, 1.4))
t1 = vtx((4.3, -2.0, 4.9), (1.25, 1.15))
t2 = vtx((4.2, -4.5, 6.7), (1.05, 0.98))
t3 = vtx((2.0, -6.35, 7.7), (0.88, 0.82))
E += [(w1, t0), (t0, t1), (t1, t2), (t2, t3)]
tips["thumb"] = ([Vector(V[t1]), Vector(V[t2]), Vector(V[t3])], 0.88)

glove = skin_chain("glove", col, V, E, Rr, subsurf=2)

# fingertip pads (palmar side) — tagged "fingertip" in the web app
for name, (pts, rr) in tips.items():
    tip = pts[-1]; prev = pts[-2]
    d = (tip - prev).normalized()
    pad = sphere(f"{name}_j3", col, rr * 0.7, loc=tip + d * rr * 0.45, scale=(1, 1, 1), seg=24, ring=12)
    pad.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    pad.scale = (1.05, 0.8, 1.15)

# armoured knuckle guards (TPR) on the back of each proximal phalanx
from mathutils import Matrix
for name, x, r, rad, angs in FINGERS:
    M = Vector((x * 0.97, -0.55, 8.5 - (0.5 if name == "pinky" else 0)))
    yy, zz = arc(angs[0], r); P = Vector((x, yy, zz))
    mid = (M + P) / 2
    outw = Vector((0, mid.y - C.y, mid.z - C.z)).normalized()
    along = (P - M).normalized()
    side = outw.cross(along).normalized()
    g = box(f"glove_knuckle_{name}", col, (1.0, 1.0, 1.0), bevel=0.0)
    g.matrix_world = Matrix.LocRotScale(mid + outw * (rad[1] * 0.98), Matrix((side, outw, along)).transposed().to_quaternion(), Vector((1.55 if name != "pinky" else 1.3, 0.5, 2.2)))
    g.modifiers.new("bev", "BEVEL").width = 0.18
# padded back-of-hand plate with flex grooves
plate = box("glove_plate", col, (6.4, 0.5, 3.6), loc=(0.2, 1.42, 5.3), bevel=0.22, segs=3)
plate.rotation_euler = (math.radians(-6), 0, 0)
for k, x in enumerate((-1.1, 1.3)):
    box(f"glove_groove{k}", col, (0.12, 0.56, 3.4), loc=(x, 1.48, 5.3))

# cuff, sleeve and the wrist IMU band
tube_between("forearm", col, (0.3, 0.7, -1.0), (-0.4, 1.4, -17), 2.75, r2=3.45, verts=56)
tube_between("glove_cuff", col, (0.3, 0.62, -0.6), (0.3, 0.75, -3.6), 3.05, r2=3.2, verts=56)
torus("glove_cuff_rim", col, 3.08, 0.22, loc=(0.3, 0.62, -0.62), seg=56, rseg=10)
box("glove_strap", col, (4.2, 0.4, 1.6), loc=(0.3, 3.6, -2.1), bevel=0.15, segs=2)
torus("imu_band", col, 3.55, 0.42, loc=(0.1, 0.9, -5.4), rot=(0, 0, 0), seg=64, rseg=12)
imu = box("imu_module", col, (2.9, 1.15, 2.1), loc=(0.1, -2.8, -5.4), bevel=0.32, segs=3)
box("imu_lens", col, (1.0, 0.2, 0.5), loc=(0.1, -3.42, -5.0), bevel=0.08, segs=2)
cyl("imu_led", col, 0.16, 0.2, loc=(0.9, -3.42, -5.8), rot=YAX, verts=16)
box("imu_clip_a", col, (0.5, 0.9, 2.3), loc=(-1.45, -2.4, -5.4), bevel=0.12, segs=2)
box("imu_clip_b", col, (0.5, 0.9, 2.3), loc=(1.65, -2.4, -5.4), bevel=0.12, segs=2)

# ---------------------------------------------------------------- combination wrench
# I-beam handle: web + two flanges, tapering toward the ring end
box("wrench_handle", col, (19.0, 0.7, 1.75), loc=(-1.5, HY, HZ), bevel=0.2, segs=2)
box("wrench_handle_rim_t", col, (17.0, 1.05, 0.34), loc=(-1.5, HY, HZ + 0.78), bevel=0.12, segs=2)
box("wrench_handle_rim_b", col, (17.0, 1.05, 0.34), loc=(-1.5, HY, HZ - 0.78), bevel=0.12, segs=2)
box("wrench_size_mark", col, (1.6, 1.08, 0.5), loc=(3.0, HY, HZ), bevel=0.05, segs=1)
# neck + 12-point box end (ring offset 15°, as on real combination wrenches)
box("wrench_neck_ring", col, (2.0, 1.0, 1.55), loc=(BX + 2.1, HY, HZ), bevel=0.3, segs=2)
ring = lathe("wrench_ring", col, [(1.25, -0.5), (1.95, -0.5), (2.05, -0.38), (2.05, 0.38), (1.95, 0.5), (1.25, 0.5)], loc=(BX, HY, HZ), rot=YAX, segs=48)
lathe("wrench_ring_points", col, [(1.06, -0.5), (1.27, -0.5), (1.27, 0.5), (1.06, 0.5)], loc=(BX, HY, HZ), rot=YAX, segs=12)
# open end: head with a jaw slot cut at 15°
jx = 8.6
head = cyl("wrench_jaw_head", col, 2.15, 1.0, loc=(jx, HY, HZ), rot=YAX, verts=48, bevel=0.08)
slot = box("cut_jaw", cut, (4.0, 3.0, 1.32), loc=(jx + 1.6, HY, HZ))
slot.rotation_euler = (0, math.radians(-15), 0)
boolean(head, slot)
for s, nm in ((1, "wrench_jaw_a"), (-1, "wrench_jaw_b")):
    d = Vector((math.cos(math.radians(-15)), 0, math.sin(math.radians(-15))))
    nrm = Vector((-d.z, 0, d.x))
    p = Vector((jx, HY, HZ)) + d * 1.55 + nrm * (1.35 * s)
    j = box(nm, col, (0.9, 1.0, 0.7), loc=p, bevel=0.2, segs=2)
    j.rotation_euler = (0, math.radians(15), 0)

# ---------------------------------------------------------------- blind flange bolted to a weld-neck flange
# local axis of the flange = Y (lathe Z -> rotate so it points along -Y)
FAX = (-R90, 0, 0)
lathe("flange_blind", col, [(0.0, 0.0), (7.2, 0.0), (7.4, 0.18), (7.4, 1.82), (7.2, 2.0), (2.4, 2.0), (2.2, 2.25), (0.0, 2.25)],
      loc=(FX, FACE, FZ), rot=(R90, 0, 0), segs=96)
torus("flange_mark_a", col, 6.6, 0.05, loc=(FX, FACE + 0.02, FZ), rot=YAX, seg=96, rseg=6)
torus("flange_mark_b", col, 3.4, 0.05, loc=(FX, FACE + 0.02, FZ), rot=YAX, seg=96, rseg=6)
lathe("flange_gasket", col, [(3.9, 0.0), (6.6, 0.0), (6.6, 0.3), (3.9, 0.3)], loc=(FX, FACE - 2.0, FZ), rot=(R90, 0, 0), segs=96)
lathe("flange_weldneck", col, [(3.7, 0.0), (7.4, 0.0), (7.4, 1.9), (4.7, 1.9), (4.35, 4.2), (4.0, 5.6), (3.7, 5.6)],
      loc=(FX, FACE - 2.3, FZ), rot=(R90, 0, 0), segs=96)
cyl("pipe", col, 4.0, 14, loc=(FX, FACE - 7.7 - 7, FZ), rot=YAX, verts=72)   # skipped in the web app
# bolts: heads + washers in front, nuts + threads behind
for i in range(8):
    a = i * 2 * math.pi / 8
    x = FX + FR * math.cos(a); z = FZ + FR * math.sin(a)
    nm = "bolt_main" if i == 0 else f"bolt{i}"
    hexbolt(nm, col, (x, FACE, z), rot=(-R90, 0, 0), s=1.25, washer=True)
    nut = cyl(f"nut{i}", col, 1.0, 1.0, loc=(x, FACE - 4.6, z), rot=YAX, verts=6, bevel=0.08)
    cyl(f"thread{i}", col, 0.55, 1.4, loc=(x, FACE - 5.6, z), rot=YAX, verts=20)
    for k in range(4):
        torus(f"thread{i}_turn{k}", col, 0.56, 0.06, loc=(x, FACE - 5.15 - k * 0.3, z), rot=YAX, seg=20, rseg=5)

# ---------------------------------------------------------------- to metres, wrist near origin
for o in list(col.objects):
    o.location = Vector(o.location) * 0.01
    o.scale = Vector(o.scale) * 0.01
for o in list(cut.objects):
    o.location = Vector(o.location) * 0.01
    o.scale = Vector(o.scale) * 0.01
result = {"objects": len(col.objects)}
