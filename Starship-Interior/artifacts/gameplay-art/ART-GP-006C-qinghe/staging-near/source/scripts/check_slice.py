# ART-GP-006A / 006B (Claude): checks on the DELIVERED files only (no Blender):
#   1 raw binary FBX in float64 (coplanar_raw_ref.parse_fbx / piece, the MAIN-161 reader that matches Codex's check_port_assembly):
#     horizontal coplanar overlaps > 1 mm2 within and between pieces, per LOD set (pieces without LOD1 join the LOD1 set); with
#     extra staging dirs (earlier slices of the same site) also LOD0 of this slice together with their LOD0
#   2 FBX <-> review OBJ: every FBX vertex mapped to site metres (UE local cm = 100 * (x, -y, z) + pivotUeCm; site B = (UE.y,
#     UE.x, UE.z) / 100) must coincide with the OBJ vertex set and vice versa (nearest-neighbour, float32 tolerance)
#   3 Codex's stellar_geometry (read-only import): static keep-out and fixed-orientation whole-hull sweep along the haven
#     departure polyline for every review OBJ and every collision proposal (triangles; boxes also through obb_sweep)
#   4 Codex-style vertex coverage: unique vertices of solid elements vs the union of all proposals
# Usage: python check_slice.py <staging dir> <unreal lab root> <out json> [<earlier slice staging dir> ...]
import sys, os, json, math, collections
import numpy as np
STAGE, LAB, OUTJ = sys.argv[1:4]; EXTRA = sys.argv[4:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
sys.path.insert(0, os.path.join(LAB, "Tools")); import stellar_geometry as geo
B = json.load(open(os.path.join(STAGE, "data", "build.json"), encoding="utf-8")); CT = json.loads(open(os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"), "rb").read().decode("utf-8-sig"))
HAV = next(p for p in CT["places"] if p["id"] == "haven"); VOLS = HAV["newSolidExclusionVolumesBlenderM"]; HULL = HAV["hullBlenderM"]; PATH = HAV["automaticDeparturePolylineBlenderM"]
def load_obj_tris(p):
    V, F = [], []
    for ln in open(p, encoding="utf-8"):
        w = ln.split()
        if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w and w[0] == "f": F.append([int(x) - 1 for x in w[1:4]])
    V = np.asarray(V); return V[np.asarray(F)]
def load_groups(p):
    V, G, cur = [], collections.OrderedDict(), None
    for ln in open(p, encoding="utf-8"):
        w = ln.split()
        if not w: continue
        if w[0] == "o": cur = w[1]; G[cur] = []
        elif w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w[0] == "f": G[cur].append([int(x) - 1 for x in w[1:4]])
    V = np.asarray(V); return {k: V[np.asarray(f)] for k, f in G.items()}
rep = {"coplanarRawFbx": {}, "fbxVsObj": {}, "keepoutAndSweep": {}, "codexControls": geo.controls()}
# ---- 1 raw FBX horizontal coplanar overlaps
SETS = [("LOD0", 0, [STAGE]), ("LOD1", 1, [STAGE])] + ([("LOD0_withEarlierSlices", 0, [STAGE] + EXTRA)] if EXTRA else [])
for label, lod, dirs in SETS:
    T = []
    for dr in dirs:
        for pc in json.load(open(os.path.join(dr, "data", "build.json"), encoding="utf-8"))["pieces"]:
            row = next((l for l in pc["lods"] if l["lod"] == lod), None) or (pc["lods"][0] if lod == 1 else None)
            if row is None: continue
            for i, t in enumerate(cr.piece(os.path.join(dr, row["fbxFile"]), pc["pivotUeCm"])):
                zs = [v[2] for v in t]
                if max(zs) - min(zs) <= 1e-6: T.append((pc["id"], i, cr.ccw(tuple((v[0], v[1]) for v in t)), sum(zs) / 3))
    grid = collections.defaultdict(list)
    for k, (_, _, t, z) in enumerate(T):
        for gx in range(math.floor(min(p[0] for p in t)), math.floor(max(p[0] for p in t)) + 1):
            for gy in range(math.floor(min(p[1] for p in t)), math.floor(max(p[1] for p in t)) + 1): grid[(gx, gy)].append(k)
    seen, hits = set(), []
    for cell in grid.values():
        for x in range(len(cell)):
            for y in range(x + 1, len(cell)):
                i, j = cell[x], cell[y]
                if (i, j) in seen or abs(T[i][3] - T[j][3]) > 1e-6: continue
                seen.add((i, j)); a, b = T[i][2], T[j][2]
                if max(p[0] for p in a) <= min(p[0] for p in b) or max(p[0] for p in b) <= min(p[0] for p in a): continue
                if max(p[1] for p in a) <= min(p[1] for p in b) or max(p[1] for p in b) <= min(p[1] for p in a): continue
                ar = cr.area(cr.clip(list(a), b))
                if ar > 1e-6: hits.append({"a": T[i][0], "b": T[j][0], "area_mm2": round(ar * 1e6, 4), "height_ue_cm": round(T[i][3] * 100, 3)})
    rep["coplanarRawFbx"][label] = {"horizontalTriangles": len(T), "pairsClipped": len(seen), "positiveAreaPairs": len(hits), "hits": hits[:20], "stagingDirs": len(dirs)}
# ---- 2 FBX vertices vs review OBJ (site metres), per piece and LOD
for pc in B["pieces"]:
    for l in pc["lods"]:
        top = cr.parse_fbx(os.path.join(STAGE, l["fbxFile"])); objs = cr.find(top, "Objects")[0][2]
        geom = [g for g in cr.find(objs, "Geometry") if g[1][2] == b"Mesh"][0]; Vr = np.asarray(cr.find(geom[2], "Vertices")[0][1][0], float).reshape(-1, 3)
        ue = np.stack([Vr[:, 0], -Vr[:, 1], Vr[:, 2]], 1) * 100 + np.asarray(pc["pivotUeCm"]); site = np.stack([ue[:, 1], ue[:, 0], ue[:, 2]], 1) / 100
        O = np.unique(load_obj_tris(os.path.join(STAGE, l["reviewObjFile"])).reshape(-1, 3), axis=0); S = np.unique(np.round(site, 6), axis=0)
        def nn(a, b):
            d = np.full(len(a), np.inf)
            for k in range(0, len(b), 2000): d = np.minimum(d, np.min(np.linalg.norm(a[:, None, :] - b[None, k:k + 2000, :], axis=2), axis=1))
            return float(d.max())
        rep["fbxVsObj"]["%s_LOD%d" % (pc["id"], l["lod"])] = {"fbxVertices": int(len(S)), "objVertices": int(len(O)), "maxFbxToObjM": round(nn(S, O), 6), "maxObjToFbxM": round(nn(O, S), 6)}
# ---- 3 keep-out + fixed-orientation sweep with Codex's module
def ks(T):
    return {"static": {"%d_%s" % (i, v["kind"]): int(len(geo.triangle_sweep(T, v["min"], v["max"])[0])) for i, v in enumerate(VOLS)},
            "sweep": {"seg%d" % i: int(len(geo.triangle_sweep(T, HULL["min"], HULL["max"], a, b)[0])) for i, (a, b) in enumerate(zip(PATH, PATH[1:]))}}
for pc in B["pieces"]:
    for l in pc["lods"]: rep["keepoutAndSweep"]["%s_LOD%d" % (pc["id"], l["lod"])] = ks(load_obj_tris(os.path.join(STAGE, l["reviewObjFile"])))
PG = load_groups(os.path.join(STAGE, "data", "collision_proposals.obj")); rows = json.load(open(os.path.join(STAGE, "data", "collision_proposals.json")))
rep["keepoutAndSweep"]["collision_proposals"] = ks(np.concatenate(list(PG.values())))
boxes = [r for r in rows if r["shape"] == "box"]
rep["keepoutAndSweep"]["proposalBoxesObb"] = {"boxes": len(boxes), "static": sorted({r["id"] for r in boxes for v in VOLS if geo.obb_sweep(r, v["min"], v["max"]) is not None}),
                                               "sweep": sorted({r["id"] for r in boxes for a, b in zip(PATH, PATH[1:]) if geo.obb_sweep(r, HULL["min"], HULL["max"], a, b) is not None})}
# ---- 4 Codex-style vertex coverage of solid elements (LOD0 OBJ vertices of solid elements = the mapped face sets)
def planes(T, pts):                                                                       # MAIN-171 hull fix: the hull faces' own planes,
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1); ok = L > 1e-12; n = n[ok] / L[ok, None]   # never shifted to the outermost point
    c = pts.mean(0); s = np.sign(((T[ok, 0] - c) * n).sum(1)); s[s == 0] = 1; n = n * s[:, None]; return n, (n * T[ok, 0]).sum(1)
SV = np.unique(np.concatenate([load_obj_tris(os.path.join(STAGE, l["reviewObjFile"])).reshape(-1, 3) for pc in B["pieces"] for l in pc["lods"]]), axis=0)
deco = []                                                                                 # decoration vertices are excluded through their recorded bounds
for mp in B["collisionMap"]:
    deco += [e["boundsSiteM"] for e in mp["elements"] if e["collisionRole"] == "decoration"]
isdeco = np.zeros(len(SV), bool)
for lo, hi in deco: isdeco |= np.all((SV >= np.asarray(lo) - 2e-3) & (SV <= np.asarray(hi) + 2e-3), 1)   # bounds are stored to 1 mm
X = SV[~isdeco]; d = np.full(len(X), np.inf)
for r in rows:
    if r["shape"] == "box": Bm, h = geo.obb_basis(r); q = np.abs((X - np.asarray(r["centre"])) @ Bm.T) - h; d = np.minimum(d, np.linalg.norm(np.maximum(q, 0), axis=1))
    else: P_ = np.asarray(r["pointsSiteM"]); n, dd = planes(PG[r["id"]], P_); d = np.minimum(d, np.maximum((X @ n.T - dd).max(1), 0))
rep["vertexCoverageAllLods"] = {"solidVertices": int(len(X)), "decorationVerticesExcluded": int(isdeco.sum()), "beyond": {str(t): int((d > t).sum()) for t in (.001, .01, .05, .25)}, "maxM": round(float(d.max()), 5)}
rep["passed"] = (all(v["positiveAreaPairs"] == 0 for v in rep["coplanarRawFbx"].values()) and all(max(v["maxFbxToObjM"], v["maxObjToFbxM"]) < 1e-3 for v in rep["fbxVsObj"].values())
                 and all(all(x == 0 for x in v["static"].values()) and all(x == 0 for x in v["sweep"].values()) for k, v in rep["keepoutAndSweep"].items() if k != "proposalBoxesObb")
                 and not rep["keepoutAndSweep"]["proposalBoxesObb"]["static"] and not rep["keepoutAndSweep"]["proposalBoxesObb"]["sweep"] and rep["vertexCoverageAllLods"]["beyond"]["0.001"] == 0)
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CHECK_SLICE passed", rep["passed"], json.dumps({"coplanar": {k: v["positiveAreaPairs"] for k, v in rep["coplanarRawFbx"].items()},
      "fbxVsObjMax": max(max(v["maxFbxToObjM"], v["maxObjToFbxM"]) for v in rep["fbxVsObj"].values()), "coverage": rep["vertexCoverageAllLods"],
      "boxes": rep["keepoutAndSweep"]["proposalBoxesObb"]}))
