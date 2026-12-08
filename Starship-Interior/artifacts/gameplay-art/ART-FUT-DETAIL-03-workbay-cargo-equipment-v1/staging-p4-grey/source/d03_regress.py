# ART-FUT-DETAIL-03 (Claude): regression of the current build scripts against a frozen batch: every FBX of the frozen package is compared
# with the same-named FBX of a fresh run on raw file values (vertices, polygons, normals, UV layers, Lcl transform). FBX bytes differ by
# their creation time stamp, so the comparison is on content. Read-only.
# Usage: python d03_regress.py <fbx_raw dir> <frozen fbx dir> <new fbx dir>
import sys, os, glob
import numpy as np
FBXRAW, OLD, NEW = sys.argv[1:4]; sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
worst = {"vertices": 0.0, "normals": 0.0, "uv": 0.0}; bad = []; n = 0
for f in sorted(glob.glob(os.path.join(OLD, "*.fbx"))):
    nm = os.path.splitext(os.path.basename(f))[0]; g = os.path.join(NEW, nm + ".fbx")
    if not os.path.exists(g): bad.append(nm + ": missing in the new run"); continue
    a, b = model_mesh(f, nm), model_mesh(g, nm); n += 1
    if a["polygons"] != b["polygons"] or a["lcl"] != b["lcl"] or sorted(a["uvs"]) != sorted(b["uvs"]): bad.append(nm + ": topology / transform / UV layer set differ"); continue
    worst["vertices"] = max(worst["vertices"], float(np.abs(np.array(a["vertices"]) - np.array(b["vertices"])).max()) * 100)
    worst["normals"] = max(worst["normals"], max(float(np.abs(np.array(a["normals"][k]) - np.array(b["normals"][k])).max()) for k in a["normals"]))
    worst["uv"] = max(worst["uv"], max(float(np.abs(np.array(a["uvs"][k]) - np.array(b["uvs"][k])).max()) for k in a["uvs"]))
print("D03_REGRESS", n, "files compared; max differences: vertices %.3e cm, normals %.3e, uv %.3e" % (worst["vertices"], worst["normals"], worst["uv"]), "problems:", bad or "none")
