# ART-GP-006C (Claude): checks of a delivered Qinghe pack on its own files (CPU only, no engine):
#   1 keep-outs        every LOD mesh triangle and every collision proposal of the pack against the agri_surface exclusion volumes of
#                      contract revision 2 plus the r2 approach corridor / descent column (Codex stellar_geometry.triangle_sweep, static),
#                      and the fixed-orientation hull envelope swept along the automatic departure polyline (continuous)
#   2 coverage         complete triangle coverage of every facility LOD: a triangle counts as covered when all three corners lie in ONE
#                      proposal of its piece; the rest must lie inside a decoration element's bounds (listed) - terrain chunks collide
#                      with their own triangles (identity of the OBJ named by each triangleSurface row is checked)
#   3 delivered pad    exact triangle intersection (edge vs triangle, float64) between the pack and the DELIVERED ART-GP-005 pieces
#                      installed under SurfacePorts162 (raw FBX, no importer): Floor, PadMarkings, CargoGuide, WalkGuide, Fence, ServiceDesk,
#                      VistaFarm (VistaGround / VistaHills are the pieces this terrain replaces and are reported separately)
#   4 raw coplanar     horizontal positive-area coplanar pairs (> 1 mm^2) on the RAW FBX of the pack together with the delivered 005 pad
#                      pieces - the Codex check_port_assembly rule, via coplanar_raw_ref.piece()
# Usage: python verify_006c.py <pack staging> <Starship-Unreal-Lab dir> <out json>
import sys, os, json, math, collections, hashlib
import numpy as np
ST, LAB, OUTJ = sys.argv[1:4]
sys.path.insert(0, os.path.join(LAB, "Tools")); import stellar_geometry as geo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr, proxy_tools as pt
CT = json.loads(open(os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"), "rb").read().decode("utf-8-sig")); AG = next(p for p in CT["places"] if p["id"] == "agri_surface")
VOL = [(v["kind"] + "_%d" % i, v["min"], v["max"]) for i, v in enumerate(AG["newSolidExclusionVolumesBlenderM"])] + [("approach_corridor_r2", (-30, -320, -1.05), (30, 30, 140.0)), ("descent_column_r2", (-16, -16, -1.05), (16, 16, 140.0))]
B = json.load(open(os.path.join(ST, "data", "build.json"), encoding="utf-8")); PROX = json.load(open(os.path.join(ST, "data", "collision_proposals.json"), encoding="utf-8"))
EMP = os.path.join(ST, "data", "element-map.json"); EM = json.load(open(EMP, encoding="utf-8"))["lods"] if os.path.exists(EMP) else None
NEAR = os.path.join(os.path.dirname(os.path.abspath(ST)), "staging-near"); BN = json.load(open(os.path.join(NEAR, "data", "build.json"), encoding="utf-8")) if B.get("pack") == "far" else None
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def obj(p):
    V, F = [], []
    for ln in open(p, encoding="utf-8"):
        if ln.startswith("v "): V.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith("f "): F.append([int(x.split("/")[0]) - 1 for x in ln.split()[1:4]])
    return np.asarray(V)[np.asarray(F)]
rep = {"pack": B.get("pack"), "pieces": len(B["pieces"]), "contractRevision": CT["revision"]}
# ---------------------------------------------------------------- 1 keep-outs + departure sweep
MESH = {}
for pc in B["pieces"]:
    for l in pc["lods"]: MESH[(pc["id"], l["lod"])] = obj(os.path.join(ST, l["reviewObjFile"]))
def props_tris():
    T = []
    for r in PROX:
        if r["shape"] == "box": T.append(pt.box_tris(r))
        elif r["shape"] == "convex": P = np.asarray(r["pointsSiteM"]); T.append(P[np.asarray(r["hullFaces"])])
    return np.concatenate(T) if T else np.zeros((0, 3, 3))
U = np.concatenate(list(MESH.values())); UP = props_tris(); path = AG["automaticDeparturePolylineBlenderM"]; hull = AG["hullBlenderM"]
rep["keepouts"] = {"meshTriangles": int(len(U)), "proposalTriangles": int(len(UP)),
                   "static": {n: {"mesh": int(len(geo.triangle_sweep(U, lo, hi)[0])), "proposals": int(len(geo.triangle_sweep(UP, lo, hi)[0])) if len(UP) else 0} for n, lo, hi in VOL},
                   "departureSweep": [{"from": a, "to": b, "mesh": int(len(geo.triangle_sweep(U, hull["min"], hull["max"], a, b)[0])), "proposals": int(len(geo.triangle_sweep(UP, hull["min"], hull["max"], a, b)[0])) if len(UP) else 0}
                                      for a, b in zip(path, path[1:])]}
rep["keepouts"]["passed"] = all(v["mesh"] == 0 and v["proposals"] == 0 for v in rep["keepouts"]["static"].values()) and all(s["mesh"] == 0 and s["proposals"] == 0 for s in rep["keepouts"]["departureSweep"])
# ---------------------------------------------------------------- 2 coverage
H = pt.Hulls([r for r in PROX if r["shape"] == "convex"]); byPart = collections.defaultdict(list)
for r in PROX: byPart[r["partIds"][0]].append(r)
cmap = {m["part"]: m for m in B["collisionMap"]}; cov = {}
for pc in B["pieces"]:
    rows = byPart.get(pc["id"], [])
    if any(r["shape"] == "triangleSurface" for r in rows):
        r = rows[0]; f = r["source"].split(" ")[0]; cov[pc["id"]] = {"kind": "surface", "sourceObj": f, "objMatchesLod0": f == next(l["reviewObjFile"] for l in pc["lods"] if l["lod"] == 0), "triangles": r["triangles"],
                                                                 "trianglesInObj": int(len(MESH[(pc["id"], 0)]))}
        continue
    deco = [e for e in cmap[pc["id"]]["elements"] if e["collisionRole"] == "decoration"]
    for l in pc["lods"]:
        T = MESH[(pc["id"], l["lod"])]; pts = T.reshape(-1, 3); inside = np.zeros((len(pts), len(rows)), bool)
        for j, r in enumerate(rows):
            d = pt.outside_box(r, pts) if r["shape"] == "box" else H.outside(r["id"], pts); inside[:, j] = d <= 2e-6
        tri3 = inside.reshape(len(T), 3, len(rows)).all(1) if rows else np.zeros((len(T), 0), bool); tri_in = tri3.any(1) if rows else np.zeros(len(T), bool)
        if EM is not None:                                                                # MAIN-176: exact element of every triangle (generator element map), no bounds exclusion
            em = EM[os.path.splitext(os.path.basename(l["reviewObjFile"]))[0]]; assert em["triangles"] == len(T), l["reviewObjFile"]
            el = np.empty(len(T), object); role = np.empty(len(T), object)
            for e in em["elements"]:
                for a, b in e["triangleRanges"]: el[a:b] = e["id"]; role[a:b] = e["role"]
            own = np.zeros(len(T), bool)
            for j, r in enumerate(rows): own |= tri3[:, j] & (el == r["elementId"])
            solid = role == "solid"
            cov["%s_LOD%d" % (pc["id"], l["lod"])] = {"triangles": int(len(T)), "solid": int(solid.sum()), "solidInOwnElementProposal": int((own & solid).sum()),
                                                       "solidOnlyInOtherElementProposal": int((tri_in & ~own & solid).sum()), "uncovered": int((~tri_in & solid).sum()),
                                                       "decoration": int((~solid).sum()), "decorationElements": sorted(set(el[~solid])),
                                                       "decorationProud": {e["id"]: [e.get("maxProudOfSolidProxiesM"), e.get("proudMeasuredAgainst")] for e in deco}}
            continue
        rest = T[~tri_in]; in_deco = np.zeros(len(rest), bool)
        for e in deco:
            lo, hi = np.asarray(e["boundsSiteM"][0]) - 2e-3, np.asarray(e["boundsSiteM"][1]) + 2e-3; in_deco |= np.all((rest >= lo) & (rest <= hi), axis=(1, 2))
        cov["%s_LOD%d" % (pc["id"], l["lod"])] = {"triangles": int(len(T)), "coveredByOneProposal": int(tri_in.sum()), "decorationBounds": int(in_deco.sum()), "uncovered": int((~in_deco).sum())}
rep["coverage"] = {"pieces": cov, "passed": all((v.get("uncovered", 0) == 0 and v.get("solidOnlyInOtherElementProposal", 0) == 0) if v.get("kind") != "surface" else (v["objMatchesLod0"] and v["triangles"] == v["trianglesInObj"]) for v in cov.values()),
                   "method": "exact element of every triangle from data/element-map.json: a solid triangle must lie (all three corners) in a proposal of ITS OWN element; decoration triangles are those of decoration elements only"
                   if EM is not None else "facility triangles not inside one proposal are accounted to decoration ELEMENT bounds (exclusion by bounds, not a per-triangle element proof)"}
# ---------------------------------------------------------------- 3 intersections with the delivered pad pieces
plan = json.loads(open(os.path.join(LAB, "SourceData", "SurfacePorts162", "import-plan.json"), "rb").read().decode("utf-8-sig")); port = next(p for p in plan["ports"] if p["id"] == "agri_surface")
D = {}
for pc in port["pieces"]:
    f = os.path.join(LAB, "SourceData", "SurfacePorts162", "AGP005", pc["fbx"]); t = np.asarray(cr.piece(f, pc["pivot_ue_cm"]))            # UE local metres
    D[pc["name"]] = {"sha256": sha(f), "shaMatchesPlan": sha(f) == pc["sha256"], "T": t[:, :, [1, 0, 2]]}                          # -> site (Blender) metres
def seg_tri(P0, P1, T):
    d = P1 - P0; e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-12; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = P0 - T[:, 0]; u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (d * q).sum(1); t = f * (e2 * q).sum(1)
    return ok & (u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)
def intersect(TA, TB, want_idx=False):
    la, ha = TA.min(1), TA.max(1); lb, hb = TB.min(1), TB.max(1); n = 0; region = None; idx = set()
    if len(TB) > 20000:                                                                     # big terrain chunk: keep only B triangles near A's bounds
        keep = np.all((lb <= ha.max(0)) & (hb >= la.min(0)), 1); TB, lb, hb = TB[keep], lb[keep], hb[keep]
    for s in range(0, len(TA), 300):
        ov = np.all((la[s:s + 300, None] <= hb[None]) & (ha[s:s + 300, None] >= lb[None]), 2); i, j = np.nonzero(ov)
        if not len(i): continue
        A, Bt = TA[i + s], TB[j]; hit = np.zeros(len(i), bool)
        for X, Y in ((A, Bt), (Bt, A)):
            for k in range(3): hit |= seg_tri(X[:, k], X[:, (k + 1) % 3], Y)
        if hit.any():
            n += int(len(np.unique(i[hit]))); idx |= set((i[hit] + s).tolist()); P = A[hit].reshape(-1, 3); r = [P.min(0), P.max(0)]
            region = r if region is None else [np.minimum(region[0], r[0]), np.maximum(region[1], r[1])]
    out = (len(idx), ([region[0].round(3).tolist(), region[1].round(3).tolist()] if region is not None else None))
    return out + (sorted(idx),) if want_idx else out
inter = []
for pc in B["pieces"]:
    TA = MESH[(pc["id"], 0)]
    for name, d in D.items():
        la, ha = TA.reshape(-1, 3).min(0), TA.reshape(-1, 3).max(0); lb, hb = d["T"].reshape(-1, 3).min(0), d["T"].reshape(-1, 3).max(0)
        if np.any(la > hb) or np.any(lb > ha): continue
        n, region = intersect(TA, d["T"])
        if n: inter.append({"pack": pc["id"], "delivered": name, "intersectingPackTriangles": n, "regionSiteM": region})
REPLACED = ("SM_AGP005_VistaGround", "SM_AGP005_VistaHills")
EXPECTED = lambda h: "_Terrain_" in h["pack"] and h["delivered"] == "SM_AGP005_Floor"
rep["deliveredPad"] = {"pieces": {k: {"sha256": v["sha256"], "matchesImportPlan": v["shaMatchesPlan"]} for k, v in D.items()}, "intersections": inter,
                       "unexpected": [h for h in inter if not EXPECTED(h) and h["delivered"] not in REPLACED],
                       "rule": "terrain x Floor is expected: the slab is z -2.155 .. -1.655 m and the new ground at -2.12 m runs inside it (3.5 cm over the slab bottom, 46.5 cm under the pad top); VistaGround / VistaHills are replaced, not kept"}
rep["deliveredPad"]["passed"] = not rep["deliveredPad"]["unexpected"]
# ---------------------------------------------------------------- 3b far pack: exact intersections with the DELIVERED (locked) near pack, LOD0 review OBJ of every near piece
if BN is not None:
    NM = {pc["id"]: obj(os.path.join(NEAR, next(l for l in pc["lods"] if l["lod"] == 0)["reviewObjFile"])) for pc in BN["pieces"]}
    GROUNDED = {"piers", "abutment", "tower", "legs"}; nh = []
    for pc in B["pieces"]:
        TA = MESH[(pc["id"], 0)]; ta = "_Terrain_" in pc["id"]; la, ha = TA.reshape(-1, 3).min(0), TA.reshape(-1, 3).max(0)
        for nid, TB in NM.items():
            tb = "_Terrain_" in nid
            if ta and tb: continue                                                          # terrain / terrain share their seam edges: compared vertex by vertex in the seam report
            lb, hb = TB.reshape(-1, 3).min(0), TB.reshape(-1, 3).max(0)
            if np.any(la > hb) or np.any(lb > ha): continue
            n, region, idx = intersect(TA, TB, True)
            if not n: continue
            if EM is not None and not ta:
                em = EM["%s_LOD0" % pc["id"]]; el = np.empty(em["triangles"], object)
                for e in em["elements"]:
                    for a, b in e["triangleRanges"]: el[a:b] = e["id"]
                els = dict(collections.Counter(el[idx].tolist()))
            else: els = {"terrain": n}
            nh.append({"far": pc["id"], "near": nid, "intersectingFarTriangles": n, "byFarElement": els, "regionSiteM": region, "expected": bool(tb and set(els) <= GROUNDED)})
    rep["nearPack"] = {"nearSha256sumsSha256": sha(os.path.join(NEAR, "SHA256SUMS.txt")), "intersections": nh, "unexpected": [h for h in nh if not h["expected"]],
                       "rule": "a far element standing on the ground (viaduct piers / abutment) is sunk into the terrain by design, also where that terrain is a near chunk; anything else is unexpected; "
                               "terrain / terrain pairs are the seam (see the seam report)"}
    rep["nearPack"]["passed"] = not rep["nearPack"]["unexpected"]
# ---------------------------------------------------------------- 4 raw horizontal coplanar with the delivered pad pieces
def horizontal(path, pivot, name):
    out = []
    for i, t in enumerate(cr.piece(path, pivot)):
        zs = [v[2] for v in t]
        if max(zs) - min(zs) <= 1e-6: out.append((name, i, cr.ccw(tuple((v[0], v[1]) for v in t)), sum(zs) / 3))
    return out
KEPT = []
for name in D:
    if name in REPLACED: continue
    pcd = next(p for p in port["pieces"] if p["name"] == name); KEPT += horizontal(os.path.join(LAB, "SourceData", "SurfacePorts162", "AGP005", pcd["fbx"]), pcd["pivot_ue_cm"], name)
def coplanar_set(lod):                                                                    # one LOD set (LOD1 falls back to LOD0) + the kept pad pieces, as Codex
    T = list(KEPT)                                                                        # (far pack: + the delivered near pack's pieces in the same LOD set)
    for root, bj, tag in ((ST, B, ""),) + (((NEAR, BN, "near:"),) if BN is not None else ()):
        for pc in bj["pieces"]:
            l = next((x for x in pc["lods"] if x["lod"] == lod), pc["lods"][0]); T += horizontal(os.path.join(root, l["fbxFile"]), pc["pivotUeCm"], "%s%s_LOD%d" % (tag, pc["id"], l["lod"]))
    return T
rep["rawCoplanar"] = {"method": "coplanar_raw_ref.piece (raw binary FBX, float64, UE local m), horizontal triangles on equal planes (1e-6 m), convex clipping, > 1 mm^2; "
                                "one set per LOD (LOD1 falls back to LOD0) together with the kept 005 pad pieces - as Codex check_port_assembly; a piece's LOD0 and LOD1 are never compared with each other"}
for SET in (0, 1):
    T = coplanar_set(SET); grid = collections.defaultdict(list)
    for k, (_, _, t, z) in enumerate(T):
        for gx in range(math.floor(min(p[0] for p in t) / 4), math.floor(max(p[0] for p in t) / 4) + 1):
            for gy in range(math.floor(min(p[1] for p in t) / 4), math.floor(max(p[1] for p in t) / 4) + 1): grid[(gx, gy)].append(k)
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
                if ar > 1e-6: hits.append({"a": [T[i][0], T[i][1]], "b": [T[j][0], T[j][1]], "area_mm2": round(ar * 1e6, 4), "height_ue_cm": round(T[i][3] * 100, 3)})
    rep["rawCoplanar"]["LOD%d" % SET] = {"horizontalTriangles": len(T), "pairsChecked": len(seen), "positiveAreaPairs": len(hits), "hits": hits[:40]}
rep["rawCoplanar"]["passed"] = all(rep["rawCoplanar"]["LOD%d" % s]["positiveAreaPairs"] == 0 for s in (0, 1))
# ---------------------------------------------------------------- 5 terrain seams: shared border vertices are bit-identical in both chunks' OBJ text
def vtext(p): return [ln.rstrip("\n") for ln in open(p, encoding="utf-8") if ln.startswith("v ")]
TV = {pc["id"]: vtext(os.path.join(ST, pc["lods"][0]["reviewObjFile"])) for pc in B["pieces"] if "_Terrain_" in pc["id"]}
if BN is not None: TV.update({"near:" + pc["id"]: vtext(os.path.join(NEAR, pc["lods"][0]["reviewObjFile"])) for pc in BN["pieces"] if "_Terrain_" in pc["id"]})
seams = []
for a in TV:
    for b in TV:
        if a >= b or (a.startswith("near:") and b.startswith("near:")): continue          # near / near seams were checked with the near pack
        ra, ca, rb, cb = int(a[-3]), int(a[-1]), int(b[-3]), int(b[-1])
        if abs(ra - rb) + abs(ca - cb) != 1: continue
        Va = np.array([[float(x) for x in l.split()[1:4]] for l in TV[a]]); Vb = np.array([[float(x) for x in l.split()[1:4]] for l in TV[b]])
        ax = 0 if ra != rb else 1; edge = max(Va[:, ax].min(), Vb[:, ax].min())          # the shared grid line
        sa = sorted(l for l, v in zip(TV[a], Va) if v[ax] == edge); sb = sorted(l for l, v in zip(TV[b], Vb) if v[ax] == edge)
        seams.append({"a": a, "b": b, "axis": "xy"[ax], "atM": edge, "verticesA": len(sa), "verticesB": len(sb), "textIdentical": sa == sb, "crossPack": a.startswith("near:") != b.startswith("near:")})
rep["seams"] = {"pairs": seams, "passed": bool(seams) and all(s["textIdentical"] and s["verticesA"] > 0 for s in seams)} if TV else {"pairs": [], "passed": True}
rep["passed"] = rep["keepouts"]["passed"] and rep["coverage"]["passed"] and rep["deliveredPad"]["passed"] and rep["rawCoplanar"]["passed"] and rep["seams"]["passed"] and rep.get("nearPack", {}).get("passed", True)
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("VERIFY_006C passed", rep["passed"], "keepouts", rep["keepouts"]["passed"], "coverage", rep["coverage"]["passed"], "pad", rep["deliveredPad"]["passed"], [(h["pack"], h["delivered"], h["intersectingPackTriangles"]) for h in inter][:12],
      "coplanar", {s: (rep["rawCoplanar"]["LOD%d" % s]["horizontalTriangles"], rep["rawCoplanar"]["LOD%d" % s]["positiveAreaPairs"], rep["rawCoplanar"]["LOD%d" % s]["hits"][:2]) for s in (0, 1)})
