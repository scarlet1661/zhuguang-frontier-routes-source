# ART-FUT-DETAIL-03 (Claude): read-only checks of the exported FBX (LOD0..2) of one group on raw file values (float64, no Blender).
# Derived from ART-FUT-DETAIL-02 p34_check.py; the geometry helpers are d03_geom.py (copied unchanged from it). Checks:
#   pivot       each FBX model has the batch transform of its source part; vertices relative to the contract origin
#   envelope    every vertex inside the part's own original box (0.05 cm export limit, design target 0)
#   topology    closed, consistent winding, no non-manifold edge; degenerate-removal reproduction, micro < 0.01 mm^2, slivers > 1000
#   normals     no zero normal; corner normals within 35 deg of their face (the smoothing angle of d03_build.py)
#   UV          inside 0..1; LOD0: anisotropy and seen-face texel density; LOD1/2: texel density against the nearest LOD0 triangle and the
#               largest two-way distance to LOD0; atlas: LOD0 overlap and pixel gap between islands
#   support     every pair (new part, neighbour) is compared with (original part, same neighbour): surface-to-surface distance (vertices,
#               triangle centres, edge midpoints), vertices inside, edge crossings, coplanar face contact. Neighbours: every original part
#               (hull included) within 1.5 cm, and the other new parts of the group. Contact = embedded, face-on-face or <= 0.001 cm;
#               0.001 .. 0.05 cm is an export-tolerance GAP, never a seat. Fails: a lost contact, a new penetration where there was a gap
#               (also into the hull), a neighbour that was fully enclosed and is not any more. Every LOD0 contact is measured again at
#               LOD1 / LOD2 (reported, not failed).
#   labels      every protected source label within 2 cm of a part: 7 x 7 samples on its rectangle, a ray back along the label normal to the
#               part; the distance must equal the original's (1e-3 cm) on every LOD: the plate face under the label is the original plane
#   coplanar    new parts against each other and the neighbours (parallel 0.5 deg, 0.005 cm), beside the same pair of originals: only
#               overlap ADDED over the original pair > 1 mm^2 fails
# Usage: python d03_check.py <Starship-Unreal-Lab dir> <fbx_raw dir> <run dir> <group> <inventory json> <out json>
import sys, os, json, math
import numpy as np
LAB, FBXRAW, RUN, GROUP, INVP, OUTP = sys.argv[1:7]
sys.path.insert(0, FBXRAW); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from d03_geom import closest_on_tris, topo, tri_stats, normals_check, coplanar, near, relation, cls
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
IDS = CON["groups"][GROUP]; BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))["parts"]; INV = json.load(open(INVP, encoding="utf-8"))["parts"]
LAB_BY_ID = {L["id"]: L for L in CON["protectedSourceLabels"]}; FAIL = []
def src(pid):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], np.array(m["polygons"], int), m
def lclT(m): return {k: [round(float(x), 4) for x in m["lcl"].get(k, [0, 0, 0] if k != "Lcl Scaling" else [1, 1, 1])] for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
REP = {"method": "see the header of d03_check.py", "group": GROUP, "files": {}, "contacts": {}}; K = {}; N0 = {}; KL = {}
for pid in IDS:
    Vo, To, mo = src(pid)
    for lod in range(3):
        name = BLD[pid]["lods"]["LOD%d" % lod]["name"]; m = model_mesh(os.path.join(RUN, "fbx", name + ".fbx"), name); V = np.array(m["vertices"], float) * [100, -100, 100] + REF[pid]["origin"]
        T = np.array(m["polygons"], int); TR = V[T]
        r = {"part": pid, "sourceId": REF[pid]["sourceId"], "lod": lod, "triangles": len(T), "originalTriangles": len(To), "lcl": lclT(m), "lclSameAsBatch": lclT(m) == lclT(mo)}
        r.update(topo(V, T)); r.update(tri_stats(TR)); r["normals"] = normals_check(m, T, 35)
        lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"]); exc = float(max((lo - V.min(0)).max(), (V.max(0) - hi).max(), 0)); r["outsideOwnBoxCm"] = round(exc, 4)
        uv = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2); r["uvOutside01"] = int(((uv < -1e-6) | (uv > 1 + 1e-6)).any(axis=(1, 2)).sum())
        a3 = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2; e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; au = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * 2048 * 2048
        ok = a3 > 0.05; dens = np.sqrt(au / np.maximum(a3, 1e-30))
        if lod == 0:
            J = np.stack([e1, e2], 2)[ok]; Q, R_ = np.linalg.qr(np.stack([TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]], 2)[ok]); s2 = np.linalg.svd(np.einsum("tij,tjk->tik", J, np.linalg.inv(R_)), compute_uv=False)
            ani = s2[:, 0] / np.maximum(s2[:, 1], 1e-30); vis = dens > 0.6 * np.median(dens[ok])
            r["uvAnisotropy"] = {"median": round(float(np.median(ani)), 3), "p99": round(float(np.percentile(ani, 99)), 3)}
            r["texelDensitySeenFacesPxPerCm2048"] = round(float(np.median(dens[ok & vis])), 2); D0 = dens; TR0 = TR
        else:
            rat = dens[ok] / np.maximum(D0[closest_on_tris(TR[ok].mean(1), TR0, arg=True)], 1e-9); wa = a3[ok]; shr = rat < 0.05; badr = (~shr) & ((rat < 0.5) | (rat > 2.0))
            r["lodTexelRatio"] = {"areaShareWithin0.5to2": round(float(wa[~shr & ~badr].sum() / wa.sum()), 4), "areaShareShrunk": round(float(wa[shr].sum() / wa.sum()), 4), "areaShareOutside": round(float(wa[badr].sum() / wa.sum()), 4)}
            V0, T0_ = KL[(pid, 0)][:2]; dev = max(float(closest_on_tris(V, V0[T0_]).max()), float(closest_on_tris(V0, V[T]).max())); r["maxDeviationFromLOD0Cm"] = round(dev, 4)
            if lod == 1 and r["lodTexelRatio"]["areaShareOutside"] > 0.02: FAIL.append("%s: LOD1 texel density off LOD0 on %.1f %% of the area" % (name, 100 * r["lodTexelRatio"]["areaShareOutside"]))
        for bad, msg in ((r["open"], "open edges"), (r["nonManifold"], "non-manifold"), (r["inconsistentWinding"], "inconsistent winding"), (r["dropSimulated"], "degenerate triangles"),
                         (r["microBelow001mm2"], "micro triangles"), (r["aspectOver1000"], "slivers > 1000"), (r["normals"]["zeroNormals"], "zero normals"), (r["uvOutside01"], "UV outside 0..1"),
                         (r["normals"]["cornersOverLimit"], "corner normals over 35 deg"), (exc > 0.05, "outside its own box by %.3f cm" % exc), (not r["lclSameAsBatch"], "model transform differs from the batch")):
            if bad: FAIL.append("%s: %s %s" % (name, bad if not isinstance(bad, bool) else "", msg))
        REP["files"][name] = r; KL[(pid, lod)] = (V, T, uv)
        if lod == 0: K[pid] = (V, T, Vo, To); N0[pid] = name
        print("FILE", name, {k: r[k] for k in ("triangles", "open", "dropSimulated", "aspectOver1000", "maxAspect", "outsideOwnBoxCm", "lclSameAsBatch")}, r["normals"]["cornersOverLimit"],
              r.get("texelDensitySeenFacesPxPerCm2048", r.get("lodTexelRatio")), r.get("maxDeviationFromLOD0Cm", ""), flush=True)
def raster_label(items, res=2048):                          # island label raster of all LOD0 UVs: overlap count and closest pixel distance between islands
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
            xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5); P = np.stack([xs.ravel(), ys.ravel()], 1)
            a, b, c = q; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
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
    return {"overlapPixels2048": int((cnt > 1).sum()), "coveredFraction": round(float((cnt > 0).mean()), 4), "islands": nid, "closestIslandsPx2048": gap if gap else ">8"}
REP["uvAtlas"] = raster_label([(KL[(p, 0)][1], KL[(p, 0)][2]) for p in IDS])
REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"] = {}
for p in IDS: REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"].setdefault(BLD[p]["role"], []).append(REP["files"][N0[p]]["texelDensitySeenFacesPxPerCm2048"])
REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"] = {k: round(float(np.median(v)), 2) for k, v in REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"].items()}
if REP["uvAtlas"]["overlapPixels2048"]: FAIL.append("UV overlap between LOD0 parts: %d px" % REP["uvAtlas"]["overlapPixels2048"])
if REP["uvAtlas"]["closestIslandsPx2048"] != ">8" and REP["uvAtlas"]["closestIslandsPx2048"] < 4: FAIL.append("UV islands closer than 4 px: %s" % REP["uvAtlas"]["closestIslandsPx2048"])
print("UVATLAS", REP["uvAtlas"], flush=True)
LO = np.min([REF[p]["boundsMin"] for p in IDS], 0) - 2; HI = np.max([REF[p]["boundsMax"] for p in IDS], 0) + 2
AROUND = [q for q, p in PARTS.items() if p.get("kind") != "label" and p.get("fbx") and (np.array(p["boundsMax"]) >= LO).all() and (np.array(p["boundsMin"]) <= HI).all() and q not in IDS]
ORIG = {q: src(q)[:2] for q in AROUND}
for pid in IDS:
    V, T, Vo, To = K[pid]; rows = []; lo, hi = V.min(0) - 1.5, V.max(0) + 1.5
    for q in sorted(set(AROUND) | set(IDS) - {pid}):
        if q in IDS: Vq, Tq = K[q][0], K[q][1]; Vqo, Tqo = K[q][2], K[q][3]
        else: Vqo, Tqo = ORIG[q]; Vq, Tq = Vqo, Tqo
        if (Vqo.min(0) > hi).any() or (Vqo.max(0) < lo).any(): continue
        rn, ro = relation(V, T, Vq, Tq), relation(Vo, To, Vqo, Tqo)
        if (rn is None or rn["minDistCm"] > 1.0) and (ro is None or ro["minDistCm"] > 1.0): continue
        kn, ko = (rn or {"kind": "apart"})["kind"], (ro or {"kind": "apart"})["kind"]; same = kn.split()[0] == ko.split()[0]
        rows.append({"with": q, "name": PARTS[q]["name"], "neighbourIsNew": q in IDS, "new": rn, "original": ro, "kind": kn + (" (as before)" if same else " (was: %s)" % ko)})
        if cls(ro) == "contact" and cls(rn) != "contact": FAIL.append("%s ~ %s: contact lost: %s" % (N0[pid], PARTS[q]["name"], rows[-1]["kind"]))
        elif cls(ro) != "contact" and rn and rn["kind"].startswith("embedded"): FAIL.append("%s ~ %s: new penetration: %s" % (N0[pid], PARTS[q]["name"], rows[-1]["kind"]))
        if ro and ro["neighbourInsidePartShare"] == 1.0 and (rn is None or rn["neighbourInsidePartShare"] != 1.0): FAIL.append("%s no longer encloses %s" % (N0[pid], PARTS[q]["name"]))
    REP["contacts"][N0[pid]] = rows
    print("CONTACT", N0[pid], [(r["name"], r["kind"]) for r in rows if "as before" not in r["kind"]], "as before:", sum(1 for r in rows if "as before" in r["kind"]), flush=True)
REP["lodContacts"] = {}                                      # every LOD0 contact again at LOD1 / LOD2 (new neighbours at the same LOD): reported, not failed
for lod in (1, 2):
    for pid in IDS:
        V, T = KL[(pid, lod)][:2]; out = []
        for r0 in REP["contacts"][N0[pid]]:
            if cls(r0["new"]) != "contact": continue
            q = r0["with"]; Vq, Tq = (KL[(q, lod)][0], KL[(q, lod)][1]) if q in IDS else ORIG[q]; rn = relation(V, T, Vq, Tq)
            out.append({"with": r0["name"], "lod0": r0["new"]["kind"], "kind": (rn or {"kind": "apart"})["kind"], "minDistCm": (rn or {}).get("minDistCm"), "kept": cls(rn) == "contact"})
        REP["lodContacts"][BLD[pid]["lods"]["LOD%d" % lod]["name"]] = out
    print("LODCONTACT LOD%d lost" % lod, [(n, r["with"], r["kind"]) for n, rr in REP["lodContacts"].items() if n.endswith("LOD%d" % lod) for r in rr if not r["kept"]], flush=True)
def ray_dist(o, d, TR):                                     # nearest hit distance along d (both directions excluded: t > 0 only), or None
    e1, e2 = TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - TR[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * d[None]).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0); return float(t[hit].min()) if hit.any() else None
REP["labels"] = {}
for pid in IDS:
    for L in INV[pid]["labelsWithin2cm"]:
        lb = LAB_BY_ID[L["label"]]; bl, bh = np.array(lb["boundsMin"]), np.array(lb["boundsMax"]); ax = int(np.argmin(bh - bl)); a, b = [i for i in range(3) if i != ax]
        Vo, To = K[pid][2], K[pid][3]; side = 1.0 if (Vo[:, ax].mean() < bl[ax]) else -1.0; d = np.zeros(3); d[ax] = -side   # from the label back towards the part
        rows = []
        for lod in range(3):
            V, T = KL[(pid, lod)][:2]; worst = 0.0; miss = 0
            for s in np.linspace(0.02, 0.98, 7):
                for t_ in np.linspace(0.02, 0.98, 7):
                    o = np.zeros(3); o[ax] = bl[ax]; o[a] = bl[a] + s * (bh[a] - bl[a]); o[b] = bl[b] + t_ * (bh[b] - bl[b])
                    dn, do = ray_dist(o, d, V[T]), ray_dist(o, d, Vo[To])
                    if dn is None or do is None: miss += 1; continue
                    worst = max(worst, abs(dn - do))
            rows.append({"lod": lod, "maxDistanceChangeCm": round(worst, 6), "raysWithoutHit": miss})
            if worst > 1e-3 or miss: FAIL.append("%s LOD%d: label %s face moved by %.4f cm (%d rays without hit)" % (BLD[pid]["lods"]["LOD0"]["name"][:-5], lod, L["label"], worst, miss))
        REP["labels"]["%s ~ %s" % (pid, L["label"])] = rows; print("LABEL", pid, L["label"], rows, flush=True)
cop, cop0 = {}, {}                                          # new pair and the same pair with the originals: only added overlap fails
for i, a in enumerate(IDS):
    TA, TA0 = K[a][0][K[a][1]], K[a][2][K[a][3]]
    for b in IDS[i + 1:]:
        k = "%s~%s" % (N0[a], N0[b]); cop[k] = coplanar(TA, near(K[b][0][K[b][1]], K[a][0], 0.1)); cop0[k] = coplanar(TA0, near(K[b][2][K[b][3]], K[a][2], 0.1))
    for q in AROUND:
        Vq, Tq = ORIG[q]; k = "%s~%s" % (N0[a], PARTS[q]["name"])
        if (Vq.min(0) > K[a][0].max(0) + 0.2).any() or (Vq.max(0) < K[a][0].min(0) - 0.2).any(): continue
        cop[k] = coplanar(TA, near(Vq[Tq], K[a][0], 0.1)); cop0[k] = coplanar(TA0, near(Vq[Tq], K[a][2], 0.1))
def tot(v): return round(sum(x["areaMm2"] for x in v), 3)
REP["coplanar"] = {k: {"pairs": len(v), "totalAreaMm2": tot(v), "originalPairTotalAreaMm2": tot(cop0.get(k, [])), "addedMm2": round(max(0.0, tot(v) - tot(cop0.get(k, []))), 3),
                       "inherited": bool(tot(cop0.get(k, [])) > 0.01), "sample": v[:3]} for k, v in cop.items() if v}
for k, v in REP["coplanar"].items():
    if v["addedMm2"] > 1.0: FAIL.append("coplanar %s: %.3f mm2 added over the original pair" % (k, v["addedMm2"]))
REP["triangles"] = {"byLod": {str(l): sum(r["triangles"] for r in REP["files"].values() if r["lod"] == l) for l in range(3)}, "original": sum(REF[p]["triangles"] for p in IDS), "suiteBudget": CON["budgets"]}
REP["pass"] = not FAIL; REP["failures"] = FAIL
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("COPLANAR", {k: (v["totalAreaMm2"], "orig", v["originalPairTotalAreaMm2"]) for k, v in REP["coplanar"].items()}); print("TRIS", REP["triangles"])
print("D03_CHECK", "PASS" if not FAIL else "FAIL", FAIL)
