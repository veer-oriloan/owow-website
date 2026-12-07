# Six industry vignettes for "Where robots clock in" — v2, detailed.
import sys, math, random, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector
R90 = math.radians(90)
YAX = (R90, 0, 0)
XAX = (0, R90, 0)
rnd = random.Random(7)


def mini_arm(prefix, c, base, yaw, reach=0.9, scale=1.0):
    """Compact 6-axis arm for the factory cell."""
    s = scale
    ca, sa = math.cos(yaw), math.sin(yaw)
    B = Vector(base)
    def P(x, y, z):
        return B + Vector((x * ca - y * sa, x * sa + y * ca, z)) * s
    lathe(prefix + "base", c, [(0, 0), (0.22 * s, 0), (0.22 * s, 0.05 * s), (0.17 * s, 0.09 * s), (0.15 * s, 0.3 * s), (0, 0.3 * s)], loc=B, segs=48)
    bolt_circle(prefix + "bbolt", c, B + Vector((0, 0, 0.05 * s)), (0, 0, 0), 0.19 * s, 8, 0.012 * s)
    j2 = P(0.04, 0, 0.42)
    box(prefix + "shoulder", c, (0.26 * s, 0.24 * s, 0.22 * s), loc=P(0.0, 0, 0.36), rot=(0, 0, yaw), bevel=0.05 * s, segs=3)
    cyl(prefix + "j2", c, 0.1 * s, 0.3 * s, loc=j2, rot=(R90, 0, yaw), verts=40)
    finned(prefix + "m2", c, 0.055 * s, 0.14 * s, loc=P(0.04, 0.22, 0.42), rot=(-R90, 0, yaw), fins=5)
    j3 = P(0.18, 0, 0.42 + 0.48)
    link_between(prefix + "upper", c, j2, j3, 0.13 * s, 0.11 * s, bevel=0.04 * s)
    cyl(prefix + "j3", c, 0.08 * s, 0.22 * s, loc=j3, rot=(R90, 0, yaw), verts=40)
    j5 = P(0.18 + reach * 0.55, 0, 0.9 - 0.06)
    tube_between(prefix + "fore", c, j3, j5, 0.065 * s, r2=0.05 * s, verts=32)
    box(prefix + "wristpack", c, (0.14 * s, 0.13 * s, 0.12 * s), loc=P(0.08, 0, 0.92), rot=(0, 0, yaw), bevel=0.03 * s, segs=2)
    cyl(prefix + "j5", c, 0.05 * s, 0.14 * s, loc=j5, rot=(R90, 0, yaw), verts=32)
    tip = j5 + Vector((0, 0, -0.2 * s))
    tube_between(prefix + "wrist", c, j5, tip, 0.04 * s, verts=24)
    box(prefix + "grip", c, (0.12 * s, 0.05 * s, 0.05 * s), loc=tip + Vector((0, 0, -0.03 * s)), rot=(0, 0, yaw), bevel=0.01 * s, segs=1)
    for k in (-1, 1):
        box(f"{prefix}finger{k}", c, (0.015 * s, 0.04 * s, 0.08 * s), loc=tip + Vector((0.04 * k * ca, 0.04 * k * sa, -0.09 * s)), rot=(0, 0, yaw), bevel=0.004 * s, segs=1)


# ================================================================ 1. Manufacturing — robot cell on an engine line
c = collection("EnvManufacturing")
# conveyor: frame, legs, rollers, guides, drive motor
box("frame_l", c, (3.6, 0.05, 0.1), loc=(0, 0.33, 0.8), bevel=0.008, segs=1)
box("frame_r", c, (3.6, 0.05, 0.1), loc=(0, -0.33, 0.8), bevel=0.008, segs=1)
for x in (-1.6, -0.55, 0.55, 1.6):
    for y in (-0.33, 0.33):
        box(f"leg{x}{y}", c, (0.06, 0.05, 0.76), loc=(x, y, 0.38), bevel=0.005, segs=1)
        box(f"foot{x}{y}", c, (0.12, 0.1, 0.015), loc=(x, y, 0.008))
    box(f"crossbar{x}", c, (0.04, 0.62, 0.04), loc=(x, 0, 0.3))
for i in range(36):
    cyl(f"roller{i}", c, 0.032, 0.6, loc=(-1.75 + i * 0.1, 0, 0.84), rot=YAX, verts=20)
for y in (-0.36, 0.36):
    box(f"guide{y}", c, (3.6, 0.015, 0.05), loc=(0, y, 0.95), bevel=0.004, segs=1)
    for k in range(7):
        cyl(f"guidepost{y}{k}", c, 0.008, 0.12, loc=(-1.5 + k * 0.5, y, 0.9), verts=10)
finned("drive_motor", c, 0.08, 0.24, loc=(1.86, -0.46, 0.72), rot=YAX, fins=6)
box("drive_gearbox", c, (0.16, 0.14, 0.18), loc=(1.86, -0.34, 0.74), bevel=0.02, segs=2)
# engine blocks on pallets, with bores, head bolts and a timing cover
for i, x in enumerate((-1.2, 0.0, 1.2)):
    box(f"pallet{i}", c, (0.62, 0.5, 0.04), loc=(x, 0, 0.895), bevel=0.006, segs=1)
    box(f"block{i}", c, (0.5, 0.34, 0.26), loc=(x, 0, 1.05), bevel=0.025, segs=2)
    for k in range(4):
        lathe(f"bore{i}{k}", c, [(0.042, -0.02), (0.055, -0.02), (0.055, 0.0), (0.042, 0.0)], loc=(x - 0.18 + k * 0.12, 0, 1.2), segs=32)
    for k in range(10):
        hexbolt(f"headbolt{i}{k}", c, (x - 0.22 + (k % 5) * 0.11, (0.12 if k < 5 else -0.12), 1.18), s=0.012, washer=False)
    box(f"timing{i}", c, (0.04, 0.3, 0.2), loc=(x + 0.27, 0, 1.04), bevel=0.02, segs=2)
    cyl(f"crank{i}", c, 0.04, 0.06, loc=(x + 0.31, 0, 0.98), rot=XAX, verts=24)
    for k in range(4):
        box(f"rib{i}{k}", c, (0.02, 0.36, 0.18), loc=(x - 0.18 + k * 0.12, 0, 1.03))
# two robots tending the line
mini_arm("ra_", c, (-0.6, -0.95, 0.0), math.radians(70), reach=0.9, scale=1.3)
mini_arm("rb_", c, (0.7, 0.95, 0.0), math.radians(-110), reach=0.9, scale=1.3)
for b in ((-0.6, -0.95), (0.7, 0.95)):
    box(f"robot_plinth{b[0]}", c, (0.5, 0.5, 0.06), loc=(b[0], b[1], 0.03), bevel=0.01, segs=1)
# safety fence behind the cell
for k in range(4):
    mesh_panel(f"fence{k}", c, 0.95, 1.4, 6, 9, wire=0.006, frame=0.03, loc=(-1.45 + k * 0.97, 1.65, 0.75))
for k in range(5):
    box(f"fencepost{k}", c, (0.05, 0.05, 1.5), loc=(-1.935 + k * 0.97, 1.65, 0.75))
# control cabinet + stack light
box("cabinet", c, (0.5, 0.3, 1.2), loc=(2.15, 1.0, 0.6), bevel=0.01, segs=1)
box("cabinet_door", c, (0.46, 0.02, 1.12), loc=(2.15, 0.84, 0.6), bevel=0.006, segs=1)
for k in range(3):
    cyl(f"cab_button{k}", c, 0.018, 0.02, loc=(2.03 + k * 0.08, 0.82, 0.95), rot=YAX, verts=16)
box("cab_screen", c, (0.2, 0.02, 0.14), loc=(2.15, 0.825, 0.75), bevel=0.004, segs=1)
cyl("stack_pole", c, 0.012, 0.3, loc=(2.3, 1.0, 1.35), verts=12)
for k in range(3):
    cyl(f"stack_lamp{k}", c, 0.035, 0.06, loc=(2.3, 1.0, 1.52 + k * 0.065), verts=24, bevel=0.004)
# ================================================================ 2. Electronics assembly — PCB under a pick-and-place head
c = collection("EnvElectronics")
box("pcb", c, (2.4, 1.6, 0.04), loc=(0, 0, 0.02), bevel=0.006, segs=1)
for (x, y) in ((-1.12, -0.72), (1.12, -0.72), (-1.12, 0.72), (1.12, 0.72)):
    torus(f"mount{x}{y}", c, 0.035, 0.01, loc=(x, y, 0.042), seg=24, rseg=6)
# copper traces: Manhattan routes between pads
for k in range(26):
    x0 = rnd.uniform(-1.05, 1.05); y0 = rnd.uniform(-0.7, 0.7)
    L1 = rnd.uniform(0.15, 0.6); L2 = rnd.uniform(0.1, 0.4)
    box(f"trace{k}a", c, (L1, 0.012, 0.004), loc=(x0 + L1 / 2, y0, 0.042))
    box(f"trace{k}b", c, (0.012, L2, 0.004), loc=(x0 + L1, y0 + L2 / 2, 0.042))
# QFP processor with pins on four sides
box("cpu", c, (0.42, 0.42, 0.05), loc=(-0.25, 0.12, 0.07), bevel=0.008, segs=1)
cyl("cpu_dot", c, 0.02, 0.004, loc=(-0.4, 0.27, 0.097), verts=16)
for i in range(14):
    off = -0.195 + i * 0.03
    for (dx, dy, sx, sy) in ((off, 0.235, 0.012, 0.06), (off, -0.235, 0.012, 0.06), (0.235, off, 0.06, 0.012), (-0.235, off, 0.06, 0.012)):
        box(f"pin{i}{dx:.2f}{dy:.2f}", c, (sx, sy, 0.008), loc=(-0.25 + dx, 0.12 + dy, 0.048))
# BGA memory chips (ball grid visible at the edges)
for k in range(3):
    box(f"mem{k}", c, (0.3, 0.18, 0.04), loc=(0.55, -0.45 + k * 0.24, 0.07), bevel=0.006, segs=1)
# electrolytic capacitors (lathe cans with vent cross)
for i in range(9):
    x = rnd.uniform(-1.0, 1.0); y = rnd.uniform(-0.65, 0.65)
    if abs(x + 0.25) < 0.4 and abs(y - 0.12) < 0.4: continue
    if x > 0.3 and y < 0.0: continue
    r = rnd.uniform(0.04, 0.07); h = rnd.uniform(0.12, 0.2)
    lathe(f"cap{i}", c, [(0, 0.04), (r, 0.04), (r, 0.04 + h - 0.01), (r * 0.94, 0.04 + h), (0, 0.04 + h)], segs=28)
    bpy.data.objects[f"cap{i}"].location = (x, y, 0)
    torus(f"cap{i}_band", c, r * 1.01, 0.004, loc=(x, y, 0.04 + h * 0.75), seg=24, rseg=4)
# SMD passives
for i in range(30):
    box(f"smd{i}", c, (0.05, 0.026, 0.016), loc=(rnd.uniform(-1.05, 1.05), rnd.uniform(-0.7, 0.7), 0.05), rot=(0, 0, rnd.choice((0, R90))))
# header pins + connectors on the edge
box("header", c, (0.6, 0.06, 0.05), loc=(-0.5, -0.68, 0.065))
for i in range(12):
    box(f"hpin{i}", c, (0.012, 0.012, 0.14), loc=(-0.77 + i * 0.05, -0.68, 0.11))
box("usb", c, (0.16, 0.2, 0.08), loc=(-1.1, 0.1, 0.08), bevel=0.01, segs=1)
box("power_jack", c, (0.14, 0.16, 0.12), loc=(-1.1, -0.3, 0.1), bevel=0.01, segs=1)
# pick-and-place gantry: two rails, bridge, head with three nozzles
for y in (-0.95, 0.95):
    box(f"rail{y}", c, (2.8, 0.06, 0.06), loc=(0, y, 1.1), bevel=0.008, segs=1)
    for x in (-1.3, 1.3):
        box(f"rail_post{x}{y}", c, (0.05, 0.05, 1.1), loc=(x, y, 0.55))
box("bridge", c, (0.14, 2.0, 0.12), loc=(0.35, 0, 1.18), bevel=0.015, segs=2)
box("head", c, (0.22, 0.2, 0.3), loc=(0.35, 0.18, 0.98), bevel=0.02, segs=2)
for k in range(3):
    tube_between(f"nozzle{k}", c, (0.29 + k * 0.06, 0.18, 0.83), (0.29 + k * 0.06, 0.18, 0.5 if k == 1 else 0.68), 0.012, r2=0.006, verts=12)
box("picked_chip", c, (0.08, 0.08, 0.015), loc=(0.35, 0.18, 0.49))
cu = bpy.data.curves.new("head_cable", "CURVE"); cu.dimensions = '3D'
sp = cu.splines.new('BEZIER'); pts = [(0.35, 0.2, 1.14), (0.35, 0.5, 1.4), (0.35, 0.9, 1.3)]
sp.bezier_points.add(len(pts) - 1)
for bp, p in zip(sp.bezier_points, pts):
    bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
cu.bevel_depth = 0.02; cu.resolution_u = 16
c.objects.link(bpy.data.objects.new("head_cable", cu))
# component reels on the feeder side
for k in range(4):
    lathe(f"reel{k}", c, [(0.03, -0.01), (0.15, -0.01), (0.15, 0.01), (0.03, 0.01)], loc=(1.4, -0.45 + k * 0.3, 0.2), rot=(0, R90, 0), segs=40)
    cyl(f"reel_hub{k}", c, 0.04, 0.05, loc=(1.4, -0.45 + k * 0.3, 0.2), rot=(0, R90, 0), verts=20)
    box(f"feeder{k}", c, (0.4, 0.04, 0.05), loc=(1.2, -0.45 + k * 0.3, 0.06))

# ================================================================ 3. Logistics — racking, pallets, pallet jack
c = collection("EnvLogistics")
RY = 0.95
for x in (-1.55, -0.52, 0.52, 1.55):
    for dy in (-0.38, 0.38):
        box(f"upright{x}{dy}", c, (0.07, 0.06, 2.6), loc=(x, RY + dy, 1.3), bevel=0.004, segs=1)
        for k in range(26):
            box(f"perf{x}{dy}{k}", c, (0.072, 0.02, 0.03), loc=(x, RY + dy, 0.12 + k * 0.095))
    for k in range(6):
        box(f"brace{x}{k}", c, (0.025, 0.74, 0.025), loc=(x, RY, 0.25 + k * 0.42), rot=(0.55 if k % 2 else -0.55, 0, 0))
for z in (0.05, 0.92, 1.8):
    for dy in (-0.38, 0.38):
        box(f"beam{z}{dy}", c, (3.12, 0.05, 0.12), loc=(0, RY + dy, z + 0.06), bevel=0.006, segs=1)
    for bx in (-1.03, 0.0, 1.03):
        mesh_panel(f"deck{z}{bx}", c, 0.98, 0.74, 8, 1, wire=0.008, frame=0.012, loc=(bx, RY, z + 0.125), rot=(R90, 0, 0))
        n = rnd.randint(2, 3)
        for k in range(n):
            w = rnd.uniform(0.26, 0.32); h = rnd.uniform(0.22, 0.5); d = 0.6
            bxp = bx - 0.32 + k * 0.33
            box(f"rbox{z}{bx}{k}", c, (w, d, h), loc=(bxp, RY, z + 0.13 + h / 2), bevel=0.006, segs=1)
            box(f"rtape{z}{bx}{k}", c, (0.05, d + 0.004, 0.004), loc=(bxp, RY, z + 0.13 + h + 0.002))
            box(f"rlabel{z}{bx}{k}", c, (0.08, 0.004, 0.06), loc=(bxp, RY - d / 2 - 0.002, z + 0.13 + h * 0.6))
# a real pallet: deck boards, stringer blocks
def pallet(prefix, cx, cy, z0=0.0):
    for k in range(7):
        box(f"{prefix}top{k}", c, (1.2, 0.1, 0.02), loc=(cx, cy - 0.45 + k * 0.15, z0 + 0.134))
    for k in range(3):
        box(f"{prefix}bot{k}", c, (1.2, 0.1, 0.02), loc=(cx, cy - 0.45 + k * 0.45, z0 + 0.01))
        for j in range(3):
            box(f"{prefix}blk{k}{j}", c, (0.12, 0.1, 0.1), loc=(cx - 0.54 + j * 0.54, cy - 0.45 + k * 0.45, z0 + 0.07))
pallet("pa_", 0.25, -0.7)
for i, (dx, dy, dz) in enumerate([(-0.3, -0.2, 0), (0.3, -0.2, 0), (-0.3, 0.22, 0), (0.3, 0.22, 0), (-0.3, -0.2, 1), (0.3, -0.2, 1), (0.0, 0.22, 1), (0.0, 0.0, 2)]):
    w, d, h = (0.56, 0.4, 0.32)
    p = (0.25 + dx, -0.7 + dy, 0.145 + h / 2 + dz * h)
    box(f"pbox{i}", c, (w, d, h), loc=p, bevel=0.005, segs=1)
    box(f"ptape{i}", c, (w + 0.004, 0.05, 0.004), loc=(p[0], p[1], p[2] + h / 2 + 0.002))
pallet("pb_", -1.2, -0.75)
# pallet jack
for y in (-0.72, -1.02):
    box(f"jack_fork{y}", c, (1.1, 0.16, 0.06), loc=(-1.25, y + 0.15, 0.06), bevel=0.01, segs=1)
    cyl(f"jack_roller{y}", c, 0.04, 0.08, loc=(-0.75, y + 0.15, 0.04), rot=YAX, verts=20)
box("jack_body", c, (0.22, 0.52, 0.3), loc=(-1.88, -0.72, 0.22), bevel=0.04, segs=2)
cyl("jack_wheel", c, 0.09, 0.07, loc=(-1.92, -0.72, 0.09), rot=YAX, verts=28)
tube_between("jack_handle", c, (-1.92, -0.72, 0.38), (-2.25, -0.72, 1.15), 0.025, verts=16)
torus("jack_grip", c, 0.11, 0.022, loc=(-2.28, -0.72, 1.24), rot=(R90, 0, 0), seg=32, rseg=8)

# ================================================================ 4. Retail — gondola, products, basket
c = collection("EnvRetail")
Y0 = 0.6
box("back", c, (2.8, 0.04, 1.95), loc=(0, Y0 + 0.27, 0.975))
for k in range(28):
    for j in range(2):
        cyl(f"peg{k}{j}", c, 0.006, 0.01, loc=(-1.35 + k * 0.1, Y0 + 0.25, 1.78 + j * 0.08), rot=YAX, verts=8)
box("base_kick", c, (2.8, 0.5, 0.1), loc=(0, Y0, 0.05))
for x in (-1.4, 1.4):
    box(f"upright{x}", c, (0.04, 0.55, 1.95), loc=(x, Y0, 0.975))
def bottle(name, x, y, z, r, h):
    lathe(name, c, [(0, 0), (r, 0), (r, h * 0.62), (r * 0.45, h * 0.82), (r * 0.36, h * 0.9), (r * 0.4, h * 0.92), (r * 0.4, h), (0, h)], loc=(x, y, z), segs=16)
def can(name, x, y, z, r, h):
    lathe(name, c, [(0, 0), (r * 0.9, 0), (r, 0.01), (r, h - 0.012), (r * 0.9, h), (0, h)], loc=(x, y, z), segs=16)
def jar(name, x, y, z, r, h):
    lathe(name, c, [(0, 0), (r, 0), (r, h * 0.8), (r * 0.8, h * 0.85), (r * 0.82, h), (0, h)], loc=(x, y, z), segs=16)
for zi, z in enumerate((0.12, 0.56, 1.0, 1.44)):
    box(f"shelf{zi}", c, (2.76, 0.5, 0.025), loc=(0, Y0, z))
    box(f"pricestrip{zi}", c, (2.76, 0.012, 0.04), loc=(0, Y0 - 0.256, z - 0.005))
    for k in range(10):
        box(f"tag{zi}{k}", c, (0.08, 0.004, 0.03), loc=(-1.2 + k * 0.27, Y0 - 0.264, z - 0.005))
    x = -1.3
    kind = zi % 4
    while x < 1.28:
        for row in (-0.12, 0.08):
            yy = Y0 + row
            if kind == 0:
                bottle(f"bottle{zi}{x:.2f}{row}", x, yy, z + 0.013, 0.045, 0.3); step = 0.1
            elif kind == 1:
                can(f"can{zi}{x:.2f}{row}", x, yy, z + 0.013, 0.035, 0.12); step = 0.075
                can(f"can{zi}{x:.2f}{row}b", x, yy, z + 0.133, 0.035, 0.12)
            elif kind == 2:
                w = 0.17; h = 0.3
                box(f"cereal{zi}{x:.2f}{row}", c, (w, 0.07, h), loc=(x + w / 2 - 0.04, yy, z + 0.013 + h / 2), bevel=0.003, segs=1); step = w + 0.015
            else:
                jar(f"jar{zi}{x:.2f}{row}", x, yy, z + 0.013, 0.05, 0.16); step = 0.115
        x += step
# shopping basket: wire mesh on four sides + handles
BK = Vector((0.55, -0.15, 0.0))
mesh_panel("basket_f", c, 0.46, 0.24, 9, 4, wire=0.005, frame=0.012, loc=BK + Vector((0, -0.16, 0.13)))
mesh_panel("basket_b", c, 0.46, 0.24, 9, 4, wire=0.005, frame=0.012, loc=BK + Vector((0, 0.16, 0.13)))
mesh_panel("basket_l", c, 0.32, 0.24, 6, 4, wire=0.005, frame=0.012, loc=BK + Vector((-0.23, 0, 0.13)), rot=(0, 0, R90))
mesh_panel("basket_r", c, 0.32, 0.24, 6, 4, wire=0.005, frame=0.012, loc=BK + Vector((0.23, 0, 0.13)), rot=(0, 0, R90))
box("basket_floor", c, (0.46, 0.32, 0.01), loc=BK + Vector((0, 0, 0.01)))
for s in (-1, 1):
    torus(f"basket_handle{s}", c, 0.17, 0.01, loc=BK + Vector((0, 0.14 * s, 0.25)), rot=(R90, 0, 0), seg=40, rseg=6)
can("basket_item_a", BK.x - 0.1, BK.y, 0.02, 0.035, 0.12)
bottle("basket_item_b", BK.x + 0.08, BK.y + 0.04, 0.02, 0.04, 0.26)

# ================================================================ 5. Hospitality — guest room turnover
c = collection("EnvHospitality")
box("bed_base", c, (2.1, 1.7, 0.3), loc=(0, 0, 0.17), bevel=0.02, segs=2)
for x in (-0.95, 0.95):
    for y in (-0.75, 0.75):
        cyl(f"bed_leg{x}{y}", c, 0.03, 0.04, loc=(x, y, 0.02), verts=16)
box("mattress", c, (2.0, 1.62, 0.24), loc=(0, 0, 0.44), bevel=0.07, segs=4)
for k in range(5):
    box(f"mattress_seam{k}", c, (2.0, 0.006, 0.004), loc=(0, -0.65 + k * 0.32, 0.565))
box("duvet", c, (1.3, 1.7, 0.08), loc=(0.35, 0, 0.6), bevel=0.04, segs=4)
for k in range(5):   # quilt stitch lines
    box(f"quilt_x{k}", c, (0.006, 1.66, 0.004), loc=(-0.15 + k * 0.25, 0, 0.642))
for k in range(6):
    box(f"quilt_y{k}", c, (1.26, 0.006, 0.004), loc=(0.35, -0.7 + k * 0.28, 0.642))
box("duvet_fold", c, (0.3, 1.72, 0.12), loc=(-0.25, 0, 0.63), bevel=0.05, segs=4)
for y in (-0.4, 0.4):
    box(f"pillow{y}", c, (0.42, 0.66, 0.16), loc=(-0.74, y, 0.64), rot=(0, math.radians(-18), 0), bevel=0.07, segs=4)
box("headboard", c, (0.08, 1.9, 1.15), loc=(-1.08, 0, 0.72), bevel=0.02, segs=2)
for k in range(5):
    box(f"hb_panel{k}", c, (0.03, 0.34, 0.85), loc=(-1.03, -0.76 + k * 0.38, 0.78), bevel=0.02, segs=3)
# nightstands with drawer + lamps
for s in (1, -1):
    y = 1.22 * s
    box(f"nightstand{s}", c, (0.48, 0.44, 0.55), loc=(-0.8, y, 0.275), bevel=0.015, segs=2)
    box(f"ns_drawer{s}", c, (0.01, 0.38, 0.16), loc=(-0.555, y, 0.42), bevel=0.003, segs=1)
    tube_between(f"ns_handle{s}", c, (-0.54, y - 0.06, 0.42), (-0.54, y + 0.06, 0.42), 0.006, verts=10)
    lathe(f"lamp_base{s}", c, [(0, 0), (0.08, 0), (0.08, 0.02), (0.03, 0.05), (0.045, 0.18), (0.02, 0.3), (0, 0.3)], loc=(-0.85, y, 0.55), segs=32)
    lathe(f"lamp_shade{s}", c, [(0.17, 0.0), (0.175, 0.0), (0.125, 0.25), (0.12, 0.25)], loc=(-0.85, y, 0.8), segs=40)
# room-service trolley with cloche, cups, folded towels
T = Vector((0.9, 1.35, 0.0))
box("trolley_top", c, (0.7, 0.45, 0.03), loc=T + Vector((0, 0, 0.78)), bevel=0.006, segs=1)
box("trolley_shelf", c, (0.7, 0.45, 0.02), loc=T + Vector((0, 0, 0.25)))
for dx in (-0.32, 0.32):
    for dy in (-0.2, 0.2):
        tube_between(f"trolley_post{dx}{dy}", c, T + Vector((dx, dy, 0.08)), T + Vector((dx, dy, 0.78)), 0.012, verts=12)
        torus(f"trolley_wheel{dx}{dy}", c, 0.035, 0.012, loc=T + Vector((dx, dy, 0.045)), rot=(R90, 0, 0), seg=20, rseg=6)
tube_between("trolley_rail", c, T + Vector((-0.38, -0.22, 0.86)), T + Vector((-0.38, 0.22, 0.86)), 0.01, verts=12)
lathe("cloche", c, [(0.0, 0.18), (0.04, 0.175), (0.1, 0.14), (0.14, 0.07), (0.15, 0.0), (0.16, 0.0)], loc=T + Vector((0.08, 0.0, 0.795)), segs=40)
sphere("cloche_knob", c, 0.018, loc=T + Vector((0.08, 0.0, 0.99)), seg=16, ring=10)
lathe("plate", c, [(0, 0), (0.17, 0), (0.18, 0.012), (0.17, 0.016), (0, 0.006)], loc=T + Vector((0.08, 0.0, 0.795)), segs=40)
for k, (dx, dy) in enumerate(((-0.22, -0.12), (-0.22, 0.12))):
    lathe(f"cup{k}", c, [(0, 0), (0.03, 0), (0.042, 0.07), (0.04, 0.075), (0, 0.075)], loc=T + Vector((dx, dy, 0.795)), segs=24)
    torus(f"cup_handle{k}", c, 0.018, 0.005, loc=T + Vector((dx + 0.045, dy, 0.835)), rot=(R90, 0, 0), seg=16, rseg=5)
for k in range(4):
    box(f"towel{k}", c, (0.4, 0.3, 0.05), loc=T + Vector((0, 0, 0.29 + k * 0.052)), bevel=0.02, segs=3)

# ================================================================ 6. Agriculture — orchard harvest (v3)
# Built to read at a glance as particles: an apple tree with a ladder, crates
# of picked apples, a tractor, and furrowed, uneven ground.
c = collection("EnvAgriculture")
from mathutils import Matrix

def ground_h(x, y):
    return 0.07 * math.sin(1.3 * x + 0.5 * y) + 0.045 * math.sin(2.1 * y - 0.4 * x) + 0.03 * math.sin(3.7 * x)

def poly_tube(name, pts, r):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts):
        p_.co = (q[0], q[1], q[2], 1)
    cu.bevel_depth = r; cu.bevel_resolution = 3
    o = bpy.data.objects.new(name, cu); c.objects.link(o)
    return o

def lumpy(name, r, loc, seed, amt=0.07):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    rr = random.Random(seed)
    for v in bm.verts:
        v.co *= 1.0 + rr.uniform(-amt, amt)
    o = mesh_obj(name, bm, c); o.location = loc
    return o

# ---- furrowed field (uneven ground)
for k in range(8):
    y = -1.25 + k * 0.24
    pts = [(x, y, ground_h(x, y) + 0.03) for x in [-1.9 + i * 0.1 for i in range(39)]]
    poly_tube(f"furrow{k}", pts, 0.035)
# young lettuce in the front furrows
for k in range(2):
    y = -1.25 + k * 0.24
    for j in range(9):
        x = -1.6 + j * 0.36 + rnd.uniform(-0.04, 0.04)
        z = ground_h(x, y) + 0.06
        for l in range(6):
            a = l * math.pi / 3 + rnd.uniform(-0.2, 0.2)
            lf = sphere(f"lettuce{k}{j}{l}", c, 0.075, loc=(x + 0.05 * math.cos(a), y + 0.05 * math.sin(a), z + 0.02),
                        scale=(1.0, 0.6, 0.35), seg=12, ring=6)
            lf.rotation_euler = (0.6, 0, a + math.pi / 2)
        sphere(f"lettuce{k}{j}c", c, 0.05, loc=(x, y, z + 0.05), seg=12, ring=8)

# ---- apple tree: trunk, branches, lumpy canopy, apples
T = Vector((-0.55, 0.55, ground_h(-0.55, 0.55)))
tube_between("tree_trunk", c, T, T + Vector((0.05, 0.0, 0.85)), 0.085, r2=0.06, verts=20)
lathe("tree_roots", c, [(0.0, 0.0), (0.16, 0.0), (0.09, 0.06), (0.07, 0.14), (0.0, 0.14)], loc=T, segs=20)
fork = T + Vector((0.05, 0.0, 0.85))
CAN = T + Vector((0.0, 0.0, 1.45))
branches = [Vector((0.42, 0.1, 0.35)), Vector((-0.4, -0.05, 0.4)), Vector((0.05, 0.35, 0.45)), Vector((0.05, -0.3, 0.5)), Vector((0.0, 0.0, 0.6))]
for i, d in enumerate(branches):
    tube_between(f"tree_branch{i}", c, fork, fork + d, 0.045, r2=0.025, verts=14)
blobs = []
for i in range(13):
    a = i * 2.4; ring = 0.55 if i < 9 else 0.28
    h = 0.0 if i < 9 else 0.3
    cpos = CAN + Vector((ring * math.cos(a) * 1.05, ring * math.sin(a) * 0.85, h + rnd.uniform(-0.08, 0.08)))
    r = rnd.uniform(0.3, 0.38) if i < 9 else rnd.uniform(0.32, 0.4)
    lumpy(f"canopy{i}", r, cpos, i)
    blobs.append((cpos, r))
lumpy("canopy_top", 0.36, CAN + Vector((0, 0, 0.5)), 99)
blobs.append((CAN + Vector((0, 0, 0.5)), 0.36))
for i in range(34):
    cpos, r = blobs[i % len(blobs)]
    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.5))).normalized()
    p = cpos + d * r * 0.98
    if (p - CAN).length < 0.5: continue
    sphere(f"apple{i}", c, 0.05, loc=p, seg=16, ring=10)
    tube_between(f"apple{i}_stem", c, p + Vector((0, 0, 0.045)), p + Vector((0.01, 0, 0.075)), 0.005, verts=6)

# ---- ladder leaning into the canopy
base = Vector((0.3, 0.05, ground_h(0.3, 0.05))); top = Vector((-0.12, 0.42, 1.42))
dv = top - base; side = dv.cross(Vector((0, 0, 1))).normalized()
for s_ in (1, -1):
    tube_between(f"ladder_rail{s_}", c, base + side * 0.17 * s_, top + side * 0.17 * s_, 0.022, verts=10)
for k in range(6):
    p = base + dv * (0.1 + k * 0.16)
    tube_between(f"ladder_rung{k}", c, p - side * 0.17, p + side * 0.17, 0.014, verts=8)

# ---- harvest crates full of apples
def crate(prefix, cx, cy, cz, full=True):
    W, D, H = 0.52, 0.36, 0.3
    for k in range(4):
        z = cz + 0.04 + k * 0.075
        box(f"{prefix}_sa{k}", c, (W, 0.014, 0.05), loc=(cx, cy - D / 2, z))
        box(f"{prefix}_sb{k}", c, (W, 0.014, 0.05), loc=(cx, cy + D / 2, z))
        box(f"{prefix}_sc{k}", c, (0.014, D, 0.05), loc=(cx - W / 2, cy, z))
        box(f"{prefix}_sd{k}", c, (0.014, D, 0.05), loc=(cx + W / 2, cy, z))
    for (dx, dy) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        box(f"{prefix}_post{dx}{dy}", c, (0.03, 0.03, H), loc=(cx + dx * (W / 2 - 0.01), cy + dy * (D / 2 - 0.01), cz + H / 2))
    box(f"{prefix}_floor", c, (W, D, 0.012), loc=(cx, cy, cz + 0.01))
    if full:
        for i in range(5):
            for j in range(3):
                sphere(f"{prefix}_apple{i}{j}", c, 0.05, loc=(cx - 0.2 + i * 0.1, cy - 0.11 + j * 0.11, cz + H - 0.02 + rnd.uniform(-0.01, 0.015)), seg=14, ring=8)
gz = ground_h(0.9, -0.55)
crate("crate_a", 0.75, -0.55, gz)
crate("crate_b", 1.3, -0.5, gz)
crate("crate_c", 1.02, -0.52, gz + 0.31)
for i in range(3):
    sphere(f"apple_ground{i}", c, 0.05, loc=(0.4 + i * 0.09, -0.85 + i * 0.03, ground_h(0.45, -0.85) + 0.05), seg=14, ring=8)

# ---- compact tractor, parked behind on the right, facing across the field
TR = Vector((1.3, 0.98, ground_h(1.3, 0.98))); yaw = math.radians(215)
cy_, sy_ = math.cos(yaw), math.sin(yaw)
def P(x, y, z):
    return TR + Vector((x * cy_ - y * sy_, x * sy_ + y * cy_, z))
def wheel(prefix, x, y, z, R, r, lugs):
    rot = (R90, 0, yaw)
    torus(prefix, c, R, r, loc=P(x, y, z), rot=rot, seg=40, rseg=12)
    cyl(prefix + "_hub", c, R * 0.55, r * 1.6, loc=P(x, y, z), rot=rot, verts=24)
    for k in range(lugs):
        a = 2 * math.pi * k / lugs
        # lug on the tread, across the tyre width
        p = P(x + (R + r * 0.85) * math.cos(a), y, z + (R + r * 0.85) * math.sin(a))
        lg = box(f"{prefix}_lug{k}", c, (0.05, r * 1.9, 0.035), loc=p)
        lg.rotation_euler = (0, -a, yaw)
for s_ in (1, -1):
    wheel(f"tr_rear{s_}", -0.38, 0.43 * s_, 0.43, 0.3, 0.12, 16)
    wheel(f"tr_front{s_}", 0.6, 0.34 * s_, 0.25, 0.16, 0.075, 12)
    fd = box(f"tr_fender{s_}", c, (0.62, 0.26, 0.035), loc=P(-0.38, 0.43 * s_, 0.88)); fd.rotation_euler = (0, 0, yaw)
box("tr_chassis", c, (1.25, 0.32, 0.18), loc=P(0.1, 0, 0.42), rot=(0, 0, yaw), bevel=0.02, segs=1)
box("tr_hood", c, (0.72, 0.44, 0.36), loc=P(0.36, 0, 0.64), rot=(0, 0, yaw), bevel=0.05, segs=2)
for k in range(5):
    box(f"tr_grille{k}", c, (0.02, 0.36, 0.022), loc=P(0.73, 0, 0.52 + k * 0.05), rot=(0, 0, yaw))
for s_ in (1, -1):
    cyl(f"tr_light{s_}", c, 0.035, 0.03, loc=P(0.73, 0.16 * s_, 0.78), rot=(0, R90, yaw), verts=16)
tube_between("tr_exhaust", c, P(0.5, 0.15, 0.8), P(0.5, 0.15, 1.22), 0.025, verts=12)
cyl("tr_exhaust_cap", c, 0.032, 0.03, loc=P(0.5, 0.15, 1.23), verts=12)
for (dx, dy) in ((-0.62, -0.3), (-0.62, 0.3), (-0.08, -0.3), (-0.08, 0.3)):
    tube_between(f"tr_post{dx}{dy}", c, P(dx, dy, 0.6), P(dx, dy, 1.48), 0.022, verts=10)
box("tr_roof", c, (0.64, 0.72, 0.05), loc=P(-0.35, 0, 1.5), rot=(0, 0, yaw), bevel=0.015, segs=1)
box("tr_seat", c, (0.24, 0.3, 0.06), loc=P(-0.42, 0, 0.86), rot=(0, 0, yaw), bevel=0.015, segs=1)
box("tr_seatback", c, (0.06, 0.3, 0.24), loc=P(-0.55, 0, 0.98), rot=(0, 0, yaw), bevel=0.015, segs=1)
tube_between("tr_column", c, P(-0.12, 0, 0.82), P(-0.22, 0, 1.06), 0.018, verts=10)
torus("tr_wheel", c, 0.1, 0.012, loc=P(-0.22, 0, 1.07), rot=(0, math.radians(-50), yaw), seg=24, rseg=6)
box("tr_hitch", c, (0.2, 0.08, 0.06), loc=P(-0.72, 0, 0.42), rot=(0, 0, yaw))
result = {"ok": True}
