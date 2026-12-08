# ART-GP-002 / 005B formal cargo labels (Claude): Cycles (CPU) previews of the DELIVERED quads and atlas on the real crate meshes.
# Crates: vertices / polygons of the read-only runtime crate import (cargo-label-proposal/v2-real-mesh/work/cases-dump.json).
# Labels: the delivered SM_CargoLabel_P2 / P3 FBX imported once each and placed per MAIN-163 contract (labelCentre_cm, yaw_deg) on all
# four faces, each with its atlas cell from uv-table.json; single-sided (the back face renders transparent, as in the game).
# Runtime text: a separate MOCK layer 1 mm in front of the label (preview_text.py) - not part of the delivery.
# Everything is built in Unreal cm under a root that converts to Blender (B = (X, -Y, Z) / 100), so left / right match a UE camera.
# Usage: blender -b --factory-startup --python render_previews.py -- <cases-dump.json> <crate-faces.json> <contract.json> <uv-table.json>
#        <staging dir> <mock text dir> <out dir> <samples>
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index("--") + 1:]; DUMP, FACES, CONTRACT, UVT, ST, MOCK, OUT, SAMPLES = A[:7] + [int(A[7])]; os.makedirs(OUT, exist_ok=True)
D = json.load(open(DUMP, encoding="utf-8"))["parts"]; MAT = json.load(open(FACES, encoding="utf-8"))["materials"]
C = json.load(open(CONTRACT, encoding="utf-8")); T = json.load(open(UVT, encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(c): return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c)
def principled(name, rgb, metal=0.0, rough=.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(rgb) + (1,); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough; return m
M = {k: principled(k, v["rgb"], v["metallic"], v["roughness"]) for k, v in MAT.items()}
BODY = {"supplies": "cmat_0002", "trade": "cmat_0002", "equipment": "cmat_0005", "medical": "cmat_0006"}
ATLAS = bpy.data.images.load(os.path.join(ST, "textures", T["atlas"])); ATLAS.colorspace_settings.name = "sRGB"
def single_sided(m, shader_out):
    nt = m.node_tree; out = nt.nodes["Material Output"]; geo = nt.nodes.new("ShaderNodeNewGeometry"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(geo.outputs["Backfacing"], mix.inputs[0]); nt.links.new(shader_out, mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
CELLMAT = {}
def cell_mat(key):                                                   # graphic material: atlas cell via UV0 * size + offset (Blender UV, V up)
    if key in CELLMAT: return CELLMAT[key]
    u0, v0, u1, v1 = T["cells"][key]["uv"]; m = bpy.data.materials.new("MI_CargoLabel_Graphic__" + key); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .62; uv = nt.nodes.new("ShaderNodeUVMap"); mp = nt.nodes.new("ShaderNodeMapping"); mp.vector_type = "POINT"
    mp.inputs["Location"].default_value = (u0, 1 - v1, 0); mp.inputs["Scale"].default_value = (u1 - u0, v1 - v0, 1)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = ATLAS; tx.interpolation = "Linear"
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    single_sided(m, b.outputs["BSDF"]); CELLMAT[key] = m; return m
def text_mat(path):
    m = bpy.data.materials.new("MOCK_text__" + os.path.basename(path)); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .6
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs["BSDF"], mix.inputs[2])
    single_sided(m, mix.outputs[0]); return m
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
        o = bpy.data.objects.new(p["object"], me); o.parent = root; sc.collection.objects.link(o)
QUAD = {}
for kind in ("P2", "P3"):                                            # the delivered FBX, imported once (Blender frame = raw FBX frame)
    before = set(bpy.data.objects.keys()); bpy.ops.import_scene.fbx(filepath=os.path.join(ST, "fbx", "SM_CargoLabel_%s.fbx" % kind), axis_forward="-Y", axis_up="Z")
    (o,) = [bpy.data.objects[k] for k in set(bpy.data.objects.keys()) - before if bpy.data.objects[k].type == "MESH"]
    o.hide_render = True; QUAD[kind] = o.data
S_RAW2UE = Matrix.Diagonal((100, -100, 100, 1))                       # raw FBX metres -> UE local cm
def place(mat_ue, mesh, mat, name):
    o = bpy.data.objects.new(name, mesh); sc.collection.objects.link(o); o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = mat_ue; o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = mat; return o
def yawM(deg): return Matrix.Rotation(math.radians(deg), 4, "Z")      # UE yaw (+X toward +Y) on UE coordinates
def labels(proto, at, good, mock):
    for fname, f in C["prototypes"][proto].items():
        kind = f["kind"]; Mf = Matrix.Translation(Vector([f["labelCentre_cm"][i] + at[i] for i in range(3)])) @ yawM(f["yaw_deg"])
        place(Mf @ S_RAW2UE, QUAD[kind], cell_mat("%s.%s" % (kind, good)), "LBL_%s_%s" % (proto, fname))
        if mock:                                                     # mock text quad on the text plane (label + 1 mm), built like the label
            t = f["textSafe"]["labelLocal_cm"]; me = bpy.data.meshes.new("MOCK_%s_%s" % (proto, fname))   # quads: raw FBX frame, (TL, BL, BR, TR)
            P = [(.001, u / 100, v / 100) for u, v in ((t["u"][0], t["v"][1]), (t["u"][0], t["v"][0]), (t["u"][1], t["v"][0]), (t["u"][1], t["v"][1]))]
            me.from_pydata(P, [], [[0, 1, 2, 3]]); me.update(); uvl = me.uv_layers.new()
            for i, uv in enumerate(((0, 1), (0, 0), (1, 0), (1, 1))): uvl.data[i].uv = uv
            me.materials.append(text_mat(os.path.join(MOCK, "mocktext_%s_%s.png" % (kind, mock)))); place(Mf @ S_RAW2UE, me, me.materials[0], "MOCK_%s_%s" % (proto, fname))
SET = [("supplies_S1_secured", (0, 0, 0), "food", "food_S1"), ("medical_S1_loose", (600, 0, 0), "medicine", "medicine_S1"),
       ("equipment_L4_secured", (1200, 0, 0), "parts", "parts_L4"), ("trade_S1_secured", (1800, 0, 0), "neutral", "neutral_S1"),
       ("equipment_S1_secured", (2400, 0, 0), "ore", "ore_S1")]
for proto, at, good, mock in SET: crate(proto, at); labels(proto, at, good, mock)
LONE = (3000, 0, 60)                                                 # the two quads alone: front / back (single-sided) proof
for kind, dy in (("P2", -22), ("P3", 22)):
    place(Matrix.Translation(Vector((LONE[0], LONE[1] + dy, LONE[2]))) @ S_RAW2UE, QUAD[kind], cell_mat("%s.food" % kind), "LONE_" + kind)
fl = bpy.data.meshes.new("floor"); fl.from_pydata([(-3000, -3000, 0), (6000, -3000, 0), (6000, 3000, 0), (-3000, 3000, 0)], [], [[0, 1, 2, 3]])
fl.materials.append(principled("floor", (.16, .17, .18), 0, .8)); fo = bpy.data.objects.new("floor", fl); fo.parent = root; sc.collection.objects.link(fo)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (.32, .34, .36, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = .7
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 2.6; sun.angle = math.radians(8); so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-35))
def ue2b(p): return Vector((p[0] / 100, -p[1] / 100, p[2] / 100))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 960; sc.render.image_settings.file_format = "PNG"
SHOTS = [("PV1_S1_food_3q", (0, 0, 0), (115, 160, 120), (0, 0, 24), 38), ("PV2_S1_medicine_back3q", (600, 0, 0), (-115, -160, 120), (0, 0, 24), 38),
         ("PV3_L4_parts_3q", (1200, 0, 0), (215, 290, 200), (0, 0, 50), 38), ("PV4_S1_neutral_3q", (1800, 0, 0), (115, 160, 120), (0, 0, 24), 38),
         ("PV5_S1_ore_3q", (2400, 0, 0), (-115, 160, 120), (0, 0, 24), 38), ("PV6_P2_closeup", (0, 0, 0), (38, 78, 34), (0, 27, 25.4), 28),
         ("PV7_P3_closeup", (0, 0, 0), (72, 26, 32), (25, 0, 25), 30), ("PV8_quads_front", LONE, (110, 0, 0), (0, 0, 0), 46),
         ("PV9_quads_back", LONE, (-110, 0, 0), (0, 0, 0), 46)]
for name, at, cam, tgt, fov in SHOTS:
    cd = bpy.data.cameras.new(name); cd.angle = math.radians(fov); co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co)
    co.location = ue2b([cam[i] + at[i] for i in range(3)]); t = bpy.data.objects.new(name + "_t", None); t.location = ue2b([tgt[i] + at[i] for i in range(3)]); sc.collection.objects.link(t)
    c = co.constraints.new("TRACK_TO"); c.target = t; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    sc.camera = co; sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("RENDERED", name)
print("PREVIEWS_OK", len(SHOTS))
