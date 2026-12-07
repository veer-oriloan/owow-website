# Build every model and trace it into line-drawing data for the V3 site.
#   Blender -b --factory-startup --python blender/drawings.py [-- name ...]
# Raw projections go to blender/drawings/raw; run svg_post.py (make_drawings.sh)
# to produce the compact JSON the site imports.
import sys, os, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
for m in ["robot_arm", "hand_wrench", "worker_bench", "environments"]:
    exec(open(f"/Users/veer/OWOW/blender/{m}.py").read())
import bpy
import lib, lineart
importlib.reload(lib); importlib.reload(lineart)

RAW = "/Users/veer/OWOW/blender/drawings/raw"
os.makedirs(RAW, exist_ok=True)
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

def drop(colname, prefix):
    c = bpy.data.collections[colname]
    for o in list(c.objects):
        if o.name.startswith(prefix):
            c.objects.unlink(o)

drop("HandWrench", "pipe")

# ---- deployment scene: the same bench and task, done by a robot arm ----------
from mathutils import Vector, Matrix
HUMAN = ("leg_", "knee_pad", "cargo_pocket", "boot", "torso", "collar", "zip", "chest_pocket", "vest_", "belt",
         "buckle", "pouch", "arm_", "cuff_", "glove_", "ratchet", "imu_", "head", "jaw", "nose", "ear", "glasses",
         "hardhat", "hat_", "headcam", "chest_pack")
wb = bpy.data.collections["WorkerBench"]
dep = lib.collection("Deploy")
for o in list(wb.objects):
    if not o.name.startswith(HUMAN):
        dep.objects.link(o)
# robot arm scaled and set on a pedestal where the technician stood, gripper over the gearbox
s_, T = 0.6, Vector((-0.42, 0.0, 0.55))
M = Matrix.Translation(T) @ Matrix.Scale(s_, 4)
for o in list(bpy.data.collections["RobotArm"].objects):
    if o.parent is None:
        o.matrix_world = M @ o.matrix_world
    dep.objects.link(o)
ped = lib.box("deploy_pedestal", dep, (0.98, 0.98, 0.55), loc=(T.x, 0, 0.275), bevel=0.012, segs=2)
lib.box("deploy_pedestal_plate", dep, (1.06, 1.06, 0.03), loc=(T.x, 0, 0.015))
# shared framing for demonstration (human) and deployment (robot) so they line up
fitcol = lib.collection("DemoDeployFit")
for o in set(list(wb.objects) + list(dep.objects)):
    fitcol.objects.link(o)
DEMO_VIEW, DEMO_RES = (0.25, -1.0, 0.42), (1600, 1150)
for c in bpy.context.scene.collection.children:
    lc = bpy.context.view_layer.layer_collection.children.get(c.name)
    if lc: lc.exclude = False
DEMO_FRAME = lineart.fit("DemoDeployFit", DEMO_VIEW, DEMO_RES, pad=1.06)

JOBS = {
    "arm": dict(col="RobotArm", view=(3.6, -4.0, 1.6), res=(1400, 1400),
                anchors=["j2_hub", "j3_hub", "j5_hub", "gripper_body", "j2_motor", "spring_body"]),
    "hand": dict(col="HandWrench", view=(0.35, 0.9, 0.15), res=(1400, 1400),
                 layers={"bolt": lambda n: n.startswith(("bolt", "flange", "nut", "thread")),
                         "wrench": lambda n: n.startswith("wrench"),
                         "imu": lambda n: n.startswith("imu"),
                         "hand": lambda n: n.startswith(("glove", "index", "middle", "ring", "pinky", "thumb"))},
                 anchors=["bolt_main", "wrench_ring", "wrench_jaw_head", "imu_module", "index_j3", "middle_j3", "ring_j3", "pinky_j3", "thumb_j3", "glove_plate"]),
    "deploy": dict(col="Deploy", view=DEMO_VIEW, res=DEMO_RES, frame=DEMO_FRAME,
                   layers={"robot": lambda n: n.startswith(("gripper", "finger", "workpiece", "tool_flange", "flange_bolt", "hose"))},
                   anchors=["gripper_body", "j2_hub", "gearbox"]),
    "worker_solo": dict(col="WorkerBench", view=(0.45, -1.0, 0.4), res=(1400, 1200),
                        layers={"headcam": lambda n: n.startswith("headcam"),
                                "imu": lambda n: n.startswith(("imu_l", "imu_r"))}),
    "worker": dict(col="WorkerBench", view=DEMO_VIEW, res=DEMO_RES, frame=DEMO_FRAME,
                   layers={"headcam": lambda n: n.startswith("headcam"),
                           "imu": lambda n: n.startswith(("imu_l", "imu_r")),
                           "task": lambda n: n.startswith(("gear", "shaft", "cover_bolt", "ratchet"))},
                   anchors=["headcam_body", "imu_r", "imu_l", "gearbox", "chest_pack"]),
    "manufacturing": dict(col="EnvManufacturing", view=(1.0, -1.0, 0.7), res=(1600, 1100)),
    "electronics": dict(col="EnvElectronics", view=(1.0, -1.0, 0.9), res=(1600, 1100)),
    "logistics": dict(col="EnvLogistics", view=(1.0, -1.0, 0.65), res=(1600, 1100)),
    "retail": dict(col="EnvRetail", view=(0.7, -1.0, 0.55), res=(1600, 1100)),
    "hospitality": dict(col="EnvHospitality", view=(1.0, -1.0, 0.75), res=(1600, 1100)),
    "agriculture": dict(col="EnvAgriculture", view=(2.3, -4.9, 1.6), res=(1600, 1100)),
}

for name, j in JOBS.items():
    if only and name not in only:
        continue
    lib.solo(j["col"])
    out = lineart.trace(j["col"], f"{RAW}/{name}.svg", j["view"], res=j["res"], layers=j.get("layers"), anchors=j.get("anchors", ()), frame=j.get("frame"))
    print("DRAWN", name, list(out))
