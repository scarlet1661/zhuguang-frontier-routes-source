# ART-FUT-DETAIL-01 console-shell-v1-r2 (Claude): are two FBX meshes the same data? Compares the raw float64 arrays read from both files:
# vertices, polygon vertex indices, per-corner normals and every UV layer (exact equality and max abs difference), and order-independently:
# the same set of triangles (exact corner positions) with the same per-corner UV0 and normal. File bytes differ anyway (the FBX exporter
# writes a creation time), so this is the check that a rebuild did not change a mesh.
# Usage: python same_mesh.py <out json> <fbx a> <fbx b>
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
OUTP, A, B = sys.argv[1:4]
def load(p): n = os.path.splitext(os.path.basename(p))[0]; return model_mesh(p, n)
a, b = load(A), load(B); r = {"a": os.path.basename(A), "b": os.path.basename(B)}
r["polygonsEqual"] = a["polygons"] == b["polygons"]
for k, x, y in [("vertices", a["vertices"], b["vertices"])] + [("normals:" + n, a["normals"][n], b["normals"].get(n, [])) for n in a["normals"]] + \
               [("uv:" + n, a["uvs"][n], b["uvs"].get(n, [])) for n in a["uvs"]]:
    X, Y = np.array(x), np.array(y); same_shape = X.shape == Y.shape
    r[k] = {"equal": bool(same_shape and np.array_equal(X, Y)), "maxAbsDiff": float(np.abs(X - Y).max()) if same_shape and X.size else None, "shapes": [list(X.shape), list(Y.shape)]}
r["identical"] = r["polygonsEqual"] and all(v["equal"] for k, v in r.items() if isinstance(v, dict))
# order-independent: the same triangles (corner positions, exact) with the same per-corner UV0 / normal, whatever the vertex / face order
def corners(m):
    V = np.array(m["vertices"]); P = m["polygons"]; UV = np.array(m["uvs"]["UVMap"]); N = np.array(m["normals"][""]); out, k = {}, 0
    for p in P:
        key = frozenset(tuple(V[i]) for i in p); out[key] = {tuple(V[i]): (tuple(UV[k + j]), tuple(N[k + j])) for j, i in enumerate(p)}; k += len(p)
    return out
ca, cb = corners(a), corners(b); common = set(ca) & set(cb)
uvd = max((float(np.abs(np.array(ca[t][p][0]) - np.array(cb[t][p][0])).max()) for t in common for p in ca[t]), default=0.0)
nd = max((float(np.abs(np.array(ca[t][p][1]) - np.array(cb[t][p][1])).max()) for t in common for p in ca[t]), default=0.0)
r["orderIndependent"] = {"trianglesA": len(ca), "trianglesB": len(cb), "common": len(common), "onlyA": len(set(ca) - set(cb)), "onlyB": len(set(cb) - set(ca)),
                         "uvMaxDiffOnCommon": uvd, "normalMaxDiffOnCommon": nd}
r["sameGeometryAndUv"] = len(common) == len(ca) == len(cb) and uvd == 0.0 and nd < 1e-6
json.dump(r, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SAME_MESH arrays", r["identical"], "geometry+uv", r["sameGeometryAndUv"], r["orderIndependent"])
