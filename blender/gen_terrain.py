"""Survey-style contour drawing of rolling terrain (the 'real world' chapter).
Marching squares on a heightfield, then a perspective projection.
Writes drawings/raw/terrain.json in the same raw format lineart.py produces."""
import json, math

def h(x, z):
    return (0.55 * math.sin(x * 0.55 + 1.3) * math.cos(z * 0.7) + 0.25 * math.sin(x * 1.3 - z * 0.9)
            + 0.12 * math.sin(x * 3.1 + z * 2.3) + 0.5 * math.exp(-((x - 1.6) ** 2 + (z + 1.2) ** 2) * 0.35)
            + 0.32 * math.sin(0.9 * x + 1.7 * z) + 0.22 * math.cos(1.7 * x - 0.6 * z))

X0, X1, Z0, Z1, NX, NZ = -6.5, 6.5, -5.5, 3.5, 220, 150
gx = [X0 + (X1 - X0) * i / NX for i in range(NX + 1)]
gz = [Z0 + (Z1 - Z0) * j / NZ for j in range(NZ + 1)]
H = [[h(x, z) for x in gx] for z in gz]

def project(x, y, z):
    # camera above and in front of the field, looking slightly down
    cx, cy, cz = 0.0, 8.0, 7.5
    tx, ty, tz = 0.0, -0.4, -1.2
    fx, fy, fz = tx - cx, ty - cy, tz - cz
    fl = math.sqrt(fx * fx + fy * fy + fz * fz); fx, fy, fz = fx / fl, fy / fl, fz / fl
    rx, ry, rz = -fz, 0.0, fx; rl = math.hypot(rx, rz); rx, rz = rx / rl, rz / rl
    ux, uy, uz = ry * fz - rz * fy, rz * fx - rx * fz, rx * fy - ry * fx
    px, py, pz = x - cx, y - cy, z - cz
    d = px * fx + py * fy + pz * fz
    sx = (px * rx + py * ry + pz * rz) / d
    sy = (px * ux + py * uy + pz * uz) / d
    f = 1.45
    return 0.5 + sx * f / 1.6, 0.5 - sy * f

def interp(a, b, va, vb, lv):
    t = (lv - va) / (vb - va) if vb != va else 0.5
    return a + (b - a) * t

segs = []
levels = [l * 0.085 for l in range(-15, 17)]
for lv in levels:
    for j in range(NZ):
        for i in range(NX):
            v = [H[j][i], H[j][i + 1], H[j + 1][i + 1], H[j + 1][i]]
            p = [(gx[i], gz[j]), (gx[i + 1], gz[j]), (gx[i + 1], gz[j + 1]), (gx[i], gz[j + 1])]
            pts = []
            for k in range(4):
                a, b = k, (k + 1) % 4
                if (v[a] < lv) != (v[b] < lv):
                    t = (lv - v[a]) / (v[b] - v[a])
                    pts.append((p[a][0] + (p[b][0] - p[a][0]) * t, p[a][1] + (p[b][1] - p[a][1]) * t))
            if len(pts) >= 2:
                segs.append((lv, pts[0], pts[1]))
                if len(pts) == 4:
                    segs.append((lv, pts[2], pts[3]))

# chain segments into polylines per level
from collections import defaultdict
polys = []
bylevel = defaultdict(list)
for lv, a, b in segs:
    bylevel[lv].append((a, b))
key = lambda q: (round(q[0], 5), round(q[1], 5))
for lv, ss in bylevel.items():
    adj = defaultdict(list)
    for idx, (a, b) in enumerate(ss):
        adj[key(a)].append(idx); adj[key(b)].append(idx)
    used = [False] * len(ss)
    for s0 in range(len(ss)):
        if used[s0]:
            continue
        used[s0] = True
        a, b = ss[s0]
        line = [a, b]
        for direction in (1, 0):
            while True:
                end = line[-1] if direction else line[0]
                nxt = None
                for idx in adj[key(end)]:
                    if not used[idx]:
                        nxt = idx; break
                if nxt is None:
                    break
                used[nxt] = True
                p, q = ss[nxt]
                other = q if key(p) == key(end) else p
                if direction:
                    line.append(other)
                else:
                    line.insert(0, other)
        poly = [project(x, lv, z) for x, z in line]
        if len(poly) >= 2:
            polys.append([(round(x, 5), round(y, 5)) for x, y in poly])

# survey plate: the field boundary (draped on the terrain) + a coarse grid
def draped(points):
    return [project(x, h(x, z), z) for x, z in points]
N = 120
edge = lambda a, b: [(a[0] + (b[0] - a[0]) * t / N, a[1] + (b[1] - a[1]) * t / N) for t in range(N + 1)]
corners = [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)]
for k in range(4):
    polys.append([(round(x, 5), round(y, 5)) for x, y in draped(edge(corners[k], corners[(k + 1) % 4]))])
for i in range(1, 6):
    x = X0 + (X1 - X0) * i / 6
    polys.append([(round(a, 5), round(b, 5)) for a, b in draped(edge((x, Z0), (x, Z1)))])
for j in range(1, 4):
    z = Z0 + (Z1 - Z0) * j / 4
    polys.append([(round(a, 5), round(b, 5)) for a, b in draped(edge((X0, z), (X1, z)))])

json.dump({"aspect": 1.6, "polys": polys, "anchors": {}}, open("/Users/veer/OWOW/blender/drawings/raw/terrain.json", "w"))
print("TERRAIN", len(polys))
