# A right hand (with wrist IMU band) gripping a combination wrench on a pipe-flange bolt.
# Modelled in centimetres, scaled to metres at the end.
import sys, math, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector

col = collection("HandWrench")
R90 = math.radians(90)

def capsule_chain(name, pts, r0, r1):
    n = len(pts)
    for i in range(n-1):
        ra = r0 + (r1-r0)*i/(n-1); rb = r0 + (r1-r0)*(i+1)/(n-1)
        tube_between(f"{name}_seg{i}", col, pts[i], pts[i+1], ra, r2=rb, verts=20)
    for i,p in enumerate(pts):
        r = r0 + (r1-r0)*i/(n-1)
        sphere(f"{name}_j{i}", col, r*1.02, loc=p, seg=20, ring=10)

def finger(name, base, lens, angles, r0, r1):
    pts = [Vector(base)]; th = 0.0
    for L, a in zip(lens, angles):
        th += math.radians(a)
        d = Vector((0, -math.sin(th), math.cos(th)))
        pts.append(pts[-1] + d*L)
    capsule_chain(name, pts, r0, r1)
    return pts

# palm
palm = box("palm", col, (7.6, 2.7, 9.4), loc=(0.1, 0.0, 4.8), bevel=1.1, segs=4)
palm.modifiers.new("sub","SUBSURF").levels = 1
# fingers (curl around the wrench handle)
finger("index",  (3.0, -0.6, 9.2), (4.3, 2.5, 2.0), (66, 92, 58), 0.98, 0.78)
finger("middle", (1.0, -0.6, 9.6), (4.7, 2.9, 2.1), (70, 95, 60), 1.0, 0.8)
finger("ring",   (-1.1,-0.6, 9.3), (4.4, 2.7, 2.0), (74, 96, 60), 0.96, 0.76)
finger("pinky",  (-3.0,-0.6, 8.6), (3.4, 2.0, 1.8), (80, 98, 60), 0.85, 0.68)
# thumb wraps over the front of the grip
capsule_chain("thumb", [Vector((3.3,-0.6,2.6)), Vector((4.7,-2.6,5.9)), Vector((3.9,-5.0,7.7)), Vector((1.9,-6.3,8.9))], 1.35, 0.85)
sphere("thenar", col, 2.0, loc=(2.4,-0.8,3.8), scale=(1,0.7,1.25))

# forearm + wrist IMU band
tube_between("forearm", col, (0.2,0.1,0.6), (-0.6,0.8,-16), 2.55, r2=3.3, verts=40)
torus("imu_band", col, 2.95, 0.45, loc=(0.1,0.15,-2.4), rot=(0,0,0))
box("imu_module", col, (2.6,1.0,1.8), loc=(0.1,-3.1,-2.4), bevel=0.3)

# wrench (handle along X, flat in X-Z plane)
HY, HZ = -3.0, 9.4
box("wrench_handle", col, (19.0, 1.0, 1.9), loc=(-1.6, HY, HZ), bevel=0.35)
torus("wrench_ring", col, 1.85, 0.62, loc=(-11.6, HY, HZ), rot=(R90,0,0), seg=40)
box("wrench_neck_ring", col, (1.6, 1.0, 1.6), loc=(-10.2, HY, HZ), bevel=0.3)
box("wrench_jaw_head", col, (1.8, 1.0, 3.6), loc=(8.2, HY, HZ), bevel=0.3)
box("wrench_jaw_a", col, (2.4, 1.0, 0.9), loc=(9.9, HY, HZ+1.35), bevel=0.25)
box("wrench_jaw_b", col, (2.4, 1.0, 0.9), loc=(9.9, HY, HZ-1.35), bevel=0.25)

# flange + bolts (axis along -Y, in front of the wrench)
FX, FZ = -11.6, HZ
cyl("flange", col, 7.2, 1.8, loc=(FX, -5.3, FZ), rot=(R90,0,0), verts=72, bevel=0.15)
cyl("pipe", col, 4.6, 12, loc=(FX, -12.0, FZ), rot=(R90,0,0), verts=64)
cyl("pipe_weld", col, 4.9, 0.8, loc=(FX, -6.6, FZ), rot=(R90,0,0), verts=64)
cyl("bolt_main", col, 1.22, 1.6, loc=(FX, -3.6, FZ), rot=(R90,0,0), verts=6)
for i in range(1,8):
    a = i*2*math.pi/8
    x = FX + 5.6*math.cos(a); z = FZ + 5.6*math.sin(a)
    cyl(f"bolt{i}", col, 1.0, 1.2, loc=(x, -3.9, z), rot=(R90,0,0), verts=6)

# to metres, wrist near origin
for o in col.objects:
    o.location = Vector(o.location) * 0.01
    o.scale = Vector(o.scale) * 0.01
result = {"objects": len(col.objects)}
