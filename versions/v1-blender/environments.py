# Six compact industry vignettes for the "Where robots clock in" section.
import sys, math, random, importlib
sys.path.insert(0, "/Users/veer/OWOW/blender")
import lib; importlib.reload(lib)
from lib import *
import bpy
from mathutils import Vector
R90 = math.radians(90)
rnd = random.Random(7)

# 1. Manufacturing — conveyor line with engine blocks + overhead gantry
c = collection("EnvManufacturing")
box("belt", c, (3.2,0.6,0.06), loc=(0,0,0.85), bevel=0.02)
for x in (-1.5,-0.5,0.5,1.5):
    for y in (-0.27,0.27): box(f"leg{x}{y}", c, (0.06,0.06,0.82), loc=(x,y,0.41))
for i in range(17):
    cyl(f"roller{i}", c, 0.035, 0.62, loc=(-1.6+i*0.2,0,0.8), rot=(R90,0,0), verts=16)
box("rail_l", c, (3.2,0.03,0.08), loc=(0,0.32,0.9)); box("rail_r", c, (3.2,0.03,0.08), loc=(0,-0.32,0.9))
for i,x in enumerate((-1.1,0.0,1.1)):
    box(f"block{i}", c, (0.5,0.36,0.3), loc=(x,0,1.03), bevel=0.03)
    for k in range(4): cyl(f"bore{i}{k}", c, 0.055, 0.04, loc=(x-0.18+k*0.12,0,1.19), verts=20)
    box(f"head{i}", c, (0.46,0.3,0.08), loc=(x,0,1.24), bevel=0.02)
for x in (-1.6,1.6):
    for y in (-0.6,0.6): box(f"gpost{x}{y}", c, (0.08,0.08,2.2), loc=(x,y,1.1))
box("gbeam_a", c, (3.3,0.08,0.1), loc=(0,0.6,2.2)); box("gbeam_b", c, (3.3,0.08,0.1), loc=(0,-0.6,2.2))
box("gcarriage", c, (0.3,1.3,0.12), loc=(0.0,0,2.12), bevel=0.02)
tube_between("gz", c, (0,0,2.06), (0,0,1.55), 0.05, verts=20)
box("gtool", c, (0.18,0.18,0.1), loc=(0,0,1.5), bevel=0.02)

# 2. Electronics assembly — PCB, components, tweezers, magnifier ring
c = collection("EnvElectronics")
box("pcb", c, (2.4,1.6,0.05), loc=(0,0,0.025), bevel=0.01)
box("cpu", c, (0.5,0.5,0.06), loc=(-0.2,0.1,0.08), bevel=0.01)
for i in range(10):
    for side in (-1,1):
        box(f"cpupin{i}{side}", c, (0.025,0.08,0.01), loc=(-0.42+i*0.05,0.1+side*0.29,0.055))
for i in range(4): box(f"ram{i}", c, (0.9,0.09,0.06), loc=(0.6,-0.55+i*0.14,0.08), bevel=0.005)
for i in range(14):
    x = rnd.uniform(-1.1,1.1); y = rnd.uniform(-0.75,0.75)
    if abs(x+0.2)<0.35 and abs(y-0.1)<0.35: continue
    cyl(f"cap{i}", c, rnd.uniform(0.04,0.08), rnd.uniform(0.1,0.22), loc=(x,y,0.13), verts=20)
for i in range(18):
    x = rnd.uniform(-1.1,1.1); y = rnd.uniform(-0.75,0.75)
    box(f"smd{i}", c, (0.07,0.04,0.02), loc=(x,y,0.06))
box("conn", c, (0.2,0.6,0.16), loc=(-1.05,-0.4,0.13), bevel=0.01)
# tweezers placing a chip
tube_between("tw_a", c, (1.4,0.9,0.9), (0.35,0.25,0.16), 0.022, r2=0.008, verts=10)
tube_between("tw_b", c, (1.45,0.82,0.9), (0.40,0.18,0.16), 0.022, r2=0.008, verts=10)
box("chip_held", c, (0.08,0.08,0.02), loc=(0.37,0.2,0.14))


# 3. Logistics — pallet racking with boxes, floor pallet stack
c = collection("EnvLogistics")
for x in (-1.5,-0.5,0.5,1.5):
    for y in (-0.35,0.35): box(f"upright{x}{y}", c, (0.06,0.06,2.6), loc=(x,y+0.9,1.3))
for z in (0.05,0.9,1.75):
    for y in (-0.35,0.35): box(f"beam{z}{y}", c, (3.06,0.05,0.1), loc=(0,y+0.9,z+0.05))
    for bx in (-1.0,0.0,1.0):
        n = rnd.randint(2,4)
        for k in range(n):
            w = rnd.uniform(0.25,0.4); h = rnd.uniform(0.2,0.45)
            box(f"rbox{z}{bx}{k}", c, (w,0.55,h), loc=(bx-0.35+k*0.25,0.9,z+0.1+h/2), bevel=0.005)
box("pallet", c, (1.0,0.9,0.12), loc=(0.3,-0.8,0.06))
for i,(dx,dy,dz) in enumerate([(-0.23,-0.2,0),(0.23,-0.2,0),(-0.23,0.2,0),(0.23,0.2,0),(-0.23,-0.2,1),(0.23,-0.2,1),(0,0.2,1),(0,0,2)]):
    box(f"pbox{i}", c, (0.44,0.38,0.32), loc=(0.3+dx,-0.8+dy,0.29+dz*0.33), bevel=0.006)
# pallet jack
box("jack_fork_a", c, (1.0,0.16,0.06), loc=(-0.9,-0.6,0.05)); box("jack_fork_b", c, (1.0,0.16,0.06), loc=(-0.9,-1.0,0.05))
tube_between("jack_handle", c, (-1.45,-0.8,0.15), (-1.8,-0.8,1.1), 0.025, verts=12)
torus("jack_grip", c, 0.1, 0.02, loc=(-1.82,-0.8,1.18), rot=(R90,0,0))

# 4. Retail — two gondola shelves, products, basket
c = collection("EnvRetail")
for side, y in (("b",0.6),):
    box(f"back{side}", c, (2.8,0.04,1.9), loc=(0,y+(0.25 if y>0 else -0.25),0.95))
    for z in (0.1,0.55,1.0,1.45):
        box(f"shelf{side}{z}", c, (2.8,0.5,0.03), loc=(0,y,z))
        x = -1.3
        while x < 1.3:
            kind = rnd.random()
            if kind < 0.45:
                r = rnd.uniform(0.04,0.06); h = rnd.uniform(0.18,0.32)
                cyl(f"bottle{side}{z}{x:.2f}", c, r, h, loc=(x,y,z+h/2+0.015), verts=14)
                x += r*2+0.02
            else:
                w = rnd.uniform(0.1,0.18); h = rnd.uniform(0.15,0.32)
                box(f"pack{side}{z}{x:.2f}", c, (w,0.18,h), loc=(x+w/2,y,z+h/2+0.015))
                x += w+0.015
box("basket", c, (0.45,0.3,0.22), loc=(0.6,0,0.11), bevel=0.02)
torus("basket_handle", c, 0.18, 0.012, loc=(0.6,0,0.25), rot=(R90,0,0))

# 5. Hospitality — made bed, nightstand + lamp, room-service tray
c = collection("EnvHospitality")
box("bed_base", c, (2.1,1.7,0.35), loc=(0,0,0.18), bevel=0.03)
box("mattress", c, (2.0,1.6,0.25), loc=(0,0,0.48), bevel=0.08, segs=4)
box("duvet", c, (1.3,1.68,0.08), loc=(0.35,0,0.64), bevel=0.04, segs=4)
box("duvet_fold", c, (0.3,1.7,0.12), loc=(-0.25,0,0.66), bevel=0.05, segs=4)
for y in (-0.4,0.4): box(f"pillow{y}", c, (0.4,0.65,0.16), loc=(-0.75,y,0.68), bevel=0.07, segs=4)
box("headboard", c, (0.1,1.8,1.1), loc=(-1.08,0,0.75), bevel=0.03)
box("nightstand", c, (0.5,0.45,0.55), loc=(-0.8,1.2,0.28), bevel=0.02)
cyl("lamp_base", c, 0.08, 0.3, loc=(-0.8,1.2,0.7), r2=0.05, verts=24)
cyl("lamp_shade", c, 0.18, 0.25, loc=(-0.8,1.2,1.0), r2=0.12, verts=32)
box("tray", c, (0.6,0.4,0.03), loc=(0.45,0,0.7), bevel=0.01)
cyl("cup", c, 0.05, 0.09, loc=(0.35,-0.08,0.76), verts=20)
cyl("plate", c, 0.14, 0.015, loc=(0.55,0.06,0.72), verts=32)
cyl("glass", c, 0.035, 0.16, loc=(0.32,0.12,0.79), verts=16)

# 6. Agriculture — crop rows + harvest crates
c = collection("EnvAgriculture")
for row in range(4):
    y = -1.05 + row*0.7
    box(f"ridge{row}", c, (3.2,0.3,0.1), loc=(0,y,0.05), bevel=0.04)
    for k in range(7):
        x = -1.4 + k*0.46 + rnd.uniform(-0.04,0.04)
        tube_between(f"stem{row}{k}", c, (x,y,0.1), (x,y,0.55), 0.016, verts=8)
        for l in range(6):
            a = l*math.pi/3 + rnd.uniform(-0.3,0.3)
            h = 0.22 + l*0.065
            sphere(f"leaf{row}{k}{l}", c, 0.15, loc=(x+0.14*math.cos(a), y+0.14*math.sin(a), h+0.08),
                   scale=(1.0,0.45,0.16), seg=12, ring=6).rotation_euler = (0.5, 0, a)
for i,x in enumerate((-0.4,0.15)):
    box(f"crate{i}", c, (0.5,0.35,0.25), loc=(x,1.55,0.125), bevel=0.01)
    for k in range(7):
        sphere(f"produce{i}{k}", c, 0.06, loc=(x-0.18+k*0.06, 1.55+rnd.uniform(-0.1,0.1), 0.27), seg=12, ring=8)
result={"ok":True}
