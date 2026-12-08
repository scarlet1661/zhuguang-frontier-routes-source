# ART-GP-006C (Claude, MAIN-176 / 177): vertex-by-vertex seam report between terrain chunks, read from the delivered files only.
# For every grid vertex shared by two chunks (edge or corner) - near / near, near / far and far / far - it compares:
#   position  the review OBJ "v" line text and the raw FBX Vertices values (float64 as stored)
#   normal    raw FBX LayerElementNormal resolved per vertex (ByVertice / ByPolygonVertex, Direct / IndexToDirect): bit equality of the
#             stored values and the angle in degrees (arccos of the dot of the float64-normalised vectors; two identical vectors give
#             up to ~1.3e-6 deg from arccos rounding near 1 - the 0.01 deg target is far above that floor)
#   colour    raw FBX LayerElementColor "Col" per vertex (RGBA, linear), max abs difference
#   UV        raw FBX LayerElementUV per vertex, max abs difference
# Shading continuity across the near / far border: angle between neighbouring vertex normals 5 m apart across the border, against the same
# step one grid line further out (inside the far pack). Every FBX value is resolved per vertex only after checking that all polygon
# corners of that vertex carry the same value. Site frame: FBX (x', y', z') = (y, -x, z) of site metres.
# A pack argument may list several staging dirs separated by ';' - data/build.json comes from the first that has one and every file
# from the first that holds it (near-r2 ships only the 4 re-exported FBX; its OBJ are the unchanged r1 files). FAR may be "-".
# Usage: python seam_report.py <near staging[;near r1 staging]> <far staging | -> <out dir>
import sys, os, json, csv, math, hashlib
import numpy as np
NEAR, FAR, OUT = [a.split(";") if a != "-" else [] for a in sys.argv[1:3]] + [sys.argv[3]]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def find(dirs, rel): return next(os.path.join(d, rel) for d in dirs if os.path.exists(os.path.join(d, rel)))
def layer(g, L, key, vi, nv):
    n = cr.find(g, L)
    if not n: return None
    n = n[0][2]; mp, rf = cr.find(n, "MappingInformationType")[0][1][0], cr.find(n, "ReferenceInformationType")[0][1][0]
    raw = np.asarray(cr.find(n, key)[0][1][0]); w = {"Normals": 3, "Colors": 4, "UV": 2}[key]; D = raw.reshape(-1, w)
    if rf == b"IndexToDirect": D = D[np.asarray(cr.find(n, {"Normals": "NormalsIndex", "Colors": "ColorIndex", "UV": "UVIndex"}[key])[0][1][0])]
    if mp == b"ByVertice": assert len(D) == nv; return D, mp.decode(), 0.0
    assert mp == b"ByPolygonVertex" and len(D) == len(vi); per = np.zeros((nv, w)); per[vi] = D; spread = float(np.abs(per[vi] - D).max())
    return per, mp.decode(), spread
def chunk(dirs, pc):
    l = pc["lods"][0]; fp, op = find(dirs, l["fbxFile"]), find(dirs, l["reviewObjFile"]); top = cr.parse_fbx(fp); g = [x for x in cr.find(cr.find(top, "Objects")[0][2], "Geometry") if x[1][2] == b"Mesh"][0][2]
    V = np.asarray(cr.find(g, "Vertices")[0][1][0]).reshape(-1, 3); I = np.asarray(cr.find(g, "PolygonVertexIndex")[0][1][0]); vi = np.where(I < 0, -I - 1, I)
    N, nm, ns = layer(g, "LayerElementNormal", "Normals", vi, len(V)); C, cm, cs = layer(g, "LayerElementColor", "Colors", vi, len(V)); U, um, us = layer(g, "LayerElementUV", "UV", vi, len(V))
    txt = [ln.rstrip("\n") for ln in open(op, encoding="utf-8") if ln.startswith("v ")]; assert len(txt) == len(V)
    i0, i1, j0, j1 = pc["terrainGrid"]["lines"]; ny = j1 - j0 + 1; assert len(V) == (i1 - i0 + 1) * ny
    S = np.stack([-V[:, 1], V[:, 0], V[:, 2]], 1); T = np.array([[float(x) for x in t.split()[1:4]] for t in txt]); assert np.abs(S - T).max() < 1e-3   # FBX order = OBJ order
    k = np.arange(len(V)); key = {(int(a), int(b)): int(n) for a, b, n in zip(i0 + k // ny, j0 + k % ny, k)}
    return {"id": pc["id"], "V": V, "N": np.stack([-N[:, 1], N[:, 0], N[:, 2]], 1), "C": C, "U": U, "txt": txt, "key": key, "grid": (i0, i1, j0, j1),
            "layers": {"normal": [nm, ns], "colour": [cm, cs], "uv": [um, us]}, "fbx": os.path.relpath(fp, os.path.dirname(dirs[0])).replace("\\", "/"), "fbxSha256": sha(fp),
            "obj": os.path.relpath(op, os.path.dirname(dirs[0])).replace("\\", "/"), "objSha256": sha(op)}
CH = {}
for dirs, tag in ((NEAR, "near"), (FAR, "far")):
    if not dirs: continue
    bj = json.load(open(find(dirs, os.path.join("data", "build.json")), encoding="utf-8"))
    for pc in bj["pieces"]:
        if "_Terrain_" in pc["id"]: c = chunk(dirs, pc); c["pack"] = tag; CH[pc["id"]] = c
def ang(a, b): return np.degrees(np.arccos(np.clip((a * b).sum(-1) / np.linalg.norm(a, axis=-1) / np.linalg.norm(b, axis=-1), -1, 1)))
rows, summ = [], {}
ids = sorted(CH)
for x in range(len(ids)):
    for y in range(x + 1, len(ids)):
        A, B = CH[ids[x]], CH[ids[y]]; common = sorted(set(A["key"]) & set(B["key"]))
        if not common: continue
        kind = "near/far" if A["pack"] != B["pack"] else A["pack"] + "/" + B["pack"]
        if A["pack"] == "far" and B["pack"] == "near": A, B = B, A
        ia = np.array([A["key"][c] for c in common]); ib = np.array([B["key"][c] for c in common])
        txt_eq = np.array([A["txt"][i] == B["txt"][j] for i, j in zip(ia, ib)]); pos_eq = np.all(A["V"][ia] == B["V"][ib], 1)
        an = ang(A["N"][ia], B["N"][ib]); dc = np.abs(A["C"][ia] - B["C"][ib]).max(1); du = np.abs(A["U"][ia] - B["U"][ib]).max(1); n_eq = np.all(A["N"][ia] == B["N"][ib], 1)
        summ["%s | %s" % (A["id"][17:], B["id"][17:])] = {"kind": kind, "sharedVertices": len(common), "objTextIdentical": int(txt_eq.sum()), "fbxPositionsIdentical": int(pos_eq.sum()), "fbxNormalsIdentical": int(n_eq.sum()),
                                                        "normalAngleDegMax": float(an.max()), "normalsAbove0p01deg": int((an > .01).sum()), "colourMaxAbsDiff": float(dc.max()), "uvMaxAbsDiff": float(du.max())}
        for (gi, gj), i, j, te, pe, ne, a_, c_, u_ in zip(common, ia, ib, txt_eq, pos_eq, n_eq, an, dc, du):
            rows.append([kind, A["id"][17:], B["id"][17:], gi, gj, A["txt"][i][2:], bool(te), bool(pe), *A["N"][i].tolist(), *B["N"][j].tolist(), bool(ne), "%.3g" % a_,
                         *np.round(A["C"][i], 6), *np.round(B["C"][j], 6), float(c_), *A["U"][i].tolist(), *B["U"][j].tolist(), float(u_)])
with open(os.path.join(OUT, "seam-vertices.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["kind", "chunkA", "chunkB", "gridI", "gridJ", "objVertexText_siteM", "objTextIdentical", "fbxPositionIdentical", "nA_x", "nA_y", "nA_z", "nB_x", "nB_y", "nB_z",
                                    "fbxNormalIdentical", "normalAngleDeg", "colA_r", "colA_g", "colA_b", "colA_a", "colB_r", "colB_g", "colB_b", "colB_a", "colourMaxAbsDiff",
                                    "uvA_u", "uvA_v", "uvB_u", "uvB_v", "uvMaxAbsDiff"]); w.writerows(rows)
cont = None
if FAR and NEAR:                                                                          # shading continuity across the near / far border (5 m steps)
    E2, E4 = min(c["grid"][0] for c in CH.values() if c["pack"] == "near"), max(c["grid"][1] for c in CH.values() if c["pack"] == "near")
    def nrm_at(gi, gj, pack):
        for c in CH.values():
            if c["pack"] == pack and (gi, gj) in c["key"]: return c["N"][c["key"][(gi, gj)]]
    k_near, k_far, k_far2 = [], [], []
    for gi in range(E2, E4 + 1):
        for gj in range(E2, E4 + 1):
            on_x, on_y = gi in (E2, E4), gj in (E2, E4)
            if on_x == on_y: continue                                                     # edges only (corners have no single outward direction)
            s = (-1 if gi == E2 else 1, 0) if on_x else (0, -1 if gj == E2 else 1)        # outward step
            nb = nrm_at(gi, gj, "near"); ni = nrm_at(gi - s[0], gj - s[1], "near"); no = nrm_at(gi + s[0], gj + s[1], "far"); no2 = nrm_at(gi + 2 * s[0], gj + 2 * s[1], "far")
            k_near.append(float(ang(nb, ni))); k_far.append(float(ang(nb, no))); k_far2.append(float(ang(no, no2)))
    def st(a): a = np.asarray(a); return {"n": int(len(a)), "maxDeg": round(float(a.max()), 4), "p99Deg": round(float(np.percentile(a, 99)), 4), "meanDeg": round(float(a.mean()), 4)}
    cont = {"borderToNearInward": st(k_near), "borderToFarOutward": st(k_far), "farOutwardToNextFar": st(k_far2),
            "note": "angle between neighbouring vertex normals 5 m apart across the near / far border; the third row is the same step one line further out, entirely in the far pack (reference)"}
groups = {}
for v in summ.values():
    g = groups.setdefault(v["kind"], {"pairs": 0, "sharedVertices": 0, "objTextIdentical": 0, "fbxPositionsIdentical": 0, "fbxNormalsIdentical": 0, "normalAngleDegMax": 0.0, "normalsAbove0p01deg": 0,
                                      "colourMaxAbsDiff": 0.0, "uvMaxAbsDiff": 0.0})
    g["pairs"] += 1
    for k in ("sharedVertices", "objTextIdentical", "fbxPositionsIdentical", "fbxNormalsIdentical", "normalsAbove0p01deg"): g[k] += v[k]
    for k in ("normalAngleDegMax", "colourMaxAbsDiff", "uvMaxAbsDiff"): g[k] = max(g[k], v[k])
passed = all(g["sharedVertices"] == g["objTextIdentical"] == g["fbxPositionsIdentical"] and g["normalAngleDegMax"] <= .01 and g["colourMaxAbsDiff"] == 0 and g["uvMaxAbsDiff"] == 0 for g in groups.values())
rep = {"criterion": "every shared vertex: OBJ text and raw FBX position identical, colour and UV identical, normal angle <= 0.01 deg (target; bit-identical normals give 0 up to the arccos floor ~1.3e-6 deg)",
       "passed": bool(passed), "inputs": {"near": [os.path.basename(d) for d in NEAR], "far": [os.path.basename(d) for d in FAR]},
       "chunks": {c["id"][17:]: dict(c["layers"], pack=c["pack"], fbx=c["fbx"], fbxSha256=c["fbxSha256"], obj=c["obj"], objSha256=c["objSha256"]) for c in CH.values()},
       "byKind": groups, "pairs": summ, "borderShading": cont, "csv": "seam-vertices.csv (one row per shared vertex and chunk pair; normals in site axes as stored, float32 values)"}
json.dump(rep, open(os.path.join(OUT, "seam-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SEAM_REPORT passed", passed, json.dumps(groups), json.dumps(cont))
