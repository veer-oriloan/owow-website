import sys, os, math, importlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mh_lib as L, mats as MT, robot6 as R6
import bpy
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/robot.png"
sc = L.reset_scene(1100, 0.6, 48)
sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.look = "None"
L.world_hdri(0.3, rot=math.radians(40))
col = bpy.data.collections.new("Robot"); sc.collection.children.link(col)
M = MT.robot_set()
arm = R6.Arm("RA", col, M, base_loc=(0, 0, 0.0), base_yaw=0.0)
tcp = arm.reach((0.85, -0.25, 0.35), tool_yaw=0.4)
print("TCP", tcp)
arm.cables()
L.plane((20, 20), (0, 0, 0), L.tex_material("Floor", "concrete_floor_worn_001", scale=3, tint="#77736e"), name="Floor")
L.spot("Key", (-1.5, -2.2, 2.8), 900, 45, (0.4, 0, 0.7), "#FFF2E4", blend=0.8, radius=0.3)
L.spot("Rim", (1.0, 1.6, 2.2), 900, 45, (0.4, 0, 0.8), "#DCE6F5", blend=0.7, radius=0.2)
L.area("Fill", (2.5, -2.0, 1.2), 60, 2, target=(0.3, 0, 0.6))
L.camera((1.6, -2.4, 1.3), (0.35, 0.0, 0.62), 40, focus=(0.4, 0, 0.7), fstop=5.6)
sc.render.image_settings.file_format = "PNG"
t = time.time(); L.render(OUT); print("TIME", time.time() - t)
