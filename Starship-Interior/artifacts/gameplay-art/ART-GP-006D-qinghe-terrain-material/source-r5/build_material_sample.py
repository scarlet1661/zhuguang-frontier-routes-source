# ART-GP-006D (Claude, MAIN-180): the Qinghe terrain material SAMPLE as an editable Blender file - one material M_QH_TerrainSample that
# reads the existing terrain vertex colours (Col: R rock, G field, B wet) and the textures of this pack, plus a small swatch mesh to try
# the material on (it is NOT a game piece and changes nothing of the delivered terrain).
# Material logic (the same steps as the UE recipe in data/material-recipe.json):
#   layers in order base -> rock (R) -> field (G) -> wet (B); each step is UE's HeightLerp:
#       f = saturate(-c + (1 + 2c) * saturate(H_layer + 2w - 1)),  c = contrast (0.35);  w = 0 -> f = 0,  w = 1 -> f = 1 exactly
#   so with flat heights the effective weights are wet = B, field = G(1-B), rock = R(1-G)(1-B), base = (1-R)(1-G)(1-B): base is the
#   colour wherever R, G, B leave room. Base / field / wet use a top (XY) projection, rock a box (triplanar) projection.
#   Field: parcel texture (240 m) tints each parcel from a 4-colour crop ramp and darkens a 0.5 m band at parcel edges (field-edge line).
#   Macro (400 m) multiplies the blended albedo 0.75-1.15 and nudges roughness; a second macro sample at 23 m adds +-10 % so the 4-8 m
#   tiles do not line up. Normals: tangent-space DirectX maps (green flipped for Blender's OpenGL convention) on the top layers; the
#   box-projected rock uses Bump from its height map (same source as its normal map), because a tangent map is invalid under box mapping.
# Usage: blender -b --factory-startup --python build_material_sample.py -- <staging dir>   (textures must already be in <staging>/textures)
import bpy, sys, os, json, math
import numpy as np
ST = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); TX = os.path.join(ST, "textures")
for d in ("fbx", "obj", "source", "data"): os.makedirs(os.path.join(ST, d), exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
STATS = json.load(open(os.path.join(ST, "data", "texture-stats.json"), encoding="utf-8"))
TILE = {k: v["tileM"] for k, v in STATS["layers"].items()}; HR = {k: v["heightRangeM"][1] - v["heightRangeM"][0] for k, v in STATS["layers"].items()}
P = {"contrast": .35, "macroTileM": 400.0, "antiTileM": 23.0, "parcelTileM": 240.0, "macroAlbedo": [.75, 1.15], "antiTileAlbedo": [.90, 1.10], "macroRoughness": .06,
     "edgeBandG": [.06, .14], "puddleFlatZ": [.93, .985], "puddleRoughness": [.10, .30], "puddleKeepMacroB": [.55, .70], "cropRamp": [[0.0, [1.0, 1.0, 1.0]], [.35, [1.10, 1.06, .80]], [.62, [1.32, 1.12, .78]], [.85, [.80, .70, .60]]]}
def build_material():
    m = bpy.data.materials.new("M_QH_TerrainSample"); m.use_nodes = True; nt = m.node_tree; N_, L_ = nt.nodes, nt.links; N_.clear(); x = [0]
    def node(t, **kw):
        n = N_.new(t); n.location = (x[0], 0); x[0] += 40
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def math(op, a, b=None, c=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, s in enumerate((a, b, c)):
            if s is None: continue
            (L_.new(s, n.inputs[i]) if not isinstance(s, (int, float)) else setattr(n.inputs[i], "default_value", s))
        return n.outputs[0]
    def img(name, cs, vec, proj="FLAT"):
        im = bpy.data.images.load(os.path.join(TX, name), check_existing=True); im.colorspace_settings.name = cs; im.filepath = "//../textures/" + name
        n = node("ShaderNodeTexImage", image=im, projection=proj, interpolation="Linear")
        if proj == "BOX": n.projection_blend = .25
        L_.new(vec, n.inputs["Vector"]); return n
    def sc(vec, s): n = node("ShaderNodeVectorMath", operation="SCALE"); L_.new(vec, n.inputs[0]); n.inputs["Scale"].default_value = s; return n.outputs[0]
    def sep(col): n = node("ShaderNodeSeparateColor"); L_.new(col, n.inputs[0]); return n.outputs
    def mix(dt, f, a, b, blend="MIX"):
        n = node("ShaderNodeMix", data_type=dt, blend_type=blend, clamp_result=False); L_.new(f, n.inputs["Factor"]) if not isinstance(f, (int, float)) else setattr(n.inputs["Factor"], "default_value", f)
        k = {"RGBA": (6, 7), "FLOAT": (2, 3), "VECTOR": (4, 5)}[dt]
        for s, i in ((a, k[0]), (b, k[1])): (L_.new(s, n.inputs[i]) if not isinstance(s, (int, float, tuple)) else setattr(n.inputs[i], "default_value", s))
        return n.outputs[{"RGBA": 2, "FLOAT": 0, "VECTOR": 1}[dt]]
    tc = node("ShaderNodeTexCoord"); Pm = tc.outputs["Object"]                                     # object metres (terrain chunks: pivot 0 -> site metres)
    col = node("ShaderNodeAttribute", attribute_name="Col", attribute_type="GEOMETRY"); R, G, B = sep(col.outputs["Color"])[:3]
    def top_normal(layer, vec):
        n = img("T_QH_%s_N_2k.png" % layer, "Non-Color", vec); s = sep(n.outputs["Color"]); inv = math("SUBTRACT", 1.0, s[1])
        cc = node("ShaderNodeCombineColor"); L_.new(s[0], cc.inputs[0]); L_.new(inv, cc.inputs[1]); L_.new(s[2], cc.inputs[2])
        nm = node("ShaderNodeNormalMap", space="TANGENT", uv_map="UVMap"); L_.new(cc.outputs[0], nm.inputs["Color"]); return nm.outputs["Normal"]
    LAY = {}
    for layer in ("Base", "Field", "Wet"):
        v = sc(Pm, 1.0 / TILE[layer]); LAY[layer] = {"bc": img("T_QH_%s_BC_2k.png" % layer, "sRGB", v).outputs["Color"], "r": img("T_QH_%s_R_2k.png" % layer, "Non-Color", v).outputs["Color"],
                                                 "h": img("T_QH_%s_H_2k.png" % layer, "Non-Color", v).outputs["Color"], "n": top_normal(layer, v)}
    v = sc(Pm, 1.0 / TILE["Rock"]); hr = img("T_QH_Rock_H_2k.png", "Non-Color", v, "BOX").outputs["Color"]
    bump = node("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = HR["Rock"]; L_.new(hr, bump.inputs["Height"])
    LAY["Rock"] = {"bc": img("T_QH_Rock_BC_2k.png", "sRGB", v, "BOX").outputs["Color"], "r": img("T_QH_Rock_R_2k.png", "Non-Color", v, "BOX").outputs["Color"], "h": hr, "n": bump.outputs["Normal"]}
    par = sep(img("T_QH_FieldParcel_2k.png", "Non-Color", sc(Pm, 1.0 / P["parcelTileM"])).outputs["Color"])   # field parcels: crop tint + edge band
    ramp = node("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"; els = ramp.color_ramp.elements
    while len(els) < len(P["cropRamp"]): els.new(.5)
    for e, (pos, c) in zip(els, P["cropRamp"]): e.position = pos; e.color = (*c, 1)
    L_.new(par[0], ramp.inputs["Fac"]); fbc = mix("RGBA", 1.0, LAY["Field"]["bc"], ramp.outputs["Color"], "MULTIPLY")
    ss = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); ss.inputs["From Min"].default_value, ss.inputs["From Max"].default_value = P["edgeBandG"]; L_.new(par[1], ss.inputs["Value"])
    edge = math("SUBTRACT", 1.0, ss.outputs["Result"]); LAY["Field"]["bc"] = mix("RGBA", math("MULTIPLY", edge, .85), fbc, (.165, .108, .062, 1))   # dry edge soil
    LAY["Field"]["r"] = mix("FLOAT", edge, LAY["Field"]["r"], .92)
    # wet layer: standing water only on near-level ground - on slopes the puddle pixels (roughness < 0.3) become mud (first previews showed
    # black puddle discs on the steep river bank). pud = 1 - smoothstep(0.10, 0.30, R_wet); flat = smoothstep(0.93, 0.985, N_world.z)
    geo = node("ShaderNodeNewGeometry"); nzs = node("ShaderNodeSeparateXYZ"); L_.new(geo.outputs["Normal"], nzs.inputs[0])
    fl = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); fl.inputs["From Min"].default_value, fl.inputs["From Max"].default_value = P["puddleFlatZ"]; L_.new(nzs.outputs["Z"], fl.inputs["Value"])
    pd = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); pd.inputs["From Min"].default_value, pd.inputs["From Max"].default_value = P["puddleRoughness"]
    pd.inputs["To Min"].default_value, pd.inputs["To Max"].default_value = 1.0, 0.0; L_.new(LAY["Wet"]["r"], pd.inputs["Value"])
    mac = sep(img("T_QH_Macro_1k.png", "Non-Color", sc(Pm, 1.0 / P["macroTileM"])).outputs["Color"])   # (second previews: puddles everywhere read as a
    kp = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); kp.inputs["From Min"].default_value, kp.inputs["From Max"].default_value = P["puddleKeepMacroB"]   # polka-dot
    L_.new(mac[2], kp.inputs["Value"])                                                            # repeat - water now stays only in ~30 % of the wet ground)
    fill = math("MULTIPLY", pd.outputs["Result"], math("MAXIMUM", math("SUBTRACT", 1.0, fl.outputs["Result"]), math("SUBTRACT", 1.0, kp.outputs["Result"])))
    LAY["Wet"]["bc"] = mix("RGBA", fill, LAY["Wet"]["bc"], (.045, .036, .024, 1)); LAY["Wet"]["r"] = mix("FLOAT", fill, LAY["Wet"]["r"], .75)   # damp soil, not shiny
    def heightlerp(w, h):                                                                         # UE HeightLerp, contrast c
        s = math("MULTIPLY_ADD", w, 2.0, h); s = math("SUBTRACT", s, 1.0, clamp=True); return math("MULTIPLY_ADD", s, 1 + 2 * P["contrast"], -P["contrast"], clamp=True)
    bc, ro, nn = LAY["Base"]["bc"], LAY["Base"]["r"], LAY["Base"]["n"]
    for layer, w in (("Rock", R), ("Field", G), ("Wet", B)):
        f = heightlerp(w, LAY[layer]["h"]); bc = mix("RGBA", f, bc, LAY[layer]["bc"]); ro = mix("FLOAT", f, ro, LAY[layer]["r"]); nn = mix("VECTOR", f, nn, LAY[layer]["n"])
    ant = sep(img("T_QH_Macro_1k.png", "Non-Color", sc(Pm, 1.0 / P["antiTileM"])).outputs["Color"])
    a0, a1 = P["macroAlbedo"]; g = math("MULTIPLY_ADD", mac[0], a1 - a0, a0); g = math("MULTIPLY", g, math("MULTIPLY_ADD", mac[1], .16, .92)); g = math("MULTIPLY", g, math("MULTIPLY_ADD", ant[2], P["antiTileAlbedo"][1] - P["antiTileAlbedo"][0], P["antiTileAlbedo"][0]))
    gc = node("ShaderNodeCombineColor"); [L_.new(g, gc.inputs[i]) for i in range(3)]; bc = mix("RGBA", 1.0, bc, gc.outputs[0], "MULTIPLY")
    ro = math("ADD", ro, math("MULTIPLY_ADD", mac[2], P["macroRoughness"], -P["macroRoughness"] / 2), clamp=True)
    nz = node("ShaderNodeVectorMath", operation="NORMALIZE"); L_.new(nn, nz.inputs[0])
    bs = node("ShaderNodeBsdfPrincipled"); L_.new(bc, bs.inputs["Base Color"]); L_.new(ro, bs.inputs["Roughness"]); L_.new(nz.outputs[0], bs.inputs["Normal"])
    out = node("ShaderNodeOutputMaterial"); L_.new(bs.outputs[0], out.inputs["Surface"]); m["recipe"] = json.dumps(P); return m
MAT = build_material()
# ------------------------------------------------------------------ swatch: 64 x 24 m, 0.5 m grid; base | rock (with a 45 deg berm) | field | wet, weights halved for y > 16
def ramp(x, a, b): return float(np.clip((x - a) / (b - a), 0, 1))
xs, ys = np.arange(0, 64.001, .5), np.arange(0, 24.001, .5); V, Cv, F = [], [], []
for x in xs:
    for y in ys:
        z = 6 * ramp(x, 20, 26) - 6 * ramp(x, 28, 34); V.append((x - 32, y - 12, z))
        r = ramp(x, 12, 18) - ramp(x, 34, 40); g_ = ramp(x, 34, 40) - ramp(x, 52, 58); b_ = ramp(x, 52, 58); k = .5 if y > 16 else 1.0
        Cv.append((r * k, g_ * k, b_ * k, 1.0))
ny = len(ys)
for i in range(len(xs) - 1):
    for j in range(ny - 1): a = i * ny + j; F.append((a, a + ny, a + ny + 1, a + 1))
me = bpy.data.meshes.new("SM_QH_MaterialSwatch"); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(MAT)
Vw = np.asarray(V); loops = np.array([i for f in F for i in f]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", ((Vw[loops][:, :2] + (32, 12)) / 10.0).astype(np.float32).ravel())
me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.asarray(Cv, np.float32).ravel()); me.validate()
ob = bpy.data.objects.new("SM_QH_MaterialSwatch", me); bpy.context.scene.collection.objects.link(ob); ob["note"] = "material test swatch only - not a game piece; UV0 = (local XY + (32, 12)) / 10 like the terrain"
ex = me.copy(); co = np.empty(len(ex.vertices) * 3, np.float32); ex.vertices.foreach_get("co", co); co = co.reshape(-1, 3); ex.vertices.foreach_set("co", np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).ravel()); ex.update()
tmp = bpy.data.objects.new("SM_QH_MaterialSwatch_x", ex); bpy.context.scene.collection.objects.link(tmp); ob.name = "SM_QH_MaterialSwatch__src"; tmp.name = "SM_QH_MaterialSwatch"
for o in bpy.context.scene.objects: o.select_set(False)
tmp.select_set(True); bpy.context.view_layer.objects.active = tmp
bpy.ops.export_scene.fbx(filepath=os.path.join(ST, "fbx", "SM_QH_MaterialSwatch.fbx"), use_selection=True, object_types={"MESH"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, mesh_smooth_type="FACE", use_tspace=False, colors_type="LINEAR", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
bpy.data.objects.remove(tmp, do_unlink=True); ob.name = "SM_QH_MaterialSwatch"
with open(os.path.join(ST, "obj", "SM_QH_MaterialSwatch.obj"), "w", encoding="utf-8") as f:
    f.write("# SM_QH_MaterialSwatch - material test swatch, local metres (centre 0,0), triangulated, no further matrix\n"); f.write("".join("v %.6f %.6f %.6f\n" % tuple(p) for p in V))
    f.write("".join("f %d %d %d\nf %d %d %d\n" % (a + 1, b + 1, c + 1, a + 1, c + 1, d + 1) for a, b, c, d in F))
json.dump({"material": "M_QH_TerrainSample", "parameters": P, "tilesM": TILE, "heightRangeM": HR, "swatch": {"sizeM": [64, 24], "gridM": .5, "vertices": len(V), "quads": len(F), "triangles": 2 * len(F),
           "bands": "x 0-12 base | 12-18 base->rock | 18-34 rock (berm 45 deg, 6 m high, 20-34) | 34-40 rock->field | 40-52 field | 52-58 field->wet | 58-64 wet; y > 16: all weights x 0.5 (base shows through)"}},
          open(os.path.join(ST, "data", "sample-build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ST, "source", "ART-GP-006D_terrain_material.blend"), relative_remap=True, compress=True)
print("SAMPLE_BUILD_OK", len(V), len(F))
