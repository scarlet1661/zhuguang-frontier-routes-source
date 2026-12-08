# MAIN-161 P3 follow-up (Claude): compare every FBX of a dry build (exact quarter-turn export) with the same-named FBX of a reference
# folder (the delivered staging, or a previous work build), on the raw FBX values in float64. Per file: vertex / triangle counts, the
# largest coordinate change in mm and in float32 ulps of the vertex's largest coordinate, and - when both carry exported normals - the
# largest per-corner normal angle change (normals expanded through MappingInformationType / NormalsIndex first). Expected: a few ulps
# at most (the removed rotation jitter), identical topology.
# Usage: python compare_fbx_dirs.py <out json> <label>=<reference fbx dir>,<dry fbx dir> ...
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coplanar_raw import parse_fbx, find
import numpy as np
def raw(path):
    objs = find(parse_fbx(path), "Objects")[0][2]; g = [g for g in find(objs, "Geometry") if g[1][2] == b"Mesh"][0]
    V = np.array(find(g[2], "Vertices")[0][1][0]).reshape(-1, 3); I = find(g[2], "PolygonVertexIndex")[0][1][0]
    tris, n = 0, 0
    for k in I:
        n += 1
        if k < 0: tris += n - 2; n = 0
    le = find(g[2], "LayerElementNormal"); N = None
    if le:                                                   # expand to one normal per polygon corner (file order), whatever the layout:
        kid = {k[0]: k[1] for k in le[0][2]}                 # IndexToDirect de-duplicates, so the raw array order is not comparable
        if "Normals" in kid:
            N = np.array(kid["Normals"][0]).reshape(-1, 3)
            if kid.get("ReferenceInformationType", [b"Direct"])[0] == b"IndexToDirect": N = N[np.array(kid["NormalsIndex"][0])]
            if kid.get("MappingInformationType", [b"ByPolygonVertex"])[0] in (b"ByVertice", b"ByVertex"): N = N[np.array([k if k >= 0 else -k - 1 for k in I])]
    return V, tris, N
def ulp(x): return np.spacing(np.abs(x).astype(np.float32)).astype(np.float64)
def main():
    out = {}
    for s in sys.argv[2:]:
        label, dirs = s.split("=", 1); ref, dry = dirs.split(","); rows = {}
        for f in sorted(glob.glob(os.path.join(dry, "*.fbx"))):
            n = os.path.basename(f)[:-4]; r_ = os.path.join(ref, n + ".fbx")
            if not os.path.exists(r_): rows[n] = {"reference": "missing"}; continue
            A, ta, NA = raw(r_); B, tb, NB = raw(f); r = {"verts": [len(A), len(B)], "tris": [ta, tb]}
            if len(A) == len(B):
                D = np.abs(A - B); u = D / ulp(np.maximum(np.abs(A), np.abs(B)).max(1, keepdims=True))
                r.update({"maxDelta_mm": round(float(D.max()) * 1000, 5), "maxDelta_ulp": round(float(u.max()), 2), "verticesMoved": int((D.max(1) > 0).sum())})
            if NA is not None and NB is not None and len(NA) == len(NB):
                c = np.clip(np.sum(NA * NB, 1) / np.maximum(np.linalg.norm(NA, axis=1) * np.linalg.norm(NB, axis=1), 1e-30), -1, 1)
                r["maxNormalAngle_deg"] = round(float(np.degrees(np.arccos(c)).max()), 5)
            rows[n] = r
        out[label] = rows
        worst = max((r.get("maxDelta_ulp", 0) for r in rows.values()), default=0)
        topo = all(r.get("verts", [0, 1])[0] == r.get("verts", [0, 1])[1] and r.get("tris", [0, 1])[0] == r.get("tris", [0, 1])[1] for r in rows.values())
        print(label, "files", len(rows), "sameTopology", topo, "worstUlp", worst, "maxDelta_mm", max((r.get("maxDelta_mm", 0) for r in rows.values()), default=0),
              "maxNormalAngle_deg", max((r.get("maxNormalAngle_deg", 0) for r in rows.values()), default=0))
        for n, r in rows.items():
            if r.get("maxDelta_ulp", 0) > 1 or r.get("reference") or r.get("verts", [0, 0])[0] != r.get("verts", [0, 0])[1]: print("  ", n, r)
    json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if __name__ == "__main__": main()
