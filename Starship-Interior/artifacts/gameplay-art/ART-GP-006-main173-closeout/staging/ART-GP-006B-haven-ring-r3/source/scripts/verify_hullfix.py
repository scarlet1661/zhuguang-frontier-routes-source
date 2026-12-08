# ART-GP-006 hull fix (Claude, MAIN-171): verification of the repair staging FROM THE FILES (re-read JSON / OBJ, no Blender).
# Per set (r4 haven / relay / meadow / mine; ART-GP-006A-r2; ART-GP-006B-r2):
#   1 every convex proposal: OBJ group triangles == pointsSiteM[hullFaces] exactly; closed (each directed edge once, its reverse
#     once), Euler V - E + F = 2, outward faces, exact convexity (no declared point strictly outside any face plane, rational
#     arithmetic), no degenerate face, Codex MAIN-171 support-plane residual (OBJ vertices snapped to the declared points)
#   2 every box proposal: OBJ triangles == box corners recomputed from the JSON (centre / half / axisX / axisZ) exactly
#   3 COMPLETE coverage (not sampled): every render-mesh triangle of a solid part lies in one of that part's proposals - all three
#     vertices inside the same box / convex hull (a convex set containing the vertices contains the triangle). Tolerance = the
#     review OBJ's own output rounding (r4: 4 decimals -> 1e-4 m incl. float32 build values; 006A / 006B: 6 decimals -> 2e-6 m)
#   4 Codex stellar_geometry (read-only import): static keep-out + fixed-orientation whole-hull sweep along the departure polyline
#     for mesh and proposal triangles, obb_sweep for boxes; negative control: r3's five intruding boxes must still be found
# Usage: python verify_hullfix.py <staging> <artifacts dir> <unreal lab root> <before json> <out json>
import sys, os, json, collections
import numpy as np
ST, ART, LAB, BEFORE, OUTJ = sys.argv[1:6]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import exact_hull as eh
sys.path.insert(0, os.path.join(LAB, "Tools")); import stellar_geometry as geo
CT = json.loads(open(os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"), "rb").read().decode("utf-8-sig"))
def groups(path):
    V, G, cur = [], collections.OrderedDict(), None
    for ln in open(path, encoding="utf-8"):
        w = ln.split()
        if not w: continue
        if w[0] == "o": cur = w[1]; G.setdefault(cur, [])
        elif w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w[0] == "f": G[cur].append([int(x.split("/")[0]) - 1 for x in w[1:4]])
    V = np.asarray(V); return {k: V[np.asarray(f)] for k, f in G.items() if f}
def box_tris(r):
    X = np.asarray(r["axisX"], float); Z = np.asarray(r["axisZ"], float); Y = np.cross(Z, X); h = np.asarray(r["half"], float); c = np.asarray(r["centre"], float)
    V = np.array([c + (sx * h[0]) * X + (sy * h[1]) * Y + (sz * h[2]) * Z for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[q[0]], V[q[i]], V[q[i + 1]]] for q in Q for i in (1, 2)])
def codex_residual(r, tri):                                                               # Review-StellarRepair.planes(), verbatim logic
    pts = np.asarray(r["pointsSiteM"], float); raw = tri.reshape(-1, 3); dist = np.linalg.norm(raw[:, None, :] - pts[None, :, :], axis=2); idx = dist.argmin(1)
    assert float(dist[np.arange(len(raw)), idx].max()) < .0002, "Proxy OBJ/point mismatch " + r["id"]
    t = pts[idx].reshape(-1, 3, 3); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); L = np.linalg.norm(n, axis=1); good = L > 1e-10; n = n[good] / L[good, None]; face = t[good, 0]
    n *= np.where(np.sum((face - pts.mean(0)) * n, axis=1) < 0, -1, 1)[:, None]; d = np.sum(face * n, axis=1); return float(np.max(np.max(pts @ n.T, axis=0) - d))
SETS = [("r4/haven", "haven", "r4-concept/data/proxies_haven_city.json", "r4-concept/data/haven_city_proxies.obj", "r4-concept/data/haven_city_collision-map.json", "stellar-concepts-main165-r4/data/haven_city_mesh.obj", 1e-4),
        ("r4/relay", "relay", "r4-concept/data/proxies_relay.json", "r4-concept/data/relay_proxies.obj", "r4-concept/data/relay_collision-map.json", "stellar-concepts-main165-r4/data/relay_mesh.obj", 1e-4),
        ("r4/meadow", "meadow", "r4-concept/data/proxies_meadow.json", "r4-concept/data/meadow_proxies.obj", "r4-concept/data/meadow_collision-map.json", "stellar-concepts-main165-r4/data/meadow_mesh.obj", 1e-4),
        ("r4/mine", "mine_surface", "r4-concept/data/proxies_mine.json", "r4-concept/data/mine_proxies.obj", "r4-concept/data/mine_collision-map.json", "stellar-concepts-main165-r4/data/mine_structures.obj", 1e-4),
        ("006A", "haven", "ART-GP-006A-haven-r2/data/collision_proposals.json", "ART-GP-006A-haven-r2/data/collision_proposals.obj", "ART-GP-006A-haven-r2/data/build.json", "ART-GP-006A-haven-r2/obj", 2e-6),
        ("006B", "haven", "ART-GP-006B-haven-ring-r2/data/collision_proposals.json", "ART-GP-006B-haven-ring-r2/data/collision_proposals.obj", "ART-GP-006B-haven-ring-r2/data/build.json", "ART-GP-006B-haven-ring-r2/obj", 2e-6)]
BF = json.load(open(BEFORE, encoding="utf-8"))["sets"]
rep = {"codexControls": geo.controls(), "sets": {}}
for label, place, pj, po, pm, mesh, tol in SETS:
    pl = next(p for p in CT["places"] if p["id"] == place); vols = pl["newSolidExclusionVolumesBlenderM"]; hull = pl["hullBlenderM"]; path = pl["automaticDeparturePolylineBlenderM"]
    rows = json.load(open(os.path.join(ST, pj))); PG = groups(os.path.join(ST, po)); byid = {r["id"]: r for r in rows}
    conv, boxes = [], []
    for r in rows:
        if r["shape"] == "convex":
            P = np.asarray(r["pointsSiteM"], float); F = np.asarray(r["hullFaces"], int); v = eh.verify(P, F)
            same = PG[r["id"]].shape == P[F].shape and bool(np.array_equal(PG[r["id"]], P[F]))
            conv.append({"id": r["id"], "points": len(P), "hullVertices": v["vertices"], "faces": v["faces"], "objEqualsJsonFaces": same, "closed": v["closed"], "euler": v["euler"],
                         "outward": v["outwardFloat"] and v["exactOutward"], "exactConvexAllPointsInside": v["exactConvexAllPointsInside"], "degenerateFaces": v["degenerateFaces"],
                         "minHeightM": v["minHeightM"], "minAreaM2": v["minAreaM2"], "residualFromHullFacesM": v["supportResidualM"], "codexResidualM": codex_residual(r, PG[r["id"]]), "ok": v["ok"] and same})
        elif r["shape"] == "box":
            bt = box_tris(r); boxes.append({"id": r["id"], "objEqualsJson": bool(PG[r["id"]].shape == bt.shape and np.array_equal(PG[r["id"]], bt))})
    # complete coverage of the render mesh by its own part's proposals
    if label.startswith("006"):                                                            # 006A / 006B: per-piece LOD OBJs, collision map in build.json
        B = json.load(open(os.path.join(ST, pm), encoding="utf-8")); pkg = os.path.join(ST, os.path.dirname(os.path.dirname(pm))); parts = []
        for mp in B["collisionMap"]:
            p = next(x for x in B["pieces"] if x["id"] == mp["part"])
            for l in p["lods"]: parts.append((mp, l["lod"], os.path.join(pkg, l["reviewObjFile"])))
        cov = {"triangles": 0, "uncovered": 0, "maxViolationM": 0.0, "byPart": {}}
        for mp, lod, objp in parts:
            V, Fc = [], []
            for ln in open(objp, encoding="utf-8"):
                w = ln.split()
                if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
                elif w and w[0] == "f": Fc.append([int(x) - 1 for x in w[1:4]])
            T = np.asarray(V)[np.asarray(Fc)]
            ids = sorted({c for e in mp["elements"] if e["collisionRole"] == "solid" for c in e["collisionIds"]})
            deco = [e["boundsSiteM"] for e in mp["elements"] if e["collisionRole"] == "decoration"]
            isdeco = np.zeros(len(T), bool)
            for lo, hi in deco: isdeco |= np.all(np.all((T >= np.asarray(lo) - 2e-3) & (T <= np.asarray(hi) + 2e-3), 2), 1)
            S = T[~isdeco]; best = np.full(len(S), np.inf)
            for c in ids:
                r = byid[c]; X = S.reshape(-1, 3)
                if r["shape"] == "box":
                    Xa = np.asarray(r["axisX"], float); Za = np.asarray(r["axisZ"], float); Bm = np.array([Xa, np.cross(Za, Xa), Za])
                    q = np.abs((X - np.asarray(r["centre"], float)) @ Bm.T) - np.asarray(r["half"], float); d = np.max(q, 1)
                else:
                    P = np.asarray(r["pointsSiteM"], float); F = np.asarray(r["hullFaces"], int); t = P[F]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
                    d = np.max(X @ n.T - (n * t[:, 0]).sum(1), 1)
                best = np.minimum(best, d.reshape(-1, 3).max(1))
            k = "%s_LOD%d" % (mp["part"], lod); cov["byPart"][k] = {"solidTriangles": int(len(S)), "uncovered": int((best > tol).sum()), "maxViolationM": float(max(best.max(), 0) if len(S) else 0)}
            cov["triangles"] += int(len(S)); cov["uncovered"] += int((best > tol).sum()); cov["maxViolationM"] = max(cov["maxViolationM"], cov["byPart"][k]["maxViolationM"])
        meshT = np.concatenate([np.asarray([[float(x) for x in ln.split()[1:4]] for ln in open(o, encoding="utf-8") if ln.startswith("v ")])[np.asarray([[int(x) - 1 for x in ln.split()[1:4]] for ln in open(o, encoding="utf-8") if ln.startswith("f ")])] for _, _, o in parts])
    else:                                                                                  # r4: one grouped mesh OBJ (unchanged base file) + collision map
        CM = json.load(open(os.path.join(ST, pm), encoding="utf-8")); MG = groups(os.path.join(ART, mesh))
        cov = {"triangles": 0, "uncovered": 0, "maxViolationM": 0.0, "worst": []}
        for p in CM["parts"]:
            if p["collisionRole"] != "solid": continue
            S = MG[p["id"]]; best = np.full(len(S), np.inf)
            for c in p["collisionIds"]:
                r = byid[c]; X = S.reshape(-1, 3)
                if r["shape"] == "box":
                    Xa = np.asarray(r["axisX"], float); Za = np.asarray(r["axisZ"], float); Bm = np.array([Xa, np.cross(Za, Xa), Za])
                    d = np.max(np.abs((X - np.asarray(r["centre"], float)) @ Bm.T) - np.asarray(r["half"], float), 1)
                elif r["shape"] == "convex":
                    P = np.asarray(r["pointsSiteM"], float); F = np.asarray(r["hullFaces"], int); t = P[F]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
                    d = np.max(X @ n.T - (n * t[:, 0]).sum(1), 1)
                else: d = np.zeros(len(X))                                                 # triangleSurface = the same triangles
                best = np.minimum(best, d.reshape(-1, 3).max(1))
            cov["triangles"] += len(S); cov["uncovered"] += int((best > tol).sum()); m = float(max(best.max(), 0))
            if m > cov["maxViolationM"]: cov["maxViolationM"] = m
            if (best > tol).any(): cov["worst"].append({"part": p["id"], "uncovered": int((best > tol).sum()), "maxViolationM": m})
        meshT = np.concatenate(list(MG.values()))
    PT = np.concatenate(list(PG.values()))
    ks = lambda T: {"static": [int(len(geo.triangle_sweep(T, v["min"], v["max"])[0])) for v in vols], "sweep": [int(len(geo.triangle_sweep(T, hull["min"], hull["max"], a, b)[0])) for a, b in zip(path, path[1:])]}
    bx = [r for r in rows if r["shape"] == "box"]
    keep = {"mesh": ks(meshT), "proposals": ks(PT), "boxObbStatic": sorted({r["id"] for r in bx for v in vols if geo.obb_sweep(r, v["min"], v["max"]) is not None}),
            "boxObbSweep": sorted({r["id"] for r in bx for a, b in zip(path, path[1:]) if geo.obb_sweep(r, hull["min"], hull["max"], a, b) is not None})}
    before = {x["id"]: x["codexResidualM"] for x in BF[label]["proxies"]} if label in BF else {}
    worst_after = max(conv, key=lambda x: x["codexResidualM"]) if conv else None
    s = {"convex": len(conv), "convexAllOk": all(c["ok"] for c in conv), "boxes": len(boxes), "boxesObjEqualJson": all(b["objEqualsJson"] for b in boxes),
         "maxCodexResidualBeforeM": max(before.values()) if before else None, "worstBefore": max(before, key=before.get) if before else None,
         "maxCodexResidualAfterM": worst_after["codexResidualM"] if worst_after else None, "worstAfter": worst_after["id"] if worst_after else None,
         "maxResidualFromHullFacesAfterM": max([c["residualFromHullFacesM"] for c in conv] or [0]), "minFaceHeightM": min([c["minHeightM"] for c in conv] or [0]),
         "coverage": cov, "coverageToleranceM": tol, "keepout": keep, "convexDetail": conv,
         "beforeAfter": [{"id": c["id"], "codexResidualBeforeM": before.get(c["id"]), "codexResidualAfterM": c["codexResidualM"]} for c in conv]}
    s["clear"] = all(x == 0 for v in (keep["mesh"], keep["proposals"]) for k in ("static", "sweep") for x in v[k]) and not keep["boxObbStatic"] and not keep["boxObbSweep"]
    rep["sets"][label] = s
    print("SET", label, {k: s[k] for k in ("convex", "convexAllOk", "boxesObjEqualJson", "maxCodexResidualBeforeM", "worstBefore", "maxCodexResidualAfterM", "clear")}, "coverage", {k: cov[k] for k in ("triangles", "uncovered", "maxViolationM")})
neg = []
for sid, place in (("haven_city", "haven"), ("relay", "relay"), ("meadow", "meadow")):
    pb = next(p for p in CT["places"] if p["id"] == place)["protectedOriginalAssemblyBlenderM"]
    neg += ["%s/%s" % (place, r["name"]) for r in json.load(open(os.path.join(ART, "stellar-concepts-main165-r3", "data", "proxies_%s.json" % sid))) if geo.obb_sweep(r, pb["min"], pb["max"]) is not None]
rep["negativeControlR3"] = {"found": sorted(neg), "reproduced": sorted(neg) == sorted(["relay/service_trusses", "relay/hangar_link", "relay/berth_sign", "meadow/hangar_link", "meadow/berth_sign"])}
rep["passed"] = rep["negativeControlR3"]["reproduced"] and all(s["convexAllOk"] and s["boxesObjEqualJson"] and s["clear"] and s["coverage"]["uncovered"] == 0 for s in rep["sets"].values())
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("VERIFY_HULLFIX passed", rep["passed"], rep["negativeControlR3"])
