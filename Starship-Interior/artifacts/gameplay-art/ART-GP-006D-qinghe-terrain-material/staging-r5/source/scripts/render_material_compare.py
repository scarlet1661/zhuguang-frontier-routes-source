# ART-GP-006D (Claude, MAIN-180): CPU (Cycles, CPU device) before / after previews of the terrain material SAMPLE under the SAME light,
# world and exposure as the 006C previews. Opens the delivered 005-fix port .blend read-only (never saved), hides VistaGround / VistaHills,
# appends the LOD0 collections of staging-near-r2 and staging-far (read-only) and the sample material from this pack's .blend.
# The sample is tried on a SMALL area only - the 4 near chunks and the 2 far chunks holding the river reach (r4c2, r4c3); every other chunk
# keeps the current preview material. "old" = the delivered preview material (vertex-colour tint), "new" = M_QH_TerrainSample.
# Views: close-up (riser / wet bank), walking distance (eye 1.6 m over the ground), approach (0, -430, 150), two orthographic top views
# for tiling (120 m / 600 m wide) and a far oblique (~2 km) for far-distance noise; plus the swatch in its own scene.
# Camera / film / colour management / world / light values are read back after every render into <out>/render-params.json.
# Blender previews only - not Unreal frames. Usage: blender -b <005 port .blend> --python render_material_compare.py -- <006C batch dir> <006D staging> <out dir>
import bpy, sys, os, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; QH, ST, OUT = [os.path.abspath(p) for p in A[:3]]; os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
for o in scn.objects:
    if o.name.startswith(("SM_AGP005_VistaGround", "SM_AGP005_VistaHills")): o.hide_render = True; o.hide_viewport = True
for pk in ("staging-near-r2", "staging-far"):
    with bpy.data.libraries.load(os.path.join(QH, pk, "source", "ART-GP-006C_qinghe.blend"), link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith("LOD0")]
    for c in dst.collections: scn.collection.children.link(c)
with bpy.data.libraries.load(os.path.join(ST, "source", "ART-GP-006D_terrain_material.blend"), link=False) as (src, dst): dst.materials = ["M_QH_TerrainSample"]; dst.objects = ["SM_QH_MaterialSwatch"]
NEW = bpy.data.materials["M_QH_TerrainSample"]
for im in bpy.data.images:
    if im.name.startswith("T_QH_"): im.filepath = os.path.join(ST, "textures", os.path.basename(im.filepath.replace("//", ""))); im.reload()
SAMPLE = {"SM_AGP006_Qinghe_Terrain_%s_LOD0" % c for c in ("r2c2", "r2c3", "r3c2", "r3c3", "r4c2", "r4c3")}
SOBJ = [o for o in scn.objects if o.name in SAMPLE]; assert len(SOBJ) == 6, [o.name for o in SOBJ]
OLD = {o.name: o.data.materials[0] for o in SOBJ}
def use(mode):
    for o in SOBJ: o.data.materials[0] = NEW if mode == "new" else OLD[o.name]
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = 48; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1600, 900; scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"; scn.view_settings.exposure = 0.0; scn.render.film_transparent = False
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (.55, .62, .70, 1); bg.inputs[1].default_value = .9
sd = bpy.data.lights.new("Sun006C", "SUN"); sd.energy = 3.2; sun = bpy.data.objects.new("Sun006C", sd); scn.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(35))
cam_d = bpy.data.cameras.new("Cam006D"); cam = bpy.data.objects.new("Cam006D", cam_d); scn.collection.objects.link(cam); scn.camera = cam; cam_d.clip_end = 30000
def gz(x, y):
    hit, loc, *_ = scn.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 6000.0)), Vector((0, 0, -1))); assert hit, (x, y); return round(loc.z, 3)
def pol(az, r): return math.cos(math.radians(az)) * r, math.sin(math.radians(az)) * r
REC = []
def shoot(sc, name, loc, tgt, fov=None, ortho=None):
    c = sc.camera; cd = c.data; c.location = loc
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho; c.rotation_euler = (0, 0, 0)
    else: cd.type = "PERSP"; cd.angle = math.radians(fov); c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True, scene=sc.name); print("RENDER", name)
    vs = sc.view_settings; wb = sc.world.node_tree.nodes.get("Background")
    REC.append({"file": name + ".png", "scene": sc.name, "cameraSiteM": [round(v, 3) for v in loc], "targetSiteM": [round(v, 3) for v in tgt] if tgt else None, "projection": cd.type,
                "horizontalFovDeg": fov, "orthoWidthM": ortho, "resolution": [sc.render.resolution_x, sc.render.resolution_y], "engine": sc.render.engine, "device": sc.cycles.device,
                "samples": sc.cycles.samples, "denoise": sc.cycles.use_denoising, "viewTransform": vs.view_transform, "look": vs.look, "exposure": vs.exposure, "gamma": vs.gamma,
                "world": {"colour": list(wb.inputs[0].default_value), "strength": wb.inputs[1].default_value},
                "lights": [{"name": o.name, "energy": o.data.energy, "colour": list(o.data.color), "rotationEulerDeg": [round(math.degrees(v), 3) for v in o.rotation_euler], "angleDeg": round(math.degrees(o.data.angle), 4)}
                           for o in sc.objects if o.type == "LIGHT" and o.data.type == "SUN"]})
# (first comparison: the wet close-up stood 16 m from the river and showed mostly water; the terrace walk view from the plain showed the
#  fields only as a thin far band - the wet close-up now faces away from the river, the walk view stands on terrace 1 looking along the fields)
cx, cy = pol(213, 286); tx, ty = pol(211, 303); wx, wy = pol(200, 340); vx, vy = pol(168, 430)
VIEWS = [("close_riser", (cx, cy, gz(cx, cy) + 1.6), (tx, ty, gz(tx, ty) + .5), 60, None),
         ("close_wet", (975.0, -40.0, gz(975.0, -40.0) + 1.6), (962.0, -52.0, gz(962.0, -52.0)), 60, None),
         ("walk_terraces", (wx, wy, gz(wx, wy) + 1.6), (vx, vy, gz(vx, vy) + 2), 62, None),
         ("walk_river", (880.0, -120.0, gz(880.0, -120.0) + 1.6), (1080.0, 60.0, gz(1080.0, 60.0) + 2), 62, None),
         ("approach", (0.0, -430.0, 150.0), (0.0, 0.0, 0.0), 55, None),
         ("top_120m", (-245.0, -165.0, 600.0), None, None, 120.0), ("top_600m", (-380.0, 230.0, 900.0), None, None, 600.0),
         ("far_oblique", (1600.0, -1400.0, 700.0), (150.0, 100.0, -20.0), 45, None)]
for name, loc, tgt, fov, orth in VIEWS:
    for mode in ("old", "new"): use(mode); shoot(scn, "%s_%s" % (name, mode), loc, tgt, fov, orth)
use("old")
# ------------------------------------------------------------------ the swatch in its own scene, same sun / world / exposure
ss = bpy.data.scenes.new("Swatch"); ss.world = w; sw = bpy.data.objects["SM_QH_MaterialSwatch"]; ss.collection.objects.link(sw)
s2 = bpy.data.objects.new("Sun006C_sw", sd); ss.collection.objects.link(s2); s2.rotation_euler = sun.rotation_euler
c2 = bpy.data.objects.new("Cam006D_sw", bpy.data.cameras.new("Cam006D_sw")); ss.collection.objects.link(c2); ss.camera = c2
ss.render.engine = "CYCLES"; ss.cycles.device = "CPU"; ss.cycles.samples = 48; ss.cycles.use_denoising = True; ss.render.resolution_x, ss.render.resolution_y = 1600, 900
ss.view_settings.view_transform = "AgX"; ss.view_settings.look = "AgX - Medium High Contrast"; ss.view_settings.exposure = 0.0; ss.render.image_settings.file_format = "PNG"
gnd = bpy.data.meshes.new("SwatchGround"); gnd.from_pydata([(-200, -200, -.02), (200, -200, -.02), (200, 200, -.02), (-200, 200, -.02)], [], [(0, 1, 2, 3)])
gm = bpy.data.materials.new("SwatchGroundGrey"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.18, .18, .18, 1); gnd.materials.append(gm)
ss.collection.objects.link(bpy.data.objects.new("SwatchGround", gnd))
oldsw = bpy.data.materials["MI_AGP006_QingheTerrain"]
for mode, mat in (("old", oldsw), ("new", NEW)):
    sw.data.materials[0] = mat; shoot(ss, "swatch_%s" % mode, (0.0, -30.0, 30.0), (0.0, 2.0, 0.0), 62, None)   # higher than the first try (open berm edge)
json.dump({"note": "values read from the live scenes right after each render; Blender Cycles CPU previews, not Unreal frames",
           "sampleArea": sorted(SAMPLE), "sampleAreaNote": "the new material is assigned only to these 6 chunks for the preview session (not saved); all other chunks keep the delivered preview material",
           "scene": "ART-GP-005-fix port .blend opened read-only + staging-near-r2 / staging-far LOD0 collections (read-only); SM_AGP005_VistaGround / VistaHills hidden", "views": REC},
          open(os.path.join(OUT, "render-params.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RENDER_DONE", len(REC))
