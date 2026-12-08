# Cargo-label PROPOSAL v2 (Claude): check the proposed label frames (label-faces.json) against the REAL crate meshes (cases-dump.json).
# For every prototype and face, on the label surface (1 mm off the body) and on the runtime-text plane (2 mm off the body):
#  - coplanar overlap: mesh triangles in the same plane (parallel within 0.01 deg, plane gap < 0.05 mm) whose 2D overlap with the
#    rectangle exceeds 1 mm^2 - the same threshold Codex uses for MAIN-159;
#  - penetration: any mesh triangle crossing the rectangle's interior;
#  - the nearest parallel mesh surface behind the rectangle (expected: the body face, 1 mm / 2 mm away).
# Also checks label frame vs label frame on the same crate, and the hold stacking gaps from FWayfarerCargo::Plan.
# Usage: python check_labels.py <cases-dump.json> <label-faces.json> <out json>
import json, sys, collections
import numpy as np
D = json.load(open(sys.argv[1], encoding="utf-8"))["parts"]; S = json.load(open(sys.argv[2], encoding="utf-8")); OUT = sys.argv[3]
tris = collections.defaultdict(list)
for cid, p in D.items():
    proto = p["sourcePath"].split("/")[1]; V = np.array(p["verts"]) * 100.0 + np.array(p["origin"])
    for poly in p["polys"]:
        for i in range(1, len(poly) - 1): tris[proto].append((cid, V[[poly[0], poly[i], poly[i + 1]]]))
def clip(subject, a, b):
    """Clip a 2D polygon by the half-plane left of the directed edge a->b (rectangle is CCW)."""
    out = []
    for i in range(len(subject)):
        P, Q = subject[i], subject[(i + 1) % len(subject)]
        sp = (b[0] - a[0]) * (P[1] - a[1]) - (b[1] - a[1]) * (P[0] - a[0]); sq = (b[0] - a[0]) * (Q[1] - a[1]) - (b[1] - a[1]) * (Q[0] - a[0])
        if sp >= 0: out.append(P)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])))
    return out
def area(poly): return .5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
def check_rect(proto, centre, n, u, half):
    """Rectangle centred at `centre`, normal n, axes u / up, half sizes (hu, hv). Returns coplanar overlaps, penetrations, gap behind."""
    v = np.array([0, 0, 1.0]); hu, hv = half; R = [(-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv)]
    cop, pen, behind = [], [], None
    for cid, T in tris[proto]:
        d = (T - centre) @ n; uv = [((t - centre) @ u, (t - centre) @ v) for t in T]
        tn = np.cross(T[1] - T[0], T[2] - T[0]); L = np.linalg.norm(tn)
        if L < 1e-9: continue
        par = abs(abs(tn @ n) / L - 1) < 1.5e-8                                                   # parallel within ~0.01 deg
        poly = uv
        for i in range(4): poly = clip(poly, R[i], R[(i + 1) % 4]) if poly else poly
        a2 = area(poly) if poly else 0.0
        if par and a2 > 1e-6:
            g = float(d.mean())
            if abs(g) < .005 and a2 > .01: cop.append({"cpart": cid, "overlap_mm2": round(a2 * 100, 3), "planeGap_mm": round(g * 10, 4)})
            if g < 0 and (behind is None or -g < behind): behind = -g
        elif not par and d.min() < -1e-6 and d.max() > 1e-6:
            pts = []                                                                               # triangle / plane intersection segment
            for i in range(3):
                a, b = i, (i + 1) % 3
                if (d[a] < 0) != (d[b] < 0):
                    t = d[a] / (d[a] - d[b]); P = T[a] + t * (T[b] - T[a]); pts.append(((P - centre) @ u, (P - centre) @ v))
            if len(pts) == 2:
                (x0, y0), (x1, y1) = pts; lo, hi = 0.0, 1.0                                         # Liang-Barsky against the open rectangle
                for p_, q_ in ((-(x1 - x0), x0 + hu), (x1 - x0, hu - x0), (-(y1 - y0), y0 + hv), (y1 - y0, hv - y0)):
                    if abs(p_) < 1e-12:
                        if q_ <= 1e-6: lo, hi = 1, 0
                    else:
                        t = q_ / p_
                        if p_ < 0: lo = max(lo, t)
                        else: hi = min(hi, t)
                if hi - lo > 1e-6: pen.append({"cpart": cid, "segment": [[round(c, 3) for c in pts[0]], [round(c, 3) for c in pts[1]]]})
    return cop, pen, (round(behind * 10, 3) if behind is not None else None)
rep = {"thresholds": {"coplanarOverlap_mm2": 1.0, "planeGap_mm": 0.05, "parallel_deg": 0.01}, "prototypes": {}, "totals": collections.Counter()}
for proto, faces in S["prototypes"].items():
    r = {}
    for fname, f in faces.items():
        n, u = np.array(f["normal"]), np.array(f["uAxis"]); w, h = f["size_cm"]
        cop, pen, gap = check_rect(proto, np.array(f["labelCentre_cm"]), n, u, (w / 2, h / 2))
        ts = f["textSafe"]["labelLocal_cm"]; tc = np.array(f["labelCentreOnFace_cm"]) + n * S["runtimeTextPlaneOffset_mm"] / 10
        tc = tc + u * (ts["u"][0] + ts["u"][1]) / 2 + np.array([0, 0, 1.0]) * (ts["v"][0] + ts["v"][1]) / 2
        tcop, tpen, tgap = check_rect(proto, tc, n, u, ((ts["u"][1] - ts["u"][0]) / 2, (ts["v"][1] - ts["v"][0]) / 2))
        r[fname] = {"label": {"coplanarOverlaps": cop, "penetrations": pen, "gapToSurfaceBehind_mm": gap},
                    "textPlane": {"coplanarOverlaps": tcop, "penetrations": tpen, "gapToSurfaceBehind_mm": tgap}}
        rep["totals"]["coplanar"] += len(cop) + len(tcop); rep["totals"]["penetrations"] += len(pen) + len(tpen); rep["totals"]["frames"] += 2
    rep["prototypes"][proto] = r
# label frames vs each other on one crate: all four lie on different faces; check their 3D boxes do not meet
lab_boxes = 0
for proto, faces in S["prototypes"].items():
    C = {k: np.array(f["labelCorners_cm"]) for k, f in faces.items()}
    for a in C:
        for b in C:
            if a < b and np.all(C[a].max(0) >= C[b].min(0)) and np.all(C[b].max(0) >= C[a].min(0)): lab_boxes += 1
rep["totals"]["labelFrameContacts"] = lab_boxes
# hold stacking (FWayfarerCargo::Plan, WayfarerCargo.cpp: S1 at ((col-.5)*.575, .18+level*.535, -(row-.5)*.525) m Unity = UE (Y, Z, X)):
# neighbour pitch UE Y 57.5 / X 52.5 / Z 53.5 cm vs S1 body 54 x 50 x 50 -> face-to-face gaps; the most proud existing part is 1.5 cm.
rep["holdS1Gaps_cm"] = {"aisleFaces_Y": round(57.5 - 54, 3), "endFaces_X": round(52.5 - 50, 3), "levels_Z": round(53.5 - 50, 3),
                        "existingMostProud_cm": 1.5, "labelAndTextPlane_cm": S["runtimeTextPlaneOffset_mm"] / 10,
                        "note": "two facing labels need 2 x 0.2 cm; the tightest gap (end faces, 2.5 cm) leaves 2.1 cm"}
rep["totals"] = dict(rep["totals"])
json.dump(rep, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CHECK", rep["totals"], "behind(label/text) e.g.", rep["prototypes"]["supplies_S1_secured"]["+Y"]["label"]["gapToSurfaceBehind_mm"], rep["prototypes"]["supplies_S1_secured"]["+Y"]["textPlane"]["gapToSurfaceBehind_mm"],
      "L4 +X", rep["prototypes"]["equipment_L4_secured"]["+X"]["label"]["gapToSurfaceBehind_mm"])
