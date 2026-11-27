# ART-SHIP-TL26 TL26-BATCH-05 standby (Claude): checks of the landing foot crew_fore_port (SM_TL26_LandingFeet over staging-p0).
#   kept      every other polygon of the ship unchanged (five feet, six sleeves, all other parts)
#   envelope  every new vertex inside the old pad disc or the old strut box; the ground face is the old one, polygon for polygon
#   mount     the strut still enters its sleeve as before; nothing else is met; distance to the deployed ramp
#   sight     what the engineering camera r2-ramp-foot shows of the foot at 720p (pixels per new piece)
#   mesh      degenerate limit, coplanar overlap
#   fbx       the reissued FBX against the staging-p0 file (only when <work>/fbx exists)
# Usage: python f1_check.py <staging-p0> <base pieces.npz> <inspection-plan.json> <work dir>
import sys, os, json, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
import w1_view as V
P0, BASE, PLAN, WORK = sys.argv[1:5]; jl = K.jl; LF = 'SM_TL26_LandingFeet'; S = K.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); S0 = K.Pieces(BASE); GJ = jl(os.path.join(WORK, 'data', 'group.json')); plan = jl(PLAN); R = {}; OK = {}; r3 = lambda v: round(float(v), 3)
DROP = GJ['reissue'][LF]['droppedPieces']; drop = (S0.part == LF) & np.isin(S0.piece, DROP); k0 = np.flatnonzero(~drop); k1 = np.flatnonzero(~S.new)
same = len(k0) == len(k1) and bool((S0.n[k0] == S.n[k1]).all()) and bool((S0.piece[k0] == S.piece[k1]).all()) and bool(np.array_equal(np.concatenate([S0.pts[S0.off[i]:S0.off[i + 1]] for i in k0]), np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in k1])))
R['kept'] = {'droppedPolygons': int(drop.sum()), 'keptPolygonsIdentical': int(len(k1)) if same else 0, 'otherFeetAndSleevesUntouched': sorted(set(S.piece[(S.part == LF) & ~S.new])), 'newOnlyIn': sorted(set(S.part[S.new]))}; OK['kept'] = bool(same) and set(S.part[S.new]) == {LF}
# envelope
old = {nm: np.concatenate([S0.pts[S0.off[i]:S0.off[i + 1]] for i in np.flatnonzero((S0.part == LF) & (S0.piece == nm))]) for nm in DROP}; so, po = old[DROP[0]], old[DROP[1]]; cx, cy = (so[:, 0].min() + so[:, 0].max()) / 2, (so[:, 1].min() + so[:, 1].max()) / 2; hw = (so[:, 0].max() - so[:, 0].min()) / 2; zg, zp = po[:, 2].min(), po[:, 2].max(); rp = np.hypot(po[:, 0] - cx, po[:, 1] - cy).max()
P = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(S.new)]); rr = np.hypot(P[:, 0] - cx, P[:, 1] - cy); inpad = (P[:, 2] <= zp + 1e-6) & (P[:, 2] >= zg - 1e-6) & (rr <= rp + 1e-6); incol = (P[:, 2] >= zp - 0.4 - 1e-6) & (P[:, 2] <= so[:, 2].max() + 1e-6) & (np.abs(P[:, 0] - cx) <= hw + 1e-6) & (np.abs(P[:, 1] - cy) <= hw + 1e-6)
sigs = lambda Sx, m: collections.Counter(tuple(map(tuple, np.round(Sx.pts[Sx.off[i]:Sx.off[i + 1]], 6)[np.lexsort(np.round(Sx.pts[Sx.off[i]:Sx.off[i + 1]], 6).T)])) for i in np.flatnonzero(m))
g0 = sigs(S0, drop & np.array([abs(S0.pts[S0.off[i]:S0.off[i + 1]][:, 2] - zg).max() < 1e-9 for i in range(len(S0.n))])); g1 = sigs(S, S.new & np.array([abs(S.pts[S.off[i]:S.off[i + 1]][:, 2] - zg).max() < 1e-9 for i in range(len(S.n))]))
R['envelope'] = {'newVertices': int(len(P)), 'outsideTheOldSolids': int((~(inpad | incol)).sum()), 'oldPad': {'centreUECm': [r3(cx), r3(cy)], 'radius': r3(rp), 'z': [r3(zg), r3(zp)]}, 'oldStrutHalfWidth': r3(hw), 'groundFacePolygons': {'old': int(sum(g0.values())), 'new': int(sum(g1.values())), 'identical': int(sum((g0 & g1).values()))},
                 'lowestNewZ': r3(P[:, 2].min()), 'newBoundsUECm': {'min': P.min(0).round(3).tolist(), 'max': P.max(0).round(3).tolist()}, 'oldBoundsUECm': {'min': np.r_[so, po].min(0).round(3).tolist(), 'max': np.r_[so, po].max(0).round(3).tolist()}}
OK['envelope'] = R['envelope']['outsideTheOldSolids'] == 0 and g0 == g1 and abs(P[:, 2].min() - zg) < 1e-9
# mount
TN = S.tris(S.new)[0]; TF, OF = S.tris(~S.new); lo, hi = TN.reshape(-1, 3).min(0) - 60.0, TN.reshape(-1, 3).max(0) + 60.0; nb = (TF.max(1) >= lo).all(1) & (TF.min(1) <= hi).all(1); TF, OF = TF[nb], OF[nb]; cr = {}; near = (1e9, None)
for g in sorted({S.part[i] + '/' + S.piece[i] for i in OF}):
    mk = np.array([S.part[i] + '/' + S.piece[i] == g for i in OF]); c = K.crossings(TN, TF[mk])
    if c: cr[g] = int(c)
    else:
        d = K.tri_dist(TN, TF[mk])
        if d < near[0]: near = (d, g)
oldT = S0.tris(drop)[0]; oldcr = {g: int(K.crossings(oldT, S0.tris((S0.part == g.split('/')[0]) & (S0.piece == g.split('/')[1]))[0])) for g in cr}; oldc = oldcr.get(LF + '/sleeve_crew_fore_port', 0)
sh = {s['name']: s for s in plan['shots']}['r2-ramp-foot']; xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}; ramp = np.concatenate([K.xform(S.part_tris(p), xf[p]) for p in ('SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower')])
R['mount'] = {'crossingsByOtherPiece': cr, 'sameCrossingsOfTheOldFoot': oldcr, 'note': 'the strut still runs up through the hull skin into its sleeve exactly as the old column did (same four faces)', 'nearestOther': {'piece': near[1], 'distanceCm': r3(near[0])}, 'toTheDeployedRampCm': r3(K.tri_dist(TN, ramp)), 'oldFootToTheDeployedRampCm': r3(K.tri_dist(S0.tris(drop)[0], ramp))}
OK['mount'] = cr == oldcr and set(cr) <= {LF + '/sleeve_crew_fore_port', 'SM_TL26_Hull_Crew/shell'}
# sight
W, H = 1280, 720; cam = V.Cam(sh['eye'], sh['target'], sh['hfov'], W, H)
def cov(Sx): Tt, Oo = Sx.tris(~np.isin(Sx.part, ['SM_TL26_Glass']), xf); return V.raster(cam, Tt, Oo)[0]
i0, i1 = cov(S0), cov(S); px0 = int(np.isin(i0, np.flatnonzero(drop)).sum()); cnt = collections.Counter(S.piece[i] for i in i1[np.isin(i1, np.flatnonzero(S.new))]); box = lambda m: None if not m.any() else [int(np.flatnonzero(m.any(0)).min()), int(np.flatnonzero(m.any(1)).min()), int(np.flatnonzero(m.any(0)).max()), int(np.flatnonzero(m.any(1)).max())]
pm = lambda px: np.isin(i1, np.flatnonzero(S.new & np.array([p.startswith(px) for p in S.piece]))); dist = float(np.linalg.norm(np.array([cx, cy, zp]) - cam.eye))
R['sight'] = {'camera': 'r2-ramp-foot, 1280 x 720, ramp down as in the engineering capture', 'distanceToTheFootCm': round(dist, 1), 'pxPerCm': round(cam.k / dist, 2), 'oldFootPixels': px0, 'newFootPixels': int(sum(cnt.values())), 'pixelsByPiece': dict(cnt),
              'boxesPx': {'fork cheek': box(pm(('strut_crew_fore_port_fork',))), 'pin head': box(pm(('strut_crew_fore_port_pin',))), 'lug': box(pm(('pad_crew_fore_port_lug',))), 'ribs': box(pm(('pad_crew_fore_port_rib',)))}, 'hiddenBehindTheRamp': 'the port half of the pad and the lower port corner of the strut'}
OK['sight'] = True
deg, cop = K.mesh_checks(S); R['mesh'] = {'newTriangles': int(len(TN)), 'smallestCross2': float(deg), 'degenerateLimit': 1e-8, 'coplanarOverlap': cop}; OK['mesh'] = deg > 1e-8 and not cop['pairsAbove1mm2']
if os.path.isdir(os.path.join(WORK, 'fbx')): FB, okF = K.fbx_checks(S, GJ['reissue'], WORK, lambda part: P0); R['fbx'] = FB; OK['fbx'] = okF
R['passed'] = OK; R['all'] = bool(all(OK.values())); json.dump(R, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('F1_CHECK', OK, 'ALL', R['all'])
for k in ('kept', 'envelope', 'mount', 'sight', 'mesh'): print(k, json.dumps(R[k], ensure_ascii=False, default=lambda o: o.item() if hasattr(o, 'item') else str(o))[:1200])
