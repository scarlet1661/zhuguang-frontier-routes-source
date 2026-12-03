# TL26 rest cabin wash cell study (Claude): checks of versions A and B.
#   static    new faces against the rest of the ship: only the intended seats (into the starboard liner, bulkhead_machinery and the deck)
#   internal  crossings between new pieces: only the intended joints (INTENDED)
#   routes    every route of the layout (capsule r 32, h 178): margin to the new pieces, no worse than min(now, 3)
#   footprint the cell stays in its plan (x -196.1..-98, y >= -190, starboard no further than 0.31 into the liner) and below z 200; the stand pad is a floor plate
#   water     nozzle over the bowl (plan distance to the inner rim edge), clearance nozzle - rim, floor falls toward the drain (lowest floor point at the drain end),
#             drain inside the bowl, rim height
#   sight     from the full camera (R3 eye 110, -270, 162, hfov 70) and the close camera: visible share of the bowl floor, drain top, spout, valve and stand pad top
#             (2 cm grid, seen at cos >= 0.1, first hit = the group or the basin / drain around it)
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python -B wc_check.py <work dir (layout.json, A/, B/, wc_shots.json)> <base pieces.npz> <staging-p0 layout.json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, BASE, P0L = sys.argv[1:4]; LAY = K.jl(os.path.join(W, 'layout.json')); L0 = K.jl(P0L); SH = {s['name']: s for s in K.jl(os.path.join(W, 'wc_shots.json'))['shots']}
PT = 'SM_TL26_Interior_Crew'
INTENDED = {'A': [('wash_wall_front', 'wash_wall_rear'), ('wash_kick', 'wash_wall_front'), ('wash_kick', 'wash_wall_rear'), ('wash_basin_rnd', 'wash_drain_slot'),
                  ('wash_spout_rnd', 'wash_wall_rear'), ('wash_spout_nozzle_rnd', 'wash_spout_rnd'), ('wash_valve_rnd', 'wash_wall_rear')],
            'B': [('wash_basin_rnd', 'wash_chase'), ('wash_basin_rnd', 'wash_splash_board'), ('wash_chase', 'wash_splash_board'), ('wash_cheek', 'wash_splash_board'), ('wash_cabinet', 'wash_splash_board'),
                  ('wash_cabinet', 'wash_chase'), ('wash_cabinet', 'wash_cheek'), ('wash_chase', 'wash_cheek'), ('wash_basin_rnd', 'wash_cabinet'), ('wash_cabinet', 'wash_kick'), ('wash_cheek', 'wash_kick'),
                  ('wash_basin_rnd', 'wash_drain_ring_rnd'), ('wash_basin_rnd', 'wash_drain_grate_rnd'), ('wash_drain_grate_rnd', 'wash_drain_ring_rnd'),
                  ('wash_spout_rnd', 'wash_chase'), ('wash_spout_nozzle_rnd', 'wash_spout_rnd'), ('wash_valve_rnd', 'wash_chase')]}
SEATS = {'liner', 'deck', 'bulkhead_machinery'}
ROUTES = sorted(L0['routes']); L0 = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
wall = lambda z: float(np.interp(z, LAY['wall']['z'], LAY['wall']['y']))
def sight(S, eye, tgt, hfov, groups, step=2.0):
    T, own = S.tris(np.ones(len(S.n), bool)); m = np.all(T.max(1) >= [-260, -480, -15], 1) & np.all(T.min(1) <= [200, -50, 260], 1); T, own = T[m], own[m]; pc = S.piece[own]
    e = np.array(eye, float); f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); th = np.tan(np.radians(hfov) / 2); tv = th * 9 / 16
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; tvv = e - T[:, 0]; qv = np.cross(tvv, e1); out = {}
    for g, (sel, okp) in groups.items():
        Q, N = [], []
        for t in T[sel(T, pc)]:
            n = np.cross(t[1] - t[0], t[2] - t[0]); L = np.linalg.norm(n)
            if L < 1e-9: continue
            n = n / L; mm = max(2, int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0])) / step) + 1)
            for a in range(mm + 1):
                for b in range(mm + 1 - a):
                    uu, vv = (a + 1 / 3) / (mm + 1), (b + 1 / 3) / (mm + 1)
                    if uu + vv < 1: Q.append(t[0] + uu * (t[1] - t[0]) + vv * (t[2] - t[0]) + 0.03 * n); N.append(n)
        Q, N = np.array(Q), np.array(N); V = Q - e; zc = V @ f; Ln = np.linalg.norm(V, axis=1); face = -(V * N).sum(1) / Ln >= 0.1
        with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tv
        inf = (zc > 0) & face & (np.abs(xc) <= 1) & (np.abs(yc) <= 1); idx = np.flatnonzero(inf); vis = 0; occ = {}
        D = V[idx] / Ln[idx, None]
        for c in range(0, len(idx), 64):
            d = D[c:c + 64]; pv = np.cross(d[:, None, :], e2[None]); det = (e1[None] * pv).sum(2); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            uu = (tvv[None] * pv).sum(2) * inv; vv = (d @ qv.T) * inv; t = (e2 * qv).sum(1)[None] * inv
            hit = ok & (uu >= -1e-9) & (vv >= -1e-9) & (uu + vv <= 1 + 1e-9) & (t > 1e-4); tt = np.where(hit, t, np.inf); k = tt.argmin(1); tm = tt[np.arange(len(d)), k]
            for j in range(len(d)):
                if not np.isfinite(tm[j]) or tm[j] >= Ln[idx[c + j]] - 0.06 or pc[k[j]] in okp: vis += 1
                else: occ[pc[k[j]]] = occ.get(pc[k[j]], 0) + 1
        out[g] = {'samples': len(Q), 'inFrameFacing': int(inf.sum()), 'visible': vis, 'share': round(vis / max(len(Q), 1), 3), 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:4])}
    return out
R = {}
S0 = K.Pieces(BASE); S0.new = (S0.part == PT) & (S0.piece == 'wash_cell')
R['now'] = {'routes': K.route_margins(S0, L0, ROUTES, [PT]), 'gaps': LAY['now']}
for ver in ('A', 'B'):
    S = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}; Lv = LAY[ver]
    names = sorted(set(S.piece[new].tolist())); grp = {nm: TN[S.piece[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); mN = np.all(TO.max(1) >= lo - 2, 1) & np.all(TO.min(1) <= hi + 2, 1); TOn = TO[mN]; OOn = OO[mN]; st = {}
    for nm in names:
        g = grp[nm]; l2, h2 = g.reshape(-1, 3).min(0), g.reshape(-1, 3).max(0); m = np.all(TOn.max(1) >= l2 - 1, 1) & np.all(TOn.min(1) <= h2 + 1, 1)
        for op in sorted(set(S.piece[OOn[m]].tolist())):
            c = K.crossings(g, TOn[m][S.piece[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = {'crossings': c, 'intended': op in SEATS}
    r['static'] = {'pairs': st, 'ok': all(v['intended'] for v in st.values())}
    it = {}; IS = {tuple(sorted(p)) for p in INTENDED[ver]}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = K.crossings(grp[a], grp[b])
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in IS}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    rm = K.route_margins(S, L0, ROUTES, [PT]); r['routes'] = rm
    V = TN[S.piece[ON] != 'wash_stand_pad'].reshape(-1, 3); wl = np.array([wall(z) for z in V[:, 2]])
    r['footprint'] = {'x': [round(float(V[:, 0].min()), 3), round(float(V[:, 0].max()), 3)], 'minY': round(float(V[:, 1].min()), 3), 'maxIntoLinerCm': round(float((V[:, 1] - wl).max()), 3), 'maxZ': round(float(V[:, 2].max()), 3)}
    fp = r['footprint']; fp['ok'] = fp['x'][0] >= -196.1 - 1e-6 and fp['x'][1] <= -98.0 + 1e-6 and fp['minY'] >= -190.0 - 1e-6 and fp['maxIntoLinerCm'] <= 0.31 and fp['maxZ'] <= 200.0 + 1e-6
    pd = grp['wash_stand_pad'].reshape(-1, 3); r['standPad'] = {'x': [round(float(pd[:, 0].min()), 2), round(float(pd[:, 0].max()), 2)], 'y': [round(float(pd[:, 1].min()), 2), round(float(pd[:, 1].max()), 2)], 'topZ': round(float(pd[:, 2].max()), 2)}
    bs = grp['wash_basin_rnd']; bv = bs.reshape(-1, 3); rim = float(bv[:, 2].max())
    nrm = np.cross(bs[:, 1] - bs[:, 0], bs[:, 2] - bs[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; fl = bs[(nrm[:, 2] > 0.99) & (bs.mean(1)[:, 2] < rim - 1.0)].reshape(-1, 3)
    ix0, ix1, iy0, iy1 = fl[:, 0].min(), fl[:, 0].max(), fl[:, 1].min(), fl[:, 1].max()
    nz = grp['wash_spout_nozzle_rnd'].reshape(-1, 3); nzc = nz.mean(0); nzb = float(nz[:, 2].min())
    dn = np.concatenate([grp[k].reshape(-1, 3) for k in names if k.startswith('wash_drain')]); dc = dn.mean(0)
    fz = lambda x: float(np.interp(x, sorted(fl[:, 0]), fl[np.argsort(fl[:, 0]), 2]))
    wt = {'rimZ': round(rim, 2), 'bowlInner': {'x': [round(float(ix0), 2), round(float(ix1), 2)], 'y': [round(float(iy0), 2), round(float(iy1), 2)]},
          'floorZ': {'min': round(float(fl[:, 2].min()), 2), 'max': round(float(fl[:, 2].max()), 2), 'atMinX': round(float(fl[fl[:, 0].argmin(), 2]), 2), 'atMaxX': round(float(fl[fl[:, 0].argmax(), 2]), 2)},
          'depthCm': {'front': round(rim - float(fl[fl[:, 0].argmax(), 2]), 2), 'back': round(rim - float(fl[fl[:, 0].argmin(), 2]), 2)},
          'nozzle': {'xy': [round(float(nzc[0]), 2), round(float(nzc[1]), 2)], 'bottomZ': round(nzb, 2), 'clearAboveRimCm': round(nzb - rim, 2),
                     'insetFromInnerEdgeCm': round(float(min(nzc[0] - ix0, ix1 - nzc[0], nzc[1] - iy0, iy1 - nzc[1])), 2)},
          'drain': {'xy': [round(float(dc[0]), 2), round(float(dc[1]), 2)], 'insideBowl': bool(ix0 < dn[:, 0].min() and dn[:, 0].max() < ix1 and iy0 < dn[:, 1].min() and dn[:, 1].max() < iy1),
                    'distanceToLowEndCm': round(float(dc[0] - ix0), 2)}}
    wt['floorFallsToDrain'] = bool(wt['floorZ']['atMinX'] < wt['floorZ']['atMaxX'] - 1.0 and wt['drain']['distanceToLowEndCm'] < 0.35 * (ix1 - ix0))
    wt['nozzleOverBowl'] = wt['nozzle']['insetFromInnerEdgeCm'] >= 5.0
    wt['ok'] = wt['floorFallsToDrain'] and wt['nozzleOverBowl'] and wt['drain']['insideBowl'] and wt['nozzle']['clearAboveRimCm'] >= 22.0 and 82.0 <= rim <= 88.0
    r['water'] = wt
    floorsel = lambda T, pc: (pc == 'wash_basin_rnd') & (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2] > 0) & (T.mean(1)[:, 2] < rim - 1.0)
    G = {'bowlFloor': (floorsel, {'wash_basin_rnd', 'wash_drain_slot', 'wash_drain_ring_rnd', 'wash_drain_grate_rnd'}),
         'drainTop': (lambda T, pc: np.char.startswith(pc.astype(str), 'wash_drain') & (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2] > 0), {'wash_drain_slot', 'wash_drain_ring_rnd', 'wash_drain_grate_rnd'}),
         'spout': (lambda T, pc: np.isin(pc, ['wash_spout_rnd', 'wash_spout_nozzle_rnd']), {'wash_spout_rnd', 'wash_spout_nozzle_rnd'}),
         'valve': (lambda T, pc: pc == 'wash_valve_rnd', {'wash_valve_rnd'}),
         'standPadTop': (lambda T, pc: (pc == 'wash_stand_pad') & (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2] > 0), {'wash_stand_pad'})}
    r['sight'] = {k: {'eye': SH[k]['eye'], 'target': SH[k]['target'], 'hfov': SH[k]['hfov'], 'groups': sight(S, SH[k]['eye'], SH[k]['target'], SH[k]['hfov'], G)} for k in ('full', 'close')}
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    worst = min(v['marginToCapsuleCm'] for v in rm.values()); worst0 = min(v['marginToCapsuleCm'] for v in R['now']['routes'].values())
    sf = r['sight']['full']['groups']; r['sightOk'] = sf['bowlFloor']['share'] >= 0.25 and sf['drainTop']['share'] >= 0.5 and sf['spout']['share'] >= 0.3 and sf['standPadTop']['share'] >= 0.5
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and r['mesh']['ok'] and worst >= min(worst0, 3.0) - 1e-6 and fp['ok'] and wt['ok']
    R[ver] = r
    print(ver, 'ok', r['ok'], 'sightOk', r['sightOk'], 'routes', {k: v['marginToCapsuleCm'] for k, v in rm.items()}, 'footprint', fp)
    print(' water', wt); print(' sight', {k: {g: (v['share'], v['occluders']) for g, v in s['groups'].items()} for k, s in r['sight'].items()})
    print(' static', {k: (v['crossings'], v['intended']) for k, v in st.items()}); print(' internal', {k: (v['crossings'], v['intended']) for k, v in it.items() if not v['intended']}); print(' mesh', r['mesh'])
R['allPassed'] = R['A']['ok'] and R['B']['ok']
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'], 'now', {k: v['marginToCapsuleCm'] for k, v in R['now']['routes'].items()})
