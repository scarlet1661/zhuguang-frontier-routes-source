# ART-FUT-TRANSIT-01 r4 (Claude, MAIN-185): concept revision of the stage-6 jump-core pod POSITION - C2 stays the preferred candidate, A2 the
# alternate. Read-only, CPU, numpy. Not a model, not an effect, not a sign that stage 6 has started; every size here is a CANDIDATE.
# r4 fixes against r3 (MAIN-185 minimum rework):
#   1. geometry sets by EXACT collection identity with asserted object / triangle counts (r3 wrote "01 Reference - current ship" without
#      " (do not export)" and silently dropped 1170 objects; 01c was never considered). No set may be empty.
#   2. the mounting basis is the CURRENT IMPORT (reference-membership.json, currentImportedAndBound) - the retired armour shells
#      n01815-n01825 / n01828-n01831 and the dorsal plate n01763 are not on the current ship and are never a seat or a service hatch.
#   3. A2 / A2f re-seated on the exact top of the current-import surface inside the footprint (Sutherland-Hodgman clipping, not samples);
#      the 2 cm is a clearance margin, not a drawn gap - the closure skirt depth down to the real hull is reported instead; mounts unproven.
#   4. intersection = exact triangle / box SAT per set (touching and within 2 cm), with the objects hit; "0 sampled points" is no longer
#      used as "no intersection". Wording fixed: C2 keeps the reference length / top but changes the local tail silhouette; candidates sit
#      above the current ground references while mechanisms / approach stay unverified; a turret pivot nearer than the barrel is a risk
#      hint only, never a firing-arc pass / fail (GP-007 is an unfrozen concept).
# Usage: python transit_r4_clearance.py <k01_tris.npz> <k01.json> <reference-membership.json> <engineering-data.json> <gp007-spec.json>
#                                       <r3 clearance-r3.json> <out dir> <work dir>
import sys, os, json, math, csv
import numpy as np
NPZ, JS, MEMB, ENG, G7, R3, OUT, WORK = sys.argv[1:9]; os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True); TBD = "待Codex工程验证"
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; EN = json.load(open(ENG, encoding="utf-8"))
MB = {o["referenceObject"]: o for o in json.load(open(MEMB, encoding="utf-8"))["objects"]}
OBJ = np.concatenate([np.full(o["triangles"], k) for k, o in enumerate(OB)]); assert len(OBJ) == len(T)
# ---------------------------------------------------------------- 1. sets by exact collection identity, counts asserted against Codex's data
EXP = ("02 Exterior P2 - export", "05 Drives P4a - export")
REF = ("01 Reference - current ship (do not export)", "01b Reference - current exterior (do not export)", "01c Reference - corridor sample interior (do not export)")
coll = {}
for o in OB: coll[o["collections"][0]] = coll.get(o["collections"][0], 0) + 1
assert coll == EN["collections"], ("collection object counts differ from Codex", coll, EN["collections"])
assert set(MB) == {o["name"] for o in OB} and len(MB) == len(OB), "membership must list every dumped object exactly once"
def objmask(pred): return np.array([bool(pred(o)) for o in OB])[OBJ]
SETS = {"E": objmask(lambda o: o["collections"][0] in EXP),
        "currentImportMatched": objmask(lambda o: MB[o["name"]]["currentImportedAndBound"]),
        "fullReferenceUnion": objmask(lambda o: o["collections"][0] in EXP + REF),
        "r3AuthorU (as r3 actually ran)": objmask(lambda o: o["collections"][0] in EXP + ("01b Reference - current exterior (do not export)",))}
WANT = {"E": EN["geometrySets"]["E"], "currentImportMatched": EN["geometrySets"]["currentImportMatched"], "fullReferenceUnion": EN["geometrySets"]["fullReferenceUnion"], "r3AuthorU (as r3 actually ran)": EN["geometrySets"]["authorU"]}
for k, m in SETS.items(): assert int(m.sum()) == WANT[k] and m.sum() > 0, (k, int(m.sum()), WANT[k])
LEG = [o for o in OB if not MB[o["name"]]["currentImportedAndBound"]]; legIds = {MB[o["name"]]["sourceId"] for o in LEG}
srcIds = {MB[o["name"]]["sourceId"] for o in OB}; ABSENT = set(EN["codexReplies"]["D3"]["absentLegacySources"]); NOMESH = sorted(ABSENT - srcIds)
assert (ABSENT & srcIds) <= legIds, "every absent legacy source that has a mesh must be outside the current-import set"
assert NOMESH == ["n01828"], NOMESH                                                       # Node_1828 is a parent node; its meshes n01829-n01831 are listed
assert not set(EN["codexReplies"]["D3"]["presentSources"]) & legIds, "n01826 / n01827 / n01894 must be inside the current-import set"
CUR, FULL, E = T[SETS["currentImportMatched"]], T[SETS["fullReferenceUnion"]], T[SETS["E"]]
LEGACY = T[objmask(lambda o: not MB[o["name"]]["currentImportedAndBound"])]
SETINFO = {k: {"triangles": int(m.sum()), "objects": int(len(set(OBJ[m].tolist())))} for k, m in SETS.items()}
SETINFO["legacyExcluded"] = {"triangles": int(len(LEGACY)), "objects": len(LEG), "purpose": "retired / not imported reference parts: never a seat, datum or service hatch (D3)",
                             "d3AbsentWithoutOwnMesh": NOMESH, "note": "n01828 (Node_1828) is a parent node without a mesh; its child meshes n01829-n01831 are in the excluded set"}
SETINFO["01c purpose"] = "corridor sample interior (191 objects, current import): included in currentImportMatched and fullReferenceUnion ONLY so a pod that would enter the interior is caught; never a mounting surface"
# ---------------------------------------------------------------- exact geometry helpers
def tri_box(tris, box, pad=0.0):
    """exact triangle / AABB overlap (separating axis theorem, Akenine-Moller); closed boxes, so touching counts"""
    c = np.array([(box[a][0] + box[a][1]) / 2 for a in "xyz"]); h = np.array([(box[a][1] - box[a][0]) / 2 + pad for a in "xyz"])
    v = tris - c; ok = np.all(v.min(1) <= h, 1) & np.all(v.max(1) >= -h, 1); idx = np.nonzero(ok)[0]; v = v[idx]
    v0, v1, v2 = v[:, 0], v[:, 1], v[:, 2]; edges = (v1 - v0, v2 - v1, v0 - v2); keep = np.ones(len(v), bool); Z = np.zeros(len(v))
    for e in edges:
        for a in (np.stack([Z, -e[:, 2], e[:, 1]], 1), np.stack([e[:, 2], Z, -e[:, 0]], 1), np.stack([-e[:, 1], e[:, 0], Z], 1)):
            p = np.stack([(v0 * a).sum(1), (v1 * a).sum(1), (v2 * a).sum(1)], 1); r = (np.abs(a) * h).sum(1)
            keep &= ~((p.min(1) > r) | (p.max(1) < -r))
    n = np.cross(edges[0], edges[1]); keep &= ~(np.abs((n * v0).sum(1)) > (np.abs(n) * h).sum(1))
    out = np.zeros(len(tris), bool); out[idx[keep]] = True; return out
def clip(poly, ax, val, ge):
    out = []
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]; ia = a[ax] >= val if ge else a[ax] <= val; ib = b[ax] >= val if ge else b[ax] <= val
        if ia: out.append(a)
        if ia != ib: out.append(a + (val - a[ax]) / (b[ax] - a[ax]) * (b - a))
    return out
def extreme(tris, ranges, ax, want_max):
    """exact max / min of coordinate ax over the parts of the triangles inside the axis ranges {axis: (lo, hi)} (3D polygon clipping)"""
    m = np.ones(len(tris), bool)
    for a, (lo, hi) in ranges.items(): m &= (tris[:, :, a].max(1) >= lo) & (tris[:, :, a].min(1) <= hi)
    best = None
    for t in tris[m]:
        P = [p for p in t]
        for a, (lo, hi) in ranges.items():
            P = clip(P, a, lo, True)
            if P: P = clip(P, a, hi, False)
            if not P: break
        if P:
            v = max(p[ax] for p in P) if want_max else min(p[ax] for p in P)
            best = v if best is None else (max(best, v) if want_max else min(best, v))
    return best
def raymap(tris, ua, va, wa, us, vs, want_max):
    """value of coordinate wa where a ray along wa through each (u, v) grid point meets the triangles: max (top) or min (aft-most)"""
    out = np.full((len(vs), len(us)), np.nan)
    m = (tris[:, :, ua].max(1) >= us[0]) & (tris[:, :, ua].min(1) <= us[-1]) & (tris[:, :, va].max(1) >= vs[0]) & (tris[:, :, va].min(1) <= vs[-1])
    for t in tris[m]:
        a, b, c = t[:, ua], t[:, va], t[:, wa]; den = (b[1] - b[2]) * (a[0] - a[2]) + (a[2] - a[1]) * (b[0] - b[2])
        if abs(den) < 1e-14: continue
        i0, i1 = np.searchsorted(us, a.min()), np.searchsorted(us, a.max(), "right"); j0, j1 = np.searchsorted(vs, b.min()), np.searchsorted(vs, b.max(), "right")
        if i0 >= i1 or j0 >= j1: continue
        U, V = np.meshgrid(us[i0:i1], vs[j0:j1]); l1 = ((b[1] - b[2]) * (U - a[2]) + (a[2] - a[1]) * (V - b[2])) / den; l2 = ((b[2] - b[0]) * (U - a[2]) + (a[0] - a[2]) * (V - b[2])) / den
        l3 = 1 - l1 - l2; ins = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9); w = l1 * c[0] + l2 * c[1] + l3 * c[2]; sub = out[j0:j1, i0:i1]
        upd = ins & (np.isnan(sub) | ((w > sub) if want_max else (w < sub))); sub[upd] = w[upd]
    return out
def box(x, y, z): return {"x": tuple(map(float, x)), "y": tuple(map(float, y)), "z": tuple(map(float, z))}
def hits(tris_mask_set, b, pad):
    m = tri_box(T[tris_mask_set], b, pad); names = {}
    for k in OBJ[np.nonzero(tris_mask_set)[0][m]]: names[OB[k]["name"]] = names.get(OB[k]["name"], 0) + 1
    return int(m.sum()), names
# ---------------------------------------------------------------- datums (Codex D1 / D4, read, not re-run)
D1 = EN["codexReplies"]["D1"]; RTmin, RTmax = D1["gearExtendedBoardingStowedBoundsCm"]["min"][2] / 100, D1["gearExtendedBoardingStowedBoundsCm"]["max"][2] / 100
PAD, STATION = D1["groundSurfacePadCm"] / 100, D1["groundStationBerthCm"] / 100; D4 = EN["codexReplies"]["D4"]["sameThreeBerths"]
lo, hi = E.reshape(-1, 3).min(0), E.reshape(-1, 3).max(0)
# ---------------------------------------------------------------- candidates
R3C = json.load(open(R3, encoding="utf-8"))["candidates"]
C = {k: box(*[R3C[k]["boxM"][a] for a in "xyz"]) for k in ("JC-B 腹部龙骨（r1）", "JC-A1 背脊（r1）", "JC-C1 尾部（r1）")}
xa, ya = (-.8, .8), (-8.35, -4.95)
seatCur = extreme(CUR, {0: xa, 1: ya}, 2, True); seatFull = extreme(FULL, {0: xa, 1: ya}, 2, True); seatLegacy = extreme(LEGACY, {0: xa, 1: ya}, 2, True)
floorA = seatCur + .02
C["JC-A2 低矮背脊整流罩"] = box(xa, ya, (floorA, floorA + .45)); C["JC-A2f 背脊贴合（不超运行时整船高度）"] = box(xa, ya, (floorA, RTmax))
xc, zc = (-1.1, 1.1), (.30, 2.10)
faceCur = extreme(CUR, {0: xc, 2: zc}, 1, False); faceFull = extreme(FULL, {0: xc, 2: zc}, 1, False)
C["JC-C2 尾部收纳（不加长）"] = box(xc, (lo[1] + .02, min(faceCur, faceFull) - .02), zc)
STATUS = {"JC-B 腹部龙骨（r1）": "notRecommendedHistory", "JC-A1 背脊（r1）": "notRecommended", "JC-C1 尾部（r1）": "notRecommended", "JC-A2 低矮背脊整流罩": "alternate",
          "JC-A2f 背脊贴合（不超运行时整船高度）": "alternateFlatVariant", "JC-C2 尾部收纳（不加长）": "preferredProvisional"}
# ---------------------------------------------------------------- closure (连接收口): how far the pod must close down / forward to the real hull
us = np.round(np.arange(xa[0], xa[1] + 1e-9, .01), 4); vs = np.round(np.arange(ya[0], ya[1] + 1e-9, .01), 4)
HC = raymap(CUR, 0, 1, 2, us, vs, True); HL = raymap(LEGACY, 0, 1, 2, us, vs, True); HF = raymap(FULL, 0, 1, 2, us, vs, True)
xs2 = np.round(np.arange(xc[0], xc[1] + 1e-9, .01), 4); zs2 = np.round(np.arange(zc[0], zc[1] + 1e-9, .01), 4)
FC = raymap(CUR, 0, 2, 1, xs2, zs2, False)
np.savez_compressed(os.path.join(WORK, "closure-r4.npz"), a2_x=us, a2_y=vs, a2_top_current=HC, a2_top_legacy=HL, a2_top_full=HF, c2_x=xs2, c2_z=zs2, c2_aftface_current=FC)
def stats(a): a = a[np.isfinite(a)]; return {"min": round(float(a.min()), 4), "max": round(float(a.max()), 4), "mean": round(float(a.mean()), 4)} if a.size else None
gapA = floorA - HC; edges = {"fore (y -4.95)": gapA[-1, :], "aft (y -8.35)": gapA[0, :], "port (x -0.8)": gapA[:, 0], "starboard (x +0.8)": gapA[:, -1]}
CLOSURE = {"JC-A2 / A2f": {"podFloorZ": round(floorA, 4), "exactCurrentTopInFootprintZ": round(seatCur, 4), "rayGridM": 0.01,
                           "skirtDepthUnderFootprintM": stats(gapA), "skirtDepthAlongEdgesM": {k: stats(v) for k, v in edges.items()},
                           "rayGridCoverage": round(float(np.isfinite(HC).mean()), 4), "legacyShellTopInFootprintZ": round(seatLegacy, 4) if seatLegacy is not None else None,
                           "reading": "the pod floor is 2 cm above the highest current-import point only as a check margin; the drawn pod closes down to the hull with a skirt / fairing whose depth varies as listed - not a permanent floating gap; mounting structure and load path: " + TBD},
           "JC-C2": {"podFrontY": round(C["JC-C2 尾部收纳（不加长）"]["y"][1], 4), "exactAftFaceInBandY": {"currentImportMatched": round(faceCur, 4), "fullReferenceUnion": round(faceFull, 4)},
                     "closureDepthToAftFaceM": stats(FC - C["JC-C2 尾部收纳（不加长）"]["y"][1]), "rayGridCoverage": round(float(np.isfinite(FC).mean()), 4),
                     "reading": "the front face sits 2 cm behind the aft-most current-import point of the band; elsewhere the hull face lies further forward and a closure panel / collar fills the depth listed; where the ray meets no hull the band is open between the drives (coverage < 1); mounting: " + TBD}}
sk_ = CLOSURE["JC-A2 / A2f"]["skirtDepthUnderFootprintM"]; CLOSURE["JC-A2 / A2f"]["flatSeat"] = bool(sk_["max"] - sk_["min"] < 1e-4 and CLOSURE["JC-A2 / A2f"]["rayGridCoverage"] == 1.0)
if CLOSURE["JC-A2 / A2f"]["flatSeat"]: CLOSURE["JC-A2 / A2f"]["reading"] = ("the current-import top is flat at z %.3f m over the whole footprint (1 cm ray grid, full coverage): the pod seats flush - the 2 cm is only the check "
                                                                           "margin, drawn as a seating pad / skirt that closes onto the deck, never as a floating gap; mounting structure and load path: %s" % (seatCur, TBD))
# ---------------------------------------------------------------- per-candidate exact intersections and wording
T7 = json.load(open(G7, encoding="utf-8"))["k01Turret"]; TUR = {k: (0.0, v["yM"], v["pivotZM"]) for k, v in T7["candidates"].items()}
def turret(b):
    out = {}
    for k, p in TUR.items():
        q = tuple(float(np.clip(p[i], *b["xyz"[i]])) for i in range(3)); d = math.dist(p, q)
        out[k] = {"distanceToPivotM": round(d, 3), "barrelM": T7["assumption"]["barrelM"],
                  "reading": ("pivot nearer than the assumed barrel - a RISK HINT only" if d < T7["assumption"]["barrelM"] else "farther than the assumed barrel") + "; not a firing-arc pass / fail; GP-007 turret is an unfrozen concept"}
    return out
CAND, ROWS, CROSS = {}, [], {}
PADIN, PADLT = .02 + 1e-6, .02 - 1e-6                      # "within 2 cm" inclusive (Codex's reading) / strictly closer than 2 cm - +-1 um so a face at exactly 2 cm never flips on float noise
for name in ("JC-A2 低矮背脊整流罩", "JC-A2f 背脊贴合（不超运行时整船高度）", "JC-C2 尾部收纳（不加长）"):                 # r3 boxes as Codex measured them
    b3 = box(*[R3C[name]["boxM"][a] for a in "xyz"]); cm = EN["candidateMeasurements"][name]["surfaceIntersection"]
    CROSS[name + " [r3 box]"] = {sk: {"claude": [hits(SETS[sk], b3, 0.0)[0], hits(SETS[sk], b3, PADIN)[0]], "claudeStrict2cm": hits(SETS[sk], b3, PADLT)[0], "codex": [cm[sk]["trianglesIntersecting"], cm[sk]["within2cm"]]}
                                 for sk in ("E", "currentImportMatched", "fullReferenceUnion")}
def row(item, val, unit, src, note=""): ROWS.append({"item": item, "value": None if val is None else round(val, 4), "unit": unit, "source": src, "note": note})
for name, b in C.items():
    inter = {}
    for sk in ("E", "currentImportMatched", "fullReferenceUnion"):
        n0, o0 = hits(SETS[sk], b, 0.0); n2, _ = hits(SETS[sk], b, PADIN); n3, _ = hits(SETS[sk], b, PADLT)
        inter[sk] = {"trianglesIntersecting": n0, "within2cmInclusive": n2, "closerThan2cm": n3, "objects": o0}
    cm = EN["candidateMeasurements"].get(name, {}).get("surfaceIntersection", {})
    if name in ("JC-B 腹部龙骨（r1）", "JC-A1 背脊（r1）", "JC-C1 尾部（r1）"):
        CROSS[name] = {sk: {"claude": [inter[sk]["trianglesIntersecting"], inter[sk]["within2cmInclusive"]], "claudeStrict2cm": inter[sk]["closerThan2cm"],
                            "codex": [cm.get(sk, {}).get("trianglesIntersecting"), cm.get(sk, {}).get("within2cm")]} for sk in inter}
    c = {"status": STATUS[name], "boxM": b, "sizeM": [round(b[a][1] - b[a][0], 3) for a in "xyz"], "exactSurfaceIntersection": inter,
         "intersectionReading": "exact SAT against reference SURFACES; zero surface intersection is not a proof of no collision, solid containment, heat protection or mounting strength",
         "datums": {"vsReferenceAabb": {"aboveExportTopM": round(b["z"][1] - hi[2], 3), "aboveRuntimeTopM": round(b["z"][1] - RTmax, 3), "behindExportAftM": round(lo[1] - b["y"][0], 3)},
                    "vsGroundReferences": {"podBottomMinusSurfacePadM": round(b["z"][0] - PAD, 3), "podBottomMinusStationFloorM": round(b["z"][0] - STATION, 3),
                                           "reading": "static ship-datum subtraction (Codex D1); landing body contact, lowered lift / stairs and approach: " + TBD}}}
    above = b["z"][0] > max(PAD, STATION)
    c["impacts"] = {"hullOutline": None, "ground": ("above the current ground references (pad %.3f m, station %.3f m); mechanisms / approach still unverified" % (PAD, STATION)) if above else "at or below a current ground reference - not recommended",
                    "pilotView": "seat eye UE (725, 0, 187) cm faces +X with FOV 76 deg / focus 42 deg: the pod is %.1f m behind the eye - see perspective-r4.json for the depth-buffer check" % (7.25 - b["y"][1]),
                    "driveExits": {"plume": None, "thermalKeepout": None, "reading": "D5 undefined in the current runtime - the 2.44 m nozzle spacing is not heat safety; " + TBD},
                    "maintenance": {"servicePorts": None, "mountingStructure": None, "reading": "D7 undefined; n01763 is an excluded legacy visual, not a service hatch; " + TBD},
                    "mechanismSpace": {"reading": "D2: motion source provided, continuous swept mesh pending - no sweep conclusion; " + TBD},
                    "turrets (ART-GP-007 concept)": turret(b)}
    CAND[name] = c
    for item, v in (("舱底 z", b["z"][0]), ("舱顶 z", b["z"][1]), ("最尾 y", b["y"][0]), ("最前 y", b["y"][1])): row("%s %s" % (name, item), v, "m", "候选示意框（未冻结）")
    for sk, d in inter.items(): row("%s 与 %s 表面三角形（SAT 精确：相交 / ≤2 cm 含边界 / <2 cm）" % (name, sk), None, "个", "transit_r4_clearance.py tri_box()", "%d / %d / %d" % (d["trianglesIntersecting"], d["within2cmInclusive"], d["closerThan2cm"]))
CAND["JC-C2 尾部收纳（不加长）"]["impacts"]["hullOutline"] = "does not enlarge this reference's overall length or top, but CHANGES the local tail silhouette (the open slot between the drives is filled)"
CAND["JC-A2 低矮背脊整流罩"]["impacts"]["hullOutline"] = "local dorsal rise; top %.3f m is %.3f m above the current runtime top %.3f m (static berth headroom %.3f m from Codex D4 is a local static figure, not a gate / any-attitude approval)" % (C["JC-A2 低矮背脊整流罩"]["z"][1], C["JC-A2 低矮背脊整流罩"]["z"][1] - RTmax, RTmax, D4["staticHeadroomCm"] / 100)
CAND["JC-A2f 背脊贴合（不超运行时整船高度）"]["impacts"]["hullOutline"] = "top = current runtime top %.3f m; usable height %.3f m on the current-import seat" % (RTmax, RTmax - floorA)
for k in ("JC-B 腹部龙骨（r1）", "JC-A1 背脊（r1）", "JC-C1 尾部（r1）"): CAND[k]["impacts"]["hullOutline"] = "r1 box kept as history (see r3)"
row("A2 足迹内当前导入表面精确最高点 z", seatCur, "m", "currentImportMatched 三角形按足迹精确裁剪", "Codex 实测 %.3f m" % EN["exactCurrentMatchedTopAtA2M"])
row("A2 足迹内完整参考并集精确最高点 z", seatFull, "m", "fullReferenceUnion（含停用甲壳）", "r3 座面基准（已废弃）")
row("A2 足迹内停用甲壳最高点 z", seatLegacy, "m", "legacyExcluded", "不在当前船上，不作基准")
row("A2 / A2f 舱底 z（当前导入最高点 + 2 cm 检查余量）", floorA, "m", "r4", "r3 为 3.945 m")
row("A2 舱顶 z（舱底 + 0.45 m）", floorA + .45, "m", "r4", "比当前运行时最高点高 %.3f m" % (floorA + .45 - RTmax))
row("A2f 可用高度", RTmax - floorA, "m", "运行时最高点 − 舱底", "Codex %.5f m" % EN["exactCurrentMatchedA2fAvailableHeightM"])
row("C2 尾面带内当前导入精确最尾 y", faceCur, "m", "currentImportMatched 按 x ±1.1、z 0.3..2.1 精确裁剪"); row("C2 尾面带内完整并集精确最尾 y", faceFull, "m", "fullReferenceUnion")
row("A2 收口裙边深度（足迹内，最小 / 最大）", None, "m", "1 cm 竖直射线网格", "%.3f / %.3f" % (CLOSURE["JC-A2 / A2f"]["skirtDepthUnderFootprintM"]["min"], CLOSURE["JC-A2 / A2f"]["skirtDepthUnderFootprintM"]["max"]))
row("C2 前端收口深度（最小 / 最大）", None, "m", "1 cm 水平射线网格（+y）", "%.3f / %.3f" % (CLOSURE["JC-C2"]["closureDepthToAftFaceM"]["min"], CLOSURE["JC-C2"]["closureDepthToAftFaceM"]["max"]))
row("运行时整船最低 / 最高 z", None, "m", "Codex D1 gearExtendedBoardingStowedBoundsCm", "%.3f / %.5f" % (RTmin, RTmax)); row("地表坪面 / 空间站泊位地面 z", None, "m", "Codex D1", "%.3f / %.3f" % (PAD, STATION))
WORDING = [{"r3": "C2 不改变轮廓 / 总长和高度都不变", "r4": "C2 不扩大本参考的总长和最高点，但改变尾部局部剪影（两台推进之间的空档被填实）"},
           {"r3": "C2 与着陆无关", "r4": "C2 / A2 舱底高于当前地面参考（坪面 −1.655 m、泊位 −1.635 m）；机构、进近仍待验"},
           {"r3": "不穿入导出外壳或保守并集（密集采样，采样点 0）", "r4": "按三角形—盒 SAT 精确检测各集合的表面相交；零表面相交也不等于实际碰撞、实体包含、热防护或安装强度通过"},
           {"r3": "A2 坐在背脊上（比导出外壳和参考装甲壳高 2 cm），舱底 3.945 m", "r4": "参考装甲壳已停用、不在当前船上；A2 改坐当前导入表面（精确最高 %.3f m），舱底 %.3f m，舱顶 %.3f m；2 cm 只是检查余量，图上以收口裙边接到壳面，固定结构待核" % (seatCur, floorA, floorA + .45)},
           {"r3": "A2 盖住 01b 背脊板 n01763（用途待验证）", "r4": "n01763 是已排除的旧可视件，不是当前检修口；检修口语义 D7 仍为 null"},
           {"r3": "A1 离 T2 炮塔枢轴 1.50 m（< 炮管 1.8 m），会挡住炮塔向后的射界", "r4": "枢轴距离小于假设炮管长只提示风险，不作射界通过或失败的结论；GP-007 仍是未冻结概念"},
           {"r3": "后上方追尾 / 斜前上方等四个正交视角的可见百分比", "r4": "默认外部相机是斜前视角，不是后上方追尾；正交百分比不再引用，改用源码相机的透视深度缓冲（perspective-r4.json）"}]
json.dump({"conceptOnly": True, "unrealVerified": False, "runtimeKeysStage6": None, "main183ContractChanged": False, "units": "metres (Blender) unless stated; Unreal local cm = 100 x m with X = Blender y, Y = Blender x", "tbd": TBD,
           "geometrySets": SETINFO, "setCountsEqualCodexAsserted": True, "datums": {"runtimeBoundsZM": [RTmin, RTmax], "surfacePadM": PAD, "stationFloorM": STATION, "berthStatic": D4, "source": "engineering-data.json codexReplies D1 / D4"},
           "exportAabbM": {"min": lo.round(4).tolist(), "max": hi.round(4).tolist()}, "seat": {"A2CurrentImportTopZ": seatCur, "A2FullUnionTopZ": seatFull, "A2LegacyShellTopZ": seatLegacy, "codexA2TopZ": EN["exactCurrentMatchedTopAtA2M"]},
           "closure": CLOSURE, "candidates": CAND, "wordingFixes": WORDING,
           "codexReplies (as received, unchanged)": EN["codexReplies"]}, open(os.path.join(OUT, "clearance-r4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"method": "Claude: exact SAT triangle / AABB per set, closed box (touching counts); 'within 2 cm' = box grown by 2 cm + 1 um (inclusive, compared with Codex), claudeStrict2cm = grown by 2 cm - 1 um; Codex: engineering-data.json candidateMeasurements",
           "note": "the r4 A2 / A2f / C2 boxes differ from r3, so they are compared on the r3 boxes Codex measured; the r4 boxes' own counts are in clearance-r4.json. Triangles at exactly 2 cm explain inclusive vs strict differences",
           "pairs [trianglesIntersecting, within2cmInclusive | codex within2cm]": CROSS,
           "intersectingAllEqual": all(v["claude"][0] == v["codex"][0] for c in CROSS.values() for v in c.values()),
           "within2cmDifferences": [{"candidate": k, "set": s, "claudeInclusive": v["claude"][1], "claudeStrict": v["claudeStrict2cm"], "codex": v["codex"][1],
                                     "explainedByExactly2cmBoundary": min(v["claude"][1], v["claudeStrict2cm"]) <= v["codex"][1] <= max(v["claude"][1], v["claudeStrict2cm"])}
                                    for k, c in CROSS.items() for s, v in c.items() if v["claude"][1] != v["codex"][1]]}, open(os.path.join(OUT, "sat-crosscheck-r4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "measurements-r4.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["item", "value", "unit", "source", "note"]); w.writeheader(); w.writerows(ROWS)
print("SEAT cur %.4f full %.4f legacy %s floorA %.4f topA2 %.4f A2f %.5f | faceC cur %.4f full %.4f" % (seatCur, seatFull, seatLegacy, floorA, floorA + .45, RTmax - floorA, faceCur, faceFull))
print("CROSS", json.dumps(CROSS, ensure_ascii=False))
print("CLOSURE", json.dumps(CLOSURE["JC-A2 / A2f"]["skirtDepthUnderFootprintM"]), json.dumps(CLOSURE["JC-A2 / A2f"]["skirtDepthAlongEdgesM"], ensure_ascii=False), json.dumps(CLOSURE["JC-C2"]["closureDepthToAftFaceM"]), CLOSURE["JC-C2"]["rayGridCoverage"])
