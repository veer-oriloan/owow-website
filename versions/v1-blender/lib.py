# Shared modelling helpers for OWOW particle source models.
import bpy, bmesh, math
from mathutils import Vector, Matrix

SCENE = "OWOW_Models"

def scene():
    sc = bpy.data.scenes.get(SCENE)
    if sc is None:
        sc = bpy.data.scenes.new(SCENE)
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

def export(colname, path):
    sc = scene()
    bpy.ops.object.select_all(action='DESELECT')
    col = bpy.data.collections[colname]
    for o in col.all_objects:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_materials='NONE', export_normals=False,
                              export_texcoords=False, export_yup=True)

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
