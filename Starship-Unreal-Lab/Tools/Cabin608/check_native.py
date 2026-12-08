"""Compare reopened UE render triangles to the delivered FBX and identify tangent errors on new faces."""
import itertools
import json
import sys
from pathlib import Path

import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools/Surface577"))
from diagnose import read, write, module, sha

out = lab / "Automation/Evidence/Cabin608"
rel = lab.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-04-cockpit-structure-v1"
package = rel / "candidate-liner-p0"
raw = module("fbx608", rel / "source-p0/fbx_raw.py")
reopened = read(out/"native/reopen.json")
result = []

def positions(mesh):
    return np.asarray(mesh["vertices"])[mesh["polygons"]] * [100., -100., 100.]

for part in read(package/"data/replacement-map.json")["parts"]:
    name = part["id"]
    original = positions(raw.model_mesh(lab.parent/part["source"]["fbx"], name))
    old_centres = original.mean(axis=1)
    for item, row in zip(part["candidate"]["lods"], reopened[name]["lods"], strict=True):
        mesh = raw.model_mesh(package/item["fbx"], name)
        pos = positions(mesh)
        normals = np.asarray(next(iter(mesh["normals"].values()))).reshape(-1,3,3) * [1,-1,1]
        uv = np.asarray(mesh["uvs"]["UVMap"]).reshape(-1,3,2)
        uv[:,:,1] = 1-uv[:,:,1]
        centres = pos.mean(axis=1)
        points = np.array(row["positions"])
        faces = np.array(row["indices"]).reshape(-1,3)
        assert len(faces) == len(pos) == item["triangles"]
        read_uv = np.asarray(row["uv0"])
        n = np.asarray(row["normals"])
        tangents = np.asarray(row["tangentX"])
        worst_p, worst_uv, worst_n, min_t = 0., 0., 1., 1.
        matches = set()
        new_faces, bad_tangent_faces = 0, []
        for triangle in faces:
            actual = points[triangle]
            centre = actual.mean(axis=0)
            candidates = np.flatnonzero(np.max(abs(centres-centre),axis=1)<.001)
            choices = [(float(abs(actual-pos[i,list(k)]).max()),int(i),list(k))
                       for i in candidates if i not in matches for k in itertools.permutations(range(3))]
            assert choices,(name,item["lod"],centre)
            error,i,k = min(choices)
            assert error < .001,(name,item["lod"],error)
            matches.add(i)
            worst_p = max(worst_p,error)
            worst_uv = max(worst_uv,float(abs(read_uv[triangle]-uv[i,k]).max()))
            normal = n[triangle]
            src = normals[i,k]
            cos = (src*normal).sum(axis=1)/(np.linalg.norm(src,axis=1)*np.linalg.norm(normal,axis=1))
            worst_n = min(worst_n,float(cos.min()))
            if np.any(np.max(abs(old_centres-centre),axis=1)<.001):
                continue
            new_faces += 1
            x = tangents[triangle]
            v1,v2 = actual[1:]-actual[0]
            u1,u2 = read_uv[triangle[1:]]-read_uv[triangle[0]]
            det = u1[0]*u2[1]-u1[1]*u2[0]
            assert abs(det)>1e-12,(name,i,"collapsed new UV")
            du = (v1*u2[1]-v2*u1[1])/det
            dot_u = float((x@(du/np.linalg.norm(du))).min())
            min_t = min(min_t,dot_u)
            if not np.isfinite(x).all() or np.max(abs(np.linalg.norm(x,axis=1)-1))>.02 or np.max(abs((x*normal).sum(1)))>.02 or dot_u<=0:
                bad_tangent_faces.append(i)
        assert worst_n>.999 and worst_uv<1e-5 and new_faces==item["addedTriangles"]
        result.append(dict(part=name,lod=item["lod"],triangles=len(matches),newFaces=new_faces,
                           maxPositionErrorCm=worst_p,maxUV0Error=worst_uv,minNormalDot=worst_n,
                           minNewTangentUDot=min_t,badNewTangentFaces=bad_tangent_faces))
passed = not any(r["badNewTangentFaces"] for r in result)
write(out/"native-verification.json",dict(passed=passed,lods=result,privateMeshCount=len(reopened),
      assetReceiptSHA=sha(out/"native/assets.json"),installed=False,gpuVerified=False))
for r in result:
    print(r["part"],r["lod"],r["triangles"],"bad tangent faces",len(r["badNewTangentFaces"]))
if not passed:
    raise SystemExit("See native-verification.json for affected mesh, LOD and FBX triangle.")
