# ART-SHIP-TL26 TL26-BATCH-04 group 1, addendum (Claude): the user chose to let the lower flight of the boarding ramp touch the ground. The two FBX of
# candidate-b4-g1-boarding-ramp are not changed; only the travel of the lower flight grows. This script finds the travel at which the wear shoe meets
# the ground, writes the proposed mechanism values (data/mechanism-proposal.json; staging-p0/data/mechanisms.json itself is not touched), the author
# placements and the checks of the longer travel. Exact triangle tests per pose (b2_kit); the pose is sampled.
# Usage: python t1_make.py <staging-p0 dir> <candidate-b4-g1-boarding-ramp dir> <work dir>
import sys, os, json, math, hashlib, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b4_common import *
P0, G1, WORK = sys.argv[1:4]; jl = B.jl; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
MM = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']; C = B.Pieces(os.path.join(G1, 'data', 'pieces.npz')); PLJ = jl(os.path.join(G1, 'data', 'placements.json'))
PIV, AXS, ANG = np.array(MM['pivotUECm']), MM['axisUE'], MM['angleDeg']; Mr = np.array(MM['tMid'][P_RAMP]); cdw = Mr[:3, :3] @ CD; OLD = float(MM['extendCm']); assert abs(OLD - EXT_TRAVEL) < 1e-9
assert np.abs(np.array(MM['partTransforms'][P_REXT]['t1']) - trans(cdw * OLD) @ Mr).max() < 2e-3 and np.abs(np.array(MM['partTransforms'][P_RAMP]['t1']) - Mr).max() < 2e-3
up, uo = C.tris(C.part == P_RAMP); lw, lwo = C.tris(C.part == P_REXT); grp = lambda o: C.part[o] + '/' + C.piece[o]
def statics():
    T, O = C.tris(~np.isin(C.part, (P_RAMP, P_REXT, 'SM_TL26_Glass'))); lo, hi = T.min(1), T.max(1); m = (hi[:, 0] > 715) & (lo[:, 0] < 865) & (lo[:, 1] < -385) & (hi[:, 1] > -785); return T[m], O[m]
ST, SO = statics(); upD = B.xform(up, Mr); lowz = lambda d: float(B.xform(lw, trans(cdw * d) @ Mr)[:, :, 2].min())
exact = OLD + (lowz(OLD) - GROUND) / (-cdw[2]); NEW = math.floor(exact * 10) / 10                      # the largest travel in 0.1 cm steps that keeps the shoe on or above the ground
M1 = trans(cdw * NEW) @ Mr; lwN = B.xform(lw, M1); lwO = B.xform(lw, trans(cdw * OLD) @ Mr); res = collections.OrderedDict(); info = {}
# ---------------------------------------------------------------- travel 0 .. NEW
tv = {'crossingsVsUpper': 0, 'crossingsVsShip': 0, 'nearestToUpperCm': 1e9, 'nearestToShipCm': 1e9, 'lowestZ': 1e9}; steps = np.r_[np.arange(0.0, NEW, 0.5), NEW]
for k, d in enumerate(steps):
    T = B.xform(lw, trans(cdw * d) @ Mr); tv['crossingsVsUpper'] += B.crossings(T, upD); tv['crossingsVsShip'] += B.crossings(T, ST); tv['lowestZ'] = min(tv['lowestZ'], float(T[:, :, 2].min()))
    if k % 12 == 0 or d == NEW: tv['nearestToUpperCm'] = min(tv['nearestToUpperCm'], B.tri_dist(T, upD)); tv['nearestToShipCm'] = min(tv['nearestToShipCm'], B.tri_dist(T, ST))
pm = lambda part, pre: (C.part == part) & np.array([p.startswith(tuple(pre)) for p in C.piece]); rl = rloc(C.tris(pm(P_REXT, ['lower_rail']))[0].reshape(-1, 3)); lip = rloc(C.tris(pm(P_RAMP, ['side_lip']))[0].reshape(-1, 3)); ll = rloc(lw.reshape(-1, 3))
tail = rloc(C.tris(pm(P_REXT, ['lower_tail']))[0].reshape(-1, 3)); cle = rloc(C.tris(pm(P_RAMP, ['cleat']) & (C.piece == 'cleat'))[0].reshape(-1, 3))
tv.update({'nearestToUpperCm': round(tv['nearestToUpperCm'], 3), 'nearestToShipCm': round(tv['nearestToShipCm'], 2), 'lowestZ': round(tv['lowestZ'], 3), 'method': 'lower flight 0 .. %.1f cm in 0.5 cm steps, door down; distances every 6 cm' % NEW,
           'railUnderLipCm': {'at %.1f' % OLD: round(float(lip[:, 1].max() - (rl[:, 1].min() + OLD)), 1), 'at %.1f' % NEW: round(float(lip[:, 1].max() - (rl[:, 1].min() + NEW)), 1)},
           'lowerTreadStillOverTheUpperFlightCm': round(float(RAMP_L - (rloc(C.tris(pm(P_REXT, ['lower_tread']))[0].reshape(-1, 3))[:, 1].min() + NEW)), 1), 'tailRampStartsAfterTheLastCleatCm': round(float(tail[:, 1].min() + NEW - cle[:, 1].max()), 1)}); info['travel'] = tv
res['travel 0..%.1f cm: crossings 0 against the upper flight and the ship, the lower flight keeps its 0.19 cm over the upper tread' % NEW] = tv['crossingsVsUpper'] == 0 and tv['crossingsVsShip'] == 0 and 0.15 <= tv['nearestToUpperCm'] <= 0.25
res['joint at full travel: the rails stay %.0f cm under the lips of the channels; the tail ramp still lies on the upper tread' % tv['railUnderLipCm']['at %.1f' % NEW]] = tv['railUnderLipCm']['at %.1f' % NEW] >= 40.0 and tv['lowerTreadStillOverTheUpperFlightCm'] > 0 and tv['tailRampStartsAfterTheLastCleatCm'] > 0
# ---------------------------------------------------------------- landing
V = lwN.reshape(-1, 3); low = V[V[:, 2] < V[:, 2].min() + 1e-6]; tO = lwO.reshape(-1, 3); wear = B.xform(C.tris(pm(P_REXT, ['lower_wear_shoe']))[0], M1).reshape(-1, 3)
land = {'groundZ': GROUND, 'travelCm': {'staging-p0 and candidate-b4-g1': OLD, 'exactToTouch': round(exact, 3), 'proposed': NEW}, 'clearOfGroundCm': {'at %.1f' % OLD: round(float(tO[:, 2].min() - GROUND), 2), 'at %.1f' % NEW: round(float(V[:, 2].min() - GROUND), 3)},
        'contactLineUECm': {'x': [round(float(low[:, 0].min()), 1), round(float(low[:, 0].max()), 1)], 'y': round(float(low[:, 1].mean()), 2), 'z': round(float(low[:, 2].mean()), 3)}, 'contactIsTheWearShoe': bool(abs(wear[:, 2].min() - V[:, 2].min()) < 1e-9),
        'landingMovedCm': {'alongTheSlope': round(NEW - OLD, 1), 'outboard(-Y)': round(float(-(cdw * (NEW - OLD))[1]), 2), 'down': round(float(-(cdw * (NEW - OLD))[2]), 2)}, 'neverBelowTheGround': bool(tv['lowestZ'] >= GROUND),
        'note': 'the shoe meets the ground along the lower edge of its tip (a line across the ramp); the ramp is drawn 0.02 cm above the ground plane so that it never enters it'}; info['landing'] = land
res['landing: at %.1f cm the wear shoe stands %.2f cm over the ground plane (touching), never below it; contact is the edge of the wear shoe' % (NEW, land['clearOfGroundCm']['at %.1f' % NEW])] = 0.0 <= land['clearOfGroundCm']['at %.1f' % NEW] <= 0.07 and land['neverBelowTheGround'] and land['contactIsTheWearShoe']
# ---------------------------------------------------------------- nothing else moves
fb = {p: {'file': 'candidate-b4-g1-boarding-ramp/fbx/%s.fbx' % p, 'sha256': sha(os.path.join(G1, 'fbx', p + '.fbx'))} for p in (P_RAMP, P_REXT)}; sums = dict(l.rstrip('\n').split('  ', 1)[::-1] for l in open(os.path.join(G1, 'SHA256SUMS.txt'), encoding='utf-8'))
info['unchanged'] = {'fbx': fb, 'stowedAndFold': 'the stowed pose and the fold 0..134.03 deg do not depend on the travel: candidate-b4-g1-boarding-ramp/data/check.json stays valid', 'pivotUECm': MM['pivotUECm'], 'angleDeg': ANG, 'slopeDeg': round(math.degrees(math.atan2(-cdw[2], -cdw[1])), 2)}
res['geometry: both FBX are the files of candidate-b4-g1-boarding-ramp (SHA equal); pivot, fold angle and 38 deg slope unchanged'] = all(sums['fbx/%s.fbx' % p] == fb[p]['sha256'] for p in fb) and abs(info['unchanged']['slopeDeg'] - 38.0) < 0.01
# ---------------------------------------------------------------- sight from the foot of the ramp
EYE = np.array([893.99994, -895.53076, -50.0]); TT, TO = C.tris(C.part != 'SM_TL26_Glass', {P_RAMP: Mr, P_REXT: M1}); wl = lambda x, s, v: M1[:3, :3] @ rpt(x, s, v) + M1[:3, 3]; SG = []
for what, tgt, want in (('rail of the lower flight coming out of the far channel', wl(745.2, 120.0, 7.8), 'lower_rail'), ('tail ramp of the lower flight', wl(790.0, 101.0, 5.9), 'lower_tail'), ('tapered tread of the nose', wl(790.0, 200.0, 5.03), 'lower_tread'), ('wear shoe at the tip, on the ground', wl(790.0, 218.4, 2.6), 'lower_wear_shoe')):
    d = tgt - EYE; L = np.linalg.norm(d); t, k = B.ray_first(EYE, d / L, TT); g = None if t is None else C.piece[TO[k]]; SG.append({'target': what, 'targetUECm': [round(float(v), 1) for v in tgt], 'firstHit': g, 'offCm': None if t is None else round(abs(t - L), 2), 'seen': bool(g is not None and g.startswith(want) and abs(t - L) < 2.5)})
info['sight'] = {'eyeUECm': EYE.tolist(), 'what': 'engineering eye r2-ramp-foot; ramp down, lower flight at %.1f cm' % NEW, 'rays': SG}
res['sight from the foot of the ramp at the new travel: rail leaving the channel, tail ramp, tapered nose and wear shoe are the first thing met'] = all(s['seen'] for s in SG)
# ---------------------------------------------------------------- files
ST8 = dict(PLJ['states']); ST8['ramp_down_lower_touch'] = {P_RAMP: ml(Mr), P_REXT: ml(M1)}
json.dump({**{k: v for k, v in PLJ.items() if k != 'states'}, 'note': 'author poses; ramp_down_lower_out is the 102.3 cm travel of staging-p0, ramp_down_lower_touch the proposed %.1f cm' % NEW, 'states': ST8}, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-mechanism-proposal/1', 'mechanism': 'boarding_ramp', 'file': 'staging-p0/data/mechanisms.json (read only; this is a proposal for engineering, the file is not changed)', 'decision': 'user, 2026-11-26: let the landing end touch the ground',
           'change': [{'field': 'extendCm', 'from': OLD, 'to': NEW}, {'field': 'partTransforms.SM_TL26_BoardingRampLower.t1', 'from': MM['partTransforms'][P_REXT]['t1'], 'to': ml(M1), 'rule': 'translate(slope direction x extendCm) after the fold transform, as in staging-p0'}],
           'unchanged': ['pivotUECm', 'axisUE', 'angleDeg', 'midAt', 'stages (the slide still follows the fold)', 'tMid', 'partTransforms.SM_TL26_BoardingRamp', 'partTransforms.SM_TL26_BoardingRampLower.t0'], 'slopeDirectionUE': [round(float(v), 6) for v in cdw], 'landing': land},
          open(os.path.join(WORK, 'data', 'mechanism-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else float(v))
json.dump(json.loads(jd({'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info})), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
print(jd(tv)); print(jd(land)); print(jd([(s['target'], s['firstHit'], s['offCm'], s['seen']) for s in SG]))
