# MAIN-132 art (Claude). Geometry checks of the v132 sign assemblies in scene-after-B.blend (A and B objects present).
# Read-only (nothing saved). Writes checks.json and a pixel-box file used for the measured-contrast step.
# Usage: blender -b scene-after-B.blend --python check_signs.py -- <Starship-Unreal-Lab> <signs.json> <out dir>
import bpy, json, sys, math
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index("--") + 1:]
LAB, SJ, OUT = a[0], a[1], a[2]
SG = json.load(open(SJ, encoding="utf-8"))
S = json.load(open(LAB + "/SourceData/ship.json", encoding="utf-8"))
B = json.load(open(LAB + "/SourceData/runtime-bindings.json", encoding="utf-8-sig"))
scn = bpy.context.scene; vl = bpy.context.view_layer
signs = {s["name"]: s for s in SG["signs"]}
for n in signs:                                              # every sign visible for ray tests (A and B never overlap B's window)
    o = bpy.data.objects[n]; o.hide_viewport = False
for lc in vl.layer_collection.children:
    if lc.name in ("Labels", "RuntimeText"): lc.exclude = True
def depsgraph(exclude=()):
    for n in signs: bpy.data.objects[n].hide_viewport = n in exclude
    vl.update(); return bpy.context.evaluated_depsgraph_get()
def ray(dg, o, d, dist):
    ok, loc, nor, idx, ob, _ = scn.ray_cast(dg, Vector(o), Vector(d).normalized(), distance=dist)
    return (ob.name, (Vector(loc) - Vector(o)).length) if ok else (None, None)

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0]); import cams; cams.ensure(scn)
R = {"signs": {}}
for name, s in signs.items():
    ob = bpy.data.objects[name]; me = ob.data
    n = Vector(s["front_blender"]); r = Vector(s["right_blender"]); u = n.cross(r).normalized(); c = Vector(s["mountCenter_blender"])  # sign's own up (tilted / flat signs)
    slots = [m.name for m in me.materials]
    ink = [p for p in me.polygons if "Ink" in slots[p.material_index]]
    plate = [p for p in me.polygons if slots[p.material_index] in ("MI_Sign_PlatePetrol", "MI_Sign_PlateDeep")]
    other = [nm for nm in signs if nm != name]
    rec = {}
    # 1. mount support: from 20 mm in front of the nominal mount plane, every sample over the sign footprint must hit
    #    the ship (not open air) and the surface must sit on the nominal plane (flat mount).
    dg_ship = depsgraph(exclude=list(signs))
    V = np.array([v.co[:] for v in me.vertices]); rel = V - np.array(c)
    pu, pv = rel @ np.array(r), rel @ np.array(u)
    dev, miss, objs = [], 0, set()
    for fu in np.linspace(pu.min() + .002, pu.max() - .002, 15):
        for fv in np.linspace(pv.min() + .002, pv.max() - .002, 5):
            p = c + r * float(fu) + u * float(fv)
            hit, d = ray(dg_ship, p + n * .02, -n, .05)
            if hit is None: miss += 1
            else: dev.append(round((.02 - d) * 1000, 2)); objs.add(hit)
    rec["mountSupport"] = {"samples": 75, "missing": miss, "surfaceOffsetFromNominal_mm": [min(dev), max(dev)] if dev else None, "mountObjects": sorted(objs)}
    # 2. coplanarity: every face centroid vs the nearest non-sign surface along its normal (both directions)
    close = 0; dmin = 9
    for p in me.polygons:
        cw = ob.matrix_world @ p.center; nw = p.normal
        for sgn in (1, -1):
            hit, d = ray(dg_ship, cw + nw * sgn * 1e-5, nw * sgn, .01)
            if hit is not None:
                dmin = min(dmin, d)
                if d < .0003: close += 1
    rec["coplanarFacesWithin0.3mm"] = close; rec["nearestShipSurfaceAlongNormals_mm"] = round(dmin * 1000, 2) if dmin < 9 else None
    # 3. normals: ink faces toward the viewer
    rec["inkFacesTowardViewer"] = sum(1 for p in ink if p.normal.dot(n) > .99); rec["inkFaces"] = len(ink)
    # 4. closed plates (non-manifold edges among plate faces)
    from collections import Counter
    ec = Counter()
    for p in plate:
        for e in p.edge_keys: ec[e] += 1
    rec["plateNonManifoldEdges"] = sum(1 for k, v in ec.items() if v != 2)
    # 5. visibility of the ink from eye height (1.65 m) in front, and see-through from behind
    dg = depsgraph(exclude=other)
    pts = [ob.matrix_world @ me.vertices[p.vertices[0]].co for p in ink][::5]
    def frac(eye):
        vis = 0
        for p in pts:
            d = p - eye; ok, loc, nor, idx, hob, _ = scn.ray_cast(dg, eye, d.normalized(), distance=d.length - .0002)
            if not ok or hob.name == name and (Vector(loc) - p).length < .0015: vis += 1
        return round(vis / max(1, len(pts)), 3)
    vis = {}
    hz = Vector((n.x, n.y, 0)).normalized() if abs(n.z) < .7 else -u   # flat (deck/console) signs are read from where their text 'up' points away
    for dist in (1.5, 3.0, 5.0, 8.0):
        e = Vector((c.x, c.y, 1.65)) + Vector((hz.x, hz.y, 0)).normalized() * dist
        vis["front_%.1fm" % dist] = frac(e)
    for cam in ("CAM_UE_phase7_corridor", "CAM_UE_phase8_cargo"):
        vis[cam] = frac(bpy.data.objects[cam].matrix_world.translation)
    vis["seatedPilotEye"] = frac(Vector((0, 7.25, 1.87)))               # WayfarerCharacter::ToggleSeat eye
    behind = (Vector((c.x, c.y, 1.65)) - Vector((hz.x, hz.y, 0)).normalized() * 2.0) if abs(n.z) < .7 else c - n * .5
    vis["fromBehind_2m"] = frac(behind)
    rec["visibleInkFraction"] = vis
    # 6. emission audit
    em = {}
    for m in me.materials:
        nt = m.node_tree
        if "Principled BSDF" in nt.nodes:
            b = nt.nodes["Principled BSDF"]; em[m.name] = round(b.inputs["Emission Strength"].default_value * max(b.inputs["Emission Color"].default_value[:3]), 4)
        else: em[m.name] = "unlit label ink " + str([round(x, 3) for x in nt.nodes["Emission"].inputs["Color"].default_value[:3]])
    rec["materials"] = em
    W = np.array([ob.matrix_world @ v.co for v in me.vertices])
    rec["worldBounds_blender"] = [W.min(axis=0).round(4).tolist(), W.max(axis=0).round(4).tolist()]
    R["signs"][name] = rec
    print("CHECK", name, rec["mountSupport"], rec["coplanarFacesWithin0.3mm"], vis)

# 7. sliding doors: panels move along Blender x from +-0.45 to +-1.40 m (WayfarerMechanisms: Half=0.9)
parts = {p["id"]: p for p in S["parts"]}; by_sid = {p["sourceId"]: p for p in S["parts"] if p.get("sourceId")}
doors = []
for d in B["motion"]["doors"]:
    for pid in d["panels"]:
        root = by_sid[pid]["path"]
        objs = [o for o in bpy.data.objects if o.type == "MESH" and str(o.get("path", "")).startswith(root)]
        if not objs: continue
        Wd = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs])
        lo, hi = Wd.min(axis=0), Wd.max(axis=0)
        sweep_lo, sweep_hi = lo.copy(), hi.copy(); sweep_lo[0] = min(lo[0], lo[0] + (-.95 if lo[0] < 0 else .95)); sweep_hi[0] = max(hi[0], hi[0] + (-.95 if lo[0] < 0 else .95))
        doors.append({"door": d["id"], "panel": pid, "closed": [lo.round(3).tolist(), hi.round(3).tolist()], "sweep": [sweep_lo.round(3).tolist(), sweep_hi.round(3).tolist()]})
R["doors"] = doors
def box_dist(alo, ahi, blo, bhi):
    g = np.maximum(0, np.maximum(np.array(blo) - np.array(ahi), np.array(alo) - np.array(bhi))); return float(np.linalg.norm(g))
for name, rec in R["signs"].items():
    lo, hi = rec["worldBounds_blender"]
    rec["minDistanceToDoorSweep_m"] = round(min(box_dist(lo, hi, *d["sweep"]) for d in doors), 3) if doors else None
# 8. protrusion from the mount: every sign is wall/seat mounted; the capsule radius (32 cm) keeps the camera >= 32 cm
#    from the face, beyond the 10 cm near clip, so no hanging element enters the walking or jump envelope.
for name, rec in R["signs"].items():
    s = signs[name]; ob = bpy.data.objects[name]; n = Vector(s["front_blender"]); c = Vector(s["mountCenter_blender"])
    rec["protrusionFromMount_mm"] = round(max((ob.matrix_world @ v.co - c).dot(n) for v in ob.data.vertices) * 1000, 2)
    rec["lowestPoint_m"] = rec["worldBounds_blender"][0][2]
# 9. pixel boxes of each sign in the evidence cameras (for measured contrast on the renders)
boxes, dists = {}, {}
for cam in [o for o in bpy.data.objects if o.type == "CAMERA"]:
    for name in signs:
        ob = bpy.data.objects[name]; Wv = [ob.matrix_world @ v.co for v in ob.data.vertices][::3]
        P = [world_to_camera_view(scn, cam, w) for w in Wv]
        if any(p.z <= 0 for p in P): continue
        xs = [p.x * 1600 for p in P]; ys = [(1 - p.y) * 900 for p in P]
        if max(xs) < 0 or min(xs) > 1600 or max(ys) < 0 or min(ys) > 900: continue
        boxes.setdefault(cam.name, {})[name] = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]
        dists.setdefault(cam.name, {})[name] = round((cam.matrix_world.translation - Vector(signs[name]["mountCenter_blender"])).length, 2)
R["pixelBoxes"] = boxes; R["cameraDistance_m"] = dists                  # used for the spec's distance-bound contrast floor
json.dump(R, open(OUT + "/checks.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("V132_CHECKS_OK")
