# Cargo-label PROPOSAL v2 (Claude): Cycles (CPU) close-ups of the REAL crate meshes (vertices / polygons from cases-dump.json, i.e. the
# read-only batch_004 / batch_005 import) with the proposed P2 / P3 frames from label-faces.json as outline guides (guide_*.png).
# Everything is built in case-local UE cm under a root that converts UE (left-handed, cm) to Blender (right-handed, m): B = (X, -Y, Z) / 100,
# so left / right in the images is what a UE camera would show. Not a label, not an Unreal capture. Nothing is saved but the PNGs.
# Usage: blender -b --factory-startup --python render_real.py -- <cases-dump.json> <label-faces.json> <crate-faces.json> <guide dir> <out dir>
import bpy, sys, json, os, math
from mathutils import Vector
DUMP, SPEC, FACES, GUIDES, OUT = sys.argv[sys.argv.index("--") + 1:][:5]; os.makedirs(OUT, exist_ok=True)
D = json.load(open(DUMP, encoding="utf-8"))["parts"]; S = json.load(open(SPEC, encoding="utf-8")); MAT = json.load(open(FACES, encoding="utf-8"))["materials"]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(c): return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c)
def principled(name, rgb, metal=0.0, rough=.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(rgb) + (1,); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough; return m
M = {k: principled(k, v["rgb"], v["metallic"], v["roughness"]) for k, v in MAT.items()}
BODY = {"supplies": "cmat_0002", "trade": "cmat_0002", "equipment": "cmat_0005", "medical": "cmat_0006"}
def guide_mat(key):
    m = bpy.data.materials.new("guide_" + key); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .6
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(GUIDES, "guide_%s.png" % key)); nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); return m
G = {k: guide_mat(k) for k in ("P2", "P3")}
root = bpy.data.objects.new("UE_to_Blender", None); root.scale = (.01, -.01, .01); sc.collection.objects.link(root)
def role(V, H):
    xs = [v[0] for v in V]; ys = [v[1] for v in V]; zs = [v[2] for v in V]; sx, sy, sz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    if sz < 4 and sx > 40 and sy > 40: return "cmat_0000"
    if (sz > H - 1 and min(sx, sy) < 4) or min(zs) > H - .5: return "cmat_0004"
    if sz < 6.5 and (sx > 15 or sy > 15): return "cmat_0001"
    return "cmat_0003"
def crate(proto, at):
    parts = [p for p in D.values() if p["sourcePath"].split("/")[1] == proto]
    H = max(v[2] * 100 + p["origin"][2] for p in parts if p["sourcePath"].endswith("/Package00") for v in p["verts"])
    for p in parts:
        V = [tuple(v[i] * 100 + p["origin"][i] + at[i] for i in range(3)) for v in p["verts"]]
        me = bpy.data.meshes.new(p["object"]); me.from_pydata(V, [], p["polys"]); me.update()
        me.materials.append(M[BODY[proto.split("_")[0]]] if p["sourcePath"].endswith("/Package00") else M[role([[v[i] - at[i] for i in range(3)] for v in V], H)])
        for poly in me.polygons: poly.use_smooth = False
        o = bpy.data.objects.new(p["object"], me); o.parent = root; sc.collection.objects.link(o)
    for fname, f in S["prototypes"][proto].items():
        C = [tuple(c[i] + at[i] for i in range(3)) for c in f["labelCorners_cm"]]
        me = bpy.data.meshes.new("frame_%s_%s" % (proto, fname)); me.from_pydata(C, [], [[0, 1, 2, 3]]); me.update()
        uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", (u, v)) for i, (u, v) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
        me.materials.append(G[f["kind"]]); o = bpy.data.objects.new(me.name, me); o.parent = root; sc.collection.objects.link(o)
PLACE = {"supplies_S1_secured": (0, 0, 0), "medical_S1_loose": (600, 0, 0), "equipment_L4_secured": (1200, 0, 0)}
for proto, at in PLACE.items(): crate(proto, at)
fl = bpy.data.meshes.new("floor"); fl.from_pydata([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [], [[0, 1, 2, 3]])
fl.materials.append(principled("floor", (.16, .17, .18), 0, .8)); fo = bpy.data.objects.new("floor", fl); fo.parent = root; sc.collection.objects.link(fo)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (.32, .34, .36, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = .7
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 2.6; sun.angle = math.radians(8); so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(48), 0, math.radians(-35))
def ue2b(p): return Vector((p[0] / 100, -p[1] / 100, p[2] / 100))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 960; sc.render.image_settings.file_format = "PNG"
SHOTS = [("LBL2_S1_secured_3q", "supplies_S1_secured", (115, 160, 120), (0, 0, 24), 38),
         ("LBL2_S1_loose_medical_back3q", "medical_S1_loose", (-115, -160, 120), (0, 0, 24), 38),
         ("LBL2_L4_secured_3q", "equipment_L4_secured", (215, 290, 200), (0, 0, 50), 38),
         ("LBL2_S1_P2_closeup", "supplies_S1_secured", (48, 82, 44), (0, 27, 25), 30)]
for name, proto, cam, tgt, fov in SHOTS:
    at = PLACE[proto]; cd = bpy.data.cameras.new(name); cd.angle = math.radians(fov); co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co)
    co.location = ue2b([cam[i] + at[i] for i in range(3)]); t = bpy.data.objects.new(name + "_t", None); t.location = ue2b([tgt[i] + at[i] for i in range(3)]); sc.collection.objects.link(t)
    c = co.constraints.new("TRACK_TO"); c.target = t; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    sc.camera = co; sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("RENDERED", name)
print("RENDER_OK", len(SHOTS))
