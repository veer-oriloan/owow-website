# Technical line drawings for the V3 site.
#
# Traces a model collection with Grease Pencil Line Art (hidden lines removed)
# and exports SVG centrelines the website animates. Optional highlight layers
# are traced separately: every other object only occludes, so a layer holds
# just the visible lines of its parts (drawn in orange on the site).
import bpy, math
from mathutils import Vector, Matrix

def _cam(view_dir, target, ortho_scale, res):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    cam = bpy.data.objects.get("LA_Cam")
    if cam is None:
        cam = bpy.data.objects.new("LA_Cam", bpy.data.cameras.new("LA_Cam"))
        sc.collection.objects.link(cam)
    d = Vector(view_dir).normalized()
    # Long-lens perspective (near-orthographic look). The SVG exporter breaks
    # with true orthographic cameras, so frame the same width with a telephoto.
    lens = 135.0
    cam.data.type = 'PERSP'
    cam.data.lens = lens
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.sensor_width = 36.0
    dist = ortho_scale * lens / 36.0
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start = 0.05
    cam.data.clip_end = dist * 4
    sc.camera = cam
    return cam

def _fit(col, view_dir, res, pad=1.08):
    """Centre + ortho scale that frame the collection's evaluated bounds."""
    dg = bpy.context.evaluated_depsgraph_get()
    d = Vector(view_dir).normalized()
    up = Vector((0, 0, 1)); right = d.cross(up).normalized(); up2 = right.cross(d).normalized()
    pts = []
    for o in col.all_objects:
        if o.type not in {'MESH', 'CURVE'}: continue
        oe = o.evaluated_get(dg)
        try:
            me = oe.to_mesh()
        except RuntimeError:
            continue
        mw = oe.matrix_world
        step = max(1, len(me.vertices) // 400)
        for v in list(me.vertices)[::step]:
            pts.append(mw @ v.co)
        oe.to_mesh_clear()
    xs = [p.dot(right) for p in pts]; ys = [p.dot(up2) for p in pts]; zs = [p.dot(d) for p in pts]
    cx = (min(xs) + max(xs)) / 2; cy = (min(ys) + max(ys)) / 2; cz = (min(zs) + max(zs)) / 2
    centre = right * cx + up2 * cy + d * cz
    w = max(xs) - min(xs); h = max(ys) - min(ys)
    aspect = res[0] / res[1]
    scale = max(w, h * aspect) * pad
    return centre, scale

def fit(colname, view_dir, res=(1600, 1200), pad=1.08):
    """Framing (centre, scale) for a collection — share it between traces to align drawings."""
    bpy.context.view_layer.update()
    return _fit(bpy.data.collections[colname], view_dir, res, pad)

def trace(colname, out_svg, view_dir, res=(1600, 1200), layers=None, crease=38, pad=1.08, anchors=(), frame=None):
    """layers: {name: predicate(object_name) -> bool}. Writes out_svg and out_svg with _<name> suffix.
    frame: optional (centre, scale) from fit() so several drawings share one camera."""
    sc = bpy.context.scene
    col = bpy.data.collections[colname]
    bpy.context.view_layer.update()
    centre, scale = frame or _fit(col, view_dir, res, pad)
    _cam(view_dir, centre, scale, res)

    gpd = bpy.data.grease_pencils.new("LA_" + colname)
    ob = bpy.data.objects.new("LA_" + colname, gpd)
    sc.collection.objects.link(ob)
    gpd.layers.new("lines")
    mat = bpy.data.materials.new("LA_mat")
    bpy.data.materials.create_gpencil_data(mat)
    gpd.materials.append(mat)
    m = ob.modifiers.new("lineart", "LINEART")
    m.source_type = 'COLLECTION'
    m.source_collection = col
    m.target_layer = "lines"
    m.target_material = mat
    m.radius = 0.002
    m.use_crease = True
    m.crease_threshold = math.radians(180 - crease)
    m.use_intersection = True
    m.use_contour = True
    m.use_loose = True
    m.use_material = False
    m.use_edge_mark = False
    m.chaining_image_threshold = 0.0015
    m.use_overlap_edge_type_support = False

    from bpy_extras.object_utils import world_to_camera_view
    import json as _json
    cam = sc.camera

    def export(path):
        """Project the evaluated Line Art strokes through the camera -> JSON polylines (0..1 frame)."""
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ge = ob.evaluated_get(dg).data
        polys = []
        for layer in ge.layers:
            fr = layer.current_frame()
            if fr is None or fr.drawing is None:
                continue
            for st in fr.drawing.strokes:
                pts = []
                for pt in st.points:
                    v = world_to_camera_view(sc, cam, ob.matrix_world @ Vector(pt.position))
                    pts.append((round(v.x, 5), round(1.0 - v.y, 5)))
                if len(pts) >= 2:
                    polys.append(pts)
        anc = {}
        if path == out_svg:
            for an in anchors:
                o = bpy.data.objects.get(an)
                if o is None: continue
                c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
                v = world_to_camera_view(sc, cam, c)
                anc[an] = (round(v.x, 5), round(1.0 - v.y, 5))
        _json.dump({"aspect": res[0] / res[1], "polys": polys, "anchors": anc}, open(path.replace(".svg", ".json"), "w"))

    objs = [o for o in col.all_objects]
    for o in objs:
        o.lineart.usage = 'INHERIT'
    export(out_svg)
    out = {"main": out_svg}
    for lname, pred in (layers or {}).items():
        for o in objs:
            o.lineart.usage = 'INCLUDE' if pred(o.name) else 'OCCLUSION_ONLY'
        # force the modifier to re-evaluate
        m.show_viewport = False; bpy.context.view_layer.update(); m.show_viewport = True
        path = out_svg.replace(".svg", f"_{lname}.svg")
        export(path)
        out[lname] = path
    for o in objs:
        o.lineart.usage = 'INHERIT'
    bpy.data.objects.remove(ob, do_unlink=True)
    return out
