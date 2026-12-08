# ART-GP-006C (Claude, MAIN-176): exact element ownership and triangle -> collision proposal map for the DELIVERED near pack, without
# touching it. The generator (build_qinghe.py, now also writing data/element-map.json) is re-run in a scratch folder with the same
# PACK "near"; this script first proves the scratch run reproduces the delivered pack (every review OBJ, both proposal files byte-
# identical; every FBX geometry array - vertices, polygon indices, normals, UVs, colours, material indices - equal on the raw binary FBX),
# so the scratch element map describes the delivered triangles exactly. Then, per facility LOD and per OBJ triangle (fan order):
#   element id and role from the generator; for solid triangles the proposals OF THE SAME ELEMENT that contain all three corners
#   (box: inside the OBB; convex: inside every hull face plane, 2e-6 m); decoration triangles listed one by one (triangle / face index,
#   stable geometry key = the three corners at 0.1 mm in file order, element, reason) with their distance outside the proposals.
# No bounds-based exclusion is used. Usage: python near_evidence.py <delivered staging-near> <scratch staging> <out data dir>
import sys, os, json, hashlib
import numpy as np
D, S, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr, proxy_tools as pt
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
BD = json.load(open(os.path.join(D, "data", "build.json"), encoding="utf-8")); BS = json.load(open(os.path.join(S, "data", "build.json"), encoding="utf-8"))
def geo(p):
    top = cr.parse_fbx(p); objs = cr.find(top, "Objects")[0][2]; g = [x for x in cr.find(objs, "Geometry") if x[1][2] == b"Mesh"][0][2]; out = {}
    for name in ("Vertices", "PolygonVertexIndex"): out[name] = np.asarray(cr.find(g, name)[0][1][0])
    for L, k in (("LayerElementNormal", "Normals"), ("LayerElementUV", "UV"), ("LayerElementUV", "UVIndex"), ("LayerElementColor", "Colors"), ("LayerElementColor", "ColorIndex"), ("LayerElementMaterial", "Materials")):
        n = cr.find(g, L)
        if n:
            c = cr.find(n[0][2], k)
            if c: out[L + "." + k] = np.asarray(c[0][1][0])
    return out
rep = {"delivered": {"path": "staging-near", "sha256sumsSha256": sha(os.path.join(D, "SHA256SUMS.txt")), "manifestSha256": sha(os.path.join(D, "manifest.json"))}, "reproduction": {}, "lods": {}}
same = True
for f in ("data/collision_proposals.json", "data/collision_proposals.obj"):
    e = sha(os.path.join(D, f)) == sha(os.path.join(S, f)); rep["reproduction"][f] = {"byteIdentical": e}; same &= e
for pc in BD["pieces"]:
    for l in pc["lods"]:
        o = l["reviewObjFile"]; e = sha(os.path.join(D, o)) == sha(os.path.join(S, o)); a, b = geo(os.path.join(D, l["fbxFile"])), geo(os.path.join(S, l["fbxFile"]))
        g = {k: bool(k in b and a[k].shape == b[k].shape and np.array_equal(a[k], b[k])) for k in a}; g["sameLayers"] = sorted(a) == sorted(b)
        rep["reproduction"][o] = {"objByteIdentical": e, "fbxArraysEqual": g}; same &= e and all(g.values())
rep["reproduction"]["allIdentical"] = bool(same)
rep["reproduction"]["note"] = "FBX files carry a creation time, so their bytes differ between runs; their geometry arrays are compared instead"
assert same, "scratch run does not reproduce the delivered near pack"
EM = json.load(open(os.path.join(S, "data", "element-map.json"), encoding="utf-8"))["lods"]
PX = json.load(open(os.path.join(D, "data", "collision_proposals.json"))); H = pt.Hulls([r for r in PX if r["shape"] == "convex"])
def obj(p):
    V, F = [], []
    for ln in open(p, encoding="utf-8"):
        if ln.startswith("v "): V.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith("f "): F.append([int(x) - 1 for x in ln.split()[1:4]])
    return np.asarray(V)[np.asarray(F)]
def inside(r, P): return (pt.outside_box(r, P) if r["shape"] == "box" else H.outside(r["id"], P)) <= 2e-6
def outside(r, P): return pt.outside_box(r, P) if r["shape"] == "box" else H.outside(r["id"], P)
tot = {"solidTriangles": 0, "solidCoveredByOwnElement": 0, "solidCoveredOnlyByOtherElement": 0, "solidUncovered": 0, "decorationTriangles": 0}
for pc in BD["pieces"]:
    if "_Terrain_" in pc["id"]: continue
    short = pc["id"].replace("SM_AGP006_Qinghe_", ""); rows = [r for r in PX if r["partIds"][0] == pc["id"]]
    for l in pc["lods"]:
        on = os.path.splitext(os.path.basename(l["reviewObjFile"]))[0]; em = EM[on]; T = obj(os.path.join(D, l["reviewObjFile"])); assert len(T) == em["triangles"], on
        tel = np.empty(len(T), object); trole = np.empty(len(T), object)
        for e in em["elements"]:
            for t0, t1 in e["triangleRanges"]: tel[t0:t1] = e["id"]; trole[t0:t1] = e["role"]
        pvi = geo(os.path.join(D, l["fbxFile"]))["PolygonVertexIndex"]; sizes = np.diff(np.concatenate([[-1], np.nonzero(pvi < 0)[0]]))   # polygon sizes in FBX order
        assert len(sizes) == em["faces"], (on, len(sizes), em["faces"])
        tri_face = np.repeat(np.arange(len(sizes)), sizes - 2); assert len(tri_face) == len(T), on                                     # fan: n - 2 triangles per polygon
        own = {e["id"]: [r for r in rows if r["elementId"] == e["id"]] for e in em["elements"]}
        proxyOf = [None] * len(T); otherOf = [None] * len(T); deco = []
        P3 = T.reshape(-1, 3)
        ins = {r["id"]: inside(r, P3).reshape(-1, 3).all(1) for r in rows}
        for i in range(len(T)):
            if trole[i] == "solid":
                tot["solidTriangles"] += 1; hit = [r["id"] for r in own[tel[i]] if ins[r["id"]][i]]
                if hit: proxyOf[i] = hit[0]; tot["solidCoveredByOwnElement"] += 1
                else:
                    oth = [r["id"] for r in rows if ins[r["id"]][i]]
                    if oth: otherOf[i] = oth[0]; tot["solidCoveredOnlyByOtherElement"] += 1
                    else: tot["solidUncovered"] += 1
            else:
                tot["decorationTriangles"] += 1; e = next(x for x in em["elements"] if x["id"] == tel[i])
                d = min(float(outside(r, T[i]).max()) for r in rows) if rows else None
                deco.append({"triangle": i, "face": int(tri_face[i]), "element": tel[i], "parent": e["parent"], "reason": e["reason"],
                             "key": ";".join("%.4f,%.4f,%.4f" % tuple(p) for p in T[i]), "maxOutsideNearestProposalM": round(d, 4) if d is not None else None})
        ids = sorted({r["id"] for r in rows}); ix = {k: n for n, k in enumerate(ids)}
        rep["lods"][on] = {"triangles": len(T), "elements": [{"id": e["id"], "role": e["role"], "triangleRanges": e["triangleRanges"], "faceRanges": e["faceRanges"],
                                                               "proposals": [r["id"] for r in own[e["id"]]]} for e in em["elements"]],
                           "proposalIds": ids, "triangleProposal": [ix[p] if p is not None else (-1 if trole[i] == "solid" else -2) for i, p in enumerate(proxyOf)],
                           "triangleProposalNote": "index into proposalIds of a proposal of the SAME element holding all three corners; -1 = solid without one (see otherElement / uncovered), -2 = decoration",
                           "solidCoveredOnlyByOtherElement": [{"triangle": i, "element": tel[i], "proposal": otherOf[i]} for i in range(len(T)) if otherOf[i]],
                           "decoration": deco}
rep["totals"] = tot; rep["passed"] = tot["solidUncovered"] == 0 and tot["solidCoveredOnlyByOtherElement"] == 0
json.dump(rep, open(os.path.join(OUT, "element-triangle-proposal-map.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("NEAR_EVIDENCE", rep["passed"], tot, {k: len(v["decoration"]) for k, v in rep["lods"].items() if v["decoration"]})
