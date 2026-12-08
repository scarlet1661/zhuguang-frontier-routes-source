# ART-GP-006D r5 (Claude, MAIN-181): the r5 field VARIANTS of the Qinghe terrain sample material as an editable Blender file - the r1
# material logic is rebuilt node for node (base -> rock R -> field G -> wet B with UE HeightLerp c = 0.35, site-anchored object
# coordinates, macro / anti-tile, wet-layer puddle rules, same textures), only the FIELD branch differs:
#   M_QH_TerrainSample_r5A  r1 parcels and rows + distance fade of the crop-row detail (60-200 m) + parcel edge band widening past 150 m
#   M_QH_TerrainSample_r5B  A + contour parcels from T_QH_ParcelBands_LUT / T_QH_ParcelRandom_LUT, rows along the contour (~71 %) or
#                           radial (~29 %), +-4 deg jitter, per-parcel phase; the DirectX field normal is rotated with the row frame
#   M_QH_R5_Debug           emission (crop random, edge distance / 4 m, frac(row frame angle / 2 pi)) of candidate B for the parity check
# Every formula is the one of field_r5_reference.py (numpy). Camera distance = Camera Data 'View Distance'. The footprint term of the UE
# recipe has no Cycles equivalent (no screen derivatives) and is NOT in these materials.
# Usage: blender -b --factory-startup --python build_material_r5.py -- <r1 staging> <r5 lookup dir> <out .blend> <out json>
import bpy, sys, os, json, math
import math as M                                                                                 # (the builder shadows "math" with its node helper)
import numpy as np
R1, LUTD, OUTB, OUTJ = [os.path.abspath(p) for p in sys.argv[sys.argv.index("--") + 1:][:4]]; TX = os.path.join(R1, "textures")
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
STATS = json.load(open(os.path.join(R1, "data", "texture-stats.json"), encoding="utf-8"))
TILE = {k: v["tileM"] for k, v in STATS["layers"].items()}; HR = {k: v["heightRangeM"][1] - v["heightRangeM"][0] for k, v in STATS["layers"].items()}
P = {"contrast": .35, "macroTileM": 400.0, "antiTileM": 23.0, "parcelTileM": 240.0, "macroAlbedo": [.75, 1.15], "antiTileAlbedo": [.90, 1.10], "macroRoughness": .06,
     "edgeBandG": [.06, .14], "puddleFlatZ": [.93, .985], "puddleRoughness": [.10, .30], "puddleKeepMacroB": [.55, .70], "cropRamp": [[0.0, [1.0, 1.0, 1.0]], [.35, [1.10, 1.06, .80]], [.62, [1.32, 1.12, .78]], [.85, [.80, .70, .60]]]}
R5 = {"riseAzimuthDeg": 150.0, "radialIfOrientAbove": .72, "rowJitterDeg": 4.0, "fieldTileM": 8.0, "warpPeriodFactor": 3.1, "warpAmpFactor": .06, "fadeStartEndM": [60.0, 200.0],
      "edgeBandM": [.24, .56], "edgeRefDistanceM": 150.0, "edgeStrength": .85, "edgeSoilLinear": [.165, .108, .062], "edgeRoughness": .92, "rowPhaseMult": 7.31}
def load(name, cs, interp="Linear"):
    im = bpy.data.images.load(os.path.join(TX if name.startswith("T_QH_") and "LUT" not in name else LUTD, name), check_existing=True); im.colorspace_settings.name = cs
    if "LUT" in name: im.alpha_mode = "CHANNEL_PACKED"                                           # RGBA data: no premultiply
    return im
def means():                                                                                   # field layer means for the fade (from the r1 maps)
    def px(name, cs):
        im = load(name, cs); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(-1, 4)
    bc = px("T_QH_Field_BC_2k.png", "sRGB")[:, :3].astype(np.float64)
    lin = np.where(bc <= .04045, bc / 12.92, ((bc + .055) / 1.055) ** 2.4)                    # Image.pixels of a byte image hold the encoded values
    return {"bcLinear": lin.mean(0).tolist(), "roughness": float(px("T_QH_Field_R_2k.png", "Non-Color")[:, 0].mean()), "height": float(px("T_QH_Field_H_2k.png", "Non-Color")[:, 0].mean())}
MEAN = means()
def build(variant):
    name = {"A": "M_QH_TerrainSample_r5A", "B": "M_QH_TerrainSample_r5B", "D": "M_QH_R5_Debug"}[variant]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N_, L_ = nt.nodes, nt.links; N_.clear(); x = [0]
    def node(t, **kw):
        n = N_.new(t); n.location = (x[0], 0); x[0] += 40
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def link(s, i):
        if isinstance(s, (int, float)): i.default_value = s
        elif isinstance(s, tuple): i.default_value = s
        else: L_.new(s, i)
    def math(op, a, b=None, c=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, s in enumerate((a, b, c)):
            if s is not None: link(s, n.inputs[i])
        return n.outputs[0]
    def img(name, cs, vec, proj="FLAT", interp="Linear", ext="REPEAT"):
        im = load(name, cs); n = node("ShaderNodeTexImage", image=im, projection=proj, interpolation=interp, extension=ext)
        if proj == "BOX": n.projection_blend = .25
        L_.new(vec, n.inputs["Vector"]); return n
    def vec(a, b, c=0.0): n = node("ShaderNodeCombineXYZ"); link(a, n.inputs[0]); link(b, n.inputs[1]); link(c, n.inputs[2]); return n.outputs[0]
    def sc(v, s): n = node("ShaderNodeVectorMath", operation="SCALE"); L_.new(v, n.inputs[0]); link(s, n.inputs["Scale"]); return n.outputs[0]
    def sep(col): n = node("ShaderNodeSeparateColor"); L_.new(col, n.inputs[0]); return n.outputs
    def mix(dt, f, a, b, blend="MIX"):
        n = node("ShaderNodeMix", data_type=dt, blend_type=blend, clamp_result=False); link(f, n.inputs["Factor"])
        k = {"RGBA": (6, 7), "FLOAT": (2, 3), "VECTOR": (4, 5)}[dt]
        for s, i in ((a, k[0]), (b, k[1])): link(s, n.inputs[i])
        return n.outputs[{"RGBA": 2, "FLOAT": 0, "VECTOR": 1}[dt]]
    def sstep(e0, e1, v, inv=False):
        n = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); link(e0, n.inputs["From Min"]); link(e1, n.inputs["From Max"]); link(v, n.inputs["Value"])
        if inv: n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = 1.0, 0.0
        return n.outputs["Result"]
    def lerp(a, b, t): return math("ADD", a, math("MULTIPLY", math("SUBTRACT", b, a), t))
    def byte(c): return math("ROUND", math("MULTIPLY", c, 255.0))
    tc = node("ShaderNodeTexCoord"); Pm = tc.outputs["Object"]; xyz = node("ShaderNodeSeparateXYZ"); L_.new(Pm, xyz.inputs[0]); X, Y = xyz.outputs[0], xyz.outputs[1]
    col = node("ShaderNodeAttribute", attribute_name="Col", attribute_type="GEOMETRY"); R, G, B = sep(col.outputs["Color"])[:3]
    camd = node("ShaderNodeCameraData"); dcam = camd.outputs["View Distance"]
    fade = sstep(R5["fadeStartEndM"][0], R5["fadeStartEndM"][1], dcam); kE = math("MAXIMUM", 1.0, math("DIVIDE", dcam, R5["edgeRefDistanceM"]))
    def top_normal_dx(layer, v, rotPhi=None, strength=None):
        n = img("T_QH_%s_N_2k.png" % layer, "Non-Color", v); s = sep(n.outputs["Color"]); nr = math("MULTIPLY_ADD", s[0], 2.0, -1.0); ng = math("MULTIPLY_ADD", s[1], 2.0, -1.0); nb = math("MULTIPLY_ADD", s[2], 2.0, -1.0)
        if rotPhi is None: tx, ty = nr, math("SUBTRACT", 0.0, ng)                                # r1: image right = +x, image up = +y -> (r, -g)
        else:
            cP, sP = math("COSINE", rotPhi), math("SINE", rotPhi)                             # e_a = (cos, sin) image right, e_b = (sin, -cos) image down
            tx = math("ADD", math("MULTIPLY", nr, cP), math("MULTIPLY", ng, sP)); ty = math("SUBTRACT", math("MULTIPLY", nr, sP), math("MULTIPLY", ng, cP))
        cc = node("ShaderNodeCombineColor"); L_.new(math("MULTIPLY_ADD", tx, .5, .5), cc.inputs[0]); L_.new(math("MULTIPLY_ADD", ty, .5, .5), cc.inputs[1]); L_.new(math("MULTIPLY_ADD", nb, .5, .5), cc.inputs[2])
        nm = node("ShaderNodeNormalMap", space="TANGENT", uv_map="UVMap"); L_.new(cc.outputs[0], nm.inputs["Color"])
        if strength is not None: link(strength, nm.inputs["Strength"])
        return nm.outputs["Normal"]
    # ---------------------------------------------------------------- field branch
    if variant in ("B", "D"):
        ra = M.radians(R5["riseAzimuthDeg"]); ca, sa = M.cos(ra), M.sin(ra)
        xr = math("ADD", math("MULTIPLY", X, ca), math("MULTIPLY", Y, sa)); yr = math("SUBTRACT", math("MULTIPLY", Y, ca), math("MULTIPLY", X, sa)); psi = math("ARCTAN2", yr, xr)
        theta = math("ARCTAN2", Y, X); r = math("SQRT", math("ADD", math("MULTIPLY", X, X), math("MULTIPLY", Y, Y)))
        rc = math("MINIMUM", math("MAXIMUM", r, 0.0), 2047.999); k = math("FLOOR", rc)
        lut = img("T_QH_ParcelBands_LUT.png", "Non-Color", vec(math("DIVIDE", math("ADD", k, .5), 2048.0), .5), interp="Closest", ext="EXTEND"); ls = sep(lut.outputs["Color"])
        s0, w, band, L = byte(ls[0]), byte(ls[1]), byte(ls[2]), math("MULTIPLY", byte(lut.outputs["Alpha"]), 2.0)
        s = math("DIVIDE", math("ADD", s0, math("SUBTRACT", rc, k)), w); rho = math("ADD", math("SUBTRACT", k, s0), math("MULTIPLY", w, .5))
        vrow = math("SUBTRACT", 1.0, math("DIVIDE", math("ADD", band, .5), 256.0))               # PNG row = band (Blender v runs up)
        bq = img("T_QH_ParcelRandom_LUT.png", "Non-Color", vec((255 + .5) / 256, vrow), interp="Closest", ext="EXTEND"); bqs = sep(bq.outputs["Color"]); o, ph, am = bqs[0], bqs[1], bqs[2]
        a = math("MULTIPLY", psi, rho); Pw = math("MULTIPLY", L, R5["warpPeriodFactor"]); Aw = math("MULTIPLY", math("MULTIPLY", Pw, R5["warpAmpFactor"]), am)
        arg = math("MULTIPLY", math("ADD", math("DIVIDE", a, Pw), ph), 2 * M.pi)
        t = math("ADD", math("DIVIDE", math("ADD", a, math("MULTIPLY", Aw, math("SINE", arg))), L), o); seg = math("FLOOR", t); f = math("SUBTRACT", t, seg)
        dtda = math("DIVIDE", math("ADD", 1.0, math("MULTIPLY", math("DIVIDE", math("MULTIPLY", Aw, 2 * M.pi), Pw), math("COSINE", arg))), L)
        drad = math("MULTIPLY", math("MINIMUM", s, math("SUBTRACT", 1.0, s)), w)
        darc = math("MULTIPLY", math("DIVIDE", math("MINIMUM", f, math("SUBTRACT", 1.0, f)), dtda), math("DIVIDE", r, math("MAXIMUM", rho, 1e-6)))
        edge = math("MINIMUM", drad, darc); colI = math("SUBTRACT", seg, math("MULTIPLY", math("FLOOR", math("DIVIDE", seg, 255.0)), 255.0))
        pq = img("T_QH_ParcelRandom_LUT.png", "Non-Color", vec(math("DIVIDE", math("ADD", colI, .5), 256.0), vrow), interp="Closest", ext="EXTEND"); pqs = sep(pq.outputs["Color"])
        crop, orient, jit, phs = pqs[0], pqs[1], pqs[2], pq.outputs["Alpha"]
        radial = math("GREATER_THAN", orient, R5["radialIfOrientAbove"])
        alpha = math("ADD", math("MULTIPLY", math("SUBTRACT", jit, .5), 2 * M.radians(R5["rowJitterDeg"])), math("MULTIPLY", radial, M.pi / 2))
        u0 = math("ADD", a, math("MULTIPLY", math("FRACT", math("MULTIPLY", phs, R5["rowPhaseMult"])), R5["fieldTileM"])); v0 = math("ADD", math("SUBTRACT", 0.0, r), math("MULTIPLY", phs, R5["fieldTileM"]))
        cA, sA = math("COSINE", alpha), math("SINE", alpha)
        uu = math("ADD", math("MULTIPLY", cA, u0), math("MULTIPLY", sA, v0)); vv = math("SUBTRACT", math("MULTIPLY", cA, v0), math("MULTIPLY", sA, u0))
        Phi = math("ADD", math("ADD", theta, M.pi / 2), alpha); fv = vec(math("DIVIDE", uu, R5["fieldTileM"]), math("DIVIDE", vv, R5["fieldTileM"]))
        if variant == "D":
            e = node("ShaderNodeEmission"); cc = node("ShaderNodeCombineColor"); L_.new(crop, cc.inputs[0]); L_.new(math("MINIMUM", math("DIVIDE", edge, 4.0), 1.0), cc.inputs[1])
            L_.new(math("FRACT", math("DIVIDE", Phi, 2 * M.pi)), cc.inputs[2]); L_.new(cc.outputs[0], e.inputs["Color"]); e.inputs["Strength"].default_value = 1.0
            out = node("ShaderNodeOutputMaterial"); L_.new(e.outputs[0], out.inputs["Surface"]); return m
        fn = top_normal_dx("Field", fv, Phi, math("SUBTRACT", 1.0, fade))
    else:
        fv = sc(Pm, 1.0 / TILE["Field"]); par = sep(img("T_QH_FieldParcel_2k.png", "Non-Color", sc(Pm, 1.0 / P["parcelTileM"])).outputs["Color"])
        crop, edge = par[0], math("MULTIPLY", par[1], 4.0); fn = top_normal_dx("Field", fv, None, math("SUBTRACT", 1.0, fade))
    fbc = mix("RGBA", fade, img("T_QH_Field_BC_2k.png", "sRGB", fv).outputs["Color"], (*MEAN["bcLinear"], 1.0))
    ramp = node("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"; els = ramp.color_ramp.elements
    while len(els) < len(P["cropRamp"]): els.new(.5)
    for e_, (pos, c) in zip(els, P["cropRamp"]): e_.position = pos; e_.color = (*c, 1)
    L_.new(crop, ramp.inputs["Fac"]); fbc = mix("RGBA", 1.0, fbc, ramp.outputs["Color"], "MULTIPLY")
    em = sstep(math("MULTIPLY", kE, R5["edgeBandM"][0]), math("MULTIPLY", kE, R5["edgeBandM"][1]), edge, inv=True); inv_k = math("DIVIDE", 1.0, kE)
    FIELD = {"bc": mix("RGBA", math("MULTIPLY", em, math("MULTIPLY", inv_k, R5["edgeStrength"])), fbc, (*R5["edgeSoilLinear"], 1)),
             "r": mix("FLOAT", math("MULTIPLY", em, inv_k), lerp(img("T_QH_Field_R_2k.png", "Non-Color", fv).outputs["Color"], MEAN["roughness"], fade), R5["edgeRoughness"]),
             "h": lerp(img("T_QH_Field_H_2k.png", "Non-Color", fv).outputs["Color"], MEAN["height"], fade), "n": fn}
    # ---------------------------------------------------------------- the other layers exactly as r1
    LAY = {"Field": FIELD}
    for layer in ("Base", "Wet"):
        v = sc(Pm, 1.0 / TILE[layer]); LAY[layer] = {"bc": img("T_QH_%s_BC_2k.png" % layer, "sRGB", v).outputs["Color"], "r": img("T_QH_%s_R_2k.png" % layer, "Non-Color", v).outputs["Color"],
                                                 "h": img("T_QH_%s_H_2k.png" % layer, "Non-Color", v).outputs["Color"], "n": top_normal_dx(layer, v)}
    v = sc(Pm, 1.0 / TILE["Rock"]); hr = img("T_QH_Rock_H_2k.png", "Non-Color", v, "BOX").outputs["Color"]
    bump = node("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = HR["Rock"]; L_.new(hr, bump.inputs["Height"])
    LAY["Rock"] = {"bc": img("T_QH_Rock_BC_2k.png", "sRGB", v, "BOX").outputs["Color"], "r": img("T_QH_Rock_R_2k.png", "Non-Color", v, "BOX").outputs["Color"], "h": hr, "n": bump.outputs["Normal"]}
    geo = node("ShaderNodeNewGeometry"); nzs = node("ShaderNodeSeparateXYZ"); L_.new(geo.outputs["Normal"], nzs.inputs[0]); fl = sstep(*P["puddleFlatZ"], nzs.outputs["Z"])
    pd = sstep(*P["puddleRoughness"], LAY["Wet"]["r"], inv=True); mac = sep(img("T_QH_Macro_1k.png", "Non-Color", sc(Pm, 1.0 / P["macroTileM"])).outputs["Color"]); kp = sstep(*P["puddleKeepMacroB"], mac[2])
    fill = math("MULTIPLY", pd, math("MAXIMUM", math("SUBTRACT", 1.0, fl), math("SUBTRACT", 1.0, kp)))
    LAY["Wet"]["bc"] = mix("RGBA", fill, LAY["Wet"]["bc"], (.045, .036, .024, 1)); LAY["Wet"]["r"] = mix("FLOAT", fill, LAY["Wet"]["r"], .75)
    def heightlerp(w, h): s_ = math("MULTIPLY_ADD", w, 2.0, h); s_ = math("SUBTRACT", s_, 1.0, clamp=True); return math("MULTIPLY_ADD", s_, 1 + 2 * P["contrast"], -P["contrast"], clamp=True)
    bc, ro, nn = LAY["Base"]["bc"], LAY["Base"]["r"], LAY["Base"]["n"]
    for layer, w_ in (("Rock", R), ("Field", G), ("Wet", B)):
        f_ = heightlerp(w_, LAY[layer]["h"]); bc = mix("RGBA", f_, bc, LAY[layer]["bc"]); ro = mix("FLOAT", f_, ro, LAY[layer]["r"]); nn = mix("VECTOR", f_, nn, LAY[layer]["n"])
    ant = sep(img("T_QH_Macro_1k.png", "Non-Color", sc(Pm, 1.0 / P["antiTileM"])).outputs["Color"])
    a0, a1 = P["macroAlbedo"]; g = math("MULTIPLY_ADD", mac[0], a1 - a0, a0); g = math("MULTIPLY", g, math("MULTIPLY_ADD", mac[1], .16, .92)); g = math("MULTIPLY", g, math("MULTIPLY_ADD", ant[2], P["antiTileAlbedo"][1] - P["antiTileAlbedo"][0], P["antiTileAlbedo"][0]))
    gc = node("ShaderNodeCombineColor"); [L_.new(g, gc.inputs[i]) for i in range(3)]; bc = mix("RGBA", 1.0, bc, gc.outputs[0], "MULTIPLY")
    ro = math("ADD", ro, math("MULTIPLY_ADD", mac[2], P["macroRoughness"], -P["macroRoughness"] / 2), clamp=True)
    nz = node("ShaderNodeVectorMath", operation="NORMALIZE"); L_.new(nn, nz.inputs[0])
    bs = node("ShaderNodeBsdfPrincipled"); L_.new(bc, bs.inputs["Base Color"]); L_.new(ro, bs.inputs["Roughness"]); L_.new(nz.outputs[0], bs.inputs["Normal"])
    out = node("ShaderNodeOutputMaterial"); L_.new(bs.outputs[0], out.inputs["Surface"]); m["recipeR1"] = json.dumps(P); m["recipeR5"] = json.dumps(R5); m["variant"] = variant; return m
MATS = [build(v) for v in ("A", "B", "D")]
for mm in MATS: mm.use_fake_user = True
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUTB, relative_remap=True, compress=True)
json.dump({"materials": [m_.name for m_ in MATS], "nodes": {m_.name: len(m_.node_tree.nodes) for m_ in MATS}, "fieldMeans": MEAN, "r1Params": P, "r5Params": R5,
           "images": {im.name: bpy.path.abspath(im.filepath) for im in bpy.data.images if im.filepath}}, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("R5_BUILD_OK", [m_.name for m_ in MATS], MEAN)
