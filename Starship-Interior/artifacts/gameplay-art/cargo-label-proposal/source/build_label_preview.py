# Cargo-label mounting-face PROPOSAL (Claude): preview renders + readability numbers. Opens the K-01 scene (freight-art-v132 ext5
# build, read-only, never saved) with its interior and the scene's Unreal-converted work lights, rebuilds the runtime cargo cases
# from the measured bounds (crate-faces.json; boxes, not the original meshes), loads them the way FWayfarerCargo::Plan does into
# the real berths, puts an ore stack on the lowered freight lift at the mine port (ART-GP-005B assets appended for context), and
# places placeholder labels on the candidate faces:
#   variant A = P1 only (label on the existing dark plate);  variant B = P1 + P2 (aisle-face panel) + P3 (end-face panel).
# Cameras: Codex's Unreal F12 cargo camera (phase 8) plus near / far proposals in the hold and at the port. For every label it
# records whether it is in frame and unoccluded, its distance, its angle to the face normal and the icon height in pixels at 1080p.
# Usage: blender -b scene-after-EXT.blend --python build_label_preview.py -- <crate-faces.json> <labels dir> <005B port .blend>
#        <005B textures dir> <out dir> <data json> <samples> <percent> <view,...|all|none>
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a = sys.argv[sys.argv.index("--") + 1:]
FACES, LBL, PORT, PTEX, OUT, DATA, SAMPLES, PCT, WHICH = a[0], a[1], a[2], a[3], a[4], a[5], int(a[6]), int(a[7]), a[8]
os.makedirs(OUT, exist_ok=True); scn = bpy.context.scene; GZ = -1.655; D = json.load(open(FACES, encoding="utf-8"))
def lin(c): return tuple((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)
MATS = {}
def cmat(k):
    if k not in MATS:
        m = bpy.data.materials.new("PROP_" + k); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; c = D["materials"][k]
        b.inputs["Base Color"].default_value = lin(c["rgb"]) + (1,); b.inputs["Metallic"].default_value = c["metallic"]; b.inputs["Roughness"].default_value = c["roughness"]
        MATS[k] = m
    return MATS[k]
colC = bpy.data.collections.new("PROP_Cases"); scn.collection.children.link(colC)
colA = bpy.data.collections.new("PROP_LabelsA"); scn.collection.children.link(colA)       # P1
colB = bpy.data.collections.new("PROP_LabelsB"); scn.collection.children.link(colB)       # P2 + P3
def case(proto, loc, name):
    bm = bmesh.new(); slots = []
    for p in D["prototypes"][proto]:
        lo, hi = Vector((p["min"][1], p["min"][0], p["min"][2])) / 100, Vector((p["max"][1], p["max"][0], p["max"][2])) / 100   # UE (X,Y,Z) -> B (Y,X,Z)
        if p["slot"] == "cmat_0000": lo -= Vector((.002, .002, 0)); hi += Vector((.002, .002, 0))               # rims 2 mm proud (preview, no z-fight)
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
LMATS = {}
def lmat(path):
    if path not in LMATS:
        m = bpy.data.materials.new("PROP_" + os.path.basename(path)); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .55; LMATS[path] = m
    return LMATS[path]
LABELS = []
def quad(name, centre, n, w, h, path, coll, meta):
    up = Vector((0, 0, 1)); r = (-n).cross(up).normalized()
    c = Vector(centre); P = [c - r * w / 2 - up * h / 2, c + r * w / 2 - up * h / 2, c + r * w / 2 + up * h / 2, c - r * w / 2 + up * h / 2]
    me = bpy.data.meshes.new(name); me.from_pydata([p[:] for p in P], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    me.materials.append(lmat(path)); o = bpy.data.objects.new(name, me); coll.objects.link(o)
    meta.update({"name": name, "corners": [p[:] for p in P], "normal": n[:]}); LABELS.append(meta); return o
def label_case(o, proto, good, units, tag):
    f = D["faces"][proto.replace("_secured", "_loose") if proto.endswith("loose") else proto]; c = f["candidates"]; loc = o.location
    half_w, half_d = f["bodyMax"][1] / 100, f["bodyMax"][0] / 100                                   # Blender half extents: x (case Y), y (case X)
    for s in (1, -1):                                                                                # both aisle faces (+-x) and both end faces (+-y)
        n = Vector((s, 0, 0))
        for k, proud in (("P1_plate", .008 + .0005), ("P2_panel", .0005)):
            r = c[k]; cz = (r["v"][0] + r["v"][1]) / 200; cu = (r["u"][0] + r["u"][1]) / 200
            quad("%s_%s_x%+d" % (tag, k[:2], s), (loc.x + s * (half_w + proud), loc.y + cu, loc.z + cz), n, r["size_cm"][0] / 100, r["size_cm"][1] / 100,
                 os.path.join(LBL, "LBL_%s_%s_%dU.png" % (k[:2], good, units)), colA if k == "P1_plate" else colB, {"candidate": k[:2], "face": "aisle", "good": good, "case": tag})
        n = Vector((0, s, 0)); r = c["P3_end"]; cz = (r["v"][0] + r["v"][1]) / 200
        quad("%s_P3_y%+d" % (tag, s), (loc.x, loc.y + s * (half_d + .0005), loc.z + cz), n, r["size_cm"][0] / 100, r["size_cm"][1] / 100,
             os.path.join(LBL, "LBL_P3_%s_%dU.png" % (good, units)), colB, {"candidate": "P3", "face": "end", "good": good, "case": tag})
KIND = {"food": "supplies", "water": "supplies", "medicine": "medical", "parts": "equipment", "ore": "trade"}
def bay(home_unity, items, upper, tag):
    """items: list of (good, units). Positions per FWayfarerCargo::Plan; Blender offset = (pos.x, pos.z, pos.y); root = (P.X, -P.Z, P.Y)."""
    root = Vector((home_unity[0], -home_unity[2], home_unity[1])); J = 0
    for pid in ("cpart_00002", "cpart_00003", "cpart_00004", "cpart_00005"):                         # bay pallet
        p = next(x for x in D["pallet"] if x["id"] == pid); lo = Vector((p["min"][1], p["min"][0], p["min"][2])) / 100; hi = Vector((p["max"][1], p["max"][0], p["max"][2])) / 100
        bm = bmesh.new(); r = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=hi - lo, verts=r["verts"]); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=r["verts"])
        me = bpy.data.meshes.new(tag + pid); bm.to_mesh(me); bm.free(); me.materials.append(cmat(p["slot"] if p["slot"] in D["materials"] else "cmat_0000"))
        ob = bpy.data.objects.new(tag + pid, me); colC.objects.link(ob); ob.location = root
    for good, units in items:
        large = units == 4; col, level = J % 2, (0 if upper else (J // 2) % 2); row = J // 2 if upper else J // 4
        pos = (0 if large else (col - .5) * .575, .18 + level * .535, -(row - .5) * .525)
        proto = "%s_%s_secured" % (KIND[good], "L4" if large else "S1")
        if proto not in D["prototypes"]: proto = "%s_%s_secured" % ("supplies", "L4" if large else "S1")
        o = case(proto, root + Vector((pos[0], pos[2], pos[1])), "%s_J%d" % (tag, J))
        label_case(o, "equipment_L4_secured" if large else "supplies_S1_secured", good, units, "%s_J%d" % (tag, J)); J += 4 if large else 1
H = [s["unity"] for s in D["layout"]["homes"]]                                                   # slot order: 0 P-fore, 1 S-fore, 2 P-upper, 3 P-aft, 4 S-upper
bay(H[0], [("food", 1), ("water", 1), ("food", 1), ("water", 1), ("medicine", 1), ("parts", 1), ("medicine", 1), ("parts", 1)], False, "B0")
bay(H[1], [("parts", 4), ("parts", 4)], False, "B1")
bay(H[2], [("water", 1), ("food", 1), ("water", 1), ("food", 1)], True, "B2")
bay(H[3], [("ore", 1)] * 8, False, "B3")
bay((6.44, -1.635, 0.0), [("ore", 1)] * 8, False, "LIFT")                                         # carrier on the lowered lift (WayfarerCargo P[1])
# ---- mine port context (ART-GP-005B, read-only append) ----
with bpy.data.libraries.load(PORT, link=False) as (src, dst): dst.collections = ["AGP005B_Assets"]
scn.collection.children.link(dst.collections[0])
for im in bpy.data.images:
    if im.name.startswith("T_AGP005B"): im.filepath = os.path.join(PTEX, im.name if im.name.endswith(".png") else im.name + ".png"); im.reload()
for o in dst.collections[0].objects:
    if o.name.startswith(("SM_AGP005B_Vista",)): o.hide_render = False
# ---- lights / world per view ----
LIGHTS = [o for o in bpy.data.objects if o.type == "LIGHT"]
sun = bpy.data.lights.new("PROP_sun", "SUN"); sun.energy = 4.2; sun.angle = math.radians(2)
so = bpy.data.objects.new("PROP_sun", sun); scn.collection.objects.link(so); so.rotation_euler = (math.radians(52), math.radians(6), math.radians(-128))
w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
def mode(inside):
    so.hide_render = inside
    for l in LIGHTS: l.hide_render = not inside
    bg.inputs[0].default_value = (0, 0, 0, 1) if inside else (.56, .58, .62, 1); bg.inputs[1].default_value = 0 if inside else .9
    scn.view_settings.exposure = .5 if inside else 0
# ---- cameras ----
def ue_to_b(p): return Vector((p[1] / 100, p[0] / 100, p[2] / 100))
def cam(name, eye, tgt=None, hfov=76.0, pitch_yaw=None):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = "HORIZONTAL"; cd.angle = math.radians(hfov); cd.clip_start = .02; cd.clip_end = 3000
    ob = bpy.data.objects.new(name, cd); scn.collection.objects.link(ob); ob.location = Vector(eye)
    if pitch_yaw:
        p, y = (math.radians(v) for v in pitch_yaw); d = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)))
    else: d = Vector(tgt) - Vector(eye)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); return ob
E = .017 + 1.62                                                                                  # hold deck + standing eye
CAMS = {"hold_near": (True, cam("CAM_hold_near", (-.40, -3.77, E), (-1.70, -3.77, .85))),
        "hold_F12": (True, cam("CAM_hold_F12", ue_to_b([-200, 30, 166]), pitch_yaw=(-2.7261769, -176.0995062))),
        "hold_far": (True, cam("CAM_hold_far", (.10, -2.40, E), (-1.70, -5.77, .85))),
        "port_near": (False, cam("CAM_port_near", (8.6, 3.6, GZ + 1.62), (6.44, 0, GZ + .6))),
        "port_far": (False, cam("CAM_port_far", (12.0, 3.5, GZ + 1.62), (6.44, 0, GZ + .6))),
        "port_lane": (False, cam("CAM_port_lane", (16.0, -1.0, GZ + 1.62), (6.44, 0, GZ + .6)))}
# ---- readability: projected icon height at 1920 x 1080, frustum + occlusion ----
ICON_FRAC = {"P1": 4.3 / 5.0, "P2": 8.3 / 9.0, "P3": 11.0 / 20.0}
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1920, 1080, 100
dg = bpy.context.evaluated_depsgraph_get(); READ = {}
for key, (inside, c) in CAMS.items():
    rows = []
    for L in LABELS:
        P = [Vector(p) for p in L["corners"]]; ctr = sum(P, Vector()) / 4; proj = [world_to_camera_view(scn, c, p) for p in P]
        inframe = all(0 <= q.x <= 1 and 0 <= q.y <= 1 and q.z > 0 for q in proj)
        d = ctr - c.location; dist = d.length; ang = math.degrees(math.acos(max(-1, min(1, -d.normalized().dot(Vector(L["normal"]))))))
        if ang >= 89: continue
        hit, loc, nrm, idx, ob, mtx = scn.ray_cast(dg, c.location, d.normalized(), distance=dist + .01)
        visible = inframe and hit and ob is not None and ob.name == L["name"]
        h_px = (max(q.y for q in proj) - min(q.y for q in proj)) * 1080
        rows.append({"label": L["name"], "candidate": L["candidate"], "face": L["face"], "good": L["good"], "inFrame": inframe, "unoccluded": bool(hit and ob is not None and ob.name == L["name"]),
                     "visible": visible, "distance_m": round(dist, 2), "angleToNormal_deg": round(ang, 1), "iconHeight_px1080": round(h_px * ICON_FRAC[L["candidate"]], 1)})
    summ = {}
    for k in ("P1", "P2", "P3"):
        v = sorted(r["iconHeight_px1080"] for r in rows if r["candidate"] == k and r["visible"])
        summ[k] = {"visibleLabels": len(v), "iconPxMin": v[0] if v else None, "iconPxMedian": v[len(v) // 2] if v else None, "iconPxMax": v[-1] if v else None}
    READ[key] = {"camera": {"location": [round(x, 3) for x in c.location], "hfov_deg": 76.0, "inside": inside}, "summary": summ, "labels": rows}
json.dump({"note": "icon height in pixels at 1920x1080 for the candidate placements; 'visible' = fully in frame and the ray from the camera hits the label first",
           "iconFraction": ICON_FRAC, "cameras": READ}, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("READ_OK", json.dumps({k: v["summary"] for k, v in READ.items()}, ensure_ascii=False))
# ---- renders ----
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = SAMPLES; scn.cycles.use_adaptive_sampling = True
scn.cycles.use_denoising = True; scn.cycles.denoiser = "OPENIMAGEDENOISE"; scn.cycles.max_bounces = 6
if hasattr(scn.cycles, "denoising_use_gpu"): scn.cycles.denoising_use_gpu = False
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"
scn.render.image_settings.file_format = "PNG"; scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = 1600, 900, PCT
views = [] if WHICH == "none" else (list(CAMS) if WHICH == "all" else WHICH.split(","))
for key in views:
    inside, c = CAMS[key]; mode(inside); scn.camera = c
    for var in ("A", "B"):
        for o in colB.objects: o.hide_render = var == "A"
        scn.render.filepath = os.path.join(OUT, "LBL_%s_%s.png" % (key, var)); bpy.ops.render.render(write_still=True); print("LBL_RENDER", key, var)
