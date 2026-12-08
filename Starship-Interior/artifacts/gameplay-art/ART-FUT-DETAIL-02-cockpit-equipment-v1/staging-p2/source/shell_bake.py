# ART-FUT-DETAIL-02 cockpit equipment v1, display shells (Claude): one batch's half of the shared 2K atlas A (P1 = left half u 0 .. 0.5,
# P2 = right half u 0.5 .. 1) and the textured editable .blend. Derived from p1_bake.py of the delivered staging-p1 (frozen there); the
# texel rules below are unchanged. This script writes ONLY the batch half into <out>/bakehalf/ (the other half neutral); shell_atlas.py
# then takes the other half byte for byte from the frozen atlas of the earlier batch and proves it unchanged. The saved .blend already
# points at the composed maps (//../textures/). CPU only (Cycles CPU bakes, numpy), background; the build .blend is saved under a NEW name.
#   BaseColor / roughness / metallic   rasterised from the LOD0 UV triangles and their face attribute "zone" (each UV island is one zone,
#                                       so nothing blends across zones), with a +-0.025 roughness mottle from a 3D value noise (period ~9 cm)
#                                       and one wear area where a hand really touches: the middle 7 cm of each rubber grip sleeve is polished
#                                       (roughness -0.10, base +0.02). No decals, text, screws, grime or emission.
#   AO (ORM red)                        Cycles AO bake of the nine LOD0 parts with the cockpit around as occluder (console, screen face, the
#                                       other new parts; the replaced originals and LOD1/2 hidden), 15 cm distance
#   Normal (DirectX)                    Cycles tangent-space bake from a 2.5 mm edge-bevel high copy of each LOD0 part (harden normals) to LOD0;
#                                       Blender bakes OpenGL (+Y), the green channel is inverted for the DirectX convention of the contract
#   other half                          neutral defaults (base 0.5 grey, flat normal, ORM 1 / 0.5 / 0); replaced by shell_atlas.py
# Every map is dilated 16 px inside the batch half only. Files: T_K01_EquipA_BaseColor.png (sRGB), _Normal.png and _ORM.png (linear, 8 bit).
# MI_K01_EquipA in the saved .blend samples the three maps (the normal green flipped back for Blender's OpenGL convention).
# Usage: blender --background --factory-startup <build K01_CockpitEquipment_<B>.blend> --python shell_bake.py -- <out dir> <P1|P2>
import bpy, bmesh, sys, os, json, math, time
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, BATCH = argv[0], argv[1]; TEX = os.path.join(OUT, "bakehalf"); os.makedirs(TEX, exist_ok=True)
SC = bpy.context.scene; T0 = time.time(); R = 2048; HALF = R // 2; C0 = {"P1": 0, "P2": HALF}[BATCH]   # C0: first texel column of the batch half
REP = {"atlas": "A", "resolution": R, "batch": BATCH, "half": "u %.1f .. %.1f" % (C0 / R, (C0 + HALF) / R)}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
L0 = sorted([o for o in bpy.data.collections["%s_LOD0" % BATCH].objects], key=lambda o: o.name); MAT = bpy.data.materials["MI_K01_EquipA"]
ZCOL = {0: ((0.251, 0.314, 0.337), 0.66, 0.0), 1: ((0.094, 0.141, 0.157), 0.58, 0.0), 2: ((0.53, 0.55, 0.55), 0.42, 1.0), 3: ((0.045, 0.05, 0.052), 0.86, 0.0)}
REP["zones"] = {"coat_light (housing, hood; colour of the original mat_0010)": ZCOL[0], "coat_dark (bezel, clips; original mat_0000)": ZCOL[1],
                "bare_metal (handle rails, standoffs, grip bars, clip screws)": ZCOL[2], "rubber (grip sleeves)": ZCOL[3], "format": "sRGB base colour, roughness, metallic"}
# ---------------------------------------------------------------- rasterise zone maps from the LOD0 UVs
def tri_data(o):
    me = o.data; nt = len(me.polygons); ls = np.zeros(nt, int); me.polygons.foreach_get("loop_start", ls); LI = ls[:, None] + np.arange(3)[None]
    vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    uv = np.zeros(len(me.loops) * 2); me.uv_layers["UVMap"].data.foreach_get("uv", uv); z = np.zeros(nt, int); me.attributes["zone"].data.foreach_get("value", z)
    W = (co.reshape(-1, 3) + np.array(o.location)) * 100.0               # world cm (Blender axes), for the noise only
    return W[vi[LI]], uv.reshape(-1, 2)[LI], z
def vnoise(P, period):                                                    # smooth 3D value noise in 0..1, deterministic
    g = P / period; i = np.floor(g).astype(np.int64); f = g - i; f = f * f * (3 - 2 * f)
    def h(x, y, z): v = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791); v = (v ^ (v >> 13)) * 1274126177; return ((v ^ (v >> 16)) & 0xFFFF) / 65535.0
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2]); out = out + w * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
base = np.zeros((R, R, 3)); rough = np.zeros((R, R)); metal = np.zeros((R, R)); filled = np.zeros((R, R), bool); owner = np.full((R, R), -1, np.int32); conflicts = 0
for oi, o in enumerate(L0):
    TR, UV, Z = tri_data(o); grip_axis = None
    for t in range(len(Z)):
        q = UV[t] * R; lo = np.clip(np.floor(q.min(0)).astype(int), 0, R - 1); hi = np.clip(np.ceil(q.max(0)).astype(int), 0, R)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
        if not len(P): continue
        a, b, c = q; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        w0 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / den; w1 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / den; w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not ins.any(): continue
        X, Y = xs.ravel()[ins], ys.ravel()[ins]; Pw = w0[ins, None] * TR[t, 0] + w1[ins, None] * TR[t, 1] + w2[ins, None] * TR[t, 2]
        col, rg, mt = ZCOL[int(Z[t])]; nz = vnoise(Pw, 9.0) - 0.5; r_ = rg + 0.05 * nz; bc = np.tile(np.array(col), (len(X), 1))
        if Z[t] == 3:                                                     # polished hand area: middle 7 cm of the sleeve (Blender z ~ screen up)
            um = np.abs(Pw[:, 2] - TR[:, :, 2].mean()) < 3.5 * 0.94; r_ = np.where(um, r_ - 0.10, r_); bc = np.where(um[:, None], bc + 0.02, bc)
        prev = owner[Y, X]; conflicts += int(((prev >= 0) & (prev != oi)).sum())
        base[Y, X] = bc; rough[Y, X] = r_; metal[Y, X] = mt; filled[Y, X] = True; owner[Y, X] = oi
P1M = np.zeros((R, R), bool); P1M[:, C0:C0 + HALF] = True        # the batch half (name kept from p1_bake.py)
REP["rasterOverlapPixelsBetweenParts"] = conflicts; REP["coveredFractionOfHalf"] = round(float(filled[P1M].mean()), 4)
if (filled & ~P1M).any(): raise RuntimeError("%s UVs reach into the other half" % BATCH)
def dilate(arrs, mask, steps, limit):                                     # grow filled texels into the empty margin, inside the batch half only
    m = mask.copy()
    for _ in range(steps):
        acc = [np.zeros_like(a) for a in arrs]; cnt = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            sm = np.roll(np.roll(m, dy, 0), dx, 1); cnt += sm
            for k, a in enumerate(arrs): acc[k] += np.roll(np.roll(np.where(m[..., None] if a.ndim == 3 else m, a, 0), dy, 0), dx, 1)
        grow = (~m) & (cnt > 0) & limit
        for k, a in enumerate(arrs): a[grow] = (acc[k][grow] / (cnt[grow][..., None] if a.ndim == 3 else cnt[grow]))
        m |= grow
    return m
mB = dilate([base, rough, metal], filled, 16, P1M); base[~mB] = 0.5; rough[~mB] = 0.5; metal[~mB] = 0.0   # beyond the margin: neutral
# ---------------------------------------------------------------- Cycles bakes: AO with the cockpit as occluder, normal from a bevel high copy
for o in L0: o.data.uv_layers["UVMap"].active = True; o.data.uv_layers["UVMap"].active_render = True
nt = MAT.node_tree; img_node = nt.nodes.new("ShaderNodeTexImage"); img_node.name = "BAKE_TARGET"; nt.nodes.active = img_node
def new_img(name):                                          # float target pre-filled with -1: texels Cycles never writes stay recognisable
    im = bpy.data.images.new(name, R, R, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.full(R * R * 4, -1.0, np.float32)); return im
def select(objs, active):
    for x in bpy.context.view_layer.objects: x.select_set(False)
    for x in objs: x.select_set(True)
    bpy.context.view_layer.objects.active = active
hidden = []
for cname in ("SRC_%s_Original" % BATCH, "%s_LOD1" % BATCH, "%s_LOD2" % BATCH):
    c = bpy.data.collections.get(cname)
    if c:
        for x in c.objects: hidden.append((x, x.hide_render)); x.hide_render = True
ao = new_img("BAKE_AO"); img_node.image = ao; SC.cycles.samples = 128; SC.world = SC.world or bpy.data.worlds.new("World")
SC.world.light_settings.distance = 0.15; SC.render.bake.margin = 0; SC.render.bake.use_clear = False   # no Cycles margin: one object's margin would
select(L0, L0[0]); t = time.time(); bpy.ops.object.bake(type='AO', margin=0, use_clear=False)             # overwrite another's texels; numpy dilates later
REP["aoBakeSeconds"] = round(time.time() - t, 1); print("BAKE AO", REP["aoBakeSeconds"], flush=True)
AO = np.array(ao.pixels[:]).reshape(R, R, 4)[..., 0].copy()
nrm = new_img("BAKE_N"); img_node.image = nrm; SC.cycles.samples = 4
high = bpy.data.collections.get("%s_BakeHigh" % BATCH) or bpy.data.collections.new("%s_BakeHigh" % BATCH)
if high.name not in SC.collection.children: SC.collection.children.link(high)
HI = []
for o in L0:
    h = o.copy(); h.data = o.data.copy(); h.name = o.name.replace("SM_", "HI_"); high.objects.link(h); HI.append(h)
    bv = h.modifiers.new("edge_bevel", 'BEVEL'); bv.width = 0.0025; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(36); bv.harden_normals = True; bv.use_clamp_overlap = True
    select([h, o], o); t = time.time()
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', use_selected_to_active=True, cage_extrusion=0.003, max_ray_distance=0.008, margin=0, use_clear=False)
    print("BAKE N", o.name, round(time.time() - t, 1), flush=True)
high.hide_render = True
for x, v in hidden: x.hide_render = v
NM = np.array(nrm.pixels[:]).reshape(R, R, 4)[..., :3].copy()
okA, okN = (AO >= 0) & P1M, (NM[..., 2] >= 0) & P1M
REP["bakeCoverage"] = {"aoTexels": int(okA.sum()), "normalTexels": int(okN.sum()), "rasterTexels": int(filled.sum()),
                       "rasterTexelsNotBakedAO": int((filled & ~okA).sum()), "rasterTexelsNotBakedNormal": int((filled & ~okN).sum())}
AO = np.where(okA, AO, 1.0); NM = np.where(okN[..., None], NM, 0.0); mN = dilate([AO, NM], okA & okN, 16, P1M); AO[~mN] = 1.0; NM[~mN] = (0.5, 0.5, 1.0)
# ---------------------------------------------------------------- compose, defaults in the P2 half, write PNGs
AO = np.where(P1M, np.clip(AO, 0, 1), 1.0); NM[~P1M] = (0.5, 0.5, 1.0); NM[..., 1] = np.where(P1M, 1.0 - NM[..., 1], NM[..., 1])   # DirectX: green down
base[~P1M] = 0.5; rough[~P1M] = 0.5; metal[~P1M] = 0.0
def write(name, rgb, space):
    im = bpy.data.images.new(name, R, R, alpha=False, float_buffer=False); im.colorspace_settings.name = space
    px = np.ones((R, R, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1); im.pixels.foreach_set(px.ravel()); path = os.path.join(TEX, name + ".png")
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); return im
IMG = {"BaseColor": write("T_K01_EquipA_BaseColor", base, 'sRGB'),             # base values are authored in sRGB already (byte image pixels are stored as is)
       "Normal": write("T_K01_EquipA_Normal", NM, 'Non-Color'), "ORM": write("T_K01_EquipA_ORM", np.stack([AO, np.clip(rough, 0, 1), metal], -1), 'Non-Color')}
cov = filled; REP["stats"] = {"aoMeanCovered": round(float(AO[cov].mean()), 4), "aoMinCovered": round(float(AO[cov].min()), 4),
    "normalMeanCovered": [round(float(x), 4) for x in NM[cov].mean(0)], "normalTexelsTiltedOver10deg": int((NM[cov][:, 2] < (math.cos(math.radians(10)) + 1) / 2).sum()),
    "roughnessRangeCovered": [round(float(rough[cov].min()), 3), round(float(rough[cov].max()), 3)]}
# ---------------------------------------------------------------- MI_K01_EquipA: the three maps (normal green flipped back for Blender), bake node removed
nt.nodes.remove(img_node)
for n in list(nt.nodes):
    if n.type not in ('OUTPUT_MATERIAL', 'BSDF_PRINCIPLED'): nt.nodes.remove(n)
bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"
def tex(key):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = IMG[key]; n.interpolation = 'Linear'; nt.links.new(uvn.outputs["UV"], n.inputs["Vector"]); return n
tb, tn, to = tex("BaseColor"), tex("Normal"), tex("ORM"); nt.links.new(tb.outputs["Color"], bs.inputs["Base Color"])
so = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(to.outputs["Color"], so.inputs["Color"]); nt.links.new(so.outputs[1], bs.inputs["Roughness"]); nt.links.new(so.outputs[2], bs.inputs["Metallic"])
sn = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tn.outputs["Color"], sn.inputs["Color"]); inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
nt.links.new(sn.outputs[1], inv.inputs[1]); cn = nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(sn.outputs[0], cn.inputs[0]); nt.links.new(inv.outputs[0], cn.inputs[1]); nt.links.new(sn.outputs[2], cn.inputs[2])
nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space = 'TANGENT'; nm.uv_map = "UVMap"; nt.links.new(cn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
for k in ("BAKE_AO", "BAKE_N"): bpy.data.images.remove(bpy.data.images[k])
for k, im in IMG.items(): im.filepath = "//../textures/%s.png" % im.name   # the COMPOSED atlas (shell_atlas.py), relative to blend/
os.makedirs(os.path.join(OUT, "blend"), exist_ok=True); os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K01_CockpitEquipment_%s.blend" % BATCH), compress=True, relative_remap=False)   # paths above are already relative to the new file
REP["seconds"] = round(time.time() - T0, 1); json.dump(REP, open(os.path.join(OUT, "data", "bake-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SHELL_BAKE_OK", BATCH, REP["stats"], REP["seconds"], flush=True)
