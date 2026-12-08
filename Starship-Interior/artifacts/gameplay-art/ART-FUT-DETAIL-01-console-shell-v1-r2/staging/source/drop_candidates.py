# ART-FUT-DETAIL-01 console-shell-v1-r2 (Claude): which triangles could an Unreal mesh build drop? Read-only ranking on the raw FBX values
# (no Unreal run here; Codex's native import reported B LOD0 1120 -> 1117 and LOD1 718 -> 717). For every triangle, in Unreal centimetres:
# area, smallest altitude, shortest edge, and the cross-product length |e1 x e2| (2 x area); sorted ascending, with the gap to the next one,
# so a natural break at the reported count (3 / 1) shows up. These are candidates only until the native build names the triangles.
# Usage: python drop_candidates.py <out json> <label>=<fbx>|<count dropped> ...
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
out = {"units": "Unreal cm", "note": "candidates ranked by |e1 x e2|; not a native result", "meshes": {}}
for spec in sys.argv[2:]:
    label, rest = spec.split("=", 1); path, k = rest.split("|"); k = int(k); n = os.path.splitext(os.path.basename(path))[0]
    m = model_mesh(path, n); V = np.array(m["vertices"]) * 100; TR = V[np.array(m["polygons"])]
    e = np.linalg.norm(TR - np.roll(TR, -1, axis=1), axis=2); cr = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1)
    alt = cr / e.max(1); order = np.argsort(cr)
    rows = [{"tri": int(i), "crossCm2": float(cr[i]), "areaMm2": round(float(cr[i] / 2 * 100), 6), "minAltitudeMm": round(float(alt[i] * 10), 6),
             "shortestEdgeMm": round(float(e[i].min() * 10), 5), "centreUE": [round(float(c), 3) for c in TR[i].mean(0) * [1, -1, 1]]} for i in order[:12]]
    for a, b in zip(rows, rows[1:]): a["ratioToNext"] = round(b["crossCm2"] / a["crossCm2"], 2) if a["crossCm2"] > 0 else None
    out["meshes"][label] = {"triangles": len(TR), "reportedDropped": k, "smallest": rows,
                            "breakAfterReportedCount": rows[k - 1].get("ratioToNext") if k else None}
    print("DROP", label, len(TR), "reported", k, [(r["tri"], r["areaMm2"], r["minAltitudeMm"], r.get("ratioToNext")) for r in rows[:6]])
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
