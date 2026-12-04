# TL26 helm door B (narrow vision window), formal (Claude): the formal pieces are the chosen study pieces_B of preview-helm-door, point for point, with two changes:
#   (1) the window pane (piece dh_b_pane, 6 faces) moves from the fixed glass part SM_TL26_Glass to its own moving part SM_TL26_DoorHelmGlass (glass material, rides with the leaf);
#   (2) two hanger trolleys on the leaf top (part SM_TL26_DoorHelm, piece dh_b_hanger, graphite), the study's known limit: per trolley two cheeks straddling the track rail
#       (rail x 879.3..880.7, z 202..203.5): cheeks x 878.6..879.1 / 880.9..881.4 (0.2 off the rail sides), y centre +-5, z 201.5 (standing on the leaf top, no bottom face)
#       ..203.2 (0.3 under the channel ceiling z 203.5); trolley centres y -300 and -240 closed. The rollers run in the rail's side grooves inside the cheeks (sub-cm, not modelled).
#   Proves: the study kept every face of the current scene (candidate-helm-side-locker-a data/pieces.npz) in order except the 9 dropped faces (old leaf 6 + old plain jamb returns 3),
#   the new faces are one block at the end, the fixed new faces are in SM_TL26_Interior_Crew with zones that part already has, and the study poses pieces_B_half / _near / _open are
#   pieces_B with the leaf and pane moved -46.5 / -10 / -93 along y (so the moving parts are rigid and the placements below reproduce the study).
#   Moving parts (own FBX, authored closed in the ship frame, node at the ship origin like the staging-p0 leaf): SM_TL26_DoorHelm (reissued), SM_TL26_DoorHelmGlass (new).
#   mechanism (data/placements.json): door_helm  slide -y 0..93 cm (staging-p0 slideUECm [0, -93, 0]), parts SM_TL26_DoorHelm + SM_TL26_DoorHelmGlass
# Writes <work>/data/pieces.npz (closed), pieces_near.npz (-10), pieces_half.npz (-46.5), pieces_open.npz (-93), placements.json, split.json; <work>/dhf_shots.json.
# Usage: python -B dhf_layout.py <preview-helm-door dir> <current scene pieces.npz (candidate-helm-side-locker-a)> <work dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
STUDY, SCENE, W = sys.argv[1:4]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew'); IC, DH, DG, GL = 'SM_TL26_Interior_Crew', 'SM_TL26_DoorHelm', 'SM_TL26_DoorHelmGlass', 'SM_TL26_Glass'
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
B, P = NL(j(STUDY, 'data', 'pieces_B.npz')), NL(SCENE); POSE = {'near': -10.0, 'half': -46.5, 'open': -93.0}; BP = {k: NL(j(STUDY, 'data', 'pieces_B_%s.npz' % k)) for k in POSE}
LAY = json.load(open(j(STUDY, 'data', 'layout.json'), encoding='utf-8')); DROP = LAY['tags']['B']['dropped']; assert sorted(DROP) == sorted(LAY['oldLeaf'] + LAY['oldJamb']) and len(DROP) == 9, DROP
assert LAY['poses'] == {'half': -46.5, 'open': -93.0, 'near': -10.0}, LAY['poses']
offP = np.r_[0, np.cumsum(P['n'])]; keep = np.ones(len(P['n']), bool); keep[DROP] = False; idx = np.flatnonzero(keep); NK = len(idx)
assert (P['part'].astype(str)[LAY['oldLeaf']] == DH).all() and (P['piece'].astype(str)[LAY['oldJamb']] == 'bulkhead_helm').all()
for k in ('n', 'part', 'piece', 'zone'): assert np.array_equal(B[k][:NK], P[k][idx]), k
assert np.array_equal(B['pts'][:int(B['n'][:NK].sum())], np.concatenate([P['pts'][offP[f]:offP[f + 1]] for f in idx])), 'kept points differ'
isn = B['isNew'].astype(bool); assert not isn[:NK].any() and isn[NK:].all(), 'new faces are not one block at the end'
part, piece = B['part'].astype(str).copy(), B['piece'].astype(str)
pane = piece == 'dh_b_pane'; assert pane.sum() == 6 and (part[pane] == GL).all() and isn[pane].all(); part[pane] = DG
off = np.r_[0, np.cumsum(B['n'])]
for k, dy in POSE.items():                                                  # the study poses are rigid moves of the leaf + pane
    for kk in ('n', 'part', 'piece', 'zone', 'isNew'): assert np.array_equal(B[kk], BP[k][kk]), (k, kk)
    mv = np.repeat(np.isin(part, (DH, DG)), B['n']); Q = B['pts'].copy(); Q[mv, 1] += dy; assert np.abs(Q - BP[k]['pts']).max() < 1e-9, k
# hanger trolleys
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
F = []
def rect(axis, val, a0, a1, b0, b1, sgn):
    o = [k for k in range(3) if k != axis]; V = []
    for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
        p = [0.0, 0.0, 0.0]; p[axis] = val; p[o[0]] = a; p[o[1]] = b; V.append(p)
    V = np.array(V); h = np.zeros(3); h[axis] = sgn
    if newell(V) @ h < 0: V = V[::-1]
    F.append(V)
def box(lo, hi, skip=()):
    for ax in range(3):
        o = [k for k in range(3) if k != ax]
        for sgn, v in ((-1, lo[ax]), (1, hi[ax])):
            if (ax, sgn) not in skip: rect(ax, v, lo[o[0]], hi[o[0]], lo[o[1]], hi[o[1]], sgn)
HANG = {'centresYClosed': [-300.0, -240.0], 'cheeksX': [[878.6, 879.1], [880.9, 881.4]], 'halfLengthY': 5.0, 'z': [201.5, 203.2], 'railX': [879.3, 880.7], 'railZ': [202.0, 203.5], 'ceilingZ': 203.5}
for yc in HANG['centresYClosed']:
    for xa, xb in HANG['cheeksX']: box((xa, yc - 5.0, 201.5), (xb, yc + 5.0, 203.2), skip=((2, -1),))
NF = len(F); A = {'n': np.r_[B['n'], [len(V) for V in F]].astype(B['n'].dtype), 'pts': np.concatenate([B['pts']] + F), 'part': np.r_[part, [DH] * NF], 'piece': np.r_[piece, ['dh_b_hanger'] * NF],
                  'zone': np.r_[B['zone'].astype(str), ['graphite'] * NF], 'isNew': np.r_[isn, np.ones(NF, bool)]}
part, piece, zone, n = A['part'], A['piece'], A['zone'], A['n']; off = np.r_[0, np.cumsum(n)]
MOVP = (DH, DG); mov = np.isin(part, MOVP); assert isn[mov[:len(isn)]].all(); fixed = A['isNew'] & ~mov; assert (part[fixed] == IC).all()
ZOLD = set(P['zone'].astype(str)[P['part'].astype(str) == IC]); assert set(zone[fixed]) <= ZOLD, set(zone[fixed]) - ZOLD
def Ty(d): M = np.eye(4); M[1, 3] = d; return M
def posed(dy): Q = A['pts'].copy(); Q[np.repeat(mov, n), 1] += dy; return Q
os.makedirs(j(W, 'data'), exist_ok=True)
np.savez_compressed(j(W, 'data', 'pieces.npz'), **A)
for k, dy in POSE.items(): np.savez_compressed(j(W, 'data', 'pieces_%s.npz' % k), **dict(A, pts=posed(dy)))
rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]
ST = {'door_closed': {}, 'door_near': {p: rnd(Ty(POSE['near'])) for p in MOVP}, 'door_half': {p: rnd(Ty(POSE['half'])) for p in MOVP}, 'door_open': {p: rnd(Ty(POSE['open'])) for p in MOVP}}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame',
      'convention': '4x4 rows; applied to the part as authored (node at the ship origin, door closed), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored',
      'mechanisms': [{'id': 'door_helm', 'parts': {DH: 'leaf (reissued: core, edge, skins, pulls, edge seal, window frames and beads, hanger trolleys)', DG: 'window pane (new part, glass material)'},
                      'type': 'slide', 'axis': [0, -1, 0], 'rangeCm': [0, 93.0], 'slideUECm': [0.0, -93.0, 0.0], 'states': {'t0': {p: rnd(np.eye(4)) for p in MOVP}, 't1': {p: rnd(Ty(-93.0)) for p in MOVP}},
                      'stateNames': {'t0': 'closed: the edge seal 0.05 off the receiving channel bottom (y -223.45)', 't1': 'open: the leaf in the wall pocket, leading edge y -316.5 (1.5 inside the mouth), 2.55 short of the pocket back'},
                      'unchangedFromStagingP0': 'id, slide [0, -93, 0], opening [876, -315, 884, -225]; staging-p0 movingParts gains SM_TL26_DoorHelmGlass (same transform as the leaf)'}],
      'states': ST}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
ICt = int((n[part == IC] - 2).sum())
SP_ = {'study': 'preview-helm-door data/pieces_B.npz (+ _near / _half / _open), taken whole; pane part SM_TL26_Glass -> SM_TL26_DoorHelmGlass; + 2 hanger trolleys = 4 cheeks (%d faces) on SM_TL26_DoorHelm' % NF,
       'scene': 'candidate-helm-side-locker-a data/pieces.npz (Interior_Crew 12f4ad30)',
       'droppedPieces': 'SM_TL26_DoorHelm: the P0 slab leaf (6 faces); bulkhead_helm: the three plain gasket returns of the opening (y -315, z 200, y -225)',
       'droppedFaces': len(DROP), 'droppedFacesInteriorCrew': len(LAY['oldJamb']), 'droppedTrianglesInteriorCrew': int((P['n'][LAY['oldJamb']] - 2).sum()), 'droppedLeafTriangles': int((P['n'][LAY['oldLeaf']] - 2).sum()),
       'fixedNewFaces': int(fixed.sum()), 'fixedNewTriangles': int((n[fixed] - 2).sum()), 'fixedNewPieces': cnt(piece[fixed]), 'fixedNewZones': cnt(zone[fixed]),
       'moving': {p: {'faces': int((part == p).sum()), 'triangles': int((n[part == p] - 2).sum()), 'pieces': cnt(piece[part == p]), 'zones': cnt(zone[part == p])} for p in MOVP},
       'hangers': dict(HANG, faces=NF), 'interiorCrewTriangles': ICt, 'studyFaces': int(len(B['n'])), 'formalFaces': int(len(n))}
json.dump(SP_, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SH = []
for s in json.load(open(j(STUDY, 'data', 'dh_shots.json'), encoding='utf-8'))['shots']:
    s = copy.deepcopy(s); s['note'] = s.get('note', '') + ' | formal B'; s['tags'] = ['cand']
    if s['name'] == 'dh_r2':
        SH.append(s); h = copy.deepcopy(s); h['name'] = 'dh_r2half'; h['xf'] = 'door_half'; SH.append(h)
        o = copy.deepcopy(s); o['name'] = 'dh_r2open'; o['xf'] = 'door_open'; o['note'] = 'R2 standing eye, door fully open (-93) | formal B'; SH.append(o)
    else: s['name'] = 'dh_edgenear'; s['xf'] = 'door_near'; SH.append(s)
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(j(W, 'dhf_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('DHF_LAYOUT', json.dumps({k: v for k, v in SP_.items() if k not in ('hangers',)}))
