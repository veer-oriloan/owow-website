"""Post-process Line Art SVG exports into compact drawing data for the site.

python3 svg_post.py <name> <src_dir> <out_dir> [layer ...]

Reads <src_dir>/<name>.svg (+ <name>_<layer>.svg), normalises every layer to a
shared frame (longest side 1000 units, 2.5% padding), simplifies each polyline
(Ramer-Douglas-Peucker), drops tiny specks, and writes:
  <out_dir>/<name>.json      {w, h, layers: {main: [d...], <layer>: [d...]}}
  <out_dir>/<name>.preview.svg  black lines + orange highlight layers
"""
import json, re, sys, math

NUM = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")


def read_paths(path):
    try:
        txt = open(path).read()
    except FileNotFoundError:
        return []
    polys = []
    for d in re.findall(r'\sd="([^"]+)"', txt):
        # each path is M x,y L x,y L ... (possibly several M)
        for seg in re.split(r"(?=M)", d):
            nums = [float(n) for n in NUM.findall(seg)]
            pts = list(zip(nums[0::2], nums[1::2]))
            if len(pts) >= 2:
                polys.append(pts)
    return polys


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1e-9
    best, idx = -1, 0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        dist = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / L
        if dist > best:
            best, idx = dist, i
    if best > eps:
        return rdp(pts[: idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [pts[0], pts[-1]]


def length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def read_json(path):
    try:
        d = json.load(open(path))
    except FileNotFoundError:
        return [], 1.0
    return d["polys"], d["aspect"]


def read_anchors(path):
    try:
        return json.load(open(path)).get("anchors", {})
    except FileNotFoundError:
        return {}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    keep_frame = "--frame" in sys.argv  # use the full camera frame (aligned drawing pairs)
    name, src, out = args[0], args[1], args[2]
    layer_names = args[3:]
    raw = {"main": read_json(f"{src}/{name}.json")}
    for ln in layer_names:
        raw[ln] = read_json(f"{src}/{name}_{ln}.json")
    aspect = raw["main"][1]
    # frame coords (0..1) -> uniform units (x scaled by the frame aspect)
    layers = {ln: [[(x * aspect, y) for x, y in poly] for poly in polys] for ln, (polys, _) in raw.items()}
    allpts = [p for poly in layers["main"] for p in poly]
    if not allpts:
        raise SystemExit(f"no paths in {name}")
    xs = [p[0] for p in allpts]; ys = [p[1] for p in allpts]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    if keep_frame:
        minx, maxx, miny, maxy = 0.0, aspect, 0.0, 1.0
    span = max(maxx - minx, maxy - miny)
    k = 1000.0 / span
    pad = 25.0
    W = (maxx - minx) * k + pad * 2
    H = (maxy - miny) * k + pad * 2
    data = {"w": round(W), "h": round(H), "layers": {}, "anchors": {}}
    for an, (ax, ay) in read_anchors(f"{src}/{name}.json").items():
        data["anchors"][an] = [round((ax * aspect - minx) * k + pad, 1), round((ay - miny) * k + pad, 1)]
    for ln, polys in layers.items():
        out_d = []
        # plotter order: strokes sorted by where they start, top to bottom
        polys = sorted(polys, key=lambda pl: min(p[1] for p in pl) * 3 + min(p[0] for p in pl))
        for poly in polys:
            pts = [((x - minx) * k + pad, (y - miny) * k + pad) for x, y in poly]
            pts = rdp(pts, 0.35)
            if length(pts) < 2.0:
                continue
            d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
            out_d.append(d)
        # longer strokes first reads better when the drawing animates in
        data["layers"][ln] = out_d
    json.dump(data, open(f"{out}/{name}.json", "w"), separators=(",", ":"))
    colors = {"main": "#141413"}
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {data["w"]} {data["h"]}" width="{data["w"]}" height="{data["h"]}">',
           f'<rect width="100%" height="100%" fill="#D8D8D3"/>']
    for ln, ds in data["layers"].items():
        c = colors.get(ln, "#FF5A1F")
        w = 1.1 if ln == "main" else 2.0
        svg.append(f'<g fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">')
        svg += [f'<path d="{d}"/>' for d in ds]
        svg.append("</g>")
    svg.append("</svg>")
    open(f"{out}/{name}.preview.svg", "w").write("\n".join(svg))
    n = {k_: len(v) for k_, v in data["layers"].items()}
    size = len(json.dumps(data, separators=(",", ":")))
    print(f"POST {name} {data['w']}x{data['h']} paths={n} bytes={size}")


if __name__ == "__main__":
    main()
