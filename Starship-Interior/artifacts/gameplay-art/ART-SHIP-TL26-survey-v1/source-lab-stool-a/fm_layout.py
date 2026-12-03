# TL26 wardrobe B / record desk A / lab stool A, formal (Claude): build the formal pieces from the chosen study variants of preview-wardrobe-desk-stool, stacked in order
#   W  wardrobe B (linked bi-fold) over candidate-helm-jump-seat-b: the formal pieces ARE the study pieces_WB point for point; the 460 faces that differ between pieces_WB (closed)
#      and pieces_WBo (open) become two moving parts:
#        SM_TL26_WardrobeLeafFore  fore leaf + pivot pins                                    (turns +t about the pivot axis, +z through (158.8, -151.1))
#        SM_TL26_WardrobeLeafAft   aft leaf + pull + pull pad + tongue + guide pin + fold hinges (fore transform after a turn of -2t about the fold axis, +z through (111.0, -150.1))
#      t in 0..90; t1 (90) gives pieces_WBo exactly. Writes pieces.npz (closed), pieces_open.npz, pieces_half.npz (45 deg, for the record), placements.json, split.json.
#   D  record desk A (wall cantilever) over W: W pieces without the old lab_desk faces + the study pieces_DA new faces (in order, point for point); all in SM_TL26_Interior_Sample.
#   S  lab stool A (single post, foot ring) over D: D pieces without the old lab_stool faces + the study pieces_SAp new faces (parked against the bench), relabelled as the new part
#      SM_TL26_LabStool; the use pose = SAp + (-30.5, 0, 0) = pieces_SAu exactly. Writes pieces.npz (parked), pieces_use.npz, placements.json, split.json.
# Usage: python -B fm_layout.py <W|D|S> <study package dir> <work dir> [<previous formal work dir> for D / S]
import sys, os, json, collections
import numpy as np
sys.dont_write_bytecode = True
MODE, STUDY, W = sys.argv[1:4]; PREV = sys.argv[4] if len(sys.argv) > 4 else None; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew')
def NL(p):
    Z = np.load(p); return {k: Z[k] for k in KEYS}                    # into memory once (an NpzFile decompresses on every key access)
LD = lambda t: NL(j(STUDY, 'data', 'pieces_%s.npz' % t))
def offs(n): return np.r_[0, np.cumsum(n)]
def save(fn, D): np.savez_compressed(j(W, 'data', fn), **{k: D[k] for k in KEYS})
def faces(D, m): o = offs(D['n']); return [D['pts'][o[f]:o[f + 1]] for f in np.flatnonzero(m)]
def take(D, m):
    """sub-set of faces (mask m), keeping order"""
    o = offs(D['n']); idx = np.flatnonzero(m); pts = np.concatenate([D['pts'][o[f]:o[f + 1]] for f in idx]) if len(idx) else np.zeros((0, 3))
    return {'n': D['n'][idx], 'pts': pts, 'part': D['part'][idx].astype(str), 'piece': D['piece'][idx].astype(str), 'zone': D['zone'][idx].astype(str), 'isNew': D['isNew'][idx].astype(bool)}
def cat(A, B): return {k: np.concatenate([np.asarray(A[k]), np.asarray(B[k])]) for k in KEYS}
def M4(R, t): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M
def rz(deg, c):
    a = np.radians(deg); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]]); R[np.abs(R) < 1e-15] = 0.0; c = np.array([c[0], c[1], 0.0]); return M4(R, c - R @ c)
def app(M, Q): return Q @ M[:3, :3].T + M[:3, 3]
rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]
cnt = lambda arr: {p: int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
def bounds(Q): return {'min': Q.min(0).round(2).tolist(), 'max': Q.max(0).round(2).tolist()}
os.makedirs(j(W, 'data'), exist_ok=True)
PLC = 'tl26-placements/1'; CONV = '4x4 rows; applied to the part as authored (node at the ship origin), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored'
if MODE == 'W':
    A, B = LD('WB'), LD('WBo')
    for k in ('n', 'part', 'piece', 'zone', 'isNew'): assert np.array_equal(A[k], B[k]), k
    n = A['n']; o = offs(n); piece = A['piece'].astype(str); part = A['part'].astype(str)
    MOV = np.array([not np.array_equal(A['pts'][o[f]:o[f + 1]], B['pts'][o[f]:o[f + 1]]) for f in range(len(n))])
    P2, FX = (158.8, -151.1), (111.0, -150.1)
    def law(t): Tf = rz(t, P2); return Tf, Tf @ rz(-2 * t, FX)
    T1f, T1a = law(90.0); THf, THa = law(45.0)
    FORE, AFT = np.zeros(len(n), bool), np.zeros(len(n), bool)
    for f in np.flatnonzero(MOV):
        Q, T = A['pts'][o[f]:o[f + 1]], B['pts'][o[f]:o[f + 1]]
        a, b = np.allclose(app(T1f, Q), T, atol=1e-6), np.allclose(app(T1a, Q), T, atol=1e-6)
        if a and not b: FORE[f] = True
        elif b and not a: AFT[f] = True
        else: raise SystemExit('face %d (%s) not classified: fore %s aft %s' % (f, piece[f], a, b))
    assert set(piece[FORE]) == {'wardrobe_leaf_fore', 'wardrobe_pivot_pin_rnd'}, set(piece[FORE])
    assert set(piece[AFT]) == {'wardrobe_leaf_aft', 'wardrobe_pull_rnd', 'wardrobe_pull_pad', 'wardrobe_tongue', 'wardrobe_guide_pin_rnd', 'wardrobe_fold_hinge_rnd'}, set(piece[AFT])
    assert (part[MOV] == 'SM_TL26_Interior_Crew').all() and A['isNew'][MOV].all()
    PF, PA = 'SM_TL26_WardrobeLeafFore', 'SM_TL26_WardrobeLeafAft'; part2 = part.copy(); part2[FORE] = PF; part2[AFT] = PA
    F = {'n': n, 'pts': A['pts'], 'part': part2, 'piece': piece, 'zone': A['zone'].astype(str), 'isNew': A['isNew'].astype(bool)}; save('pieces.npz', F)
    for fn, (Mf, Ma) in (('pieces_open.npz', (T1f, T1a)), ('pieces_half.npz', (THf, THa))):
        Q = A['pts'].copy(); mf, ma = np.repeat(FORE, n), np.repeat(AFT, n); Q[mf] = app(Mf, Q[mf]); Q[ma] = app(Ma, Q[ma]); G = dict(F, pts=Q); save(fn, G)
        if fn == 'pieces_open.npz': assert np.allclose(Q, B['pts'], atol=1e-9), np.abs(Q - B['pts']).max(); OPENDEV = float(np.abs(Q - B['pts']).max())
    gp = np.concatenate(faces(A, (piece == 'wardrobe_guide_pin_rnd'))).mean(0)                 # guide pin centre on its path, every degree
    path = np.array([app(law(t)[1], gp[None])[0] for t in np.arange(0, 90.001, 1.0)])
    PL = {'schema': PLC, 'frame': 'UE cm ship frame', 'convention': CONV,
          'mechanisms': [{'id': 'wardrobe_bifold', 'type': 'linked bi-fold (two hinges, one parameter t)', 'parts': [PF, PA], 'rangeDeg': [0, 90.0],
                          'pivotAxis': {'pointUECm': [P2[0], P2[1], 0.0], 'axis': [0, 0, 1], 'note': 'fixed: pins at the top and the bottom of the fore jamb'},
                          'foldAxisAsAuthored': {'pointUECm': [FX[0], FX[1], 0.0], 'axis': [0, 0, 1], 'note': 'moves with the fore leaf: three fold hinges on the back corners of the leaf joint'},
                          'law': {PF: 'Rz(+t) about the pivot axis', PA: 'Rz(+t) about the pivot axis, applied after Rz(-2t) about the fold axis as authored', 'sign': '+t turns +x toward +y (UE yaw +); the leaves swing into the rest cabin (-y)',
                                  'guidePin': 'the guide pin on the top of the aft leaf runs in the track under the wardrobe top: its centre stays at y %.2f..%.2f (track y -151.9..-150.15) and x %.2f -> %.2f' % (path[:, 1].min(), path[:, 1].max(), path[0, 0], path[-1, 0])},
                          'states': {'t0': {PF: rnd(np.eye(4)), PA: rnd(np.eye(4))}, 'tHalf': {PF: rnd(THf), PA: rnd(THa)}, 't1': {PF: rnd(T1f), PA: rnd(T1a)}},
                          'stateNames': {'t0': 'closed (as authored)', 'tHalf': 't = 45 deg, for checking an engine implementation of the law', 't1': 'open: the two leaves folded flat together at the fore end, x 155.9..159.7, out to y -199.4'},
                          'fixedPartsStay': 'pivot block, track, rebate stops, strike and the whole carcass are in SM_TL26_Interior_Crew and never move',
                          'sweep': 'checked every 5 deg from 0 to 90 in preview-wardrobe-desk-stool (check.json WB.swing): no unexpected crossing; reach in front of the carcass 46.75'}],
          'states': {'wardrobe_closed': {}, 'wardrobe_half': {PF: rnd(THf), PA: rnd(THa)}, 'wardrobe_open': {PF: rnd(T1f), PA: rnd(T1a)}}}
    json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    fixed = F['isNew'] & ~MOV; tri = lambda m: int((n[m] - 2).sum())
    SP = {'study': 'preview-wardrobe-desk-stool data/pieces_WB.npz (closed) / pieces_WBo.npz (open)', 'movingParts': {PF: {'faces': int(FORE.sum()), 'triangles': tri(FORE), 'pieces': cnt(piece[FORE]), 'boundsClosed': bounds(np.concatenate(faces(A, FORE)))},
                                                                                                    PA: {'faces': int(AFT.sum()), 'triangles': tri(AFT), 'pieces': cnt(piece[AFT]), 'boundsClosed': bounds(np.concatenate(faces(A, AFT)))}},
          'fixedNewFaces': int(fixed.sum()), 'fixedNewTriangles': tri(fixed), 'fixedNewPieces': cnt(piece[fixed]), 'interiorCrewTriangles': tri(part2 == 'SM_TL26_Interior_Crew'),
          'droppedPieces': ['wardrobe'], 'droppedFaces': 5, 'openMaxDevCm': OPENDEV, 't1': {PF: rnd(T1f), PA: rnd(T1a)},
          'guidePinPath': {'yMin': round(float(path[:, 1].min()), 3), 'yMax': round(float(path[:, 1].max()), 3), 'xStart': round(float(path[0, 0]), 2), 'xEnd': round(float(path[-1, 0]), 2), 'zCentre': round(float(gp[2]), 2)}}
elif MODE == 'D':
    P = NL(j(PREV, 'data', 'pieces.npz')); DA = LD('DA'); pp = P['piece'].astype(str)
    assert (pp == 'lab_desk').sum() == 5 and (DA['piece'].astype(str) == 'lab_desk').sum() == 0
    keep = take(P, pp != 'lab_desk'); keep['isNew'][:] = False; new = take(DA, DA['isNew'].astype(bool)); assert (new['part'] == 'SM_TL26_Interior_Sample').all() and len(new['n']) == 178
    F = cat(keep, new); save('pieces.npz', F); nm = np.asarray(F['isNew'])
    SP = {'study': 'preview-wardrobe-desk-stool data/pieces_DA.npz', 'previous': 'formal wardrobe B pieces (%s)' % os.path.basename(PREV), 'droppedPieces': ['lab_desk'], 'droppedFaces': 5,
          'newFaces': int(nm.sum()), 'newTriangles': int((F['n'][nm] - 2).sum()), 'newPieces': cnt(F['piece'][nm]), 'interiorSampleTriangles': int((F['n'][F['part'] == 'SM_TL26_Interior_Sample'] - 2).sum()),
          'bounds': bounds(np.concatenate(faces(F, nm)))}
elif MODE == 'S':
    P = NL(j(PREV, 'data', 'pieces.npz')); SP_, SU = LD('SAp'), LD('SAu'); pp = P['piece'].astype(str)
    assert (pp == 'lab_stool').sum() == 24
    for k in ('n', 'part', 'piece', 'zone', 'isNew'): assert np.array_equal(SP_[k], SU[k]), k
    m = SP_['isNew'].astype(bool); o = offs(SP_['n']); mp = np.repeat(m, SP_['n'])
    DX = np.array([-30.5, 0.0, 0.0]); assert np.allclose(SP_['pts'][mp] + DX, SU['pts'][mp], atol=1e-9), np.abs(SP_['pts'][mp] + DX - SU['pts'][mp]).max()
    assert np.array_equal(SP_['pts'][~mp], SU['pts'][~mp])
    keep = take(P, pp != 'lab_stool'); keep['isNew'][:] = False; new = take(SP_, m); assert (new['part'] == 'SM_TL26_Interior_Sample').all() and len(new['n']) == 721
    PN = 'SM_TL26_LabStool'; new['part'][:] = PN
    F = cat(keep, new); save('pieces.npz', F); nm = np.asarray(F['isNew']); fp = np.repeat(nm, F['n'])
    T1 = np.eye(4); T1[:3, 3] = DX; U = dict(F, pts=F['pts'].copy()); U['pts'][fp] = F['pts'][fp] + DX; save('pieces_use.npz', U)
    PL = {'schema': PLC, 'frame': 'UE cm ship frame', 'convention': CONV,
          'mechanisms': [{'id': 'lab_stool', 'type': 'free-standing stool, two named poses (slide along x)', 'part': PN, 'rangeCm': [0, 30.5], 'axis': [-1, 0, 0],
                          'states': {'t0': rnd(np.eye(4)), 't1': rnd(T1)}, 'stateNames': {'t0': 'parked against the analysis bench face x 334 (seat centre x 312.5, as authored)', 't1': 'in use: seat centre x 282, knees 4 cm short of the bench face (-30.5 x)'},
                          'note': 'the stool stands on the deck in both poses (base underside z -0.3, 0.3 into the deck as the study); no rail or latch: it is a loose stool, the two poses are the designed places'}],
          'states': {'lab_stool_parked': {}, 'lab_stool_in_use': {PN: rnd(T1)}}}
    json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    SP = {'study': 'preview-wardrobe-desk-stool data/pieces_SAp.npz (parked) / pieces_SAu.npz (in use)', 'previous': 'formal record desk A pieces (%s)' % os.path.basename(PREV), 'droppedPieces': ['lab_stool'], 'droppedFaces': 24,
          'movingPart': PN, 'movingFaces': int(nm.sum()), 'movingTriangles': int((F['n'][nm] - 2).sum()), 'movingPieces': cnt(F['piece'][nm]), 't1': rnd(T1),
          'interiorSampleTriangles': int((F['n'][F['part'] == 'SM_TL26_Interior_Sample'] - 2).sum()), 'boundsParked': bounds(F['pts'][fp]), 'boundsUse': bounds(U['pts'][fp])}
else: raise SystemExit('mode W | D | S')
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('FM_LAYOUT', MODE, json.dumps(SP)[:1500])
