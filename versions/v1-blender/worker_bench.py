# Worker wearing a head-mounted capture rig + wrist IMUs, working at an industrial bench.
import sys, math, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector

col = collection("WorkerBench")
R90 = math.radians(90)

V = [
 (0.00,0,1.00),(0.02,0,1.20),(0.06,0,1.38),(0.11,0,1.53),(0.15,0,1.60),     # 0-4 pelvis..neck top
 (0.07,0.19,1.45),(0.17,0.27,1.20),(0.40,0.20,1.00),(0.48,0.16,0.965),       # 5-8 L arm
 (0.07,-0.19,1.45),(0.20,-0.27,1.22),(0.43,-0.16,1.02),(0.51,-0.12,0.985),   # 9-12 R arm
 (0.00,0.10,0.95),(0.05,0.12,0.52),(0.00,0.12,0.09),(0.15,0.12,0.035),        # 13-16 L leg
 (0.00,-0.10,0.95),(0.07,-0.13,0.52),(0.02,-0.14,0.09),(0.17,-0.14,0.035),    # 17-20 R leg
]
E = [(0,1),(1,2),(2,3),(3,4),(2,5),(5,6),(6,7),(7,8),(2,9),(9,10),(10,11),(11,12),
     (0,13),(13,14),(14,15),(15,16),(0,17),(17,18),(18,19),(19,20)]
Rd = [(0.17,0.13),(0.16,0.12),(0.21,0.15),(0.06,0.06),(0.055,0.055),
      (0.085,0.085),(0.062,0.062),(0.045,0.045),(0.055,0.035),
      (0.085,0.085),(0.062,0.062),(0.045,0.045),(0.055,0.035),
      (0.10,0.10),(0.075,0.075),(0.052,0.052),(0.05,0.04),
      (0.10,0.10),(0.075,0.075),(0.052,0.052),(0.05,0.04)]
skin_chain("body", col, V, E, Rd, subsurf=2)

# head (tilted down toward the work) + hard hat + head camera
sphere("head", col, 0.105, loc=(0.19,0,1.69), scale=(1.0,0.9,1.12))
hat = sphere("hardhat", col, 0.13, loc=(0.18,0,1.74), scale=(1.1,0.98,0.78))
cyl("hat_brim", col, 0.16, 0.012, loc=(0.2,0,1.725), r2=0.15, verts=48)
box("hat_ridge", col, (0.24,0.03,0.03), loc=(0.17,0,1.84), bevel=0.012)
box("headcam_body", col, (0.06,0.09,0.045), loc=(0.33,0,1.775), rot=(0,math.radians(25),0), bevel=0.008)
cyl("headcam_lens_l", col, 0.012, 0.02, loc=(0.365,0.025,1.76), rot=(0,R90+math.radians(25),0), verts=20)
cyl("headcam_lens_r", col, 0.012, 0.02, loc=(0.365,-0.025,1.76), rot=(0,R90+math.radians(25),0), verts=20)
# wrist IMU bands
for nm, p in (("imu_l",(0.40,0.20,1.00)),("imu_r",(0.43,-0.16,1.02))):
    box(nm, col, (0.05,0.07,0.035), loc=p, bevel=0.01)
# chest strap pack (battery / recorder)
box("chest_pack", col, (0.06,0.16,0.12), loc=(0.23,0,1.33), bevel=0.015)

# workbench
box("bench_top", col, (0.75,1.5,0.06), loc=(0.82,0,0.90), bevel=0.01)
for x in (0.5,1.14):
    for y in (-0.68,0.68):
        box(f"bench_leg{x}{y}", col, (0.05,0.05,0.87), loc=(x,y,0.435))
box("bench_shelf", col, (0.7,1.45,0.03), loc=(0.82,0,0.2))
box("crate", col, (0.4,0.5,0.24), loc=(0.82,-0.35,0.34), bevel=0.01)
# workpiece: gearbox with input shaft + bolts
box("gearbox", col, (0.24,0.30,0.16), loc=(0.68,0.0,1.01), bevel=0.02)
cyl("gear_cover", col, 0.1, 0.03, loc=(0.68,0.0,1.105), verts=40)
cyl("shaft", col, 0.025, 0.24, loc=(0.68,0.26,1.0), rot=(R90,0,0), verts=20)
for i in range(6):
    a = i*math.pi/3
    cyl(f"cover_bolt{i}", col, 0.011, 0.02, loc=(0.68+0.08*math.cos(a), 0.08*math.sin(a), 1.125), verts=6)
# bench vise
box("vise_base", col, (0.16,0.14,0.05), loc=(0.95,0.52,0.955), bevel=0.01)
box("vise_jaw_a", col, (0.04,0.14,0.09), loc=(0.90,0.52,1.02), bevel=0.008)
box("vise_jaw_b", col, (0.04,0.14,0.09), loc=(1.00,0.52,1.02), bevel=0.008)
tube_between("vise_screw", col, (1.02,0.52,1.0), (1.22,0.52,1.0), 0.01, verts=12)
# pegboard with hanging tools
box("pegboard", col, (0.02,1.5,0.8), loc=(1.2,0,1.35))
tools = [(-0.55,0.16),(-0.42,0.20),(-0.3,0.24),(-0.12,0.18),(0.05,0.28),(0.22,0.2),(0.4,0.16),(0.55,0.22)]
for i,(y,L) in enumerate(tools):
    box(f"tool{i}", col, (0.015,0.025 if i%3 else 0.05,L), loc=(1.18,y,1.55-L/2), bevel=0.005)
# task lamp
tube_between("lamp_arm1", col, (1.15,-0.6,0.93), (1.0,-0.55,1.45), 0.012, verts=12)
tube_between("lamp_arm2", col, (1.0,-0.55,1.45), (0.8,-0.35,1.42), 0.012, verts=12)
cyl("lamp_head", col, 0.07, 0.08, loc=(0.78,-0.33,1.38), r2=0.03, rot=(0,math.radians(-20),0), verts=32)
result={"n":len(col.objects)}
