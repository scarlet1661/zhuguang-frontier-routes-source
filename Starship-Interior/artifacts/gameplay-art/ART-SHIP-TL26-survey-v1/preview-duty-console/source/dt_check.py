# TL26 duty console study (Claude): checks of the A / B variants against the current ship (now).
#   static    new faces against the rest of the ship: crossings per pair; intended only where a piece is let into the liner / deck / kept screen by design (ANCHOR)
#   internal  crossings between new pieces: only the intended joints (INTENDED)
#   routes    every route of the layout (capsule r 32): margin to the duty pieces, no worse than now (or >= 3)
#   sight     seated eye (520, -206, 118) -> barycentric samples over the window pane triangles: rays blocked by anything but glass; must not exceed now
#   screen    seated eye -> samples over the kept screen face: rays blocked before the screen; must not exceed now (kept screen polygons equal now)
#   knee      no new face in the seated knee / thigh box x 498..542, y -182..-140, z 46..64; lowest new face over x 498..542, y -157..-120
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python -B dt_check.py <work dir> <now pieces.npz> <staging-p0 dir>
import sys, os, json, collections
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, NOW, P0 = sys.argv[1:4]; L0 = K.jl(os.path.join(P0, 'data', 'layout.json'))
ROUTES = sorted(L0['routes']); L0r = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
IC = 'SM_TL26_Interior_Crew'; EYE = np.array([520.0, -206.0, 118.0])
ANCHOR = {'duty_sill_end', 'duty_screen_cover', 'duty_screen_plate', 'duty_screen_lip', 'duty_screen_hub_rnd', 'duty_cable_rnd', 'duty_frame_web', 'duty_frame_foot', 'duty_cable_gland_rnd', 'duty_end_strut'}
ANCHOR_HOST = {'liner', 'deck', 'duty_screen'}
r2 = lambda v: None if v is None else round(float(v), 2)
IA = ['top log_pocket', 'top log_trench', 'log_pocket log_trench', 'log_board log_sheet', 'log_clip log_sheet', 'log_clip log_clip_lever', 'arm_pad_rnd top', 'sill_beam sill_end',
      'rib sill_beam', 'rib rib_flange', 'rib_flange sill_beam', 'rib_bolt_rnd sill_beam', 'rib log_pocket', 'rib_flange rib_bolt_rnd', 'grab_foot_rnd grab_rnd', 'grab_foot_rnd top', 'grab_rnd top',
      'screen_cover screen_plate', 'screen_neck screen_plate', 'screen_knuckle_rnd screen_neck', 'screen_knuckle_rnd screen_link_rnd', 'screen_elbow_rnd screen_link_rnd',
      'screen_link_rnd screen_pivot_rnd', 'screen_base screen_pivot_rnd', 'screen_base screen_base_jaw', 'screen_base top', 'screen_base_jaw screen_base_jaw', 'cable_rnd screen_cover',
      'cable_rnd top', 'cable_rnd grommet_rnd', 'grommet_rnd top', 'cable_rnd sill_beam', 'cable_rnd screen_plate', 'rib_flange rib_flange', 'rib rib_bolt_rnd',
      'frame_flange frame_web', 'frame_flange frame_foot', 'frame_foot frame_web', 'frame_bolt_rnd frame_foot', 'frame_shelf frame_web', 'frame_post frame_web', 'frame_grip frame_post',
      'frame_grip frame_grip_sleeve', 'frame_flange frame_flange', 'screen_hub_rnd frame_web', 'screen_cradle frame_web', 'cable_strip frame_shelf', 'cable_strip screen_hub_rnd',
      'cable_gland_rnd cable_strip', 'cable_gland_rnd frame_foot', 'stringer stringer_tab', 'frame_web stringer_tab', 'end_strut stringer', 'apron top', 'apron arm_pad_rnd', 'apron stringer',
      'log_guide top', 'log_guide log_guide_lip', 'log_guide log_stop', 'log_stop top', 'log_guide_lip log_stop', 'log_catch_block top', 'log_catch_block log_catch_paddle', 'log_catch_paddle log_catch_pawl',
      'screen_cheek screen_lip', 'screen_cheek screen_cradle', 'screen_hub_rnd screen_cheek', 'screen_lip screen_hub_rnd', 'frame_shelf top', 'stringer top', 'frame_shelf stringer_tab',
      'cable_strip frame_foot', 'frame_flange frame_shelf', 'screen_cradle screen_cheek', 'screen_link_rnd screen_neck', 'frame_grip frame_web', 'frame_grip_sleeve frame_web',
      'frame_grip frame_flange', 'frame_grip_sleeve frame_flange']
INTENDED = {tuple(sorted(('duty_' + a, 'duty_' + b))) for a, b in (p.split() for p in IA)}
def near(T, lo, hi, pad): return np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)
def ray_hits(O, Dr, T, tmax=1.0):
    """first-hit parameter (along Dr, origin O) per ray against triangles T (N, 3, 3); inf = no hit before tmax"""
    best = np.full(len(Dr), np.inf); v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    for s in range(0, len(Dr), 256):
        d = Dr[s:s + 256][:, None, :]; p = np.cross(d, e2[None]); det = np.einsum('rtk,tk->rt', p, e1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = (O - v0)[None]; u = np.einsum('rtk,rtk->rt', np.broadcast_to(tv, p.shape), p) * inv; q = np.cross(np.broadcast_to(tv, p.shape), e1[None]); v = np.einsum('rk,rtk->rt', Dr[s:s + 256], q) * inv
        t = np.einsum('rtk,tk->rt', q, e2) * inv; hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6) & (t < tmax)
        best[s:s + 256] = np.where(hit, t, np.inf).min(1)
    return best
def sight(S):
    pc = S.piece.astype(str); pt = S.part.astype(str); TA, OA = S.tris(np.ones(len(S.n), bool))
    gl = TA[(pc[OA] == 'pane_duty_starboard')]; sc = TA[(pc[OA] == 'duty_screen') & (S.zone.astype(str)[OA] == 'screen')]
    blk = TA[(pt[OA] != 'SM_TL26_Glass') & near(TA, np.array([380.0, -215.0, 0.0]), np.array([640.0, -55.0, 200.0]), 0.0)]
    out = {}
    for nm, tgt, dens, skip in (('window', gl, 2.0, None), ('screen', sc, 1.0, 'duty_screen')):
        pts = []
        for tri in tgt:                                                   # sample each target triangle with a barycentric grid, about one ray per dens^2 * 2 cm^2
            a, b, c = tri; k = max(2, int(np.sqrt(np.linalg.norm(np.cross(b - a, c - a)) / 2.0) / dens))
            for i in range(k):
                for j in range(k - i): pts.append(a + (b - a) * (i + 1 / 3) / k + (c - a) * (j + 1 / 3) / k)
        pts = np.array(pts); D = pts - EYE
        bl = blk if skip is None else blk[pc[OA][(pt[OA] != 'SM_TL26_Glass') & near(TA, np.array([380.0, -215.0, 0.0]), np.array([640.0, -55.0, 200.0]), 0.0)] != skip]
        t = ray_hits(EYE, D, bl, tmax=0.999); out[nm] = {'rays': len(pts), 'blocked': int(np.isfinite(t).sum())}
    return out
R = {}
S0 = K.Pieces(NOW); PC0 = S0.piece.astype(str); S0.new = (S0.part.astype(str) == IC) & np.char.startswith(PC0, 'duty_') & ~np.isin(PC0, ['duty_screen', 'duty_seat', 'duty_seat_back'])
R['now'] = {'routes': {k: r2(v['marginToCapsuleCm']) for k, v in K.route_margins(S0, L0r, ROUTES, [IC]).items()}, 'sight': sight(S0)}
SCR0 = sorted(map(lambda a: tuple(np.round(a, 5).ravel()), [S0.pts[o:o + n] for o, n in zip(np.r_[0, np.cumsum(S0.n)][:-1][PC0 == 'duty_screen'], S0.n[PC0 == 'duty_screen'])]))
print('now', R['now'], flush=True)
for tag in ('DTA', 'DTB'):
    S = K.Pieces(os.path.join(W, tag, 'data', 'pieces.npz')); pc = S.piece.astype(str); new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}
    names = sorted(set(pc[new].tolist())); grp = {nm: TN[pc[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); mN = near(TO, lo, hi, 2.0); TOn = TO[mN]; OOn = OO[mN]; st = {}
    for nm in names:
        gg = grp[nm]; m = near(TOn, gg.reshape(-1, 3).min(0), gg.reshape(-1, 3).max(0), 1.0)
        for op in sorted(set(pc[OOn[m]].tolist())):
            c = K.crossings(gg, TOn[m][pc[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = {'crossings': c, 'intended': nm in ANCHOR and op in ANCHOR_HOST}
    r['static'] = {'pairs': st, 'ok': all(v['intended'] for v in st.values())}
    it = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = K.crossings(grp[a], grp[b])
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in INTENDED}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    S.new = new & np.char.startswith(pc, 'duty_')
    rm = {k: r2(v['marginToCapsuleCm']) for k, v in K.route_margins(S, L0r, ROUTES, [IC]).items()}; S.new = new
    r['routes'] = rm; r['routesOk'] = all(rm[k] >= min(R['now']['routes'][k], 3.0) - 1e-6 for k in rm)
    sg = sight(S); r['sight'] = sg; r['sightOk'] = all(sg[k]['blocked'] <= R['now']['sight'][k]['blocked'] for k in sg) and all(sg[k]['rays'] == R['now']['sight'][k]['rays'] for k in sg)
    off = np.r_[0, np.cumsum(S.n)][:-1]; scr = sorted(map(lambda a: tuple(np.round(a, 5).ravel()), [S.pts[o:o + n] for o, n in zip(off[pc == 'duty_screen'], S.n[pc == 'duty_screen'])]))
    r['screenKept'] = scr == SCR0
    V = TN.reshape(-1, 3); kb = np.any(np.all((TN >= np.array([498.0, -182.0, 46.0])) & (TN <= np.array([542.0, -140.0, 64.0])), 2), 1)
    mk = (V[:, 0] > 498.0) & (V[:, 0] < 542.0) & (V[:, 1] > -157.0) & (V[:, 1] < -120.0)
    r['knee'] = {'newTrianglesWithAVertexInKneeBox': int(kb.sum()), 'lowestNewOverKneeZone': r2(V[mk, 2].min()) if mk.any() else None, 'ok': not kb.any()}
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and r['routesOk'] and r['sightOk'] and r['screenKept'] and r['knee']['ok'] and r['mesh']['ok']
    R[tag] = r
    print(tag, 'ok', r['ok'], 'routes', {k: v for k, v in rm.items() if v < 120}, 'sight', sg, 'screenKept', r['screenKept'], r['knee'],
          '\n static not intended', {k: v['crossings'] for k, v in st.items() if not v['intended']}, '\n static intended', {k: v['crossings'] for k, v in st.items() if v['intended']},
          '\n internal not intended', {k: v['crossings'] for k, v in it.items() if not v['intended']}, '\n mesh', r['mesh'], flush=True)
R['allPassed'] = all(R[t]['ok'] for t in ('DTA', 'DTB'))
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'])
