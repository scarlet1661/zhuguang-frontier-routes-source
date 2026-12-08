# ART-FUT-DETAIL-01 console-shell-v1-r3 (Claude, MAIN-199): local re-topology of the confirmed micro triangles, on the exact delivered meshes.
#   B LOD0 = the r1 mesh (runtime reference of r1 and r2), sites: raw FBX faces 233 + 976 (one corner patch) and 573
#   B LOD1 = the r2 734-triangle candidate (accepted centre seam), site: raw FBX face 294 (r1 face 281)
# Opened on the frozen r2 .blend (never saved there); the r1 LOD0 mesh is appended from the frozen r1 .blend, so the saved r3 .blend holds
# exactly the meshes that are exported. Nothing else of the meshes changes: the edit is the collapse plan of local_repair.py (vertices
# onto existing neighbours within 0.7 mm), then on the changed faces only:
#   - UVMap: the moved corner gets its old face's own chart mapping at that point (affine map of the old triangle, point projected on
#     its plane); a corner whose old triangle has no usable UV area keeps its UV (moves are <= 0.11 mm, < 0.1 texel)
#   - SourceProjection: the convert_meshes.py rule of the builder (dominant axis of the new face normal) for the three corners
#   - edge hardness: the builder's rule (hard between flat and bevel faces, soft inside a plane or between bevel faces < 50 deg),
#     first checked to reproduce the existing flags around every site
# Exports (settings of convert_meshes.py) with smoothing 'EDGE' (MAIN-198 export note: valid smoothing groups, same normals / tangents /
# UVs) and, for the proof, 'OFF'; plus a control export of the untouched meshes. Background, no render, no GPU.
# Usage: blender --background --factory-startup <r2 .blend> --python patch_r3.py -- <r1 .blend> <batch_000.fbx> <r1 LOD0 fbx> <r2 LOD1 fbx> <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; R1BLEND, BATCH, R1L0, R2L1, OUT = argv[:5]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
from fbx_raw import model_mesh
import local_repair as LR
SITES = {"SM_ConsoleShell_B_LOD0": {"fbx": R1L0, "sites": {"lod0_corner_y-182": [233, 976], "lod0_cut_x878.5": [573]}},
         "SM_ConsoleShell_B_LOD1": {"fbx": R2L1, "sites": {"lod1_cut_x878.5": [294]}}}
for d in ("fbx", "fbx_smoothing_off", "control", "blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SRC_BLEND = bpy.data.filepath; REP = {"openedReadOnly": SRC_BLEND, "r1Blend": R1BLEND, "meshes": {}}
def UE(p): return [round(p[0] * 100, 5), round(-p[1] * 100, 5), round(p[2] * 100, 5)]
# ---------------------------------------------------------------- 1. LOD0 mesh from the r1 .blend (its materials / images are not kept)
mats0, ims0 = set(bpy.data.materials.keys()), set(bpy.data.images.keys())
with bpy.data.libraries.load(R1BLEND, link=False) as (src, dst): dst.meshes = ["SM_ConsoleShell_B_LOD0"]
me_r1 = dst.meshes[0]; L0 = bpy.data.objects["SM_ConsoleShell_B_LOD0"]; L1 = bpy.data.objects["SM_ConsoleShell_B_LOD1"]
old = L0.data; L0.data = me_r1; bpy.data.meshes.remove(old); me_r1.name = "SM_ConsoleShell_B_LOD0"
for i, m in enumerate(me_r1.materials): me_r1.materials[i] = bpy.data.materials["PREVIEW_ConsoleShell_B"]
REP["appended"] = {"mesh": "SM_ConsoleShell_B_LOD0 from r1 .blend", "materialsDropped": sorted(set(bpy.data.materials.keys()) - mats0), "imagesDropped": sorted(set(bpy.data.images.keys()) - ims0)}
for k in set(bpy.data.materials.keys()) - mats0: bpy.data.materials.remove(bpy.data.materials[k])
for k in set(bpy.data.images.keys()) - ims0: bpy.data.images.remove(bpy.data.images[k])
for o in (L0, L1): assert not o.modifiers and all(abs(o.matrix_world[i][j] - (1.0 if i == j else 0.0)) < 1e-12 for i in range(4) for j in range(4)), o.name
# ---------------------------------------------------------------- 2. export helper (convert_meshes.py settings) and control exports
SC = bpy.context.scene
def export(o, path, smooth):
    keep = [m for m in o.data.materials]; o.data.materials.clear(); o.data.materials.append(bpy.data.materials["MI_ConsoleShell_B" if o.name.startswith("SM_ConsoleShell_B") else "MI_ConsoleShell_A"])
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type=smooth, use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.data.materials.clear(); [o.data.materials.append(m) for m in keep]
for nm in ("SM_ConsoleShell_A", "SM_ConsoleShell_B_LOD0", "SM_ConsoleShell_B_LOD1", "SM_ConsoleShell_B_LOD2"):
    export(bpy.data.objects[nm], os.path.join(OUT, "control", nm + ".fbx"), 'OFF')
# ---------------------------------------------------------------- 3. original solid, planes
o = model_mesh(BATCH, "part_00076"); OV = np.array(o["vertices"], float)
uniq, inv = np.unique(np.round(OV, 6), axis=0, return_inverse=True); SOLID = LR.Solid(uniq, inv.reshape(-1)[np.array(o["polygons"])])
OPL = []
for t, n in zip(SOLID.T, SOLID.N):
    if not any(n.dot(m) > 0.99999 and abs(n.dot(t[0]) - d) < 1e-6 for m, d in OPL): OPL.append((n, float(n.dot(t[0]))))
def flat_like(P):                                         # the builder's "flat": parallel to an original plane, centre within 2.5 mm of it
    n = LR.normal(P); c = P.mean(0); return any(n.dot(m) > 0.99999 and abs(m.dot(c) - d) <= 0.0025 for m, d in OPL)
def soft_rule(e):                                         # make_b: soft = coplanar split of equal kind, or bevel-bevel under 50 deg
    fs = e.link_faces; fl = [flat_like(np.array([v.co[:] for v in f.verts])) for f in fs]; a = e.calc_face_angle()
    return (a < 1e-3 and fl[0] == fl[1]) or (a < math.radians(50) and not any(fl))
def source_projection(p, n):
    u = (-p[1], p[2], p[0]); a = (abs(n[1]), abs(n[2]), abs(n[0])); pair = (2, 1) if a[0] > a[1] and a[0] > a[2] else ((0, 1) if a[2] > a[1] else (0, 2))
    return (u[pair[0]], u[pair[1]]), pair
UVSCALE = {}
def uv_density(me):                                       # median texels^2 per m^2 over well-shaped faces (one atlas for the whole B set)
    uvl = me.uv_layers["UVMap"].data; r = []
    for p in me.polygons:
        if p.area < 1e-6: continue
        q = [np.array(uvl[li].uv[:]) * 2048 for li in p.loop_indices]; r.append(abs(np.cross(q[1] - q[0], q[2] - q[0])) / 2 / p.area)
    return float(np.median(r))
# ---------------------------------------------------------------- 4. per mesh: verify against the delivered FBX, plan, patch
for name, spec in SITES.items():
    ob = bpy.data.objects[name]; me = ob.data; R = {"sourceFbx": spec["fbx"], "sites": {}}
    V = np.array([v.co[:] for v in me.vertices], float); T = [tuple(p.vertices) for p in me.polygons]
    fb = model_mesh(spec["fbx"], name)
    R["blendEqualsDeliveredFbx"] = {"polygons": T == [tuple(p) for p in fb["polygons"]], "vertices": bool(np.array_equal(V, np.array(fb["vertices"], float)))}
    assert all(R["blendEqualsDeliveredFbx"].values()), R["blendEqualsDeliveredFbx"]
    assert not me.has_custom_normals and all(len(p.vertices) == 3 for p in me.polygons)
    planes = LR.plane_faces(V, T, SOLID); dens = uv_density(me); R["uvDensityTexel2PerM2"] = dens
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    uvl, spl = bm.loops.layers.uv["UVMap"], bm.loops.layers.uv["SourceProjection"]
    VR = list(bm.verts)
    plans, local_edges = {}, set()
    for site, seeds in spec["sites"].items():
        res = LR.plan_site(V, T, seeds, SOLID, planes)
        if res["plan"] is None: raise RuntimeError("%s %s: no plan, rejections %s" % (name, site, res["rejections"]))
        plans[site] = res
        for i in res["localFaces"]: local_edges |= {e for e in bm.faces[i].edges}
    rule = {e.index: soft_rule(e) for e in local_edges}; mism = [e for e in local_edges if rule[e.index] != e.smooth]
    R["edgeRuleReproducesExistingFlags"] = {"edges": len(local_edges), "mismatches": len(mism)}
    if mism: raise RuntimeError("%s: edge rule does not reproduce %d existing flags" % (name, len(mism)))
    lf = {bm.faces[i] for res in plans.values() for i in res["localFaces"]}
    spm = [f.index for f in lf for l in f.loops if tuple(l[spl].uv) != tuple(np.float32(x) for x in source_projection(l.vert.co, LR.normal(np.array([v.co[:] for v in f.verts])))[0])]
    R["sourceProjectionRuleReproducesExisting"] = {"faces": len(lf), "mismatchedFaces": sorted(set(spm))}
    if spm: raise RuntimeError("%s: SourceProjection rule does not reproduce faces %s" % (name, sorted(set(spm))[:10]))
    old_faces = {}
    for site, res in plans.items():
        for i in list(res["plan"]["changedFaces"]) :
            f = bm.faces[int(i)]; old_faces[int(i)] = {"verts": [l.vert.index for l in f.loops], "co": [np.array(l.vert.co[:]) for l in f.loops],
                                                       "uv": [np.array(l[uvl].uv[:]) for l in f.loops], "sp": [np.array(l[spl].uv[:]) for l in f.loops]}
    tmi = {}                                              # removed vertex index -> surviving vertex index
    for site, res in plans.items():
        m = {v: u for v, u in res["plan"]["collapses"]}
        def fin(v):
            while v in m: v = m[v]
            return v
        for v in m: tmi[v] = fin(v)
    SURV = {VR[u] for u in tmi.values()}
    nf0 = len(bm.faces); bmesh.ops.weld_verts(bm, targetmap={VR[v]: VR[u] for v, u in tmi.items()}); bm.normal_update()
    if len(bm.faces) != nf0 - 2 * len(tmi): raise RuntimeError("%s: weld removed %d faces, plan %d" % (name, nf0 - len(bm.faces), 2 * len(tmi)))
    for site, res in plans.items():
        rows = []
        for i, newt in res["plan"]["changedFaces"].items():
            i = int(i); want = {VR[x] for x in newt}; f = [g for g in VR[newt[0]].link_faces if set(g.verts) == want]
            if len(f) != 1: raise RuntimeError("%s face %d: expected one face on %s" % (name, i, newt))
            f = f[0]; od = old_faces[i]; P0 = np.array(od["co"]); n0 = LR.normal(P0); P1 = np.array([l.vert.co[:] for l in f.loops]); n1 = LR.normal(P1)
            q0 = [x * 2048 for x in od["uv"]]; uva = abs(np.cross(q0[1] - q0[0], q0[2] - q0[0])) / 2; a0 = LR.area(P0)
            usable = a0 > 0 and 0.5 <= uva / a0 / dens <= 2.0
            sp_pair = None; corners = []
            for l in f.loops:
                k = [j for j, vi in enumerate(od["verts"]) if vi not in tmi and VR[vi] is l.vert]
                if k:                                     # unchanged corner: its UVs must be the old ones
                    k = k[0]; assert np.array_equal(np.array(l[uvl].uv[:]), od["uv"][k]); corners.append({"vertex": "kept", "uvMoveTexel": 0.0}); continue
                k = [j for j, vi in enumerate(od["verts"]) if vi in tmi and VR[tmi[vi]] is l.vert][0]
                p = np.array(l.vert.co[:]); pp = p - n0 * (p - P0[0]).dot(n0)
                if usable:                                # barycentric of pp in the old triangle -> same weights on the old UVs
                    e1, e2, w = P0[1] - P0[0], P0[2] - P0[0], pp - P0[0]; G = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]]); b = np.linalg.solve(G, [w @ e1, w @ e2])
                    uv = od["uv"][0] + b[0] * (od["uv"][1] - od["uv"][0]) + b[1] * (od["uv"][2] - od["uv"][0]); how = "old triangle mapping"
                else: uv = od["uv"][k]; how = "kept (old triangle has no usable UV area)"
                l[uvl].uv = (float(uv[0]), float(uv[1]))
                corners.append({"vertex": "moved", "fromUE": UE(od["co"][k]), "toUE": UE(p), "moveMm": round(float(np.linalg.norm(p - od["co"][k])) * 1000, 5),
                                "offOldPlaneMm": round(float(abs((p - P0[0]).dot(n0))) * 1000, 5), "uv": how,
                                "uvMoveTexel": round(float(np.linalg.norm((np.array(l[uvl].uv[:]) - od["uv"][k]) * 2048)), 5)})
            for l in f.loops:
                sp, pair = source_projection(l.vert.co, n1); l[spl].uv = sp; sp_pair = pair
            f.smooth = True
            rows.append({"oldFace": i, "onOriginalPlane": i in planes, "oldAreaMm2": round(a0 * 1e6, 6), "newAreaMm2": round(LR.area(P1) * 1e6, 6),
                         "normalChangeDeg": round(math.degrees(math.acos(max(-1.0, min(1.0, float(n0 @ n1))))), 5), "corners": corners,
                         "sourceProjectionAxes": list(sp_pair), "uvUsable": bool(usable)})
        res["applied"] = rows
    flips = []
    for e in {e for v in SURV for e in v.link_edges}:
        s = soft_rule(e)
        if s != e.smooth: flips.append([UE(e.verts[0].co), UE(e.verts[1].co), "soft" if s else "hard"])
        e.smooth = s
    R["edgeFlagsChangedAroundMovedVertices"] = flips
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    if bad: raise RuntimeError("%s: %d non-manifold edges after the patch" % (name, len(bad)))
    bm.to_mesh(me); me.update(); bm.free()
    for p in me.polygons: assert p.use_smooth
    # whole-mesh checks after the patch (Unreal cm; float32 as the engine stores positions)
    V2 = np.array([v.co[:] for v in me.vertices], float); T2 = np.array([tuple(p.vertices) for p in me.polygons])
    TR = V2[T2] * [100, -100, 100]; cr = np.cross(TR[:, 1] - TR[:, 2], TR[:, 0] - TR[:, 2]); c2 = (cr ** 2).sum(1)
    TRf = TR.astype(np.float32); crf = np.cross(TRf[:, 1] - TRf[:, 2], TRf[:, 0] - TRf[:, 2]); c2f = (crf.astype(np.float64) ** 2).sum(1)
    areas = np.sqrt(c2) / 2 * 100
    R["after"] = {"triangles": len(T2), "vertices": len(V2), "minAreaMm2": round(float(areas.min()), 6), "microBelow001mm2": int((areas < 0.01).sum()),
                  "microFacesBelow001mm2UE": [[UE(V2[T2[i]].mean(0)), round(float(areas[i]), 6)] for i in np.where(areas < 0.01)[0]],
                  "minCrossSquaredCm4": float(c2.min()), "minCrossSquaredCm4Float32": float(c2f.min()),
                  "trianglesWithCrossSquaredBelow1e-8": int((c2f < 1e-8).sum())}
    R["sites"] = {k: {"seedFaces": v["seedFaces"], "siteVerticesUE": {int(i): UE(V[i]) for i in v["siteVertices"]}, "localFaces": v["localFaces"],
                      "planeFacesAmongLocal": sorted(set(v["localFaces"]) & planes), "statesTried": v["statesTried"], "plan": v["plan"], "applied": v["applied"],
                      "baseMinAreaMm2": v["baseMinAreaMm2"]} for k, v in plans.items()}
    REP["meshes"][name] = R
    print("PATCHED", name, R["after"]["triangles"], "min area mm2", R["after"]["minAreaMm2"], "cross2<1e-8:", R["after"]["trianglesWithCrossSquaredBelow1e-8"], flush=True)
# ---------------------------------------------------------------- 5. exports and the r3 .blend (preview materials stay assigned, as in r1 / r2)
for o in (L0, L1):
    export(o, os.path.join(OUT, "fbx", o.name + ".fbx"), 'EDGE'); export(o, os.path.join(OUT, "fbx_smoothing_off", o.name + ".fbx"), 'OFF')
target = os.path.join(OUT, "blend", "ConsoleShell_v1_r3.blend"); assert os.path.abspath(target) != os.path.abspath(SRC_BLEND)
bpy.ops.wm.save_as_mainfile(filepath=target, relative_remap=True, compress=True)
REP["savedBlend"] = target; REP["images"] = {im.name: [im.filepath, os.path.exists(bpy.path.abspath(im.filepath))] for im in bpy.data.images if im.source == 'FILE'}
json.dump(REP, open(os.path.join(OUT, "data", "patch-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("PATCH_R3_OK", flush=True)
