# ART-K01-01 (Claude, MAIN406): Blender (Cycles) material builders for the CPU comparison scene.
# industrial() rebuilds the in-game M_Industrial maths of Content/Python/import_ship.py (industrial_code: broad value noise, tex_011 detail on UV1,
# Family branches, roughness clamps); manifest tints are fed raw as linear exactly like import_ship.py col() (the sRGB-as-linear quirk the game has).
# Blender's 2D Perlin noise stands in for the shader's value noise (same scale, same role); Families 2 / 3 (fabric, tread: interior only, hidden
# from the exterior cameras) use their constant roughness. candidate() is the proposed private material: BaseColor (sRGB), Normal (DirectX, Y down,
# flipped to Blender's +Y here), ORM (linear: R occlusion, G roughness, B metallic) on UV0. Cycles traces real occlusion, so the ORM red channel is
# NOT multiplied in (UE applies material AO to indirect light only); this keeps the CPU frames from overstating the candidate.
import bpy


def _graph(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; return mat, nt.nodes, nt.links, nt.nodes["Principled BSDF"]


def industrial(name, p, detail):
    mat, N, Lk, bs = _graph(name)
    def put(src, dst):
        if isinstance(src, (int, float)): dst.default_value = src
        else: Lk.new(src, dst)
    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op; put(a, n.inputs[0])
        if b is not None: put(b, n.inputs[1])
        return n.outputs[0]
    clamp = lambda x, lo, hi: m("MINIMUM", m("MAXIMUM", x, lo), hi)
    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = "UV1"; sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(uvn.outputs["UV"], sep.inputs[0])
    comb = N.new("ShaderNodeCombineXYZ"); Lk.new(sep.outputs["X"], comb.inputs["X"]); Lk.new(m("SUBTRACT", 1.0, sep.outputs["Y"]), comb.inputs["Y"]); uv = comb.outputs[0]
    def sc(v, s):
        n = N.new("ShaderNodeVectorMath"); n.operation = 'MULTIPLY'; Lk.new(v, n.inputs[0]); n.inputs[1].default_value = s; return n.outputs[0]
    def noise(v):
        n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = '2D'; n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 0.0
        n.inputs["Roughness"].default_value = 0.0; Lk.new(v, n.inputs["Vector"]); return n.outputs["Fac"]
    def tex(v):
        n = N.new("ShaderNodeTexImage"); n.image = detail; n.interpolation = 'Linear'; Lk.new(v, n.inputs["Vector"])
        s = N.new("ShaderNodeSeparateColor"); Lk.new(n.outputs["Color"], s.inputs[0]); return s.outputs[0]
    broad = noise(sc(uv, (3.2, 3.2, 0))); micro = tex(sc(uv, (2.1, 2.1, 0)))
    rough = clamp(m("ADD", p["Roughness"], m("MULTIPLY", m("SUBTRACT", micro, 0.5), p["Variation"])), 0.18, 0.98)
    fac = m("ADD", 1 - p["Broad"] * 0.5, m("MULTIPLY", broad, p["Broad"])); F = p["Family"]
    if F < 0.5:
        if p["Stain"] > 0:
            mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'; mr.clamp = True; Lk.new(noise(sc(uv, (9, 9, 0))), mr.inputs["Value"])
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.56, 0.83; fac = m("MULTIPLY", fac, m("SUBTRACT", 1.0, m("MULTIPLY", mr.outputs[0], p["Stain"])))
        rough = clamp(m("ADD", rough, m("MULTIPLY", m("SUBTRACT", 0.5, broad), 0.06)), 0.33, 0.82)
    elif F < 1.5:
        grain = tex(sc(uv, (0.45, 15, 0))); fac = m("MULTIPLY", fac, m("ADD", 0.94, m("MULTIPLY", grain, 0.12)))
        rough = clamp(m("ADD", m("ADD", p["Roughness"], m("MULTIPLY", m("SUBTRACT", grain, 0.5), 0.23)), m("MULTIPLY", m("SUBTRACT", micro, 0.5), 0.1)), 0.35, 0.65)
    elif F < 2.5: rough = 0.93
    elif F < 3.5: rough = 0.84
    else: rough = 0.88
    vm = N.new("ShaderNodeVectorMath"); vm.operation = 'SCALE'; vm.inputs[0].default_value = tuple(p["Tint"]); Lk.new(fac, vm.inputs["Scale"])
    Lk.new(vm.outputs[0], bs.inputs["Base Color"]); put(rough, bs.inputs["Roughness"]); bs.inputs["Metallic"].default_value = p["Metallic"]
    if any(p.get("Emission", (0, 0, 0))):
        bs.inputs["Emission Color"].default_value = tuple(p["Emission"]) + (1,); bs.inputs["Emission Strength"].default_value = 1.0
    return mat


def pbr(name, mm, glass=False):
    mat, N, Lk, bs = _graph(name)
    bs.inputs["Base Color"].default_value = tuple(mm["color"][k] for k in "rgb") + (1,); bs.inputs["Metallic"].default_value = mm["metallic"]; bs.inputs["Roughness"].default_value = mm["roughness"]
    e = mm.get("emission", {})
    if any(e.get(k, 0) for k in "rgb"):
        bs.inputs["Emission Color"].default_value = tuple(e.get(k, 0) for k in "rgb") + (1,); bs.inputs["Emission Strength"].default_value = 1.0
    if glass:
        bs.inputs["Alpha"].default_value = mm["color"].get("a", 0.28)
    return mat


def from_manifest(mid, mm, detail):
    if "Glass" in mm["shader"]: return pbr("SRC_" + mid, mm, glass=True)
    if "Industrial" in mm["shader"]:
        return industrial("SRC_" + mid, {"Tint": [mm["color"][k] for k in "rgb"], "Metallic": mm["metallic"], "Roughness": mm["roughness"], "Family": mm.get("family", 0),
                                         "Broad": mm.get("broad", 0), "Stain": mm.get("stain", 0), "Variation": mm.get("roughVariation", 0),
                                         "Emission": [mm.get("emission", {}).get(k, 0) for k in "rgb"]}, detail)
    return pbr("SRC_" + mid, mm)


def candidate(name, images, metal_scale=1.0, rough_scale=1.0):
    """private textured material: images = {'bc': sRGB image, 'n': DirectX normal (linear), 'orm': linear} on UV0"""
    mat, N, Lk, bs = _graph(name)
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UV0"
    def img(key, cs):
        n = N.new("ShaderNodeTexImage"); n.image = images[key]; n.image.colorspace_settings.name = cs; n.interpolation = 'Linear'; Lk.new(uv.outputs["UV"], n.inputs["Vector"]); return n
    bc = img("bc", "sRGB"); Lk.new(bc.outputs["Color"], bs.inputs["Base Color"])
    orm = img("orm", "Non-Color"); so = N.new("ShaderNodeSeparateColor"); Lk.new(orm.outputs["Color"], so.inputs[0])
    def scale(src, s):
        if s == 1.0: return src
        k = N.new("ShaderNodeMath"); k.operation = 'MULTIPLY'; Lk.new(src, k.inputs[0]); k.inputs[1].default_value = s; return k.outputs[0]
    Lk.new(scale(so.outputs[1], rough_scale), bs.inputs["Roughness"]); Lk.new(scale(so.outputs[2], metal_scale), bs.inputs["Metallic"])
    if "n" in images:                                                                       # optional: the c1 set has no normal map
        nm = img("n", "Non-Color"); sn = N.new("ShaderNodeSeparateColor"); Lk.new(nm.outputs["Color"], sn.inputs[0])
        inv = N.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; Lk.new(sn.outputs[1], inv.inputs[1])   # DirectX -> OpenGL green
        cn = N.new("ShaderNodeCombineColor"); Lk.new(sn.outputs[0], cn.inputs[0]); Lk.new(inv.outputs[0], cn.inputs[1]); Lk.new(sn.outputs[2], cn.inputs[2])
        nmap = N.new("ShaderNodeNormalMap"); nmap.space = 'TANGENT'; nmap.uv_map = "UV0"; Lk.new(cn.outputs[0], nmap.inputs["Color"]); Lk.new(nmap.outputs["Normal"], bs.inputs["Normal"])
    return mat


def emit(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.remove(N["Principled BSDF"]); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = tuple(rgb) + (1,)
    m.node_tree.links.new(e.outputs[0], N["Material Output"].inputs["Surface"]); return m


def holdout(name="HOLDOUT"):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.remove(N["Principled BSDF"]); h = N.new("ShaderNodeHoldout")
    m.node_tree.links.new(h.outputs[0], N["Material Output"].inputs["Surface"]); return m
