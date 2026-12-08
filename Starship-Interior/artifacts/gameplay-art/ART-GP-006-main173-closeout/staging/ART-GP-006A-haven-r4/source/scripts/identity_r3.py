# ART-GP-006 MAIN-172 fix (Claude): the socket rebuild must change nothing but the two socket rotations. Compares the rebuilt 006A
# outputs with ART-GP-006A-haven-r2 (hull-fix staging): review OBJ bytes, collision proposals bytes, every FBX vertex array and
# polygon index stream (raw float64). Usage: python identity_r3.py <rebuilt stage> <r2 package> <coplanar_raw_ref dir> <out json>
import sys, os, json, glob, hashlib
import numpy as np
S, R2, CRD, OUTJ = sys.argv[1:5]; sys.path.insert(0, CRD); import coplanar_raw_ref as cr
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def arrays(p):
    objs = cr.find(cr.parse_fbx(p), "Objects")[0][2]; g = [x for x in cr.find(objs, "Geometry") if x[1][2] == b"Mesh"][0]
    return np.asarray(cr.find(g[2], "Vertices")[0][1][0], float), np.asarray(cr.find(g[2], "PolygonVertexIndex")[0][1][0])
rep = {"objByteIdentical": {os.path.basename(f): sha(f) == sha(os.path.join(S, "obj", os.path.basename(f))) for f in sorted(glob.glob(os.path.join(R2, "obj", "*.obj")))},
       "proposalsByteIdentical": {f: sha(os.path.join(R2, "data", f)) == sha(os.path.join(S, "data", f)) for f in ("collision_proposals.json", "collision_proposals.obj")}, "fbxGeometryIdentical": {}}
for f in sorted(glob.glob(os.path.join(R2, "fbx", "*.fbx"))):
    (va, ia), (vb, ib) = arrays(f), arrays(os.path.join(S, "fbx", os.path.basename(f))); rep["fbxGeometryIdentical"][os.path.basename(f)] = bool(np.array_equal(va, vb) and np.array_equal(ia, ib))
rep["allIdentical"] = all(rep["objByteIdentical"].values()) and all(rep["proposalsByteIdentical"].values()) and all(rep["fbxGeometryIdentical"].values())
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), indent=1); print("IDENTITY_R3", rep["allIdentical"], rep["proposalsByteIdentical"], sum(rep["fbxGeometryIdentical"].values()), sum(rep["objByteIdentical"].values()))
