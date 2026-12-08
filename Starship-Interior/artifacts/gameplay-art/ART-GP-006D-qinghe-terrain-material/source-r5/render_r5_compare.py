# ART-GP-006D r5 (Claude, MAIN-181): CPU (Cycles, CPU device) comparison of the field variants under the SAME cameras, light, world and
# exposure as every 006C / 006D preview. Scene as in r1 / r4: the delivered 005-fix port .blend opened read-only (never saved),
# VistaGround / VistaHills hidden, staging-near-r2 + staging-far LOD0 collections (read-only); the terrain sample material on the same 6
# sample chunks; greenhouse glass = G1 and river = W1 (the directions Codex kept in MAIN-181) in EVERY variant, so only the field differs:
#   old = r1 M_QH_TerrainSample (staging/source)   A = M_QH_TerrainSample_r5A   B = M_QH_TerrainSample_r5B (recommended)
# Views: the r1 cameras close_riser / walk_terraces / top_120m / top_600m / approach / far_oblique (~2 km) unchanged, the r4 greenhouse
# oblique camera (45 m up, ~200 m out - where the moire was seen) as oblique_200m, and close_field (eye 1.6 m in a terrace-1 field).
# Cycles averages 48 samples per pixel, so these frames cannot show GPU shimmer - the one-sample check is r5-512-oblique.png.
# Usage: blender -b <005 port .blend> --python render_r5_compare.py -- <006C batch dir> <006D dir> <r5 .blend> <r5 lookup dir> <out dir>
import bpy, sys, os, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; QH, D6, B5, LUTD, OUT = [os.path.abspath(p) for p in A[:5]]; os.makedirs(OUT, exist_ok=True); ST = os.path.join(D6, "staging"); WN = os.path.join(D6, "staging-r4", "textures")
scn = bpy.context.scene
for o in scn.objects:
    if o.name.startswith(("SM_AGP005_VistaGround", "SM_AGP005_VistaHills")): o.hide_render = True; o.hide_viewport = True
for pk in ("staging-near-r2", "staging-far"):
    with bpy.data.libraries.load(os.path.join(QH, pk, "source", "ART-GP-006C_qinghe.blend"), link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith("LOD0")]
    for c in dst.collections: scn.collection.children.link(c)
with bpy.data.libraries.load(os.path.join(ST, "source", "ART-GP-006D_terrain_material.blend"), link=False) as (src, dst): dst.materials = ["M_QH_TerrainSample"]
with bpy.data.libraries.load(B5, link=False) as (src, dst): dst.materials = ["M_QH_TerrainSample_r5A", "M_QH_TerrainSample_r5B"]
MAT = {"old": bpy.data.materials["M_QH_TerrainSample"], "A": bpy.data.materials["M_QH_TerrainSample_r5A"], "B": bpy.data.materials["M_QH_TerrainSample_r5B"]}
for im in bpy.data.images:                                                                       # appended relative paths point nowhere: re-anchor
    base = os.path.basename(im.filepath.replace("//", "")) if im.filepath else ""
    if base.startswith("T_QH_"): im.filepath = os.path.join(LUTD if "LUT" in base else os.path.join(ST, "textures"), base); im.reload()
SAMPLE = ["SM_AGP006_Qinghe_Terrain_%s_LOD0" % c for c in ("r2c2", "r2c3", "r3c2", "r3c3", "r4c2", "r4c3")]; SOBJ = [scn.objects[n] for n in SAMPLE]
def use(v):
    for o in SOBJ: o.data.materials[0] = MAT[v]
# ---------------------------------------------------------------- G1 / W1 exactly as render_glass_water.py (r4)
GH = scn.objects["SM_AGP006_Qinghe_Greenhouses_LOD0"]; RV = scn.objects["SM_AGP006_Qinghe_River_LOD0"]
gslot = next(i for i, m in enumerate(GH.data.materials) if m.name.startswith("MI_AGP006_GreenhouseGlass")); wslot = next(i for i, m in enumerate(RV.data.materials) if m.name.startswith("MI_AGP006_RiverWater"))
def principled(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m, b
def img(m, path, cs, scale):
    nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], sc.inputs[0]); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs
    nt.links.new(sc.outputs[0], t.inputs["Vector"]); return t
def dx_normal(m, path, scale, strength):
    nt = m.node_tree; t = img(m, path, "Non-Color", scale); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t.outputs["Color"], s.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; nt.links.new(s.outputs[1], inv.inputs[1])
    cc = nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(s.outputs[0], cc.inputs[0]); nt.links.new(inv.outputs[0], cc.inputs[1]); nt.links.new(s.outputs[2], cc.inputs[2])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; nm.inputs["Strength"].default_value = strength; nt.links.new(cc.outputs[0], nm.inputs["Color"]); return nm.outputs["Normal"]
G1, b = principled("G1_FauxGlass", **{"Base Color": (.060, .085, .075, 1), "Metallic": 0.0, "Roughness": .10})
mac = img(G1, os.path.join(ST, "textures", "T_QH_Macro_1k.png"), "Non-Color", 1 / 40.0); mr = G1.node_tree.nodes.new("ShaderNodeMapRange")
mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .08, .25; G1.node_tree.links.new(mac.outputs["Color"], mr.inputs["Value"]); G1.node_tree.links.new(mr.outputs["Result"], b.inputs["Roughness"])
W1, wb = principled("W1_SLWStandIn", **{"Base Color": (.30, .40, .34, 1), "Roughness": .04, "IOR": 1.33, "Transmission Weight": .75})
n1 = dx_normal(W1, os.path.join(WN, "T_QH_WaterRipple_N_1k.png"), 1 / 3.0, .6); n2 = dx_normal(W1, os.path.join(WN, "T_QH_WaterSwell_N_1k.png"), 1 / 11.0, .6)
mx = W1.node_tree.nodes.new("ShaderNodeVectorMath"); mx.operation = "ADD"; W1.node_tree.links.new(n1, mx.inputs[0]); W1.node_tree.links.new(n2, mx.inputs[1])
nz = W1.node_tree.nodes.new("ShaderNodeVectorMath"); nz.operation = "NORMALIZE"; W1.node_tree.links.new(mx.outputs[0], nz.inputs[0]); W1.node_tree.links.new(nz.outputs[0], wb.inputs["Normal"])
GH.data.materials[gslot] = G1; RV.data.materials[wslot] = W1
# ---------------------------------------------------------------- light / film / cameras as r1
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = 48; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1600, 900; scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"; scn.view_settings.exposure = 0.0; scn.render.film_transparent = False
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (.55, .62, .70, 1); bg.inputs[1].default_value = .9
sd = bpy.data.lights.new("Sun006C", "SUN"); sd.energy = 3.2; sun = bpy.data.objects.new("Sun006C", sd); scn.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(35))
cam = bpy.data.objects.new("Cam006D", bpy.data.cameras.new("Cam006D")); scn.collection.objects.link(cam); scn.camera = cam; cam.data.clip_end = 30000
def gz(x, y):
    hit, loc, *_ = scn.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 6000.0)), Vector((0, 0, -1))); assert hit, (x, y); return round(loc.z, 3)
def pol(az, r): return math.cos(math.radians(az)) * r, math.sin(math.radians(az)) * r
REC = []
def shoot(name, loc, tgt, fov=None, ortho=None):
    cd = cam.data; cam.location = loc
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho; cam.rotation_euler = (0, 0, 0)
    else: cd.type = "PERSP"; cd.angle = math.radians(fov); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scn.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("RENDER", name, flush=True)
    REC.append({"file": name + ".png", "cameraSiteM": [round(v, 3) for v in loc], "targetSiteM": [round(v, 3) for v in tgt] if tgt else None, "projection": cd.type, "horizontalFovDeg": fov, "orthoWidthM": ortho,
                "resolution": [scn.render.resolution_x, scn.render.resolution_y], "device": scn.cycles.device, "samples": scn.cycles.samples, "denoise": scn.cycles.use_denoising,
                "viewTransform": scn.view_settings.view_transform, "look": scn.view_settings.look, "exposure": scn.view_settings.exposure, "world": {"colour": list(bg.inputs[0].default_value), "strength": bg.inputs[1].default_value},
                "sun": {"energy": sd.energy, "rotationEulerDeg": [round(math.degrees(v), 3) for v in sun.rotation_euler]}, "glass": "G1", "water": "W1"})
cx, cy = pol(213, 286); tx, ty = pol(211, 303); wx, wy = pol(200, 340); vx, vy = pol(168, 430); fx, fy = pol(160, 470); gx, gy = pol(163, 500); GC = (-350.7, 202.5)   # (first close_field
#  at az 150 / r 420 stood 15 m from the greenhouse halls - glass filled the right of the frame; now ~100 m away from them)
ONLY = set(A[5].split(",")) if len(A) > 5 and A[5] else None                                   # optional: re-render only these views and merge
VIEWS = [("close_riser", (cx, cy, gz(cx, cy) + 1.6), (tx, ty, gz(tx, ty) + .5), 60, None),                                         # r1 cameras, unchanged
         ("close_field", (fx, fy, gz(fx, fy) + 1.6), (gx, gy, gz(gx, gy)), 60, None),                                               # new: rows at 3-40 m
         ("walk_terraces", (wx, wy, gz(wx, wy) + 1.6), (vx, vy, gz(vx, vy) + 2), 62, None),
         ("top_120m", (-245.0, -165.0, 600.0), None, None, 120.0),
         ("oblique_200m", (-180.0, 90.0, gz(-180.0, 90.0) + 45.0), (GC[0], GC[1], gz(*GC) + 3), 35, None),                           # r4 gh_oblique camera
         ("top_600m", (-380.0, 230.0, 900.0), None, None, 600.0),
         ("approach", (0.0, -430.0, 150.0), (0.0, 0.0, 0.0), 55, None),
         ("far_oblique", (1600.0, -1400.0, 700.0), (150.0, 100.0, -20.0), 45, None)]
for name, loc, tgt, fov, orth in VIEWS:
    if ONLY and name not in ONLY: continue
    for v in ("old", "A", "B"): use(v); shoot("%s_%s" % (name, v), loc, tgt, fov, orth)
use("old")
if ONLY and os.path.exists(os.path.join(OUT, "render-params.json")):
    prev = json.load(open(os.path.join(OUT, "render-params.json"), encoding="utf-8"))["views"]; new = {r["file"] for r in REC}
    REC = [r for r in prev if r["file"] not in new] + REC; REC.sort(key=lambda r: [n for n, *_ in VIEWS].index(r["file"].rsplit("_", 1)[0]))
json.dump({"note": "values read from the live scene right after each render; Blender Cycles CPU previews, not Unreal frames; glass G1 and water W1 in every variant",
           "variants": {"old": "r1 M_QH_TerrainSample (staging/source/ART-GP-006D_terrain_material.blend)", "A": "M_QH_TerrainSample_r5A", "B": "M_QH_TerrainSample_r5B"},
           "sampleArea": SAMPLE, "scene": "ART-GP-005-fix port .blend opened read-only + staging-near-r2 / staging-far LOD0 (read-only); VistaGround / VistaHills hidden; nothing saved", "views": REC},
          open(os.path.join(OUT, "render-params.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RENDER_DONE", len(REC))
