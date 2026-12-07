"""Recolour the MakeHuman work suit for V4 "Night Shift": stone-grey canvas overalls, charcoal tee.
Usage: Blender -b --factory-startup -P blender/real/make_tex_v4.py
Writes blender/real/tex/worksuit_v4_diffuse.png"""
import bpy, os, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "vendor", "makehuman", "data", "clothes", "male_worksuit01", "male_worksuit01_diffuse.png")
OUT = os.path.join(HERE, "tex", "worksuit_v4_diffuse.png")
FABRIC = np.array((0.50, 0.48, 0.445), dtype=np.float32)  # sRGB, warm stone grey
TEE = np.array((0.17, 0.17, 0.18), dtype=np.float32)      # sRGB, charcoal

img = bpy.data.images.load(SRC)
w, h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
rgb = px[..., :3]
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx = rgb.max(axis=2); mn = rgb.min(axis=2)
S = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
d = np.maximum(mx - mn, 1e-6)
H = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

blue = (H > 195) & (H < 260) & (S > 0.2) & (mx > 0.05)
yy, xx = np.mgrid[0:h, 0:w]
fy = 1 - yy / h; fx = xx / w
tee = (fx > 0.3) & (fx < 0.7) & (fy > 0.04) & (fy < 0.33) & (S < 0.15) & (lum > 0.5)

ref = np.median(lum[blue])
k = np.clip(lum / ref, 0.45, 1.7)[..., None]
out = px.copy()
out[..., :3] = np.where(blue[..., None], FABRIC[None, None, :] * k, out[..., :3])
kt = np.clip(lum / max(np.median(lum[tee]) if tee.any() else 1.0, 1e-3), 0.5, 1.3)[..., None]
out[..., :3] = np.where(tee[..., None], TEE[None, None, :] * kt, out[..., :3])
im = bpy.data.images.new("ws_v4", w, h, alpha=True)
im.pixels = out.ravel()
im.filepath_raw = OUT; im.file_format = "PNG"; im.save()
print("TEX", OUT, int(blue.sum()), int(tee.sum()))
