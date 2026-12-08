# ART-GP-006B (Claude, MAIN-169 remaining order #1): 启明港城 (haven) spine and ring sectors - production pieces on the frozen
# station165 frame (contract.json revision 2), same conventions as ART-GP-006A (near slice): float64 construction, no coplanar
# overlaps, exact quarter-turn FBX export, per-element collision proposals, manifest per production-handoff.json.
# Outline = the accepted r1-r4 concept (520 m habitat ring at (1050, 0, 140), axis = transit axis Y, 24 habitat blocks, hub,
# six spokes, mast with beacon, twin-truss spine), with one fix: the concept spine left the wall at z 16 / 44 and ran through
# the freighter in the repair cradle (ART-GP-006A, y -76..16, z 29..51 at x 364..396). The spine root is raised on the same
# heavy-berth wall column to z 80 / 108 (it ends on the ring unchanged at z 126 / 154), clearing the cradle by ~13 m.
# Pieces: SpineInner / SpineOuter (twin braced trusses + root / node / ring-end collars), RingArc_Far / Top / Near / Bottom
# (tube + glazed bands, 90 deg each, centred on +X / +Z / -X / -Z), RingHabitat_* (six blocks per arc), RingHub, RingSpokes,
# RingMast. LOD1 vertices are a subset of LOD0 (torus / prism / sphere angles halved), so LOD1 stays inside LOD0's proposals.
# Usage: blender -b --factory-startup --python build_haven_ring.py -- <staging dir> <work dir> <contract.json>
import bpy, sys, os, json, math, hashlib, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proxy_tools as pt
A_ = sys.argv[sys.argv.index("--") + 1:]; STAGE, WORK, CONTRACT = [os.path.abspath(p) for p in A_[:3]]
for d in ("fbx", "obj", "data", "source"): os.makedirs(os.path.join(STAGE, d), exist_ok=True)
os.makedirs(WORK, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scn = bpy.context.scene
CT = json.loads(open(CONTRACT, "rb").read().decode("utf-8-sig")); HAV = next(p for p in CT["places"] if p["id"] == "haven")
KEEP = {v["kind"]: (v["min"], v["max"]) for v in HAV["newSolidExclusionVolumesBlenderM"]}
KEEP["transit_+Y_0.7km"] = ((-32, 48, -10), (32, 700, 32)); KEEP["transit_-Y_0.7km"] = ((-32, -700, -10), (32, -48, 32))
MATS = {"hull": ("MI_AGP006_HullPanel", (.50, .51, .49), .55, 0.0, None, 0), "dark": ("MI_AGP006_StructureDark", (.06, .065, .07), .6, .3, None, 0),
        "amber": ("MI_AGP006_HazardAmber", (.80, .42, .10), .45, 0.0, None, 0), "win": ("MI_AGP006_WindowWarm", (.20, .18, .15), .4, 0.0, (1.0, .72, .42), 7.0),
        "beacon": ("MI_AGP006_Beacon", (.30, .02, .02), .4, 0.0, (1.0, .08, .04), 40.0)}
ORDER = list(MATS)
def srgb8(c): return [int(round(255 * ((12.92 * v) if v <= .0031308 else (1.055 * v ** (1 / 2.4) - .055)))) for v in c]
MAT = {}
for k, (slot, base, rough, metal, emit, es) in MATS.items():
    m = bpy.data.materials.new(slot); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    MAT[k] = m
SPEC = {MATS[k][0]: {"baseColorLinear": list(MATS[k][1]), "baseColorSRGB8": srgb8(MATS[k][1]), "roughness": MATS[k][2], "metallic": MATS[k][3],
                     **({"emissiveColorLinear": list(MATS[k][4]), "previewEmissionStrength": MATS[k][5], "emissive": "glazed bands / windows / beacon only; Codex sets the in-engine intensity"} if MATS[k][4] else {}),
                     "textures": None, "sameAsSlice": "ART-GP-006A (identical parameters for shared slot names)"} for k in ORDER}
X3, Y3, Z3 = np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
BOXF = {"-x": (0, 1, 3, 2), "+x": (4, 6, 7, 5), "-y": (0, 4, 5, 1), "+y": (2, 3, 7, 6), "-z": (0, 2, 6, 4), "+z": (1, 5, 7, 3)}
class Piece(pt.Tracked):
    def __init__(s, pid, pivot, lod): s.id, s.pivot, s.L = pid, np.array(pivot, float), lod; s.V, s.F, s.M = [], [], []; s.sockets = {}; s.track_init()
    def add(s, V, F, m, out):
        V = [np.asarray(p, float) for p in V]; b = len(s.V); s.V += V
        for f in F:
            Q = [V[i] for i in f]; n = sum(np.cross(Q[i], Q[(i + 1) % len(Q)]) for i in range(len(Q)))
            if n @ out(sum(Q) / len(Q)) < 0: f = tuple(f[::-1])
            s.F.append(tuple(i + b for i in f)); s.M.append(m)
def abox(P, lo, hi, m, omit=()):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); c = (lo + hi) / 2; P.begin("box", c=tuple(c), axes=(X3, Y3, Z3), h=tuple((hi - lo) / 2))
    V = [np.array((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    P.add(V, [f for k, f in BOXF.items() if k not in omit], m, lambda q: q - c); P.end()
def obox(P, c, axes, h, m, omit=()):
    c = np.asarray(c, float); e = [nrm(a) for a in axes]; P.begin("box", c=tuple(c), axes=tuple(e), h=tuple(h))
    V = [c + sx * h[0] * e[0] + sy * h[1] * e[1] + sz * h[2] * e[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    P.add(V, [f for k, f in BOXF.items() if k not in omit], m, lambda q: q - c); P.end()
def beam(P, a, b, w, m, ref=Z3, caps=(True, True)):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); ax = (b - a) / L
    r = ref if np.linalg.norm(np.cross(ax, ref)) > 1e-6 else X3; u = nrm(np.cross(ax, r)); v = np.cross(ax, u)
    omit = tuple(k for k, on in (("-z", caps[0]), ("+z", caps[1])) if not on)
    P.begin("beam", c=tuple((a + b) / 2), axes=(u, v, ax), h=(w / 2, w / 2, L / 2)); obox(P, (a + b) / 2, (u, v, ax), (w / 2, w / 2, L / 2), m, omit); P.end()
def prism(P, c, ax, e1, r, h0, h1, n, m, caps=(True, True), phase=0.0):
    c, ax = np.asarray(c, float), nrm(ax); e1 = nrm(np.asarray(e1, float) - ax * (np.asarray(e1, float) @ ax)); e2 = np.cross(ax, e1)
    th = [2 * math.pi * (i + phase) / n for i in range(n)]
    R0 = [c + ax * h0 + r * (math.cos(t) * e1 + math.sin(t) * e2) for t in th]; R1 = [p + ax * (h1 - h0) for p in R0]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if caps[0]: F.append(tuple(range(n))[::-1])
    if caps[1]: F.append(tuple(range(n, 2 * n)))
    eps = 1e-3 * (h1 - h0)
    def out(q): t = np.clip((q - c) @ ax, h0 + eps, h1 - eps); return q - (c + ax * t)
    P.begin("cyl"); P.add(R0 + R1, F, m, out); P.end()
def sphere(P, c, r, seg, rings, m):
    c = np.asarray(c, float); V = [c + np.array((0, 0, -r))]
    for j in range(1, rings):
        ph = -math.pi / 2 + math.pi * j / rings
        V += [c + r * np.array((math.cos(ph) * math.cos(2 * math.pi * i / seg), math.cos(ph) * math.sin(2 * math.pi * i / seg), math.sin(ph))) for i in range(seg)]
    V.append(c + np.array((0, 0, r))); F = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
    for j in range(rings - 2): F += [(1 + j * seg + i, 1 + j * seg + (i + 1) % seg, 1 + (j + 1) * seg + (i + 1) % seg, 1 + (j + 1) * seg + i) for i in range(seg)]
    t = len(V) - 1; F += [(1 + (rings - 2) * seg + i, 1 + (rings - 2) * seg + (i + 1) % seg, t) for i in range(seg)]
    P.begin("sphere"); P.add(V, F, m, lambda q: q - c); P.end()
def torus_arc(P, c, R, r, a0, a1, nfull, nsub, m):
    """Arc of a torus in the XZ plane (axis = transit axis Y): d(a) = cos a X + sin a Z, open ends; vertex angles are multiples of
    360 / nfull and tube angles multiples of 360 / nsub (phase 0), so halving both gives an exact vertex subset (LOD1)."""
    c = np.asarray(c, float); k = int(round(nfull * (a1 - a0) / 360.0)); rings = []
    for i in range(k + 1):
        a = math.radians(a0 + (a1 - a0) * i / k); d = math.cos(a) * X3 + math.sin(a) * Z3
        rings.append([c + d * (R + r * math.cos(2 * math.pi * j / nsub)) + Y3 * (r * math.sin(2 * math.pi * j / nsub)) for j in range(nsub)])
    V = [p for rr in rings for p in rr]
    F = [(i * nsub + j, (i + 1) * nsub + j, (i + 1) * nsub + (j + 1) % nsub, i * nsub + (j + 1) % nsub) for i in range(k) for j in range(nsub)]
    def out(q): w = q - c; w = w - Y3 * (w @ Y3); return q - (c + nrm(w) * R)
    P.begin("torus", c=tuple(c), axis=tuple(-Y3), e1=tuple(X3), R=R, r=r); P.add(V, F, m, out); P.end()     # axis -Y: e2 = +Z, angle = a
def braced_truss(P, a, b, u, s, rod, m, nbay):
    """Braced square truss from a to b; u = section axis (horizontal), v = ax x u. Chords rod, frames 0.7 / 0.64 rod (across u /
    across v), diagonals 0.55 rod; each member's faces follow the truss section, so no two members share a face plane."""
    a, b = np.asarray(a, float), np.asarray(b, float); ax = nrm(b - a); u = nrm(np.asarray(u, float) - ax * (ax @ np.asarray(u, float))); v = np.cross(ax, u)
    h = s / 2; cs = [h * u + h * v, -h * u + h * v, -h * u - h * v, h * u - h * v]; pts = [a + (b - a) * i / nbay for i in range(nbay + 1)]
    P.begin("truss", axes=(ax, u, v), s=s, rod=rod, bayLen=float(np.linalg.norm(b - a)) / nbay)
    for k in cs: beam(P, a + k, b + k, rod, m, ref=v, caps=(False, False))
    for p in pts[1:-1]:
        for j in range(4):
            c0, c1 = cs[j], cs[(j + 1) % 4]; along_u = abs((c1 - c0) @ u) > 1e-6
            beam(P, p + c0, p + c1, rod * (.7 if along_u else .64), m, ref=(v if along_u else u), caps=(False, False))
    if P.L == 0:
        for i in range(nbay):
            for j in range(4):
                c0, c1 = cs[j], cs[(j + 1) % 4]; along_u = abs((c1 - c0) @ u) > 1e-6
                beam(P, pts[i] + c0, pts[i + 1] + c1, rod * .55, m, ref=(v if along_u else u), caps=(False, False))
    P.end()
def truss_x(P, x0, x1, yc, zc, s, rod, m, nbay): braced_truss(P, (x0, yc, zc), (x1, yc, zc), Y3, s, rod, m, nbay)
# ---------------------------------------------------------------- layout
H = np.array((1050.0, 0.0, 140.0)); R = 260.0; TUBE = 20.0
SP0, SP1 = np.array((283.0, 0.0, 94.0)), np.array((770.0, 0.0, 140.0)); SAX = nrm(SP1 - SP0); SV = np.cross(SAX, Y3)        # spine axis, section up
def sp(t): return SP0 + (SP1 - SP0) * t
def spine(P, t0, t1, nbay, collars):
    for dz, tg in ((-14, "lower"), (14, "upper")):
        P.el("truss_" + tg, how="fit"); braced_truss(P, sp(t0) + Z3 * dz, sp(t1) + Z3 * dz, Y3, 10, 1.1, "hull", nbay)
    for name, c, ha in collars: P.el(name); obox(P, c, (SAX, Y3, SV), (ha, 7.5, 22.0), "dark")
def spine_inner(P): spine(P, 0.0, .5, 17, [("collar_root", SP0 + SAX * 3, 6.0), ("collar_node", sp(.5), 4.5)])      # root collar reaches 3 m into the wall (x 285)
def spine_outer(P): spine(P, .5, 1.0, 17, [("collar_ring", SP1 + SAX * 3, 9.0)])                                  # ring-end collar sinks into the tube
ARCS = {"Far": (-45, 45), "Top": (45, 135), "Near": (135, 225), "Bottom": (225, 315)}
def ring_arc(key):
    def f(P):
        a0, a1 = ARCS[key]; full = 128 if P.L == 0 else 64
        P.el("ring_tube", how="sectors", n=32)
        torus_arc(P, H, R, TUBE, a0, a1, full, 16 if P.L == 0 else 8, "hull")
        torus_arc(P, H, R + 20.4, 2.2, a0, a1, full, 8 if P.L == 0 else 4, "win")              # outer glazed band
        for k in (-1, 1): torus_arc(P, H + Y3 * (k * 19), R, 3.2, a0, a1, full, 8 if P.L == 0 else 4, "win")      # side glazed bands
    return f
def habitat(key):
    def f(P):
        a0, a1 = ARCS[key]; idx = [i for i in range(24) if a0 <= ((15 * i + 45) % 360) - 45 < a1]
        for i in idx:
            a = math.radians(15 * i); d = math.cos(a) * X3 + math.sin(a) * Z3; t = np.cross(Y3, d); axes = (t, Y3, d)
            P.el("block_%02d" % i); obox(P, H + d * (R + 20), axes, (10, 16, 9), "hull")            # skirt down to R+11 so the block sits on the tube
            P.el("block_%02d_windows" % i, "decoration", reason="lit window plate on the habitat block (glow surface)", parent="block_%02d" % i)
            obox(P, H + d * (R + 29.1), axes, (8, 14, .3), "win")
    return f
def hub(P):
    P.el("hub"); n = 40 if P.L == 0 else 20
    prism(P, H, Y3, X3, 34, -30, 30, n, "hull"); prism(P, H, Y3, X3, 35, -4, 4, n, "amber")
def spokes(P):
    P.el("spokes")
    for k in range(6):
        a = .26 + k * math.pi / 3; d = math.cos(a) * X3 + math.sin(a) * Z3; beam(P, H + d * 33, H + d * (R - 19), 7, "dark", ref=Y3)
def mast(P):
    P.el("mast_collar"); abox(P, (1324, -6, 133), (1336, 6, 147), "dark")
    P.el("mast_truss", how="fit"); truss_x(P, 1329, 1380, 0, 140, 8, .8, "dark", 5)
    P.el("mast_head"); abox(P, (1378, -5, 135), (1384, 5, 145), "dark")
    P.el("beacon"); sphere(P, (1386, 0, 140), 3, 12 if P.L == 0 else 6, 6 if P.L == 0 else 3, "beacon")
PIECES = [("SM_AGP006_Haven_SpineInner", (405, 0, 106), spine_inner, "twin braced spine trusses from the heavy-berth wall to the node, root + node collars", True),
          ("SM_AGP006_Haven_SpineOuter", (648, 0, 128), spine_outer, "twin braced spine trusses from the node to the ring, ring-end collar", True)] + \
         [("SM_AGP006_Haven_RingArc_%s" % k, tuple(H), ring_arc(k), "habitat ring tube + glazed bands, %d..%d deg (0 = +X, 90 = +Z)" % ARCS[k], True) for k in ARCS] + \
         [("SM_AGP006_Haven_RingHabitat_%s" % k, tuple(H), habitat(k), "six habitat blocks on the %s arc" % k.lower(), False) for k in ARCS] + \
         [("SM_AGP006_Haven_RingHub", tuple(H), hub, "ring hub drum with amber band", True), ("SM_AGP006_Haven_RingSpokes", tuple(H), spokes, "six spokes hub -> ring", False),
          ("SM_AGP006_Haven_RingMast", (1355, 0, 140), mast, "antenna mast with beacon on the far side of the ring", True)]
BUILT = {}
for pid, piv, fn, role, lod1 in PIECES:
    for L in ((0, 1) if lod1 else (0,)):
        P = Piece(pid, piv, L); fn(P); BUILT[(pid, L)] = P
for pid, piv, fn, role, lod1 in PIECES:
    if (pid, 1) in BUILT:
        t0, t1 = [sum(len(f) - 2 for f in BUILT[(pid, L)].F) for L in (0, 1)]
        if t1 > .75 * t0: del BUILT[(pid, 1)]
def tris_of(P): V = np.asarray(P.V); return np.array([[V[f[0]], V[f[i]], V[f[i + 1]]] for f in P.F for i in range(1, len(f) - 1)])
# ---------------------------------------------------------------- coplanar check in float64 (all orientations), optionally with the 006A slice
def clip_area(a, b):
    def area(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
    s, c = ccw(list(a)), ccw(list(b))
    for i in range(3):
        p0, q0 = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp: break
        side = lambda p: (q0[0] - p0[0]) * (p[1] - p0[1]) - (q0[1] - p0[1]) * (p[0] - p0[0])
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]; sp_, sr = side(p), side(r)
            if sr >= 0:
                if sp_ < 0: t = sp_ / (sp_ - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp_ >= 0: t = sp_ / (sp_ - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return area(s)
def coplanar(sets):
    T = np.concatenate([t for _, t in sets]); own = np.concatenate([[n] * len(t) for n, t in sets])
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A2 = np.linalg.norm(n, axis=1); ok = A2 > 1e-9; T, own, n = T[ok], own[ok], n[ok] / A2[ok, None]
    k = np.argmax(np.abs(n) > 1e-9, axis=1); sgn = np.sign(n[np.arange(len(n)), k]); nc = n * sgn[:, None]; d = (nc * T[:, 0]).sum(1)
    groups = collections.defaultdict(list); keys = np.column_stack([np.round(nc * 1e6), np.round(d * 1e5)]).astype(np.int64)
    for i, key in enumerate(map(tuple, keys)): groups[key].append(i)
    hits = []; pairs = 0
    for key, idx in groups.items():
        if len(idx) < 2: continue
        nn = nc[idx[0]]; u = nrm(np.cross(nn, X3 if abs(nn[0]) < .9 else Y3)); w = np.cross(nn, u)
        Q = [[(p @ u, p @ w) for p in T[i]] for i in idx]; bb = [(min(q[0] for q in t), max(q[0] for q in t), min(q[1] for q in t), max(q[1] for q in t)) for t in Q]
        order = np.argsort([b_[0] for b_ in bb])
        for x in range(len(order)):
            i = order[x]
            for y in range(x + 1, len(order)):
                j = order[y]
                if bb[j][0] >= bb[i][1]: break
                if bb[i][3] <= bb[j][2] or bb[j][3] <= bb[i][2]: continue
                pairs += 1; ar = clip_area(Q[i], Q[j])
                if ar > 1e-6: hits.append({"a": str(own[idx[i]]), "b": str(own[idx[j]]), "area_mm2": round(ar * 1e6, 3), "horizontal": bool(abs(nn[2]) > 1 - 1e-9),
                                           "planeNormal": [round(float(v), 6) for v in nn], "planeOffsetM": round(float(d[idx[i]]), 6), "triA": T[idx[i]].round(4).tolist()})
    return {"triangles": int(len(T)), "pairsClipped": pairs, "positiveAreaPairs": len(hits), "horizontalPairs": sum(h["horizontal"] for h in hits), "hits": hits[:40]}
def lodset(lod): return [(pid, tris_of(P)) for (pid, L), P in BUILT.items() if L == lod or (lod == 1 and L == 0 and (pid, 1) not in BUILT)]
def obj006a():                                                                          # the delivered near slice (LOD0 review OBJs), read-only
    root = os.environ.get("AGP006A_OBJ") or os.path.join(os.path.dirname(STAGE), "..", "ART-GP-006A-haven", "staging", "obj"); out = []   # hull fix: delivered 006A path
    for f in sorted(os.listdir(root)):
        if not f.endswith("_LOD0.obj"): continue
        V, Fc = [], []
        for ln in open(os.path.join(root, f), encoding="utf-8"):
            w = ln.split()
            if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
            elif w and w[0] == "f": Fc.append([int(x) - 1 for x in w[1:4]])
        out.append(("006A:" + f[:-9], np.asarray(V)[np.asarray(Fc)]))
    return out
COPL = {"LOD0": coplanar(lodset(0)), "LOD1": coplanar(lodset(1)), "LOD0_with_006A_LOD0": coplanar(lodset(0) + obj006a())}
print("COPLANAR", json.dumps({k: {kk: v[kk] for kk in ("triangles", "positiveAreaPairs", "horizontalPairs")} for k, v in COPL.items()}))
# ---------------------------------------------------------------- collision proposals per piece (from LOD0), coverage of every LOD
PROX, MAP = [], []
for pid, piv, fn, role, lod1 in PIECES:
    P0 = BUILT[(pid, 0)]; rows = pt.derive(P0, "station165"); hulls = pt.Hulls(rows); parts, PT = pt.check(P0, rows, hulls, "station165", KEEP)
    short = pid.replace("SM_AGP006_Haven_", "")
    for r in rows:
        el = r["partIds"][0]; r["elementId"] = el; r["partIds"] = [pid]; old = r["id"]; r["id"] = r["name"] = "%s__%s" % (short, old); PT[r["id"]] = PT.pop(old)
        if old in hulls.planes: hulls.planes[r["id"]] = hulls.planes.pop(old); hulls.tris[r["id"]] = hulls.tris.pop(old)
    for p in parts: p["collisionIds"] = ["%s__%s" % (short, c) for c in p["collisionIds"]]
    lodcov = {}
    for L in (0, 1):
        if (pid, L) not in BUILT: continue
        PL = BUILT[(pid, L)]; solid = [e for e in PL.E if e["role"] == "solid"]
        S = pt.face_samples(np.asarray(PL.V), [PL.F[i] for e in solid for p in e["prims"] for i in range(p["f0"], p["f1"])], 2.0)
        dd = pt.outside_any(rows, hulls, S); lodcov["LOD%d" % L] = {"solidFaceSamples": int(len(S)), "outsideProxies": int((dd > 1e-3).sum()), "maxOutsideM": round(float(dd.max()), 4)}
    BUILT[(pid, "rows")] = (rows, hulls, PT); PROX += rows
    MAP.append({"part": pid, "elements": parts, "lodCoverage": lodcov})
    print("PIECE", pid, {k: sum(len(f) - 2 for f in BUILT[(pid, k)].F) for k in (0, 1) if (pid, k) in BUILT}, "proxies", len(rows), lodcov,
          "keepout", sum(sum(p["keepoutTriangleHits"].values()) for p in parts), [r["id"] for r in rows if any(r["keepoutHits"].values())])
GH = pt.Hulls(PROX)
for mp in MAP:
    P0 = BUILT[(mp["part"], 0)]; E = {e["id"]: e for e in P0.E}
    for el in mp["elements"]:
        if el["collisionRole"] != "decoration": continue
        pv_ = np.asarray(P0.V)[sorted({i for p in E[el["id"]]["prims"] for f in P0.F[p["f0"]:p["f1"]] for i in f})]
        el["maxProudOfSolidProxiesM"] = round(float(pt.outside_any(PROX, GH, pv_).max()), 3); el["proudMeasuredAgainst"] = "all proposals of this slice"
# ---------------------------------------------------------------- Blender objects, UVs, FBX export, review OBJ
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def RZ(p): return (p[1], -p[0], p[2])
cols = {}
for c in ("LOD0", "LOD1", "Collision"):
    cols[c] = bpy.data.collections.new("AGP006B_" + c); scn.collection.children.link(cols[c])
ROWS = []
for pid, piv, fn, role, lod1 in PIECES:
    rows, hulls, PT = BUILT[(pid, "rows")]; slots0 = None; lods = []
    for L in (0, 1):
        if (pid, L) not in BUILT: continue
        P = BUILT[(pid, L)]; on = "%s_LOD%d" % (pid, L); W = np.asarray(P.V) - P.pivot
        keys = [k for k in ORDER if k in set(P.M)]
        if slots0 is None: slots0 = keys
        assert keys == slots0, (on, "LOD material slots differ", keys, slots0)
        me = bpy.data.meshes.new(on); me.from_pydata([tuple(v) for v in W], [], [list(f) for f in P.F])
        for k in keys: me.materials.append(MAT[k])
        me.polygons.foreach_set("material_index", [keys.index(k) for k in P.M]); me.polygons.foreach_set("use_smooth", [False] * len(P.F))
        Vw = np.asarray(P.V); uvs = []
        for f in P.F:
            Q = Vw[list(f)]; n = sum(np.cross(Q[i], Q[(i + 1) % len(Q)]) for i in range(len(Q))); k = int(np.argmax(np.abs(n))); a, b = [(1, 2), (0, 2), (0, 1)][k]; sg = 1 if n[k] >= 0 else -1
            uvs += [(sg * q[a] / 4.0, q[b] / 4.0) for q in Q]
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for p in uvs for c in p])
        changed = me.validate(verbose=False); assert not changed, (on, "mesh.validate changed the mesh")
        ob = bpy.data.objects.new(on, me); ob.location = tuple(P.pivot); cols["LOD%d" % L].objects.link(ob); ob["sourceFrame"] = "station165"; ob["pivotSiteM"] = list(P.pivot)
        ex = me.copy(); co = np.empty(len(ex.vertices) * 3, np.float32); ex.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        ex.vertices.foreach_set("co", np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).ravel()); ex.update()
        tmp = bpy.data.objects.new(on + "__x", ex); scn.collection.objects.link(tmp)
        ob.name = on + "__src"; tmp.name = on
        for x in scn.objects: x.select_set(False)
        tmp.select_set(True); bpy.context.view_layer.objects.active = tmp; path = os.path.join(STAGE, "fbx", on + ".fbx")
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
                                 add_leaf_bones=False, bake_anim=False, path_mode="AUTO")
        np.save(os.path.join(WORK, "verts_%s.npy" % on), np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).astype(np.float64))
        bpy.data.objects.remove(tmp, do_unlink=True); ob.name = on
        T = tris_of(P); objp = os.path.join(STAGE, "obj", on + ".obj")
        with open(objp, "w", encoding="utf-8") as f:
            f.write("# %s - review mesh, site-local Blender metres (station165), explicit triangles, no further matrix\n" % on)
            f.write("".join("v %.6f %.6f %.6f\n" % tuple(p) for t in T for p in t)); f.write("".join("f %d %d %d\n" % (3 * i + 1, 3 * i + 2, 3 * i + 3) for i in range(len(T))))
        U = np.stack([W[:, 1] * 100, W[:, 0] * 100, W[:, 2] * 100], 1)
        lods.append({"lod": L, "fbxFile": "fbx/%s.fbx" % on, "fbxSha256": sha(path), "reviewObjFile": "obj/%s.obj" % on, "reviewObjSha256": sha(objp),
                     "triangleCount": int(len(T)), "vertexCount": len(P.V), "materialSlots": [MATS[k][0] for k in keys],
                     "boundsSiteM": [np.asarray(P.V).min(0).round(4).tolist(), np.asarray(P.V).max(0).round(4).tolist()], "boundsLocalUeCm": [U.min(0).round(2).tolist(), U.max(0).round(2).tolist()]})
    pv = BUILT[(pid, 0)].pivot; Mx = [[1, 0, 0, float(pv[0])], [0, 1, 0, float(pv[1])], [0, 0, 1, float(pv[2])], [0, 0, 0, 1]]
    ROWS.append({"id": pid, "siteId": "haven", "sourceFrame": "station165", "function": role, "pivotSiteM": pv.tolist(), "pivotUeCm": [float(pv[1] * 100), float(pv[0] * 100), float(pv[2] * 100)],
                 "sourceToSiteMatrix": Mx, "sourceToSiteMatrixNote": "row-major, column vectors: editable .blend object-local metres -> site metres (pure translation by the pivot; no rotation / scale)",
                 "fbxConvention": "raw FBX vertices in metres; UE local cm = 100 * (x, -y, z) + pivotUeCm (ART-GP-005/005B/006A convention, UnitScaleFactor 100, model Lcl Rotation 0 0 180)",
                 "lods": lods, "materialSlots": [MATS[k][0] for k in slots0], "renderCollision": "NoCollision (no UCX, no auto convex)", "sockets": {}})
    V, F = [], []
    for r in rows:
        for t in PT[r["id"]]: b0 = len(V); V += [tuple(p - pv) for p in t]; F.append((b0, b0 + 1, b0 + 2))
    cm = bpy.data.meshes.new(pid + "_CollisionProposal"); cm.from_pydata(V, [], F); co_ = bpy.data.objects.new(pid + "_CollisionProposal", cm); co_.location = tuple(pv); cols["Collision"].objects.link(co_)
groups = [(r["id"], BUILT[(pid, "rows")][2][r["id"]]) for pid, *_ in PIECES for r in BUILT[(pid, "rows")][0]]
prng = pt.write_obj_groups(os.path.join(STAGE, "data", "collision_proposals.obj"), groups, "ART-GP-006B collision proposals (box / exact convex hull triangles), site-local Blender metres, full float64, one 'o' group per proposal", full=True)
for r in PROX: r["triangleRangeInProposalsObj"] = prng[r["id"]]
json.dump(pt.public(PROX), open(os.path.join(STAGE, "data", "collision_proposals.json"), "w"), indent=1)
json.dump({"pieces": ROWS, "materials": SPEC, "collisionMap": MAP, "coplanarFloat64": COPL, "keepoutVolumes": {k: {"min": list(lo), "max": list(hi)} for k, (lo, hi) in KEEP.items()},
           "spine": {"rootSiteM": SP0.tolist(), "endSiteM": SP1.tolist(), "twinOffsetZ_m": [-14, 14], "note": "root raised from the concept z 30 to z 94 to clear the 006A repair cradle"},
           "contract": {"path": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json", "revision": CT["revision"], "sha256": sha(CONTRACT)}},
          open(os.path.join(STAGE, "data", "build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(STAGE, "source", "ART-GP-006B_haven_ring.blend"), compress=True)
print("AGP006B_BUILD_OK", len(ROWS), "pieces", sum(len(r["lods"]) for r in ROWS), "fbx", len(PROX), "proposals")
