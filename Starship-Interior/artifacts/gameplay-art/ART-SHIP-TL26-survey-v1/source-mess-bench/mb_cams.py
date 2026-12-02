# TL26 mess bench study (Claude): the low table-edge oblique. Candidate eyes at the aft end of the table (crouched / seated heights) look along the bench;
# each is rated on now, A and B with the same camera:
#   seat   cushion top faces (normal z > 0.7) of the bench
#   root   mounting roots: A the end cheeks and the shell below z 14 (toe recess, deck joint); B the wall plates, bolts and brackets; now the bench box below z 14
# score = min over A and B of min(seat share, root share). A sample (8 cm grid, lifted 0.05) counts when in frame, facing the eye and first hit from the eye.
# Eyes must stand 12 cm clear of every collision box (furniture, bulkheads, hull) and inside the duty room.
# Usage: python -B mb_cams.py <now pieces.npz> <A pieces.npz> <B pieces.npz> <collision-proposal.json> <out json>
import sys, os, json, itertools
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
NOW, VA, VB, COLL, OUT = sys.argv[1:6]; CB = json.load(open(COLL, encoding='utf-8'))
ROOM = (np.array([160.0, -475.0, -5.0]), np.array([700.0, -60.0, 245.0]))
def groups(pc, P, ver):
    if ver == 'now':
        b = pc == 'mess_bench'; return {'seat': b, 'root': b & (P[:, 2] < 14.0)}
    seat = pc == 'mess_bench_cushion_rnd'
    if ver == 'A': root = (pc == 'mess_bench_shell_end') | ((pc == 'mess_bench_shell_rnd') & (P[:, 2] < 14.0))
    else: root = np.isin(pc, ['mess_bench_wall_plate', 'mess_bench_bolt_rnd', 'mess_bench_bracket'])
    return {'seat': seat, 'root': root}
class Scene:
    def __init__(s, path, ver):
        P = B.Pieces(path); T, own = P.tris(np.ones(len(P.n), bool)); m = np.all(T.max(1) >= ROOM[0], 1) & np.all(T.min(1) <= ROOM[1], 1)
        s.T, s.pc = T[m], P.piece[own[m]]; s.e1 = s.T[:, 1] - s.T[:, 0]; s.e2 = s.T[:, 2] - s.T[:, 0]; s.bench = np.char.startswith(s.pc.astype(str), 'mess_bench')
        s.S = {}
        for g in ('seat', 'root'):
            Ps, Ns, own2 = [], [], []
            for i in np.flatnonzero(s.bench):
                t = s.T[i]; n = np.cross(t[1] - t[0], t[2] - t[0]); L = np.linalg.norm(n)
                if L < 1e-9: continue
                n = n / L
                if g == 'seat' and n[2] < 0.7: continue
                mm = max(2, int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0])) / 8.0) + 1)
                for a in range(mm + 1):
                    for b in range(mm + 1 - a):
                        u, v = (a + 1 / 3) / (mm + 1), (b + 1 / 3) / (mm + 1)
                        if u + v < 1: Ps.append(t[0] + u * (t[1] - t[0]) + v * (t[2] - t[0])); Ns.append(n); own2.append(i)
            Ps, Ns, own2 = np.array(Ps), np.array(Ns), np.array(own2); keep = groups(s.pc[own2], Ps, ver)[g]; s.S[g] = (Ps[keep], Ns[keep])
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
            Q = Pn + 0.05 * Nn; V = Q - e; zc = V @ f; face = (V * Nn).sum(1) < 0
            with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tvv
            inf = (zc > 0) & face & (np.abs(xc) <= 1) & (np.abs(yc) <= 1); idx = np.flatnonzero(inf); vis = 0; occ = {}
            if len(idx):
                k, tm, L = s.first_hits(e, Q[idx]); own = s.bench[np.maximum(k, 0)] & (k >= 0)
                okv = (k < 0) | (tm >= L - 0.1) | own; vis = int(okv.sum())
                for kk in k[~okv]: occ[s.pc[kk]] = occ.get(s.pc[kk], 0) + 1
            res[g] = {'samples': len(Pn), 'inFrame': int(inf.sum()), 'visible': vis, 'share': round(vis / max(len(Pn), 1), 3), 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:4])}
        return res
BOX = [b for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[k]]
def free(p):
    for b in BOX:
        d = np.maximum(np.maximum(np.array(b['min']) - p, p - np.array(b['max'])), 0)
        if np.linalg.norm(d) < 12.0: return False
    return ROOM[0][0] < p[0] < ROOM[1][0]
SC = {v: Scene(p, v) for v, p in (('now', NOW), ('A', VA), ('B', VB))}
print('samples', {v: {g: len(s.S[g][0]) for g in s.S} for v, s in SC.items()}, flush=True)
TGTS = [[475.0, -432.0, 30.0], [460.0, -428.0, 26.0]]; HF = 60
res = []
for x, y, z, ti in itertools.product([350.0, 375.0, 400.0, 420.0], [-330.0, -350.0, -370.0, -390.0], [70.0, 85.0, 100.0], range(len(TGTS))):
    p = np.array([x, y, z])
    if not free(p): continue
    a = {'eye': [x, y, z], 'target': TGTS[ti], 'hfov': HF}
    for v in ('A', 'B'): a[v] = SC[v].rate(p, TGTS[ti], HF)
    a['score'] = round(min(min(a[v]['seat']['share'], a[v]['root']['share']) for v in ('A', 'B')), 3); res.append(a)
res.sort(key=lambda a: -a['score'])
for a in res[:6]:
    a['now'] = SC['now'].rate(np.array(a['eye']), a['target'], HF)
    print('E', a['eye'], a['target'], a['score'], {v: (a[v]['seat']['share'], a[v]['root']['share']) for v in ('now', 'A', 'B')}, {v: a[v]['root']['occluders'] for v in ('A', 'B')}, flush=True)
json.dump({'tested': len(res), 'hfov': HF, 'top': res[:12]}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
