# Technician wearing a head-mounted capture rig + wrist IMUs, servicing a
# gearbox at an industrial workbench — v2, detailed.
# Names the web app relies on: headcam_body, imu_r, imu_l, gearbox, gear_*,
# shaft*, cover_bolt*.
import sys, math, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector, Matrix

col = collection("WorkerBench")
R90 = math.radians(90)
YAX = (R90, 0, 0)
XAX = (0, R90, 0)

def chain(name, pts, radii, subsurf=2):
    return skin_chain(name, col, pts, [(i, i + 1) for i in range(len(pts) - 1)], radii, subsurf=subsurf)

def panel(name, size, center, normal, up, bevel=0.0):
    """Box with width/depth/height = size; depth faces `normal`, height runs along `up`."""
    n = Vector(normal).normalized(); u = Vector(up); u = (u - n * u.dot(n)).normalized()
    w = n.cross(u).normalized()
    o = box(name, col, (1, 1, 1))
    o.matrix_world = Matrix.LocRotScale(Vector(center), Matrix((w, n, u)).transposed().to_quaternion(), Vector(size))
    if bevel: o.modifiers.new("bev", "BEVEL").width = bevel
    return o

RT = math.radians(14)      # torso lean
FWD = (1, 0, -0.25); UPT = (0.25, 0, 1)

# ================================================================ technician
# ---- legs (work trousers) + boots
for s, nm in ((1, "l"), (-1, "r")):
    chain(f"leg_{nm}", [(0.0, 0.1 * s, 0.97), (0.05, 0.11 * s, 0.74), (0.06, 0.115 * s, 0.52), (0.02, 0.12 * s, 0.3), (0.0, 0.125 * s, 0.12)],
          [(0.1, 0.1), (0.082, 0.082), (0.064, 0.066), (0.058, 0.058), (0.05, 0.052)])
    torus(f"knee_pad_{nm}", col, 0.052, 0.018, loc=(0.115, 0.115 * s, 0.52), rot=(0, R90, 0), seg=28, rseg=8)
    box(f"cargo_pocket_{nm}", col, (0.1, 0.035, 0.12), loc=(0.02, 0.17 * s, 0.7), bevel=0.012, segs=2)
    box(f"boot_{nm}", col, (0.27, 0.11, 0.11), loc=(0.07, 0.125 * s, 0.085), bevel=0.04, segs=3)
    sphere(f"boot_toe_{nm}", col, 0.058, loc=(0.18, 0.125 * s, 0.07), scale=(1.1, 0.95, 0.75), seg=20, ring=10)
    box(f"boot_sole_{nm}", col, (0.31, 0.125, 0.028), loc=(0.075, 0.125 * s, 0.016), bevel=0.008, segs=2)
    torus(f"boot_collar_{nm}", col, 0.055, 0.014, loc=(0.0, 0.125 * s, 0.15), seg=24, rseg=6)

# ---- torso (work jacket), leaning into the bench
torso_pts = [(0.0, 0, 0.96), (0.02, 0, 1.08), (0.06, 0, 1.24), (0.1, 0, 1.38), (0.13, 0, 1.47), (0.16, 0, 1.53), (0.19, 0, 1.58)]
torso_r = [(0.17, 0.125), (0.155, 0.115), (0.18, 0.125), (0.205, 0.13), (0.19, 0.11), (0.06, 0.06), (0.055, 0.055)]
chain("torso", torso_pts, torso_r)
torus("collar", col, 0.07, 0.022, loc=(0.155, 0, 1.52), rot=(0, math.radians(-25), 0), seg=32, rseg=8)
panel("zip", (0.012, 0.01, 0.36), (0.197, 0, 1.22), FWD, UPT)
for s in (1, -1):
    panel(f"chest_pocket{s}", (0.07, 0.016, 0.08), (0.19, 0.095 * s, 1.24), FWD, UPT, bevel=0.006)
# hi-vis vest: reflective bands around chest + waist, and over the shoulders
for k, (z, x, rx, ry) in enumerate(((1.3, 0.075, 0.2, 0.138), (1.1, 0.025, 0.163, 0.125))):
    band = torus(f"vest_band{k}", col, 1.0, 0.022, loc=(x, 0, z), rot=(0, math.radians(-14), 0), seg=64, rseg=6)
    band.scale = (ry * 1.02, rx * 1.02, 1.0)
for s in (1, -1):
    panel(f"vest_strap{s}", (0.04, 0.01, 0.24), (0.172, 0.135 * s, 1.3), FWD, UPT)
# belt, buckle, tool pouch with pliers + screwdriver handles
belt = torus("belt", col, 1.0, 0.022, loc=(0.005, 0, 0.99), seg=64, rseg=6); belt.scale = (0.13, 0.172, 1)
box("buckle", col, (0.02, 0.06, 0.045), loc=(0.14, 0, 0.99), bevel=0.005, segs=1)
box("pouch", col, (0.12, 0.06, 0.15), loc=(-0.02, 0.2, 0.9), bevel=0.015, segs=2)
tube_between("pouch_pliers_a", col, (-0.04, 0.2, 0.97), (-0.05, 0.205, 1.05), 0.008, verts=10)
tube_between("pouch_pliers_b", col, (-0.02, 0.2, 0.97), (-0.015, 0.205, 1.05), 0.008, verts=10)
tube_between("pouch_driver", col, (0.02, 0.2, 0.97), (0.025, 0.2, 1.06), 0.012, verts=12)

# ---- arms (sleeves) into both hands on the gearbox
ARMS = {
    "l": [(0.11, 0.21, 1.44), (0.17, 0.27, 1.27), (0.26, 0.27, 1.15), (0.4, 0.21, 1.07), (0.52, 0.17, 1.04)],
    "r": [(0.11, -0.21, 1.44), (0.18, -0.27, 1.28), (0.28, -0.26, 1.19), (0.42, -0.17, 1.14), (0.53, -0.11, 1.135)],
}
for nm, pts in ARMS.items():
    chain(f"arm_{nm}", pts, [(0.07, 0.07), (0.058, 0.058), (0.05, 0.05), (0.042, 0.042), (0.035, 0.035)])
    w = Vector(pts[-1]); pw = Vector(pts[-2]); d = (w - pw).normalized()
    torus(f"cuff_{nm}", col, 0.04, 0.01, loc=pw + (w - pw) * 0.75, rot=d.to_track_quat('Z', 'Y').to_euler(), seg=24, rseg=6)
# gloved hands: palm + four fingers + thumb
def glove_hand(nm, wrist, fwd, down, side):
    wrist = Vector(wrist); fwd = Vector(fwd).normalized(); down = Vector(down).normalized(); side = Vector(side).normalized()
    pc = wrist + fwd * 0.055
    panel(f"glove_{nm}_palm", (0.085, 0.032, 0.09), pc, down, fwd, bevel=0.012)
    for k in range(4):
        base = pc + fwd * 0.045 + side * (-0.03 + k * 0.02)
        p1 = base + fwd * 0.03 + down * 0.012
        p2 = p1 + fwd * 0.012 + down * 0.028
        tube_between(f"glove_{nm}_f{k}a", col, base, p1, 0.0095, r2=0.009, verts=12)
        tube_between(f"glove_{nm}_f{k}b", col, p1, p2, 0.009, r2=0.008, verts=12)
        sphere(f"glove_{nm}_f{k}t", col, 0.0085, loc=p2, seg=12, ring=8)
    t0 = pc - fwd * 0.01 + side * 0.05
    tube_between(f"glove_{nm}_thumb", col, t0, t0 + fwd * 0.04 + down * 0.02 + side * 0.005, 0.011, r2=0.0095, verts=12)
glove_hand("l", ARMS["l"][-1], (0.6, -0.15, -0.15), (0, -0.4, -1), (0.2, 1, 0))
glove_hand("r", ARMS["r"][-1], (0.8, 0.25, -0.05), (0, 0.1, -1), (-0.25, 1, 0))
# right hand drives a ratchet onto a cover bolt
tube_between("ratchet_handle", col, (0.6, -0.12, 1.15), (0.68, -0.03, 1.16), 0.011, verts=16)
cyl("ratchet_head", col, 0.018, 0.016, loc=(0.69, -0.02, 1.16), verts=24, bevel=0.003)
cyl("ratchet_socket", col, 0.011, 0.03, loc=(0.69, -0.02, 1.138), verts=16)
# wrist IMUs (watch-style) — named for the web app
for nm, s in (("imu_l", 1), ("imu_r", -1)):
    pts = ARMS["l" if s > 0 else "r"]
    a, b = Vector(pts[-2]), Vector(pts[-1]); d = (b - a).normalized(); c = a + (b - a) * 0.55
    up = Vector((0, 0, 1)) - d * d.z
    panel(nm, (0.042, 0.022, 0.05), c + up.normalized() * 0.04, up, d, bevel=0.006)
    torus(f"{nm}_band", col, 0.041, 0.007, loc=c, rot=d.to_track_quat('Z', 'Y').to_euler(), seg=28, rseg=6)

# ---- head, face, safety glasses
H = Vector((0.2, 0, 1.665))
head = sphere("head", col, 0.1, loc=H, scale=(1.05, 0.9, 1.12), seg=40, ring=24)
head.rotation_euler = (0, math.radians(18), 0)
sphere("jaw", col, 0.062, loc=H + Vector((0.022, 0, -0.062)), scale=(1.0, 1.05, 0.78), seg=32, ring=16)
sphere("nose", col, 0.018, loc=H + Vector((0.104, 0, -0.012)), scale=(1.2, 0.8, 1.5), seg=16, ring=10)
for s in (1, -1):
    sphere(f"ear{s}", col, 0.024, loc=H + Vector((-0.005, 0.092 * s, -0.005)), scale=(0.6, 0.35, 1.0), seg=16, ring=10)
panel("glasses_band", (0.19, 0.012, 0.012), H + Vector((0.075, 0, 0.022)), (1, 0, -0.3), (0.3, 0, 1))
for s in (1, -1):
    panel(f"glasses_lens{s}", (0.05, 0.008, 0.032), H + Vector((0.1, 0.034 * s, 0.008)), (1, 0, -0.3), (0.3, 0, 1), bevel=0.005)
# hard hat: dome, brim, ridge, suspension rim
HH = H + Vector((-0.012, 0, 0.055))
lathe("hardhat", col, [(0.0, 0.135), (0.05, 0.13), (0.095, 0.105), (0.122, 0.06), (0.132, 0.015), (0.134, 0.0)], loc=HH, rot=(0, math.radians(14), 0), segs=56)
brim = lathe("hat_brim", col, [(0.128, 0.004), (0.15, -0.002), (0.152, -0.01), (0.128, -0.006)], loc=HH, rot=(0, math.radians(14), 0), segs=56)
brim.scale = (1.1, 1.0, 1)
box("hat_ridge", col, (0.24, 0.03, 0.025), loc=HH + Vector((0.015, 0, 0.128)), rot=(0, math.radians(14), 0), bevel=0.01)
# head-mounted stereo camera on a front clip
hc = HH + Vector((0.155, 0, 0.035))
box("headcam_clip", col, (0.03, 0.04, 0.03), loc=hc + Vector((-0.022, 0, 0.004)), rot=(0, math.radians(-20), 0), bevel=0.004)
box("headcam_body", col, (0.045, 0.11, 0.042), loc=hc + Vector((0.018, 0, -0.012)), rot=(0, math.radians(22), 0), bevel=0.008)
for s in (1, -1):
    cyl(f"headcam_lens{s}", col, 0.0125, 0.02, loc=hc + Vector((0.05, 0.035 * s, -0.022)), rot=(0, R90 + math.radians(22), 0), verts=24)
    torus(f"headcam_lensring{s}", col, 0.0135, 0.0025, loc=hc + Vector((0.06, 0.035 * s, -0.026)), rot=(0, R90 + math.radians(22), 0), seg=20, rseg=5)
cyl("headcam_led", col, 0.004, 0.006, loc=hc + Vector((0.05, 0, -0.005)), rot=(0, R90, 0), verts=10)
# capture cable: head camera -> back of the hat -> chest recorder
cu = bpy.data.curves.new("headcam_cable", "CURVE"); cu.dimensions = '3D'
sp = cu.splines.new('BEZIER'); pts = [hc + Vector((-0.01, -0.05, 0.0)), HH + Vector((-0.06, -0.12, 0.0)), Vector((0.02, -0.12, 1.52)), Vector((0.2, -0.07, 1.4))]
sp.bezier_points.add(len(pts) - 1)
for bp, p in zip(sp.bezier_points, pts):
    bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
cu.bevel_depth = 0.005; cu.bevel_resolution = 2; cu.resolution_u = 20
col.objects.link(bpy.data.objects.new("headcam_cable", cu))
# chest recorder on a harness
box("chest_pack", col, (0.045, 0.13, 0.11), loc=(0.235, 0, 1.37), rot=(0, RT, 0), bevel=0.012)
box("chest_pack_screen", col, (0.008, 0.075, 0.04), loc=(0.26, 0, 1.385), rot=(0, RT, 0), bevel=0.003)
cyl("chest_pack_led", col, 0.005, 0.008, loc=(0.262, 0.045, 1.35), rot=XAX, verts=10)

# ================================================================ workbench
TOP = 0.92
box("bench_top", col, (0.78, 1.6, 0.05), loc=(0.82, 0, TOP - 0.025), bevel=0.006, segs=2)
box("bench_apron", col, (0.04, 1.56, 0.1), loc=(0.45, 0, TOP - 0.1), bevel=0.004, segs=1)
for x in (0.47, 1.17):
    for y in (-0.75, 0.75):
        box(f"bench_leg{x}{y}", col, (0.05, 0.05, TOP - 0.06), loc=(x, y, (TOP - 0.06) / 2 + 0.01), bevel=0.004, segs=1)
        box(f"bench_foot{x}{y}", col, (0.08, 0.08, 0.015), loc=(x, y, 0.008), bevel=0.003, segs=1)
box("bench_shelf", col, (0.72, 1.5, 0.025), loc=(0.82, 0, 0.2), bevel=0.004, segs=1)
# drawer unit (right side) with handles
box("drawer_unit", col, (0.6, 0.5, 0.42), loc=(0.84, -0.48, TOP - 0.28), bevel=0.006, segs=1)
for k in range(3):
    z = TOP - 0.13 - k * 0.135
    box(f"drawer{k}", col, (0.012, 0.46, 0.12), loc=(0.535, -0.48, z), bevel=0.003, segs=1)
    tube_between(f"drawer_handle{k}", col, (0.52, -0.56, z + 0.03), (0.52, -0.4, z + 0.03), 0.007, verts=10)
# parts crate + bin on the shelf
box("crate", col, (0.4, 0.5, 0.24), loc=(0.82, 0.38, 0.335), bevel=0.01, segs=2)
for k in range(4):
    box(f"crate_slat{k}", col, (0.41, 0.012, 0.03), loc=(0.82, 0.12, 0.25 + k * 0.055))

# ---- gearbox under service (workpiece)
G = Vector((0.68, 0.02, TOP + 0.085))
box("gearbox", col, (0.24, 0.3, 0.16), loc=G, bevel=0.018, segs=2)
for k in range(7):
    for sy in (1, -1):
        box(f"gear_fin{k}{'a' if sy > 0 else 'b'}", col, (0.008, 0.03, 0.12), loc=G + Vector((-0.096 + k * 0.032, 0.163 * sy, -0.01)))
lathe("gear_cover", col, [(0.0, 0.0), (0.1, 0.0), (0.1, 0.012), (0.09, 0.02), (0.035, 0.022), (0.0, 0.022)], loc=G + Vector((0, 0, 0.08)), segs=48)
for i in range(6):
    a = i * math.pi / 3
    hexbolt(f"cover_bolt{i}", col, G + Vector((0.082 * math.cos(a), 0.082 * math.sin(a), 0.092)), s=0.0085, washer=True)
cyl("shaft", col, 0.022, 0.2, loc=G + Vector((0, 0.24, 0.0)), rot=YAX, verts=24)
box("shaft_key", col, (0.008, 0.08, 0.008), loc=G + Vector((0, 0.3, 0.022)))
lathe("gear_coupling", col, [(0.0, 0.0), (0.04, 0.0), (0.04, 0.05), (0.03, 0.055), (0.0, 0.055)], loc=G + Vector((0, 0.15, 0.0)), rot=(-R90, 0, 0), segs=32)
lathe("gear_output_flange", col, [(0.0, 0.0), (0.07, 0.0), (0.07, 0.02), (0.0, 0.02)], loc=G + Vector((0, -0.15, 0.0)), rot=(R90, 0, 0), segs=40)
for i in range(4):
    box(f"gear_foot{i}", col, (0.05, 0.05, 0.012), loc=G + Vector((0.1 * (1 if i % 2 else -1), 0.13 * (1 if i < 2 else -1), -0.086)))
# loose bolts + a tray on the bench
box("parts_tray", col, (0.16, 0.12, 0.025), loc=(0.98, -0.22, TOP + 0.0125), bevel=0.004, segs=1)
for i in range(5):
    hexbolt(f"loose_bolt{i}", col, (0.93 + (i % 3) * 0.04, -0.25 + (i // 3) * 0.05, TOP + 0.022), s=0.0085, washer=False, stub=0.02)

# ---- bench vise
V0 = Vector((0.96, 0.55, TOP))
box("vise_base", col, (0.16, 0.12, 0.03), loc=V0 + Vector((0, 0, 0.015)), bevel=0.006, segs=1)
box("vise_body", col, (0.2, 0.09, 0.06), loc=V0 + Vector((0, 0, 0.06)), bevel=0.008, segs=2)
box("vise_jaw_a", col, (0.03, 0.14, 0.07), loc=V0 + Vector((-0.07, 0, 0.115)), bevel=0.006, segs=1)
box("vise_jaw_b", col, (0.03, 0.14, 0.07), loc=V0 + Vector((0.02, 0, 0.115)), bevel=0.006, segs=1)
tube_between("vise_screw", col, V0 + Vector((0.1, 0, 0.07)), V0 + Vector((0.26, 0, 0.07)), 0.009, verts=12)
tube_between("vise_bar", col, V0 + Vector((0.26, -0.08, 0.07)), V0 + Vector((0.26, 0.08, 0.07)), 0.006, verts=10)

# ---- pegboard with real tools
PB = 1.21
box("pegboard", col, (0.02, 1.55, 0.8), loc=(PB, 0, TOP + 0.47), bevel=0.004, segs=1)
box("pegboard_frame_t", col, (0.035, 1.6, 0.03), loc=(PB - 0.005, 0, TOP + 0.87))
box("pegboard_frame_b", col, (0.035, 1.6, 0.03), loc=(PB - 0.005, 0, TOP + 0.07))
X = PB - 0.025
# combination wrenches, graded
for i in range(6):
    L = 0.12 + i * 0.025; y = -0.66 + i * 0.045; z0 = TOP + 0.78
    box(f"pb_wrench{i}", col, (0.008, 0.012, L), loc=(X, y, z0 - L / 2), bevel=0.003, segs=1)
    torus(f"pb_wrench{i}_ring", col, 0.011, 0.004, loc=(X, y, z0 - L - 0.008), rot=(0, R90, 0), seg=16, rseg=5)
# hammer
box("pb_hammer_handle", col, (0.012, 0.02, 0.24), loc=(X, -0.25, TOP + 0.6), bevel=0.005, segs=1)
box("pb_hammer_head", col, (0.025, 0.11, 0.03), loc=(X, -0.25, TOP + 0.735), bevel=0.006, segs=1)
# pliers
for s in (1, -1):
    box(f"pb_pliers{s}", col, (0.012, 0.012, 0.16), loc=(X, -0.08 + 0.012 * s, TOP + 0.6), rot=(0.12 * s, 0, 0), bevel=0.003)
cyl("pb_pliers_pivot", col, 0.01, 0.014, loc=(X, -0.08, TOP + 0.69), rot=XAX, verts=12)
# screwdrivers
for i in range(5):
    y = 0.06 + i * 0.045
    cyl(f"pb_driver{i}", col, 0.012, 0.09, loc=(X, y, TOP + 0.71), verts=12, bevel=0.002)
    cyl(f"pb_driver{i}_shaft", col, 0.003, 0.1, loc=(X, y, TOP + 0.615), verts=8)
# tape measure + clipboard
cyl("pb_tape", col, 0.035, 0.025, loc=(X, 0.42, TOP + 0.66), rot=XAX, verts=24, bevel=0.004)
box("pb_clipboard", col, (0.008, 0.2, 0.27), loc=(X, 0.62, TOP + 0.55), bevel=0.003, segs=1)
box("pb_clip", col, (0.012, 0.06, 0.02), loc=(X - 0.005, 0.62, TOP + 0.68), bevel=0.004, segs=1)
# ---- articulated task lamp
L0 = Vector((1.15, -0.62, TOP))
cyl("lamp_base", col, 0.06, 0.02, loc=L0 + Vector((0, 0, 0.01)), verts=32, bevel=0.004)
tube_between("lamp_arm1", col, L0 + Vector((0, 0, 0.02)), L0 + Vector((-0.12, 0.04, 0.42)), 0.009, verts=12)
tube_between("lamp_arm1b", col, L0 + Vector((0.02, 0, 0.02)), L0 + Vector((-0.1, 0.04, 0.42)), 0.006, verts=10)
tube_between("lamp_arm2", col, L0 + Vector((-0.12, 0.04, 0.42)), L0 + Vector((-0.1, -0.06, 0.66)), 0.009, verts=12)
cyl("lamp_joint", col, 0.016, 0.03, loc=L0 + Vector((-0.12, 0.04, 0.42)), rot=YAX, verts=16)
lathe("lamp_head", col, [(0.012, 0.06), (0.03, 0.05), (0.07, -0.01), (0.072, -0.02), (0.0, -0.02)], loc=L0 + Vector((-0.12, -0.1, 0.64)), rot=(0, math.radians(-35), 0), segs=40)
result = {"n": len(col.objects)}
