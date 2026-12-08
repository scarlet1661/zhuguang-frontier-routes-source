# ART-GP-007-P1 interceptor greybox v1 (Claude, MAIN220): Blender build of the 12 m component greybox, FBX export and the assembly /
# marker / collision-proposal data.  Shells come from g007_geom.py; the whole closed-pose AABB is centred on the assembly origin.
# Scene in native cm (unit scale 0.01) like the accepted engineer r2 export: FBX UnitScaleFactor 1, file values cm, UE = file x (1, -1, 1).
# Each component FBX holds one mesh exported at the scene origin with vertices relative to its pivot (hinge for moving parts, AABB centre
# rounded to 1 cm otherwise); assembly.json gives the translation that rebuilds the craft (rotation 0, scale 1 in the closed pose).
# Only the weapon housing uses booleans (exact solver: bay and two barrel ports cut from the closed housing).  CPU only, no render.
# Usage: blender --background --factory-startup --python g007_build.py -- <source dir> <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]; SRC, OUT = argv[0], argv[1]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import g007_geom as G
for d in ("fbx", "data", "blend"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
SC = bpy.context.scene; UN = SC.unit_settings; UN.system = 'METRIC'; UN.scale_length = 0.01; UN.length_unit = 'CENTIMETERS'
IDS = ["hull", "drive_l", "drive_r", "drive_main", "sensor", "power", "cooling_l", "cooling_r", "weapon_body", "weapon_barrels", "weapon_door_l", "weapon_door_r"]
ROLES = ("hull", "metal", "dark"); RGB = {"hull": (0.62, 0.60, 0.56), "metal": (0.36, 0.36, 0.37), "dark": (0.07, 0.07, 0.08)}
MATS = []
for r in ROLES:
    m = bpy.data.materials.new("M_GP007_Grey_" + r.capitalize()); m.diffuse_color = (*RGB[r], 1.0); m.use_backface_culling = True
    if m.node_tree is None: m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if b: b.inputs["Base Color"].default_value = (*RGB[r], 1.0); b.inputs["Roughness"].default_value = 0.7; b.inputs["Metallic"].default_value = 0.0
    MATS.append(m)
C, MK, HG = G.build()
def shells_of(cid): s = C[cid]; return s if isinstance(s, list) else [s["base"]] + s["extra"]
ALL = np.vstack([np.array(s.V) for cid in IDS for s in shells_of(cid)]); CEN = (ALL.min(0) + ALL.max(0)) / 2.0     # closed-pose AABB centre (raw frame)
def ue(p): return np.array([p[0], -p[1], p[2]], float)
def cen(V): return np.asarray(V, float) - CEN
PIV = {}
for cid in IDS:
    if cid in HG: PIV[cid] = ue(np.round(ue(cen([HG[cid]["point"]])[0]), 2))
    else: Vc = np.vstack([cen(s.V) for s in shells_of(cid)]); PIV[cid] = ue(np.round(ue((Vc.min(0) + Vc.max(0)) / 2.0), 0))
def make_obj(name, shells, pivot, link=True):
    V, F, M = [], [], []
    for s in shells:
        o = len(V); V += [tuple(p) for p in cen(s.V) - pivot]; F += [tuple(i + o for i in f) for f in s.F]; M += [ROLES.index(r) for r in s.M]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    for m in MATS: me.materials.append(m)
    me.polygons.foreach_set("material_index", M); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(pivot)
    if link: SC.collection.objects.link(ob)
    return ob
REP = {"generator": "g007_build.py", "scaleCmPerConceptMetre": G.S, "assemblyCentreRawCm": CEN.tolist(), "components": {}, "boolean": {}}
OBJ = {}
for cid in IDS:
    name = "SM_GP007_" + cid
    if cid != "weapon_body": OBJ[cid] = make_obj(name, shells_of(cid), PIV[cid]); continue
    W = C[cid]; ob = make_obj(name, [W["base"]], PIV[cid]); cut = []; mode = "INDEX"
    for k, cs in enumerate(W["cutters"]):
        co = make_obj("CUT_" + cs.name, [cs], PIV[cid]); co.hide_render = True; co.display_type = 'WIRE'; cut.append(co)
        md = ob.modifiers.new("cut_%d" % k, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = co; md.solver = 'EXACT'
        if hasattr(md, "material_mode"): md.material_mode = 'TRANSFER'; mode = "TRANSFER"
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); old = ob.data
    ob.modifiers.clear(); ob.data = me2; bpy.data.meshes.remove(old); me2.name = name
    for co in cut: m = co.data; bpy.data.objects.remove(co, do_unlink=True); bpy.data.meshes.remove(m)
    bm = bmesh.new(); bm.from_mesh(me2)
    for s in W["extra"]:
        vs = [bm.verts.new(tuple(p)) for p in cen(s.V) - PIV[cid]]
        for f, r in zip(s.F, s.M): bm.faces.new([vs[i] for i in f]).material_index = ROLES.index(r)
    bm.to_mesh(me2); bm.free(); me2.update(); OBJ[cid] = ob
    REP["boolean"] = {"solver": "EXACT", "materialMode": mode, "cutters": [c.name for c in W["cutters"]], "polygonsBefore": len(W["base"].F),
                      "polygonsAfter": len(me2.polygons), "verticesAfter": len(me2.vertices)}
for cid, ob in OBJ.items():                                  # box UVs in assembly metres, smooth faces with sharp edges above 35 degrees
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); uv = bm.loops.layers.uv.new("UVMap"); piv = Vector(PIV[cid])
    for f in bm.faces:
        n = f.normal; a = (abs(n.x), abs(n.y), abs(n.z)); ax = a.index(max(a)); f.smooth = True
        for lp in f.loops:
            w = lp.vert.co + piv; p = [(w.y, w.z), (w.x, w.z), (w.x, w.y)][ax]; lp[uv].uv = (p[0] / 100.0, p[1] / 100.0)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(math.pi) < math.radians(35.0)
    bm.to_mesh(me); bm.free(); me.update()
bpy.context.view_layer.update()
DES = {}                                                     # design world vertices (Blender frame, float64 = float32 local + pivot) for the checks
for cid, ob in OBJ.items():
    me = ob.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    ls = np.zeros(len(me.polygons), np.int64); lt = np.zeros(len(me.polygons), np.int64); lv = np.zeros(len(me.loops), np.int64); mi = np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); me.loops.foreach_get("vertex_index", lv); me.polygons.foreach_get("material_index", mi)
    DES[cid + "_V"] = co.reshape(-1, 3).astype(np.float64) + PIV[cid]; DES[cid + "_loopStart"] = ls; DES[cid + "_loopTotal"] = lt; DES[cid + "_loopVert"] = lv; DES[cid + "_mat"] = mi
    DES[cid + "_pivot"] = PIV[cid]
    REP["components"][cid] = {"vertices": len(me.vertices), "polygons": len(me.polygons), "trianglesFromPolygons": int((lt - 2).sum()),
                              "materials": {ROLES[k]: int((mi == k).sum()) for k in range(3)}}
np.savez(os.path.join(OUT, "data", "design.npz"), **DES)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0     # native-cm scene: UnitScaleFactor exactly 1 (as g006_export.py r2)
def export(ob, path):
    loc = ob.location.copy(); ob.location = (0, 0, 0); bpy.context.view_layer.update()
    for x in SC.objects: x.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, use_active_collection=False, object_types={'MESH'}, global_scale=1.0, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
                             use_mesh_modifiers=False, mesh_smooth_type='EDGE', use_tspace=False, use_triangles=True, use_custom_props=False,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
    ob.location = loc; bpy.context.view_layer.update()
for cid in IDS: export(OBJ[cid], os.path.join(OUT, "fbx", "SM_GP007_%s.fbx" % cid))
# ---------------------------------------------------------------- data (UE cm, +X forward, +Y right, +Z up; assembly origin = closed-pose AABB centre)
def r4(v): return [round(float(x), 4) + 0.0 for x in v]          # + 0.0 turns -0.0 into 0.0
def vue(cid): return np.array([ue(p) for p in DES[cid + "_V"]])
def shells_ue(cid):                                          # per-shell vertex arrays (UE) from polygon connectivity
    V = vue(cid); ls, lt, lv = DES[cid + "_loopStart"], DES[cid + "_loopTotal"], DES[cid + "_loopVert"]; par = list(range(len(V)))
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for s, t in zip(ls, lt):
        vs = lv[s:s + t]
        for v in vs[1:]: a, b = fd(int(vs[0])), fd(int(v)); par[a] = b
    lab = np.array([fd(i) for i in range(len(V))]); return [V[lab == u] for u in np.unique(lab)]
AS = {"schema": "gp007-assembly/1", "id": "ART-GP-007-P1", "status": "prototype greybox; transforms reconstruct the closed pose; not engine-verified",
      "coordinates": {"unit": "cm", "forward": "+X", "right": "+Y", "up": "+Z", "assemblyOrigin": "centre of the closed-pose whole-craft AABB", "importScale": 1,
                      "fbx": "UnitScaleFactor 1, file values cm, file axes -Y forward / Z up as exported by Blender; UE = file x (1, -1, 1); every model node at identity",
                      "sides": "_l = port (-Y), _r = starboard (+Y)"},
      "scale": {"lengthCm": 1200, "fromConceptMetresToCm": G.S, "conceptFrozenSource": "ART-GP-007-interceptor-concept/staging/source/gp007_common.py interceptor()"},
      "materials": {"M_GP007_Grey_Hull": "hull plate (light warm grey)", "M_GP007_Grey_Metal": "machinery / drives / radiators / barrels (mid grey)",
                    "M_GP007_Grey_Dark": "recesses: nozzle walls and throats, bay and port walls, canopy glazing, barrel bores"},
      "components": {}}
CONTENT = {"hull": "one continuous loft nose->aft bulkhead + canopy (glazing position, dark) + pylon_l + pylon_r; pylons are integrated load structure carrying the drive pods",
           "drive_l": "port outrigger drive pod: intake cap, pod body and nozzle in one continuous shell", "drive_r": "starboard outrigger drive pod (mirror of drive_l)",
           "drive_main": "aft main drive module with nozzle; front neck plugs into the hull aft bulkhead", "sensor": "dorsal swept sensor fin",
           "power": "dorsal reactor hump fairing", "cooling_l": "two port radiator plates standing in pylon_l", "cooling_r": "two starboard radiator plates standing in pylon_r",
           "weapon_body": "chin gun housing with the bay cavity, two barrel ports and the carriage slide rail", "weapon_barrels": "carriage block and two barrels (one moving part)",
           "weapon_door_l": "port bay door (floor plate, hinged on its outboard edge)", "weapon_door_r": "starboard bay door"}
PARENT = {"hull": None, "drive_l": "hull", "drive_r": "hull", "drive_main": "hull", "sensor": "hull", "power": "hull", "cooling_l": "hull", "cooling_r": "hull",
          "weapon_body": "hull", "weapon_barrels": "weapon_body", "weapon_door_l": "weapon_body", "weapon_door_r": "weapon_body"}
JOINT = {"hull": "canopy embedded 3.5 cm and pylon roots 6.9 cm in the hull loft",
         "drive_l": "pylon_l tip passes 6.9 cm into the pod's inboard face (embedded, no coplanar contact)", "drive_r": "pylon_r tip passes 6.9 cm into the pod",
         "drive_main": "neck (4 cm inset) plugs 8 cm through the hull aft bulkhead; 1.5 cm functional groove between hull and module",
         "sensor": "fin root 4.1 cm below the hull top; fin leading root stands 3.5 cm clear of the reactor hump", "power": "hump base at least 6 cm inside the hull top and chamfers",
         "cooling_l": "plates stand 4.8 cm into pylon_l", "cooling_r": "plates stand 4.8 cm into pylon_r",
         "weapon_body": "housing top runs 6.9 cm inside the hull underside along its whole length (fixes the concept's open gap under the forebody)",
         "weapon_barrels": "carriage engaged 1.4 cm in the slide rail; barrels pass the ports with 0.97 cm radial clearance (12-gons in phase)",
         "weapon_door_l": "hinged on the bay's port edge; 0.5 cm gaps to the bay walls, 0.25 cm to the centreline, outer face 0.5 cm above the bay floor",
         "weapon_door_r": "hinged on the bay's starboard edge; gaps as weapon_door_l"}
for cid in IDS:
    V = vue(cid); AS["components"][cid] = {"fbx": "fbx/SM_GP007_%s.fbx" % cid, "mesh": "SM_GP007_" + cid, "content": CONTENT[cid], "attachedTo": PARENT[cid], "joint": JOINT[cid],
        "pivot": "hinge" if cid in ("weapon_door_l", "weapon_door_r") else ("slide reference (carriage centre)" if cid == "weapon_barrels" else "component AABB centre rounded to 1 cm"),
        "localTransform": {"translationCm": r4(ue(PIV[cid])), "rotationDeg": [0.0, 0.0, 0.0], "scale": [1.0, 1.0, 1.0]},
        "aabbCm": {"min": r4(V.min(0)), "max": r4(V.max(0))}, "triangles": REP["components"][cid]["trianglesFromPolygons"], "shells": len(shells_ue(cid)),
        "materials": [MATS[k].name for k in range(3) if REP["components"][cid]["materials"][ROLES[k]] > 0]}
def rot_x(p, piv, ang):                                       # Blender frame rotation about +X through piv
    c, s = math.cos(ang), math.sin(ang); d = np.asarray(p, float) - piv; return piv + np.array([d[0], c * d[1] - s * d[2], s * d[1] + c * d[2]])
HJ = {}
for cid in ("weapon_door_l", "weapon_door_r"):
    h = HG[cid]; piv = PIV[cid]; fe = cen([h["freeEdge"]])[0]; W = vue(cid)
    HJ[cid] = {"component": cid, "type": "revolute", "pointCm": r4(ue(piv)), "localPointCm": [0.0, 0.0, 0.0], "axis": [1.0, 0.0, 0.0], "rangeDeg": [0.0, 90.0],
               "openSense": "positive opening angle swings the inboard free edge down (-Z); at 90 deg the door hangs vertically just inboard of its hinge",
               "freeEdgeMidClosedCm": r4(ue(fe)), "freeEdgeMidOpen90Cm": r4(ue(rot_x(fe, piv, h["blenderSign"] * math.pi / 2))),
               "blenderSource": "right-handed rotation about +X by %+d x angle in the Blender frame (Y = port)" % h["blenderSign"], "status": "proposal; sweep, limits and clearance not certified"}
h = HG["weapon_barrels"]; HJ["weapon_barrels"] = {"component": "weapon_barrels", "type": "prismatic", "pointCm": r4(ue(PIV["weapon_barrels"])), "axis": [1.0, 0.0, 0.0],
    "rangeCm": [0.0, round(G.TRAVEL, 4)], "note": "candidate slide out of the barrel ports to the concept's deployed muzzle station; carriage keeps 10.8 cm to the bay front wall at full travel",
    "status": "proposal; not certified"}
AS["hinges"] = HJ
M = {"schema": "gp007-markers/1", "status": "JSON transforms only; no engine sockets; candidate positions for later code", "coordinates": "assembly cm, UE axes (+X forward, +Y right, +Z up)", "markers": {}}
for k, (cid, p, f, note) in MK.items():
    pc = cen([p])[0]; d = ue(np.array(f, float)); d /= np.linalg.norm(d)
    M["markers"][k] = {"component": cid, "positionCm": r4(ue(pc)), "forward": r4(d), "forwardNormalized": True, "localToComponentCm": r4(ue(pc) - ue(PIV[cid])), "note": note}
    if k.startswith("muzzle"): M["markers"][k]["deployedCandidateCm"] = r4(ue(pc) + G.TRAVEL * d)
M["hinges"] = HJ
def aabb_box(bid, P, comps, kind, note=""):
    mn, mx = P.min(0), P.max(0); return {"id": bid, "covers": comps, "kind": kind, "centreCm": r4((mn + mx) / 2), "halfExtentCm": r4((mx - mn) / 2),
                                        "axes": {"x": [1.0, 0.0, 0.0], "y": [0.0, 1.0, 0.0], "z": [0.0, 0.0, 1.0]}, "rotationQuatXYZW": [0.0, 0.0, 0.0, 1.0], "note": note}
def hull2(P):
    P = sorted(set(map(tuple, np.round(P, 6)))); lo, up = [], []
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])
def quat(R):                                                  # rotation matrix with the box axes as columns -> (x, y, z, w)
    t = np.trace(R)
    if t > 0: s = math.sqrt(t + 1.0) * 2; return [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, .25 * s]
    i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(1.0 + R[i, i] - R[j, j] - R[k, k]) * 2; q = [0.0, 0.0, 0.0, 0.0]
    q[i] = .25 * s; q[j] = (R[j, i] + R[i, j]) / s; q[k] = (R[k, i] + R[i, k]) / s; q[3] = (R[k, j] - R[j, k]) / s; return q
def obb_box(bid, P, comps, kind, plane, note=""):              # minimum-area rectangle in one plane x the remaining axis range
    a, b = {"xy": (0, 1), "xz": (0, 2)}[plane]; o = 3 - a - b; Q = hull2(P[:, [a, b]]); best = None
    for i in range(len(Q)):
        t = Q[(i + 1) % len(Q)] - Q[i]; t = t / np.linalg.norm(t); n = np.array([-t[1], t[0]]); u, v = Q @ t, Q @ n; ar = (u.max() - u.min()) * (v.max() - v.min())
        if best is None or ar < best[0]: best = (ar, t, n, (u.max() + u.min()) / 2, (v.max() + v.min()) / 2, (u.max() - u.min()) / 2, (v.max() - v.min()) / 2)
    _, t, n, uc, vc, hu, hv = best; e1, e2, e3 = np.zeros(3), np.zeros(3), np.zeros(3); e1[[a, b]] = t; e2[[a, b]] = n; e3[o] = 1.0
    if e1[0] < 0: e1 = -e1
    R = np.column_stack([e1, e2, e3])
    if np.linalg.det(R) < 0: e2 = -e2; R = np.column_stack([e1, e2, e3])
    c3 = np.zeros(3); c3[[a, b]] = uc * t + vc * n; c3[o] = (P[:, o].max() + P[:, o].min()) / 2
    ext =np.array([abs((P - c3) @ e).max() for e in (e1, e2, e3)])
    return {"id": bid, "covers": comps, "kind": kind, "centreCm": r4(c3), "halfExtentCm": r4(ext), "axes": {"x": r4(e1), "y": r4(e2), "z": r4(e3)},
            "rotationQuatXYZW": r4(quat(R)), "note": note}
HB = vue("hull"); SH = shells_ue("hull")
def sh_with(shs, test): return [s for s in shs if test(s)][0]
body = sh_with(SH, lambda s: len(s) == 40); canopy = sh_with(SH, lambda s: len(s) == 8)
pyl = sorted([s for s in SH if len(s) == 16], key=lambda s: s[:, 1].mean())
X = lambda yc: G.S * yc - CEN[0]
mid = body[(body[:, 0] <= X(3.0) + .01)]; fore = body[(body[:, 0] >= X(3.0) - .01) & (body[:, 0] <= X(5.5) + .01)]; nose = body[body[:, 0] >= X(5.5) - .01]   # ring stations (float32 local + pivot)
CO = {"schema": "gp007-collision-proposal/1", "status": "simplified box proposal for Codex; NOT engine collision, no UCX, no physics asset, nothing certified",
      "coordinates": "assembly cm, UE axes; box = centre + halfExtent along its axes (columns of the rotation); quaternion maps box-local to assembly",
      "boxes": [aabb_box("body_mid", mid, ["hull"], "primary", "constant-section fuselage from the aft bulkhead to the forebody station"),
                aabb_box("body_fore", fore, ["hull"], "primary", "forebody taper; over-covers the chamfers"),
                aabb_box("body_nose", nose, ["hull"], "primary", "nose taper; coarse"),
                aabb_box("drive_main", vue("drive_main"), ["drive_main"], "primary", "includes the 8 cm neck inside the hull"),
                aabb_box("drive_l", vue("drive_l"), ["drive_l"], "primary"), aabb_box("drive_r", vue("drive_r"), ["drive_r"], "primary"),
                aabb_box("weapon_body", vue("weapon_body"), ["weapon_body", "weapon_barrels", "weapon_door_l", "weapon_door_r"], "primary",
                         "closed pose: doors and barrels lie inside the housing box; open pose needs its own volumes"),
                aabb_box("canopy", canopy, ["hull"], "detail"),
                obb_box("pylon_l", pyl[0], ["hull"], "detail", "xy", "swept pylon, oriented in plan"), obb_box("pylon_r", pyl[1], ["hull"], "detail", "xy", "swept pylon, oriented in plan"),
                aabb_box("power", vue("power"), ["power"], "detail"), obb_box("sensor", vue("sensor"), ["sensor"], "detail", "xz", "swept fin, oriented in side view")]}
for cid in ("cooling_l", "cooling_r"):
    for s in sorted(shells_ue(cid), key=lambda s: abs(s[:, 1].mean())): CO["boxes"].append(aabb_box("%s_%s" % (cid, "inner" if abs(s[:, 1].mean()) < 170 else "outer"), s, [cid], "detail"))
json.dump(AS, open(os.path.join(OUT, "data", "assembly.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(M, open(os.path.join(OUT, "data", "markers.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(CO, open(os.path.join(OUT, "data", "collision-proposal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- editable .blend: meshes at their pivots, markers / hinges / proposal boxes as empties (not exported)
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in SC.collection.children: SC.collection.children.link(c)
    return c
cm, cmk, cbx = coll("GP007_Grey_LOD0"), coll("GP007_Markers (data only)"), coll("GP007_CollisionProposal (data only)")
for ob in OBJ.values():
    for c in list(ob.users_collection): c.objects.unlink(ob)
    cm.objects.link(ob)
def bl(v): return Vector((v[0], -v[1], v[2]))
for k, m in M["markers"].items():
    e = bpy.data.objects.new("MK_" + k, None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 40.0; e.location = bl(m["positionCm"])
    e.rotation_euler = Vector((0, 0, 1)).rotation_difference(bl(m["forward"])).to_euler(); cmk.objects.link(e)
for k, h in HJ.items():
    e = bpy.data.objects.new("HINGE_" + k, None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 60.0; e.location = bl(h["pointCm"])
    e.rotation_euler = Vector((0, 0, 1)).rotation_difference(bl(h["axis"])).to_euler(); cmk.objects.link(e)
for b in CO["boxes"]:
    ax = [bl(b["axes"][a]) for a in "xyz"]
    if Matrix((ax[0], ax[1], ax[2])).determinant() < 0: ax[1] = -ax[1]
    R = Matrix((ax[0], ax[1], ax[2])).transposed().to_4x4(); e = bpy.data.objects.new("BOX_" + b["id"], None); e.empty_display_type = 'CUBE'
    e.matrix_world = Matrix.Translation(bl(b["centreCm"])) @ R @ Matrix.Diagonal((*b["halfExtentCm"], 1.0)); cbx.objects.link(e)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "GP007_interceptor_grey.blend"), compress=True, relative_remap=True)
REP["totals"] = {"triangles": sum(v["trianglesFromPolygons"] for v in REP["components"].values())}
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("G007_BUILD_OK", REP["totals"], REP["boolean"], flush=True)
