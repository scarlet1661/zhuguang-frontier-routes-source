# MAIN-161 P3 follow-up (Claude): compare a dry build of the fixed generator (exact quarter-turn export, 005B road junction split) with
# the CURRENTLY DELIVERED pieces (fix staging where replaced, else base staging), on the raw FBX vertex values in float64.
# Reports per piece: vertex / triangle counts and the largest coordinate change in metres and in float32 ulps of the vertex's largest
# coordinate (the rotation leak scales with the other coordinate, so a near-zero component can move by more than its own ulp).
# Expected: every piece moves by at most 1 ulp (the removed rotation jitter); only 005B VistaGround changes topology (+2 triangles).
# Usage: python compare_dry.py <out json> <label>=<base staging>,<fix staging>,<dry staging> ...
import sys, os, json, math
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
    return V, tris
def ulp(x): return np.spacing(np.abs(x).astype(np.float32)).astype(np.float64)
def main():
  out = {}
  for s in sys.argv[2:]:
    label, dirs = s.split("=", 1); base, fix, dry = dirs.split(",")
    names = [r["name"] for r in json.load(open(os.path.join(dry, "data", "build.json"), encoding="utf-8"))["pieces"]]
    rows = {}
    for n in names:
        d = os.path.join(fix, "fbx", n + ".fbx"); src = "fix" if os.path.exists(d) else "base"; d = d if src == "fix" else os.path.join(base, "fbx", n + ".fbx")
        A, ta = raw(d); B, tb = raw(os.path.join(dry, "fbx", n + ".fbx"))
        r = {"deliveredFrom": src, "verts": [len(A), len(B)], "tris": [ta, tb]}
        if len(A) == len(B):
            D = np.abs(A - B); u = D / ulp(np.maximum(np.abs(A), np.abs(B)).max(1, keepdims=True))   # in ulps of the vertex's largest coordinate
            r.update({"maxDelta_mm": round(float(D.max()) * 1000, 5), "maxDelta_ulp": round(float(u.max()), 2), "verticesMoved": int((D.max(1) > 0).sum())})
        rows[n] = r
    out[label] = rows
    for n, r in rows.items(): print(label, n, r)
  json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if __name__ == "__main__": main()
