# ART-K01-02 service pump candidate-p0 (Claude, MAIN590): read-only checks of the exported FBX (LOD0..2, both groups) on raw file values
# (float64, no Blender). Derived from ART-FUT-DETAIL-03 d03_check.py; the geometry helpers are d03_geom.py (copied unchanged). Checks:
#   pivot       each FBX model has the batch transform of its source part; vertices relative to the contract origin
#   envelope    every vertex inside the part's own original box AND inside the source solid itself (the source is convex: the largest
#               signed distance of a new vertex to the source face planes; limit 1e-4 cm): nothing grows outward
#   outer loop  seen along the axis, every vertex of the widest loop(s) sits on a source rim vertex (same 32-gon, or every other corner)
#   topology    closed, consistent winding, no non-manifold edge; degenerate-removal reproduction, micro < 0.01 mm^2, slivers > 1000
#   normals     no zero normal; corner normals within 35 deg of their face (the smoothing angle of sp_build.py)
#   UV          inside 0..1; no collapsed and no mirrored UV triangle; LOD0: anisotropy and texel density at 1024; LOD1/2: density against the nearest LOD0 triangle and the largest
#               two-way distance to LOD0; atlas: LOD0 overlap and pixel gap between islands
#   support     every pair (new part, neighbour) beside (original part, same neighbour): surface distance, vertices inside, edge
#               crossings, coplanar face contact. Neighbours: every original part within 1.5 cm (hull included) and the other new parts.
#               Contact = embedded, face-on-face or <= 0.001 cm. Fails: a lost contact, a new penetration where there was a gap, a
#               neighbour that was fully enclosed and is not any more. Inherited intersections are listed as they are. LOD1/2: reported.
#   installed   the same support comparison against the DETAIL-03 P1 LOD0 parts that are installed since MAIN589 (new pump part and
#               original pump part, each against the installed neighbour)
#   labels      source labels (manifest "labels") within 8 cm: share of the label rectangle inside the pump parts (original / new); for a
#               label in front of the pump, 7 x 7 rays along its normal: the pump surface behind it must not move (1e-3 cm, every LOD)
#   coplanar    new parts against each other and the neighbours, beside the same pair of originals: only overlap ADDED > 1 mm^2 fails
#   budget      triangles per group and LOD against the contract
# Usage: python sp_check.py <Starship-Unreal-Lab dir> <run dir> <out json> [<DETAIL-03 staging-p1 dir>]
import sys, os, json, math
import numpy as np
LAB, RUN, OUTP = sys.argv[1:4]; P1DIR = sys.argv[4] if len(sys.argv) > 4 else ""
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from d03_geom import closest_on_tris, topo, tri_stats, normals_check, coplanar, near, relation, cls, winding
import sp_config as C
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8"))
REF = {p["id"]: p for p in CON["parts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
IDS = CON["main"]["ids"] + CON["backup"]["ids"]; BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))["parts"]; FAIL = []; RES = C.ATLAS
def src(pid):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], np.array(m["polygons"], int), m
def lclT(m): return {k: [round(float(x), 4) for x in m["lcl"].get(k, [0, 0, 0] if k != "Lcl Scaling" else [1, 1, 1])] for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
def outside_source(V, Vo, To):                              # largest signed distance of V to the planes of the (convex) source solid
    TR = Vo[To]; n = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); ln = np.linalg.norm(n, axis=1); ok = ln > 1e-9; n = n[ok] / ln[ok, None]; p0 = TR[ok, 0]
    cen = Vo.mean(0); n = np.where(((cen - p0) * n).sum(1)[:, None] > 0, -n, n); return float(((V[:, None, :] - p0[None]) * n[None]).sum(2).max())
REP = {"method": "see the header of sp_check.py", "contract": C.CONTRACT, "files": {}, "contacts": {}}; K = {}; N0 = {}; KL = {}
for pid in IDS:
    Vo, To, mo = src(pid)
    same = all(np.allclose(PARTS[pid][k], REF[pid][k], atol=1e-6) for k in ("origin", "boundsMin", "boundsMax")) and PARTS[pid]["slots"] == REF[pid]["slots"]
    if not same: FAIL.append("%s: manifest and contract disagree" % pid)
    for lod in range(3):
        name = BLD[pid]["lods"]["LOD%d" % lod]["name"]; m = model_mesh(os.path.join(RUN, "fbx", name + ".fbx"), name); V = np.array(m["vertices"], float) * [100, -100, 100] + REF[pid]["origin"]
        T = np.array(m["polygons"], int); TR = V[T]
        r = {"part": pid, "group": REF[pid]["group"], "sourceId": REF[pid]["sourceId"], "lod": lod, "triangles": len(T), "originalTriangles": len(To), "lcl": lclT(m), "lclSameAsBatch": lclT(m) == lclT(mo),
             "materials": m["materials"], "uvLayers": list(m["uvs"])}
        r.update(topo(V, T)); r.update(tri_stats(TR)); r["normals"] = normals_check(m, T, 35)
        lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"]); exc = float(max((lo - V.min(0)).max(), (V.max(0) - hi).max(), 0)); r["outsideOwnBoxCm"] = round(exc, 6)
        outs = outside_source(V, Vo, To); r["outsideSourceSolidCm"] = round(max(outs, 0.0), 6)
        oth = [i for i in range(3) if i != C.AXIS[REF[pid]["group"]]]; c2 = ((lo + hi) / 2)[oth]; ro_ = np.hypot(*(Vo[:, oth] - c2).T); rimo = Vo[ro_ > 0.9 * ro_.max()][:, oth]
        outer = V[np.hypot(*(V[:, oth] - c2).T) > ro_.max() - 1e-3][:, oth]   # the widest loop(s): seen along the axis they must sit on source rim vertices
        r["outerLoopOnSourceRim"] = {"vertices": int(len(outer)), "maxDistanceCm": round(float(np.linalg.norm(outer[:, None] - rimo[None], axis=2).min(1).max()), 6) if len(outer) else None}
        uv = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2); r["uvOutside01"] = int(((uv < -1e-6) | (uv > 1 + 1e-6)).any(axis=(1, 2)).sum())
        a3 = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2; e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; au = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * RES * RES
        ok = a3 > 0.05; dens = np.sqrt(au / np.maximum(a3, 1e-30)); r["uvCollapsedTriangles"] = int((au[ok] < 1e-3).sum())
        r["uvMirroredTriangles"] = int(((e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) < 0).sum())   # file triangles wind counter-clockwise seen from outside: a negative UV area is a mirrored island
        if lod == 0:
            J = np.stack([e1, e2], 2)[ok]; Q, R_ = np.linalg.qr(np.stack([TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]], 2)[ok]); s2 = np.linalg.svd(np.einsum("tij,tjk->tik", J, np.linalg.inv(R_)), compute_uv=False)
            ani = s2[:, 0] / np.maximum(s2[:, 1], 1e-30); vis = dens > 0.6 * np.median(dens[ok])
            r["uvAnisotropy"] = {"median": round(float(np.median(ani)), 3), "p99": round(float(np.percentile(ani, 99)), 3)}
            r["texelDensitySeenFacesPxPerCm1024"] = round(float(np.median(dens[ok & vis])), 2); D0 = dens; TR0 = TR
        else:
            rat = dens[ok] / np.maximum(D0[closest_on_tris(TR[ok].mean(1), TR0, arg=True)], 1e-9); wa = a3[ok]; badr = (rat < 0.5) | (rat > 2.0)
            r["lodTexelRatio"] = {"areaShareWithin0.5to2": round(float(wa[~badr].sum() / wa.sum()), 4), "areaShareOutside": round(float(wa[badr].sum() / wa.sum()), 4)}
            V0, T0_ = KL[(pid, 0)][:2]; dev = max(float(closest_on_tris(V, V0[T0_]).max()), float(closest_on_tris(V0, V[T]).max())); r["maxDeviationFromLOD0Cm"] = round(dev, 4)
        for bad, msg in ((r["open"], "open edges"), (r["nonManifold"], "non-manifold"), (r["inconsistentWinding"], "inconsistent winding"), (r["dropSimulated"], "degenerate triangles"),
                         (r["microBelow001mm2"], "micro triangles"), (r["aspectOver1000"], "slivers > 1000"), (r["normals"]["zeroNormals"], "zero normals"), (r["uvOutside01"], "UV outside 0..1"),
                         (r["uvCollapsedTriangles"], "collapsed UV triangles"), (r["uvMirroredTriangles"], "mirrored UV triangles"), (r["normals"]["cornersOverLimit"], "corner normals over 35 deg"), (exc > 1e-4, "outside its own box by %.5f cm" % exc),
                         (outs > 1e-4, "outside the source solid by %.5f cm" % outs), (not r["lclSameAsBatch"], "model transform differs from the batch"),
                         (len(m["materials"]) != 1, "more than one material slot"), (list(m["uvs"]) != ["UVMap", "SourceProjection"], "UV layers differ from the source convention"),
                         (not len(outer) or r["outerLoopOnSourceRim"]["maxDistanceCm"] > 1e-4, "the widest loop is not on the source rim vertices")):
            if bad: FAIL.append("%s: %s %s" % (name, bad if not isinstance(bad, bool) else "", msg))
        REP["files"][name] = r; KL[(pid, lod)] = (V, T, uv)
        if lod == 0: K[pid] = (V, T, Vo, To); N0[pid] = name
        print("FILE", name, {k: r[k] for k in ("triangles", "open", "dropSimulated", "aspectOver1000", "outsideOwnBoxCm", "outsideSourceSolidCm", "lclSameAsBatch")}, r["normals"]["cornersOverLimit"],
              r.get("texelDensitySeenFacesPxPerCm1024", r.get("lodTexelRatio")), r.get("maxDeviationFromLOD0Cm", ""), flush=True)
def raster_label(items, res):                               # island label raster of all LOD0 UVs: overlap count and closest pixel distance between islands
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
    return {"overlapPixels": int((cnt > 1).sum()), "coveredFraction": round(float((cnt > 0).mean()), 4), "islands": nid, "closestIslandsPx": gap if gap else ">8", "resolution": res}
REP["uvAtlas"] = raster_label([(KL[(p, 0)][1], KL[(p, 0)][2]) for p in IDS], RES)
REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"] = {}
for p in IDS: REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"].setdefault(BLD[p]["role"], []).append(REP["files"][N0[p]]["texelDensitySeenFacesPxPerCm1024"])
REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"] = {k: round(float(np.median(v)), 2) for k, v in REP["uvAtlas"]["seenDensityMedianPxPerCmByRole"].items()}
if REP["uvAtlas"]["overlapPixels"]: FAIL.append("UV overlap between LOD0 triangles: %d px" % REP["uvAtlas"]["overlapPixels"])
if REP["uvAtlas"]["closestIslandsPx"] != ">8" and REP["uvAtlas"]["closestIslandsPx"] < 4: FAIL.append("UV islands closer than 4 px: %s" % REP["uvAtlas"]["closestIslandsPx"])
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
    print("CONTACT", N0[pid], [(r["name"], r["kind"]) for r in rows if "as before" not in r["kind"]], "as before:", [(r["name"], r["kind"].split(" (")[0]) for r in rows if "as before" in r["kind"]], flush=True)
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
REP["contactsInstalledP1"] = {}; P1N = {}                   # the same comparison against the INSTALLED neighbours (DETAIL-03 P1 LOD0, desktop MAIN589)
if P1DIR:
    P1 = {k: v["lods"]["LOD0"]["name"] for k, v in json.load(open(os.path.join(P1DIR, "data", "build-report.json"), encoding="utf-8"))["parts"].items()}
    for q in AROUND:
        if q in P1: m = model_mesh(os.path.join(P1DIR, "fbx", P1[q] + ".fbx"), P1[q]); P1N[q] = (np.array(m["vertices"], float) * [100, -100, 100] + PARTS[q]["origin"], np.array(m["polygons"], int))
    for pid in IDS:
        V, T, Vo, To = K[pid]; rows = []; lo, hi = V.min(0) - 1.5, V.max(0) + 1.5
        for q in sorted(P1N):
            Vq, Tq = P1N[q]
            if (Vq.min(0) > hi).any() or (Vq.max(0) < lo).any(): continue
            rn, ro = relation(V, T, Vq, Tq), relation(Vo, To, Vq, Tq)
            if (rn is None or rn["minDistCm"] > 1.0) and (ro is None or ro["minDistCm"] > 1.0): continue
            kn, ko = (rn or {"kind": "apart"})["kind"], (ro or {"kind": "apart"})["kind"]; same = kn.split()[0] == ko.split()[0]
            rows.append({"with": q, "name": PARTS[q]["name"], "installedFile": P1[q], "new": rn, "originalPumpPart": ro, "kind": kn + (" (as before)" if same else " (was: %s)" % ko)})
            if cls(ro) == "contact" and cls(rn) != "contact": FAIL.append("%s ~ installed %s: contact lost: %s" % (N0[pid], P1[q], rows[-1]["kind"]))
            elif cls(ro) != "contact" and rn and rn["kind"].startswith("embedded"): FAIL.append("%s ~ installed %s: new penetration: %s" % (N0[pid], P1[q], rows[-1]["kind"]))
        REP["contactsInstalledP1"][N0[pid]] = rows
        print("CONTACT-P1", N0[pid], [(r["name"], r["kind"]) for r in rows if "as before" not in r["kind"]], "as before:", [(r["name"], r["kind"].split(" (")[0]) for r in rows if "as before" in r["kind"]], flush=True)
# source labels (manifest "labels") within 8 cm of the pump: the label meshes are not touched; what is measured is the pump surface they are read against
def ray_dist(o, d, TR):                                     # nearest hit distance along d (t > 0), or None
    e1, e2 = TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - TR[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * d[None]).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0); return float(t[hit].min()) if hit.any() else None
REP["labels"] = {}
for L in MAN.get("labels", []):
    bl, bh = np.array(L["boundsMin"]), np.array(L["boundsMax"])
    if (bh < LO - 6).any() or (bl > HI + 6).any(): continue
    ax = int(np.argmin(bh - bl)); a, b = [i for i in range(3) if i != ax]; G = np.linspace(0.02, 0.98, 21); P = np.zeros((len(G) ** 2, 3)); P[:, ax] = bl[ax]
    P[:, a] = np.repeat(bl[a] + G * (bh[a] - bl[a]), len(G)); P[:, b] = np.tile(bl[b] + G * (bh[b] - bl[b]), len(G))
    ins_o = np.zeros(len(P), bool); ins_n = np.zeros(len(P), bool)
    for pid in IDS: ins_o |= winding(P, K[pid][2][K[pid][3]]) > 0.5; ins_n |= winding(P, K[pid][0][K[pid][1]]) > 0.5
    row = {"text": L["text"], "plane": "%s = %.2f" % ("xyz"[ax], bl[ax]), "rectangleShareInsidePumpParts": {"original": round(float(ins_o.mean()), 4), "newLOD0": round(float(ins_n.mean()), 4)}, "rays": []}
    if not ins_o.any() and not ins_n.any():                 # a label in front of the pump: 7 x 7 rays both ways along its normal, new union against original union, every LOD
        for lod in range(3):
            TRn = np.concatenate([KL[(p, lod)][0][KL[(p, lod)][1]] for p in IDS]); TRo = np.concatenate([K[p][2][K[p][3]] for p in IDS]); worst = 0.0; mism = 0; hits = 0
            for sgn in (1.0, -1.0):
                d = np.zeros(3); d[ax] = sgn
                for s in np.linspace(0.02, 0.98, 7):
                    for t_ in np.linspace(0.02, 0.98, 7):
                        o = np.zeros(3); o[ax] = bl[ax]; o[a] = bl[a] + s * (bh[a] - bl[a]); o[b] = bl[b] + t_ * (bh[b] - bl[b]); dn, do = ray_dist(o, d, TRn), ray_dist(o, d, TRo)
                        if (dn is None) != (do is None): mism += 1
                        elif dn is not None: hits += 1; worst = max(worst, abs(dn - do))
            row["rays"].append({"lod": lod, "raysHittingThePump": hits, "maxDistanceChangeCm": round(worst, 6), "hitMismatch": mism})
            if worst > 1e-3 or mism: FAIL.append("label %s: the pump surface behind it moved at LOD%d (%.4f cm, %d rays)" % (L["id"], lod, worst, mism))
    REP["labels"][L["id"]] = row; print("LABEL", L["id"], repr(L["text"]), row["plane"], row["rectangleShareInsidePumpParts"], row["rays"], flush=True)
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
REP["coplanar"] = {k: {"pairs": len(cop.get(k, [])), "totalAreaMm2": tot(cop.get(k, [])), "originalPairTotalAreaMm2": tot(cop0.get(k, [])), "addedMm2": round(max(0.0, tot(cop.get(k, [])) - tot(cop0.get(k, []))), 3),
                       "inherited": bool(tot(cop0.get(k, [])) > 0.01)} for k in sorted(set(cop) | set(cop0)) if cop.get(k) or cop0.get(k)}
for k, v in REP["coplanar"].items():
    if v["addedMm2"] > 1.0: FAIL.append("coplanar %s: %.3f mm2 added over the original pair" % (k, v["addedMm2"]))
REP["triangles"] = {g: {"byLod": [sum(r["triangles"] for r in REP["files"].values() if r["lod"] == l and r["group"] == g) for l in range(3)], "budget": CON[g]["lodTriangles"],
                        "original": sum(REF[p]["triangles"] for p in CON[g]["ids"])} for g in ("main", "backup")}
for g, v in REP["triangles"].items():
    if any(a > b for a, b in zip(v["byLod"], v["budget"])): FAIL.append("%s over the triangle budget: %s > %s" % (g, v["byLod"], v["budget"]))
REP["pass"] = not FAIL; REP["failures"] = FAIL
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("COPLANAR", {k: (v["totalAreaMm2"], "orig", v["originalPairTotalAreaMm2"]) for k, v in REP["coplanar"].items()}); print("TRIS", REP["triangles"])
print("SP_CHECK", "PASS" if not FAIL else "FAIL", FAIL)
