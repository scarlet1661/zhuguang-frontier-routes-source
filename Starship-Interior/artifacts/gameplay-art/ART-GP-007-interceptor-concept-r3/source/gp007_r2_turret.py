# ART-GP-007 r2 (Claude, MAIN-186 items 1 + 2): the K-01 dorsal turret DISPLAY candidates T1 / T2 re-measured with the same approximate
# method as r1 (0.1 m top height map via gp007_common.render, per 2 deg azimuth the highest hull elevation seen from the deployed pivot,
# cells within 0.9 m of the pivot axis ignored) on three explicitly named geometry sets, plus which object sets each masking maximum:
#   E                     historical r1 basis: export collections 02 + 05 (41,876 triangles) - r1 numbers must reproduce
#   currentImportMatched  every object Codex's reference-membership.json marks currentImportedAndBound (275,300 triangles) - the basis now
#   fullReferenceUnion    01 + 01b + 01c + E incl. retired / not imported parts (326,346) - comparison only, never a basis
# and the joint check with the TRANSIT-01 pod candidates (historical JC-A, r4 A2 / A2f, r4 C2) in XY projection only.
# Identity match is not byte equality with the native meshes; a height map is not an exact firing arc or a continuous sweep; nothing here
# freezes a mount, an arc or a pitch / stow motion. Usage: python gp007_r2_turret.py <k01_tris.npz> <k01.json> <reference-membership.json>
#                                                    <r1 gp007-spec.json> <TRANSIT r4 clearance-r4.json> <out dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gp007_common as C
NPZ, JS, MEMB, SPEC, TR4, OUT = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True)
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; MB = {o["referenceObject"]: o for o in json.load(open(MEMB, encoding="utf-8"))["objects"]}
OBJ = np.concatenate([np.full(o["triangles"], k) for k, o in enumerate(OB)]); assert len(OBJ) == len(T) and set(MB) == {o["name"] for o in OB}
EXP = ("02 Exterior P2 - export", "05 Drives P4a - export")
REF = ("01 Reference - current ship (do not export)", "01b Reference - current exterior (do not export)", "01c Reference - corridor sample interior (do not export)")
def objmask(pred): return np.array([bool(pred(o)) for o in OB])[OBJ]
SETS = {"E": objmask(lambda o: o["collections"][0] in EXP), "currentImportMatched": objmask(lambda o: MB[o["name"]]["currentImportedAndBound"]),
        "fullReferenceUnion": objmask(lambda o: o["collections"][0] in EXP + REF)}
for k, n in (("E", 41876), ("currentImportMatched", 275300), ("fullReferenceUnion", 326346)): assert int(SETS[k].sum()) == n, (k, int(SETS[k].sum()))
assert np.array_equal(T[SETS["E"]], C.k01(NPZ, JS)), "E must be exactly the r1 basis (gp007_common.k01)"
R1 = json.load(open(SPEC, encoding="utf-8"))["k01Turret"]; RING, PIV, BARREL = R1["assumption"]["ringM"], R1["assumption"]["deployedPivotM"], R1["assumption"]["barrelM"]
CANDS = {k: v["yM"] for k, v in R1["candidates"].items()}
def topmap_ids(tris, ids, scale):
    """gp007_common.render('top') loop with an extra triangle-index buffer: same frame, same coverage test, same depth rule"""
    R = C.view("top"); V = tris @ R.T; U, Vv, D = V[..., 0], V[..., 1], V[..., 2]
    umin, umax, vmin, vmax = U.min(), U.max(), Vv.min(), Vv.max(); W, H = int((umax - umin) * scale), int((vmax - vmin) * scale)
    X = (U - umin) * scale; Y = (vmax - Vv) * scale; n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ok = np.linalg.norm(n, axis=1) > 1e-12
    zb = np.full((H, W), -np.inf); idb = np.full((H, W), -1); cov = np.zeros((H, W), bool)
    for i in np.nonzero(ok)[0]:
        x, y, d = X[i], Y[i], D[i]; x0, x1 = max(int(math.floor(x.min())), 0), min(int(math.ceil(x.max())), W - 1); y0, y1 = max(int(math.floor(y.min())), 0), min(int(math.ceil(y.max())), H - 1)
        if x0 > x1 or y0 > y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-12: continue
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; c = 1 - a - b
        m = (a >= -1e-9) & (b >= -1e-9) & (c >= -1e-9)
        if not m.any(): continue
        z = a * d[0] + b * d[1] + c * d[2]; sub = zb[y0:y1 + 1, x0:x1 + 1]; w = m & (z > sub); sub[w] = z[w]; idb[y0:y1 + 1, x0:x1 + 1][w] = ids[i]; cov[y0:y1 + 1, x0:x1 + 1] |= m
    return cov, zb, idb, (umin, vmax)
HS = 10.0; RES = {}; MAPS = {}
for sk, m in SETS.items():
    tris = T[m]; ids = OBJ[m]; cov, zb, idb, (umin, vmax) = topmap_ids(tris, ids, HS)
    _, cov0, zb0, _ = C.render(tris, C.view("top"), HS, pad=0); assert np.array_equal(cov, cov0) and np.array_equal(np.where(cov, zb, 0), np.where(cov0, zb0, 0)), "id pass must equal gp007_common.render"
    ii, jj = np.nonzero(cov); YC = umin + (jj + .5) / HS; XC = -(vmax - (ii + .5) / HS); ZC = zb[ii, jj]; IC = idb[ii, jj]; MAPS[sk] = (XC, YC, ZC, IC); per = {}
    for name, y0 in CANDS.items():
        inring = np.hypot(XC, YC - y0) <= RING / 2; zmax, zmin = float(ZC[inring].max()), float(ZC[inring].min()); zp = zmax + PIV; r = np.hypot(XC, YC - y0); keep = r > .9
        el = np.degrees(np.arctan2(ZC[keep] - zp, r[keep])); az = np.degrees(np.arctan2(XC[keep], YC[keep] - y0)) % 360; b = (az // 2).astype(int)
        mask = np.full(180, -90.0); np.maximum.at(mask, b, el); arg = int(np.argmax(el)); src = OB[IC[keep][arg]]["name"]
        per[name] = {"yM": y0, "baseTopZM": round(zmax, 3), "baseUnevenM": round(zmax - zmin, 3), "pivotZM": round(zp, 3), "maxMaskDeg": round(float(mask.max()), 1),
                     "maxMaskAzimuthDeg": int(b[arg] * 2), "maxMaskCellXYZM": [round(float(XC[keep][arg]), 2), round(float(YC[keep][arg]), 2), round(float(ZC[keep][arg]), 3)],
                     "maxMaskObject": src, "maxMaskObjectInCurrentImport": MB[src]["currentImportedAndBound"], "maxMaskObjectCollection": OB[IC[keep][arg]]["collections"][0],
                     "maskElevationDeg": [round(float(v), 1) for v in mask], "azimuthsAboveHorizonDeg": [int(i * 2) for i in np.nonzero(mask > 0)[0]]}
    RES[sk] = {"triangles": int(m.sum()), "candidates": per}
    print(sk, {k: (v["baseTopZM"], v["baseUnevenM"], v["maxMaskDeg"], v["maxMaskAzimuthDeg"], v["maxMaskObject"]) for k, v in per.items()}, flush=True)
# per-bin: where the current-import mask is higher than the export-only mask, which objects raise it
RAISE = {}
for name, y0 in CANDS.items():
    e, c = RES["E"]["candidates"][name]["maskElevationDeg"], RES["currentImportMatched"]["candidates"][name]["maskElevationDeg"]
    XC, YC, ZC, IC = MAPS["currentImportMatched"]; zp = RES["currentImportMatched"]["candidates"][name]["pivotZM"]; r = np.hypot(XC, YC - y0); keep = r > .9
    el = np.degrees(np.arctan2(ZC[keep] - zp, r[keep])); az = np.degrees(np.arctan2(XC[keep], YC[keep] - y0)) % 360; b = (az // 2).astype(int); objs = {}
    for k in range(180):
        if c[k] > e[k] + .05:
            sel = np.nonzero(b == k)[0]; j = sel[np.argmax(el[sel])]; nm = OB[IC[keep][j]]["name"]; objs.setdefault(nm, []).append(k * 2)
    NAMES = [o["name"] for o in OB]; inE = {k: OB[NAMES.index(k)]["collections"][0] in EXP for k in objs}
    RAISE[name] = {"binsRaised": sum(len(v) for v in objs.values()), "byObject": {k: {"azimuthsDeg": v, "collection": OB[NAMES.index(k)]["collections"][0]} for k, v in objs.items()},
                   "binsRaisedByAddedReferenceObjects": sum(len(v) for k, v in objs.items() if not inE[k]),
                   "binsRaisedByExportObjects (grid-alignment shift)": sum(len(v) for k, v in objs.items() if inE[k]),
                   "note": "the top map's frame follows each set's bounds, so the 0.1 m cells shift between sets; bins whose maximum still comes from an export object are a sampling shift of the approximate method, not new geometry"}
# include / exclude table by collection
TAB = {}
for o in OB:
    k = o["collections"][0]; t = TAB.setdefault(k, {"includedObjects": 0, "includedTriangles": 0, "excludedObjects": 0, "excludedTriangles": 0, "excludedExamples": []})
    if MB[o["name"]]["currentImportedAndBound"]: t["includedObjects"] += 1; t["includedTriangles"] += o["triangles"]
    else:
        t["excludedObjects"] += 1; t["excludedTriangles"] += o["triangles"]
        if len(t["excludedExamples"]) < 12: t["excludedExamples"].append(o["name"])
# joint check with TRANSIT pods: XY projection only (ring footprint r = RING/2, barrel reach circle r = BARREL)
CL = json.load(open(TR4, encoding="utf-8"))["candidates"]
PODS = {"JC-A1 历史（r1）": CL["JC-A1 背脊（r1）"]["boxM"], "JC-A2 / A2f（r4）": CL["JC-A2 低矮背脊整流罩"]["boxM"], "JC-C2（r4）": CL["JC-C2 尾部收纳（不加长）"]["boxM"]}
def dist_rect(px, py, b): dx = max(b["x"][0] - px, 0, px - b["x"][1]); dy = max(b["y"][0] - py, 0, py - b["y"][1]); return math.hypot(dx, dy)
JOINT = {}
for tn, y0 in CANDS.items():
    piv = RES["currentImportMatched"]["candidates"][tn]["pivotZM"]
    for pn, b in PODS.items():
        dxy = dist_rect(0.0, y0, b)
        JOINT["%s × %s" % (tn, pn)] = {"centreToFootprintXYM": round(dxy, 3), "ringGapXYM": round(dxy - RING / 2, 3), "barrelReachGapXYM": round(dxy - BARREL, 3),
                                         "ringFootprintSeparateInXY": dxy > RING / 2, "barrelCircleReachesFootprintInXY": dxy < BARREL,
                                         "podZM": [round(b["z"][0], 3), round(b["z"][1], 3)], "deployedPivotZM": piv,
                                         "reading": "XY projection only: ring separation is not mechanism clearance, a projected overlap is not a 3D collision; pitch, stow motion, muzzle devices, plume / heat and the pod's own service space are undefined - " + "待Codex工程验证"}
json.dump({"conceptOnly": True, "unrealVerified": False, "method": "r1 method unchanged: gp007_common.render top map at 0.1 m; per 2 deg azimuth (0 = nose, 90 = starboard) the highest elevation seen from the deployed pivot; cells within 0.9 m of the pivot axis ignored",
           "assumption": R1["assumption"], "sets": {k: int(v.sum()) for k, v in SETS.items()}, "results": RES, "raisedBinsCurrentVsExport": RAISE, "membershipByCollection": TAB,
           "jointWithTransit": JOINT, "limits": ["identity match is not byte equality with native meshes", "a 0.1 m height map is not an exact firing arc or a continuous sweep", "no mount, arc, pitch or stow motion is frozen",
                                                  "the fullReferenceUnion column includes retired / not imported parts and is a comparison only"]},
          open(os.path.join(OUT, "turret-occlusion-r2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RAISE", json.dumps({k: (v["binsRaised"], list(v["byObject"])) for k, v in RAISE.items()}, ensure_ascii=False))
print("JOINT", json.dumps({k: (v["ringGapXYM"], v["barrelReachGapXYM"]) for k, v in JOINT.items()}, ensure_ascii=False))
