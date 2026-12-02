# TL26 lobby lockers study (Claude): camera search. Same camera for now / A / B.
#   full   standing eye (162 cm) on or beside the R3 walk from the rest cabin door toward the duty station, hfov 70
#   close  oblique side close-up (eye 120..150 cm), hfov 50
# Groups per version (locker pieces only; now = the old box):
#   front  faces with normal y > 0.7 (door fronts, end panel fronts, top lip)
#   aft    outer face of the aft end panel (x 190, normal -x);  fore  outer face of the fore end panel (x 320, normal +x)
# A sample (8 cm grid, lifted 0.05) counts when in frame, seen at cos >= 0.2 (not grazing) and first hit from the eye.
# score = min over now / A / B of min(front share, max(aft share, fore share)). Eyes stand 12 cm clear of every collision box.
# Usage: python -B ll_cams.py <now pieces.npz> <A pieces.npz> <B pieces.npz> <collision-proposal.json> <out json>
import sys, os, json, itertools
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
NOW, VA, VB, COLL, OUT = sys.argv[1:6]; CB = json.load(open(COLL, encoding='utf-8'))
ROOM = (np.array([60.0, -475.0, -5.0]), np.array([560.0, -60.0, 245.0]))
class Scene:
    def __init__(s, path, ver):
        P = B.Pieces(path); T, own = P.tris(np.ones(len(P.n), bool)); m = np.all(T.max(1) >= ROOM[0], 1) & np.all(T.min(1) <= ROOM[1], 1)
        s.T, s.pc = T[m], P.piece[own[m]].astype(str); s.e1 = s.T[:, 1] - s.T[:, 0]; s.e2 = s.T[:, 2] - s.T[:, 0]
        s.mine = (s.pc == 'lobby_lockers') if ver == 'now' else np.char.startswith(s.pc, 'lobby_')
        s.S = {g: ([], []) for g in ('front', 'aft', 'fore')}
        for i in np.flatnonzero(s.mine):
            t = s.T[i]; n = np.cross(t[1] - t[0], t[2] - t[0]); L = np.linalg.norm(n)
            if L < 1e-9: continue
            n = n / L; c = t.mean(0)
            if n[1] > 0.7: g = 'front'
            elif n[0] < -0.7 and c[0] < 190.5 and (ver == 'now' or s.pc[i] == 'lobby_lockers_end'): g = 'aft'
            elif n[0] > 0.7 and c[0] > 319.5 and (ver == 'now' or s.pc[i] == 'lobby_lockers_end'): g = 'fore'
            else: continue
            mm = max(2, int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0])) / 8.0) + 1)
            for a in range(mm + 1):
                for b in range(mm + 1 - a):
                    u, v = (a + 1 / 3) / (mm + 1), (b + 1 / 3) / (mm + 1)
                    if u + v < 1: s.S[g][0].append(t[0] + u * (t[1] - t[0]) + v * (t[2] - t[0])); s.S[g][1].append(n)
        s.S = {g: (np.array(a), np.array(b)) for g, (a, b) in s.S.items()}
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
        for g, (Pn, Nn) in s.S.items():
            if not len(Pn): res[g] = {'samples': 0, 'visible': 0, 'share': 0.0, 'occluders': {}}; continue
            Q = Pn + 0.05 * Nn; V = Q - e; zc = V @ f; Ln = np.linalg.norm(V, axis=1); face = -(V * Nn).sum(1) / Ln >= 0.2
            with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tvv
            inf = (zc > 0) & face & (np.abs(xc) <= 1) & (np.abs(yc) <= 1); idx = np.flatnonzero(inf); vis = 0; occ = {}
            if len(idx):
                k, tm, L = s.first_hits(e, Q[idx]); own = s.mine[np.maximum(k, 0)] & (k >= 0)
                okv = (k < 0) | (tm >= L - 0.1) | own; vis = int(okv.sum())
                for kk in k[~okv]: occ[s.pc[kk]] = occ.get(s.pc[kk], 0) + 1
            res[g] = {'samples': len(Pn), 'visible': vis, 'share': round(vis / len(Pn), 3), 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:4])}
        return res
BOX = [b for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[k]]
def free(p):
    for b in BOX:
        d = np.maximum(np.maximum(np.array(b['min']) - p, p - np.array(b['max'])), 0)
        if np.linalg.norm(d) < 12.0: return False
    return True
SC = {v: Scene(p, v) for v, p in (('now', NOW), ('A', VA), ('B', VB))}
print('samples', {v: {g: len(s.S[g][0]) for g in s.S} for v, s in SC.items()}, flush=True)
def score(a): return round(min(min(a[v]['front']['share'], max(a[v]['aft']['share'], a[v]['fore']['share'])) for v in ('now', 'A', 'B')), 3)
def search(grid, tgts, hf, tag):
    res = []
    for x, y, z, ti in itertools.product(*grid, range(len(tgts))):
        p = np.array([x, y, z])
        if not free(p): continue
        a = {'eye': [x, y, z], 'target': tgts[ti], 'hfov': hf}
        for v in ('now', 'A', 'B'): a[v] = SC[v].rate(p, tgts[ti], hf)
        a['score'] = score(a); f = np.array(tgts[ti]) - p; a['lookForward'] = round(float(f[0] / np.linalg.norm(f[:2])), 3); res.append(a)
    res.sort(key=lambda a: -a['score'])
    for a in res[:8]: print(tag, a['eye'], a['target'], a['score'], a['lookForward'], {v: (a[v]['front']['share'], a[v]['aft']['share'], a[v]['fore']['share']) for v in ('now', 'A', 'B')}, a['B']['front']['occluders'], flush=True)
    fwd = [a for a in res if a['lookForward'] > 0.0]
    for a in fwd[:5]: print(tag + '_fwd', a['eye'], a['target'], a['score'], a['lookForward'], {v: (a[v]['front']['share'], a[v]['aft']['share'], a[v]['fore']['share']) for v in ('now', 'A', 'B')}, flush=True)
    return res
FULL = search((list(np.arange(130.0, 451.0, 20.0)), [-255.0, -270.0, -285.0, -300.0, -320.0, -340.0], [162.0]), [[255.0, -424.0, 80.0], [240.0, -420.0, 90.0], [275.0, -420.0, 90.0]], 70, 'F')
CLOSE = search(([180.0, 200.0, 330.0, 345.0, 360.0, 375.0, 390.0], [-330.0, -345.0, -360.0, -375.0], [120.0, 135.0, 150.0]), [[300.0, -418.0, 85.0], [285.0, -418.0, 90.0], [210.0, -418.0, 90.0]], 50, 'C')
json.dump({'full': {'tested': len(FULL), 'top': FULL[:12], 'fwd': [a for a in FULL if a['lookForward'] > 0][:12]}, 'close': {'tested': len(CLOSE), 'top': CLOSE[:12]}},
          open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
