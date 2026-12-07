# Make 800px-wide copies of the hero frames for phones (web/public/renders/hero-sm).
import bpy, os
SRC = "/Users/veer/OWOW/web/public/renders/hero"
DST = "/Users/veer/OWOW/web/public/renders/hero-sm"
os.makedirs(DST, exist_ok=True)
sc = bpy.context.scene
sc.render.image_settings.file_format = 'WEBP'
sc.render.image_settings.quality = 78
n = 0
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".webp"): continue
    img = bpy.data.images.load(os.path.join(SRC, f))
    w, h = img.size
    img.scale(800, round(800 * h / w))
    img.save_render(os.path.join(DST, f), scene=sc)
    bpy.data.images.remove(img)
    n += 1
print("RESIZED", n)
