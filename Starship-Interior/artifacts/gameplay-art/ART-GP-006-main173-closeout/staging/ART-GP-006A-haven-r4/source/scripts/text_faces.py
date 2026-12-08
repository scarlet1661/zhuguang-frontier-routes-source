# ART-GP-006 MAIN-173 closeout (Claude): text mounting faces of the berth-07 boards - position, size, facing and occlusion boundary,
# measured on the delivered files (CPU only, no engine):
#   face       the board polygon behind each socket, read from the 006A Berth07Marker review OBJ (site m) -> rectangle, size, UE values
#   socket     its offset in front of the face (from the raw FBX read-back), and a suggested safe text area (inset)
#   clearance  rays from a 0.25 m grid on the face along its normal against every LOD0 triangle of 006A + 006B: free depth in front
#   sight      visibility of a 9 x 3 grid on the face from viewpoints on the contract's approach / departure line (ship reference
#              point and +2.5 m eye height), the gate point and side-rear points, ray-cast against all LOD0 triangles of 006A + 006B;
#              the protected original assembly (not part of these files) is added as its contract envelope - a conservative occluder,
#              since its real geometry lies inside that box
# Usage: python text_faces.py <006A pkg> <006B pkg> <contract.json> <socket read-back json> <out json>
import sys, os, json, math
import numpy as np
A_PKG, B_PKG, CONTRACT, SOCK, OUTJ = sys.argv[1:6]
CT = json.loads(open(CONTRACT, "rb").read().decode("utf-8-sig")); HAV = next(p for p in CT["places"] if p["id"] == "haven")
PROT = next(v for v in HAV["newSolidExclusionVolumesBlenderM"] if v["kind"] == "original-assembly-preserve")
def obj(p):
    V, F = [], []
    for ln in open(p, encoding="utf-8"):
        w = ln.split()
        if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w and w[0] == "f": F.append([int(x) - 1 for x in w[1:4]])
    return np.asarray(V)[np.asarray(F)]
def lod0(pkg):
    m = json.load(open(os.path.join(pkg, "manifest.json"), encoding="utf-8"))
    return m, {p["id"]: obj(os.path.join(pkg, next(l for l in p["lods"] if l["lod"] == 0)["reviewObjFile"])) for p in m["parts"]}
MA, TA = lod0(A_PKG); MB, TB = lod0(B_PKG); ALL = np.concatenate(list(TA.values()) + list(TB.values()))
part = next(p for p in MA["parts"] if p["id"] == "SM_AGP006_Haven_Berth07Marker"); RB = json.load(open(SOCK, encoding="utf-8"))["sockets"]
def ray_hits(O, D, T, tmax):
    """first-hit parameter of rays O + t D (t in (0, tmax)) against triangles T (Moller-Trumbore); inf if none."""
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; best = np.full(len(O), np.inf)
    for i in range(len(O)):
        h = np.cross(D[i], e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-12; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
        s = O[i] - T[:, 0]; u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (q @ D[i]); t = f * (e2 * q).sum(1)
        hit = ok & (u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < tmax[i])
        if hit.any(): best[i] = t[hit].min()
    return best
def seg_box(P0, P1, lo, hi):
    d = P1 - P0; t0, t1 = 0.0, 1.0
    for k in range(3):
        if abs(d[k]) < 1e-12:
            if P0[k] <= lo[k] or P0[k] >= hi[k]: return False
            continue
        a, b = (lo[k] - P0[k]) / d[k], (hi[k] - P0[k]) / d[k]; a, b = min(a, b), max(a, b); t0, t1 = max(t0, a), min(t1, b)
        if t0 >= t1: return False
    return True
def near(T, lo, hi):                                                                      # triangles whose AABB meets the box
    return T[np.all((T.min(1) <= hi) & (T.max(1) >= lo), 1)]
rep = {"inputs": {"006A": MA["deliveryId"], "006B": MB["deliveryId"]}, "occluderTriangles": int(len(ALL)),
       "protectedEnvelope": {"min": PROT["min"], "max": PROT["max"], "use": "conservative occluder (original hangar assembly not in these files)"}, "faces": {}}
BT = TA["SM_AGP006_Haven_Berth07Marker"]
for name, sk in part["sockets"].items():
    s = np.asarray(sk["siteM"], float); n = np.asarray(sk["facingSite"], float)
    # face: board triangles coplanar with the face just behind the socket and facing the same way
    nn = np.cross(BT[:, 1] - BT[:, 0], BT[:, 2] - BT[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]
    sel = (nn @ n > 1 - 1e-9) & (np.abs((s - BT[:, 0]) @ n - RB[name]["socketInFrontOfFaceM"]) < 1e-4)
    F = BT[sel].reshape(-1, 3); lo, hi = F.min(0), F.max(0); w_ax = np.array([1.0, 0, 0]); h_ax = np.array([0, 0, 1.0])
    W, Hh = float(hi[0] - lo[0]), float(hi[2] - lo[2]); plane = float(F[:, 1].mean()); inset = 0.15                # face y (boards face +-Y)
    # clearance in front of the face
    gx, gz = np.meshgrid(np.arange(lo[0], hi[0] + 1e-9, .25), np.arange(lo[2], hi[2] + 1e-9, .25)); G = np.stack([gx.ravel(), np.full(gx.size, plane), gz.ravel()], 1) + n * 1e-4
    cand = near(ALL, np.minimum(G.min(0), G.min(0) + n * 400) - .01, np.maximum(G.max(0), G.max(0) + n * 400) + .01)
    free = ray_hits(G, np.tile(n, (len(G), 1)), cand, np.full(len(G), 400.0))
    # sight lines
    sy = float(np.sign(n[1])); vps = []
    for d in range(60, 601, 20):
        for ez, tag in ((0.0, "approach line, ship reference point"), (2.5, "approach line, +2.5 m eye")): vps.append(("%s y=%+d" % (tag, sy * d), np.array([0, sy * d, ez])))
    vps.append(("gate point (contract localGateBlenderM)", np.asarray(HAV["localGateBlenderM"], float)) if sy > 0 else ("opposite legacy corridor y=-300 (mirror of the gate)", np.array([0.0, -300.0, 0.0])))
    for sx in (-1, 1):
        for (x, y, z) in ((40, 120, 15), (80, 250, 30), (150, 400, 80), (120, 150, 60)): vps.append(("side-rear x=%+d y=%+d z=%d" % (sx * x, sy * y, z), np.array([sx * x, sy * y, z], float)))
    fx, fz = np.meshgrid(np.linspace(lo[0] + inset, hi[0] - inset, 9), np.linspace(lo[2] + inset, hi[2] - inset, 3)); FP = np.stack([fx.ravel(), np.full(fx.size, plane), fz.ravel()], 1) + n * 0.01
    rows = []
    for tag, E in vps:
        Dv = FP - E; L = np.linalg.norm(Dv, axis=1); front = (E - FP) @ n > 0
        cand = near(ALL, np.minimum(E, FP.min(0)) - .01, np.maximum(E, FP.max(0)) + .01)
        t = ray_hits(np.tile(E, (len(FP), 1)), Dv / L[:, None], cand, L - 0.005) if len(cand) else np.full(len(FP), np.inf)
        vis6 = front & ~np.isfinite(t); visP = vis6 & ~np.array([seg_box(E, p, np.asarray(PROT["min"]), np.asarray(PROT["max"])) for p in FP])
        nrmv = (E - (lo + hi) / 2) / np.linalg.norm(E - (lo + hi) / 2); ang = math.degrees(math.acos(max(-1.0, min(1.0, float(nrmv @ n)))))
        rows.append({"viewpoint": tag, "siteM": E.round(3).tolist(), "distanceM": round(float(np.linalg.norm(E - (lo + hi) / 2)), 1), "angleFromFaceNormalDeg": round(ang, 1),
                     "inFrontOfFace": bool(front.all()), "visibleFraction006": round(float(vis6.mean()), 3), "visibleFractionWithProtectedEnvelope": round(float(visP.mean()), 3)})
    hidden = [r for r in rows if r["visibleFractionWithProtectedEnvelope"] < 1]
    # sight-line limit set by the protected envelope's top front edge (PosY side only: the envelope reaches y 81 in front of the board)
    edge = None
    if sy > 0:
        slope = (lo[2] - PROT["max"][2]) / (PROT["max"][1] - plane)                                # plane = face y here (PosY)
        edge = {"boardBottomEdge": [round(float(plane), 3), round(float(lo[2]), 3)], "envelopeTopFrontEdge": [PROT["max"][1], PROT["max"][2]],
                "rule": "a viewpoint at (y, z) on the board's side sees the whole board over the envelope when z >= %.3f - %.4f * (y - %.2f)" % (lo[2], slope, plane),
                "example": {"y300": round(float(lo[2] - slope * (300 - plane)), 2), "y150": round(float(lo[2] - slope * (150 - plane)), 2), "y100": round(float(lo[2] - slope * (100 - plane)), 2)}}
    rep["faces"][name] = {
        "socketSiteM": s.tolist(), "socketUeLocalCm": sk["ueLocalCm"], "facingSite": n.tolist(), "facingUe": sk["facingUe"], "orientationAuthority": "FBX socket node (+X = facing, +Z = up)",
        "faceRectSiteM": {"min": lo.round(4).tolist(), "max": hi.round(4).tolist()}, "faceSizeM": {"width": round(W, 4), "height": round(Hh, 4)},
        "faceSizeUeCm": {"widthAlongUeY": round(W * 100, 2), "heightAlongUeZ": round(Hh * 100, 2)}, "widthAxisSite": w_ax.tolist(), "widthAxisUe": [0.0, 1.0, 0.0],
        "socketInFrontOfFaceM": RB[name]["socketInFrontOfFaceM"], "socketAtFaceCentre": bool(np.allclose(s[[0, 2]], ((lo + hi) / 2)[[0, 2]], atol=1e-6)),
        "suggestedTextAreaM": {"width": round(W - 2 * inset, 3), "height": round(Hh - 2 * inset, 3), "insetM": inset, "note": "keep glyphs inside; the board edge stays a plain green frame"},
        "frontClearDepthM": {"min": round(float(free.min()), 3) if np.isfinite(free.min()) else None, "samples": int(len(G)), "unobstructedTo400m": int((~np.isfinite(free)).sum()),
                             "note": "free depth along the face normal from every 0.25 m face sample to the first 006A / 006B triangle; inf = nothing within 400 m"},
        "sightLines": rows, "partiallyHiddenViewpoints": len(hidden), "protectedEnvelopeSightLimit": edge}
    print("FACE", name, rep["faces"][name]["faceSizeM"], "clear", rep["faces"][name]["frontClearDepthM"]["min"], "hidden", [(r["viewpoint"], r["visibleFraction006"], r["visibleFractionWithProtectedEnvelope"]) for r in hidden][:8])
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TEXT_FACES_OK")
