# ART-GP-007-P2 (Claude): CPU checks on the delivered files (raw binary FBX in float64 + JSON + PNG), no Blender, against the frozen P1
# package (read only).  UE assembly = FBX file value x (1, -1, 1) + P1 assembly.json translation.  Volume / winding signs are taken in the
# FBX file's right-handed frame.  Writes reports/{units-mesh,lod-check,assembly-check,texture-uv-check,roundtrip-raw,summary}.json.
# Usage: python p2_check.py <pkg dir> <P1 staging-p1 dir> <P2 contract json> <work out dir (lods.npz, uvs.npz, atlas-ring.npy)>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from g007_fbx import component, parse_fbx, find
PKG, P1, CONTRACT, WORK = sys.argv[1:5]; RP = os.path.join(PKG, "reports"); os.makedirs(RP, exist_ok=True)
def J(p): return json.load(open(p, encoding="utf-8"))
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def r(x, n=4): return round(float(x), n) + 0.0
def js(o): return bool(o) if isinstance(o, np.bool_) else (int(o) if isinstance(o, np.integer) else float(o))
K, LM, MB = J(CONTRACT), J(os.path.join(PKG, "lod-mapping.json")), J(os.path.join(PKG, "material-bindings.json"))
A1, MK1, CO1 = J(os.path.join(P1, "assembly.json")), J(os.path.join(P1, "markers.json")), J(os.path.join(P1, "collision-proposal.json"))
D = np.load(os.path.join(WORK, "lods.npz")); UVD = np.load(os.path.join(WORK, "uvs.npz")); RING = np.load(os.path.join(WORK, "textures", "atlas-ring.npy"))
IDS = list(A1["components"]); MOVING = {"weapon_barrels", "weapon_door_l", "weapon_door_r"}; MIR = np.array([1.0, -1.0, 1.0]); SLOTS = list(MB["slots"])
CRIT = {}
def crit(name, ok, detail): CRIT[name] = {"pass": bool(ok), "detail": detail}; print("CHECK", "PASS" if ok else "FAIL", name, flush=True)
cross, dot = np.cross, lambda a, b: (a * b).sum(-1)
def uv_of(path):                                                    # UVs by polygon vertex (IndexToDirect resolved)
    top, _ = parse_fbx(path); objs = find(top, "Objects")[0][2]; g = [x for x in find(objs, "Geometry") if x[1][2] == b"Mesh"][0]; L = find(g[2], "LayerElementUV")
    if not L: return None
    U = np.array(find(L[0][2], "UV")[0][1][0], float).reshape(-1, 2); I = find(L[0][2], "UVIndex"); return U[np.array(I[0][1][0])] if I else U
def shells(T, n):
    par = list(range(n))
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in T: par[fd(a)] = fd(b); par[fd(b)] = fd(c)
    lab = np.array([fd(i) for i in range(n)]); return lab
# ---------------------------------------------------------------- per FBX file: units, node, topology, materials, UVs
M, UM = {}, {"method": "raw binary FBX, float64; volumes in the file's right-handed frame", "files": {}}
for cid in IDS:
    for lod in range(3):
        e = LM["components"][cid]["LOD%d" % lod]; p = os.path.join(PKG, e["fbx"]); key = (cid, lod)
        if "reuseOf" in e: M[key] = M[(cid, int(e["reuseOf"][3]))]; continue
        m = component(p); M[key] = m; V, T = m["vertices"], m["triangles"]
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1); _, cnt = np.unique(E, axis=0, return_counts=True)
        Dd = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); ds = set(map(tuple, Dd)); unp = sum(1 for a, b in ds if (b, a) not in ds)
        lab = shells(T, len(V)); vols = []
        for u in np.unique(lab[T[:, 0]]): P = V[T[lab[T[:, 0]] == u]]; vols.append(float(dot(P[:, 0], cross(P[:, 1], P[:, 2])).sum() / 6.0))
        L32 = V.astype(np.float32).astype(np.float64)[T]; cr = cross(L32[:, 1] - L32[:, 2], L32[:, 0] - L32[:, 2]); cr2 = dot(cr, cr)
        uv = uv_of(p); lcl = m["lcl"]; g = m["global"]
        UM["files"][e["fbx"]] = {"component": cid, "lod": lod, "sha256Matches": sha(p) == e["sha256"], "triangles": int(len(T)), "vertices": int(len(V)), "shells": len(vols),
            "boundaryEdges": int((cnt == 1).sum()), "nonManifoldEdges": int((cnt > 2).sum()), "duplicateDirected": int(len(Dd) - len(ds)), "unpairedDirected": int(unp),
            "minShellVolumeCm3": r(min(vols), 2), "minTriangleAreaCm2": r(np.sqrt(cr2.min()) / 2, 6), "ueDegenerate": int((cr2 < 1e-8).sum()), "materials": m["materials"],
            "unitScaleFactor": g["UnitScaleFactor"][0], "lclT": [float(x) for x in lcl.get("Lcl Translation", [0, 0, 0])[:3]], "lclR": [float(x) for x in lcl.get("Lcl Rotation", [0, 0, 0])[:3]],
            "lclS": [float(x) for x in lcl.get("Lcl Scaling", [1, 1, 1])[:3]], "axes": [g[k][0] for k in ("UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign", "CoordAxis", "CoordAxisSign")],
            "uvLayers": m["uvLayers"], "uvRange": [r(uv.min(), 6), r(uv.max(), 6)] if uv is not None else None, "normalLayers": m["normalLayers"]}
F = UM["files"]
crit("fileHashesMatchMapping", all(f["sha256Matches"] for f in F.values()), len(F))
crit("unitScale1Cm", all(f["unitScaleFactor"] == 1.0 for f in F.values()), "UnitScaleFactor 1 in every FBX")
crit("nodeAxisConventionOnly", all(f["lclT"] == [0, 0, 0] and f["lclS"] == [1, 1, 1] and np.allclose(f["lclR"], [0, 0, 180], atol=1e-4) and f["axes"] == [2, 1, 1, 1, 0, -1] for f in F.values()),
     "Lcl T 0 / S 1 / R (0,0,180) + Coord -X Front +Y Up +Z, as P1 (absorbed by the native import; no extra rotation)")
crit("closedManifold", all(f["boundaryEdges"] == 0 and f["nonManifoldEdges"] == 0 for f in F.values()), {k: [f["boundaryEdges"], f["nonManifoldEdges"]] for k, f in F.items() if f["boundaryEdges"] or f["nonManifoldEdges"]})
crit("consistentWindingOutward", all(f["duplicateDirected"] == 0 and f["unpairedDirected"] == 0 and f["minShellVolumeCm3"] > 0 for f in F.values()), "every edge once each way; every shell positive volume")
crit("noDegenerateTriangles", all(f["ueDegenerate"] == 0 and f["minTriangleAreaCm2"] >= 1e-3 for f in F.values()), min(f["minTriangleAreaCm2"] for f in F.values()))
crit("slotsAndUVs", all(set(f["materials"]) <= set(SLOTS) and f["uvLayers"] == 1 and f["uvRange"][0] >= 0 and f["uvRange"][1] <= 1 and f["normalLayers"] >= 1 for f in F.values()),
     {"slots": SLOTS, "maxSlotsUsedInOneFile": max(len(f["materials"]) for f in F.values())})
tot = {"LOD%d" % l: sum(len(M[(c, l)]["triangles"]) for c in IDS) for l in range(3)}; lim = K["visualWork"]["budget"]["maxTotalTriangles"]
crit("triangleBudgets", all(tot["LOD%d" % l] <= lim[l] for l in range(3)), {"totals": tot, "limits": lim})
crit("lodMappingTotals", tot == LM["totals"], LM["totals"])
UM["totals"] = tot; json.dump(UM, open(os.path.join(RP, "units-mesh.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
# ---------------------------------------------------------------- frozen references and P1 relation
REF = {"assembly.json": sha(os.path.join(P1, "assembly.json")), "markers.json": sha(os.path.join(P1, "markers.json")), "collision-proposal.json": sha(os.path.join(P1, "collision-proposal.json")),
       "P1 SHA256SUMS.txt": sha(os.path.join(P1, "SHA256SUMS.txt"))}
crit("p1PackageUnchanged", REF["P1 SHA256SUMS.txt"] == K["baseline"]["sha256sums"], REF["P1 SHA256SUMS.txt"])
p1sums = {l[66:]: l[:64] for l in open(os.path.join(P1, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines()}
crit("referencedP1DataByteIdentical", all(p1sums[k] == REF[k] for k in ("assembly.json", "markers.json", "collision-proposal.json")), {k: REF[k] for k in ("assembly.json", "markers.json", "collision-proposal.json")})
P1M = {cid: component(os.path.join(P1, A1["components"][cid]["fbx"])) for cid in IDS}
mov = {}
for cid in MOVING:
    for l in range(3):
        a, b = M[(cid, l)], P1M[cid]; mov["%s_LOD%d" % (cid, l)] = {"sameVertexArray": a["vertices"].shape == b["vertices"].shape and bool(np.array_equal(a["vertices"], b["vertices"])),
                                                                     "sameTriangles": bool(np.array_equal(a["triangles"], b["triangles"]))}
crit("movingPartsGeometryIdenticalToP1", all(v["sameVertexArray"] for v in mov.values()), mov)
def ray(o, d, T):
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; p = cross(d, e2); det = dot(e1, p); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = o - T[:, 0]; u = dot(s, p) * inv; q = cross(s, e1); v = dot(q, d) * inv; t = dot(e2, q) * inv; return np.where(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9), t, np.inf)
def pt_seg(P, a, b):
    ab = b - a; t = np.clip(dot(P - a, ab) / np.maximum(dot(ab, ab), 1e-30), 0, 1); return np.linalg.norm(P - (a + t[..., None] * ab), axis=-1)
def pt_tri_all(P, T, chunk=64):                                       # per point min distance to triangles
    out = np.empty(len(P)); a, b, c = T[:, 0], T[:, 1], T[:, 2]; nn = cross(b - a, c - a); nn = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-30)[:, None]
    for s in range(0, len(P), chunk):
        Pm = P[s:s + chunk][:, None, :]; dpl = dot(Pm - a, nn); pr = Pm - dpl[..., None] * nn; side = lambda x, y: dot(cross(y - x, pr - x), nn)
        ins = (side(a, b) >= 0) & (side(b, c) >= 0) & (side(c, a) >= 0); d = np.where(ins, np.abs(dpl), np.inf)
        out[s:s + chunk] = np.minimum(d, np.minimum(pt_seg(Pm, a, b), np.minimum(pt_seg(Pm, b, c), pt_seg(Pm, c, a)))).min(1)
    return out
def world(cid, l): return M[(cid, l)]["vertices"] * MIR + np.array(A1["components"][cid]["localTransform"]["translationCm"])
def p1world(cid): return P1M[cid]["vertices"] * MIR + np.array(A1["components"][cid]["localTransform"]["translationCm"])
env = {}
DIRS = [np.array(v) / np.linalg.norm(v) for v in ((0.1233, 0.4571, 0.8805), (-0.6, 0.31, 0.74), (0.37, -0.82, -0.44))]
def p1_shells(cid):
    T = P1M[cid]["triangles"]; lab = shells(T, len(P1M[cid]["vertices"])); tl = lab[T[:, 0]]; W = p1world(cid); return [W[T[tl == u]] for u in np.unique(tl)]
def inside_any(p, shs):                                             # inside at least one closed shell (majority of three ray parities per shell)
    return any(sum(int(np.isfinite(ray(p, dd, S)).sum()) % 2 for dd in DIRS) >= 2 for S in shs)
for cid in IDS:
    if cid in MOVING: continue
    T1 = p1world(cid)[P1M[cid]["triangles"]]; b1 = (p1world(cid).min(0), p1world(cid).max(0)); rec = {}; S1 = p1_shells(cid)
    for l in (0, 1, 2):
        W = world(cid, l); dist = pt_tri_all(W, T1); outside = 0
        for i in np.nonzero(dist > 0.01)[0]:                        # off the P1 surface: must be inside one of the P1 part's shells
            outside += int(not inside_any(W[i], S1))
        rec["LOD%d" % l] = {"verticesOffP1Surface": int((dist > 0.01).sum()), "verticesOutsideP1Volume": outside, "maxInsetCm": r(dist.max(), 3),
                            "aabbInsideP1": bool((W.min(0) >= b1[0] - 1e-3).all() and (W.max(0) <= b1[1] + 1e-3).all())}
    lod2same = M[(cid, 2)]["vertices"].shape == P1M[cid]["vertices"].shape and bool(np.allclose(M[(cid, 2)]["vertices"], P1M[cid]["vertices"], atol=1e-9))
    rec["LOD2equalsP1Vertices"] = lod2same; env[cid] = rec
crit("fixedPartsInsideP1Envelope", all(v["LOD%d" % l]["verticesOutsideP1Volume"] == 0 and v["LOD%d" % l]["aabbInsideP1"] for v in env.values() for l in range(3)),
     {c: v["LOD0"]["maxInsetCm"] for c, v in env.items()})
crit("lod2IsP1Geometry", all(v["LOD2equalsP1Vertices"] for v in env.values()), {c: v["LOD2equalsP1Vertices"] for c, v in env.items()})
# ---------------------------------------------------------------- assembled LODs: bounds, coplanar, attachment, apertures, clearances, collision coverage
AC = {"lods": {}}
def sep_shells(cid, l):
    m = M[(cid, l)]; T = m["triangles"]; lab = shells(T, len(m["vertices"])); W = world(cid, l); tl = lab[T[:, 0]]
    return [{"id": "%s#%d" % (cid, k), "comp": cid, "tris": W[T[tl == u]], "mats": [m["triMaterial"][i] for i in np.nonzero(tl == u)[0]], "nv": len(np.unique(T[tl == u]))}
            for k, u in enumerate(np.unique(tl))]
def seg_hits(E, T, chunk=128):
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = 0
    for s in range(0, len(E), chunk):
        a = E[s:s + chunk, 0][:, None, :]; d = (E[s:s + chunk, 1] - E[s:s + chunk, 0])[:, None, :]; p = cross(d, e2[None]); det = dot(e1[None], p); ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0); sv = a - T[None, :, 0]; u = dot(sv, p) * inv; q = cross(sv, e1[None]); v = dot(d, q) * inv; tt = dot(e2[None], q) * inv
        n += int((ok & (u > 1e-9) & (v > 1e-9) & (u + v < 1 - 1e-9) & (tt > 1e-9) & (tt < 1 - 1e-9)).sum())
    return n
def edges_of(t): return np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
def clip(sp, cp):
    for i in range(len(cp)):
        a, q = cp[i], cp[(i + 1) % len(cp)]; inp, sp = sp, []
        if not inp: break
        side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, rr = inp[j], inp[(j + 1) % len(inp)]; s1, s2 = side(p), side(rr)
            if s2 >= 0:
                if s1 < 0: t = s1 / (s1 - s2); sp.append((p[0] + t * (rr[0] - p[0]), p[1] + t * (rr[1] - p[1])))
                sp.append(rr)
            elif s1 >= 0: t = s1 / (s1 - s2); sp.append((p[0] + t * (rr[0] - p[0]), p[1] + t * (rr[1] - p[1])))
    return sp
def parea(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
for l in range(3):
    SH = sum([sep_shells(c, l) for c in IDS], []); ALL = np.vstack([s["tris"].reshape(-1, 3) for s in SH]); mn, mx = ALL.min(0), ALL.max(0)
    adj = {s["id"]: set() for s in SH}; gaps = {}
    for i in range(len(SH)):
        for j in range(i + 1, len(SH)):
            a, b = SH[i]["tris"].reshape(-1, 3), SH[j]["tris"].reshape(-1, 3)
            if (a.min(0) > b.max(0) + 2).any() or (b.min(0) > a.max(0) + 2).any(): continue
            x = seg_hits(edges_of(SH[i]["tris"]), SH[j]["tris"]) + seg_hits(edges_of(SH[j]["tris"]), SH[i]["tris"])
            if x: adj[SH[i]["id"]].add(SH[j]["id"]); adj[SH[j]["id"]].add(SH[i]["id"])
            else: gaps[(SH[i]["id"], SH[j]["id"])] = min(pt_tri_all(a, SH[j]["tris"]).min(), pt_tri_all(b, SH[i]["tris"]).min())
    seen, st = set(), [SH[0]["id"]]
    while st:
        s = st.pop()
        if s in seen: continue
        seen.add(s); st += list(adj[s])
    hinged = {s: min([g for k, g in gaps.items() if s in k] or [np.inf]) for s in adj if s.split("#")[0] in ("weapon_door_l", "weapon_door_r")}
    for s, g in hinged.items():
        if g <= 1.0: seen.add(s)
    TT = np.vstack([s["tris"] for s in SH]); own = sum([[s["id"]] * len(s["tris"]) for s in SH], []); nrm = cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    off = dot(nrm, TT[:, 0]); hits, cand = [], 0
    for i in range(len(TT)):
        dd = nrm[i + 1:] @ nrm[i]; cj = np.nonzero((np.abs(dd) > 1 - 1e-9) & (np.abs(off[i + 1:] - np.sign(dd) * off[i]) < 1e-3))[0] + i + 1
        for j in cj:
            cand += 1; e1 = TT[i, 1] - TT[i, 0]; e1 /= np.linalg.norm(e1); e2 = cross(nrm[i], e1)
            pa = [((p - TT[i, 0]) @ e1, (p - TT[i, 0]) @ e2) for p in TT[i]]; pb = [((p - TT[i, 0]) @ e1, (p - TT[i, 0]) @ e2) for p in TT[j]]
            ccw = lambda t: t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
            ar = parea(clip(ccw(pa), ccw(pb)))
            if ar > 0.01: hits.append({"a": own[i], "b": own[j], "areaMm2": r(ar * 100, 3)})
    def first(o, d, skip=()):
        best = (np.inf, None, None)
        for s in SH:
            if s["comp"] in skip: continue
            t = ray(np.array(o, float), np.array(d, float), s["tris"]); k = int(np.argmin(t))
            if t[k] < best[0]: best = (float(t[k]), s["id"], s["mats"][k])
        return {"distanceCm": r(best[0], 3), "shell": best[1], "material": best[2]}
    mk = MK1["markers"]; ap = {}
    for k, comp, depth in (("thrust_main", "drive_main", 40), ("thrust_l", "drive_l", 30), ("thrust_r", "drive_r", 30)):
        p = np.array(mk[k]["positionCm"]); f = np.array(mk[k]["forward"]); h = first(p + 10 * f, -f); ap[k] = dict(h, ok=h["material"] == "M_GP007_Exhaust" and abs(h["distanceCm"] - 10 - depth) < .05)
    for k in ("muzzle_l", "muzzle_r"):
        p = np.array(mk[k]["positionCm"]); h1 = first(p + [20.0, 0, 0], [-1, 0, 0]); h2 = first(p + [20.0, 0, 0], [-1, 0, 0], skip=("weapon_barrels",))
        ap[k] = {"closed": h1, "barrelsRemoved": h2, "ok": h1["shell"].startswith("weapon_barrels") and abs(h1["distanceCm"] - 20) < .05 and h2["material"] == "M_GP007_Recess"}
    zf = A1["components"]["weapon_body"]["aabbCm"]["min"][2]
    for dcid in ("weapon_door_l", "weapon_door_r"):
        q = world(dcid, l); o = [q[:, 0].mean(), q[:, 1].mean(), zf - 10]; h1 = first(o, [0, 0, 1]); h2 = first(o, [0, 0, 1], skip=("weapon_door_l", "weapon_door_r", "weapon_barrels"))
        ap[dcid] = {"closed": h1, "doorsBarrelsRemoved": h2, "ok": h1["shell"].startswith(dcid) and abs(h1["distanceCm"] - 10.5) < .05 and h2["material"] == "M_GP007_Recess" and abs(h2["distanceCm"] - 35.591) < .05}
    NV = {s["id"]: (s["comp"], s["nv"]) for s in SH}                 # housing = weapon_body shell > 8 verts; barrels = 24-vertex shells
    hous = [k for k, v in NV.items() if v[0] == "weapon_body" and v[1] > 8][0]; brl = {k for k, v in NV.items() if v[0] == "weapon_barrels" and v[1] == 24}
    clr = {"doorDoor": r(min(g for k, g in gaps.items() if {k[0].split("#")[0], k[1].split("#")[0]} == {"weapon_door_l", "weapon_door_r"}), 4),
           "doorHousing": r(min(g for k, g in gaps.items() if hous in k and any(x.startswith("weapon_door") for x in k)), 4),
           "barrelPort": r(min(g for k, g in gaps.items() if hous in k and any(x in brl for x in k)), 4)}
    def in_box(P, b):
        R = np.column_stack([b["axes"][a] for a in "xyz"]); loc = (P - np.array(b["centreCm"])) @ R; return (np.abs(loc) <= np.array(b["halfExtentCm"]) + .01).all(1)
    unc = 0; ns = 0
    for s in SH:
        T = s["tris"]; pts = [T[:, 0], T[:, 1], T[:, 2], T.mean(1)] + [(T[:, i] * w1 + T[:, j] * (1 - w1)) for i, j in ((0, 1), (1, 2), (2, 0)) for w1 in (.25, .5, .75)]
        P = np.vstack(pts); cov = np.zeros(len(P), bool)
        for b in CO1["boxes"]:
            if s["comp"] in b["covers"]: cov |= in_box(P, b)
        unc += int((~cov).sum()); ns += len(P)
    AC["lods"]["LOD%d" % l] = {"boundsMinCm": [r(x) for x in mn], "boundsMaxCm": [r(x) for x in mx], "sizeCm": [r(x) for x in mx - mn], "centreCm": [r(x, 6) for x in (mn + mx) / 2],
        "shells": len(SH), "floating": sorted(set(adj) - seen), "hingedGapsCm": {k: r(v) for k, v in hinged.items()}, "coplanarPairs": cand, "coplanarHits": hits,
        "apertures": ap, "clearancesCm": clr, "collisionSamples": ns, "collisionUncovered": unc}
    print("LOD", l, AC["lods"]["LOD%d" % l]["sizeCm"], "floating", AC["lods"]["LOD%d" % l]["floating"], "coplanar", len(hits), "clear", clr, "uncovered", unc, flush=True)
L_ = AC["lods"]; p1b = (A1["components"]["hull"], )
crit("boundsSameAsP1", all(np.allclose(L_["LOD%d" % l]["sizeCm"], [1200.0, 663.9769, 257.2911], atol=.01) and max(abs(x) for x in L_["LOD%d" % l]["centreCm"]) <= .01 for l in range(3)),
     {k: v["sizeCm"] for k, v in L_.items()})
crit("noFloatingParts", all(not v["floating"] for v in L_.values()), {k: v["hingedGapsCm"] for k, v in L_.items()})
crit("noCoplanarOverlap", all(not v["coplanarHits"] for v in L_.values()), {k: [v["coplanarPairs"], len(v["coplanarHits"])] for k, v in L_.items()})
crit("aperturesInnerWalls", all(a["ok"] for v in L_.values() for a in v["apertures"].values()), {k: {a: x["ok"] for a, x in v["apertures"].items()} for k, v in L_.items()})
crit("mechanicalClearancesKept", all(v["clearancesCm"]["doorDoor"] >= .5 - 1e-3 and v["clearancesCm"]["doorHousing"] >= .5 - 1e-3 and v["clearancesCm"]["barrelPort"] >= .96 for v in L_.values()),
     {k: v["clearancesCm"] for k, v in L_.items()})
crit("p1CollisionBoxesStillCover", all(v["collisionUncovered"] == 0 for v in L_.values()), {k: [v["collisionSamples"], v["collisionUncovered"]] for k, v in L_.items()})
json.dump(AC, open(os.path.join(RP, "assembly-check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
# ---------------------------------------------------------------- LOD world-surface deviation (two-sided, surface samples, per component)
def samples(T, step=8.0):
    out = []
    for t in T:
        L = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])); n = int(min(30, max(1, math.ceil(L / step))))
        ij = np.array([(i, j) for i in range(n + 1) for j in range(n + 1 - i)], float) / n; out.append(t[0] + ij[:, :1] * (t[1] - t[0]) + ij[:, 1:] * (t[2] - t[0]))
    return np.vstack(out)
LC = {"method": "points every ~8 cm on each LOD surface -> distance to the other LOD's triangles of the same component (both directions); cm", "components": {}}
for cid in IDS:
    T0 = world(cid, 0)[M[(cid, 0)]["triangles"]]; rec = {}
    for l in (1, 2):
        if M[(cid, l)] is M[(cid, 0)]: rec["LOD%d" % l] = {"reuseOfLOD0": True, "maxCm": 0.0}; continue
        Tl = world(cid, l)[M[(cid, l)]["triangles"]]; d1 = pt_tri_all(samples(Tl), T0); d2 = pt_tri_all(samples(T0), Tl)
        rec["LOD%d" % l] = {"maxCm": r(max(d1.max(), d2.max()), 3), "meanCm": r((d1.mean() + d2.mean()) / 2, 4), "p99Cm": r(np.percentile(np.concatenate([d1, d2]), 99), 3)}
    LC["components"][cid] = rec
LC["maxCm"] = {"LOD1": max(v["LOD1"]["maxCm"] for v in LC["components"].values()), "LOD2": max(v["LOD2"]["maxCm"] for v in LC["components"].values())}
SIL = J(os.path.join(RP, "lod-silhouette.json")) if os.path.exists(os.path.join(RP, "lod-silhouette.json")) else None
LC["silhouette"] = SIL; LC["reuse"] = LM["reuse"]
json.dump(LC, open(os.path.join(RP, "lod-check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
crit("lodSurfaceDeviationMeasured", LC["maxCm"]["LOD1"] < 5 and LC["maxCm"]["LOD2"] < 5, LC["maxCm"])
# ---------------------------------------------------------------- textures and UV coverage
TX = {}
for k, f in MB["textureSets"]["T_GP007"].items():
    im = Image.open(os.path.join(PKG, f["path"])); TX[k] = {"size": list(im.size), "mode": im.mode, "sha256Matches": sha(os.path.join(PKG, f["path"])) == f["sha256"]}
nm = np.asarray(Image.open(os.path.join(PKG, MB["textureSets"]["T_GP007"]["Normal"]["path"]))).astype(float) / 255 * 2 - 1; ln = np.linalg.norm(nm, axis=2)
TX["Normal"]["lengthRange"] = [r(ln.min(), 3), r(ln.max(), 3)]; TX["Normal"]["minZ"] = r(nm[..., 2].min(), 3)
ring = {}; ALLP1 = [(c, S) for c in IDS for S in p1_shells(c)]
def buried(cid, P):                                                  # centre of a LOD triangle inside a P1 shell of another component or another shell of its own
    own = [S for c, S in ALLP1 if c == cid]; k0 = int(np.argmin([pt_tri_all(P[None], S)[0] for S in own]))   # its own shell = the closest one
    return inside_any(P, [S for c, S in ALLP1 if c != cid] + [S for i, S in enumerate(own) if i != k0])
for l in range(3):
    unf = far = tot = hid = 0
    for cid in IDS:
        k = "%s_L%d" % (cid, l); tri = D[k + "_tri"]; uv = UVD[k + "_uv"]; hf = D[k + "_hidden"][D[k + "_tripoly"]]; Vw = D[k + "_V"] * MIR; lvk = D[k + "_lv"]
        for t3, hdn in zip(tri, hf):
            q = uv[t3] * 2048; x0, x1 = int(max(0, math.floor(q[:, 0].min()))), int(min(2047, math.ceil(q[:, 0].max()))); y0, y1 = int(max(0, math.floor(q[:, 1].min()))), int(min(2047, math.ceil(q[:, 1].max())))
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); a, b, c = q; dd = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(dd) < 1e-12: continue
            l0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / dd; l1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / dd; m = (l0 >= 0) & (l1 >= 0) & (1 - l0 - l1 >= 0)
            rr = RING[y0:y1 + 1, x0:x1 + 1][m]; tot += len(rr); u = int((rr == 255).sum()); far += int(((rr > 4) & (rr < 255)).sum())
            if u and (hdn or buried(cid, Vw[lvk[t3]].mean(0))): hid += u
            else: unf += u
    ring["LOD%d" % l] = {"texelsSampled": tot, "neverPaintedVisible": unf, "neverPaintedHiddenFaces": hid, "fromDilationRing>4": far}
UVR = J(os.path.join(WORK, "uv-report.json")); TR_ = J(os.path.join(WORK, "textures", "texture-report.json"))
TU = {"textures": TX, "uvCoverage": ring, "atlas": {k: UVR[k] for k in ("atlas", "exteriorPxPerM", "charts", "chartAreaFraction", "mirrorSharedFaces", "classDensityFactor")},
      "textureGeneration": {k: TR_[k] for k in ("texels", "boundaryClashTexels", "groovedTexels", "wornTexels", "nanTexels", "emissiveTexels", "aoMean")}}
json.dump(TU, open(os.path.join(RP, "texture-uv-check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
crit("textureSet", all(v["size"] == [2048, 2048] and v["sha256Matches"] for v in TX.values()) and TX["BaseColor"]["mode"] == "RGB" and TX["ORM"]["mode"] == "RGB" and TX["Normal"]["mode"] == "RGB"
     and TX["EmissiveMask"]["mode"] == "L" and TX["Normal"]["minZ"] > 0 and abs(TX["Normal"]["lengthRange"][0] - 1) < .03 and abs(TX["Normal"]["lengthRange"][1] - 1) < .03 and TR_["nanTexels"] == 0,
     {k: [v["size"], v["mode"]] for k, v in TX.items()})
crit("uvSamplesPainted", all(v["neverPaintedVisible"] == 0 for v in ring.values()), ring)
crit("materialBindingsMatchFiles", all(set(MB["components"][c]["LOD%d" % l]) == set(M[(c, l)]["triMaterial"]) for c in IDS for l in range(3)),
     "slot list per component LOD = slots actually used by its triangles (the FBX also lists the unused slots; Unreal drops those)")
# ---------------------------------------------------------------- raw roundtrip against the build's vertices
RT = {"method": "FBX file x (1,-1,1) + P1 translation vs lods.npz world vertices (UE); Kabsch rotation", "files": {}}
for cid in IDS:
    for l in range(3):
        if "reuseOf" in LM["components"][cid]["LOD%d" % l]: continue
        W = world(cid, l); Dv = D["%s_L%d_V" % (cid, l)] * MIR; ok = W.shape == Dv.shape; err = float(np.abs(W - Dv).max()) if ok else None; ang = None
        if ok:
            a, b = W - W.mean(0), Dv - Dv.mean(0); u, s, vt = np.linalg.svd(a.T @ b); dd = np.sign(np.linalg.det(vt.T @ u.T)); R = vt.T @ np.diag([1, 1, dd]) @ u.T
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2))))
        RT["files"]["%s_LOD%d" % (cid, l)] = {"vertexCountMatch": ok, "maxPositionErrorCm": err, "rotationErrorDeg": ang}
json.dump(RT, open(os.path.join(RP, "roundtrip-raw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
crit("roundtripRaw", all(v["vertexCountMatch"] and v["maxPositionErrorCm"] <= .1 and v["rotationErrorDeg"] <= .1 for v in RT["files"].values()),
     {"maxErrCm": max(v["maxPositionErrorCm"] for v in RT["files"].values()), "maxDeg": max(v["rotationErrorDeg"] for v in RT["files"].values())})
SUM = {"criteria": CRIT, "passed": sum(v["pass"] for v in CRIT.values()), "total": len(CRIT), "allPass": all(v["pass"] for v in CRIT.values()), "frozenReferences": REF}
json.dump(SUM, open(os.path.join(RP, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=js)
print("P2_CHECK", "PASS" if SUM["allPass"] else "FAIL", SUM["passed"], "/", SUM["total"], flush=True)
