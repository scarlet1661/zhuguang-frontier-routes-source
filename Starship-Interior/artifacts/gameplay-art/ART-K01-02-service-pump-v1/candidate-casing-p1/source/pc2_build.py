# ART-K01-02 candidate-casing-p1 (Claude, MAIN739, user-selected concept C2 "shoulder clamp"): original fixed upper pump casing for part_01700
# (Kestrel ServiceMesh_1697), 3 LODs, same pivot / slot / material as the installed MAIN592 part.
# Layout (UE cm, casing axis C (-860, -185), C-02 socket axis S (-868, -181); the pipe axis y -185 / z 136 is fixed, pipes occupy z 130.8-141.2):
#   lower ring   z 125.6-128.9, r 22.4 (bottom chamfer) with a seam lip r 22.9 at 128.0-128.9; stays above the status label text_part_02654 (z <= 125.43)
#   V-band       z 128.6-130.3 in the seam groove between the two lips (r 22.9), outer face r 22.65 with chamfered edges = sunk 0.25 cm (narrow V-band clamp, machined metal)
#   upper casing z 130.4 up: seam lip r 22.9 to 131.2, wall r 22.4 to 141.0, then a cast dome that falls from the eccentric seat (r 13.3 round S, top
#                = the installed landing plane z 144.5, machined) down to both pipe roots; a sine profile gives a rounded shoulder
#   pipe necks   cast necks along both pipe axes, r 10.4 at the wall narrowing to r 7.0 at the pipe mouth, end lip r 7.6 ending 0.5 before the
#                flange bolts; flat underside z 130.6 (above the band) and flat back y -190.5 (tanks behind), top clipped at 141.6
#   clamp        on the service side (54 deg from +X, towards the service camera): a pocket in the casing, the band cut by a 4.4 cm gap, two ears
#                turned up from the band ends, one tangential bolt with head and nut, 4.2 cm of thread between the ears and a 0.6 cm stub past the nut (shorter than the concept)
# Booleans: Blender MANIFOLD solver (manifold inputs -> one closed shell, 0 non-manifold edges); no coplanar contacts between primitives
# Material zones by slot index through the booleans (0 paint, 1 dark steel = bolt thread, 2 machined = band / ears / nut / head / seat / neck ends),
# then flat swatch UV0 into the installed MI_K0102_Pump atlas and one slot. UV1 SourceProjection rule of MAIN590.
# Usage: run_bl.ps1 -Blend K0102_ServicePump.blend -Script pc2_build.py -ScriptArgs "<OUT>|<swatches.json>|<Evidence dir>|<manifest>"
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, SWF, EVID, MANF = argv[:4]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
for d in ("fbx", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SC = bpy.context.scene; SW = json.load(open(SWF)); MAN = json.load(open(MANF, encoding="utf-8")); PART = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
ZONES = ["paint", "darkSteel", "machined"]; ZMAT = []
for z in ZONES: m = bpy.data.materials.get("ZONE_" + z) or bpy.data.materials.new("ZONE_" + z); ZMAT.append(m)
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
def U(b): return np.array([b[0] * 100.0, -b[1] * 100.0, b[2] * 100.0])
C = np.array([-860.0, -185.0]); S = np.array([-868.0, -181.0]); ORIGIN = np.array(PART["part_01700"]["origin"]); PY, PZ = -185.0, 136.0
TH = math.radians(54.0); RAD = np.array([math.cos(TH), math.sin(TH), 0.0]); TAN = np.array([-math.sin(TH), math.cos(TH), 0.0]); ZU = np.array([0, 0, 1.0])
REP = {"origin": ORIGIN.tolist(), "concept": "Pump739Selection/concepts/C02-pump-C2-shoulder-clamp.png", "lods": {}}
def solid(V, F, name, zone):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(v)) for v in V], [], F); me.update(); me.materials.append(ZMAT[ZONES.index(zone)])
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update(); return o
def rings_solid(rings, name, zone):                       # rings: list of point lists (same count) or single points, bottom to top / start to end
    V, F, idx = [], [], []
    for r in rings:
        if len(r) == 1: idx.append([len(V)]); V.append(tuple(r[0])); continue
        ii = []
        for p in r: ii.append(len(V)); V.append(tuple(p))
        idx.append(ii)
    for A, Bq in zip(idx, idx[1:]):
        if len(A) == 1: n = len(Bq); F += [(A[0], Bq[(k + 1) % n], Bq[k]) for k in range(n)]
        elif len(Bq) == 1: n = len(A); F += [(A[k], A[(k + 1) % n], Bq[0]) for k in range(n)]
        else: n = len(A); F += [(A[k], A[(k + 1) % n], Bq[(k + 1) % n], Bq[k]) for k in range(n)]
    return solid(V, F, name, zone)
def circle(c, r, z, seg): return [(c[0] + r * math.cos(2 * math.pi * k / seg), c[1] + r * math.sin(2 * math.pi * k / seg), z) for k in range(seg)]
def rev_z(profile, c, seg, name, zone): return rings_solid([[(c[0], c[1], z)] if r <= 0 else circle(c, r, z, seg) for r, z in profile], name, zone)
def rev_axis(profile, origin, axis, seg, name, zone):      # profile (r, s) along axis from origin
    axis = np.array(axis, float); axis /= np.linalg.norm(axis); u = np.cross(axis, [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); v = np.cross(axis, u)
    rings = []
    for r, s in profile:
        c = np.array(origin) + axis * s
        rings.append([tuple(c)] if r <= 0 else [tuple(c + r * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v)) for k in range(seg)])
    return rings_solid(rings, name, zone)
def obox(c, h, axes, name, zone):                          # oriented box: centre, half sizes, three unit axes
    c = np.array(c, float); V = [tuple(c + sx * h[0] * axes[0] + sy * h[1] * axes[1] + sz * h[2] * axes[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    return solid(V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], name, zone)
def boolean(a, b, op):
    m = a.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.object = b; m.solver = 'MANIFOLD'
    for mt in b.data.materials:
        if mt.name not in [x.name for x in a.data.materials]: a.data.materials.append(mt)
    m.material_mode = 'TRANSFER'
    dg = bpy.context.evaluated_depsgraph_get(); ev = a.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev)
    a.modifiers.remove(m); old = a.data; a.data = me; bpy.data.meshes.remove(old); bpy.data.objects.remove(b, do_unlink=True); return a
def dome(seg, nring):
    rings = [circle(C, 22.4, 141.0, seg)]
    for k in range(1, nring + 1):
        t = k / nring; c = C + (S - C) * t; r = 22.4 + (13.3 - 22.4) * t; z = 141.0 + 3.5 * math.sin(t * math.pi / 2)
        rings.append(circle(c, r, z, seg))
    rings.append([(S[0], S[1], 144.5)])
    return rings_solid([[(C[0], C[1], 140.0)], circle(C, 22.4, 140.0, seg)] + rings, "dome", "paint")
def neck_profile(lod):
    xw, xc, xm, xe = 21.0, 23.0, 29.0, 31.5
    if lod == 2: return [(0, 12.0), (10.4, 12.0), (10.4, xw), (7.0, xm), (7.0, xe), (0, xe)]
    return [(0, 12.0), (10.4, 12.0), (10.4, xw), (10.0, xc), (7.0, xm), (7.6, xm), (7.6, xe), (0, xe)]
def build_lod(lod):
    segC, segN, nd, segB = {0: (32, 12, 3, 8), 1: (20, 12, 2, 6), 2: (10, 6, 1, 0)}[lod]; t0 = time.time()   # MAIN590 main-group budget 4096 / 2500 / 1200
    if lod < 2:
        lower = rev_z([(0, 125.6), (21.8, 125.6), (22.4, 126.2), (22.4, 127.7), (22.9, 128.0), (22.9, 128.9), (21.9, 128.9), (21.9, 130.7), (0, 130.7)], C, segC, "lower", "paint")   # core under the band overlaps both halves (no coplanar contact)
        upper = rev_z([(0, 130.4), (22.9, 130.4), (22.9, 131.2), (22.4, 131.6), (22.4, 141.0), (0, 141.0)], C, segC, "upper", "paint")
    else:                                                          # LOD2: no seam lips, plain band
        lower = rev_z([(0, 125.6), (22.4, 125.6), (22.4, 128.9), (21.9, 128.9), (21.9, 130.7), (0, 130.7)], C, segC, "lower", "paint")
        upper = rev_z([(0, 130.4), (22.4, 130.4), (22.4, 141.0), (0, 141.0)], C, segC, "upper", "paint")
    case = boolean(upper, dome(segC, nd), 'UNION'); case = boolean(case, lower, 'UNION')
    seat = rev_z([(0, 143.0), (13.3, 143.0), (13.3, 144.5), (0, 144.5)], S, segC, "seat", "machined"); case = boolean(case, seat, 'UNION')
    for side in (-1, 1):
        n = rev_axis(neck_profile(lod),(C[0], PY, PZ), (side, 0, 0), segN, "neck", "paint")
        clip = obox(((C[0] + side * 22.0), -170.25, 136.1), (20.0, 20.25, 5.5), (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), ZU), "clip", "paint")   # y -190.5..-150, z 130.6..141.6
        n = boolean(n, clip, 'INTERSECT')
        case = boolean(case, n, 'UNION')
    # clamp on the service side (LOD2: closed band only, no notch / ears / bolt)
    cc = np.array([C[0], C[1], 0.0]) + RAD * 22.4; cz = 129.5; bc = cc + RAD * 1.0 + ZU * cz
    if lod < 2:
        pocket = obox(cc + RAD * 3.2 + ZU * 129.9, (6.0, 4.4, 2.3), (TAN, RAD, ZU), "pocket", "paint")   # flat notch floor at r 21.2
        case = boolean(case, pocket, 'DIFFERENCE')
    band = rev_z([(0, 128.6), (22.3, 128.6), (22.65, 129.1), (22.65, 129.8), (22.3, 130.3), (0, 130.3)] if lod < 2 else [(0, 128.6), (22.6, 128.6), (22.6, 130.3), (0, 130.3)], C, segC, "band", "machined")
    if lod < 2:
        gap = obox(cc + RAD * 1.0 + ZU * cz, (2.2, 2.0, 1.5), (TAN, RAD, ZU), "gap", "machined"); band = boolean(band, gap, 'DIFFERENCE')
    inner = rev_z([(0, 127.0), (20.8, 127.0), (20.8, 132.0), (0, 132.0)], C, segC, "inner", "paint"); band = boolean(band, inner, 'DIFFERENCE')   # band = a ring only
    case = boolean(case, band, 'UNION')
    if lod < 2:
        for sgn in (-1, 1):
            ear = obox(cc + TAN * sgn * 2.8 + RAD * 0.55 + ZU * cz, (0.7, 1.85, 1.6), (TAN, RAD, ZU), "ear", "machined"); case = boolean(case, ear, 'UNION')
        bolt = rev_axis([(0, -4.2), (0.55, -4.2), (0.55, 4.9), (0, 4.9)], tuple(bc), tuple(TAN), segB, "bolt", "darkSteel"); case = boolean(case, bolt, 'UNION')
        head = rev_axis([(0, -4.4), (1.0, -4.4), (1.0, -3.4), (0, -3.4)], tuple(bc), tuple(TAN), 6, "head", "machined"); case = boolean(case, head, 'UNION')
        nut = rev_axis([(0, 3.4), (1.0, 3.4), (1.0, 4.3), (0, 4.3)], tuple(bc), tuple(TAN), 6, "nut", "machined"); case = boolean(case, nut, 'UNION')
    bm = bmesh.new(); bm.from_mesh(case.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.2), use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'})   # merge boolean slivers on flat faces
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(case.data); bm.free(); case.data.update()
    REP["lods"]["LOD%d" % lod] = {"segments": {"casing": segC, "neck": segN, "domeRings": nd, "bolt": segB}, "triangles": len(case.data.polygons), "seconds": round(time.time() - t0, 1)}
    return case
def finish(o, lod, MAT):
    me = o.data; uv = me.uv_layers.new(name="UVMap"); sp = me.uv_layers.new(name="SourceProjection"); counts = {}
    zname = {i: m.name.replace("ZONE_", "") for i, m in enumerate(me.materials)}
    for p in me.polygons:
        z = zname[p.material_index]; Pu = np.array([U(me.vertices[v].co + o.location) for v in p.vertices]); n = np.array([p.normal.x, -p.normal.y, p.normal.z])
        if z == "paint" and abs(n[0]) > 0.99 and (np.allclose(Pu[:, 0], C[0] - 31.5, atol=1e-3) or np.allclose(Pu[:, 0], C[0] + 31.5, atol=1e-3)): z = "machined"   # neck end faces
        counts[z] = counts.get(z, 0) + 1; a = int(np.argmax(np.abs(n))); ax = [i for i in range(3) if i != a]; su, sv = SW[z]["uv"]
        for li, vi in zip(p.loop_indices, p.vertices): q = U(me.vertices[vi].co + o.location) - ORIGIN; uv.data[li].uv = (su + q[ax[0]] * 0.0001, sv + q[ax[1]] * 0.0001)
        nn = p.normal; aa = (abs(nn.y), abs(nn.z), abs(nn.x)); pair = (2, 1) if aa[0] > aa[1] and aa[0] > aa[2] else ((0, 1) if aa[2] > aa[1] else (0, 2))
        for li in p.loop_indices: pp = me.vertices[me.loops[li].vertex_index].co + o.location; uu = (-pp.y, pp.z, pp.x); sp.data[li].uv = (uu[pair[0]], uu[pair[1]])
        p.material_index = 0
    me.uv_layers["UVMap"].active = True; me.uv_layers["UVMap"].active_render = True; me.materials.clear(); me.materials.append(MAT)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(35.0)); REP["lods"]["LOD%d" % lod]["zones"] = counts
SRCCAS = [o for o in bpy.data.objects if o.type == 'MESH' and "1697" in o.name and o.users_collection and o.users_collection[0].name == "MAIN_LOD0"][0]
MAT = SRCCAS.data.materials[0]; LOC = SRCCAS.location.copy(); REP["installedObject"] = SRCCAS.name; REP["installedMaterial"] = MAT.name
NEW = {}
for lod in range(3):
    o = build_lod(lod); me = o.data
    for v in me.vertices: v.co = v.co - LOC
    o.location = LOC; finish(o, lod, MAT); o.name = "SM_K0102_PumpCasing_C2_LOD%d" % lod; o.data.name = o.name; NEW[lod] = o
    col = bpy.data.collections.get("C2CASING_LOD%d" % lod) or bpy.data.collections.new("C2CASING_LOD%d" % lod)
    if col.name not in SC.collection.children: SC.collection.children.link(col)
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
def export(o, path):
    loc = o.location.copy(); o.location = (0, 0, 0)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.location = loc
for lod, o in NEW.items(): export(o, os.path.join(OUT, "fbx", o.name + ".fbx"))
def matc(mid, name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; mm = MATS[mid]
    b.inputs["Base Color"].default_value = (mm["color"]["r"], mm["color"]["g"], mm["color"]["b"], 1); b.inputs["Metallic"].default_value = mm["metallic"]; b.inputs["Roughness"].default_value = mm["roughness"]; return m
def place(fbx, model, pos, yaw, name, col):
    mm = model_mesh(fbx, model); V = np.array(mm["vertices"], float); a = math.radians(-yaw); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Vb = V @ R.T + np.array(B(pos)); me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in Vb], [], [tuple(f) for f in mm["polygons"]]); me.update()
    for p in me.polygons: p.use_smooth = True
    for mid in mm["materials"]: me.materials.append(matc(mid, "REF_" + mid))
    o = bpy.data.objects.new(name, me); c = bpy.data.collections.get(col) or bpy.data.collections.new(col)
    if c.name not in SC.collection.children: SC.collection.children.link(c)
    c.objects.link(o); return o
SOCK = place(os.path.join(EVID, "PumpCore737", "SM_K01_C02_Socket.fbx"), "SM_K01_C02_Socket", (-868, -181, 144), 180, "REF_Socket", "REF_Assembly")
place(os.path.join(EVID, "PumpCore738r3", "SM_K01_C02_Cartridge.fbx"), "SM_K01_C02_Cartridge", (-868, -181, 145.25), 210, "REF_Core_ready", "REF_Assembly")
place(os.path.join(EVID, "PumpCore738r3", "SM_K01_C02_Cartridge.fbx"), "SM_K01_C02_Cartridge", (-868, -181, 161), 180, "REF_Core_lifted", "REF_Assembly")
# ---------------------------------------------------------------- checks (BVH exact triangle overlap)
bpy.context.view_layer.update()                                    # LOD2 was moved last: refresh matrix_world before the checks
def bvh(o): mw = o.matrix_world; V = [mw @ v.co for v in o.data.vertices]; return BVHTree.FromPolygons(V, [tuple(p.vertices) for p in o.data.polygons]), V
CHK = {}; CTX = [o for o in bpy.data.objects if o.type == 'MESH' and o.users_collection and o.users_collection[0].name in ("SRC_Context", "MAIN_LOD0", "SRC_BACKUP_Original", "SRC_Labels") and o is not SRCCAS]
oldT, _ = bvh(SRCCAS)
for lod, o in NEW.items():
    newT, NV = bvh(o); inter = {}
    for c in CTX + [SOCK]:
        cT, _ = bvh(c); a = len(oldT.overlap(cT)) > 0; b = len(newT.overlap(cT)) > 0
        if a or b: inter[c.name] = {"old": a, "new": b}
    CHK["LOD%d" % lod] = {"intersections": inter, "newOnly": sorted(k for k, v in inter.items() if v["new"] and not v["old"]), "goneOnly": sorted(k for k, v in inter.items() if v["old"] and not v["new"])}
OLD = [((-868, -181, 145.25), 210), ((-868, -181, 145.25), 180), ((-868, -181, 161), 180), ((-874, -158, 162), 180), ((-886, -166, 136), 180), ((-886, -166, 83.5), 180)]
NEWT = [((-886, -166, 83.5), 180), ((-886, -166, 83.5), 180), ((-892, -139, 117), 180), ((-868, -139, 163), 180), ((-868, -181, 161), 180), ((-868, -181, 145.25), 180), ((-868, -181, 145.25), 210)]
cm = model_mesh(os.path.join(EVID, "PumpCore738r3", "SM_K01_C02_Cartridge.fbx"), "SM_K01_C02_Cartridge"); CV = np.array(cm["vertices"], float); CF = [tuple(f) for f in cm["polygons"]]
def core_tree(pos, yaw):
    a = math.radians(-yaw); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); Vb = CV @ R.T + np.array(B(pos))
    return BVHTree.FromPolygons([Vector(v) for v in Vb], CF), Vb
def sweep(track, T):
    hits, best = 0, 1e9
    for (p0, y0), (p1, y1) in zip(track, track[1:]):
        for k in range(121):
            f = k / 120.0; pos = tuple(np.array(p0) + (np.array(p1) - np.array(p0)) * f); ct, Vb = core_tree(pos, y0 + (y1 - y0) * f)
            if T.overlap(ct): hits += 1
            for v in Vb[::7]:
                loc, nrm, idx, dist = T.find_nearest(Vector(v))
                if dist is not None and dist < best: best = dist
    return hits, round(best * 100, 3)
newT0, _ = bvh(NEW[0])
CHK["swap"] = {"oldTrack": {"installed": sweep(OLD, oldT), "new": sweep(OLD, newT0)}, "newTrack": {"installed": sweep(NEWT, oldT), "new": sweep(NEWT, newT0)},
               "note": "[sampled poses overlapping, min distance cm from every 7th cartridge vertex]; 121 poses per segment, exact triangle overlap per pose"}
REP["checks"] = CHK
for lod in (1, 2): bpy.data.collections["C2CASING_LOD%d" % lod].hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "K0102_PumpCasing_C2.blend"), compress=True)
json.dump(REP, open(os.path.join(OUT, "data", "build-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("PC2_BUILD_OK", json.dumps({k: (v["triangles"], v.get("zones")) for k, v in REP["lods"].items()}), json.dumps(CHK["swap"]), json.dumps({k: (v["newOnly"], v["goneOnly"]) for k, v in CHK.items() if k.startswith("LOD")}), flush=True)
