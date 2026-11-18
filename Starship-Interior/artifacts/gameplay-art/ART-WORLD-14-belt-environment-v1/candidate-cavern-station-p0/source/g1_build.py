# ART-WORLD-14 candidate-cavern-station-p0 (Claude, MAIN613, contract ART-WORLD-14-rock-station-main613.json): the mother rock with the cavern
# station as ONE closed surface, written into the FBX layout of the installed SM_W14_MotherRock (same node, Lcl Rotation, two slots).
# Method
#   1. the solid of g1_design.py (hull and not void) is sampled on meridians: for every column angle about the tunnel axis the rock is a blob in
#      its own half plane; rays from a point inside that blob find its outline, which is re-sampled by arc length with the corners kept.
#      Columns x rings give one closed quad grid with the topology of a ring (the tunnel runs through it), so the mesh is closed by construction
#   2. column angles are chosen so that the flight floor, the bench edges and the ledges fall exactly on columns; the two columns of a riser are
#      welded wherever there is no riser
#   3. the engineering north drift (west end of the north deck, operand north-drift-cutter-metres.obj) is attached where it enters this rock:
#      a block of grid cells is opened in the north wall and the cutter sections up to the working face at y = 194 are stitched to its border.
#      South of the wall the drift runs through the old RockMain (row 007), which engineering cuts. The earlier central blind adit is not built
#   4. slots: MI_W11_CutFace on the cut floors, risers, the lower north wall from the drift to behind the crusher, the drift and its working
#      face; MI_W13_RockMass on everything else
#   5. UV0: box projection, 1260 m per unit on the natural slot (the scale of the installed two-scale material), 16 m per unit on the cut slot
# Usage: python g1_build.py <out dir>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from g1_design import *
sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True); F = FLOOR; S_RINGS = 100; D_RAYS = 720; STEP = 4.0; TMAX = 1080.0
# ---------------------------------------------------------------- 1. columns
thf = lambda y, z: math.degrees(math.atan2(z - ZC, y - YC)); e_ = 0.02
fl = [(y, F['bench']) for y in (-176, -158, -140, -122, -104, -86, -70)] + [(-F['riserY'] - e_, F['bench']), (-F['riserY'] + e_, F['flight'])] + [(y, F['flight']) for y in (-52, -45, -30, -15, 0, 15, 30, 45, 52)]
fl += [(F['riserY'] - e_, F['flight']), (F['riserY'] + e_, F['bench'])] + [(y, F['bench']) for y in (70, 86, 104, 122)] + [(F['northY'] - e_, F['bench']), (F['northY'] + e_, F['north']), (150.5, F['north']), (163.0, F['north']), (174.0, F['north'])]
wallN = 183.0; XJ0 = float(drift_frame(181.0)[0]); JAMB = [XJ0 - 0.6, XJ0 + DRIFT['width'] + 0.6]; ZJ = float(drift_frame(wallN)[1])           # where the drift meets the north wall of this rock (the opening is cut a little wider than the cutter)
XT = [JAMB[0], XJ0 + 6.0, XJ0 + 14.5, XJ0 + 23.0, JAMB[1]]       # rings of the opening: the two jambs and the corners of the cutter roof
COLS = [thf(y, z) for y, z in fl]; PAIRS = [(i, i + 1) for i in range(len(fl) - 1) if abs(fl[i + 1][0] - fl[i][0]) < 0.5]
ADC = [thf(wallN, ZJ - 0.2), thf(wallN, ZJ + 15.0), thf(wallN, ZJ + 31.0)]; J_AD = [len(COLS) + i for i in range(3)]; COLS += ADC          # three columns frame the drift where it enters this rock
up0 = COLS[-1] + 4.0; up1 = 360.0 + COLS[0] - 4.0; nup = int(round((up1 - up0) / 5.1)) + 1; fis = math.degrees(math.atan(FISS)); FCOL = [fis - 4.5, fis, fis + 4.5]                      # three columns carry the fissure groove on the north wing
COLS += sorted([a for a in np.linspace(up0, up1, nup).tolist() if all(abs(a - b) > 2.2 for b in FCOL)] + FCOL); P = len(COLS); assert all(b > a for a, b in zip(COLS, COLS[1:])) and COLS[-1] - COLS[0] < 360.0
TH = np.radians(COLS); ER = np.stack([np.zeros(P), np.cos(TH), np.sin(TH)], 1)
def to3(j, x, r): return np.stack([x, YC + r * ER[j, 1], ZC + r * ER[j, 2]], -1)
# ---------------------------------------------------------------- 2. meridian outlines
G = np.zeros((S_RINGS, P, 3)); QS = []; psi = np.linspace(0.0, 2 * math.pi, D_RAYS, endpoint=False); cp, sp_ = np.cos(psi), np.sin(psi); ts = np.arange(0.0, TMAX, STEP)
def resample(pts, forced=()):
    d = np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1); cum = np.concatenate([[0.0], np.cumsum(d)]); L = cum[-1]; n = len(pts); tgt = (np.arange(S_RINGS) + 0.5) / S_RINGS * L; taken = {}
    a = pts - np.roll(pts, 4, 0); b = np.roll(pts, -4, 0) - pts; ca = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-9); ang = np.degrees(np.arccos(np.clip(ca, -1, 1))); cand = [i for i in np.argsort(-ang) if ang[i] > 38.0]; keep = []
    for i in cand:
        if all(min(abs(i - k), n - abs(i - k)) > 7 for k in keep): keep.append(int(i))
    if forced:                                                   # anchored columns: rings spread evenly between the anchors, no corner snapping
        anc = sorted((idx, arc) for arc, idx in forced)
        for q_ in range(len(anc)):
            (i0, a0), (i1, a1) = anc[q_], anc[(q_ + 1) % len(anc)]; ni = (i1 - i0) % S_RINGS or S_RINGS; da = (a1 - a0) % L or L
            for m_ in range(ni): tgt[(i0 + m_) % S_RINGS] = (a0 + da * m_ / ni) % L
        out = np.stack([np.interp(tgt, cum, np.append(pts[:, c], pts[0, c])) for c in range(pts.shape[1])], 1); return out, cum, tgt
    for i in keep:
        k = int(np.argmin(np.abs(tgt - cum[i])))
        if k not in taken and abs(tgt[k] - cum[i]) < 0.75 * L / S_RINGS: tgt[k] = cum[i]; taken[k] = True
    tgt = np.sort(tgt); out = np.stack([np.interp(tgt, cum, np.append(pts[:, c], pts[0, c])) for c in range(pts.shape[1])], 1); return out, cum, tgt
FORCE = {}
for j in list(J_AD) + [x for x in range(P) if x not in J_AD]:
    rr = np.arange(0.5, 700.0, 1.0); solid = rock(to3(j, np.zeros_like(rr), rr)); ia = int(np.argmax(solid)); assert solid[ia], j; ib = ia + int(np.argmax(~solid[ia:])); assert ib > ia, j; q = np.array([0.0, (rr[ia] + rr[ib - 1]) / 2.0]); QS.append((j, q.tolist()))
    X = q[0] + ts[None, :] * cp[:, None]; Rr = q[1] + ts[None, :] * sp_[:, None]; ins = rock(to3(j, X, np.maximum(Rr, 0.0))) & (Rr > 0.0); assert ins[:, 0].all(), j; k = np.argmax(~ins, axis=1); assert (k > 0).all() and (~ins).any(1).all(), (j, 'a ray never left the rock')
    lo = ts[k - 1]; hi = ts[k]
    for _ in range(18): mid = (lo + hi) / 2; m = rock(to3(j, q[0] + mid * cp, np.maximum(q[1] + mid * sp_, 0.0))) & (q[1] + mid * sp_ > 0.0); lo = np.where(m, mid, lo); hi = np.where(m, hi, mid)
    t = (lo + hi) / 2; pts = np.stack([q[0] + t * cp, q[1] + t * sp_], 1); forced = []
    if j in J_AD:                                                # the drift opening needs rings exactly at its jambs and at the corners of the cutter roof on the inner north wall
        d = np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1); cum = np.concatenate([[0.0], np.cumsum(d)]); arcs = []
        for xj in XT:
            best = None
            for i in range(len(pts)):
                p0, p1 = pts[i], pts[(i + 1) % len(pts)]
                if (p0[0] - xj) * (p1[0] - xj) <= 0 and p0[0] != p1[0]:
                    w = (xj - p0[0]) / (p1[0] - p0[0]); r_ = p0[1] + w * (p1[1] - p0[1])
                    if best is None or r_ < best[0]: best = (r_, cum[i] + w * d[i])
            arcs.append(best[1])
        if j == J_AD[0]: o_ = np.argsort(arcs); FORCE['order'] = o_.tolist(); i0 = int(round(arcs[o_[0]] / cum[-1] * S_RINGS - 0.5)); assert 2 < i0 < S_RINGS - len(XT) - 2 and arcs[o_[-1]] - arcs[o_[0]] < cum[-1] / 5; FORCE['idx'] = [i0 + k for k in range(len(XT))]
        forced = [(arcs[FORCE['order'][k]], FORCE['idx'][k]) for k in range(len(XT))]; assert all(b[0] > a[0] for a, b in zip(forced, forced[1:])), (j, 'the drift rings are not in the order of the reference column')
    out, cum, tgt = resample(pts, forced); G[:, j] = to3(j, out[:, 0], out[:, 1])
    if j in J_AD:
        for (arc, idx) in forced: assert abs(tgt[idx] - arc) < 1e-6, (j, 'the jamb ring moved while sorting')
# ---------------------------------------------------------------- 3. grid -> welded vertices and triangles
VID = np.arange(S_RINGS * P).reshape(S_RINGS, P)
for ja, jb in PAIRS:
    same = np.linalg.norm(G[:, ja] - G[:, jb], axis=1) < 0.30; VID[same, jb] = VID[same, ja]
SA, SB = FORCE['idx'][0], FORCE['idx'][-1]; J0, J1 = J_AD[0], J_AD[-1]; U_ROWS = [(XT[k] - XJ0) / DRIFT['width'] for k in FORCE['order']]           # metres from the cutter's west wall / width, per ring of the opening
used = np.unique(VID); remap = -np.ones(S_RINGS * P, np.int64); remap[used] = np.arange(len(used)); V = G.reshape(-1, 3)[used].copy(); VID = remap[VID]; TRI = []; ZONE = []
for s in range(S_RINGS):
    s1 = (s + 1) % S_RINGS
    for j in range(P):
        j1 = (j + 1) % P
        if SA <= s < SB and J0 <= j < J1: continue                                                 # the adit portal
        a, b, c, d = VID[s, j], VID[s1, j], VID[s1, j1], VID[s, j1]
        tris = ((a, b, c), (a, c, d)) if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]) else ((a, b, d), (b, c, d))
        for t in tris:
            if len(set(t)) == 3: TRI.append(t); ZONE.append('grid')
TRI = np.array(TRI); n = np.cross(V[TRI[:, 1]] - V[TRI[:, 0]], V[TRI[:, 2]] - V[TRI[:, 0]]); ar = np.linalg.norm(n, axis=1); assert ar.min() > 1e-6, ar.min(); n /= ar[:, None]; cen = V[TRI].mean(1); flip = rock(cen + 0.35 * n) & ~rock(cen - 0.35 * n)
both = rock(cen + 0.35 * n) == rock(cen - 0.35 * n); TRI[flip] = TRI[flip][:, [0, 2, 1]]
# consistent orientation by propagation for the few triangles the probe could not decide (thin lips)
def fix_orientation(TRI, undecided):
    from collections import defaultdict
    E = defaultdict(list)
    for f, t in enumerate(TRI):
        for i in range(3): E[(min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3]))].append(f)
    done = ~undecided; stack = [f for f in range(len(TRI)) if done[f]]
    while stack:
        f = stack.pop(); t = TRI[f]
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            for g in E[(min(a, b), max(a, b))]:
                if g == f or done[g]: continue
                u = TRI[g]; same_dir = any(u[k] == a and u[(k + 1) % 3] == b for k in range(3))
                if same_dir: TRI[g] = u[[0, 2, 1]]
                done[g] = True; stack.append(g)
    assert done.all(); return TRI
TRI = fix_orientation(TRI, both)
# ---------------------------------------------------------------- 4. the north drift where it enters this rock (sections of the engineering cutter, ending at its working face)
rows = list(range(SA, SB + 1)); cols = list(range(J0, J1 + 1)); nr, nc = len(rows), len(cols); xa = np.array([G[s, J0, 0] for s in rows]); order = 1 if xa[-1] > xa[0] else -1
portal_y = max(float(G[s, j, 1]) for s in rows for j in cols); YEND = DRIFT['y'][1]; assert portal_y < YEND - 4.0, ('the north wall lies behind the working face', portal_y); DEPTHS = [0.5, (YEND - portal_y) / 2.0, YEND - portal_y]
def rect(u, v, y, rough): x0, z0 = drift_frame(y); uu = min(max(u * DRIFT['width'], 0.0), DRIFT['width']); return np.array([float(x0) + uu, y, float(z0) + v * float(drift_top(uu))])
uv_of = lambda ir, ic: (U_ROWS[ir], ic / (nc - 1))
border = [(ir, 0) for ir in range(nr)] + [(nr - 1, ic) for ic in range(1, nc)] + [(ir, nc - 1) for ir in range(nr - 2, -1, -1)] + [(0, ic) for ic in range(nc - 2, 0, -1)]
ring_ids = [[int(VID[rows[ir], cols[ic]]) for ir, ic in border]]; Vl = [v for v in V]
for d_ in DEPTHS:
    ids = []
    for ir, ic in border: u, v = uv_of(ir, ic); Vl.append(rect(u, v, portal_y + d_, 1.0 if d_ > 2 else 0.0)); ids.append(len(Vl) - 1)
    ring_ids.append(ids)
face = {}
for k, (ir, ic) in enumerate(border): face[(ir, ic)] = ring_ids[-1][k]
for ir in range(1, nr - 1):
    for ic in range(1, nc - 1): u, v = uv_of(ir, ic); p = rect(u, v, YEND, 0.0); Vl.append(p); face[(ir, ic)] = len(Vl) - 1
V = np.array(Vl); AT = []; AZ = []; nb = len(border)
for k in range(len(ring_ids) - 1):
    for i in range(nb): a, b, c, d = ring_ids[k][i], ring_ids[k][(i + 1) % nb], ring_ids[k + 1][(i + 1) % nb], ring_ids[k + 1][i]; AT += [(a, b, c), (a, c, d)]; AZ += ['drift'] * 2
for ir in range(nr - 1):
    for ic in range(nc - 1): a, b, c, d = face[(ir, ic)], face[(ir + 1, ic)], face[(ir + 1, ic + 1)], face[(ir, ic + 1)]; AT += [(a, b, c), (a, c, d)]; AZ += ['working-face'] * 2
AT = np.array(AT)                                                # (orientation is settled for the whole surface below)
TRI = np.vstack([TRI, AT]); ZONE = np.array(ZONE + AZ)
# ---------------------------------------------------------------- closed surface: every edge on exactly two triangles, one orientation for the whole surface
UE_ = {}
for f, t in enumerate(TRI):
    for i in range(3): e = (min(int(t[i]), int(t[(i + 1) % 3])), max(int(t[i]), int(t[(i + 1) % 3]))); UE_.setdefault(e, []).append(f)
bad = [(e, fs) for e, fs in UE_.items() if len(fs) != 2]
if bad:
    print('OPEN / NON-MANIFOLD EDGES', len(bad))
    for e, fs in bad[:12]: print('  ', e, len(fs), [str(ZONE[f]) for f in fs], V[e[0]].round(2).tolist(), V[e[1]].round(2).tolist())
    raise SystemExit(1)
TRI = fix_orientation(TRI, np.arange(len(TRI)) != int(np.argmax(V[TRI][:, :, 2].mean(1))))
vol = float(np.einsum('ij,ij->i', V[TRI[:, 0]], np.cross(V[TRI[:, 1]], V[TRI[:, 2]])).sum() / 6.0)
if vol < 0: TRI = TRI[:, [0, 2, 1]]; vol = -vol
EU = {}
for f, t in enumerate(TRI):
    for i in range(3): e = (int(t[i]), int(t[(i + 1) % 3])); EU[e] = EU.get(e, 0) + 1
assert all(v == 1 for v in EU.values()) and all((b, a) in EU for (a, b) in EU), 'the surface cannot be oriented consistently'
# ---------------------------------------------------------------- 5. slots and zones
P3 = V[TRI]; fn = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]); fa = np.linalg.norm(fn, axis=1) / 2; fn /= np.linalg.norm(fn, axis=1)[:, None]; cen = P3.mean(1); fz = floor_z(P3[..., 0], P3[..., 1]); onfloor = (np.abs(P3[..., 2] - fz) < 0.03).all(1) & (fn[:, 2] > 0.95) & floor_is_cut(P3[..., 0], P3[..., 1]).all(1)
riser = (np.abs(fn[:, 2]) < 0.35) & ((np.abs(np.abs(P3[..., 1]) - F['riserY']) < 0.2).all(1) | (np.abs(P3[..., 1] - F['northY']) < 0.2).all(1)) & (P3[..., 2].max(1) < F['north'] + 0.1)
# the only worked wall: the lower north wall from the drift eastwards to behind the crusher (it turns out of sight there)
inner = np.hypot(cen[:, 1] - YC, cen[:, 2] - ZC) < 260.0; cutwall = (ZONE == 'grid') & inner & (cen[:, 1] > 150.0) & (cen[:, 0] > -128.0) & (cen[:, 0] < 62.0) & (cen[:, 2] < 34.0) & (cen[:, 2] > F['bench'] - 0.5) & ~onfloor & (fn[:, 1] < -0.2)
ZONE = np.where(ZONE == 'grid', np.where(onfloor, np.where(np.abs(cen[:, 1]) < F['riserY'], 'flight-floor', np.where(cen[:, 2] > -3.0, 'north-bench', 'bench')), np.where(riser, 'riser', np.where(cutwall, 'north-cut-wall', 'natural'))), ZONE)
SLOT = np.where(ZONE == 'natural', 0, 1)
# ---------------------------------------------------------------- 6. corner normals (smooth inside 38 degrees), UV0, tangents
from collections import defaultdict
VF = defaultdict(list)
for f, t in enumerate(TRI):
    for v in t: VF[int(v)].append(f)
cos_t = math.cos(math.radians(28.0)); NRM = np.zeros((len(TRI), 3, 3))
for f, t in enumerate(TRI):
    for c, v in enumerate(t):
        fs = np.array(VF[int(v)]); m = (fn[fs] @ fn[f] > cos_t) & (SLOT[fs] == SLOT[f]); nn = (fn[fs[m]] * fa[fs[m], None]).sum(0); NRM[f, c] = nn / np.linalg.norm(nn)
UVM = {0: 1260.0, 1: 16.0}; UV = np.zeros((len(TRI), 3, 2))
for f in range(len(TRI)):
    ax = int(np.argmax(np.abs(fn[f]))); a, b = [(1, 2), (0, 2), (0, 1)][ax]; uv = P3[f][:, [a, b]] / UVM[int(SLOT[f])]
    if SLOT[f] == 1: uv = uv - np.floor(uv.min(0))
    UV[f] = uv
# ---------------------------------------------------------------- 7. FBX (raw frame: (y, x, z) cm), template = the installed mother rock
ue_cm = lambda p: np.asarray(p)[..., [1, 0, 2]] * 100.0; ue_d = lambda d: np.asarray(d)[..., [1, 0, 2]]
SRC = gp(CON['baselineMesh']['path']); doc = K.read(SRC); geom = lambda dd: [x for x in [nd for nd in dd['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
slots = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Material']; assert slots == ['MI_W13_RockMass', 'MI_W11_CutFace'], slots
RAWV = ue_cm(V); RT = TRI[:, [0, 2, 1]].copy(); RN = ue_d(NRM)[:, [0, 2, 1]]; RUV = UV[:, [0, 2, 1]]                 # the axis swap mirrors the mesh: reverse each triangle to keep it outward
rp = RAWV[RT]; chk = np.einsum('ij,ij->i', np.cross(rp[:, 1] - rp[:, 0], rp[:, 2] - rp[:, 0]), RN.sum(1)); assert (chk > 0).all()
def table(rows, dec):
    tab = {}; ix = []
    for r_ in np.asarray(rows).round(dec):
        key = tuple(float(x) + 0.0 for x in r_); ix.append(tab.setdefault(key, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
NT, NI = table(RN.reshape(-1, 3), 6); UT, UI = table(RUV.reshape(-1, 2), 7)
e1 = rp[:, 1] - rp[:, 0]; e2 = rp[:, 2] - rp[:, 0]; d1 = RUV[:, 1] - RUV[:, 0]; d2 = RUV[:, 2] - RUV[:, 0]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(np.abs(det) < 1e-20, 1e-20, det)
Tt = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; Bt = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]; Tc = np.repeat(Tt[:, None], 3, 1); Tc = Tc - (Tc * RN).sum(-1, keepdims=True) * RN; tl = np.linalg.norm(Tc, axis=-1, keepdims=True)
Tc = np.where(tl > 1e-9, Tc / np.maximum(tl, 1e-30), np.cross(RN, np.array([0.0, 0.0, 1.0]))); sg = np.sign((np.cross(RN, Tc) * np.repeat(Bt[:, None], 3, 1)).sum(-1)); sg[sg == 0] = 1; Bc = np.cross(RN, Tc) * sg[..., None]
pvi = RT.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1; seen = set(); edges = []
for f in range(len(RT)):
    for i in range(3):
        e = (int(RT[f, i]), int(RT[f, (i + 1) % 3])); e = (min(e), max(e))
        if e not in seen: seen.add(e); edges.append(3 * f + i)
new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g = geom(new); put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
put(g.one('Vertices'), 'd', RAWV); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', np.array(edges, np.int32)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', NT); put(ln.one('NormalsIndex'), 'i', NI)
lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', UT); put(lu.one('UVIndex'), 'i', UI); put(g.one('LayerElementTangent').one('Tangents'), 'd', Tc); put(g.one('LayerElementBinormal').one('Binormals'), 'd', Bc)
put(g.one('LayerElementMaterial').one('Materials'), 'i', SLOT.astype(np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.ones(len(RT), np.int32))
FBXO = os.path.join(OUT, 'fbx', 'SM_W14_MotherRock.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
np.savez_compressed(os.path.join(OUT, 'data', 'mesh.npz'), v=V, tri=TRI, slot=SLOT, zone=ZONE, nrm=NRM, uv=UV)
zc = {z: int((ZONE == z).sum()) for z in sorted(set(ZONE.tolist()))}; lo, hi = V.min(0), V.max(0)
REP = {'task': 'MAIN613', 'template': {'path': CON['baselineMesh']['path'], 'sha256': CON['baselineMesh']['sha256']}, 'candidate': {'fbx': 'fbx/SM_W14_MotherRock.fbx', 'sha256': sha(FBXO)}, 'unit': 'FBX centimetres; raw (y, x, z) of the site frame as the installed mesh', 'slots': slots,
       'triangles': int(len(TRI)), 'vertices': int(len(V)), 'trianglesByZone': zc, 'trianglesBySlot': {slots[0]: int((SLOT == 0).sum()), slots[1]: int((SLOT == 1).sum())}, 'boundsM': [lo.round(2).tolist(), hi.round(2).tolist()], 'dimensionsM': (hi - lo).round(2).tolist(), 'greyboxDimensionsM': CON['design']['dimensionsMetres'],
       'volumeM3': round(vol, 0), 'grid': {'rings': S_RINGS, 'columns': P, 'riserColumnPairs': PAIRS, 'driftColumns': J_AD, 'driftRings': [SA, SB]}, 'floorLevelsM': FLOOR,
       'northDrift': {'operand': 'RockStation613/north-drift-cutter-metres.obj (20240fea...)', 'cutterM': DRIFT, 'entersThisRockAtYM': round(portal_y, 2), 'workingFaceYM': YEND, 'lengthInsideThisRockM': round(YEND - portal_y, 2), 'jambsAtTheWallXM': [round(x, 2) for x in JAMB],
                      'note': 'south of this wall the cutter runs through the old RockMain (row 007), which engineering cuts with the same operand; the superseded central blind adit is not built'},
       'closed': True, 'orientationUndecidedByProbe': int(both.sum()), 'minTriangleAreaM2': float('%.3g' % fa.min()), 'uv0': {'naturalMetresPerUnit': 1260.0, 'cutMetresPerUnit': 16.0, 'projection': 'box (dominant axis of the face normal)', 'range': [UV.reshape(-1, 2).min(0).round(3).tolist(), UV.reshape(-1, 2).max(0).round(3).tolist()]}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('G1_BUILD', REP['candidate']['sha256'][:12], 'tris', len(TRI), 'verts', len(V), 'dims', REP['dimensionsM'], 'box', REP['boundsM'], 'zones', zc, 'cols', P, 'adit rings', SA, SB, 'portal y', round(portal_y, 1), 'undecided', int(both.sum()), 'min area', REP['minTriangleAreaM2'])
