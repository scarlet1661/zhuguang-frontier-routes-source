# ART-GP-006D r3 (Claude): raw read-back of the vertex-colour probe FBX (no importer) - every polygon's corner colours must equal the
# float32 of its column value k / 10 in its channel(s); also unit scale, quarter turn and layer name. Usage: python verify_vc_probe.py <staging>
import sys, os, json
import numpy as np
ST = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
E = json.load(open(os.path.join(ST, "data", "vc-probe-expected.json"), encoding="utf-8"))
top = cr.parse_fbx(os.path.join(ST, "fbx", "SM_QH_VertexColourProbe.fbx")); objs = cr.find(top, "Objects")[0][2]; g = [x for x in cr.find(objs, "Geometry") if x[1][2] == b"Mesh"][0][2]
gs = cr.props70(cr.find(top, "GlobalSettings")[0]); mdl = [m for m in cr.find(objs, "Model") if m[1][2] == b"Mesh"][0]; rot = cr.props70(mdl).get("Lcl Rotation", [0, 0, 0])
I = np.asarray(cr.find(g, "PolygonVertexIndex")[0][1][0]); n = cr.find(g, "LayerElementColor")[0][2]; name = cr.find(n, "Name")[0][1][0].decode()
D = np.asarray(cr.find(n, "Colors")[0][1][0]).reshape(-1, 4)
if cr.find(n, "ReferenceInformationType")[0][1][0] == b"IndexToDirect": D = D[np.asarray(cr.find(n, "ColorIndex")[0][1][0])]
ends = np.nonzero(I < 0)[0]; starts = np.concatenate([[0], ends[:-1] + 1]); worst = 0.0
for q in E["quads"]:
    s, e = starts[q["polygon"]], ends[q["polygon"]] + 1; c = D[s:e, :3]; want = np.float32(np.asarray(q["linear"], np.float64)).astype(np.float64)
    worst = max(worst, float(np.abs(c - want).max()))
rep = {"colourLayer": name, "mapping": cr.find(n, "MappingInformationType")[0][1][0].decode(), "polygons": int(len(ends)), "maxAbsDiffFromFloat32Value": worst,
       "unitScaleFactor": gs.get("UnitScaleFactor", [None])[0], "lclRotation": [round(float(r), 4) for r in rot]}
rep["passed"] = name == "Col" and rep["polygons"] == 44 and worst == 0.0 and rep["unitScaleFactor"] == 100.0 and rep["lclRotation"] == [0, 0, 180]
json.dump(rep, open(os.path.join(ST, "data", "vc-probe-verify.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("VC_PROBE_VERIFY", json.dumps(rep))
