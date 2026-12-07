# Usage: Blender -b --factory-startup --python preview_cli.py -- <script> <collection> <out.png> [camx camy camz tx ty tz lens]
import sys, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
argv = sys.argv[sys.argv.index("--") + 1:]
script, colname, out = argv[0], argv[1], argv[2]
exec(open(f"/Users/veer/OWOW/blender/{script}.py").read())
import lib; importlib.reload(lib)
import bpy
cam = tuple(map(float, argv[3:6])) if len(argv) >= 6 else (4.5, -4.5, 2.6)
tgt = tuple(map(float, argv[6:9])) if len(argv) >= 9 else (0, 0, 1.0)
lens = float(argv[9]) if len(argv) >= 10 else 50
sc = lib.scene()
sc.render.resolution_percentage = 100
lib.preview(colname, out, cam_loc=cam, target=tgt, lens=lens)
n = sum(len(o.data.polygons) for o in bpy.data.collections[colname].all_objects if o.type == 'MESH')
print("PREVIEW_OK", colname, len(bpy.data.collections[colname].objects), "objects", n, "faces")
