# ART-FUT-DETAIL-01 console-shell-v1-r1 (Claude): triangle quality on the raw FBX values, with the formulas of Codex's
# console-shell-independent.json (MAIN-195):
#   micro triangle:    area < 0.01 mm^2
#   extreme sliver:    aspect = longestEdge^2 / (2 * area)  (= longest edge / its altitude)  > 1000
# Reports counts, the triangle indices in file order, the shortest edge and the ten worst triangles with raw FBX centroids (metres).
# Usage: python face_quality.py <out json> <label>=<fbx path>[:<model name>] ...
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
def quality(path, name):
    m = model_mesh(path, name); V = np.array(m["vertices"], np.float64); P = m["polygons"]; assert all(len(p) == 3 for p in P), path
    TR = V[np.array(P)]; e = np.linalg.norm(TR - np.roll(TR, -1, axis=1), axis=2) * 1000                       # mm
    area = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2 * 1e6               # mm^2
    aspect = e.max(1) ** 2 / (2 * np.maximum(area, 1e-300)); worst = np.argsort(-aspect)[:10]
    return {"triangles": len(TR), "microTrianglesBelow001mm2": int((area < 0.01).sum()), "aspectOver1000": int((aspect > 1000).sum()),
            "maxAspect": round(float(aspect.max()), 3), "minAreaMm2": round(float(area.min()), 6), "shortestEdgeMm": round(float(e.min()), 6),
            "microTriangleIndices": [int(i) for i in np.where(area < 0.01)[0]], "aspectOver1000Indices": [int(i) for i in np.where(aspect > 1000)[0]],
            "worst": [{"index": int(i), "areaMm2": round(float(area[i]), 6), "aspect": round(float(aspect[i]), 1),
                       "rawFbxCentroidMetres": [round(float(c), 6) for c in TR[i].mean(0)]} for i in worst]}
if __name__ == "__main__":
    out = {"definitions": {"micro": "area < 0.01 mm^2", "aspect": "longestEdge^2 / (2 * area), flagged when > 1000"}, "meshes": {}}
    for a in sys.argv[2:]:
        label, spec = a.split("=", 1); path, _, name = spec.partition("|")
        name = name or os.path.splitext(os.path.basename(path))[0]; q = quality(path, name); q["file"] = path; out["meshes"][label] = q
        print("QUALITY", label, q["triangles"], "micro", q["microTrianglesBelow001mm2"], "aspect>1000", q["aspectOver1000"], "maxAspect", q["maxAspect"], "shortestEdgeMm", q["shortestEdgeMm"])
    json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
