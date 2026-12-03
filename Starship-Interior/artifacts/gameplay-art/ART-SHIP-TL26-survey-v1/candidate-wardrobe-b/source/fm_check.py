# TL26 wardrobe B / record desk A / lab stool A, formal (Claude): checks of one formal step.
#   study  the formal pieces against the chosen study variant point for point (W: pieces_WB closed and pieces_WBo open; D: previous formal minus lab_desk + pieces_DA new faces;
#          S: previous formal minus lab_stool + pieces_SAp new faces, use pose = pieces_SAu); the study checks of those variants (static, internal, routes, liner / swing / knee /
#          stool, mesh) carry over; D / S also prove their new faces are far from the earlier formal steps' changes
#   mech   W: both t1 matrices proper turns about +z, the pivot axis fixed, the fold axis carried by the fore leaf (aft(F) = fore(F)), tHalf = the law at 45 deg, guide pin in
#          the track for every degree; S: t1 a pure translation of -30.5 x
#   fbx    the reissued part against its base by per-corner signature (kept equal, dropped / added counts, meta, bounds); each new part's polygons = its pieces faces
#          (order-free, 1e-3 cm), triangles, bounds, meta equal to the reissued part except the node name
#   coll   fm_collision.py: every new face covered (or named in noBox) in every state, route rule, the old box removed
# Usage: python -B fm_check.py <W|D|S> <work dir> <study package dir> <base package dir (reissued FBX)> [<previous formal work dir> for D / S]
import sys, os, json, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
MODE, W, STUDY, BASE = sys.argv[1:5]; PREV = sys.argv[5] if len(sys.argv) > 5 else None; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
C1 = K.jl(j(STUDY, 'data', 'check.json')); SP = K.jl(j(W, 'data', 'split.json')); F = NL(j(W, 'data', 'pieces.npz'))
part = F['part'].astype(str); piece = F['piece'].astype(str); isn = F['isNew'].astype(bool); n = F['n']; off = np.r_[0, np.cumsum(n)]
IC, IS = 'SM_TL26_Interior_Crew', 'SM_TL26_Interior_Sample'
def sub(D, m):
    o = np.r_[0, np.cumsum(D['n'])]; idx = np.flatnonzero(m)
    return {'n': D['n'][idx], 'pts': np.concatenate([D['pts'][o[f]:o[f + 1]] for f in idx]), 'piece': D['piece'][idx].astype(str), 'zone': D['zone'][idx].astype(str), 'part': D['part'][idx].astype(str)}
def same(A, B, names=('n', 'piece', 'zone')): return bool(all(np.array_equal(A[k], B[k]) for k in names) and np.array_equal(A['pts'], B['pts']))
def box(Q): return Q.min(0), Q.max(0)
def gap(a, b): return float(np.linalg.norm(np.maximum(0, np.maximum(a[0] - b[1], b[0] - a[1]))))
st, okS, MECH, okM, NEWPARTS, REISSUE = {}, False, {}, False, [], None
if MODE == 'W':
    WB, WBo = NL(j(STUDY, 'data', 'pieces_WB.npz')), NL(j(STUDY, 'data', 'pieces_WBo.npz')); FO = NL(j(W, 'data', 'pieces_open.npz')); PL = K.jl(j(W, 'data', 'placements.json')); ME = PL['mechanisms'][0]; PF, PA = ME['parts']
    MOV = np.isin(part, [PF, PA])
    st = {'closedEqualsWB': bool(np.array_equal(F['pts'], WB['pts'])), 'openEqualsWBo': bool(np.allclose(FO['pts'], WBo['pts'], atol=1e-9, rtol=0)), 'openMaxDevCm': float(np.abs(FO['pts'] - WBo['pts']).max()),
          'namesEqual': bool(all(np.array_equal(F[k], WB[k]) for k in ('n', 'piece', 'zone', 'isNew'))), 'onlyMovingRelabelled': bool(np.array_equal(part[~MOV], WB['part'].astype(str)[~MOV]) and (WB['part'].astype(str)[MOV] == IC).all()),
          'movingFaces': {PF: int((part == PF).sum()), PA: int((part == PA).sum())}}
    okS = all(v for v in st.values() if isinstance(v, bool)) and all(C1[t]['ok'] and C1[t]['routesOk'] for t in ('WB', 'WBo')) and C1['WB']['swing']['ok']
    def rzc(M, c):                                                    # a proper turn about +z through some point (returns the angle)
        R = M[:3, :3]; return bool(np.allclose(R @ R.T, np.eye(3)) and abs(np.linalg.det(R) - 1) < 1e-12 and np.allclose(R[2], [0, 0, 1]) and np.allclose(R[:, 2], [0, 0, 1])), float(np.degrees(np.arctan2(R[1, 0], R[0, 0])))
    S1 = {p: np.array(ME['states']['t1'][p]) for p in (PF, PA)}; SH = {p: np.array(ME['states']['tHalf'][p]) for p in (PF, PA)}
    P2 = np.array(ME['pivotAxis']['pointUECm']); FX = np.array(ME['foldAxisAsAuthored']['pointUECm']); ap = lambda M, p: M[:3, :3] @ p + M[:3, 3]
    def rz(deg, c):
        a = np.radians(deg); M = np.eye(4); M[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]; M[:3, 3] = np.array([c[0], c[1], 0]) - M[:3, :3] @ np.array([c[0], c[1], 0]); return M
    law = lambda t: (rz(t, P2), rz(t, P2) @ rz(-2 * t, FX))
    gp = np.concatenate([F['pts'][off[f]:off[f + 1]] for f in np.flatnonzero(piece == 'wardrobe_guide_pin_rnd')]).mean(0)
    path = np.array([ap(law(t)[1], gp) for t in np.arange(0, 90.001, 1.0)])
    MECH = {'t1Fore': rzc(S1[PF], P2), 't1Aft': rzc(S1[PA], P2), 'pivotFixed': bool(np.allclose(ap(S1[PF], P2), P2)), 'foldCarried': {s: bool(np.allclose(ap(M[PA], FX), ap(M[PF], FX))) for s, M in (('t1', S1), ('tHalf', SH))},
            'tHalfIsLaw45': bool(np.allclose(SH[PF], law(45)[0], atol=1e-6) and np.allclose(SH[PA], law(45)[1], atol=1e-6)), 't1IsLaw90': bool(np.allclose(S1[PF], law(90)[0], atol=1e-6) and np.allclose(S1[PA], law(90)[1], atol=1e-6)),
            'guidePinYRange': [round(float(path[:, 1].min()), 3), round(float(path[:, 1].max()), 3)], 'trackY': [-151.9, -150.15], 'guidePinRadius': 0.45}
    MECH['guidePinInTrack'] = bool(path[:, 1].min() - 0.45 >= -151.9 - 1e-6 and path[:, 1].max() + 0.45 <= -150.15 + 1e-6)
    okM = MECH['t1Fore'][0] and abs(MECH['t1Fore'][1] - 90) < 1e-9 and MECH['t1Aft'][0] and abs(abs(MECH['t1Aft'][1]) - 90) < 1e-9 and MECH['pivotFixed'] and all(MECH['foldCarried'].values()) and MECH['tHalfIsLaw45'] and MECH['t1IsLaw90'] and MECH['guidePinInTrack']
    NEWPARTS = [PF, PA]; REISSUE = (IC, {'droppedPieces': ['wardrobe'], 'droppedFaces': 5, 'newFaces': SP['fixedNewFaces'], 'triangles': SP['interiorCrewTriangles']})
    STUDYCHK = {t: C1[t] for t in ('WB', 'WBo')}
elif MODE in ('D', 'S'):
    PR = NL(j(PREV, 'data', 'pieces.npz')); old = 'lab_desk' if MODE == 'D' else 'lab_stool'; pp = PR['piece'].astype(str)
    st['keptEqualsPreviousMinusOld'] = same(sub(F, ~isn), sub(PR, pp != old), ('n', 'piece', 'zone', 'part'))
    PP = PR['part'].astype(str); prevNew = PR['isNew'].astype(bool)
    if MODE == 'D':
        DA = NL(j(STUDY, 'data', 'pieces_DA.npz')); st['newEqualsDA'] = same(sub(F, isn), sub(DA, DA['isNew'].astype(bool)), ('n', 'piece', 'zone', 'part'))
        STUDYCHK = {'DA': C1['DA']}; REISSUE = (IS, {'droppedPieces': ['lab_desk'], 'droppedFaces': 5, 'newFaces': SP['newFaces'], 'triangles': SP['interiorSampleTriangles']})
    else:
        SAp, SAu = NL(j(STUDY, 'data', 'pieces_SAp.npz')), NL(j(STUDY, 'data', 'pieces_SAu.npz')); FU = NL(j(W, 'data', 'pieces_use.npz'))
        a = sub(F, isn); b = sub(SAp, SAp['isNew'].astype(bool)); st['newEqualsSAp'] = same(a, b); st['newPart'] = sorted(set(a['part'].tolist()))
        st['useEqualsSAu'] = bool(np.allclose(sub(FU, isn)['pts'], sub(SAu, SAu['isNew'].astype(bool))['pts'], atol=1e-9, rtol=0)); st['useKeptUnchanged'] = bool(np.array_equal(sub(FU, ~isn)['pts'], sub(F, ~isn)['pts']))
        PL = K.jl(j(W, 'data', 'placements.json')); T1 = np.array(PL['mechanisms'][0]['states']['t1'])
        MECH = {'t1PureTranslation': bool(np.allclose(T1[:3, :3], np.eye(3))), 't1': T1[:3, 3].tolist()}; okM = MECH['t1PureTranslation'] and np.allclose(T1[:3, 3], [-30.5, 0, 0])
        STUDYCHK = {'SAp': C1['SAp'], 'SAu': C1['SAu']}; NEWPARTS = ['SM_TL26_LabStool']; REISSUE = (IS, {'droppedPieces': ['lab_stool'], 'droppedFaces': 24, 'newFaces': 0, 'triangles': SP['interiorSampleTriangles']})
    nb = box(F['pts'][np.repeat(isn, n)]); EARLIER = {}
    for nm, d in (('wardrobe-b', 'wWF'), ('lab-desk-a', 'wDF')):
        if os.path.abspath(j(HERE, d)) == os.path.abspath(W): continue
        E = NL(j(HERE, d, 'data', 'pieces.npz')); en = E['isNew'].astype(bool); EARLIER[nm] = round(gap(nb, box(E['pts'][np.repeat(en, E['n'])])), 1)
    st['gapToEarlierFormalChangesCm'] = EARLIER
    okS = all(v for v in st.values() if isinstance(v, bool)) and all(v > 100 for v in EARLIER.values()) and all(c['ok'] and c['routesOk'] for c in STUDYCHK.values())
    if MODE == 'D': okM = True; MECH = {'note': 'no mechanism (fixed furniture)'}
S = K.Pieces(j(W, 'data', 'pieces.npz'))
RP, RV = REISSUE; FB, okF = K.fbx_checks(S, {RP: RV}, W, lambda p: BASE)
okP = True
for PN in NEWPARTS:
    pa, ma, Va = K.read_fbx(j(W, 'fbx', PN + '.fbx')); pc, mc, Vc = K.read_fbx(j(W, 'fbx', RP + '.fbx')); M = S.part == PN
    PFc = [S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(M)]; CF = np.array([q.mean(0) for q in PFc]); used = np.zeros(len(PFc), bool); nmatch = 0; maxd = 0.0
    for p in pa:
        q = p[:, :3] * [1, -1, 1]; c = q.mean(0)
        for i in np.flatnonzero(~used & (np.linalg.norm(CF - c, axis=1) < 1e-3)):
            if len(PFc[i]) != len(q): continue
            d = max(np.linalg.norm(PFc[i][:, None, :] - q[None, :, :], axis=2).min(1).max(), np.linalg.norm(q[:, None, :] - PFc[i][None, :, :], axis=2).min(1).max())
            if d < 1e-3: used[i] = True; nmatch += 1; maxd = max(maxd, float(d)); break
    Q = S.pts[np.repeat(M, S.n)]; ue = Va * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); tri = int(sum(len(p) - 2 for p in pa))
    metaEq = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}
    FB[PN] = {'base': 'new part', 'candidate': {'sha256': K.sha(j(W, 'fbx', PN + '.fbx')), 'polygons': len(pa), 'triangles': tri}, 'polygonsEqualToPieces': nmatch, 'matchToleranceCm': 1e-3, 'maxCornerDevCm': round(maxd, 6),
              'piecesFaces': int(M.sum()), 'piecesTriangles': int((S.n[M] - 2).sum()), 'boundsDeviationCm': round(dev, 5), 'node': ma['modelName'].split(b'\x00')[0].decode(), 'metaEqualToReissuedExceptNode': metaEq,
              'slot': ma['materialName'].split(b'\x00')[0].decode(), 'uvLayers': ma['uvLayers']}
    okP &= nmatch == len(pa) == int(M.sum()) and tri == int((S.n[M] - 2).sum()) and dev < 0.01 and all(metaEq.values()) and FB[PN]['node'] == PN
EXP = sorted(os.listdir(j(W, 'fbx'))); CD = K.jl(j(W, 'data', 'collision-diff.json')); RM = CD['routeMarginCm']
OLDN = {'W': ['wardrobe'], 'D': ['lab_desk'], 'S': ['lab_stool']}[MODE]
okC = all(not v for v in CD['coverage']['uncovered'].values()) and all(all(v.values()) for v in RM['ok'].values()) and [b['name'] for b in CD['removed']] == OLDN
RES = {'mode': MODE, 'study': {'formalVsStudy': st, 'checks': STUDYCHK}, 'studyOk': bool(okS), 'mechanism': MECH, 'mechanismOk': bool(okM), 'fbx': FB, 'fbxOk': bool(okF and okP), 'exported': EXP,
       'collision': {'added': [b['name'] for b in CD['added']], 'addedMoving': [b['name'] for b in CD['addedMoving']], 'removed': [b['name'] for b in CD['removed']], 'counts': CD['counts'], 'baseCounts': CD['baseCounts'],
                     'uncovered': CD['coverage']['uncovered'], 'noBox': sorted(CD['noBox']), 'routeMarginCm': {k: v for k, v in RM.items() if k not in ('perNewBox', 'note')}, 'overlapsWithOtherBoxes': CD['overlapsWithOtherBoxes']},
       'collisionOk': bool(okC)}
RES['allPassed'] = RES['studyOk'] and RES['mechanismOk'] and RES['fbxOk'] and RES['collisionOk'] and EXP == sorted([RP + '.fbx'] + [p + '.fbx' for p in NEWPARTS])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', RES['allPassed'], 'study', okS, 'mech', okM, 'fbx', okF, okP, 'coll', okC); print(json.dumps(st)); print(json.dumps(MECH))
print(json.dumps({k: {a: b for a, b in v.items() if a not in ('metaEqual', 'metaEqualToReissuedExceptNode')} for k, v in FB.items()}, default=str)); print(json.dumps(RES['collision'], default=str)[:1500])
