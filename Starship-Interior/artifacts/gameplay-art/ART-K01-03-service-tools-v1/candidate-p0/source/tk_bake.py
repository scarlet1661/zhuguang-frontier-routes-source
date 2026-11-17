# ART-K01-03 service tools candidate-p0 (Claude, MAIN595): the one 1024 texture pair and the textured editable .blend.
# Derived from ART-K01-02 sp_bake.py (zone raster, Cycles AO bake, numpy dilation, PNG writing). Rules:
#   BaseColor / roughness / metallic   rasterised from the LOD0 UV triangles of the FIRST tool and their face attribute "zone" (tk_config.ZONES);
#                                       the other three tools share the same islands. Flat values per zone: no noise, scratches, dirt or text.
#   AO (ORM red)                        Cycles AO bake of the first tool's three LOD0 parts with NOTHING else in the scene (contract: the tool's own
#                                       occlusion only, no board, clip or pump shadow), 15 cm distance; stored = AO_FLOOR + (1 - AO_FLOOR) * baked
#   no normal map                       the faces, bevels and the handle channel are real geometry
# Both maps are dilated 8 px into empty texels. Files: T_K0103_Tools_BC.png (sRGB), T_K0103_Tools_ORM.png (linear; R AO, G roughness, B metallic).
# Usage: run_bl.ps1 -Blend <build K0103_ServiceTools.blend> -Script tk_bake.py -ScriptArgs "<out dir>"
import bpy, sys, os, json, time
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; TEX = os.path.join(OUT, "textures"); os.makedirs(TEX, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import tk_config as C
SC = bpy.context.scene; T0 = time.time(); R = C.ATLAS; REP = {"atlas": C.TEXNAME, "resolution": R}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
FIRST = [x.replace("part_", "") for x in C.TOOLS[0]]; ALL0 = list(bpy.data.collections["MAIN_LOD0"].objects)
BLD = json.load(open(os.path.join(OUT, "data", "build-report.json"), encoding="utf-8"))["parts"]; names = [BLD[p]["lods"]["LOD0"]["name"] for p in C.TOOLS[0]]; L0 = [bpy.data.objects[n] for n in names]; MAT = L0[0].data.materials[0]
ZCOL = {v[0]: (v[1], v[2], v[3]) for v in C.ZONES.values()}; REP["zones"] = {k: {"id": v[0], "srgb": v[1], "roughness": v[2], "metallic": v[3]} for k, v in C.ZONES.items()}; REP["bakedFrom"] = names
def tri_data(o):
    me = o.data; nt = len(me.polygons); ls = np.zeros(nt, int); me.polygons.foreach_get("loop_start", ls); LI = ls[:, None] + np.arange(3)[None]
    uv = np.zeros(len(me.loops) * 2); me.uv_layers["UVMap"].data.foreach_get("uv", uv); z = np.zeros(nt, int); me.attributes["zone"].data.foreach_get("value", z)
    return uv.reshape(-1, 2)[LI], z
base = np.zeros((R, R, 3)); rough = np.zeros((R, R)); metal = np.zeros((R, R)); filled = np.zeros((R, R), bool); owner = np.full((R, R), -1, np.int32); conflicts = 0
for oi, o in enumerate(L0):
    UV, Z = tri_data(o)
    for t in range(len(Z)):
        q = UV[t] * R; lo = np.clip(np.floor(q.min(0)).astype(int), 0, R - 1); hi = np.clip(np.ceil(q.max(0)).astype(int), 0, R)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
        if not len(P): continue
        a, b, c = q; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        w0 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / den; w1 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / den; w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not ins.any(): continue
        X, Y = xs.ravel()[ins], ys.ravel()[ins]; col, rg, mt = ZCOL[int(Z[t])]; prev = owner[Y, X]; conflicts += int(((prev >= 0) & (prev != oi)).sum())
        base[Y, X] = col; rough[Y, X] = rg; metal[Y, X] = mt; filled[Y, X] = True; owner[Y, X] = oi
REP["rasterOverlapPixelsBetweenParts"] = conflicts; REP["coveredFraction"] = round(float(filled.mean()), 4)
if conflicts: raise RuntimeError("UV islands of different parts overlap: %d px" % conflicts)
for o in ALL0:                                               # the other tools must use exactly the same islands
    if o in L0: continue
    twin = next(x for x in L0 if x.name.rsplit("_", 2)[1] == o.name.rsplit("_", 2)[1]); a = np.zeros(len(o.data.loops) * 2); b = np.zeros(len(twin.data.loops) * 2)
    o.data.uv_layers["UVMap"].data.foreach_get("uv", a); twin.data.uv_layers["UVMap"].data.foreach_get("uv", b)
    sa = np.unique(np.round(a.reshape(-1, 2), 5), axis=0); sb = np.unique(np.round(b.reshape(-1, 2), 5), axis=0); assert sa.shape == sb.shape and np.abs(sa - sb).max() < 2e-5, o.name   # same UV corner set (loop order may differ)
def dilate(arrs, mask, steps):
    m = mask.copy()
    for _ in range(steps):
        acc = [np.zeros_like(a) for a in arrs]; cnt = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            sm = np.roll(np.roll(m, dy, 0), dx, 1); cnt += sm
            for k, a in enumerate(arrs): acc[k] += np.roll(np.roll(np.where(m[..., None] if a.ndim == 3 else m, a, 0), dy, 0), dx, 1)
        grow = (~m) & (cnt > 0)
        for k, a in enumerate(arrs): a[grow] = (acc[k][grow] / (cnt[grow][..., None] if a.ndim == 3 else cnt[grow]))
        m |= grow
    return m
mB = dilate([base, rough, metal], filled, 8); base[~mB] = 0.5; rough[~mB] = 0.5; metal[~mB] = 0.0
for o in L0: o.data.uv_layers["UVMap"].active = True; o.data.uv_layers["UVMap"].active_render = True
nt = MAT.node_tree; img_node = nt.nodes.new("ShaderNodeTexImage"); img_node.name = "BAKE_TARGET"; nt.nodes.active = img_node
ao = bpy.data.images.new("BAKE_AO", R, R, alpha=False, float_buffer=True); ao.colorspace_settings.name = 'Non-Color'; ao.pixels.foreach_set(np.full(R * R * 4, -1.0, np.float32)); img_node.image = ao
state = [(x, x.hide_render) for x in SC.objects]
for x in SC.objects: x.hide_render = x not in L0             # own-tool occlusion only
for c in bpy.data.collections: c.hide_render = False
SC.cycles.samples = 128; SC.world = SC.world or bpy.data.worlds.new("World"); SC.world.light_settings.distance = 0.15; SC.render.bake.margin = 0; SC.render.bake.use_clear = False
for x in bpy.context.view_layer.objects: x.select_set(False)
for x in L0: x.select_set(True)
bpy.context.view_layer.objects.active = L0[0]; t = time.time(); bpy.ops.object.bake(type='AO', margin=0, use_clear=False); REP["aoBakeSeconds"] = round(time.time() - t, 1)
for x, v in state: x.hide_render = v
for l in (1, 2): bpy.data.collections["MAIN_LOD%d" % l].hide_render = True
AO = np.array(ao.pixels[:]).reshape(R, R, 4)[..., 0].copy(); okA = AO >= 0
REP["bakeCoverage"] = {"aoTexels": int(okA.sum()), "rasterTexels": int(filled.sum()), "rasterTexelsNotBakedAO": int((filled & ~okA).sum())}
AO = np.where(okA, AO, 1.0); mA = dilate([AO], okA, 8); AO[~mA] = 1.0; AO = np.clip(AO, 0, 1); REP["aoRawMeanCovered"] = round(float(AO[filled].mean()), 4)
AO = C.AO_FLOOR + (1.0 - C.AO_FLOOR) * AO; REP["aoRemap"] = "stored = %.2f + %.2f * baked" % (C.AO_FLOOR, 1.0 - C.AO_FLOOR)
def write(name, rgb, space):
    im = bpy.data.images.new(name, R, R, alpha=False, float_buffer=False); im.colorspace_settings.name = space
    px = np.ones((R, R, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1); im.pixels.foreach_set(px.ravel()); path = os.path.join(TEX, name + ".png")
    im.filepath_raw = path; im.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; im.save(); return im
IMG = {"BC": write(C.TEXNAME + "_BC", base, 'sRGB'), "ORM": write(C.TEXNAME + "_ORM", np.stack([AO, np.clip(rough, 0, 1), metal], -1), 'Non-Color')}
REP["stats"] = {"aoMeanCovered": round(float(AO[filled].mean()), 4), "aoMinCovered": round(float(AO[filled].min()), 4), "roughnessRangeCovered": [round(float(rough[filled].min()), 3), round(float(rough[filled].max()), 3)]}
nt.nodes.remove(img_node)
for n in list(nt.nodes):
    if n.type not in ('OUTPUT_MATERIAL', 'BSDF_PRINCIPLED'): nt.nodes.remove(n)
bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"
def tex(key):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = IMG[key]; n.interpolation = 'Linear'; nt.links.new(uvn.outputs["UV"], n.inputs["Vector"]); return n
tb, to = tex("BC"), tex("ORM"); nt.links.new(tb.outputs["Color"], bs.inputs["Base Color"])
so = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(to.outputs["Color"], so.inputs["Color"]); nt.links.new(so.outputs[1], bs.inputs["Roughness"]); nt.links.new(so.outputs[2], bs.inputs["Metallic"])
bpy.data.images.remove(bpy.data.images["BAKE_AO"])
for k, im in IMG.items(): im.filepath = "//../textures/%s.png" % im.name
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K0103_ServiceTools.blend"), compress=True, relative_remap=False)
REP["seconds"] = round(time.time() - T0, 1); json.dump(REP, open(os.path.join(OUT, "data", "bake-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TK_BAKE_OK", REP["stats"], REP["bakeCoverage"], REP["seconds"], flush=True)
