# ART-GP-006 hull fix (Claude, MAIN-171): prove the regeneration changed only the collision proposals. Every render-mesh / review
# OBJ the generators wrote again must be byte-identical to the delivered baseline; every re-exported FBX must carry the same
# vertex array and polygon index stream as the delivered FBX (raw float64 parse; FBX headers carry a creation time, so bytes
# differ - the delivered FBX files are kept, not replaced). Usage: python identity_check.py <hullfix root> <artifacts dir> <out json>
import sys, os, json, glob, hashlib
import numpy as np
H, ART, OUTJ = sys.argv[1:4]
sys.path.insert(0, os.path.join(H, "source")); import coplanar_raw_ref as cr
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
rep = {"objByteIdentical": {}, "fbxGeometryIdentical": {}}
R4 = os.path.join(ART, "stellar-concepts-main165-r4", "data")
for f in ("haven_city_mesh.obj", "relay_mesh.obj", "meadow_mesh.obj"): rep["objByteIdentical"]["r4/" + f] = sha(os.path.join(H, "work", "r4", "stations", f)) == sha(os.path.join(R4, f))
for f in ("mine_structures.obj", "mine_surface.obj"): rep["objByteIdentical"]["r4/" + f] = sha(os.path.join(H, "work", "r4", "ports", f)) == sha(os.path.join(R4, f))
for tag, base in (("006A", "ART-GP-006A-haven"), ("006B", "ART-GP-006B-haven-ring")):
    B = os.path.join(ART, "gameplay-art", base, "staging"); S = os.path.join(H, "work", tag + "-stage")
    for f in sorted(glob.glob(os.path.join(B, "obj", "*.obj"))): rep["objByteIdentical"][tag + "/obj/" + os.path.basename(f)] = sha(f) == sha(os.path.join(S, "obj", os.path.basename(f)))
    for f in sorted(glob.glob(os.path.join(B, "fbx", "*.fbx"))):
        def arrays(p):
            objs = cr.find(cr.parse_fbx(p), "Objects")[0][2]; g = [x for x in cr.find(objs, "Geometry") if x[1][2] == b"Mesh"][0]
            return np.asarray(cr.find(g[2], "Vertices")[0][1][0], float), np.asarray(cr.find(g[2], "PolygonVertexIndex")[0][1][0])
        (va, ia), (vb, ib) = arrays(f), arrays(os.path.join(S, "fbx", os.path.basename(f)))
        rep["fbxGeometryIdentical"][tag + "/fbx/" + os.path.basename(f)] = bool(va.shape == vb.shape and np.array_equal(va, vb) and np.array_equal(ia, ib))
rep["allObjIdentical"] = all(rep["objByteIdentical"].values()); rep["allFbxGeometryIdentical"] = all(rep["fbxGeometryIdentical"].values())
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), indent=1)
print("IDENTITY obj", rep["allObjIdentical"], sum(rep["objByteIdentical"].values()), "/", len(rep["objByteIdentical"]), "fbx", rep["allFbxGeometryIdentical"], sum(rep["fbxGeometryIdentical"].values()), "/", len(rep["fbxGeometryIdentical"]))
