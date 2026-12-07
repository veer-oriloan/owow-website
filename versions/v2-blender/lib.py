# Shared modelling helpers for OWOW particle source models.
import bpy, bmesh, math
from mathutils import Vector, Matrix

SCENE = "OWOW_Models"

def scene():
    sc = bpy.data.scenes.get(SCENE)
    if sc is None:
        sc = bpy.data.scenes.new(SCENE)
    if bpy.context.window is not None:
        bpy.context.window.scene = sc
    return sc

def collection(name, clear=True):
    sc = scene()
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        sc.collection.children.link(col)
    if clear:
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    return col

def _link(obj, col):
    col.objects.link(obj)
    return obj

def mesh_obj(name, bm, col):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    return _link(bpy.data.objects.new(name, me), col)

def box(name, col, size, loc=(0,0,0), rot=(0,0,0), bevel=0.0, segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = mesh_obj(name, bm, col)
    o.location = loc; o.rotation_euler = rot
    if bevel > 0:
        m = o.modifiers.new("bev", "BEVEL"); m.width = bevel; m.segments = segs
    return o

def cyl(name, col, r, depth, loc=(0,0,0), rot=(0,0,0), verts=48, r2=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    o = mesh_obj(name, bm, col)
    o.location = loc; o.rotation_euler = rot
    if bevel > 0:
        m = o.modifiers.new("bev", "BEVEL"); m.width = bevel; m.segments = 3; m.limit_method = 'ANGLE'
    return o

def sphere(name, col, r, loc=(0,0,0), scale=(1,1,1), seg=32, ring=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    o = mesh_obj(name, bm, col)
    o.location = loc; o.scale = scale
    return o

def torus(name, col, R, r, loc=(0,0,0), rot=(0,0,0), seg=48, rseg=16):
    bm = bmesh.new()
    verts=[]
    for i in range(seg):
        a = 2*math.pi*i/seg
        ring=[]
        for j in range(rseg):
            b = 2*math.pi*j/rseg
            x = (R + r*math.cos(b))*math.cos(a); y = (R + r*math.cos(b))*math.sin(a); z = r*math.sin(b)
            ring.append(bm.verts.new((x,y,z)))
        verts.append(ring)
    for i in range(seg):
        for j in range(rseg):
            bm.faces.new((verts[i][j], verts[(i+1)%seg][j], verts[(i+1)%seg][(j+1)%rseg], verts[i][(j+1)%rseg]))
    o = mesh_obj(name, bm, col)
    o.location = loc; o.rotation_euler = rot
    return o

def link_between(name, col, p0, p1, w, d, bevel=0.03):
    """Rounded box spanning p0->p1 (length axis = local Z)."""
    p0 = Vector(p0); p1 = Vector(p1)
    v = p1 - p0
    o = box(name, col, (w, d, v.length), bevel=bevel)
    o.location = (p0 + p1) / 2
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    return o

def tube_between(name, col, p0, p1, r, r2=None, verts=40):
    p0 = Vector(p0); p1 = Vector(p1); v = p1 - p0
    o = cyl(name, col, r, v.length, r2=r2, verts=verts)
    o.location = (p0 + p1) / 2
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    return o

def skin_chain(name, col, verts, edges, radii, subsurf=2):
    """Skin-modifier body from a skeleton graph."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(v) for v in verts], edges, [])
    o = _link(bpy.data.objects.new(name, me), col)
    o.modifiers.new("skin", "SKIN")
    sv = me.skin_vertices[0].data
    for i, r in enumerate(radii):
        sv[i].radius = (r if isinstance(r, (int,float)) else r[0], r if isinstance(r,(int,float)) else r[1])
    sv[0].use_root = True
    s = o.modifiers.new("sub", "SUBSURF"); s.levels = subsurf; s.render_levels = subsurf
    return o

def export(colname, path, draco=False):
    sc = scene()
    bpy.ops.object.select_all(action='DESELECT')
    col = bpy.data.collections[colname]
    for o in col.all_objects:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_materials='NONE', export_normals=False,
                              export_texcoords=False, export_yup=True,
                              export_draco_mesh_compression_enable=draco,
                              export_draco_mesh_compression_level=7,
                              export_draco_position_quantization=14)

def solo(colname):
    """Show only one model collection (for preview renders)."""
    sc = scene()
    for c in sc.collection.children:
        lc = bpy.context.view_layer.layer_collection.children.get(c.name)
        if lc: lc.exclude = (c.name != colname)

def preview(colname, path, cam_loc=(4.5,-4.5,2.6), target=(0,0,1.0), lens=50):
    sc = scene(); solo(colname)
    cam = bpy.data.objects.get("OWOW_Cam")
    if cam is None:
        cam = bpy.data.objects.new("OWOW_Cam", bpy.data.cameras.new("OWOW_Cam"))
        sc.collection.objects.link(cam)
    cam.location = cam_loc; cam.data.lens = lens
    d = Vector(target) - Vector(cam_loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'
    sc.display.shading.show_cavity = True
    sc.render.resolution_x = 900; sc.render.resolution_y = 700
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)


# ------------------------------------------------------------------ detail helpers (v2)

def _orient(o, loc, rot):
    o.location = loc; o.rotation_euler = rot
    return o

def lathe(name, col, profile, loc=(0,0,0), rot=(0,0,0), segs=48):
    """Revolve a (radius, z) profile around local Z. Profile runs bottom->top."""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2*math.pi*i/segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r*ca, r*sa, z)) for (r, z) in profile])
    n = len(profile)
    for i in range(segs):
        A = rings[i]; B = rings[(i+1) % segs]
        for j in range(n-1):
            try: bm.faces.new((A[j], B[j], B[j+1], A[j+1]))
            except ValueError: pass
    # caps where the profile ends off-axis
    if profile[0][0] > 1e-6: bm.faces.new([r[0] for r in reversed(rings)])
    if profile[-1][0] > 1e-6: bm.faces.new([r[-1] for r in rings])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return _orient(mesh_obj(name, bm, col), loc, rot)

def hexbolt(name, col, loc, rot=(0,0,0), s=0.03, washer=True, stub=0.0):
    """Hex head (+ washer, + thread stub) on local +Z, seated at loc."""
    from mathutils import Euler
    R = Euler(rot).to_matrix()
    base = Vector(loc)
    if washer:
        w = cyl(name+"_washer", col, s*1.05, s*0.18, verts=24)
        w.location = base + R @ Vector((0,0,s*0.09)); w.rotation_euler = rot
    h = cyl(name, col, s*0.82, s*0.62, verts=6, bevel=s*0.06)
    h.location = base + R @ Vector((0,0,s*0.18 + s*0.31)); h.rotation_euler = rot
    if stub > 0:
        t = cyl(name+"_stub", col, s*0.42, stub, verts=16)
        t.location = base + R @ Vector((0,0,s*0.8 + stub/2)); t.rotation_euler = rot
    return h

def bolt_circle(prefix, col, center, rot, R, n, s, phase=0.0, washer=False):
    from mathutils import Euler
    M = Euler(rot).to_matrix()
    for i in range(n):
        a = phase + 2*math.pi*i/n
        p = Vector(center) + M @ Vector((R*math.cos(a), R*math.sin(a), 0))
        hexbolt(f"{prefix}{i}", col, p, rot, s=s, washer=washer)

def finned(name, col, r, length, loc=(0,0,0), rot=(0,0,0), fins=8, fin_r=None, verts=40):
    """Motor can with cooling fins and an end cap, along local Z."""
    from mathutils import Euler
    M = Euler(rot).to_matrix(); c = Vector(loc)
    body = cyl(name, col, r, length, verts=verts, bevel=r*0.08)
    body.location = c; body.rotation_euler = rot
    fr = fin_r or r*1.18
    for i in range(fins):
        z = -length*0.38 + (length*0.76)*i/max(1,fins-1)
        f = cyl(f"{name}_fin{i}", col, fr, length*0.025, verts=verts)
        f.location = c + M @ Vector((0,0,z)); f.rotation_euler = rot
    cap = cyl(name+"_cap", col, r*0.72, length*0.08, verts=verts, bevel=r*0.04)
    cap.location = c + M @ Vector((0,0,length*0.54)); cap.rotation_euler = rot
    return body

def mesh_panel(name, col, w, h, nx, ny, wire=0.006, frame=0.03, loc=(0,0,0), rot=(0,0,0)):
    """Framed wire-mesh panel in local XZ."""
    from mathutils import Euler
    M = Euler(rot).to_matrix(); c = Vector(loc)
    def put(o, p):
        o.location = c + M @ Vector(p); o.rotation_euler = rot
    for sx in (-1, 1):
        put(box(f"{name}_fv{sx}", col, (frame, frame, h)), (sx*w/2, 0, 0))
    for sz in (-1, 1):
        put(box(f"{name}_fh{sz}", col, (w, frame, frame)), (0, 0, sz*h/2))
    for i in range(1, nx):
        put(box(f"{name}_wv{i}", col, (wire, wire, h)), (-w/2 + w*i/nx, 0, 0))
    for j in range(1, ny):
        put(box(f"{name}_wh{j}", col, (w, wire, wire)), (0, 0, -h/2 + h*j/ny))

