# Six-axis industrial robot arm (v2 — detailed): finned servo motors, bolt
# circles on every joint, gas-spring counterbalance, cable dress pack with
# clamps, pneumatic parallel gripper with hoses, holding a turned part.
import sys, math, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector

col = collection("RobotArm")
R90 = math.radians(90)
YAX = (R90, 0, 0)          # cylinder axis along Y
XAX = (0, R90, 0)          # cylinder axis along X

# ---------------------------------------------------------------- floor plinth
box("plinth", col, (1.5, 1.5, 0.06), loc=(0, 0, 0.03), bevel=0.012, segs=2)
box("plinth_step", col, (1.3, 1.3, 0.04), loc=(0, 0, 0.08), bevel=0.01, segs=2)
for i, (x, y) in enumerate([(-0.64, -0.64), (0.64, -0.64), (-0.64, 0.64), (0.64, 0.64)]):
    hexbolt(f"anchor{i}", col, (x, y, 0.06), s=0.035, stub=0.03)
# cable inlet box on the base
box("inlet_box", col, (0.22, 0.26, 0.16), loc=(-0.52, 0, 0.18), bevel=0.012, segs=2)
cyl("inlet_conn_a", col, 0.045, 0.08, loc=(-0.66, -0.06, 0.18), rot=XAX, verts=24)
cyl("inlet_conn_b", col, 0.035, 0.07, loc=(-0.66, 0.07, 0.18), rot=XAX, verts=24)

# ---------------------------------------------------------------- J1 base + turret
lathe("base", col, [(0.0, 0.10), (0.52, 0.10), (0.52, 0.16), (0.47, 0.19), (0.44, 0.32), (0.40, 0.36), (0.0, 0.36)], segs=72)
bolt_circle("base_bolt", col, (0, 0, 0.16), (0, 0, 0), 0.485, 12, 0.022, phase=0.13)
lathe("turret", col, [(0.0, 0.36), (0.42, 0.36), (0.42, 0.40), (0.39, 0.42), (0.36, 0.62), (0.34, 0.64), (0.0, 0.64)], segs=72)
torus("turret_seal", col, 0.405, 0.012, loc=(0, 0, 0.39), seg=72, rseg=8)
finned("j1_motor", col, 0.1, 0.28, loc=(-0.3, 0.22, 0.52), rot=(0, 0, 0), fins=6)
box("j1_gearhead", col, (0.2, 0.2, 0.1), loc=(-0.3, 0.22, 0.36), bevel=0.02, segs=2)

# ---------------------------------------------------------------- shoulder (J2)
J2 = Vector((0.12, 0, 0.92))
box("shoulder", col, (0.62, 0.52, 0.38), loc=(0.04, 0, 0.78), bevel=0.09, segs=3)
box("shoulder_cheek_l", col, (0.5, 0.06, 0.52), loc=(0.1, 0.29, 0.9), bevel=0.05, segs=3)
box("shoulder_cheek_r", col, (0.5, 0.06, 0.52), loc=(0.1, -0.29, 0.9), bevel=0.05, segs=3)
cyl("j2_hub", col, 0.24, 0.74, loc=J2, rot=YAX, verts=72, bevel=0.02)
cyl("j2_cap_l", col, 0.17, 0.04, loc=J2 + Vector((0, 0.39, 0)), rot=YAX, verts=64, bevel=0.01)
cyl("j2_cap_r", col, 0.17, 0.04, loc=J2 + Vector((0, -0.39, 0)), rot=YAX, verts=64, bevel=0.01)
bolt_circle("j2_bolt_l", col, J2 + Vector((0, 0.41, 0)), (-R90, 0, 0), 0.13, 8, 0.016)
bolt_circle("j2_bolt_r", col, J2 + Vector((0, -0.41, 0)), (R90, 0, 0), 0.13, 8, 0.016)
finned("j2_motor", col, 0.13, 0.34, loc=J2 + Vector((-0.02, 0.62, 0)), rot=(-R90, 0, 0), fins=9)
box("j2_gearbox", col, (0.3, 0.12, 0.3), loc=J2 + Vector((0, 0.44, 0)), bevel=0.04, segs=2)
# counterweight block with ribs
box("counterweight", col, (0.3, 0.42, 0.3), loc=(-0.38, 0, 0.84), bevel=0.06, segs=3)
for k in range(4):
    box(f"cw_rib{k}", col, (0.02, 0.44, 0.24), loc=(-0.48 + k * 0.065, 0, 0.84), bevel=0.006, segs=1)

# ---------------------------------------------------------------- upper arm (J2 -> J3)
J3 = Vector((0.48, 0, 2.02))
link_between("upper_arm", col, J2, J3, 0.36, 0.30, bevel=0.1)
for s in (1, -1):
    link_between(f"upper_flange_{'l' if s>0 else 'r'}", col, J2 + Vector((0, 0.17 * s, 0)), J3 + Vector((0, 0.17 * s, 0)), 0.2, 0.04, bevel=0.015)
# recessed panel + access cover screws on the side
mid = (J2 + J3) / 2
link_between("upper_panel", col, mid + Vector((0, 0.2, -0.22)), mid + Vector((0, 0.2, 0.22)), 0.14, 0.012, bevel=0.005)
for k in range(4):
    zz = -0.2 + k * 0.133
    hexbolt(f"panel_screw{k}", col, mid + Vector((0.0, 0.206, zz)), (-R90, 0, 0), s=0.01, washer=False)
# gas-spring counterbalance (cylinder + rod), shoulder -> upper arm
gs0 = Vector((-0.34, 0.33, 0.96)); gs1 = J2 + (J3 - J2) * 0.42 + Vector((-0.12, 0.33, 0))
tube_between("spring_body", col, gs0, gs0 + (gs1 - gs0) * 0.6, 0.06, verts=36)
tube_between("spring_rod", col, gs0 + (gs1 - gs0) * 0.55, gs1, 0.022, verts=20)
cyl("spring_eye_a", col, 0.05, 0.05, loc=gs0, rot=YAX, verts=24)
cyl("spring_eye_b", col, 0.04, 0.05, loc=gs1, rot=YAX, verts=24)
for k in range(3):
    torus(f"spring_band{k}", col, 0.064, 0.008, loc=gs0 + (gs1 - gs0) * (0.12 + k * 0.18),
          rot=(gs1 - gs0).to_track_quat('Z', 'Y').to_euler(), seg=36, rseg=6)

# ---------------------------------------------------------------- elbow (J3)
cyl("j3_hub", col, 0.2, 0.54, loc=J3, rot=YAX, verts=72, bevel=0.02)
bolt_circle("j3_bolt", col, J3 + Vector((0, 0.28, 0)), (-R90, 0, 0), 0.12, 8, 0.014)
cyl("j3_cap", col, 0.15, 0.03, loc=J3 + Vector((0, -0.28, 0)), rot=YAX, verts=64, bevel=0.01)
finned("j3_motor", col, 0.1, 0.26, loc=J3 + Vector((0, -0.45, 0)), rot=(R90, 0, 0), fins=7)

# ---------------------------------------------------------------- forearm (J3 -> J5)
J5 = Vector((1.74, 0, 1.74))
box("wrist_motor_pack", col, (0.42, 0.36, 0.34), loc=J3 + Vector((-0.3, 0, 0.06)), bevel=0.07, segs=3)
for k in range(3):
    finned(f"wrist_motor{k}", col, 0.065, 0.2, loc=J3 + Vector((-0.6, -0.11 + k * 0.11, 0.06)), rot=(0, -R90, 0), fins=5)
fa0 = J3 + Vector((0.02, 0, 0.02)); fa1 = J5 + Vector((-0.3, 0, 0.05))
tube_between("forearm", col, fa0, fa1, 0.17, r2=0.12, verts=64)
for k in range(3):
    t = 0.25 + k * 0.25
    torus(f"forearm_ring{k}", col, 0.17 + (0.12 - 0.17) * t + 0.006, 0.01, loc=fa0 + (fa1 - fa0) * t,
          rot=(fa1 - fa0).to_track_quat('Z', 'Y').to_euler(), seg=56, rseg=6)
tube_between("j4_roll", col, J5 + Vector((-0.34, 0, 0.06)), J5 + Vector((-0.14, 0, 0.02)), 0.135, verts=56)
torus("j4_seam", col, 0.137, 0.008, loc=J5 + Vector((-0.24, 0, 0.04)), rot=XAX, seg=56, rseg=6)

# ---------------------------------------------------------------- wrist (J5, J6)
cyl("j5_hub", col, 0.11, 0.34, loc=J5, rot=YAX, verts=56, bevel=0.012)
box("wrist_fork_l", col, (0.24, 0.045, 0.24), loc=J5 + Vector((-0.04, 0.17, 0)), bevel=0.04, segs=3)
box("wrist_fork_r", col, (0.24, 0.045, 0.24), loc=J5 + Vector((-0.04, -0.17, 0)), bevel=0.04, segs=3)
bolt_circle("j5_bolt", col, J5 + Vector((0, 0.195, 0)), (-R90, 0, 0), 0.07, 6, 0.01)
F = J5 + Vector((0.06, 0, -0.38))
tube_between("wrist_link", col, J5, F + Vector((0, 0, 0.03)), 0.095, r2=0.085, verts=48)
cyl("tool_flange", col, 0.11, 0.04, loc=F, verts=56, bevel=0.006)
bolt_circle("flange_bolt", col, F + Vector((0, 0, -0.02)), (math.pi, 0, 0), 0.08, 6, 0.01)

# ---------------------------------------------------------------- pneumatic parallel gripper
G = F + Vector((0, 0, -0.12))
box("gripper_body", col, (0.32, 0.14, 0.14), loc=G, bevel=0.02, segs=2)
box("gripper_rail", col, (0.36, 0.06, 0.03), loc=G + Vector((0, 0, -0.085)), bevel=0.006, segs=1)
for s, nm in ((1, "finger_a"), (-1, "finger_b")):
    box(nm + "_carriage", col, (0.07, 0.1, 0.05), loc=G + Vector((0.08 * s, 0, -0.11)), bevel=0.008, segs=1)
    box(nm, col, (0.04, 0.09, 0.2), loc=G + Vector((0.075 * s, 0, -0.23)), bevel=0.01, segs=2)
    box(nm + "_pad", col, (0.012, 0.08, 0.07), loc=G + Vector((0.05 * s, 0, -0.29)), bevel=0.003, segs=1)
    for k in range(3):
        box(f"{nm}_tooth{k}", col, (0.006, 0.08, 0.008), loc=G + Vector((0.042 * s, 0, -0.27 - k * 0.02)))
    cyl(nm + "_fitting", col, 0.014, 0.04, loc=G + Vector((0.12 * s, 0.075, 0.02)), rot=YAX, verts=16)
# hoses from fittings up along the wrist
for s, nm in ((1, "hose_a"), (-1, "hose_b")):
    cu = bpy.data.curves.new(nm, "CURVE"); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER')
    pts = [G + Vector((0.12 * s, 0.1, 0.02)), G + Vector((0.08 * s, 0.16, 0.16)), J5 + Vector((-0.05, 0.22, 0.05)), J5 + Vector((-0.3, 0.2, 0.12))]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = 0.011; cu.bevel_resolution = 3; cu.resolution_u = 20
    col.objects.link(bpy.data.objects.new(nm, cu))

# ---------------------------------------------------------------- turned workpiece held in the fingers
lathe("workpiece", col, [(0.0, -0.09), (0.045, -0.09), (0.045, -0.05), (0.035, -0.045), (0.035, 0.0), (0.05, 0.005), (0.05, 0.04), (0.03, 0.05), (0.03, 0.09), (0.0, 0.09)],
      loc=G + Vector((0, 0, -0.29)), rot=YAX, segs=40)

# ---------------------------------------------------------------- dress-pack cable with clamps
cu = bpy.data.curves.new("cable", "CURVE"); cu.dimensions = '3D'
sp = cu.splines.new('BEZIER')
pts = [(-0.66, 0.0, 0.18), (-0.62, 0.3, 0.55), (-0.25, 0.4, 1.05), (0.2, 0.36, 1.6), (0.25, 0.3, 2.25), (0.9, 0.25, 2.05), (1.45, 0.2, 1.88)]
sp.bezier_points.add(len(pts) - 1)
for bp, p in zip(sp.bezier_points, pts):
    bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
cu.bevel_depth = 0.04; cu.bevel_resolution = 4; cu.resolution_u = 32
cab = bpy.data.objects.new("cable", cu); col.objects.link(cab)
# clamps: sample the curve after evaluation and drop a ring every so often
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
me = cab.evaluated_get(dg).to_mesh()
# approximate centreline from the bezier control polygon
for k, t in enumerate([0.12, 0.3, 0.48, 0.64, 0.8, 0.93]):
    seg = t * (len(pts) - 1); i0 = int(seg); f = seg - i0
    a = Vector(pts[i0]); b = Vector(pts[min(i0 + 1, len(pts) - 1)])
    p = a + (b - a) * f
    d = (b - a).normalized()
    torus(f"cable_clamp{k}", col, 0.052, 0.014, loc=p, rot=d.to_track_quat('Z', 'Y').to_euler(), seg=28, rseg=8)
cab.evaluated_get(dg).to_mesh_clear()

result = {"objects": len(col.objects)}
