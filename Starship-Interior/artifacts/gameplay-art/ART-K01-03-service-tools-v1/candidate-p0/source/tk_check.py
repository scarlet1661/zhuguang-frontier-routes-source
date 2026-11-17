# ART-K01-03 service tools candidate-p0 (Claude, MAIN595): read-only checks of the exported FBX (LOD0..2 of the twelve tool parts) on raw
# file values (float64, no Blender). Derived from ART-K01-02 sp_check.py; geometry helpers: d03_geom.py (copied unchanged). Checks:
#   pivot       each FBX model has the batch transform of its source part (shafts / heads at the ship origin, rings at their own origin)
#   envelope    every vertex inside the part's own original box; and inside the ORIGINAL SOLID: the source tubes are open, so their end loops
#               are capped for the test; a vertex counts as outside when its winding number is below 0.5 AND it is more than 1e-3 cm from
#               the source surface (tips sit exactly on source vertices). The largest such distance is reported; limit 1e-3 cm
#   topology    closed, consistent winding, no non-manifold edge, no degenerate / micro triangle, slivers > 1000
#   normals     no zero normal; corner normals within 35 deg of their face
#   UV          inside 0..1, no collapsed or mirrored UV triangle, layers UVMap + SourceProjection; the four tools use the same UV corner set;
#               atlas raster of the first tool: no overlap, islands more than 4 px apart
#   slots       one slot per part, named like the original slot
#   clearance   every pair (tool part, neighbour within 1.5 cm) beside (original part, same neighbour): relation class and smallest distance.
#               Neighbours are taken in their INSTALLED state (DETAIL-03 P1 / P2 / P3 LOD0, pump LOD0) or as batch originals, plus the other
#               parts of the same tool. Fails: a lost contact, a new penetration where there was a gap, a clip gap that changed by more
#               than 1e-3 cm at LOD0. LOD1 / LOD2: reported
#   budget      triangles per LOD against the contract
# Usage: python tk_check.py <game root> <run dir> <out json>
import sys, os, json
import numpy as np
GAME, RUN, OUTP = sys.argv[1:4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from d03_geom import closest_on_tris, topo, tri_stats, normals_check, relation, cls, winding
import tk_config as C
LAB = os.path.join(GAME, "Starship-Unreal-Lab"); GA = os.path.join(GAME, "Starship-Interior", "artifacts", "gameplay-art"); SD = os.path.join(LAB, "SourceData")
CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8")); REF = {p["id"]: p for p in CON["parts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
MAIN = CON["main"]["parts"]; BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))["parts"]; FAIL = []; RES = C.ATLAS
def src(pid): p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], np.array(m["polygons"], int), m
def lclT(m): return {k: [round(float(x), 4) for x in m["lcl"].get(k, [0, 0, 0] if k != "Lcl Scaling" else [1, 1, 1])] for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
def capped(V, T):                                            # weld, then close every boundary loop with a fan to its centre
    U, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True); F = inv.reshape(-1)[T]; ec = {}
    for a, b, c in F:
        for x, y in ((a, b), (b, c), (c, a)): ec[(x, y)] = ec.get((x, y), 0) + 1
    nxt = {a: b for (a, b), n in ec.items() if (b, a) not in ec}; U = list(U); F = [list(f) for f in F]; loops = 0
    while nxt:
        s = next(iter(nxt)); loop = [s]; cur = nxt.pop(s)
        while cur != s: loop.append(cur); cur = nxt.pop(cur)
        U.append(np.mean([U[i] for i in loop], 0)); k = len(U) - 1; F += [[loop[(i + 1) % len(loop)], loop[i], k] for i in range(len(loop))]; loops += 1
    return np.array(U), np.array(F, int), loops
INST = {}
for rel, repf, texf, _, skip in C.INSTALLED:
    pk = os.path.join(GA, *rel.split("/")); rep = json.load(open(os.path.join(pk, *repf.split("/")), encoding="utf-8"))["parts"]
    for pid, v in rep.items():
        if pid not in skip and pid not in REF: INST[pid] = (os.path.join(pk, "fbx", v["lods"]["LOD0"]["name"] + ".fbx"), v["lods"]["LOD0"]["name"], rel)
def neighbour(q):
    if q in INST: m = model_mesh(INST[q][0], INST[q][1]); return np.array(m["vertices"], float) * [100, -100, 100] + PARTS[q]["origin"], np.array(m["polygons"], int), "installed " + INST[q][2].split("/")[-1]
    V, T, _ = src(q); return V, T, "batch original"
REP = {"method": "see the header of tk_check.py", "contract": C.CONTRACT, "files": {}, "clearance": {}}; K = {}; KL = {}; ORIGC = {}
for pid in MAIN:
    Vo, To, mo = src(pid); Vc, Tc, loops = capped(Vo, To); ORIGC[pid] = (Vc, Tc); TRc = Vc[Tc]
    for lod in range(3):
        name = BLD[pid]["lods"]["LOD%d" % lod]["name"]; m = model_mesh(os.path.join(RUN, "fbx", name + ".fbx"), name); V = np.array(m["vertices"], float) * [100, -100, 100] + REF[pid]["origin"]; T = np.array(m["polygons"], int); TR = V[T]
        r = {"part": pid, "role": C.ROLE[pid], "lod": lod, "triangles": len(T), "originalTriangles": len(To), "lcl": lclT(m), "lclSameAsBatch": lclT(m) == lclT(mo), "materials": m["materials"], "uvLayers": list(m["uvs"]), "sourceOpenLoopsCapped": loops}
        r.update(topo(V, T)); r.update(tri_stats(TR)); r["normals"] = normals_check(m, T, 35)
        lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"]); exc = float(max((lo - V.min(0)).max(), (V.max(0) - hi).max(), 0)); r["outsideOwnBoxCm"] = round(exc, 6)
        Uv = np.unique(np.round(V, 5), axis=0); w = winding(Uv, TRc); dsurf = closest_on_tris(Uv, TRc); out = np.where((w < 0.5) & (dsurf > 1e-3), dsurf, 0.0); r["outsideSourceSolidCm"] = round(float(out.max()), 6); r["verticesOnSourceSurface"] = int((dsurf <= 1e-3).sum())
        uv = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2); r["uvOutside01"] = int(((uv < -1e-6) | (uv > 1 + 1e-6)).any(axis=(1, 2)).sum()); e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; sa = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
        a3 = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2; ok = a3 > 0.01; r["uvCollapsedTriangles"] = int((np.abs(sa[ok]) * RES * RES / 2 < 1e-3).sum()); r["uvMirroredTriangles"] = int((sa < 0).sum())
        r["texelDensityMedianPxPerCm"] = round(float(np.median(np.sqrt(np.abs(sa[ok]) / 2 * RES * RES / a3[ok]))), 2)
        if lod: V0, T0 = KL[(pid, 0)][:2]; r["maxDeviationFromLOD0Cm"] = round(max(float(closest_on_tris(V, V0[T0]).max()), float(closest_on_tris(V0, TR).max())), 4)
        for bad, msg in ((r["open"], "open edges"), (r["nonManifold"], "non-manifold"), (r["inconsistentWinding"], "inconsistent winding"), (r["dropSimulated"], "degenerate triangles"), (r["microBelow001mm2"], "micro triangles"),
                         (r["aspectOver1000"], "slivers > 1000"), (r["normals"]["zeroNormals"], "zero normals"), (r["normals"]["cornersOverLimit"], "corner normals over 35 deg"), (r["uvOutside01"], "UV outside 0..1"),
                         (r["uvCollapsedTriangles"], "collapsed UV triangles"), (r["uvMirroredTriangles"], "mirrored UV triangles"), (exc > 1e-4, "outside its own box by %.5f cm" % exc), (r["outsideSourceSolidCm"] > 1e-3, "outside the source solid by %.5f cm" % r["outsideSourceSolidCm"]),
                         (not r["lclSameAsBatch"], "model transform differs from the batch"), (m["materials"] != REF[pid]["slots"], "slot name differs from the original"), (list(m["uvs"]) != ["UVMap", "SourceProjection"], "UV layers differ from the source convention")):
            if bad: FAIL.append("%s: %s %s" % (name, bad if not isinstance(bad, bool) else "", msg))
        REP["files"][name] = r; KL[(pid, lod)] = (V, T, uv)
        if lod == 0: K[pid] = (V, T)
        print("FILE", name, {k: r[k] for k in ("triangles", "open", "dropSimulated", "aspectOver1000", "outsideOwnBoxCm", "outsideSourceSolidCm", "lclSameAsBatch", "uvMirroredTriangles")}, r["normals"]["cornersOverLimit"], r.get("maxDeviationFromLOD0Cm", ""), flush=True)
# the four tools share their islands: same UV corner set per role and LOD
first = {C.ROLE[p]: p for p in C.TOOLS[0]}; REP["sharedUv"] = {}
for pid in MAIN:
    for lod in range(3):
        a = np.unique(np.round(KL[(pid, lod)][2].reshape(-1, 2), 5), axis=0); b = np.unique(np.round(KL[(first[C.ROLE[pid]], lod)][2].reshape(-1, 2), 5), axis=0); same = a.shape == b.shape and float(np.abs(a - b).max()) < 2e-5
        REP["sharedUv"]["%s LOD%d" % (pid, lod)] = bool(same)
        if not same: FAIL.append("%s LOD%d: UV corner set differs from the first tool" % (pid, lod))
def raster(items, res):
    lab = np.full((res, res), -1, np.int32); cnt = np.zeros((res, res), np.int16); nid = 0
    for T, uv in items:
        par = list(range(len(T))); seen = {}
        def root(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for t in range(len(T)):
            for k in range(3):
                a, b = T[t, k], T[t, (k + 1) % 3]; key = (min(a, b), max(a, b)); here = {a: uv[t, k], b: uv[t, (k + 1) % 3]}
                if key in seen:
                    t2, there = seen[key]
                    if all(np.abs(here[v] - there[v]).max() < 1e-6 for v in key): par[root(t)] = root(t2)
                else: seen[key] = (t, here)
        _, isl = np.unique([root(t) for t in range(len(T))], return_inverse=True)
        for t in range(len(T)):
            q = uv[t] * res; lo = np.clip(np.floor(q.min(0)).astype(int), 0, res - 1); hi = np.clip(np.ceil(q.max(0)).astype(int), 0, res)
            xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5); P = np.stack([xs.ravel(), ys.ravel()], 1); a, b, c = q; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if not len(P) or abs(den) < 1e-12: continue
            w0 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / den; w1 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / den
            ins = (w0 > 1e-4) & (w1 > 1e-4) & (1 - w0 - w1 > 1e-4); Q = P[ins].astype(int); cnt[Q[:, 1], Q[:, 0]] += 1; lab[Q[:, 1], Q[:, 0]] = nid + isl[t]
        nid += int(isl.max()) + 1
    gap = None
    for k in range(1, 9):
        hit = False
        for dy in range(-k, k + 1):
            for dx in (-k, k) if abs(dy) < k else range(-k, k + 1):
                s = np.roll(np.roll(lab, dy, 0), dx, 1); hit |= bool(((lab >= 0) & (s >= 0) & (lab != s)).any())
        if hit: gap = k; break
    return {"overlapPixels": int((cnt > 1).sum()), "coveredFraction": round(float((cnt > 0).mean()), 4), "islands": nid, "closestIslandsPx": gap if gap else ">8", "resolution": res}
REP["uvAtlas"] = raster([(KL[(p, 0)][1], KL[(p, 0)][2]) for p in C.TOOLS[0]], RES); REP["uvAtlas"]["note"] = "first tool only; the other three use the same islands"
if REP["uvAtlas"]["overlapPixels"]: FAIL.append("UV overlap inside the first tool: %d px" % REP["uvAtlas"]["overlapPixels"])
if REP["uvAtlas"]["closestIslandsPx"] != ">8" and REP["uvAtlas"]["closestIslandsPx"] < 4: FAIL.append("UV islands closer than 4 px")
print("UVATLAS", REP["uvAtlas"], flush=True)
# clearance and contacts, LOD0 (fails) and LOD1 / LOD2 (reported)
LO = np.min([REF[p]["boundsMin"] for p in MAIN], 0) - 2; HI = np.max([REF[p]["boundsMax"] for p in MAIN], 0) + 2
AROUND = [q for q, p in PARTS.items() if p.get("fbx") and q not in MAIN and (np.array(p["boundsMax"]) - np.array(p["boundsMin"])).max() < 400 and (np.array(p["boundsMax"]) >= LO).all() and (np.array(p["boundsMin"]) <= HI).all()]
NB = {}; TOOL_OF = {p: t for t in C.TOOLS for p in t}; REP["lodClearance"] = {}
for pid in MAIN:
    V, T = K[pid]; Vc, Tc = ORIGC[pid]; rows = []; lo, hi = V.min(0) - 1.5, V.max(0) + 1.5
    for q in sorted(set(AROUND) | (set(TOOL_OF[pid]) - {pid})):
        own = q in MAIN
        if not own and ((np.array(PARTS[q]["boundsMin"]) > hi).any() or (np.array(PARTS[q]["boundsMax"]) < lo).any()): continue
        if own: Vq, Tq = K[q]; Vqo, Tqo = ORIGC[q]; state = "new part of the same tool"
        else:
            if q not in NB: NB[q] = neighbour(q)
            Vq, Tq, state = NB[q]; Vqo, Tqo = Vq, Tq
        rn, ro = relation(V, T, Vq, Tq), relation(Vc, Tc, Vqo, Tqo)
        if (rn is None or rn["minDistCm"] > 1.5) and (ro is None or ro["minDistCm"] > 1.5): continue
        kn, ko = (rn or {"kind": "apart"})["kind"], (ro or {"kind": "apart"})["kind"]; same = kn.split()[0] == ko.split()[0]; dn, do = (rn or {}).get("minDistCm"), (ro or {}).get("minDistCm")
        row = {"with": q, "name": PARTS[q]["name"], "neighbourState": state, "original": ko, "new": kn, "originalMinDistCm": do, "newMinDistCm": dn, "sameClass": same, "lods": []}
        for lod in (1, 2):
            V2, T2 = KL[(pid, lod)][:2]; Vq2, Tq2 = (KL[(q, lod)][:2] if own else (Vq, Tq)); r2 = relation(V2, T2, Vq2, Tq2); row["lods"].append({"lod": lod, "kind": (r2 or {"kind": "apart"})["kind"], "minDistCm": (r2 or {}).get("minDistCm")})
        rows.append(row)
        if cls(ro) == "contact" and cls(rn) != "contact": FAIL.append("%s ~ %s: contact lost: %s (was %s)" % (pid, PARTS[q]["name"], kn, ko))
        elif cls(ro) != "contact" and rn and rn["kind"].startswith("embedded"): FAIL.append("%s ~ %s: new penetration: %s (was %s)" % (pid, PARTS[q]["name"], kn, ko))
        elif C.ROLE[pid] == "ToolShaft" and not own and q in INST and do is not None and dn is not None and abs(dn - do) > 1e-3: FAIL.append("%s ~ %s: clearance changed %.4f -> %.4f cm" % (pid, PARTS[q]["name"], do, dn))
    REP["clearance"][pid] = rows
    print("CLEAR", pid, C.ROLE[pid], [(r["name"], r["neighbourState"].split()[0], r["original"].split(" (")[0], "->", r["new"].split(" (")[0]) for r in rows], flush=True)
def bd(a0, a1, b0, b1): return float(np.linalg.norm(np.maximum(0, np.maximum(np.array(a0) - np.array(b1), np.array(b0) - np.array(a1)))))
labs = sorted({L["id"] for L in MAN.get("labels", []) for p in MAIN if bd(REF[p]["boundsMin"], REF[p]["boundsMax"], L["boundsMin"], L["boundsMax"]) <= 8.0}); REP["labelsWithin8cm"] = labs   # per part box, not the union (the union spans the whole rear wall)
if labs: FAIL.append("source labels within 8 cm of a tool part: %s" % labs)
REP["triangles"] = {"byLod": [sum(r["triangles"] for r in REP["files"].values() if r["lod"] == l) for l in range(3)], "budget": CON["main"]["lodTriangleCaps"], "original": sum(REF[p]["triangles"] for p in MAIN)}
if any(a > b for a, b in zip(REP["triangles"]["byLod"], REP["triangles"]["budget"])): FAIL.append("over the triangle budget: %s" % REP["triangles"])
REP["pass"] = not FAIL; REP["failures"] = FAIL
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("LABELS", labs); print("TRIS", REP["triangles"]); print("TK_CHECK", "PASS" if not FAIL else "FAIL", FAIL)
