# Stream fall sample (Claude): Unreal-readable cycle table for the existing 'stream' lumps (UE cm = site m x 100, same axes; OBJ / asset order).
# Usage: python c1_unreal.py <fit.json> <fall.json> <params.json> <variant> <arc json (decoded mp4)> <out json>
import sys, json
import numpy as np
sys.dont_write_bytecode = True
FJ, RJ, PJ, VAR, AJ, OUT = sys.argv[1:7]
FIT = json.load(open(FJ)); R = json.load(open(RJ)); PRM = json.load(open(PJ)); ARC = json.load(open(AJ))
V = [v for v in PRM['variants'] if v['name'] == VAR][0]; RV = R['variants'][VAR]; TR = R['trajectory']
LIP = np.array(FIT['fit']['lipSiteM']); EC = np.array(FIT['fit']['ec']); PC = np.array(FIT['fit']['pc']); V0 = FIT['fit']['v0']; W = FIT['fit']['lateralOffsetM']
traj = lambda tau: LIP + EC * V0 * tau - np.array([0, 0, 0.5 * 9.81 * tau * tau])
vis = TR['centreVisibility']; hide = [v for v in vis if v['blockedBy'] not in (None, 'lip')][0]
cm = lambda p: (np.asarray(p) * 100).round(2).tolist()
lumps = []
for j in range(V['lumps']):
    L = FIT['lumps'][j]; c = np.array(L['centre'])
    lumps.append({'lump': j, 'objTriangles': [L['tri0'], L['tri0'] + 8], 'restCentreUeCm': cm(c), 'restTau': L['tt'], 'lateralOffsetCm': round(W[j] * 100, 2),
                  'releaseTimeSec': round(j * V['dtSec'], 6), 'startUeCm': cm(traj(0.0) + PC * W[j]), 'endUeCm': cm(traj(TR['tauEnd']) + PC * W[j])})
out = {'schema': 'feeder711-stream-fall/1', 'cpuPreview': True, 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
       'coordinates': 'UE cm, identical axes to the OBJ / SM_NorthWallFeeder (site metres x 100); Z up; gravity -Z',
       'objSHA256': FIT['obj']['sha256'], 'streamTriangles': FIT['obj']['streamTriangles'], 'trianglesPerLump': 8,
       'trajectory': {'lipUeCm': cm(LIP), 'v0CmPerSec': round(V0 * 100, 2), 'dirUnit': EC.round(5).tolist(), 'lateralUnit': PC.round(5).tolist(), 'gravityCmPerSec2': 981.0,
                      'formula': 'centre(tau) = lipUeCm + dirUnit * v0CmPerSec * tau + lateralUnit * lateralOffsetCm + (0, 0, -0.5 * 981 * tau^2); move the lump rigidly by centre(tau) - restCentreUeCm (no rotation, no scale)',
                      'fitResidualCm': round(FIT['fit']['pairMeanResidualM'] * 100, 2)},
       'cycle': {'periodSec': PRM['periodSec'], 'lumps': V['lumps'], 'adjacentDtSec': round(V['dtSec'], 6), 'adjacentDtFrames30': round(V['dtSec'] * 30, 3),
                 'tau': '(t - releaseTimeSec) mod periodSec', 'visibleWhile': '0 <= tau <= tauEndSec; hidden otherwise',
                 'tauEndSec': TR['tauEnd'], 'endRule': 'lump centre %.2f m below the ore heap surface straight under it (fully hidden; no pop)' % PRM['buryM'],
                 'tauHiddenBehindNearRimSec': hide['tau'], 'nearRimHidePointUeCm': cm(hide['siteM']), 'nearRimHidePx': hide['px'],
                 'inFlightAtOnce': RV['inFlightPerFrame'], 'loopSeamMaxDiff': RV['loopSeamMaxDiff']},
       'lumps': lumps,
       'read720': {'arcLengthPx': ARC['arcLengthPx'], 'segments': ARC['segments'], 'source': 'decoded views/stream-fall-720.mp4'}}
json.dump(out, open(OUT, 'w'), indent=1); print('UE_OK', json.dumps(out['trajectory']), json.dumps(out['cycle']))
