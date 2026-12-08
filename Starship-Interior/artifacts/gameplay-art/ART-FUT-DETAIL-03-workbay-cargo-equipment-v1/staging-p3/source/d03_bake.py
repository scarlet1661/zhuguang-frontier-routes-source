# ART-FUT-DETAIL-03 (Claude): the whole 2K atlas of one group (P1: atlas WorkbayA) and the textured editable .blend. Derived from
# ART-FUT-DETAIL-02 p34_bake.py; the texel rules are the same:
#   BaseColor / roughness / metallic   rasterised from the LOD0 UV triangles and their face attribute "zone" (each UV island is one zone),
#                                       +-0.025 roughness mottle from a 3D value noise (period ~9 cm). Wear only where boots and trolleys
#                                       really touch: the front face of the cabinet kick plinth below z 12 is scuffed (roughness -0.08, base
#                                       +0.04). No decals, text, screws, grime or emission.
#   AO (ORM red)                        Cycles AO bake of the group's LOD0 parts with the workbay around as occluder (the replaced originals
#                                       and LOD1/2 hidden), 15 cm distance
#   Normal (DirectX)                    Cycles tangent-space bake from an edge-bevel high copy of each LOD0 part (harden normals) to LOD0;
#                                       bevel width by size: cabinet 6 mm, door and rails 4 mm (readable at walking distance); the small
#                                       parts (canisters, collars, strap / tag plates, guard bars) keep a flat normal: their real chamfers
#                                       are 1..3 texels wide and a baked bevel aliased into bright fringes there (see FLAT);
#                                       Blender bakes OpenGL (+Y), the green channel is inverted for the DirectX convention of the contract
# Every map is dilated 16 px into empty texels. Files: T_D03_Workbay<A>_BaseColor.png (sRGB), _Normal.png and _ORM.png (linear, 8 bit).
# MI_D03_Workbay<A> in the saved .blend samples the three maps (the normal green flipped back for Blender's OpenGL convention).
# Usage: blender --background --factory-startup <build D03_Workbay_<TAG>.blend> --python d03_bake.py -- <out dir> <TAG> <atlas letter>
import bpy, bmesh, sys, os, json, math, time
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, BATCH, AT = argv[0], argv[1], argv[2]; TEX = os.path.join(OUT, "textures"); os.makedirs(TEX, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from d03_groups import GROUPS, TAG_TO_GROUP
SC = bpy.context.scene; T0 = time.time(); R = 2048; U0, U1 = GROUPS[TAG_TO_GROUP[BATCH]]["UVREG"]   # P3 / P4 bake their own region of atlas B
REP = {"atlas": "Workbay" + AT, "resolution": R, "batch": BATCH, "uvRegion": [U0, U1]}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
L0 = sorted([o for o in bpy.data.collections["%s_LOD0" % BATCH].objects], key=lambda o: o.name); MAT = bpy.data.materials["MI_D03_Workbay" + AT]
ZCOL = {0: ((0.278, 0.341, 0.369), 0.66, 0.0), 1: ((0.094, 0.141, 0.157), 0.58, 0.0), 2: ((0.612, 0.651, 0.624), 0.72, 0.0), 3: ((0.53, 0.55, 0.55), 0.45, 1.0),
        4: ((0.322, 0.38, 0.404), 0.7, 0.0), 5: ((0.49, 0.53, 0.53), 0.6, 0.8), 6: ((0.05, 0.053, 0.056), 0.88, 0.0), 7: ((0.2, 0.215, 0.22), 0.52, 0.7),
        8: ((0.573, 0.416, 0.224), 0.62, 0.0), 9: ((0.19, 0.24, 0.26), 0.7, 0.0)}
REP["zones"] = {"coat_body (cabinet; original mat_0028)": ZCOL[0], "coat_dark (door, collars; mat_0000)": ZCOL[1], "ivory (rails, tag plates; mat_0004)": ZCOL[2],
                "bare_metal (guard bars; mat_0003 family)": ZCOL[3], "coat_strap (strap plates; mat_0027)": ZCOL[4], "canister (brushed steel; mat_0026 family)": ZCOL[5],
                "rubber (door gasket)": ZCOL[6], "steel_dark (kick plinth, shadow grooves, collar / clamp / connector chamfers)": ZCOL[7],
                "warm (tool clips; original mat_0012)": ZCOL[8], "coat_tool (tool boards; original mat_0021)": ZCOL[9], "format": "sRGB base colour, roughness, metallic"}
BEVEL = {"_Cabinet_": 0.006, "_ServicePanel_": 0.004, "_MountRail_": 0.004, "_Backplate_": 0.004, "_DiagPanel_": 0.004, "_ToolBoard_": 0.004,
         "_ColdHousing_": 0.004, "_GrillePanel_": 0.004}   # metres; the parts below get no bevel bake:
FLAT = ("_Canister_", "_Collar_", "_StrapPlate_", "_TagPlate_", "_GuardBar_", "_DrawerPlate_", "_ToolClip_", "_GrilleSlat_", "_Connector_", "_PipeClamp_")   # their edges are real 0.3..1.2 cm chamfers, 1..3 texels wide at this
#   density: a baked bevel normal on such strips aliased into jagged bright fringes at the UV seams (first P1 pass), so their normal is flat
# ---------------------------------------------------------------- rasterise zone maps from the LOD0 UVs
def tri_data(o):
    me = o.data; nt = len(me.polygons); ls = np.zeros(nt, int); me.polygons.foreach_get("loop_start", ls); LI = ls[:, None] + np.arange(3)[None]
    vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    uv = np.zeros(len(me.loops) * 2); me.uv_layers["UVMap"].data.foreach_get("uv", uv); z = np.zeros(nt, int); me.attributes["zone"].data.foreach_get("value", z)
    W = (co.reshape(-1, 3) + np.array(o.location)) * 100.0               # world cm (Blender axes: UE y = -y)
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
base = np.zeros((R, R, 3)); rough = np.zeros((R, R)); metal = np.zeros((R, R)); filled = np.zeros((R, R), bool); owner = np.full((R, R), -1, np.int32); conflicts = 0; wear_px = 0
for oi, o in enumerate(L0):
    TR, UV, Z = tri_data(o); kick = "_Cabinet_" in o.name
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
        if kick and Z[t] == 7:                                            # kick plate: the front face (UE y > -212.5) below z 12 is scuffed
            um = (-Pw[:, 1] > -212.5) & (Pw[:, 2] < 12.0); r_ = np.where(um, r_ - 0.08, r_); bc = np.where(um[:, None], bc + 0.04, bc); wear_px += int(um.sum())
        prev = owner[Y, X]; conflicts += int(((prev >= 0) & (prev != oi)).sum())
        base[Y, X] = bc; rough[Y, X] = r_; metal[Y, X] = mt; filled[Y, X] = True; owner[Y, X] = oi
ALLM = np.zeros((R, R), bool); ALLM[:, int(round(U0 * R)):int(round(U1 * R))] = True   # the group's region of the atlas (P1: all of it)
if (filled & ~ALLM).any(): raise RuntimeError("%s UVs reach outside its atlas region %s" % (BATCH, (U0, U1)))
REP["rasterOverlapPixelsBetweenParts"] = conflicts; REP["coveredFraction"] = round(float(filled.mean()), 4); REP["kickWearTexels"] = wear_px
def dilate(arrs, mask, steps, limit):                                     # grow filled texels into the empty margin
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
mB = dilate([base, rough, metal], filled, 16, ALLM); base[~mB] = 0.5; rough[~mB] = 0.5; metal[~mB] = 0.0   # beyond the margin: neutral
# ---------------------------------------------------------------- Cycles bakes: AO with the workbay as occluder, normal from a bevel high copy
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
REP["bevelWidthM"] = {}
for o in L0:
    if any(k in o.name for k in FLAT): REP["bevelWidthM"][o.name] = "flat normal (geometric chamfers only)"; continue
    h = o.copy(); h.data = o.data.copy(); h.name = o.name.replace("SM_", "HI_"); high.objects.link(h); bw = next((v for k, v in BEVEL.items() if k in o.name), 0.003); REP["bevelWidthM"][o.name] = bw
    bv = h.modifiers.new("edge_bevel", 'BEVEL'); bv.width = bw; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(36); bv.harden_normals = True; bv.use_clamp_overlap = True
    select([h, o], o); t = time.time()
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', use_selected_to_active=True, cage_extrusion=0.003, max_ray_distance=bw + 0.006, margin=0, use_clear=False)
    print("BAKE N", o.name, round(time.time() - t, 1), flush=True)
high.hide_render = True
for x, v in hidden: x.hide_render = v
NM = np.array(nrm.pixels[:]).reshape(R, R, 4)[..., :3].copy()
flatm = np.isin(owner, [i for i, o in enumerate(L0) if any(k in o.name for k in FLAT)]); NM[flatm] = (0.5, 0.5, 1.0); REP["flatNormalTexels"] = int(flatm.sum())
okA, okN = (AO >= 0), (NM[..., 2] >= 0)
REP["bakeCoverage"] = {"aoTexels": int(okA.sum()), "normalTexels": int(okN.sum()), "rasterTexels": int(filled.sum()),
                       "rasterTexelsNotBakedAO": int((filled & ~okA).sum()), "rasterTexelsNotBakedNormal": int((filled & ~okN).sum())}
AO = np.where(okA, AO, 1.0); NM = np.where(okN[..., None], NM, 0.0); mN = dilate([AO, NM], okA & okN, 16, ALLM); AO[~mN] = 1.0; NM[~mN] = (0.5, 0.5, 1.0)
# ---------------------------------------------------------------- compose, write PNGs
AO = np.clip(AO, 0, 1); NM[..., 1] = 1.0 - NM[..., 1]                    # DirectX: green down
def write(name, rgb, space):
    im = bpy.data.images.new(name, R, R, alpha=False, float_buffer=False); im.colorspace_settings.name = space
    px = np.ones((R, R, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1); im.pixels.foreach_set(px.ravel()); path = os.path.join(TEX, name + ".png")
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); return im
TN = "T_D03_Workbay" + AT
IMG = {"BaseColor": write(TN + "_BaseColor", base, 'sRGB'),               # base values are authored in sRGB already (byte image pixels are stored as is)
       "Normal": write(TN + "_Normal", NM, 'Non-Color'), "ORM": write(TN + "_ORM", np.stack([AO, np.clip(rough, 0, 1), metal], -1), 'Non-Color')}
cov = filled; REP["stats"] = {"aoMeanCovered": round(float(AO[cov].mean()), 4), "aoMinCovered": round(float(AO[cov].min()), 4),
    "normalMeanCovered": [round(float(x), 4) for x in NM[cov].mean(0)], "normalTexelsTiltedOver10deg": int((NM[cov][:, 2] < (math.cos(math.radians(10)) + 1) / 2).sum()),
    "roughnessRangeCovered": [round(float(rough[cov].min()), 3), round(float(rough[cov].max()), 3)]}
# ---------------------------------------------------------------- the material: the three maps (normal green flipped back for Blender), bake node removed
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
for k, im in IMG.items(): im.filepath = "//../textures/%s.png" % im.name   # relative to blend/: the package keeps blend/ and textures/ side by side
os.makedirs(os.path.join(OUT, "blend"), exist_ok=True); os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "D03_Workbay_%s.blend" % BATCH), compress=True, relative_remap=False)   # paths above are already relative to the new file
REP["seconds"] = round(time.time() - T0, 1); json.dump(REP, open(os.path.join(OUT, "data", "bake-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("D03_BAKE_OK", REP["stats"], REP["seconds"], flush=True)
