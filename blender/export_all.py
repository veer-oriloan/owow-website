import sys, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
for m in ["robot_arm","hand_wrench","worker_bench","environments"]:
    exec(open(f"/Users/veer/OWOW/blender/{m}.py").read())
import lib; importlib.reload(lib)
import bpy
OUT = "/Users/veer/OWOW/web/public/models/"
names = {"RobotArm":"robot_arm","HandWrench":"hand_wrench","WorkerBench":"worker_bench",
         "EnvManufacturing":"env_manufacturing","EnvElectronics":"env_electronics","EnvLogistics":"env_logistics",
         "EnvRetail":"env_retail","EnvHospitality":"env_hospitality","EnvAgriculture":"env_agriculture"}
for col, fn in names.items():
    lib.solo(col)
    lib.export(col, OUT + fn + ".glb")
bpy.ops.wm.save_as_mainfile(filepath="/Users/veer/OWOW/blender/owow_models.blend", copy=True)
result = {"exported": list(names.values())}
