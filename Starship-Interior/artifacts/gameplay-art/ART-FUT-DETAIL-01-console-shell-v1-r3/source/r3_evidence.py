# ART-FUT-DETAIL-01 console-shell-v1-r3 (Claude, MAIN-199): read-only evidence on the raw FBX values (float64, no Blender).
#   1. smoothing export: the delivered 'EDGE' FBX against the 'OFF' export of the same mesh: every array except the new smoothing layer
#      (vertices, polygon indices, edges, normals, tangents, binormals, both UV layers, material) must be equal, value for value; and the
#      smoothing flags must agree with the normals (a smooth edge never splits the normals at its two ends)
#   2. degenerate-removal simulation: triangles whose |(P1 - P2) x (P0 - P2)|^2 < 1e-8 in Unreal cm (float32 positions) are dropped, then
#      edges are counted after welding identical positions. Calibration: on r1 it must give Codex's native result (LOD0 233 / 573 / 976
#      with 7 open edges, LOD1 281 with 3). This rule is a reproduction of those two native results, not a stated engine threshold.
#   3. face map old -> new: unchanged faces (same three corner positions, compared exactly) with their new index, removed faces, changed
#      faces (old face -> new face, from the patch plan), and nothing else; per-corner UV0 / SourceProjection / normal differences, so index
#      order (a renumbering) is never mixed up with a shape change; normals that changed on unchanged faces are listed with their place.
#   4. modification boundary: the moved vertices and the box (Unreal cm) holding every removed / changed face and every changed normal.
# Usage: python r3_evidence.py <out json> <patch-report.json> <label>=<old fbx>|<new fbx>|<off fbx> ... [calib=<r1 LOD0 fbx>|<r1 LOD1 fbx>]
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import parse_fbx, find
def geo(path):
    top = parse_fbx(path); objs = find(top, "Objects")[0][2]; g = find(objs, "Geometry"); assert len(g) == 1, path; g = g[0]
    out = {"Vertices": np.array(find(g[2], "Vertices")[0][1][0], float).reshape(-1, 3), "PolygonVertexIndex": np.array(find(g[2], "PolygonVertexIndex")[0][1][0], np.int64)}
    e = find(g[2], "Edges"); out["Edges"] = np.array(e[0][1][0], np.int64) if e else None
    for kind, data, idx in (("LayerElementNormal", "Normals", "NormalsIndex"), ("LayerElementTangent", "Tangents", None), ("LayerElementBinormal", "Binormals", None),
                            ("LayerElementUV", "UV", "UVIndex"), ("LayerElementMaterial", "Materials", None), ("LayerElementSmoothing", "Smoothing", None)):
        for L in find(g[2], kind):
            nm = find(L[2], "Name")[0][1][0].decode(); key = kind[12:] + ":" + nm
            out[key] = {"mapping": find(L[2], "MappingInformationType")[0][1][0].decode(), "reference": find(L[2], "ReferenceInformationType")[0][1][0].decode(),
                        "values": np.array(find(L[2], data)[0][1][0])}
            if idx and find(L[2], idx): out[key]["index"] = np.array(find(L[2], idx)[0][1][0], np.int64)
    return out
def tris(G):
    I = G["PolygonVertexIndex"]; assert (I[2::3] < 0).all() and len(I) % 3 == 0; T = I.reshape(-1, 3).copy(); T[:, 2] = -T[:, 2] - 1; return T
def corner(G, key, width):
    L = G[key]; v = L["values"].reshape(-1, width); return v[L["index"]] if "index" in L else v
def ue(p): return [round(float(p[0]) * 100, 5), round(-float(p[1]) * 100, 5), round(float(p[2]) * 100, 5)]
def drop_sim(G):
    V = G["Vertices"]; T = tris(G); P = (V * [100, -100, 100]).astype(np.float32)[T]
    c = np.cross(P[:, 1] - P[:, 2], P[:, 0] - P[:, 2]); s = (c.astype(np.float64) ** 2).sum(1); drop = np.where(s < 1e-8)[0]
    keep = np.setdiff1d(np.arange(len(T)), drop); key = {tuple(p): i for i, p in enumerate(map(tuple, V))}; W = np.array([key[tuple(p)] for p in V])
    ec = {}
    for t in W[T[keep]]:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): k = (min(a, b), max(a, b)); ec[k] = ec.get(k, 0) + 1
    return {"triangles": len(T), "dropped": drop.tolist(), "kept": int(len(keep)), "openEdgesAfterWeld": int(sum(1 for v in ec.values() if v == 1)),
            "nonManifoldEdges": int(sum(1 for v in ec.values() if v > 2)), "minCrossSquaredCm4": float(s.min())}
OUTP, PATCH = sys.argv[1:3]; REP = {"dropRule": "|(P1-P2)x(P0-P2)|^2 < 1e-8 (Unreal cm, float32 positions); reproduction of the r1 native result, not a stated engine threshold", "meshes": {}}
patch = json.load(open(PATCH, encoding="utf-8"))["meshes"]
for spec in sys.argv[3:]:
    label, rest = spec.split("=", 1)
    if label == "calib":
        REP["calibrationOnR1"] = {os.path.basename(p): drop_sim(geo(p)) for p in rest.split("|")}; continue
    po, pn, pf = rest.split("|"); O, N, F = geo(po), geo(pn), geo(pf); name = os.path.splitext(os.path.basename(pn))[0]; R = {"old": po, "new": pn}
    # 1. smoothing export
    keys = sorted(set(N) | set(F)); eq = {}
    for k in keys:
        if k.startswith("Smoothing"): continue
        a, b = N.get(k), F.get(k)
        if isinstance(a, dict): eq[k] = bool(b is not None and a["mapping"] == b["mapping"] and np.array_equal(a["values"], b["values"]) and np.array_equal(a.get("index", 0), b.get("index", 0)))
        else: eq[k] = bool(b is not None and np.array_equal(a, b))
    sm = [k for k in N if k.startswith("Smoothing")]; R["smoothingExport"] = {"arraysEqualToOffExport": eq, "allEqual": all(eq.values()), "smoothingLayersInOff": [k for k in F if k.startswith("Smoothing")]}
    T = tris(N); Vn = N["Vertices"]; NRM = corner(N, "Normal:", 3).reshape(-1, 3, 3)
    if sm:
        S = N[sm[0]]; E = N["Edges"]; pvi = T.reshape(-1); split, hard, soft = 0, 0, 0
        for k, flag in zip(E, S["values"]):            # edge k starts at polygon vertex k and runs to the next corner of that polygon
            f, j = divmod(int(k), 3); a, b = T[f][j], T[f][(j + 1) % 3]
            if flag:
                soft += 1; fs = [g for g in np.where((T == a).any(1) & (T == b).any(1))[0]]
                for v in (a, b):
                    ns = [NRM[g][list(T[g]).index(v)] for g in fs]
                    if np.abs(ns[0] - ns[-1]).max() > 1e-6: split += 1
            else: hard += 1
        R["smoothingExport"].update({"layer": sm[0], "mapping": S["mapping"], "edges": int(len(E)), "smooth": soft, "hard": hard, "smoothEdgesWithSplitNormals": split})
    # 2. degenerate simulation
    R["dropSimulation"] = {"old": drop_sim(O), "new": drop_sim(N)}
    # 3. face map
    To, Vo = tris(O), O["Vertices"]; key = lambda V, t: frozenset(map(tuple, V[t]))
    newidx = {}
    for i, t in enumerate(T): newidx.setdefault(key(Vn, t), []).append(i)
    assert all(len(v) == 1 for v in newidx.values())
    UVo, UVn = corner(O, "UV:UVMap", 2).reshape(-1, 3, 2), corner(N, "UV:UVMap", 2).reshape(-1, 3, 2)
    SPo, SPn = corner(O, "UV:SourceProjection", 2).reshape(-1, 3, 2), corner(N, "UV:SourceProjection", 2).reshape(-1, 3, 2)
    NRo = corner(O, "Normal:", 3).reshape(-1, 3, 3)
    plan = {}; removed, changed = set(), {}
    for site, s in patch[name]["sites"].items():
        removed |= set(s["plan"]["removedFaces"])
        for i, nt in s["plan"]["changedFaces"].items(): changed[int(i)] = (site, nt)
    rows, moved_faces, renumbered, nchg = {}, [], 0, []
    used = set()
    for i, t in enumerate(To):
        if i in removed: rows[i] = {"status": "removed"}; continue
        if i in changed:
            site, nt = changed[i]; k = frozenset(map(tuple, Vo[nt])); j = newidx[k][0]; used.add(j)
            rows[i] = {"status": "changed", "new": j, "site": site}; continue
        j = newidx.get(key(Vo, t)); assert j is not None, "old face %d lost outside the plan" % i; j = j[0]; used.add(j)
        perm = [list(map(tuple, Vn[T[j]])).index(tuple(p)) for p in Vo[t]]
        duv = float(np.abs(UVn[j][perm] - UVo[i]).max()); dsp = float(np.abs(SPn[j][perm] - SPo[i]).max())
        dn = [math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / (np.linalg.norm(a) * np.linalg.norm(b)))))) for a, b in zip(NRo[i], NRM[j][perm])]
        rows[i] = {"status": "unchanged", "new": j}
        if i != j: renumbered += 1
        if duv or dsp: rows[i]["uvDiff"] = [duv, dsp]
        if max(dn) > 1e-4:
            rows[i]["normalChangeDeg"] = round(max(dn), 5); A = 0.5 * np.linalg.norm(np.cross(*(Vo[t][1:] - Vo[t][0])))
            nchg.append({"oldFace": i, "newFace": j, "maxCornerNormalChangeDeg": round(max(dn), 5), "areaMm2": round(float(A) * 1e6, 5),
                         "longestEdgeMm": round(float(max(np.linalg.norm(Vo[t][k] - Vo[t][k - 1]) for k in range(3))) * 1000, 3),
                         "corners": [{"ue": ue(p), "deg": round(d, 5)} for p, d in zip(Vo[t], dn) if d > 1e-4], "_p": [p for p, d in zip(Vo[t], dn) if d > 1e-4]})
    extra = sorted(set(range(len(T))) - used); R["faceMap"] = {"old": len(To), "new": len(T), "unchanged": sum(1 for r in rows.values() if r["status"] == "unchanged"),
        "removed": sorted(removed), "changed": {i: rows[i]["new"] for i in sorted(changed)}, "newFacesOutsidePlan": extra, "unchangedRenumbered": renumbered,
        "unchangedWithUvDiff": [i for i, r in rows.items() if "uvDiff" in r], "unchangedWithNormalChange": len(nchg)}
    R["faceMapRows"] = {int(i): r for i, r in rows.items()}
    # 4. modification boundary: per site, the corners of its removed / changed faces; every changed corner normal must sit on one of them
    R["perSite"] = {}; site_pts = {}
    for site, s in patch[name]["sites"].items():
        fs = s["plan"]["removedFaces"] + [int(i) for i in s["plan"]["changedFaces"]]; site_pts[site] = {tuple(Vo[v]) for i in fs for v in To[i]}
        P = np.array([ue(np.array(p)) for p in site_pts[site]]); far = [p for p in site_pts[site] if np.linalg.norm(np.array(p) - Vo[s["plan"]["collapses"][0][0]]) > 1e-3]
        R["perSite"][site] = {"movedVerticesUE": [{"from": ue(Vo[v]), "to": ue(Vo[u]), "mm": round(float(np.linalg.norm(Vo[v] - Vo[u])) * 1000, 5)} for v, u in s["plan"]["collapses"]],
                              "removedFaces": s["plan"]["removedFaces"], "changedFaces": {int(i): rows[int(i)]["new"] for i in s["plan"]["changedFaces"]},
                              "boxUE": {"min": P.min(0).round(4).tolist(), "max": P.max(0).round(4).tolist()},
                              "farCornersOfLongFaces": len(far), "note": "long bevel strips reach out of the corner patch; their far ends do not move"}
    for r in nchg:
        r["atSite"] = sorted({site for site, ps in site_pts.items() for p in r["_p"] if tuple(p) in ps}); del r["_p"]
    R["normalChangesOnUnchangedFaces"] = sorted(nchg, key=lambda r: -r["maxCornerNormalChangeDeg"])
    R["normalChangesAwayFromSites"] = [r["oldFace"] for r in nchg if not r["atSite"]]
    # 5. UV0 across every edge of the site faces, before (old removed + changed faces) and after (new changed faces): an edge whose two
    #    faces give its ends the same UV is continuous; otherwise it is a chart seam. A repair must not open a seam where none was.
    pos2old = {tuple(p): i for i, p in enumerate(Vo)}
    def seams(V, Tt, UV, faces, vid):                    # vid: vertex -> old vertex identity after the collapses (edges are matched by it)
        out = []
        for f in faces:
            for k in range(3):
                a, b = Tt[f][k], Tt[f][(k + 1) % 3]; g = [x for x in np.where((Tt == a).any(1) & (Tt == b).any(1))[0] if x != f]
                if len(g) != 1: out.append({"face": int(f), "edge": [ue(V[a]), ue(V[b])], "neighbours": len(g)}); continue
                g = int(g[0]); jump = max(float(np.linalg.norm((UV[f][list(Tt[f]).index(v)] - UV[g][list(Tt[g]).index(v)]) * 2048)) for v in (a, b))
                out.append({"face": int(f), "neighbour": g, "edgeUE": [ue(V[a]), ue(V[b])], "lengthMm": round(float(np.linalg.norm(V[a] - V[b])) * 1000, 4),
                            "uvJumpTexel": round(jump, 4), "seam": jump > 0.05, "key": sorted({vid(a), vid(b)})})
        return out
    R["uvAcrossSiteEdges"] = {}
    for site, s in patch[name]["sites"].items():
        of = s["plan"]["removedFaces"] + [int(i) for i in s["plan"]["changedFaces"]]; nf = [rows[int(i)]["new"] for i in s["plan"]["changedFaces"]]
        cm = {v: u for v, u in s["plan"]["collapses"]}
        def fin(v):
            while v in cm: v = cm[v]
            return int(v)
        before, after = seams(Vo, To, UVo, of, fin), seams(Vn, T, UVn, nf, lambda v: pos2old[tuple(Vn[v])])
        key = lambda e: tuple(e["key"])
        sb = {key(e) for e in before if e.get("seam")}; sa = [e for e in after if e.get("seam")]
        R["uvAcrossSiteEdges"][site] = {"before": before, "after": after, "seamEdgesBefore": len(sb), "seamEdgesAfter": len(sa),
                                        "seamEdgesAfterNotSeamBefore": [e for e in sa if key(e) not in sb],
                                        "maxJumpOnContinuousEdgesAfter": max((e["uvJumpTexel"] for e in after if "uvJumpTexel" in e and not e["seam"]), default=0.0)}
    REP["meshes"][name] = R
    print(name, "smoothing equal", R["smoothingExport"]["allEqual"], "split-on-smooth", R["smoothingExport"].get("smoothEdgesWithSplitNormals"),
          "drop old", R["dropSimulation"]["old"]["dropped"], R["dropSimulation"]["old"]["openEdgesAfterWeld"], "new", R["dropSimulation"]["new"]["dropped"], R["dropSimulation"]["new"]["openEdgesAfterWeld"],
          "map", {k: v for k, v in R["faceMap"].items() if k not in ("unchangedWithUvDiff",)}, "uvdiff", len(R["faceMap"]["unchangedWithUvDiff"]), flush=True)
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CALIB", {k: (v["dropped"], v["openEdgesAfterWeld"]) for k, v in REP.get("calibrationOnR1", {}).items()})
