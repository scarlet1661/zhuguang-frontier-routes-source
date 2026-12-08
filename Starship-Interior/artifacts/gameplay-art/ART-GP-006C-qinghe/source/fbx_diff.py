# ART-GP-006C (Claude, MAIN-177): whole-tree comparison of two binary FBX files on their RAW values (no importer). Every node of both
# trees is walked in file order (path = node names with the index among same-named siblings); properties are compared exactly - arrays
# element by element as stored (float64 / int32), strings and scalars by value. Every differing path is listed with its kind:
#   metadata   export time stamps / file id / scene info dates (CreationTime, CreationTimeStamp, FileId, SceneInfo) - differ between any two exports
#              (the int64 object ids are fresh on every export too: they are paired by node path and compared through that pairing,
#              connections included, so an id change alone is not a difference; the count of nodes equal only through the pairing is given)
#   normals    LayerElementNormal arrays (the MAIN-177 fix)
#   other      anything else - must be empty for a normals-only fix
# For the normals the per-vertex angle A -> B is summarised. Usage: python fbx_diff.py <out json> <label>=<fbx A>,<fbx B> [...]
import sys, os, json, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
META = ("CreationTime", "CreationTimeStamp", "FileId")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def walk(nodes, path, out):
    seen = {}
    for n in nodes:
        k = seen.get(n[0], 0); seen[n[0]] = k + 1; p = "%s/%s[%d]" % (path, n[0], k); out[p] = n[1]; walk(n[2], p, out)
def kind(p):
    if any("/%s[" % m in p for m in META) or "/SceneInfo[" in p: return "metadata"     # export time stamps, file id, scene info (dates)
    if "/LayerElementNormal[" in p: return "normals"
    return "other"
def uids(A, B):
    """Object / document / node-attribute ids are fresh int64 numbers on every export: pair them by node path (the same node in both trees)."""
    m = {}
    for p in A:
        if p in B and ("/Objects[0]/" in p or "/Documents[0]/Document[" in p) and p.count("/") in (2, 3) and A[p] and isinstance(A[p][0], int) and isinstance(B[p][0], int): m[A[p][0]] = B[p][0]
    return m
def cmp(a, b, idm=None):
    if len(a) != len(b): return {"propertyCount": [len(a), len(b)]}
    if idm: a = [idm.get(x, x) if isinstance(x, int) and abs(x) > 1000000 else x for x in a]   # compare ids through the pairing (connections included)
    for x, y in zip(a, b):
        if isinstance(x, list) or isinstance(y, list):
            if not (isinstance(x, list) and isinstance(y, list)) or len(x) != len(y): return {"arrayLength": [len(x) if isinstance(x, list) else None, len(y) if isinstance(y, list) else None]}
            X, Y = np.asarray(x), np.asarray(y)
            if not np.array_equal(X, Y): return {"arrayLength": len(x), "elementsDiffering": int((X != Y).sum()), "maxAbsDiff": float(np.abs(X.astype(float) - Y.astype(float)).max())}
        elif x != y: return {"values": [x.decode("utf-8", "replace") if isinstance(x, bytes) else x, y.decode("utf-8", "replace") if isinstance(y, bytes) else y]}
    return None
def normals(top):
    g = [x for x in cr.find(cr.find(top, "Objects")[0][2], "Geometry") if x[1][2] == b"Mesh"][0][2]; ln = cr.find(g, "LayerElementNormal")[0][2]
    N = np.asarray(cr.find(ln, "Normals")[0][1][0]).reshape(-1, 3); mp = cr.find(ln, "MappingInformationType")[0][1][0]; rf = cr.find(ln, "ReferenceInformationType")[0][1][0]
    if rf == b"IndexToDirect": N = N[np.asarray(cr.find(ln, "NormalsIndex")[0][1][0])]
    return N, mp.decode(), rf.decode()
rep = {"method": "raw binary FBX trees walked node by node; arrays compared element by element as stored", "metadataPaths": list(META), "pairs": {}}
ok = True
for s in sys.argv[2:]:
    label, ab = s.split("=", 1); fa, fb = ab.split(","); ta, tb = cr.parse_fbx(fa), cr.parse_fbx(fb); A, B = {}, {}; walk(ta, "", A); walk(tb, "", B)
    diffs = [{"path": p, "kind": "missing in B"} for p in A if p not in B] + [{"path": p, "kind": "missing in A"} for p in B if p not in A]
    idm = uids(A, B); nid = 0
    for p in A:
        if p in B:
            d = cmp(A[p], B[p], idm)
            if d: diffs.append({"path": p, "kind": kind(p), **d})
            elif cmp(A[p], B[p]): nid += 1                                                 # equal only through the id pairing
    other = [d for d in diffs if d["kind"] not in ("metadata", "normals")]; ok &= not other
    NA, ma, ra = normals(ta); NB, mb, rb = normals(tb); r = {"a": {"file": os.path.basename(fa), "sha256": sha(fa)}, "b": {"file": os.path.basename(fb), "sha256": sha(fb)},
                                                            "nodesCompared": len(A), "exportIdsPaired": len(idm), "nodesEqualThroughIdPairing": nid, "differences": diffs, "otherDifferences": len(other)}
    if NA.shape == NB.shape:
        an = np.degrees(np.arccos(np.clip((NA * NB).sum(1) / np.linalg.norm(NA, axis=1) / np.linalg.norm(NB, axis=1), -1, 1)))
        r["normalChange"] = {"mappingA": [ma, ra], "mappingB": [mb, rb], "vertices": int(len(an)), "unchanged": int((an == 0).sum()), "maxDeg": round(float(an.max()), 5), "meanDeg": round(float(an.mean()), 5),
                             "p99Deg": round(float(np.percentile(an, 99)), 5), "lengthB": [round(float(np.linalg.norm(NB, axis=1).min()), 9), round(float(np.linalg.norm(NB, axis=1).max()), 9)]}
    rep["pairs"][label] = r
    print("FBX_DIFF", label, "nodes", len(A), "diffs", [(d["path"].split("/")[-1], d["kind"]) for d in diffs][:12], r.get("normalChange", {}).get("maxDeg"))
rep["onlyNormalsAndMetadata"] = bool(ok)
json.dump(rep, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("FBX_DIFF_DONE onlyNormalsAndMetadata", ok)
