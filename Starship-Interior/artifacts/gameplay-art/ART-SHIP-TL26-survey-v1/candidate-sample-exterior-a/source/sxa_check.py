# TL26 sample module exterior A, formal (Claude): checks of the reissued SM_TL26_Hull_Sample.
#   study  the study's rules (sx_check.py, run on the formal pieces into data/check-study-rules.json) give the study's A results (joins, cover sweep, probe sweep, platform, R4, pilot
#          sight, first hits) and pass; formal vs study surface deviation from split.json (re-sampled at the hull bends; the crown keeps its full height through each fold)
#   fbx    against candidate-b2-g3-exterior-works/fbx/SM_TL26_Hull_Sample.fbx (d291e272, the current file): every base polygon kept (per-corner signature: position, normal, UV0, UV1),
#          none removed, the added polygons = the new faces; meta, triangles, bounds
#   coll   no box added: the new pieces stand on the outside of the sample hull, which has no exterior box (graphics meshes are NoCollision); the only place a player gets near is the
#          service platform: a capsule anywhere on the deck (where existing boxes let it stand) keeps >= 3 cm from every new piece; route margins unchanged; overlaps of the new
#          geometry with existing boxes listed (the frame bottom with probe_beam, which pierces it; the top pieces with sample_ceiling, the roof box the hull skin already sits in)
# Usage: python -B sxa_check.py <work dir> <base scene package (candidate-helm-door-b)> <Hull_Sample base package (candidate-b2-g3-exterior-works)> <preview-sample-exterior dir>
import sys, os, json, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, SCENE, G3, STUDY = sys.argv[1:5]; j = os.path.join; HS = 'SM_TL26_Hull_Sample'
SPL = K.jl(j(W, 'data', 'split.json')); CR = K.jl(j(W, 'data', 'check-study-rules.json')); CS = K.jl(j(STUDY, 'data', 'check.json'))
fa, sa = CR['versions']['A'], CS['versions']['A']
same = {}
for k, f in (('coverSweep', lambda v: (v['minDistanceCm'], v['openPoseDistanceCm'])), ('probeSweep', lambda v: v['worstCm']), ('platformDistanceCm', lambda v: v['min']),
             ('routes', lambda v: v['R4_probe_service']['marginToCapsuleCm']), ('pilotSight', lambda v: (v['visible'], v['lostAgainstNow'], v['probeTipSeen'])),
             ('firstHits', lambda v: [(h['firstHit'], h['seen']) for h in v]), ('crossingsWithExisting', lambda v: sorted(v))):
    same[k] = {'study': f(sa[k]), 'formal': f(fa[k]), 'equal': f(sa[k]) == f(fa[k])}
dev = SPL['deviationToStudy']; maxdev = max(max(v['maxFormalVertexToStudyCm'], v['maxStudyVertexToFormalCm']) for v in dev.values())
okSt = CR['passed'] == CR['total'] == 7 and all(v['equal'] for v in same.values()) and maxdev < 1.5 and fa['coplanar']['maxOverlapMm2'] == 0.0 and fa['minCross2Cm4New'] >= 1e-8
S = K.Pieces(j(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == HS))); assert tri == SPL['hullSampleTriangles']
FB, okF = K.fbx_checks(S, {HS: {'droppedPieces': 'none', 'droppedFaces': 0, 'newFaces': SPL['newFaces'], 'triangles': tri}}, W, lambda p: G3)
okF = okF and FB[HS]['polygonsRemoved'] == 0 and FB[HS]['polygonsAdded'] == SPL['newFaces'] and FB[HS]['polygonsEqualToBase'] == FB[HS]['base']['polygons'] and FB[HS]['slot'] == 'MI_TL26_Surface'
# the base scene's Hull_Sample is the current file: base polygons = base scene faces
P0n = np.load(j(SCENE, 'data', 'pieces.npz')); okF = okF and FB[HS]['base']['polygons'] == int((P0n['part'].astype(str) == HS).sum())
# ---------------- collision
CB = K.jl(j(SCENE, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')
TN, ON = S.tris(S.new); V = TN.reshape(-1, 3)
def ov(lo, hi, b): return all(min(hi[k], b['max'][k]) - max(lo[k], b['min'][k]) > 1e-6 for k in range(3))
OVL = {}
for pc in sorted(set(S.piece[ON])):
    T = TN[S.piece[ON] == pc]
    for cat in CATS:
        for b in CB[cat]:
            m = ((T.max(1) >= np.array(b['min'])) & (T.min(1) <= np.array(b['max']))).all(1)
            if m.any(): OVL.setdefault(pc, []).append('%s/%s' % (cat, b['name']))
fr = TN[S.piece[ON] == 'xa_frame'].reshape(-1, 3); rail2 = [b for b in CB['exterior'] if b['name'] == 'rail_2'][0]; ext = [b for b in CB['exterior'] if b['name'] == 'platform_extension'][0]
# capsule reach on the service platform: centres every 2 cm over both deck boxes (top z -6), a centre is allowed when the capsule (r 32, z -6..172) overlaps no existing box
# in plan (boxes reaching into that height band, the deck boxes themselves excepted); margin = distance from the capsule axis (z 26..140) to the new surfaces (each new triangle
# sampled on a 9 x 9 barycentric grid, < 1 cm spacing on the frame) minus 32
R_, Z0_, Z1_ = 32.0, -6.0, 172.0
DECK = [b for b in CB['exterior'] if b['name'] in ('platform_main', 'platform_extension')]
BLK = [b for cat in CATS for b in CB[cat] if b['name'] not in ('platform_main', 'platform_extension') and b['max'][2] > Z0_ + 1e-6 and b['min'][2] < Z1_]
cen = np.concatenate([np.stack(np.meshgrid(np.arange(b['min'][0], b['max'][0] + 1e-6, 2.0), np.arange(b['min'][1], b['max'][1] + 1e-6, 2.0)), -1).reshape(-1, 2) for b in DECK])
ok_ = np.ones(len(cen), bool)
for b in BLK:
    q = np.clip(cen, b['min'][:2], b['max'][:2]); ok_ &= np.linalg.norm(cen - q, axis=1) >= R_
cen = cen[ok_]
uu, vv = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9)); msk = (uu + vv) <= 1 + 1e-9; uu, vv = uu[msk], vv[msk]
near = TN[(TN[:, :, 2].min(1) < Z1_ + R_) & (TN[:, :, 0].max(1) > 650.0)]
SP_ = (near[:, 0][:, None, :] + uu[None, :, None] * (near[:, 1] - near[:, 0])[:, None, :] + vv[None, :, None] * (near[:, 2] - near[:, 0])[:, None, :]).reshape(-1, 3)
best = (1e9, None)
for s0 in range(0, len(cen), 400):
    c = cen[s0:s0 + 400]; dz = np.maximum(np.maximum(26.0 - SP_[None, :, 2], SP_[None, :, 2] - 140.0), 0.0)
    d = np.sqrt(((c[:, None, :] - SP_[None, :, :2]) ** 2).sum(-1) + dz ** 2); k = np.unravel_index(int(d.argmin()), d.shape)
    if d[k] < best[0]: best = (float(d[k]), c[k[0]].tolist())
reach = {'capsuleCentresAllowed': int(len(cen)), 'blockingBoxes': len(BLK), 'minMarginCm': round(best[0] - R_, 1), 'atCentre': best[1], 'newTrianglesConsidered': int(len(near)),
         'frameMaxX': round(float(fr[:, 0].max()), 2), 'rail2': [rail2['min'], rail2['max']],
         'note': 'a player capsule standing anywhere on the service platform stays this far from every new piece: the face frame is behind rail_2 and above / beside the probe beam'}
okC = reach['minMarginCm'] >= 3.0 and set(OVL.get('xa_frame', [])) <= {'exterior/probe_beam'} and all(set(v) <= {'hull/sample_ceiling', 'exterior/probe_beam'} for v in OVL.values())
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-helm-door-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': CB['counts'], 'removed': [], 'added': [], 'addedMoving': [], 'changed': [],
        'noBox': {'xa_spine / xa_flange / xa_knee / xa_bolt': 'on top of the sample hull (z > 230) and at the neck end ring: the outside of the hull has no box (graphics meshes are NoCollision), nobody walks there',
                  'xa_frame (+ its bolts)': 'on the bow face, x <= %.1f, behind rail_2 (x %.1f) of the platform extension; the bow face itself has no box; its bottom is pierced by the probe beam, which has its box (exterior/probe_beam)' % (reach['frameMaxX'], rail2['min'][0])},
        'reach': reach, 'newGeometryInExistingBoxes': OVL, 'routeMarginCm': 'unchanged (no box added or changed)'}
json.dump(DIFF, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
EXP = sorted(os.listdir(j(W, 'fbx')))
RES = {'study': {'rulesOnFormal': {'passed': CR['passed'], 'total': CR['total'], 'checks': CR['checks']}, 'equalToStudyA': same, 'deviationToStudy': dev, 'maxDeviationCm': maxdev,
                 'triangles': {'study': SPL['studyNewTriangles'], 'formal': SPL['newTriangles']}}, 'studyOk': bool(okSt), 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP,
       'collision': {'added': [], 'removed': [], 'counts': CB['counts'], 'reach': reach, 'newGeometryInExistingBoxes': OVL}, 'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == [HS + '.fbx']
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okSt, 'fbx', okF, 'coll', okC); print(json.dumps(same, default=str)); print('maxdev', maxdev)
print(json.dumps({k: v for k, v in FB[HS].items() if k != 'metaEqual'}, default=str), FB[HS]['metaEqual']); print(json.dumps(reach), json.dumps(OVL))
