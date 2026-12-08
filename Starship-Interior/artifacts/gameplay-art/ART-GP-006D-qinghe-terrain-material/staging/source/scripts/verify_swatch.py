# ART-GP-006D (Claude): raw read-back of the material test swatch FBX (no importer): vertex count and positions against the OBJ
# (exact quarter turn x, y, z -> y, -x, z), UV0 = (local XY + (32, 12)) / 10, vertex colour layer "Col" equal to the bands of
# sample-build.json, UnitScaleFactor 100, Lcl Rotation 0 0 180, one material slot. Usage: python verify_swatch.py <staging>
import sys, os, json
import numpy as np
ST = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
top = cr.parse_fbx(os.path.join(ST, "fbx", "SM_QH_MaterialSwatch.fbx")); objs = cr.find(top, "Objects")[0][2]; g = [x for x in cr.find(objs, "Geometry") if x[1][2] == b"Mesh"][0][2]
gs = cr.props70(cr.find(top, "GlobalSettings")[0]); mdl = [m for m in cr.find(objs, "Model") if m[1][2] == b"Mesh"][0]; rot = cr.props70(mdl).get("Lcl Rotation", [0, 0, 0])
V = np.asarray(cr.find(g, "Vertices")[0][1][0]).reshape(-1, 3); I = np.asarray(cr.find(g, "PolygonVertexIndex")[0][1][0]); vi = np.where(I < 0, -I - 1, I)
O = np.array([[float(t) for t in l.split()[1:4]] for l in open(os.path.join(ST, "obj", "SM_QH_MaterialSwatch.obj"), encoding="utf-8") if l.startswith("v ")])
def layer(L, key, idx):
    n = cr.find(g, L)[0][2]; D = np.asarray(cr.find(n, key)[0][1][0]); w = {"UV": 2, "Colors": 4}[key]; D = D.reshape(-1, w)
    if cr.find(n, "ReferenceInformationType")[0][1][0] == b"IndexToDirect": D = D[np.asarray(cr.find(n, idx)[0][1][0])]
    return D, cr.find(n, "MappingInformationType")[0][1][0].decode(), cr.find(n, "Name")[0][1][0].decode()
UV, um, un = layer("LayerElementUV", "UV", "UVIndex"); CO, cm, cn = layer("LayerElementColor", "Colors", "ColorIndex")
site = np.stack([-V[:, 1], V[:, 0], V[:, 2]], 1); uv_exp = (site[vi][:, :2] + (32, 12)) / 10.0
rep = {"vertices": int(len(V)), "objVertices": int(len(O)), "positionsMaxAbsVsObjM": float(np.abs(site - O).max()), "polygons": int((I < 0).sum()),
       "uvLayer": un, "uvMapping": um, "uvMaxAbsDiff": float(np.abs(UV - uv_exp).max()), "colourLayer": cn, "colourMapping": cm, "colourRange": [[round(float(v), 3) for v in CO.min(0)], [round(float(v), 3) for v in CO.max(0)]],
       "unitScaleFactor": gs.get("UnitScaleFactor", [None])[0], "lclRotation": [round(float(r), 4) for r in rot], "materials": len(cr.find(objs, "Material"))}
rep["passed"] = rep["vertices"] == rep["objVertices"] and rep["positionsMaxAbsVsObjM"] < 1e-5 and rep["uvMaxAbsDiff"] < 1e-5 and cn == "Col" and rep["unitScaleFactor"] == 100.0 and rep["lclRotation"] == [0, 0, 180] and rep["materials"] == 1
json.dump(rep, open(os.path.join(ST, "data", "swatch-verify.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("SWATCH_VERIFY", json.dumps(rep))
