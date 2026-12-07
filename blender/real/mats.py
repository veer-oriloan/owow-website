"""Procedural materials for the V4 renders: painted castings with crevice grime and edge wear,
machined metals, plastics, rubber and emissives. All colours given as sRGB hex."""
import bpy


def lin(hexs, a=1.0):
    h = hexs.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)


def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    return m, nt, p


def _set(p, k, v):
    if k in p.inputs:
        p.inputs[k].default_value = v


def paint(name, base, rough=0.38, coat=0.25, wear=0.6, grime=0.55, metal_under="#8d8c88", scale=1.0, sheen=0.0):
    """Industrial paint: micro roughness noise, darkened crevices (AO) and chipped convex edges."""
    m, nt, p = _new(name); N = nt.nodes.new; Lk = nt.links.new
    tc = N("ShaderNodeTexCoord")
    # roughness breakup
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 38 / scale; nz.inputs["Detail"].default_value = 8
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    rr = N("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough - 0.07; rr.inputs["To Max"].default_value = rough + 0.1
    Lk(nz.outputs["Fac"], rr.inputs["Value"])
    # large, soft colour variation
    nz2 = N("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 3.0 / scale; nz2.inputs["Detail"].default_value = 3
    Lk(tc.outputs["Object"], nz2.inputs["Vector"])
    cv = N("ShaderNodeMapRange"); cv.inputs["To Min"].default_value = 0.9; cv.inputs["To Max"].default_value = 1.06
    Lk(nz2.outputs["Fac"], cv.inputs["Value"])
    col = N("ShaderNodeMix"); col.data_type = "RGBA"; col.blend_type = "MULTIPLY"; col.inputs["Factor"].default_value = 1.0
    col.inputs[6].default_value = lin(base)
    cvc = N("ShaderNodeCombineColor"); [Lk(cv.outputs[0], cvc.inputs[i]) for i in range(3)]
    Lk(cvc.outputs[0], col.inputs[7])
    out_col = col.outputs[2]; out_rough = rr.outputs[0]; out_metal = None
    if grime > 0:
        ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 6; ao.only_local = True; ao.inputs["Distance"].default_value = 0.06 * scale
        gm = N("ShaderNodeMapRange"); gm.inputs["From Min"].default_value = 0.35; gm.inputs["From Max"].default_value = 1.0
        gm.inputs["To Min"].default_value = 1.0 - grime; gm.inputs["To Max"].default_value = 1.0
        Lk(ao.outputs["AO"], gm.inputs["Value"])
        gmc = N("ShaderNodeCombineColor"); [Lk(gm.outputs[0], gmc.inputs[i]) for i in range(3)]
        g = N("ShaderNodeMix"); g.data_type = "RGBA"; g.blend_type = "MULTIPLY"; g.inputs["Factor"].default_value = 1.0
        Lk(out_col, g.inputs[6]); Lk(gmc.outputs[0], g.inputs[7]); out_col = g.outputs[2]
        gr = N("ShaderNodeMath"); gr.operation = "MULTIPLY_ADD"; gr.inputs[1].default_value = -0.35; gr.inputs[2].default_value = 0.35
        Lk(gm.outputs[0], gr.inputs[0])                       # crevices get rougher
        ra = N("ShaderNodeMath"); ra.operation = "ADD"; Lk(out_rough, ra.inputs[0]); Lk(gr.outputs[0], ra.inputs[1]); out_rough = ra.outputs[0]
    if wear > 0:
        aoi = N("ShaderNodeAmbientOcclusion"); aoi.samples = 6; aoi.inside = True; aoi.only_local = True
        aoi.inputs["Distance"].default_value = 0.006 * scale
        nz3 = N("ShaderNodeTexNoise"); nz3.inputs["Scale"].default_value = 90 / scale; nz3.inputs["Detail"].default_value = 10; nz3.inputs["Roughness"].default_value = 0.7
        Lk(tc.outputs["Object"], nz3.inputs["Vector"])
        e = N("ShaderNodeMath"); e.operation = "SUBTRACT"; e.inputs[0].default_value = 1.0; Lk(aoi.outputs["AO"], e.inputs[1])
        e2 = N("ShaderNodeMath"); e2.operation = "MULTIPLY"; Lk(e.outputs[0], e2.inputs[0]); Lk(nz3.outputs["Fac"], e2.inputs[1])
        ramp = N("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = 0.30 - 0.12 * wear; ramp.inputs["From Max"].default_value = 0.36 - 0.12 * wear
        Lk(e2.outputs[0], ramp.inputs["Value"])
        w = N("ShaderNodeMix"); w.data_type = "RGBA"; Lk(ramp.outputs[0], w.inputs["Factor"]); Lk(out_col, w.inputs[6]); w.inputs[7].default_value = lin(metal_under)
        out_col = w.outputs[2]
        wr = N("ShaderNodeMix"); wr.data_type = "FLOAT"; Lk(ramp.outputs[0], wr.inputs["Factor"]); Lk(out_rough, wr.inputs[2]); wr.inputs[3].default_value = 0.3
        out_rough = wr.outputs[0]; out_metal = ramp.outputs[0]
    Lk(out_col, p.inputs["Base Color"]); Lk(out_rough, p.inputs["Roughness"])
    if out_metal is not None:
        Lk(out_metal, p.inputs["Metallic"])
    _set(p, "Coat Weight", coat); _set(p, "Coat Roughness", 0.12)
    if sheen: _set(p, "Sheen Weight", sheen)
    return m


def metal(name, base, rough=0.3, aniso=0.0, scale=1.0, scratches=0.3):
    m, nt, p = _new(name); N = nt.nodes.new; Lk = nt.links.new
    tc = N("ShaderNodeTexCoord")
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60 / scale; nz.inputs["Detail"].default_value = 10
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    rr = N("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = max(0.03, rough - 0.08); rr.inputs["To Max"].default_value = rough + 0.08 + scratches * 0.1
    Lk(nz.outputs["Fac"], rr.inputs["Value"]); Lk(rr.outputs[0], p.inputs["Roughness"])
    _set(p, "Base Color", lin(base)); _set(p, "Metallic", 1.0)
    if aniso: _set(p, "Anisotropic", aniso)
    return m


def plastic(name, base, rough=0.45, spec=0.5, coat=0.0, bump=0.15, scale=1.0):
    m, nt, p = _new(name); N = nt.nodes.new; Lk = nt.links.new
    _set(p, "Base Color", lin(base)); _set(p, "Roughness", rough); _set(p, "Specular IOR Level", spec); _set(p, "Coat Weight", coat)
    if bump:
        tc = N("ShaderNodeTexCoord")
        nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 400 / scale; nz.inputs["Detail"].default_value = 4
        Lk(tc.outputs["Object"], nz.inputs["Vector"])
        b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = 0.0004
        Lk(nz.outputs["Fac"], b.inputs["Height"]); Lk(b.outputs["Normal"], p.inputs["Normal"])
    return m


def corrugated(name, base="#141414", rough=0.55, pitch=0.008):
    """Cable conduit with fine rings along the curve (uses the curve's generated length coordinate)."""
    m, nt, p = _new(name); N = nt.nodes.new; Lk = nt.links.new
    _set(p, "Base Color", lin(base)); _set(p, "Roughness", rough); _set(p, "Coat Weight", 0.15)
    tc = N("ShaderNodeTexCoord")
    w = N("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "X"; w.inputs["Scale"].default_value = 1.0 / pitch / 6.28
    Lk(tc.outputs["UV"], w.inputs["Vector"])
    b = N("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.6; b.inputs["Distance"].default_value = 0.0015
    Lk(w.outputs["Fac"], b.inputs["Height"]); Lk(b.outputs["Normal"], p.inputs["Normal"])
    return m


def emissive(name, hexs, strength=20.0, base=None):
    m, nt, p = _new(name)
    _set(p, "Base Color", lin(base or hexs)); _set(p, "Emission Color", lin(hexs)); _set(p, "Emission Strength", strength)
    _set(p, "Roughness", 0.3)
    return m


def glass(name, tint="#0a0a0a"):
    m, nt, p = _new(name)
    _set(p, "Base Color", lin(tint)); _set(p, "Roughness", 0.02); _set(p, "Coat Weight", 1.0); _set(p, "Specular IOR Level", 1.0)
    return m


def robot_set():
    """The material dict robot6.Arm expects."""
    return {
        "orange": paint("RobotOrange", "#ff5a14", rough=0.36, coat=0.25, wear=0.55, grime=0.5),
        "orange_d": paint("RobotOrangeCover", "#f04c0c", rough=0.42, coat=0.2, wear=0.3, grime=0.6),
        "graphite": paint("RobotGraphite", "#2b2c2e", rough=0.5, coat=0.05, wear=0.35, grime=0.4, metal_under="#7b7a76"),
        "black": metal("BlackOxide", "#1a1a1b", rough=0.42),
        "steel": metal("Steel", "#9c9b97", rough=0.28),
        "alu": metal("Alu", "#c9cbcd", rough=0.24, aniso=0.5),
        "alu_d": paint("AnodGrey", "#55585c", rough=0.38, coat=0.0, wear=0.25, grime=0.3, metal_under="#c9cbcd"),
        "white": plastic("LabelWhite", "#e9e6df", rough=0.5, bump=0),
        "yellow": plastic("LabelYellow", "#f4c20d", rough=0.45, bump=0),
        "led": emissive("RobotLED", "#ff5a1f", 28.0),
        "glass": glass("CamGlass"),
        "rubber": plastic("Rubber", "#121212", rough=0.75, bump=0.3),
        "cable": corrugated("Conduit"),
    }
