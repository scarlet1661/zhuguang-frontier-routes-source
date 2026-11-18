# ART-WORLD-14 candidate-berth-workface-p0 (Claude, MAIN624 + MAIN625, contract ART-WORLD-14-berth-workface-main624.json): geometry of the carve.
# Work domain = the 26 bench faces the engineering selected inside the cyan box of the berth view (workface-source.json). Inside it the surface is
# a height field along the berth camera's view direction w (every domain face looks at the camera). Each cutter is a convex pocket given by its
# walls (point, outward surface normal facing the camera, slot); along a ray the pocket ends at the nearest wall: D(s, t) = min over the walls.
# New depth H = max(old, D_1, D_2, ...): material is only taken away, every wall is a flat face and every crease is exact.
# The chart is split per old triangle into cells with one active function; the edges of cut cells where the active function changes (creases)
# + the old edges + the domain perimeter make a planar straight-line graph; its faces are ear-clipped. The perimeter keeps its vertices and edges.
# Usage: python e1_carve.py <out dir>     (writes <out>/data/carve.npz + carve.json)
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; EV = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence'); OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
jl = lambda p: json.load(open(p, encoding='utf-8-sig')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
OBJ = os.path.join(EV, 'Transfer622', 'clear', 'NorthMouth.obj'); assert sha(OBJ).startswith('402e010a4aab')
WSP = os.path.join(EV, 'Mouth624', 'workface-source.json'); assert sha(WSP).startswith('da591e7c63d8')
V = []; F = []
for l in open(OBJ):
    p = l.split()
    if p and p[0] == 'v': V.append([float(x) for x in p[1:4]])
    if p and p[0] == 'f': F.append([int(x.split('/')[0]) - 1 for x in p[1:]])
V = np.array(V); F = np.array(F); DOM = sorted(f['faceInClearBlockout'] for f in jl(WSP)['faces'])
CAMJ = os.path.join(EV, 'Rim621', 'comparison.json'); cam = jl(CAMJ)['cameras']['berth-wide']; fw, rt, up = [np.array(x, float) for x in cam['basis']]; w = fw / np.linalg.norm(fw)
assert np.linalg.norm(np.cross(rt, up) - w) < 1e-6                       # (rt, up) chart: counter-clockwise in the chart = normal along +w (into the rock)
chart = lambda p: np.array([p @ rt, p @ up]); depth = lambda p: p @ w
# ---------------------------------------------------------------- cutters (site metres; surface normals point out of the rock, towards the camera)
def nz(v): v = np.array(v, float); return v / np.linalg.norm(v)
def wall(p, n): n = nz(n); assert n @ w < -0.05, ('wall does not face the camera', p, n); return (np.array(p, float), n)
CUT = []
# MAIN625 notch (one version): a gap cut through the neat bench edges behind the red tank cap, as flat folded faces. Each wall carries its slot.
# Seen from the berth camera (looking north-west) a wall facing east is visible and a wall facing west is not: the visible side walls of the gap
# are its west ends, made as natural slopes (the rock shoulder, slot 0); its east ends are grazing walls. Floors are level and stay visible (bench base).
def W(p, n, slot): p_, n_ = wall(p, n); return (p_, n_, slot)
def cutter(name, kind, walls): CUT.append({'name': name, 'kind': kind, 'walls': [(p, n) for p, n, s in walls], 'wslot': [s for p, n, s in walls]})
def grazing(p, base=(-1.0, 0.0, 0.0)):
    """east end of a gap: a west-facing plane turned towards the camera only until it faces it (n . w = -0.08), so it runs almost along the
    view rays and does not limit the depth of the gap further west"""
    for a_ in np.arange(0.0, 6.0, 0.002):
        n = nz(np.array(base, float) - a_ * w)
        if n @ w < -0.08: return W(p, n, 1)
    raise AssertionError(p)
JOG = nz([11.0, 15.0, 0.0]); JOGN = nz([JOG[1], -JOG[0], 0.0])
cutter('notch-lower-west', 'flat cut + rock shoulder', [W([-190.0, 123.0, 0.0], [0, -1, 0], 1), W([0, 0, -0.5], [0, 0, 1], 1),
       W([-195.2, 103.0, 6.0], [0.58, -0.32, 0.75], 0), W([-192.0, 114.0, -0.5], [0.88, 0.08, 0.47], 0), grazing([-178.6, 104.0, 0.0])])
cutter('notch-lower-jog', 'flat cut', [W(np.array([-180.0, 104.0, 0.0]) - 12.0 * JOGN, JOGN, 1), W([0, 0, 0.6], [0, 0, 1], 1), W([-179.4, 104.8, 0.0], nz(JOG + 1.1 * JOGN), 1), grazing([-170.2, 117.6, 0.0], -JOG)])
cutter('notch-lower-east', 'flat cut', [W([-160.0, 134.0, 0.0], [0, -1, 0], 1), W([0, 0, 1.7], [0, 0, 1], 1), W([-167.2, 119.0, 0.0], nz([1.0, -0.55, 0.0]), 1), grazing([-152.0, 118.4, 0.0])])
cutter('notch-upper', 'flat cut + rock shoulder', [W([-189.0, 138.0, 0.0], [0, -1, 0], 1), W([0, 0, 9.5], [0, 0, 1], 1),
       W([-196.0, 129.0, 19.0], [0.70, -0.22, 0.68], 0), W([-193.6, 128.0, 13.0], [0.50, -0.58, 0.64], 0), grazing([-183.6, 127.0, 19.0])])
# ---------------------------------------------------------------- functions on the chart: h = a s + b t + c
def plane_fn(p0, n):
    a = -(n @ rt) / (n @ w); b = -(n @ up) / (n @ w); c = (n @ p0) / (n @ w); return np.array([a, b, c])
for cu in CUT: cu['fns'] = [plane_fn(p, n) for p, n in cu['walls']]
S2 = np.array([chart(v) for v in V]); H0 = np.array([depth(v) for v in V])
def tri_fn(f):
    A = np.c_[S2[F[f]], np.ones(3)]; return np.linalg.solve(A, H0[F[f]])
ev = lambda fn, q: fn[0] * q[..., 0] + fn[1] * q[..., 1] + fn[2]
def G(cu, q): return np.min([ev(fn, q) for fn in cu['fns']], axis=0)
# ---------------------------------------------------------------- per triangle: convex cells with one active function
def area(poly): poly = np.array(poly); return 0.5 * float(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]))
def clip(poly, fa, fb):
    """part of convex polygon where fa >= fb (fa, fb linear)"""
    out = []; n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]; dp, dq = ev(fa, p) - ev(fb, p), ev(fa, q) - ev(fb, q)
        if dp >= 0: out.append(p)
        if (dp >= 0) != (dq >= 0): t = dp / (dp - dq); out.append(p + t * (q - p))
    return out if len(out) >= 3 and abs(area(out)) > 1e-9 else None
CELLS = []                                                                # (triangle, polygon, tag) ; tag ('old' | 'cut', cutter, wall, fn)
for f in DOM:
    fo = tri_fn(f); pieces = [([S2[v] for v in F[f]], ('old', -1, -1, fo))]
    for ci, cu in enumerate(CUT):
        nxt = []
        for poly, tag in pieces:
            cur = tag[3]; act = poly
            for fn in cu['fns']:                                          # region where this cutter beats the current function: all walls above it
                act = clip(act, fn, cur) if act else None
            if not act: nxt.append((poly, tag)); continue
            for k, fn in enumerate(cu['fns']):                            # cells where wall k is the cutter's minimum and above the current surface
                cell = poly
                for j, g in enumerate(cu['fns']):
                    if j != k and cell: cell = clip(cell, g, fn)
                if cell: cell = clip(cell, fn, cur)
                if cell: nxt.append((cell, ('cut', ci, k, fn)))
            rest = [poly]                                                 # the rest (cutter below the current surface), as convex pieces
            for fn in cu['fns']:
                new = []
                for r in rest:
                    a_ = clip(r, cur, fn)
                    if a_: nxt.append((a_, tag))
                    b_ = clip(r, fn, cur)
                    if b_: new.append(b_)
                rest = new
        pieces = nxt
    for poly, tag in pieces: CELLS.append((f, [np.array(p) for p in poly], tag))
print('cells', len(CELLS), 'cut cells', sum(1 for c in CELLS if c[2][0] == 'cut'))
def H_at(q, f):
    h = ev(tri_fn(f), q)
    for cu in CUT: h = max(h, float(G(cu, q)))
    return h
def tag_at(q, f):
    best = ('old', -1, -1); h = ev(tri_fn(f), q)
    for ci, cu in enumerate(CUT):
        vals = [ev(fn, q) for fn in cu['fns']]; k = int(np.argmin(vals))
        if vals[k] > h + 1e-9: h = vals[k]; best = ('cut', ci, k)
    return best
# perimeter must stay untouched: every cutter stays below the old surface all along the perimeter, with a margin
ed = {}
for f, t in enumerate(F):
    for q in range(3): ed.setdefault(tuple(sorted((int(t[q]), int(t[(q + 1) % 3])))), []).append(f)
BND = [e for e, fs in ed.items() if (fs[0] in DOM) != (fs[1] in DOM)]
worst = -1e9; viol = []
for ci, cu in enumerate(CUT):
    for a, b in BND:
        f = [x for x in ed[(a, b)] if x in DOM][0]; m = max(float(G(cu, S2[a] + t_ * (S2[b] - S2[a]))) - ev(tri_fn(f), S2[a] + t_ * (S2[b] - S2[a])) for t_ in np.linspace(0, 1, 41)); worst = max(worst, m)
        if m > -0.25: viol.append((cu['name'], V[a].round(1).tolist(), V[b].round(1).tolist(), round(m, 2)))
if viol:
    for v_ in viol: print('   perimeter reached:', v_)
    sys.exit(1)
print('perimeter margin %.2f m' % -worst)
# ---------------------------------------------------------------- constraint segments: perimeter, old interior edges, creases
SEG = [(S2[a], S2[b]) for a, b in BND]
for (a, b), fs in ed.items():
    if fs[0] in DOM and fs[1] in DOM: SEG.append((S2[a], S2[b]))
def on_tri_edge(p, q, f):
    for i in range(3):
        a, b = S2[F[f][i]], S2[F[f][(i + 1) % 3]]; d = b - a; L = np.linalg.norm(d); nrm = np.array([-d[1], d[0]]) / L
        if abs((p - a) @ nrm) < 1e-7 and abs((q - a) @ nrm) < 1e-7: return True
    return False
for f, poly, tag in CELLS:
    if tag[0] != 'cut': continue                                          # every crease borders a cut cell; edges of untouched cells are not creases
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]; m = (p + q) / 2; d = q - p; L = np.linalg.norm(d)
        if L < 1e-7 or on_tri_edge(p, q, f): continue                      # old edges are added once, on their own
        nrm = np.array([-d[1], d[0]]) / L; ta, tb = tag_at(m + nrm * 1e-4, f), tag_at(m - nrm * 1e-4, f)
        if ta != tb: SEG.append((p, q))
# ---------------------------------------------------------------- planar arrangement
KEY = 1e6; PTS = []; PID = {}
def pid(p):
    k = (round(p[0] * KEY), round(p[1] * KEY))
    for dk in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        kk = (k[0] + dk[0], k[1] + dk[1])
        if kk in PID: return PID[kk]
    PID[k] = len(PTS); PTS.append(np.array(p, float)); return PID[k]
for v in sorted({v for f in DOM for v in F[f]}): pid(S2[v])                 # original vertices first (exact)
segs = []
for p, q in SEG:
    a, b = pid(p), pid(q)
    if a != b: segs.append((a, b))
def inter(p1, p2, p3, p4):
    d1, d2 = p2 - p1, p4 - p3; den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-14: return None
    t = ((p3[0] - p1[0]) * d2[1] - (p3[1] - p1[1]) * d2[0]) / den; u = ((p3[0] - p1[0]) * d1[1] - (p3[1] - p1[1]) * d1[0]) / den
    if 1e-9 < t < 1 - 1e-9 and 1e-9 < u < 1 - 1e-9: return p1 + t * d1
    return None
changed = True
while changed:
    changed = False; segs = list({tuple(sorted(s)) for s in segs if s[0] != s[1]})
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            a, b = segs[i]; c, d = segs[j]
            if len({a, b, c, d}) < 4: continue
            x = inter(PTS[a], PTS[b], PTS[c], PTS[d])
            if x is not None:
                k = pid(x); segs[i] = (a, k); segs[j] = (c, k); segs += [(k, b), (k, d)]; changed = True; break
        if changed: break
    if changed: continue
    for i in range(len(segs)):                                                # vertices lying on a segment split it
        a, b = segs[i]; pa, pb = PTS[a], PTS[b]; d = pb - pa; L2 = d @ d
        for k in range(len(PTS)):
            if k in (a, b): continue
            t = ((PTS[k] - pa) @ d) / L2
            if 1e-9 < t < 1 - 1e-9 and np.linalg.norm(pa + t * d - PTS[k]) < 2e-6:
                segs[i] = (a, k); segs.append((k, b)); changed = True; break
        if changed: break
segs = sorted({tuple(sorted(s)) for s in segs})
par = list(range(len(PTS)))
def fnd(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for a, b in segs: par[fnd(a)] = fnd(b)
used = sorted({v for s in segs for v in s}); comps = {fnd(v) for v in used}; assert len(comps) == 1, ('isolated crease components', len(comps))
out = {}
for a, b in segs: out.setdefault(a, []).append(b); out.setdefault(b, []).append(a)
ang = lambda a, b: math.atan2(PTS[b][1] - PTS[a][1], PTS[b][0] - PTS[a][0])
for a in out: out[a].sort(key=lambda b: ang(a, b))
seen = set(); FACES = []
for a0, b0 in [(a, b) for a, b in segs] + [(b, a) for a, b in segs]:
    if (a0, b0) in seen: continue
    loop = []; a, b = a0, b0
    while (a, b) not in seen:
        seen.add((a, b)); loop.append(a); lst = out[b]; i = lst.index(a); c = lst[(i - 1) % len(lst)]; a, b = b, c      # face on the left
    if area([PTS[v] for v in loop]) > 1e-9: FACES.append(loop)
def in_dom(q):
    for f in DOM:
        A_ = S2[F[f]]; s1 = (A_[1][0] - A_[0][0]) * (q[1] - A_[0][1]) - (A_[1][1] - A_[0][1]) * (q[0] - A_[0][0]); s2 = (A_[2][0] - A_[1][0]) * (q[1] - A_[1][1]) - (A_[2][1] - A_[1][1]) * (q[0] - A_[1][0]); s3 = (A_[0][0] - A_[2][0]) * (q[1] - A_[2][1]) - (A_[0][1] - A_[2][1]) * (q[0] - A_[2][0])
        if (s1 >= -1e-9 and s2 >= -1e-9 and s3 >= -1e-9) or (s1 <= 1e-9 and s2 <= 1e-9 and s3 <= 1e-9): return f
    return None
def ear_clip(loop):
    idx = list(loop); tris = []; guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; n = len(idx); done = False
        for i in range(n):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % n]; A_, B_, C_ = PTS[a], PTS[b], PTS[c]
            cr = (B_[0] - A_[0]) * (C_[1] - A_[1]) - (B_[1] - A_[1]) * (C_[0] - A_[0])
            if cr <= 1e-10: continue
            ok = True
            for k in idx:
                if k in (a, b, c): continue
                P_ = PTS[k]; d1 = (B_[0] - A_[0]) * (P_[1] - A_[1]) - (B_[1] - A_[1]) * (P_[0] - A_[0]); d2 = (C_[0] - B_[0]) * (P_[1] - B_[1]) - (C_[1] - B_[1]) * (P_[0] - B_[0]); d3 = (A_[0] - C_[0]) * (P_[1] - C_[1]) - (A_[1] - C_[1]) * (P_[0] - C_[0])
                if d1 >= -1e-10 and d2 >= -1e-10 and d3 >= -1e-10: ok = False; break
            if ok: tris.append((a, b, c)); del idx[i]; done = True; break
        assert done, 'ear clipping stuck'
    tris.append(tuple(idx)); return tris
TRI2 = []
for loop in FACES:
    for t in ear_clip(loop):
        c = np.mean([PTS[v] for v in t], 0); f = in_dom(c)
        if f is not None: TRI2.append((t, f))
# ---------------------------------------------------------------- back to 3D
ORIG = {}
for v in sorted({v for f in DOM for v in F[f]}): ORIG[pid(S2[v])] = int(v)
P3 = {}
for t, f in TRI2:
    for k in t:
        if k in P3: continue
        q = PTS[k]; fo = in_dom(q); h = H_at(q, fo if fo is not None else f)
        if k in ORIG and abs(h - H0[ORIG[k]]) < 1e-9: P3[k] = V[ORIG[k]].copy()
        else: P3[k] = q[0] * rt + q[1] * up + h * w
OUTT = []
for t, f in TRI2:
    c = np.mean([PTS[v] for v in t], 0); tg = tag_at(c, f); a, b, cc = (P3[k] for k in t); n = np.cross(b - a, cc - a)
    tt = t if n @ w < 0 else (t[0], t[2], t[1]); n = n if n @ w < 0 else -n
    slot = 1 if tg[0] == 'old' else CUT[tg[1]]['wslot'][tg[2]]
    OUTT.append({'chart': [int(x) for x in tt], 'face': int(f), 'tag': [tg[0], int(tg[1]), int(tg[2])], 'slot': int(slot), 'area': float(np.linalg.norm(n) / 2), 'cutter': None if tg[0] == 'old' else CUT[tg[1]]['name'], 'wall': int(tg[2])})
moved = [ORIG[k] for k in ORIG if k in P3 and np.linalg.norm(P3[k] - V[ORIG[k]]) > 1e-9]
keys = sorted(P3); np.savez_compressed(os.path.join(OUT, 'data', 'carve.npz'), keys=np.array(keys), pts=np.array([P3[k] for k in keys]), orig=np.array([ORIG.get(k, -1) for k in keys]))
REP = {'domainFaces': DOM, 'perimeterEdges': [list(map(int, e)) for e in BND], 'perimeterMarginM': round(-worst, 3),
       'cutters': [{'name': cu['name'], 'kind': cu['kind'], 'walls': [{'point': p.round(3).tolist(), 'normal': n.round(4).tolist(), 'slot': s} for (p, n), s in zip(cu['walls'], cu['wslot'])]} for cu in CUT],
       'triangles': OUTT, 'newPoints': int(sum(1 for k in keys if k not in ORIG)), 'movedOriginalVertices': moved, 'chartBasis': {'s': rt.tolist(), 't': up.tolist(), 'w': w.tolist()}}
json.dump(REP, open(os.path.join(OUT, 'data', 'carve.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
from collections import Counter
print('E1_CARVE triangles', len(OUTT), 'by tag', Counter((o['cutter'] or 'old') for o in OUTT), 'slot0', sum(1 for o in OUTT if o['slot'] == 0), 'new points', REP['newPoints'], 'moved original vertices', moved, 'smallest area %.4f' % min(o['area'] for o in OUTT))
