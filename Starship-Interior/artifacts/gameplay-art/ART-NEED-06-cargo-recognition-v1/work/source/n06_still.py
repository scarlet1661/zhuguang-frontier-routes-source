# ART-NEED-06 (Claude, MAIN374 contract): the two CPU stills of the study - Codex's Unreal F12 cargo camera (phase 8: UE (-200, 30, 166),
# pitch -2.7261769, yaw -176.0995062, hfov 76) at 1920 x 1080 and 1280 x 720, with the DELIVERED GP-002 graphic labels.
# Scene: the K-01 hold of freight-art-v132 ext5 (read-only, never saved) with its Unreal-converted work lights, exactly as the 10-25
# cargo-label proposal rendered it; crates = the proposal's envelope rebuild (crate-faces.json), loaded per FWayfarerCargo::Plan.
# Labels: P2 (aisle faces) / P3 (end faces) quads from the frozen CargoLabels163 rev 1 mounts (labelCentre_cm, normal, uAxis, vAxis,
# size) 0.1 cm proud, one single-sided material on T_CargoLabel_Atlas_BC, each quad's UVs = its uv-table cell (the in-game
# per-instance cell selection). No runtime text (it is drawn by Codex at run time and is not part of the art).
# Comparison arrangement, not a real manifest: every S1 crate is the same supplies_S1 body so only the label differs (the starboard
# bay keeps the proposal's two equipment_L4 crates); the port-aft bay
# (the one this camera sees) holds ore and parts stacked in the aisle column, plus water / medicine / food / neutral.
# Usage: blender -b scene-after-EXT.blend --python n06_still.py -- <crate-faces.json> <contract.json> <uv-table.json> <atlas png>
#        <out dir> <samples> <data json>
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a = sys.argv[sys.argv.index("--") + 1:]
FACES, CONTRACT, UVT, ATLP, OUT, SAMPLES, DATA = a[0], a[1], a[2], a[3], a[4], int(a[5]), a[6]
os.makedirs(OUT, exist_ok=True); scn = bpy.context.scene
D = json.load(open(FACES, encoding="utf-8")); K = json.load(open(CONTRACT, encoding="utf-8")); T = json.load(open(UVT, encoding="utf-8"))
def lin(c): return tuple((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)
MATS = {}
def cmat(k):
    if k not in MATS:
        m = bpy.data.materials.new("N06_" + k); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; c = D["materials"][k]
        b.inputs["Base Color"].default_value = lin(c["rgb"]) + (1,); b.inputs["Metallic"].default_value = c["metallic"]; b.inputs["Roughness"].default_value = c["roughness"]
        MATS[k] = m
    return MATS[k]
colC = bpy.data.collections.new("N06_Cases"); scn.collection.children.link(colC)
colL = bpy.data.collections.new("N06_Labels"); scn.collection.children.link(colL)
def case(proto, loc, name):                                                    # proposal envelope rebuild (UE local (X,Y,Z) -> Blender (Y,X,Z))
    bm = bmesh.new(); slots = []
    for p in D["prototypes"][proto]:
        lo, hi = Vector((p["min"][1], p["min"][0], p["min"][2])) / 100, Vector((p["max"][1], p["max"][0], p["max"][2])) / 100
        if p["slot"] == "cmat_0000": lo -= Vector((.002, .002, 0)); hi += Vector((.002, .002, 0))
        r = bmesh.ops.create_cube(bm, size=1.0); vs = r["verts"]
        bmesh.ops.scale(bm, vec=hi - lo, verts=vs); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vs)
        if p["slot"] not in slots: slots.append(p["slot"])
        fs = {f for v in vs for f in v.link_faces}
        for f in fs: f.material_index = slots.index(p["slot"])
        if p["part"] == "Package00":
            bmesh.ops.bevel(bm, geom=list({e for f in fs for e in f.edges}), offset=.008, segments=1, affect="EDGES", profile=.5, clamp_overlap=True, material=slots.index(p["slot"]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for s in slots: me.materials.append(cmat(s))
    o = bpy.data.objects.new(name, me); colC.objects.link(o); o.location = loc; return o
ATLAS = bpy.data.images.load(ATLP); ATLAS.colorspace_settings.name = "sRGB"
G = bpy.data.materials.new("MI_CargoLabel_Graphic"); G.use_nodes = True; nt = G.node_tree; b = nt.nodes["Principled BSDF"]
b.inputs["Roughness"].default_value = .62; b.inputs["Metallic"].default_value = 0.0
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = ATLAS; tx.interpolation = "Linear"; tx.extension = "EXTEND"; nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
geo = nt.nodes.new("ShaderNodeNewGeometry"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(geo.outputs["Backfacing"], mix.inputs[0]); nt.links.new(b.outputs["BSDF"], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
UE2B = lambda v: Vector((v[1], v[0], v[2]))                                   # same swap as the crates (cm, before /100)
LABELS = []
def label(o, proto, face, good, tag):
    f = K["prototypes"][proto][face]; kind = f["kind"]; w, h = f["size_cm"]; c = Vector(f["labelCentre_cm"]) + Vector(f["normal"]) * K["graphicOffsetCm"]
    u, v = Vector(f["uAxis"]), Vector(f["vAxis"])
    P = [c - u * w / 2 + v * h / 2, c - u * w / 2 - v * h / 2, c + u * w / 2 - v * h / 2, c + u * w / 2 + v * h / 2]   # TL, BL, BR, TR as seen
    UV0 = [(0, 0), (0, 1), (1, 1), (1, 0)]
    u0, v0, u1, v1 = T["cells"]["%s.%s" % (kind, good)]["uv"]
    me = bpy.data.meshes.new("%s_%s" % (tag, face)); me.from_pydata([(UE2B(p) / 100)[:] for p in P], [], [(0, 1, 2, 3)]); me.update()
    n_b = (UE2B(Vector(f["normal"]))).normalized()
    if me.polygons[0].normal.dot(n_b) < 0: me.flip_normals()
    uvl = me.uv_layers.new(); poly = me.polygons[0]
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index; U, V = UV0[vi]; uvl.data[li].uv = (u0 + U * (u1 - u0), 1 - (v0 + V * (v1 - v0)))
    me.materials.append(G); lo = bpy.data.objects.new("LBL_%s_%s" % (tag, face), me); colL.objects.link(lo); lo.parent = o; lo.location = (0, 0, 0)
    LABELS.append({"name": lo.name, "kind": kind, "face": face, "good": good, "case": tag, "normal_b": n_b[:], "corners": [(UE2B(p) / 100)[:] for p in P]})
def bay(home_unity, goods, upper, tag):
    root = Vector((home_unity[0], -home_unity[2], home_unity[1])); J = 0
    for pid in ("cpart_00002", "cpart_00003", "cpart_00004", "cpart_00005"):
        p = next(x for x in D["pallet"] if x["id"] == pid); lo = Vector((p["min"][1], p["min"][0], p["min"][2])) / 100; hi = Vector((p["max"][1], p["max"][0], p["max"][2])) / 100
        bm = bmesh.new(); r = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=hi - lo, verts=r["verts"]); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=r["verts"])
        me = bpy.data.meshes.new(tag + pid); bm.to_mesh(me); bm.free(); me.materials.append(cmat(p["slot"] if p["slot"] in D["materials"] else "cmat_0000"))
        ob = bpy.data.objects.new(tag + pid, me); colC.objects.link(ob); ob.location = root
    for good, units in goods:
        large = units == 4; col, level = J % 2, (0 if upper else (J // 2) % 2); row = J // 2 if upper else J // 4
        pos = (0 if large else (col - .5) * .575, .18 + level * .535, -(row - .5) * .525)
        proto = "equipment_L4_secured" if large else "supplies_S1_secured"
        o = case(proto, root + Vector((pos[0], pos[2], pos[1])), "%s_J%d" % (tag, J))
        for face in K["prototypes"][proto]: label(o, proto, face, good, "%s_J%d" % (tag, J))
        J += 4 if large else 1
H = [s["unity"] for s in D["layout"]["homes"]]                                  # 0 P-fore, 1 S-fore, 2 P-upper, 3 P-aft, 4 S-upper (proposal order)
bay(H[0], [("food", 1), ("water", 1), ("food", 1), ("water", 1), ("medicine", 1), ("parts", 1), ("medicine", 1), ("parts", 1)], False, "B0")
bay(H[1], [("parts", 4), ("parts", 4)], False, "B1")
bay(H[2], [("water", 1), ("food", 1), ("water", 1), ("food", 1)], True, "B2")
bay(H[3], [("food", 1), ("ore", 1), ("neutral", 1), ("parts", 1), ("food", 1), ("water", 1), ("neutral", 1), ("medicine", 1)], False, "B3")
bpy.context.view_layer.update()
LIGHTS = [o for o in bpy.data.objects if o.type == "LIGHT"]
for l in LIGHTS: l.hide_render = False
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0
scn.view_settings.exposure = .5
def ue_to_b(p): return Vector((p[1] / 100, p[0] / 100, p[2] / 100))
cd = bpy.data.cameras.new("CAM_hold_F12"); cd.sensor_fit = "HORIZONTAL"; cd.angle = math.radians(76.0); cd.clip_start = .02; cd.clip_end = 3000
cam = bpy.data.objects.new("CAM_hold_F12", cd); scn.collection.objects.link(cam); cam.location = ue_to_b([-200, 30, 166])
p_, y_ = math.radians(-2.7261769), math.radians(-176.0995062); d = Vector((math.sin(y_) * math.cos(p_), math.cos(y_) * math.cos(p_), math.sin(p_)))
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); scn.camera = cam
dg = bpy.context.evaluated_depsgraph_get(); rows = []
for res in ((1920, 1080), (1280, 720)):
    scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = res[0], res[1], 100
    for L in LABELS:
        Pw = [L["corners"][i] for i in range(4)]; ob = bpy.data.objects[L["name"]]; M = ob.matrix_world
        P = [M @ Vector(p) for p in Pw]; ctr = sum(P, Vector()) / 4; proj = [world_to_camera_view(scn, cam, p) for p in P]
        inframe = all(0 <= q.x <= 1 and 0 <= q.y <= 1 and q.z > 0 for q in proj); dv = ctr - cam.location
        ang = math.degrees(math.acos(max(-1, min(1, -dv.normalized().dot((M.to_3x3() @ Vector(L["normal_b"])).normalized())))))
        if ang >= 89 or not inframe: continue
        hit, loc, nrm, idx, hob, mtx = scn.ray_cast(dg, cam.location, dv.normalized(), distance=dv.length + .01)
        if not (hit and hob is not None and hob.name == L["name"]): continue
        hpx = (max(q.y for q in proj) - min(q.y for q in proj)) * res[1]; wpx = (max(q.x for q in proj) - min(q.x for q in proj)) * res[0]
        rows.append({"res": res[1], "label": L["name"], "kind": L["kind"], "good": L["good"], "distance_m": round(dv.length, 2), "angle_deg": round(ang, 1),
                     "labelPx": [round(wpx, 1), round(hpx, 1)], "screenCentre": [round(sum(q.x for q in proj) / 4 * res[0]), round((1 - sum(q.y for q in proj) / 4) * res[1])]})
json.dump({"note": "labels fully in frame and hit first by the camera ray; labelPx = projected bounding size of the whole label", "labels": rows},
          open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("N06_VISIBLE", json.dumps([(r["res"], r["label"], r["good"], r["labelPx"]) for r in rows]))
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = SAMPLES; scn.cycles.use_adaptive_sampling = True
scn.cycles.use_denoising = True; scn.cycles.denoiser = "OPENIMAGEDENOISE"; scn.cycles.max_bounces = 6
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = False
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"; scn.render.image_settings.file_format = "PNG"
for res in ((1920, 1080), (1280, 720)) if SAMPLES > 0 else ((480, 270),):     # samples 0 = layout probe: one 8-sample 480 x 270 frame
    if SAMPLES <= 0: scn.cycles.samples = 8
    scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = res[0], res[1], 100
    scn.render.filepath = os.path.join(OUT, "N06_hold_F12_%d.png" % res[1]); bpy.ops.render.render(write_still=True); print("N06_RENDER", res)
print("N06_STILLS_OK" if SAMPLES > 0 else "N06_PROBE_OK")
