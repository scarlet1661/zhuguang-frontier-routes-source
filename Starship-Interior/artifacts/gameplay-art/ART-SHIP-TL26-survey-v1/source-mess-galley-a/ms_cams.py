# TL26 mess table + galley study (Claude): which standing eyes see the mess table and the galley (counter + upper cabinet) together.
#   walk     standing eyes (162 cm) on a grid over the duty room floor where the R3 capsule (r 32, h 178) fits clear of every collision box of the current proposal
#            (bunks A boxes included); each looks at TGT, hfov 70, 16:9
#   score    min(table-top share, counter-top share) + 0.25 x upper cabinet share, rated on the current ship; the best eyes are rated again on versions A and B
# A sample (10 cm grid on every face of a group, lifted 0.05 cm) counts when it is in frame, faces the eye and the first hit from the eye is the group itself.
# Only triangles of the duty room box are ray-tested (the room is closed: nothing outside can stand between an eye and the furniture in it).
# Usage: python -B ms_cams.py <now pieces.npz> <A pieces.npz> <B pieces.npz> <collision-proposal.json> <out json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
NOW, VA, VB, COLL, OUT = sys.argv[1:6]; CB = json.load(open(COLL, encoding='utf-8'))
ROOM = (np.array([160.0, -475.0, -5.0]), np.array([700.0, -60.0, 245.0]))
def grp_now(pc):
    return {'table': pc in ('mess_table', 'mess_table_leg'), 'counter': pc == 'galley', 'upper': pc == 'galley_upper', 'bench': pc == 'mess_bench'}
def grp_new(pc):
    return {'table': pc.startswith('mess_') and pc != 'mess_bench', 'counter': pc.startswith('galley_') and not pc.startswith('galley_upper'), 'upper': pc.startswith('galley_upper'), 'bench': pc == 'mess_bench'}
class Scene:
    def __init__(s, path, gfun):
        P = B.Pieces(path); T, own = P.tris(np.ones(len(P.n), bool)); m = np.all(T.max(1) >= ROOM[0], 1) & np.all(T.min(1) <= ROOM[1], 1)
        s.T, s.pc = T[m], P.piece[own[m]]; s.gfun = gfun; s.G = {}
        e1 = s.T[:, 1] - s.T[:, 0]; e2 = s.T[:, 2] - s.T[:, 0]; s.e1, s.e2 = e1, e2
        cache = {}
        for g in ('table', 'counter', 'upper', 'bench'): s.G[g] = np.array([cache.setdefault(p, gfun(p))[g] for p in s.pc], bool)
        s.S = {}
        for g in ('table', 'counter', 'upper', 'bench'):
            for top in (False, True): s.S[(g, top)] = s.samples(s.G[g], top)
    def samples(s, mask, top, step=10.0):
        out, nr = [], []
        for t in s.T[mask]:
            n = np.cross(t[1] - t[0], t[2] - t[0]); L = np.linalg.norm(n)
            if L < 1e-9: continue
            n = n / L
            if top and n[2] < 0.7: continue
            m = max(2, int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0])) / step) + 1)
            for i in range(m + 1):
                for j in range(m + 1 - i):
                    u, v = (i + 1 / 3) / (m + 1), (j + 1 / 3) / (m + 1)
                    if u + v < 1: out.append(t[0] + u * (t[1] - t[0]) + v * (t[2] - t[0])); nr.append(n)
        return np.array(out).reshape(-1, 3), np.array(nr).reshape(-1, 3)
    def first_hits(s, e, Q):
        D = Q - e; L = np.linalg.norm(D, axis=1); D = D / L[:, None]; out = np.full(len(Q), -1); tmin = np.full(len(Q), np.inf); tv = e - s.T[:, 0]; qv = np.cross(tv, s.e1)
        for c in range(0, len(Q), 48):
            d = D[c:c + 48]; pv = np.cross(d[:, None, :], s.e2[None]); det = (s.e1[None] * pv).sum(2); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            u = (tv[None] * pv).sum(2) * inv; v = (d @ qv.T) * inv; t = (s.e2 * qv).sum(1)[None] * inv
            hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-4); tt = np.where(hit, t, np.inf); k = tt.argmin(1)
            out[c:c + 48] = np.where(np.isfinite(tt[np.arange(len(d)), k]), k, -1); tmin[c:c + 48] = tt[np.arange(len(d)), k]
        return out, tmin, L
    def rate(s, eye, tgt, hfov):
        e = np.array(eye, float); f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); th = np.tan(np.radians(hfov) / 2); tvv = th * 9 / 16
        res = {}
        for (g, top), (Pn, Nn) in s.S.items():
            key = g + ('Top' if top else '')
            if not len(Pn): res[key] = {'samples': 0, 'share': 0.0}; continue
            Q = Pn + 0.05 * Nn; V = Q - e; zc = V @ f; face = ((Q - e) * Nn).sum(1) < 0
            with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tvv
            inf = (zc > 0) & face & (np.abs(xc) <= 1) & (np.abs(yc) <= 1); idx = np.flatnonzero(inf); vis = 0; occ = {}
            if len(idx):
                k, tm, L = s.first_hits(e, Q[idx]); own = s.G[g][np.maximum(k, 0)]
                okv = (k < 0) | (tm >= L - 0.1) | own; vis = int(okv.sum())
                for kk in k[~okv]: occ[s.pc[kk]] = occ.get(s.pc[kk], 0) + 1
            res[key] = {'samples': len(Pn), 'inFrame': int(inf.sum()), 'visible': vis, 'share': round(vis / len(Pn), 3), 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:4])}
        return res
BOX = [b for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[k] if b['max'][2] > 1.0 and b['min'][2] < 178.0]
def clear(x, y):
    for b in BOX:
        dx = max(b['min'][0] - x, 0, x - b['max'][0]); dy = max(b['min'][1] - y, 0, y - b['max'][1])
        if dx * dx + dy * dy < 32.0 ** 2: return False
    return True
TGT = [565.0, -400.0, 80.0]; HF = 70
S0 = Scene(NOW, grp_now); print('room tris', len(S0.T), {k[0] + ('Top' if k[1] else ''): len(v[0]) for k, v in S0.S.items()}, flush=True)
walk = []
for x in np.arange(300.0, 660.0, 25.0):
    for y in np.arange(-340.0, -100.0, 20.0):
        if not clear(x, y): continue
        a = S0.rate([x, y, 162.0], TGT, HF); a.update({'eye': [float(x), float(y), 162.0]}); walk.append(a)
score = lambda a: min(a['tableTop']['share'], a['counterTop']['share']) + 0.25 * a['upper']['share']
for a in walk: a['score'] = round(score(a), 3)
walk.sort(key=lambda a: -a['score']); print('walk eyes', len(walk), flush=True)
SA, SB = Scene(VA, grp_new), Scene(VB, grp_new)
for a in walk[:8]:
    a['A'] = SA.rate(a['eye'], TGT, HF); a['B'] = SB.rate(a['eye'], TGT, HF)
    a['minScoreABnow'] = round(min(a['score'], score(a['A']), score(a['B'])), 3)
    print('W', a['eye'], a['score'], {k: a[k]['share'] for k in ('tableTop', 'counterTop', 'upper', 'table', 'counter')}, 'A', round(score(a['A']), 3), 'B', round(score(a['B']), 3), a['counterTop']['occluders'], a['tableTop']['occluders'], flush=True)
json.dump({'target': TGT, 'hfov': HF, 'eyeZ': 162.0, 'capsuleR': 32.0, 'walkTested': len(walk), 'walk': walk[:30]}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
