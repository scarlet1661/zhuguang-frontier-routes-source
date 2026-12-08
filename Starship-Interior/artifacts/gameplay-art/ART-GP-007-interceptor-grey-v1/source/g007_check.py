# ART-GP-007-P1 interceptor greybox v1 (Claude): CPU checks on the exported files only (raw binary FBX in float64 + the JSON data), no Blender.
# Writes reports/units-mesh.json, bounds.json, connections.json, roundtrip-raw.json, data-checks.json and summary.json.
# UE assembly coordinates = FBX file value x (1, -1, 1) + assembly.json translation.  Winding / volume signs are taken in the FBX file's
# right-handed frame (UE's importer mirrors Y and flips the winding with it).
# Usage: python g007_check.py <work out dir> <reports dir> <contract json>
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from g007_fbx import component
OUT, RD, CONTRACT = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(RD, exist_ok=True)
A = json.load(open(os.path.join(OUT, "data", "assembly.json"), encoding="utf-8")); MK = json.load(open(os.path.join(OUT, "data", "markers.json"), encoding="utf-8"))
CO = json.load(open(os.path.join(OUT, "data", "collision-proposal.json"), encoding="utf-8")); D = np.load(os.path.join(OUT, "data", "design.npz"))
K = json.load(open(CONTRACT, encoding="utf-8")); IDS = K["deliverable"]["components"]; MIR = np.array([1.0, -1.0, 1.0])
CRIT = {}
def crit(name, ok, detail): CRIT[name] = {"pass": bool(ok), "detail": detail}; print("CHECK", "PASS" if ok else "FAIL", name, detail if len(str(detail)) < 200 else "", flush=True)
def r(x, n=4): return round(float(x), n)
def js(o): return bool(o) if isinstance(o, np.bool_) else (int(o) if isinstance(o, np.integer) else float(o))
cross, dot = np.cross, lambda a, b: (a * b).sum(-1)
# ---------------------------------------------------------------- per component: units, transforms, topology
M, UM = {}, {"method": "raw binary FBX, float64", "components": {}}
for cid in IDS:
    c = A["components"][cid]; m = component(os.path.join(OUT, c["fbx"])); M[cid] = m; t = np.array(c["localTransform"]["translationCm"], float)
    lcl = {k: [float(x) for x in m["lcl"].get(k, [0, 0, 0] if k != "Lcl Scaling" else [1, 1, 1])[:3]] for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
    gs = {k: (m["global"][k][0] if k in m["global"] else None) for k in ("UnitScaleFactor", "OriginalUnitScaleFactor", "UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign", "CoordAxis", "CoordAxisSign")}
    V, T = m["vertices"], m["triangles"]; E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    ue_, cnt = np.unique(E, axis=0, return_counts=True); Dd = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    dset = set(map(tuple, Dd)); dup_dir = len(Dd) - len(dset); opp = sum(1 for a, b in dset if (b, a) not in dset)
    par = list(range(len(V)))
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, cc in T: par[fd(a)] = fd(b); par[fd(b)] = fd(cc)
    lab = np.array([fd(i) for i in range(len(V))]); shells = []
    for u in np.unique(lab[T[:, 0]]):
        Ts = T[lab[T[:, 0]] == u]; P = V[Ts]; vol = float(dot(P[:, 0], cross(P[:, 1], P[:, 2])).sum() / 6.0); shells.append({"triangles": int(len(Ts)), "vertices": int(len(np.unique(Ts))), "volumeCm3FileFrame": r(vol, 1)})
    L32 = V.astype(np.float32).astype(np.float64)[T]; cr = cross(L32[:, 1] - L32[:, 2], L32[:, 0] - L32[:, 2]); cr2 = dot(cr, cr); area = .5 * np.sqrt(cr2)
    UM["components"][cid] = {"fbx": c["fbx"], "modelName": m["modelName"], "fbxVersion": m["fbxVersion"], "globalSettings": gs, "lcl": lcl, "vertices": int(len(V)),
        "triangles": int(len(T)), "materials": m["materials"], "triangleMaterials": {n: m["triMaterial"].count(n) for n in m["materials"]}, "uvLayers": m["uvLayers"], "normalLayers": m["normalLayers"],
        "edges": int(len(ue_)), "boundaryEdges": int((cnt == 1).sum()), "nonManifoldEdges": int((cnt > 2).sum()), "duplicateDirectedEdges": int(dup_dir), "unpairedDirectedEdges": int(opp),
        "shells": shells, "minTriangleAreaCm2": r(area.min(), 6), "minUeCross2": float(cr2.min()), "ueDegenerateTriangles(cross2<1e-8)": int((cr2 < 1e-8).sum())}
U = UM["components"]
crit("fbxUnitScale1Cm", all(u["globalSettings"]["UnitScaleFactor"] == 1.0 for u in U.values()), {k: u["globalSettings"]["UnitScaleFactor"] for k, u in U.items()})
def axis_only(u):                                              # Blender's -Y-forward axis convention as in the accepted DETAIL-02/03 and engineer r2 FBX
    l, g = u["lcl"], u["globalSettings"]
    return l["Lcl Translation"] == [0, 0, 0] and l["Lcl Scaling"] == [1, 1, 1] and np.allclose(l["Lcl Rotation"], [0, 0, 180], atol=1e-4) and \
        (g["UpAxis"], g["UpAxisSign"], g["FrontAxis"], g["FrontAxisSign"], g["CoordAxis"], g["CoordAxisSign"]) == (2, 1, 1, 1, 0, -1)
crit("modelNodesAxisConventionOnly", all(axis_only(u) for u in U.values()),
     "every model: Lcl Translation 0, Scaling 1, Rotation (0,0,180) with GlobalSettings Coord -X / Front +Y / Up +Z = Blender's -Y-forward export, same as the accepted static meshes; UE = file x (1,-1,1)")
crit("oneMeshPerComponent", all(u["modelName"] == "SM_GP007_" + k for k, u in U.items()), "model names SM_GP007_<id>")
crit("closedManifold", all(u["boundaryEdges"] == 0 and u["nonManifoldEdges"] == 0 for u in U.values()), {k: [u["boundaryEdges"], u["nonManifoldEdges"]] for k, u in U.items()})
crit("consistentWinding", all(u["duplicateDirectedEdges"] == 0 and u["unpairedDirectedEdges"] == 0 for u in U.values()), "every edge used once in each direction")
crit("outwardNormals", all(s["volumeCm3FileFrame"] > 0 for u in U.values() for s in u["shells"]), "every shell has positive enclosed volume in the FBX right-handed frame")
crit("noZeroAreaFaces", all(u["ueDegenerateTriangles(cross2<1e-8)"] == 0 and u["minTriangleAreaCm2"] >= 1e-4 for u in U.values()), {k: u["minTriangleAreaCm2"] for k, u in U.items()})
tri_total = sum(u["triangles"] for u in U.values()); mats = sorted({n for u in U.values() for n in u["materials"]})
crit("triangleBudget", tri_total <= K["deliverable"]["maxTotalTrianglesLOD0"], {"total": tri_total, "limit": K["deliverable"]["maxTotalTrianglesLOD0"]})
crit("materialSlots", len(mats) <= 3, mats)
UM["totals"] = {"triangles": tri_total, "materials": mats}
json.dump(UM, open(os.path.join(RD, "units-mesh.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
# ---------------------------------------------------------------- roundtrip (raw): file + translation vs the design vertices saved by the build
RT = {"method": "FBX vertices x (1,-1,1) + assembly translation vs the build's design vertices (Blender float32 local + pivot, converted to UE); Kabsch rotation", "components": {}}
W = {}
for cid in IDS:
    t = np.array(A["components"][cid]["localTransform"]["translationCm"], float); Wc = M[cid]["vertices"] * MIR + t; W[cid] = Wc; Dv = D[cid + "_V"] * MIR
    same = Wc.shape == Dv.shape; err = float(np.abs(Wc - Dv).max()) if same else None; ang = None
    if same:
        a, b = Wc - Wc.mean(0), Dv - Dv.mean(0); u_, s_, vt = np.linalg.svd(a.T @ b); dd = np.sign(np.linalg.det(vt.T @ u_.T)); Rk = vt.T @ np.diag([1, 1, dd]) @ u_.T
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(Rk) - 1) / 2))))
    RT["components"][cid] = {"vertexCountMatch": bool(same), "maxPositionErrorCm": err, "rotationErrorDeg": ang, "pivotCm": A["components"][cid]["localTransform"]["translationCm"],
                             "pivotVsDesignCm": r(np.abs(np.array(A["components"][cid]["localTransform"]["translationCm"]) - D[cid + "_pivot"] * MIR).max(), 6)}
crit("roundtripRaw", all(v["vertexCountMatch"] and v["maxPositionErrorCm"] <= .1 and v["rotationErrorDeg"] <= .1 for v in RT["components"].values()),
     {k: [v["maxPositionErrorCm"], v["rotationErrorDeg"]] for k, v in RT["components"].items()})
json.dump(RT, open(os.path.join(RD, "roundtrip-raw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
# ---------------------------------------------------------------- bounds
ALL = np.vstack([W[c] for c in IDS]); mn, mx = ALL.min(0), ALL.max(0); lim = K["scaleSample"]["maxClosedBoundsCm"]; S = 100 * K["scaleSample"]["proportionalScaleFromConcept"]
BO = {"closedPose": {"minCm": [r(x) for x in mn], "maxCm": [r(x) for x in mx], "sizeCm": [r(x) for x in mx - mn], "centreCm": [r(x, 6) for x in (mn + mx) / 2]},
      "contractMaxClosedBoundsCm": lim, "toleranceCm": 0.001,
      "expectedProportional": {"lengthCm": 17.35 * S, "widthCm": 9.6 * S, "heightConceptDeployedDoorsCm": 3.92 * S, "heightConceptStowedCm": (3.3 + .45) * S,
                               "note": "concept 3.92 m height includes the deployed bay doors hanging to z -0.62; the closed pose bottom is the housing floor"},
      "components": {c: {"minCm": [r(x) for x in W[c].min(0)], "maxCm": [r(x) for x in W[c].max(0)]} for c in IDS}}
crit("boundsCentredOnOrigin", np.abs((mn + mx) / 2).max() <= 0.01, BO["closedPose"]["centreCm"])
crit("boundsWithinContract", all(mn[i] >= lim["min"][i] - .001 and mx[i] <= lim["max"][i] + .001 for i in range(3)), {"size": BO["closedPose"]["sizeCm"]})
crit("length12m", abs((mx - mn)[0] - 1200) <= .01, r((mx - mn)[0]))
# ---------------------------------------------------------------- shells in assembly coordinates
SH = []                                                        # (component, shell index, triangles UE (n,3,3), file-frame triangles for volume)
for cid in IDS:
    V, T = M[cid]["vertices"], M[cid]["triangles"]; par = list(range(len(V)))
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, cc in T: par[fd(a)] = fd(b); par[fd(b)] = fd(cc)
    lab = np.array([fd(i) for i in range(len(V))]); tl = lab[T[:, 0]]
    for k, u in enumerate(np.unique(tl)):
        Ts = T[tl == u]; SH.append({"component": cid, "shell": k, "tris": W[cid][Ts], "mats": [M[cid]["triMaterial"][i] for i in np.nonzero(tl == u)[0]],
                                    "nverts": int(len(np.unique(Ts)))})
def seg_hits(E, T, chunk=256):                                 # segments (m,2,3) crossing triangles (n,3,3), strictly inside both
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = 0
    for s in range(0, len(E), chunk):
        a = E[s:s + chunk, 0][:, None, :]; d = (E[s:s + chunk, 1] - E[s:s + chunk, 0])[:, None, :]
        p = cross(d, e2[None]); det = dot(e1[None], p); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        sv = a - T[None, :, 0]; u = dot(sv, p) * inv; q = cross(sv, e1[None]); v = dot(d, q) * inv; tt = dot(e2[None], q) * inv
        n += int((ok & (u > 1e-9) & (v > 1e-9) & (u + v < 1 - 1e-9) & (tt > 1e-9) & (tt < 1 - 1e-9)).sum())
    return n
def edges_of(tris): return np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
def pt_seg(P, a, b):
    ab = b - a; t = np.clip(dot(P - a, ab) / np.maximum(dot(ab, ab), 1e-30), 0, 1); return np.linalg.norm(P - (a + t[..., None] * ab), axis=-1)
def pt_tri(P, T, chunk=128):                                   # min distance from points (m,3) to triangles (n,3,3)
    best = np.inf; a, b, c = T[:, 0], T[:, 1], T[:, 2]; nn = cross(b - a, c - a); nn = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-30)[:, None]
    for s in range(0, len(P), chunk):
        Pm = P[s:s + chunk][:, None, :]; dpl = dot(Pm - a, nn); pr = Pm - dpl[..., None] * nn
        side = lambda x, y: dot(cross(y - x, pr - x), nn)
        ins = (side(a, b) >= 0) & (side(b, c) >= 0) & (side(c, a) >= 0); d = np.where(ins, np.abs(dpl), np.inf)
        d = np.minimum(d, np.minimum(pt_seg(Pm, a, b), np.minimum(pt_seg(Pm, b, c), pt_seg(Pm, c, a)))); best = min(best, float(d.min()))
    return best
def ray(o, d, tris):
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; p = cross(d, e2); det = dot(e1, p); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    sv = o - tris[:, 0]; u = dot(sv, p) * inv; q = cross(sv, e1); v = dot(q, d) * inv; t = dot(e2, q) * inv
    return np.where(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9), t, np.inf)
def name_of(s): return "%s#%d" % (s["component"], s["shell"])
CN = {"method": "per shell pair with overlapping AABBs: edge-through-triangle crossings both ways (intersection = attached); otherwise min vertex-to-triangle distance both ways",
      "shells": [{"id": name_of(s), "triangles": len(s["tris"]), "vertices": s["nverts"], "aabbMinCm": [r(x, 2) for x in s["tris"].reshape(-1, 3).min(0)],
                  "aabbMaxCm": [r(x, 2) for x in s["tris"].reshape(-1, 3).max(0)]} for s in SH], "pairs": []}
adj = {name_of(s): set() for s in SH}; gaps = {}
for i in range(len(SH)):
    for j in range(i + 1, len(SH)):
        A1, B1 = SH[i]["tris"].reshape(-1, 3), SH[j]["tris"].reshape(-1, 3)
        if (A1.min(0) > B1.max(0) + 2).any() or (B1.min(0) > A1.max(0) + 2).any(): continue
        x = seg_hits(edges_of(SH[i]["tris"]), SH[j]["tris"]) + seg_hits(edges_of(SH[j]["tris"]), SH[i]["tris"])
        g = 0.0 if x else min(pt_tri(A1, SH[j]["tris"]), pt_tri(B1, SH[i]["tris"]))
        CN["pairs"].append({"a": name_of(SH[i]), "b": name_of(SH[j]), "edgeCrossings": x, "minGapCm": r(g)})
        if x: adj[name_of(SH[i])].add(name_of(SH[j])); adj[name_of(SH[j])].add(name_of(SH[i]))
        else: gaps[(name_of(SH[i]), name_of(SH[j]))] = g
HINGED = {"weapon_door_l", "weapon_door_r"}
float_sh = [s for s in adj if not adj[s] and s.split("#")[0] not in HINGED]
hinged = {s: min([g for (a, b), g in gaps.items() if s in (a, b)] or [None]) for s in adj if s.split("#")[0] in HINGED}
seen, stack = set(), [name_of(SH[0])]
while stack:
    s = stack.pop()
    if s in seen: continue
    seen.add(s); stack += list(adj[s])
for s, g in hinged.items():
    if g is not None and g <= 1.0: seen.add(s)
CN["attachedCluster"] = sorted(seen); CN["notAttached"] = sorted(set(adj) - seen); CN["hingedGapsCm"] = {k: r(v) for k, v in hinged.items()}; CN["floatingShells"] = float_sh
crit("noFloatingComponents", not float_sh and set(adj) == seen, {"floating": float_sh, "hingedGapsCm": CN["hingedGapsCm"]})
# coplanar overlaps (any orientation): parallel planes within 0.001 cm, convex clipping, > 1 mm^2
TT = np.vstack([s["tris"] for s in SH]); own = sum([[name_of(s)] * len(s["tris"]) for s in SH], [])
nrm = cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; off = dot(nrm, TT[:, 0])
def clip(sp, cp):
    for i in range(len(cp)):
        a, q = cp[i], cp[(i + 1) % len(cp)]; inp, sp = sp, []
        if not inp: break
        side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, rr = inp[j], inp[(j + 1) % len(inp)]; s1, s2 = side(p), side(rr)
            if s2 >= 0:
                if s1 < 0: t = s1 / (s1 - s2); sp.append((p[0] + t * (rr[0] - p[0]), p[1] + t * (rr[1] - p[1])))
                sp.append(rr)
            elif s1 >= 0: t = s1 / (s1 - s2); sp.append((p[0] + t * (rr[0] - p[0]), p[1] + t * (rr[1] - p[1])))
    return sp
def parea(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
hits, cand = [], 0
for i in range(len(TT)):
    dd = nrm[i + 1:] @ nrm[i]; cj = np.nonzero((np.abs(dd) > 1 - 1e-9) & (np.abs(off[i + 1:] - np.sign(dd) * off[i]) < 1e-3))[0] + i + 1
    for j in cj:
        cand += 1; e1 = TT[i, 1] - TT[i, 0]; e1 /= np.linalg.norm(e1); e2 = cross(nrm[i], e1)
        pa = [((p - TT[i, 0]) @ e1, (p - TT[i, 0]) @ e2) for p in TT[i]]; pb = [((p - TT[i, 0]) @ e1, (p - TT[i, 0]) @ e2) for p in TT[j]]
        ccw = lambda t: t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
        ar = parea(clip(ccw(pa), ccw(pb)))
        if ar > 0.01: hits.append({"a": own[i], "b": own[j], "areaMm2": r(ar * 100, 3)})
CN["coplanar"] = {"method": "all triangle pairs, |n.n'| > 1-1e-9 and plane offsets within 0.001 cm, convex clipping; hit if overlap > 1 mm^2", "coplanarPairs": cand, "hits": hits}
crit("noCoplanarOverlap", not hits, {"coplanarPairs": cand, "hits": len(hits)})
# apertures: rays into each named opening (closed pose and with the moving parts removed)
def first_hit(o, d, skip=()):
    best = (np.inf, None, None)
    for s in SH:
        if s["component"] in skip: continue
        t = ray(np.array(o, float), np.array(d, float), s["tris"]); k = int(np.argmin(t))
        if t[k] < best[0]: best = (float(t[k]), name_of(s), s["mats"][k])
    return {"distanceCm": r(best[0], 3), "shell": best[1], "material": best[2]}
mk = MK["markers"]; AP = {}
for k, comp, depth in (("thrust_main", "drive_main", 40), ("thrust_l", "drive_l", 30), ("thrust_r", "drive_r", 30)):
    p = np.array(mk[k]["positionCm"]); h = first_hit(p + 10 * np.array(mk[k]["forward"]), -np.array(mk[k]["forward"]))
    AP["exhaust_" + k.split("_")[1]] = {"ray": "from 10 cm outside the exit plane, inward along the nozzle axis", "expectThroatAtCm": 10 + depth, **h,
                                        "pass": h["material"] == "M_GP007_Grey_Dark" and abs(h["distanceCm"] - 10 - depth) < .05 and h["shell"].startswith(comp)}
for k in ("muzzle_l", "muzzle_r"):
    p = np.array(mk[k]["positionCm"]); o = p + np.array([20.0, 0, 0]); h1 = first_hit(o, [-1, 0, 0]); h2 = first_hit(o, [-1, 0, 0], skip=("weapon_barrels",))
    AP["barrel_port_" + k[-1]] = {"ray": "from 20 cm ahead of the muzzle, aft along the barrel axis", "closedPose": h1, "barrelsRemoved": h2,
                                  "pass": h1["shell"].startswith("weapon_barrels") and h1["material"] == "M_GP007_Grey_Dark" and abs(h1["distanceCm"] - 20) < .05
                                  and h2["shell"].startswith("weapon_body") and h2["material"] == "M_GP007_Grey_Dark"}
zfloor = BO["components"]["weapon_body"]["minCm"][2]
for s, dc in (("l", "weapon_door_l"), ("r", "weapon_door_r")):
    q = W[dc]; o = [q[:, 0].mean(), q[:, 1].mean(), zfloor - 10]; h1 = first_hit(o, [0, 0, 1]); h2 = first_hit(o, [0, 0, 1], skip=("weapon_door_l", "weapon_door_r", "weapon_barrels"))
    AP["weapon_bay_" + s] = {"ray": "from 10 cm under the bay floor, up through the %s door centre" % dc, "closedPose": h1, "doorsAndBarrelsRemoved": h2,
                             "pass": h1["shell"].startswith(dc) and h1["material"] == "M_GP007_Grey_Hull" and h2["shell"].startswith("weapon_body") and h2["material"] == "M_GP007_Grey_Dark"}
CN["apertures"] = AP; crit("aperturesHaveInnerWalls", all(v["pass"] for v in AP.values()), {k: v["pass"] for k, v in AP.items()})
json.dump(CN, open(os.path.join(RD, "connections.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
# ---------------------------------------------------------------- data: markers, hinges, collision proposal
DC = {"markers": {}, "hinges": {}, "collision": {}}
def inside(p, tris):
    t = ray(np.array(p, float), np.array([0.0, 0.0, 1.0]), tris); return int(np.isfinite(t).sum()) % 2 == 1
want = K["deliverable"]["markers"]; ok_m = set(mk) == set(want)
for k, v in mk.items():
    p, f = np.array(v["positionCm"]), np.array(v["forward"]); cid = v["component"]; Wc = W[cid]; e = {"unitForward": abs(np.linalg.norm(f) - 1) < 1e-9,
        "localMatches": np.abs(p - np.array(A["components"][cid]["localTransform"]["translationCm"]) - np.array(v["localToComponentCm"])).max() < 1e-3}
    if k.startswith("thrust") or k.startswith("muzzle"):
        near = Wc[(np.abs(Wc[:, 0] - p[0]) < .01) & (np.linalg.norm(Wc[:, 1:] - p[1:], axis=1) < (100 if k.startswith("thrust") else 6))]
        e["planeVertices"] = int(len(near)); e["offsetFromRingCentreCm"] = r(np.linalg.norm(near.mean(0) - p), 4) if len(near) else None; e["onCentre"] = bool(len(near) and e["offsetFromRingCentreCm"] < .05)
        e["pointsOutward"] = bool(f[0] < 0) if k.startswith("thrust") else bool(f[0] > 0)
    if k == "sensor_origin": e["insideFin"] = inside(p, np.vstack([s["tris"] for s in SH if s["component"] == "sensor"]))
    if "deployedCandidateCm" in v: e["deployedIsTravel"] = np.abs(np.array(v["deployedCandidateCm"]) - (p + A["hinges"]["weapon_barrels"]["rangeCm"][1] * f)).max() < 1e-3
    e["pass"] = all(x for x in e.values() if isinstance(x, (bool, np.bool_))); DC["markers"][k] = e
crit("markers", ok_m and all(e["pass"] for e in DC["markers"].values()), {k: e["pass"] for k, e in DC["markers"].items()})
def line_d(P, a, u): d = P - a; return np.linalg.norm(d - np.outer(d @ u, u), axis=1)
for cid in ("weapon_door_l", "weapon_door_r"):
    h = A["hinges"][cid]; a, u = np.array(h["pointCm"]), np.array(h["axis"]); Wc = W[cid]; fe = np.array(h["freeEdgeMidClosedCm"]); fo = np.array(h["freeEdgeMidOpen90Cm"])
    sgn = 1 if "_l" in cid else -1; ang = []; hits_h = []
    hous = [s for s in SH if s["component"] == "weapon_body" and s["nverts"] > 8][0]["tris"]; carr = np.vstack([s["tris"] for s in SH if s["component"] == "weapon_barrels"])
    for deg in range(5, 95, 5):                                # sampled sweep in the UE frame: rotate about +X so the inboard edge goes down
        th = math.radians(deg); d0 = Wc - a; sy = np.sign((fe - a)[1])
        Rm = np.array([[1, 0, 0], [0, math.cos(th), sy * math.sin(th)], [0, -sy * math.sin(th), math.cos(th)]]); Q = a + d0 @ Rm.T
        tri = Q[M[cid]["triangles"]]; x = seg_hits(edges_of(tri), hous) + seg_hits(edges_of(hous), tri) + seg_hits(edges_of(tri), carr) + seg_hits(edges_of(carr), tri)
        hits_h.append(x)
        if deg == 90: fe90 = a + (fe - a) @ Rm.T; bottom90 = float(Q[:, 2].min())
    DC["hinges"][cid] = {"hingeOnDoorEdgeVertices": int((line_d(Wc, a, u) < .01).sum()), "freeEdgeVertices": int((line_d(Wc, fe, u) < .01).sum()),
                         "pivotIsTranslation": np.abs(a - np.array(A["components"][cid]["localTransform"]["translationCm"])).max() < 1e-9,
                         "open90MatchesData": float(np.abs(fe90 - fo).max()) < .01, "open90FreeEdgeDownCm": r(a[2] - fe90[2], 3), "open90DoorBottomCm": r(bottom90, 3),
                         "sweepSamplesDeg": "5..90 step 5", "sweepEdgeCrossingsWithHousingOrCarriage": hits_h}
    DC["hinges"][cid]["pass"] = DC["hinges"][cid]["hingeOnDoorEdgeVertices"] >= 2 and DC["hinges"][cid]["freeEdgeVertices"] >= 2 and DC["hinges"][cid]["pivotIsTranslation"] \
        and DC["hinges"][cid]["open90MatchesData"] and sum(hits_h) == 0
h = A["hinges"]["weapon_barrels"]; tr = h["rangeCm"][1]; bt = [s for s in SH if s["component"] == "weapon_barrels"]; hous_s = [s for s in SH if s["component"] == "weapon_body" and s["nverts"] > 8][0]["tris"]
sl = []
for f in (.25, .5, .75, 1.0):
    x = 0
    for s in bt:
        tri = s["tris"] + np.array([tr * f, 0, 0]); x += seg_hits(edges_of(tri), hous_s) + seg_hits(edges_of(hous_s), tri)
    sl.append(x)
door_open_bottom = min(DC["hinges"][c]["open90DoorBottomCm"] for c in ("weapon_door_l", "weapon_door_r")); muz_front = max(mk[k]["deployedCandidateCm"][0] for k in ("muzzle_l", "muzzle_r"))
DC["hinges"]["weapon_barrels"] = {"slideSamples": [.25, .5, .75, 1.0], "edgeCrossingsWithHousing": sl, "pass": sum(sl) == 0,
                                  "note": "carriage stays engaged in the slide rail (a designed intersection), so only the housing shell is tested"}
DC["openCandidate"] = {"doorsAt90BottomCm": door_open_bottom, "deployedMuzzleFrontCm": r(muz_front), "closedBottomCm": BO["closedPose"]["minCm"][2],
                       "note": "open pose is a proposal: doors hang %.1f cm below the closed bottom; the contract box limits the closed pose only" % (BO["closedPose"]["minCm"][2] - door_open_bottom)}
crit("hingeProposalsConsistent", all(DC["hinges"][c]["pass"] for c in ("weapon_door_l", "weapon_door_r", "weapon_barrels")), {c: DC["hinges"][c]["pass"] for c in ("weapon_door_l", "weapon_door_r", "weapon_barrels")})
def qm(q):
    x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def in_box(P, b):
    R = np.column_stack([b["axes"][a] for a in "xyz"]); loc = (P - np.array(b["centreCm"])) @ R; return (np.abs(loc) <= np.array(b["halfExtentCm"]) + .01).all(1)
for b in CO["boxes"]:
    R = np.column_stack([b["axes"][a] for a in "xyz"]); DC["collision"][b["id"]] = {"orthonormal": float(np.abs(R.T @ R - np.eye(3)).max()) < 1e-3, "properRotation": np.linalg.det(R) > 0,
        "quatMatchesAxes": float(np.abs(qm(b["rotationQuatXYZW"]) - R).max()) < 1e-3, "volumeM3": r(8 * np.prod(b["halfExtentCm"]) / 1e6, 4)}
def surface_samples(tris, step=5.0):                           # barycentric grid on every triangle, about one point per 5 cm (at most 41 per edge)
    out = []
    for t in tris:
        L = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])); n = int(min(40, max(1, math.ceil(L / step))))
        ij = np.array([(i, j) for i in range(n + 1) for j in range(n + 1 - i)], float) / n; out.append(t[0] + ij[:, :1] * (t[1] - t[0]) + ij[:, 1:] * (t[2] - t[0]))
    return np.vstack(out)
cov = {}
for cid in IDS:
    P = surface_samples(W[cid][M[cid]["triangles"]]); any_box = np.zeros(len(P), bool); mapped = np.zeros(len(P), bool)
    for b in CO["boxes"]:
        m_ = in_box(P, b); any_box |= m_
        if cid in b["covers"]: mapped |= m_
    vol = sum(s_["volumeCm3FileFrame"] for s_ in U[cid]["shells"]) / 1e6; bv = sum(8 * np.prod(b["halfExtentCm"]) / 1e6 for b in CO["boxes"] if b["covers"][0] == cid)
    cov[cid] = {"surfaceSamples": int(len(P)), "uncoveredByMappedBoxes": int((~mapped).sum()), "uncoveredByAnyBox": int((~any_box).sum()), "meshVolumeM3": r(vol, 4),
                "boxesOwnedVolumeM3": r(bv, 4), "boxOverMeshVolume": r(bv / vol, 3) if bv else None}
DC["coverageMethod"] = "surface points on every triangle (about 5 cm grid) inside the union of the boxes that list the component in 'covers', 0.01 cm tolerance; volume ratio = owned boxes / closed mesh volume"
DC["coverage"] = cov
crit("collisionBoxesCoverParts", all(v["uncoveredByMappedBoxes"] == 0 for v in cov.values()) and all(all(x for x in v.values() if isinstance(x, (bool, np.bool_))) for v in DC["collision"].values()),
     {k: v["uncoveredByMappedBoxes"] for k, v in cov.items()})
crit("componentIds", set(A["components"]) == set(IDS), sorted(A["components"]))
json.dump(DC, open(os.path.join(RD, "data-checks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
json.dump(BO, open(os.path.join(RD, "bounds.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
SUM = {"criteria": CRIT, "passed": sum(v["pass"] for v in CRIT.values()), "total": len(CRIT), "allPass": all(v["pass"] for v in CRIT.values())}
json.dump(SUM, open(os.path.join(RD, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
print("G007_CHECK", "PASS" if SUM["allPass"] else "FAIL", SUM["passed"], "/", SUM["total"], flush=True)
