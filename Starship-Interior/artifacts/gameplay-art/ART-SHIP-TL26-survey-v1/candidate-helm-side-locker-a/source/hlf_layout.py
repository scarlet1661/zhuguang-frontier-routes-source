# TL26 helm side locker A (flush side-hinged door + equipment sled), formal (Claude): the formal pieces ARE the chosen study pieces_A of preview-helm-side-locker, point for point.
#   Proves: the study kept every face of the current scene (candidate-duty-window-lining-b data/pieces.npz) in order except the one replaced face (helm_side_locker front, y -412),
#   the new faces are one block at the end, the fixed new faces are in SM_TL26_Interior_Crew with zones that part already has, and the half-open study pose pieces_A_open is pieces_A
#   with the door turned 95 deg about its hinge axis, the sled +12.5 and the middle rails +6.25 (so the moving parts are rigid bodies and the placements below reproduce the study).
#   Moving parts (own FBX, authored closed in the ship frame, node at the ship origin like SM_TL26_JumpSeatPan): SM_TL26_HelmLockerDoor, SM_TL26_HelmLockerSled, SM_TL26_HelmLockerRailMid.
#   mechanisms (data/placements.json): helm_locker_door  hinge about +z through (1055.85, -411.2), 0..95 deg (turn -95 about +z in UE numbers; free edge swings into the aisle, +y)
#                                      helm_locker_sled  slide +y 0..25 cm for the sled, the middle rails at half travel; only with the door at t1
# Writes <work>/data/pieces.npz (closed), pieces_half.npz (door 95, sled 12.5), pieces_open.npz (door 95, sled 25), placements.json, split.json; <work>/hlf_shots.json.
# Usage: python -B hlf_layout.py <preview-helm-side-locker dir> <current scene pieces.npz (candidate-duty-window-lining-b)> <work dir>
import sys, os, json, copy, math
import numpy as np
sys.dont_write_bytecode = True
STUDY, SCENE, W = sys.argv[1:4]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew'); IC = 'SM_TL26_Interior_Crew'; DP, SP, MP = 'SM_TL26_HelmLockerDoor', 'SM_TL26_HelmLockerSled', 'SM_TL26_HelmLockerRailMid'
def NL(p): Z = np.load(p); return {k: Z[k] for k in KEYS}
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
A, H, P = NL(j(STUDY, 'data', 'pieces_A.npz')), NL(j(STUDY, 'data', 'pieces_A_open.npz')), NL(SCENE)
LAY = json.load(open(j(STUDY, 'data', 'layout.json'), encoding='utf-8')); DROP = LAY['tags']['A']['dropped']; assert DROP == [9704], DROP
offP = np.r_[0, np.cumsum(P['n'])]; keep = np.ones(len(P['n']), bool); keep[DROP] = False; idx = np.flatnonzero(keep); NK = len(idx)
assert str(P['piece'][9704]) == 'helm_side_locker' and np.allclose(P['pts'][offP[9704]:offP[9705]][:, 1], -412.0), 'dropped face is not the locker front'
for k in ('n', 'part', 'piece', 'zone'): assert np.array_equal(A[k][:NK], P[k][idx]), k
assert np.array_equal(A['pts'][:int(A['n'][:NK].sum())], np.concatenate([P['pts'][offP[f]:offP[f + 1]] for f in idx])), 'kept points differ'
isn = A['isNew'].astype(bool); assert not isn[:NK].any() and isn[NK:].all(), 'new faces are not one block at the end'
for k in ('n', 'part', 'piece', 'zone', 'isNew'): assert np.array_equal(A[k], H[k]), k
part, piece, zone, n = A['part'].astype(str), A['piece'].astype(str), A['zone'].astype(str), A['n']; off = np.r_[0, np.cumsum(n)]
MOVP = (DP, SP, MP); mov = np.isin(part, MOVP); assert isn[mov].all(); fixed = isn & ~mov; assert (part[fixed] == IC).all()
ZOLD = set(P['zone'].astype(str)[P['part'].astype(str) == IC]); assert set(zone[isn]) <= ZOLD, set(zone[isn]) - ZOLD
AX, AY = LAY['A']['door']['hingeAxis']; assert (AX, AY) == (1055.85, -411.2)
def Rz(deg):
    t = math.radians(deg); M = np.eye(4); M[:3, :3] = [[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]; p = np.array([AX, AY, 0.0]); M[:3, 3] = p - M[:3, :3] @ p; return M
def Ty(d): M = np.eye(4); M[1, 3] = d; return M
XF = {'half': {DP: Rz(-95.0), SP: Ty(12.5), MP: Ty(6.25)}, 'open': {DP: Rz(-95.0), SP: Ty(25.0), MP: Ty(12.5)}, 'door': {DP: Rz(-95.0)}}
def posed(xf):
    Q = A['pts'].copy()
    for f in np.flatnonzero(mov):
        M = xf.get(part[f]);
        if M is not None: Q[off[f]:off[f + 1]] = Q[off[f]:off[f + 1]] @ M[:3, :3].T + M[:3, 3]
    return Q
QH = posed(XF['half']); devH = float(np.abs(QH - H['pts']).max()); assert devH < 1e-9, devH
assert np.array_equal(A['pts'][np.repeat(~mov, n)], H['pts'][np.repeat(~mov, n)])
os.makedirs(j(W, 'data'), exist_ok=True)
np.savez_compressed(j(W, 'data', 'pieces.npz'), **{k: A[k] for k in KEYS})
np.savez_compressed(j(W, 'data', 'pieces_half.npz'), **dict({k: A[k] for k in KEYS}, pts=QH))
np.savez_compressed(j(W, 'data', 'pieces_open.npz'), **dict({k: A[k] for k in KEYS}, pts=posed(XF['open'])))
rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame',
      'convention': '4x4 rows; applied to the part as authored (node at the ship origin, locker closed), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored',
      'mechanisms': [{'id': 'helm_locker_door', 'part': DP, 'type': 'hinge', 'axisPointUECm': [AX, AY, 0.0], 'axis': [0, 0, 1], 'angleSign': 'opening = negative turn about +z in UE numbers (the free edge swings to +y, into the aisle)',
                      'rangeDeg': [0, 95.0], 'states': {'t0': rnd(np.eye(4)), 't1': rnd(Rz(-95.0))},
                      'stateNames': {'t0': 'closed, flush (as authored)', 't1': 'open 95 deg: the stop tab on the lowest door knuckle bears on the frame stile (y -412)'},
                      'fixedPartsStay': 'frame knuckles and leaves, frame, compartment are in SM_TL26_Interior_Crew'},
                     {'id': 'helm_locker_sled', 'parts': {SP: 'full travel', MP: 'half travel (middle members of the two three-member rails)'}, 'type': 'slide', 'axis': [0, 1, 0], 'rangeCm': [0, 25.0],
                      'states': {'t0': {SP: rnd(np.eye(4)), MP: rnd(np.eye(4))}, 't1': {SP: rnd(Ty(25.0)), MP: rnd(Ty(12.5))}},
                      'stateNames': {'t0': 'in (tray back 0.1 off the rubber bumper)', 't1': 'out 25 cm: the stop tab under the tray meets the stop block on the compartment floor'},
                      'requires': 'helm_locker_door at t1 (the sled front passes the opening behind the door; with the door shut it cannot move)'}],
      'states': {'locker_closed': {}, 'locker_door_open': {DP: rnd(XF['door'][DP])}, 'locker_sled_half': {k: rnd(v) for k, v in XF['half'].items()}, 'locker_open': {k: rnd(v) for k, v in XF['open'].items()}}}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
ICt = int((n[part == IC] - 2).sum())
SP_ = {'study': 'preview-helm-side-locker data/pieces_A.npz (closed) / pieces_A_open.npz (door 95, sled 12.5), taken whole', 'scene': 'candidate-duty-window-lining-b data/pieces.npz (Interior_Crew 79c8b3e2)',
       'droppedPieces': 'helm_side_locker: the front face only (face 9704, y -412; top, back and both ends kept)', 'droppedFaces': 1, 'droppedTriangles': int(P['n'][9704] - 2),
       'fixedNewFaces': int(fixed.sum()), 'fixedNewTriangles': int((n[fixed] - 2).sum()), 'fixedNewPieces': cnt(piece[fixed]), 'fixedNewZones': cnt(zone[fixed]),
       'moving': {p: {'faces': int((part == p).sum()), 'triangles': int((n[part == p] - 2).sum()), 'pieces': cnt(piece[part == p]), 'zones': cnt(zone[part == p])} for p in MOVP},
       'interiorCrewTriangles': ICt, 'halfPoseMaxDevCm': devH}
json.dump(SP_, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SH = []
for s in json.load(open(j(STUDY, 'data', 'hl_shots.json'), encoding='utf-8'))['shots']:
    s = copy.deepcopy(s); s['note'] = s.get('note', '') + ' | formal A'
    if s['kind'] == 'look': s['tags'] = ['cand']; SH.append(s)                                         # walk-in and standing material views, closed
    else:
        c = copy.deepcopy(s); c['tags'] = ['cand']; SH.append(c)                                         # grey closed
        h = copy.deepcopy(s); h['name'] = s['name'] + 'half'; h['xf'] = 'locker_sled_half'; h['tags'] = ['cand']; SH.append(h)     # = the study A_open frames
s = copy.deepcopy([x for x in SH if x['name'] == 'hl_stand' and x['kind'] == 'look'][0]); s['name'] = 'hl_standopen'; s['xf'] = 'locker_open'; s['note'] = 'standing spot, door at the 95 deg stop, sled out 25 cm | formal A'; SH.append(s)
json.dump({'placements': {}, 'details': {}, 'shots': SH}, open(j(W, 'hlf_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('HLF_LAYOUT', json.dumps(SP_))
