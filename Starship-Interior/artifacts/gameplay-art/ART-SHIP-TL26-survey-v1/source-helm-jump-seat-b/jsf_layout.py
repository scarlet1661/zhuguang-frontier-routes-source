# TL26 helm jump seat B, formal (Claude): split the chosen study B (preview-helm-jump-seat pieces_Bd / pieces_Bu) into the fixed pieces, which stay in SM_TL26_Interior_Crew,
# and the folding pan, which becomes its own part SM_TL26_JumpSeatPan (authored down, in the ship frame, node at the ship origin like the other TL26 moving parts).
#   moving faces = the faces whose points differ between pieces_Bd and pieces_Bu (tray, cushion, two arms, two arm-tip studs, four arm bolts); every other face, its order,
#   points, piece and zone names stay exactly as in pieces_Bd; only the part label of the moving faces changes.
#   mechanism helm_jump_seat: hinge about +x through (y -403.5, z 43.5); t0 = down (as authored), t1 = stowed (+90 deg, front edge up), range 0..90.
# Writes <work>/data/pieces.npz (down), <work>/data/pieces_stowed.npz (t1 applied, for the checks), <work>/data/placements.json, <work>/data/split.json.
# Usage: python -B jsf_layout.py <study package dir> <work dir>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
STUDY, W = sys.argv[1:3]; j = os.path.join
LAY = json.load(open(j(STUDY, 'data', 'layout.json'), encoding='utf-8'))
Dd = np.load(j(STUDY, 'data', 'pieces_Bd.npz')); Du = np.load(j(STUDY, 'data', 'pieces_Bu.npz'))
n = Dd['n']; off = np.r_[0, np.cumsum(n)]; Pd = Dd['pts']; Pu = Du['pts']; part = Dd['part'].astype(str); piece = Dd['piece'].astype(str); zone = Dd['zone'].astype(str); isNew = Dd['isNew'].astype(bool)
for k in ('n', 'part', 'piece', 'zone', 'isNew'): assert np.array_equal(Dd[k], Du[k]), k
MOV = np.array([not np.array_equal(Pd[off[f]:off[f + 1]], Pu[off[f]:off[f + 1]]) for f in range(len(n))])
assert MOV.sum() == LAY['Bu']['movingFaces'] == 270, MOV.sum(); assert isNew[MOV].all() and (part[MOV] == 'SM_TL26_Interior_Crew').all()
assert set(piece[MOV]) == {'helm_jump_tray', 'helm_jump_cushion', 'helm_jump_arm', 'helm_jump_arm_stud_rnd', 'helm_jump_bolt_rnd'}, set(piece[MOV])
PIV = np.array([LAY['Bu']['pivot']['y'], LAY['Bu']['pivot']['z']]); assert np.allclose(PIV, [-403.5, 43.5])
R = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]); t = np.array([0.0, PIV[0] + PIV[1], PIV[1] - PIV[0]])
T1 = np.eye(4); T1[:3, :3] = R; T1[:3, 3] = t
for f in np.flatnonzero(MOV):
    Q = Pd[off[f]:off[f + 1]]; assert np.allclose(Q @ R.T + t, Pu[off[f]:off[f + 1]], atol=1e-9), f
assert np.array_equal(Pd[np.repeat(~MOV, n)], Pu[np.repeat(~MOV, n)])
PN = 'SM_TL26_JumpSeatPan'; part2 = part.copy(); part2[MOV] = PN
os.makedirs(j(W, 'data'), exist_ok=True)
np.savez_compressed(j(W, 'data', 'pieces.npz'), n=n, pts=Pd, part=part2, piece=piece, zone=zone, isNew=isNew)
Pst = Pd.copy(); m = np.repeat(MOV, n); Pst[m] = Pd[m] @ R.T + t
np.savez_compressed(j(W, 'data', 'pieces_stowed.npz'), n=n, pts=Pst, part=part2, piece=piece, zone=zone, isNew=isNew)
assert np.allclose(Pst, Pu, atol=1e-9)
rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame',
      'convention': '4x4 rows; applied to the part as authored (node at the ship origin, seat down), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored',
      'mechanisms': [{'id': 'helm_jump_seat', 'part': PN, 'type': 'hinge', 'axisPointUECm': [952.5, float(PIV[0]), float(PIV[1])], 'axis': [1, 0, 0], 'rangeDeg': [0, 90.0],
                      'states': {'t0': rnd(np.eye(4)), 't1': rnd(T1)}, 'stateNames': {'t0': 'down (seat in use, as authored)', 't1': 'stowed (turned +90 deg about the hinge tube, front edge up; the arm-tip studs sit in the two yellow catches)'},
                      'fixedPartsStay': 'hinge seats, hinge tube, back pad, catches, mount plate and hood are in SM_TL26_Interior_Crew and never move',
                      'sweep': 'checked every 3 deg from 0 to 90 in preview-helm-jump-seat: no crossing with any fixed piece except the arm hubs riding on the hinge tube (by design)'}],
      'states': {'jump_seat_down': {}, 'jump_seat_stowed': {PN: rnd(T1)}}}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
fixed = isNew & ~MOV
cnt = lambda msk: {p: int(c) for p, c in zip(*np.unique(piece[msk], return_counts=True))}
SP = {'study': 'preview-helm-jump-seat data/pieces_Bd.npz (down) / pieces_Bu.npz (stowed)', 'movingPart': PN, 'movingFaces': int(MOV.sum()), 'movingTriangles': int((n[MOV] - 2).sum()), 'movingPieces': cnt(MOV),
      'fixedNewFaces': int(fixed.sum()), 'fixedNewTriangles': int((n[fixed] - 2).sum()), 'fixedNewPieces': cnt(fixed),
      'interiorCrewTriangles': int((n[part2 == 'SM_TL26_Interior_Crew'] - 2).sum()), 'dropped': LAY['dropped'], 't1': rnd(T1), 'pivotYZ': PIV.tolist(),
      'panBoundsDown': {'min': Pd[m].min(0).round(2).tolist(), 'max': Pd[m].max(0).round(2).tolist()}, 'panBoundsStowed': {'min': Pst[m].min(0).round(2).tolist(), 'max': Pst[m].max(0).round(2).tolist()}}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('JSF_SPLIT', json.dumps(SP))
