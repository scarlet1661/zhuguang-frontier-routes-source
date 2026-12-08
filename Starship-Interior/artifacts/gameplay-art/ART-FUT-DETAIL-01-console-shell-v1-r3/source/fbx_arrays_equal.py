# ART-FUT-DETAIL-01 console-shell-v1-r3 (Claude): are two FBX meshes the same data, layer by layer? Every geometry array (vertices, polygon
# indices, edges, normals, tangents, binormals, UV layers, material, smoothing) compared value for value on the raw file (file bytes differ
# anyway: the exporter writes a creation time). Usage: python fbx_arrays_equal.py <out json> <a.fbx>|<b.fbx> ...
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import parse_fbx, find
def arrays(path):
    g = find(find(parse_fbx(path), "Objects")[0][2], "Geometry"); assert len(g) == 1, path; out = {}
    for n in g[0][2]:
        if n[1] and isinstance(n[1][0], list): out[n[0]] = n[1][0]
        for k in n[2]:
            if k[1] and isinstance(k[1][0], (list, bytes)): out["%s/%s/%s" % (n[0], n[1][0] if n[1] else "", k[0])] = k[1][0]
    return out
rep = {}
for spec in sys.argv[2:]:
    a, b = spec.split("|"); A, B = arrays(a), arrays(b); keys = sorted(set(A) | set(B))
    eq = {k: bool(k in A and k in B and np.array_equal(np.array(A[k], dtype=object) if isinstance(A[k], bytes) else np.array(A[k]), np.array(B[k], dtype=object) if isinstance(B[k], bytes) else np.array(B[k]))) for k in keys}
    rep[os.path.basename(a)] = {"a": a, "b": b, "arrays": len(keys), "allEqual": all(eq.values()), "different": [k for k, v in eq.items() if not v]}
    print("ARRAYS", os.path.basename(a), len(keys), "allEqual", all(eq.values()), [k for k, v in eq.items() if not v][:6], flush=True)
json.dump(rep, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
