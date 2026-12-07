import sys, math, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector

col = collection("RobotArm")
R90 = math.radians(90)

# --- base / turret
cyl("base_plate", col, 0.58, 0.07, loc=(0,0,0.035), bevel=0.01, verts=64)
for i in range(8):  # anchor bolts
    a = i*math.pi/4 + math.pi/8
    cyl(f"bolt{i}", col, 0.035, 0.05, loc=(0.5*math.cos(a), 0.5*math.sin(a), 0.09), verts=12)
cyl("turret", col, 0.40, 0.42, r2=0.34, loc=(0,0,0.28), verts=64, bevel=0.02)
cyl("turret_ring", col, 0.43, 0.05, loc=(0,0,0.1), verts=64)

# --- shoulder (J1/J2)
box("shoulder_housing", col, (0.70, 0.56, 0.44), loc=(0.02,0,0.74), bevel=0.1)
cyl("j2_axle", col, 0.25, 0.70, loc=(0.12,0,0.88), rot=(R90,0,0), verts=64, bevel=0.02)
cyl("j2_motor", col, 0.16, 0.26, loc=(0.12,0.47,0.88), rot=(R90,0,0), verts=48, bevel=0.02)
cyl("j2_motor_cap", col, 0.12, 0.06, loc=(0.12,0.62,0.88), rot=(R90,0,0), verts=32)
box("counterweight", col, (0.34,0.40,0.34), loc=(-0.42,0,0.82), bevel=0.08)

# --- upper arm (J2 -> J3)
J2 = Vector((0.12,0,0.88)); J3 = Vector((0.50,0,2.02))
link_between("upper_arm", col, J2, J3, 0.34, 0.30, bevel=0.1)
link_between("upper_arm_rib", col, J2 + Vector((0,0.16,0)), J3 + Vector((0,0.16,0)), 0.16, 0.06, bevel=0.025)
link_between("upper_arm_rib2", col, J2 + Vector((0,-0.16,0)), J3 + Vector((0,-0.16,0)), 0.16, 0.06, bevel=0.025)
cyl("j3_axle", col, 0.21, 0.52, loc=J3, rot=(R90,0,0), verts=64, bevel=0.02)
cyl("j3_motor", col, 0.13, 0.2, loc=J3 + Vector((0,-0.36,0)), rot=(R90,0,0), verts=48, bevel=0.015)

# --- forearm (J3 -> J5)
J5 = Vector((1.72,0,1.72))
box("forearm_motor_pack", col, (0.36,0.34,0.30), loc=J3 + Vector((-0.26,0,0.08)), bevel=0.07)
tube_between("forearm", col, J3 + Vector((-0.05,0,0.02)), J5 + Vector((-0.24,0,0.05)), 0.17, r2=0.12, verts=56)
tube_between("j4_roll", col, J5 + Vector((-0.30,0,0.06)), J5 + Vector((-0.12,0,0.02)), 0.135, verts=48)
cyl("j5_axle", col, 0.12, 0.30, loc=J5, rot=(R90,0,0), verts=48, bevel=0.015)
box("wrist_fork_l", col, (0.20,0.04,0.22), loc=J5 + Vector((-0.02,0.15,0)), bevel=0.03)
box("wrist_fork_r", col, (0.20,0.04,0.22), loc=J5 + Vector((-0.02,-0.15,0)), bevel=0.03)

# --- wrist down to tool
F = J5 + Vector((0.06,0,-0.36))
tube_between("wrist_link", col, J5, F, 0.095, r2=0.085, verts=40)
cyl("flange", col, 0.11, 0.05, loc=F + Vector((0,0,-0.02)), verts=48)
box("gripper_body", col, (0.30,0.13,0.11), loc=F + Vector((0,0,-0.10)), bevel=0.025)
for s, nm in ((1,"finger_a"),(-1,"finger_b")):
    box(nm, col, (0.045,0.09,0.20), loc=F + Vector((0.085*s,0,-0.25)), bevel=0.012)
    box(nm+"_pad", col, (0.012,0.08,0.07), loc=F + Vector((0.058*s,0,-0.31)), bevel=0.004)

# --- workpiece held between fingers
cyl("workpiece", col, 0.05, 0.14, loc=F + Vector((0,0,-0.31)), rot=(R90,0,0), verts=32)

# --- dress pack cable (curve -> mesh)
cu = bpy.data.curves.new("cable", "CURVE"); cu.dimensions = '3D'
sp = cu.splines.new('BEZIER')
pts = [(-0.3,0.3,0.3),( -0.2,0.32,0.95),(0.25,0.28,1.6),(0.1,0.22,2.2),(0.9,0.2,1.98),(1.45,0.18,1.85)]
sp.bezier_points.add(len(pts)-1)
for bp,p in zip(sp.bezier_points, pts):
    bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
cu.bevel_depth = 0.035; cu.bevel_resolution = 4; cu.resolution_u = 24
co = bpy.data.objects.new("cable", cu); col.objects.link(co)

result = {"objects": len(col.objects)}
