# ART-GP-006 MAIN-172 fix (Claude): berth-07 socket orientation evidence from the RAW binary FBX (float64, no importer).
# For every SOCKET_* null under the Berth07Marker mesh model: parent (Connections), Lcl Translation / Lcl Rotation, its +X axis in
# the mesh model's space, and the outward normal (LayerElementNormal) of the board face it sits in front of - both live in the same
# FBX space, so "socket +X == board normal" holds whatever axis conversion an importer applies. Then the ART-GP-005/006 convention
# (UE local = (x, -y, z), cm, + pivot) gives the UE position / facing to compare with manifest.json. Run on the r2 (before) and the
# r3 (after) FBX. Usage: python socket_check.py <fbx> <manifest.json> <part id> <out json>
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
FBX, MAN, PID, OUTJ = sys.argv[1:5]
top = cr.parse_fbx(FBX); objs = cr.find(top, "Objects")[0][2]; conn = cr.find(top, "Connections")[0][2]
models = {m[1][0]: m for m in cr.find(objs, "Model")}; parent = {c[1][1]: c[1][2] for c in conn if c[1][0] == b"OO"}
mesh = next(m for m in models.values() if m[1][2] == b"Mesh"); geo_ = [g for g in cr.find(objs, "Geometry") if g[1][2] == b"Mesh"][0]
V = np.asarray(cr.find(geo_[2], "Vertices")[0][1][0], float).reshape(-1, 3); I = cr.find(geo_[2], "PolygonVertexIndex")[0][1][0]
ln = cr.find(geo_[2], "LayerElementNormal")[0][2]; N = np.asarray(cr.find(ln, "Normals")[0][1][0], float).reshape(-1, 3)
mapping = cr.find(ln, "MappingInformationType")[0][1][0]; ref = cr.find(ln, "ReferenceInformationType")[0][1][0]
NI = cr.find(ln, "NormalsIndex")[0][1][0] if ref == b"IndexToDirect" else None
polys, cur, k = [], [], 0
for x in I:
    cur.append((x if x >= 0 else -x - 1, k)); k += 1
    if x < 0: polys.append(cur); cur = []
def poly_normal(p):                                                                       # the exported normal of polygon p
    if mapping == b"ByPolygonVertex": ids = [kk for _, kk in p]
    elif mapping == b"ByPolygon": ids = [polys.index(p)]
    else: ids = [v for v, _ in p]
    n = np.mean([N[NI[i] if NI is not None else i] for i in ids], 0); return n / np.linalg.norm(n)
def rotmat(r):                                                                            # FBX default Euler order XYZ, degrees
    x, y, z = [math.radians(a) for a in r]
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]]); Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]]); return Rz @ Ry @ Rx
man = json.load(open(MAN, encoding="utf-8")); part = next(p for p in man["parts"] if p["id"] == PID); pv_cm = np.asarray(part["pivotUeCm"], float)
rep = {"fbx": os.path.basename(FBX), "meshModelLclRotation": cr.props70(mesh).get("Lcl Rotation", [0, 0, 0]), "normalsMapping": mapping.decode(), "sockets": {}}
for mid, m in models.items():
    name = m[1][1].split(b"\x00")[0].decode()
    if not name.startswith("SOCKET_"): continue
    pr = cr.props70(m); t = np.asarray(pr.get("Lcl Translation", [0, 0, 0]), float); r = list(pr.get("Lcl Rotation", [0, 0, 0])); xaxis = rotmat(r) @ np.array([1.0, 0, 0])
    # the board face this socket labels: polygons whose plane passes within 5 cm behind the socket and whose extent covers it
    best = None
    for p in polys:
        P = V[[v for v, _ in p]]; n = poly_normal(p); d = (t - P[0]) @ n
        if 0 < d < .05 and np.all(P.min(0) - .05 <= t + n * 0) is not None:
            q = t - n * d
            if np.all(q >= P.min(0) - 1e-6) and np.all(q <= P.max(0) + 1e-6) and (best is None or d < best[0]): best = (d, n, P.mean(0))
    exp = part["sockets"].get(name, {})
    ue_pos = 100 * np.array([t[0], -t[1], t[2]]) + pv_cm; ue_face = np.array([xaxis[0], -xaxis[1], xaxis[2]])
    row = {"parentIsMeshModel": parent.get(mid) == mesh[1][0], "lclTranslationFbx": t.tolist(), "lclRotationDegFbx": r, "socketXAxisFbx": xaxis.round(9).tolist(),
           "boardFaceNormalFbx": best[1].round(9).tolist() if best else None, "socketInFrontOfFaceM": round(float(best[0]), 6) if best else None,
           "xAxisMatchesBoardNormal": bool(best is not None and float(xaxis @ best[1]) > 1 - 1e-9),
           "uePositionCm": ue_pos.round(3).tolist(), "ueFacingByConvention": ue_face.round(9).tolist(),
           "manifestUeLocalCm": exp.get("ueLocalCm"), "manifestFacingUe": exp.get("facingUe"),
           "positionMatchesManifest": bool(exp and np.allclose(ue_pos - pv_cm, exp["ueLocalCm"], atol=.01)),
           "facingMatchesManifest": bool(exp and np.allclose(ue_face, exp["facingUe"], atol=1e-6))}
    rep["sockets"][name] = row
rep["passed"] = bool(rep["sockets"]) and all(s["parentIsMeshModel"] and s["xAxisMatchesBoardNormal"] and s["positionMatchesManifest"] and s["facingMatchesManifest"] for s in rep["sockets"].values())
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SOCKETS", rep["fbx"], "passed", rep["passed"], {k: (v["lclRotationDegFbx"], v["xAxisMatchesBoardNormal"], v["facingMatchesManifest"], v["ueFacingByConvention"]) for k, v in rep["sockets"].items()})
