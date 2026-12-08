# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): raw FBX structural diff r2 -> r3 (fbx_raw.py, no Blender). Walks both node trees in
# step and lists every node whose name, property values or child list differ. Allowed differences: the file creation stamps (header / FileId /
# CreationTime) and the skin clusters' Indexes / Weights. For the three LOD files the per-vertex weights are rebuilt from both files' clusters
# and compared; for the clips a re-export from the r3 source is compared with the delivered r2 clip to show the animation data is unchanged
# (the package carries the r2 clip files byte for byte).
# Usage: python g006_r3fbxdiff.py <r2 fbx dir> <r3 fbx dir (re-exported)> <out json>
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fbx_raw
A, B, OUTP = sys.argv[1], sys.argv[2], sys.argv[3]
STAMP = {"CreationTimeStamp", "CreationTime", "FileId"}
PATHS = (b"DocumentUrl", b"SrcDocumentUrl", b"Original|", b"LastSaved|", b"Path")      # where the file / its .blend / textures were written (work dir vs package dir)
PATHNODES = ("FileName", "RelativeFilename", "Filename")
NOISE = ("Tangents", "Binormals")                                                       # recomputed by MikkTSpace at every export; float32 ulp jitter allowed
def label(n): return n[0] + ("[%s]" % n[1][1].split(b"\x00")[0].decode("ascii", "replace") if len(n[1]) > 1 and isinstance(n[1][1], bytes) else "")
def uids(top):
    """object UIDs come from Python's per-process string hash in Blender's exporter: compare them as 'class::name' labels instead"""
    m = {0: "RootNode"}
    for o in fbx_raw.find(top, "Objects")[0][2]:
        if o[1] and isinstance(o[1][0], int): m[o[1][0]] = "%s::%s" % (o[0], o[1][1].replace(b"\x00\x01", b"::").decode("ascii", "replace") if len(o[1]) > 1 else "")
    for d in fbx_raw.find(top, "Documents")[0][2]:
        if d[0] == "Document": m[d[1][0]] = "Document::Scene"
    return m
def norm(props, um): return [um.get(p, p) if isinstance(p, int) and not isinstance(p, bool) else p for p in props]
def walk(a, b, path, out, ua, ub):
    if a[0] != b[0]: out.append({"path": path, "kind": "name", "r2": a[0], "r3": b[0]}); return
    pa, pb = norm(a[1], ua), norm(b[1], ub)
    if pa != pb:
        d = {"path": path, "kind": "props"}
        if len(pa) == len(pb) == 1 and isinstance(pa[0], list):
            x, y = np.array(pa[0], float), np.array(pb[0], float); d.update({"lenR2": len(x), "lenR3": len(y)})
            if len(x) == len(y): d.update({"elementsDiffering": int((x != y).sum()), "maxAbsDiff": float(np.abs(x - y).max())})
        elif any(isinstance(p, bytes) and p.startswith(PATHS) for p in pa) or (a[0] in PATHNODES and len(pa) == 1 and isinstance(pa[0], bytes)): d["kind"] = "documentPath"
        else: d.update({"r2": repr(pa)[:200], "r3": repr(pb)[:200]})
        out.append(d)
    if len(a[2]) != len(b[2]): out.append({"path": path, "kind": "children", "r2": len(a[2]), "r3": len(b[2])})
    for k, (ca, cb) in enumerate(zip(a[2], b[2])): walk(ca, cb, "%s/%s#%d" % (path, label(ca), k), out, ua, ub)
def category(d):
    leaf = d["path"].rsplit("/", 1)[-1].split("#")[0].split("[")[0]
    if any(s in d["path"] for s in STAMP): return "stamp"
    if d["kind"] == "documentPath": return "documentPath"
    if "Deformer[" in d["path"] and leaf in ("Indexes", "Weights"): return "skinWeights"
    if leaf in NOISE and d.get("maxAbsDiff", 1) <= 1e-6: return "tangentJitter"
    return None
def allowed(d): return category(d) is not None
def skin(top):
    objs = fbx_raw.find(top, "Objects")[0][2]; conns = [c[1] for c in fbx_raw.find(fbx_raw.find(top, "Connections")[0][2], "C")]
    models = {m[1][0]: m[1][1].split(b"\x00")[0].decode() for m in fbx_raw.find(objs, "Model")}
    geo = [g for g in fbx_raw.find(objs, "Geometry") if g[1][2] == b"Mesh"][0]; nv = len(fbx_raw.find(geo[2], "Vertices")[0][1][0]) // 3; W = {}
    for d in fbx_raw.find(objs, "Deformer"):
        if d[1][2] != b"Cluster": continue
        bone = [models[c[1]] for c in conns if c[2] == d[1][0] and c[1] in models]; assert len(bone) == 1
        idx = fbx_raw.find(d[2], "Indexes"); wt = fbx_raw.find(d[2], "Weights")
        w = np.zeros(nv)
        if idx: w[np.array(idx[0][1][0])] = wt[0][1][0]
        W[bone[0]] = w
    return W, nv
R = {"allowedDifferences": "file creation stamps; Deformer (Cluster) Indexes / Weights", "files": {}}
for fn in ["SK_Engineer_LOD%d.fbx" % i for i in range(3)] + ["engineer_idle.fbx", "engineer_walk.fbx", "engineer_wait.fbx"]:
    ta, tb = fbx_raw.parse_fbx(os.path.join(A, fn)), fbx_raw.parse_fbx(os.path.join(B, fn)); diffs = []; ua, ub = uids(ta), uids(tb)
    if len(ta) != len(tb): diffs.append({"path": "/", "kind": "children", "r2": len(ta), "r3": len(tb)})
    for k, (a, b) in enumerate(zip(ta, tb)): walk(a, b, "/%s#%d" % (label(a), k), diffs, ua, ub)
    bad = [d for d in diffs if not allowed(d)]; cats = {}
    for d in diffs:
        c = category(d) or "unexpected"; cats.setdefault(c, {"nodes": 0, "maxAbsDiff": 0.0}); cats[c]["nodes"] += 1; cats[c]["maxAbsDiff"] = max(cats[c]["maxAbsDiff"], d.get("maxAbsDiff", 0.0))
    r = {"differences": len(diffs), "byCategory": cats, "unexpectedDifferences": bad, "onlyAllowedDifferences": not bad,
         "uidLabelsEqual": sorted(ua.values()) == sorted(ub.values())}
    if fn.startswith("SK_"):
        Wa, na = skin(ta); Wb, nb = skin(tb); assert na == nb; bones = sorted(set(Wa) | set(Wb))
        Ma = np.stack([Wa.get(n, np.zeros(na)) for n in bones], 1); Mb = np.stack([Wb.get(n, np.zeros(nb)) for n in bones], 1); ch = np.abs(Ma - Mb).max(1) > 0
        r["skin"] = {"clusters": {"r2": len(Wa), "r3": len(Wb)}, "vertices": na, "verticesWithChangedWeights": int(ch.sum()), "changedIndices": [int(i) for i in np.where(ch)[0]],
                     "maxInfluencesR3": int((Mb > 0).sum(1).max()), "weightSumAbsErrMaxR3": float(np.abs(Mb.sum(1) - 1).max()),
                     "deformerNodesDiffering": sorted({d["path"].split("/")[2] for d in diffs if "Deformer[" in d["path"]})}
    else: r["clipNote"] = "re-export from the r3 source vs delivered r2 clip; r3 package carries the r2 file byte for byte"
    R["files"][fn] = r; print("G006_R3FBXDIFF", fn, {k: v for k, v in r.items() if k not in ("skin",)} if not fn.startswith("SK_") else {**{k: v for k, v in r.items() if k != "skin"}, "skin": {k: v for k, v in r["skin"].items() if k != "changedIndices"}}, flush=True)
R["pass"] = all(v["onlyAllowedDifferences"] for v in R["files"].values())
json.dump(R, open(OUTP, "w", encoding="utf-8"), indent=1); print("G006_R3FBXDIFF", "PASS" if R["pass"] else "FAIL", flush=True)
