# ART-GP-006D r4 (Claude): CPU (Cycles, CPU device) previews of the greenhouse-glass and river-water OPTIONS of glass-water-params.json,
# under the same light / world / exposure as every 006C / 006D preview. Scene: the delivered 005-fix port .blend opened read-only (never
# saved), VistaGround / VistaHills hidden, staging-near-r2 + staging-far LOD0 collections (read-only), the 006D terrain sample material
# on the same 6 sample chunks as before. Per view the glass (or water) material slot is swapped in memory:
#   G0 delivered preview glass | G1 opaque faux glass (recommended) | G2 translucent, opacity 0.30
#   W0 delivered preview water | W1 Blender stand-in for UE Single Layer Water (transmission 0.75, IOR 1.33, murky tint, ripple + swell
#      normals of this pack) | W3 opaque far fallback
# Blender cannot reproduce UE's Single Layer Water or translucency sorting - these are option previews, not Unreal frames.
# Usage: blender -b <005 port .blend> --python render_glass_water.py -- <006C batch dir> <006D dir> <water normals dir> <out dir>
import bpy, sys, os, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; QH, D6, WN, OUT = [os.path.abspath(p) for p in A[:4]]; os.makedirs(OUT, exist_ok=True); ST = os.path.join(D6, "staging")
scn = bpy.context.scene
for o in scn.objects:
    if o.name.startswith(("SM_AGP005_VistaGround", "SM_AGP005_VistaHills")): o.hide_render = True; o.hide_viewport = True
for pk in ("staging-near-r2", "staging-far"):
    with bpy.data.libraries.load(os.path.join(QH, pk, "source", "ART-GP-006C_qinghe.blend"), link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith("LOD0")]
    for c in dst.collections: scn.collection.children.link(c)
with bpy.data.libraries.load(os.path.join(ST, "source", "ART-GP-006D_terrain_material.blend"), link=False) as (src, dst): dst.materials = ["M_QH_TerrainSample"]
TER = bpy.data.materials["M_QH_TerrainSample"]
for im in bpy.data.images:
    if im.name.startswith("T_QH_"): im.filepath = os.path.join(ST, "textures", os.path.basename(im.filepath.replace("//", ""))); im.reload()
for c in ("r2c2", "r2c3", "r3c2", "r3c3", "r4c2", "r4c3"): scn.objects["SM_AGP006_Qinghe_Terrain_%s_LOD0" % c].data.materials[0] = TER
GH = scn.objects["SM_AGP006_Qinghe_Greenhouses_LOD0"]; RV = scn.objects["SM_AGP006_Qinghe_River_LOD0"]
gslot = next(i for i, m in enumerate(GH.data.materials) if m.name.startswith("MI_AGP006_GreenhouseGlass")); wslot = next(i for i, m in enumerate(RV.data.materials) if m.name.startswith("MI_AGP006_RiverWater"))
G0, W0 = GH.data.materials[gslot], RV.data.materials[wslot]
def principled(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m, b
def img(m, path, cs, scale):
    nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], sc.inputs[0]); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs
    nt.links.new(sc.outputs[0], t.inputs["Vector"]); return t
def dx_normal(m, path, scale, strength):                                                     # DirectX map -> flip green for Blender's OpenGL Normal Map node
    nt = m.node_tree; t = img(m, path, "Non-Color", scale); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t.outputs["Color"], s.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; nt.links.new(s.outputs[1], inv.inputs[1])
    cc = nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(s.outputs[0], cc.inputs[0]); nt.links.new(inv.outputs[0], cc.inputs[1]); nt.links.new(s.outputs[2], cc.inputs[2])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; nm.inputs["Strength"].default_value = strength; nt.links.new(cc.outputs[0], nm.inputs["Color"]); return nm.outputs["Normal"]
G1, b = principled("G1_FauxGlass", **{"Base Color": (.060, .085, .075, 1), "Metallic": 0.0, "Roughness": .10})
mac = img(G1, os.path.join(ST, "textures", "T_QH_Macro_1k.png"), "Non-Color", 1 / 40.0); mr = G1.node_tree.nodes.new("ShaderNodeMapRange")
mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .08, .25; G1.node_tree.links.new(mac.outputs["Color"], mr.inputs["Value"]); G1.node_tree.links.new(mr.outputs["Result"], b.inputs["Roughness"])
G2, _ = principled("G2_Translucent", **{"Base Color": (.55, .65, .60, 1), "Roughness": .06, "Alpha": .30})
W1, wb = principled("W1_SLWStandIn", **{"Base Color": (.30, .40, .34, 1), "Roughness": .04, "IOR": 1.33, "Transmission Weight": .75})
n1 = dx_normal(W1, os.path.join(WN, "T_QH_WaterRipple_N_1k.png"), 1 / 3.0, .6); n2 = dx_normal(W1, os.path.join(WN, "T_QH_WaterSwell_N_1k.png"), 1 / 11.0, .6)
mx = W1.node_tree.nodes.new("ShaderNodeVectorMath"); mx.operation = "ADD"; W1.node_tree.links.new(n1, mx.inputs[0]); W1.node_tree.links.new(n2, mx.inputs[1])
nz = W1.node_tree.nodes.new("ShaderNodeVectorMath"); nz.operation = "NORMALIZE"; W1.node_tree.links.new(mx.outputs[0], nz.inputs[0]); W1.node_tree.links.new(nz.outputs[0], wb.inputs["Normal"])
W3, _ = principled("W3_OpaqueFar", **{"Base Color": (.035, .065, .065, 1), "Roughness": .08})
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = 48; scn.cycles.use_denoising = True; scn.render.resolution_x, scn.render.resolution_y = 1600, 900
scn.render.image_settings.file_format = "PNG"; scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"; scn.view_settings.exposure = 0.0; scn.render.film_transparent = False
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (.55, .62, .70, 1); bg.inputs[1].default_value = .9
sd = bpy.data.lights.new("Sun006C", "SUN"); sd.energy = 3.2; sun = bpy.data.objects.new("Sun006C", sd); scn.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(35))
cam = bpy.data.objects.new("Cam006D", bpy.data.cameras.new("Cam006D")); scn.collection.objects.link(cam); scn.camera = cam; cam.data.clip_end = 30000
def gz(x, y):
    hit, loc, *_ = scn.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 6000.0)), Vector((0, 0, -1))); assert hit, (x, y); return round(loc.z, 3)
REC = []
def shoot(name, loc, tgt, fov):
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(fov)
    scn.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("RENDER", name, flush=True)
    REC.append({"file": name + ".png", "cameraSiteM": [round(v, 3) for v in loc], "targetSiteM": [round(v, 3) for v in tgt], "horizontalFovDeg": fov, "samples": scn.cycles.samples,
                "viewTransform": scn.view_settings.view_transform, "look": scn.view_settings.look, "exposure": scn.view_settings.exposure, "world": {"colour": list(bg.inputs[0].default_value), "strength": bg.inputs[1].default_value},
                "sun": {"energy": sd.energy, "rotationEulerDeg": [round(math.degrees(v), 3) for v in sun.rotation_euler]}})
GC = (-350.7, 202.5)
GV = [("gh_eye", (-300.0, 150.0, gz(-300.0, 150.0) + 1.6), (GC[0], GC[1], gz(*GC) + 3), 55),   # (first run's pad-eye view at 340 m was blocked by the revetment:
      ("gh_oblique", (-180.0, 90.0, gz(-180.0, 90.0) + 45.0), (GC[0], GC[1], gz(*GC) + 3), 35)]       #  only roof slivers showed - now 45 m up, ~200 m away)
WV = [("river_bank", (860.0, -360.0, gz(860.0, -360.0) + 1.6), (950.0, -300.0, -101.0), 55), ("river_high", (650.0, -750.0, 220.0), (950.0, -250.0, -101.0), 45)]
for name, loc, tgt, fov in GV:
    for tag, m in (("G0", G0), ("G1", G1), ("G2", G2)): GH.data.materials[gslot] = m; shoot("%s_%s" % (name, tag), loc, tgt, fov)
GH.data.materials[gslot] = G0
for name, loc, tgt, fov in WV:
    for tag, m in (("W0", W0), ("W1", W1), ("W3", W3)): RV.data.materials[wslot] = m; shoot("%s_%s" % (name, tag), loc, tgt, fov)
json.dump({"note": "Blender Cycles CPU option previews (not UE Single Layer Water / translucency); same light and exposure as the 006C / 006D previews; terrain sample material on the 6 sample chunks",
           "options": {"G0": "delivered preview glass", "G1": "opaque faux glass (0.060, 0.085, 0.075), roughness 0.08-0.25 from T_QH_Macro at 40 m", "G2": "translucent: base (0.55, 0.65, 0.60), alpha 0.30, roughness 0.06",
                       "W0": "delivered preview water", "W1": "stand-in: Principled transmission 0.75, IOR 1.33, tint (0.30, 0.40, 0.34), roughness 0.04, ripple 3 m + swell 11 m normals at strength 0.6", "W3": "opaque (0.035, 0.065, 0.065), roughness 0.08"},
           "views": REC}, open(os.path.join(OUT, "render-params.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("GLASS_WATER_DONE", len(REC), flush=True)
