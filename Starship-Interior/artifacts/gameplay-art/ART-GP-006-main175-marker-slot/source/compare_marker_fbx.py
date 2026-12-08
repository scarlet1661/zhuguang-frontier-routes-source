# ART-GP-006 MAIN-175 marker slot patch (Claude): before / after proof on the RAW binary FBX (coplanar_raw_ref parser, float64, no
# importer) - r4 SM_AGP006_Haven_Berth07Marker_LOD0.fbx against the slot patch:
#   geometry   Vertices, PolygonVertexIndex, Edges, normals (+ their mapping / index), UV (+ UVIndex), smoothing: array-equal, or, if the
#              exporter regrouped polygons, the same multiset of (corner positions, corner normals, corner UVs) triangles in winding order
#   materials  slot names and order, per-polygon material index -> triangles per slot, guide / board split by geometry, slot recipes
#   nodes      the mesh model and both SOCKET_* nulls: Lcl Translation / Rotation / Scaling and parent; global axis / unit settings
#   OBJ        the patch review OBJ against the r4 one: identical vertex lines and triangle count; usemtl runs = slot per triangle
# Usage: python compare_marker_fbx.py <r4 fbx> <patch fbx> <r4 obj> <patch obj> <out json>
import sys, os, json, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
OLD, NEW, OBJ0, OBJ1, OUTJ = sys.argv[1:6]
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def load(p):
    top = cr.parse_fbx(p); objs = cr.find(top, "Objects")[0][2]; conn = cr.find(top, "Connections")[0][2]
    geo = [g for g in cr.find(objs, "Geometry") if g[1][2] == b"Mesh"]; assert len(geo) == 1; g = geo[0][2]
    def arr(node, name):
        n = cr.find(node, name); return np.asarray(n[0][1][0]) if n else None
    def layer(lname, data, index=None):
        L = cr.find(g, lname)
        if not L: return None
        c = L[0][2]; out = {"data": arr(c, data), "mapping": cr.find(c, "MappingInformationType")[0][1][0].decode(), "ref": cr.find(c, "ReferenceInformationType")[0][1][0].decode()}
        if index: out["index"] = arr(c, index)
        return out
    G = {"Vertices": arr(g, "Vertices"), "PolygonVertexIndex": arr(g, "PolygonVertexIndex"), "Edges": arr(g, "Edges"),
         "Normal": layer("LayerElementNormal", "Normals", "NormalsIndex"), "UV": layer("LayerElementUV", "UV", "UVIndex"),
         "Smoothing": layer("LayerElementSmoothing", "Smoothing"), "Material": layer("LayerElementMaterial", "Materials")}
    models = {m[1][0]: m for m in cr.find(objs, "Model")}; mats = {m[1][0]: m for m in cr.find(objs, "Material")}
    parent = {c[1][1]: c[1][2] for c in conn if c[1][0] == b"OO"}
    mesh = next(k for k, m in models.items() if m[1][2] == b"Mesh")
    slot_ids = [c[1][1] for c in conn if c[1][0] == b"OO" and c[1][1] in mats and c[1][2] == mesh]          # connection order = slot order
    def nm(n): return n[1][1].split(b"\x00")[0].decode()
    nodes = {}
    for k, m in models.items():
        pr = cr.props70(m); nodes[nm(m)] = {"type": m[1][2].decode(), "parent": (nm(models[parent[k]]) if parent.get(k) in models else "root"),
                                            **{t: [float(x) for x in pr.get(t, [0, 0, 0] if t != "Lcl Scaling" else [1, 1, 1])] for t in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}}
    mrec = {nm(mats[i]): {k: [float(x) for x in v] if isinstance(v, (list, tuple)) else v for k, v in cr.props70(mats[i]).items() if k in ("DiffuseColor", "EmissiveColor", "EmissiveFactor", "SpecularFactor", "Shininess", "Opacity", "ReflectionFactor")} for i in slot_ids}
    gs = {k: v for k, v in cr.props70(cr.find(top, "GlobalSettings")[0]).items() if k in ("UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign", "CoordAxis", "CoordAxisSign", "UnitScaleFactor")}
    return G, [nm(mats[i]) for i in slot_ids], nodes, mrec, {k: [float(x) if not isinstance(x, (bytes, str)) else str(x) for x in v] for k, v in gs.items()}
G0, S0, N0, M0, GS0 = load(OLD); G1, S1, N1, M1, GS1 = load(NEW)
def polys(G):
    out, cur = [], []
    for x in G["PolygonVertexIndex"]:
        cur.append(int(x) if x >= 0 else int(-x - 1))
        if x < 0: out.append(cur); cur = []
    return out
def corner(G, kind, k, v):
    L = G[kind]; d = L["data"].reshape(-1, 2 if kind == "UV" else 3)
    i = k if L["mapping"] == "ByPolygonVertex" else v
    if L["ref"] == "IndexToDirect": i = int(L["index"][i])
    return tuple(np.round(d[i], 9))
def tris(G, mats=None):
    V = G["Vertices"].reshape(-1, 3); P = polys(G); out = []; k = 0
    for pi, p in enumerate(P):
        cs = [(tuple(np.round(V[v], 9)), corner(G, "Normal", k + j, v), corner(G, "UV", k + j, v)) for j, v in enumerate(p)]; k += len(p)
        m = int(G["Material"]["data"][pi]) if mats is not None and G["Material"]["mapping"] == "ByPolygon" else (int(G["Material"]["data"][0]) if mats is not None else None)
        for j in range(1, len(p) - 1):
            t = (cs[0], cs[j], cs[j + 1]); r = min(range(3), key=lambda s: t[s]); out.append((t[r:] + t[:r], m))      # same winding, canonical start
    return out
rep = {"inputs": {"r4": {"file": os.path.basename(OLD), "sha256": sha(OLD)}, "patch": {"file": os.path.basename(NEW), "sha256": sha(NEW)}}, "geometry": {}, "materials": {}, "nodes": {}}
for k in ("Vertices", "PolygonVertexIndex", "Edges"):
    a, b = G0[k], G1[k]; rep["geometry"][k] = {"count": int(a.size) if a is not None else 0, "arrayEqual": bool(a is not None and b is not None and a.shape == b.shape and np.array_equal(a, b)) or (a is None and b is None)}
for k in ("Normal", "UV", "Smoothing"):
    a, b = G0[k], G1[k]; eq = a is not None and b is not None and a["mapping"] == b["mapping"] and a["ref"] == b["ref"] and np.array_equal(a["data"], b["data"]) and (("index" not in a) or np.array_equal(a["index"], b["index"]))
    rep["geometry"][k] = {"mapping": a["mapping"] if a else None, "arrayEqual": bool(eq)}
t0 = sorted(t for t, _ in tris(G0)); T1 = tris(G1, True); t1 = sorted(t for t, _ in T1)
rep["geometry"]["triangles"] = {"r4": len(t0), "patch": len(t1), "sameMultisetPositionsNormalsUVsWinding": t0 == t1}
rep["geometry"]["polygonOrderUnchanged"] = rep["geometry"]["PolygonVertexIndex"]["arrayEqual"] and rep["geometry"]["Vertices"]["arrayEqual"]
per = {}; yb = {}
for (t, m) in T1:
    per[m] = per.get(m, 0) + 1; cy = sum(c[0][1] for c in t) / 3.0                                    # raw FBX y = -(site x); site y is raw x
    yb.setdefault(m, []).append(abs(sum(c[0][0] for c in t) / 3.0))
rep["materials"] = {"r4Slots": S0, "patchSlots": S1, "trianglesPerSlot": {S1[m]: per[m] for m in sorted(per)}, "materialMapping": G1["Material"]["mapping"],
                    "slotSiteAbsYRangeM": {S1[m]: [round(min(v), 3), round(max(v), 3)] for m, v in yb.items()},
                    "recipes": M1, "recipesIdentical": len(set(json.dumps(v, sort_keys=True) for v in M1.values())) == 1, "r4Recipe": M0}
for n in sorted(set(N0) | set(N1)):
    a, b = N0.get(n), N1.get(n); rep["nodes"][n] = {"r4": a, "patch": b, "identical": a == b}
rep["globalSettingsIdentical"] = GS0 == GS1; rep["globalSettings"] = GS1
def objl(p): L = open(p, encoding="utf-8").read().splitlines(); return [l for l in L if l.startswith("v ")], [l for l in L if l.startswith("f ")], [l for l in L if l.startswith("usemtl")]
v0, f0, _ = objl(OBJ0); v1, f1, u1 = objl(OBJ1)
rep["obj"] = {"vertexLinesIdentical": v0 == v1, "faceLinesIdentical": f0 == f1, "triangles": len(f1), "usemtlRuns": u1}
G = rep["geometry"]
rep["passed"] = (all(G[k]["arrayEqual"] for k in ("Vertices", "PolygonVertexIndex", "Normal", "UV", "Smoothing")) or G["triangles"]["sameMultisetPositionsNormalsUVsWinding"]) \
    and G["triangles"]["patch"] == 72 and len(G1["Vertices"]) // 3 == 48 and rep["materials"]["patchSlots"] == ["MI_AGP006_Berth07Green", "MI_AGP006_Berth07Guide"] \
    and rep["materials"]["trianglesPerSlot"] == {"MI_AGP006_Berth07Green": 24, "MI_AGP006_Berth07Guide": 48} and rep["materials"]["recipesIdentical"] \
    and all(v["identical"] for v in rep["nodes"].values()) and rep["globalSettingsIdentical"] and rep["obj"]["vertexLinesIdentical"] and rep["obj"]["faceLinesIdentical"]
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("COMPARE passed", rep["passed"], {k: v.get("arrayEqual") for k, v in G.items() if isinstance(v, dict) and "arrayEqual" in v}, G["triangles"], rep["materials"]["trianglesPerSlot"], rep["materials"]["slotSiteAbsYRangeM"],
      {n: v["identical"] for n, v in rep["nodes"].items()}, rep["obj"]["vertexLinesIdentical"], rep["obj"]["usemtlRuns"])
