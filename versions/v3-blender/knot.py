# Three-strand rope tied as a trefoil knot (for the line drawing).
import sys, math, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector

col = collection("Knot")

def curve(t):
    a = t * math.pi * 2
    return Vector((math.sin(a) + 2 * math.sin(2 * a), -math.sin(3 * a), math.cos(a) - 2 * math.cos(2 * a))) * 0.42

N = 900
ropeR, strandR, twists = 0.17, 0.088, 30
frames = []
for i in range(N + 1):
    t = i / N
    P = curve(t); T = (curve(t + 1e-4) - curve(t - 1e-4)).normalized()
    ref = Vector((0, 1, 0)) if abs(T.y) < 0.9 else Vector((1, 0, 0))
    Nn = T.cross(ref).normalized(); B = T.cross(Nn).normalized()
    frames.append((P, Nn, B))

for s in range(3):
    cu = bpy.data.curves.new(f"strand{s}", "CURVE"); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(N)
    for i, (P, Nn, B) in enumerate(frames):
        ph = (i / N) * math.pi * 2 * twists + s * math.pi * 2 / 3
        off = Nn * math.cos(ph) * (ropeR - strandR) + B * math.sin(ph) * (ropeR - strandR)
        q = P + off
        sp.points[i].co = (q.x, q.y, q.z, 1)
    sp.use_cyclic_u = True
    cu.bevel_depth = strandR; cu.bevel_resolution = 4
    col.objects.link(bpy.data.objects.new(f"strand{s}", cu))
result = {"ok": True}
