# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 成品外观与一项检修动作 (Claude, ZG-TL26-CART-SERVICE-FINISH.1)
# Read only: candidate-cart-wheel-handoff/pieces_roll.npz (every part as installed), candidate-cart-operator-retime (parked state of the 238-frame clock),
# candidate-machinery-cart-return-a/source/r4_build_bl.py (builder / renderer), staging-p0 (swatches).
#   geometry: <blender python> -B sf_build.py <ART-SHIP-TL26-survey-v1 dir> <out dir> geometry      -> data/pieces_finish.npz, transforms, checks, shots
#   export:   blender --background --factory-startup --python sf_build.py -- <art> <out> export      -> fbx/, blend/
#   render:   blender ... -- <art> <out> render [samples] [names]
# Changes: (1) SM_TL26_CartFloorLock: the foot plate is bare metal instead of handle yellow (zone only). (2) SM_TL26_ServiceModule: the closed block of the motor terminal box
# becomes an open box; new SM_TL26_PumpBoxLid (hinged), SM_TL26_PumpBoxKnob (quarter turn), SM_TL26_PumpRelayCartridge (pulls out). PV_Placeholder* is a block dummy for scale only.
import sys, os, json, math, hashlib, shutil
sys.dont_write_bytecode = True
import numpy as np
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART, OUT = os.path.abspath(AV[0]), os.path.abspath(AV[1]); MODE = AV[2]
if os.path.basename(OUT) != 'candidate-cart-service-finish' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-service-finish')
RET = os.path.join(ART, 'candidate-cart-operator-retime'); CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); SRC = os.path.join(ART, 'candidate-cart-wheel-handoff', 'pieces_roll.npz'); NPZ = os.path.join(OUT, 'data', 'pieces_finish.npz'); TAG = 'sf'
for d in ('data', 'after', 'service', 'work', 'logs'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
jl = lambda p: json.load(open(p, encoding='utf-8'))
def jd(o, rel, indent=1): json.dump(o, open(os.path.join(OUT, rel), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
r3 = lambda v: round(float(v), 3) + 0.0; nz = lambda v: v / np.linalg.norm(v); PARK = 100
MOD, FLK, LID, KNOB, CTG = 'SM_TL26_ServiceModule', 'SM_TL26_CartFloorLock', 'SM_TL26_PumpBoxLid', 'SM_TL26_PumpBoxKnob', 'SM_TL26_PumpRelayCartridge'
# the box in the authored frame of the module (pump in the bay): x along the shaft, +y = the handle side (the operator's side when the cart is parked), z up
BX0, BX1, BY0, BY1, BZ0, BZT = -294.0, -282.0, -360.5, -350.5, 80.0, 85.6; WALL = 0.6; FLOOR = 81.7; HINGE = np.array([0.0, BY0, 86.1]); KNOBC = np.array([-288.0, -355.5]); LID_OPEN = 100.0; PULL = 9.0
CAMS = {'door': {'eye': [-150.0, -270.0, 162.0], 'target': [-330.0, -272.0, 72.0], 'hfov': 76, 'note': 'door station (door_01..door_19 of candidate-machinery-cart-return-a), door open'},
        'stand': {'eye': [-307.0, -280.0, 158.0], 'target': [-361.0, -270.0, 84.0], 'hfov': 68, 'note': 'standing at the pedal end (look_parked of candidate-machinery-cart-return-a)'},
        'kneel': {'eye': [-296.0, -305.0, 96.0], 'target': [-376.0, -268.0, 44.0], 'hfov': 62, 'note': 'kneeling beside the parked cart on the lever side, eye 96 cm'},
        'service': {'eye': [-322.0, -326.0, 146.0], 'target': [-374.0, -280.0, 90.0], 'hfov': 52, 'note': 'over the lever-side end of the push bar, down at the motor terminal box'},
        'reach': {'eye': [-352.0, -322.0, 128.0], 'target': [-375.0, -282.0, 88.0], 'hfov': 62, 'note': 'beside the lever-side end of the push bar, past the trunk of the dummy, at the box'}}
def Rx(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Rz(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def M4(R, piv): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = piv - R @ piv; return M
def lid_m(deg): return M4(Rx(deg), HINGE)
def knob_m(turn): return M4(Rz(turn), np.array([KNOBC[0], KNOBC[1], 0.0]))
def ctg_m(up): M = np.eye(4); M[2, 3] = up; return M
STATES = {'closed': (0.0, 0.0, 0.0), 'released': (0.0, 90.0, 0.0), 'open': (LID_OPEN, 90.0, 0.0), 'pulled': (LID_OPEN, 90.0, PULL)}        # lid deg, knob turn deg, cartridge cm

def geometry():
    Z = np.load(SRC, allow_pickle=False); n = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = Z['pts'].astype(float); part = Z['part'].astype(str); piece = Z['piece'].astype(str); zone = Z['zone'].astype(str); isnew = Z['isNew'].astype(bool)
    C = jl(os.path.join(RET, 'data', 'cycle_retimed.json')); PARTS = C['mechanism']['parts']; MP = {p: np.array(C['mechanism']['frames'][PARK][i], float) for i, p in enumerate(PARTS)}; Mm = MP[MOD]
    faces = [pts[off[f]:off[f + 1]] for f in range(len(n))]
    def newell(P): return sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P)))
    tb = np.flatnonzero((part == MOD) & (piece == 'mq_m_terminal_box')); cen = np.concatenate([faces[f] for f in tb]).mean(0); SGN = float(np.sign(sum(np.sign(newell(faces[f]) @ (faces[f].mean(0) - cen)) for f in tb)))        # +1: face order gives the outward normal
    assert len(tb) == 6 and np.allclose(np.concatenate([faces[f] for f in tb]).min(0), [BX0, BY0, BZ0]) and np.allclose(np.concatenate([faces[f] for f in tb]).max(0), [BX1, BY1 , 87.0])
    ADD = []                                                                                    # (part, piece, zone, polygon)
    def quad(p, pc, zn, P, out):                                                                # P: 4 points; out: direction the face must look
        P = np.array(P, float); ADD.append((p, pc, zn, P if np.sign(newell(P) @ np.array(out, float)) == SGN else P[::-1]))
    def box(p, pc, zn, lo, hi, skip=(), inward=False):
        (x0, y0, z0), (x1, y1, z1) = lo, hi; s = -1.0 if inward else 1.0
        F = {'-x': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)), '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)), '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
             '+y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)), '-z': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)), '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
        for k, (P, o) in F.items():
            if k not in skip: quad(p, pc, zn, P, [s * v for v in o])
    def prism(p, pc, zn, cx, cy, r, z0, z1, k=8):
        a = [2 * math.pi * (i + 0.5) / k for i in range(k)]; ring = [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in a]
        for i in range(k): (ax, ay), (bx, by) = ring[i], ring[(i + 1) % k]; quad(p, pc, zn, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], ((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0))
        P = np.array([(x, y, z1) for x, y in ring]); ADD.append((p, pc, zn, P if np.sign(newell(P) @ np.array([0, 0, 1.0])) == SGN else P[::-1]))
    # ---- the open box on the motor (stays in the module mesh)
    box(MOD, 'mq_m_tbox_body', 'enamel_dark', (BX0, BY0, BZ0), (BX1, BY1, BZT), skip=('+z',)); ix0, ix1, iy0, iy1 = BX0 + WALL, BX1 - WALL, BY0 + WALL, BY1 - WALL
    box(MOD, 'mq_m_tbox_well', 'console', (ix0, iy0, FLOOR), (ix1, iy1, BZT), skip=('+z',), inward=True)                     # the floor of the well clears the crown of the motor (z 81.3)
    for (a, b) in (((BX0, BY0), (BX1, iy0)), ((BX0, iy1), (BX1, BY1)), ((BX0, iy0), (ix0, iy1)), ((ix1, iy0), (BX1, iy1))): quad(MOD, 'mq_m_tbox_rim', 'enamel_dark', [(a[0], a[1], BZT), (b[0], a[1], BZT), (b[0], b[1], BZT), (a[0], b[1], BZT)], (0, 0, 1))
    box(MOD, 'mq_m_tbox_socket', 'alloy', (-291.6, -358.6, FLOOR), (-284.4, -352.4, FLOOR + 0.6), skip=('-z',))
    for xa, xb in ((-292.6, -290.2), (-285.8, -283.4)): box(MOD, 'mq_m_tbox_hinge', 'alloy', (xa, BY0 - 0.8, 85.3), (xb, BY0, 86.9))
    # ---- lid: painted light, hinged on the wall side; knob: bare stem, handle-yellow wing; cartridge: dark body, handle-yellow pull bar
    box(LID, 'mq_t_lid', 'ceramic', (BX0 - 0.3, BY0, 85.7), (BX1 + 0.3, BY1 + 0.5, 86.5)); box(LID, 'mq_t_lid_lip', 'ceramic', (BX0 - 0.3, BY1 + 0.1, 84.6), (BX1 + 0.3, BY1 + 0.5, 85.7), skip=('+z',))
    for xa, xb in ((-290.2, -289.0), (-287.0, -285.8)): box(LID, 'mq_t_lid_leaf', 'alloy', (xa, BY0, 86.5), (xb, BY0 + 2.4, 86.7), skip=('-z',))
    prism(KNOB, 'mq_t_knob_stem_rnd', 'alloy', KNOBC[0], KNOBC[1], 0.75, 86.5, 87.3); box(KNOB, 'mq_t_knob_wing', 'rail', (KNOBC[0] - 1.9, KNOBC[1] - 0.5, 87.3), (KNOBC[0] + 1.9, KNOBC[1] + 0.5, 88.5))
    box(CTG, 'mq_t_relay_body', 'console', (-291.0, -358.0, FLOOR + 0.6), (-285.0, -353.0, 84.6)); box(CTG, 'mq_t_relay_pull', 'rail', (-289.6, -356.0, 84.6), (-286.4, -355.0, 85.2), skip=('-z',))
    keep = np.ones(len(n), bool); keep[tb] = False; zone2 = zone.copy(); lp = (part == FLK) & (piece == 'mr_a_lock_plate'); assert lp.sum() == 6 and set(zone[lp]) == {'rail'}; zone2[lp] = 'ring'
    idx = np.flatnonzero(keep); PH = placeholder(Mm)
    allp = [faces[f] for f in idx] + [a[3] for a in ADD] + [q for _, q in PH]
    np.savez_compressed(NPZ, n=np.array([len(p) for p in allp]), pts=np.concatenate(allp), part=np.r_[part[idx], [a[0] for a in ADD], [k for k, _ in PH]], piece=np.r_[piece[idx], [a[1] for a in ADD], ['ph_block'] * len(PH)],
                        zone=np.r_[zone2[idx], [a[2] for a in ADD], ['seat'] * len(PH)], isNew=np.r_[isnew[idx], np.ones(len(ADD) + len(PH), bool)])
    # ---- checks: the three new parts through their strokes against everything else, parked on the cart and (module frame) in the bay
    def tris(polys): return np.array([[P[0], P[q], P[q + 1]] for P in polys for q in range(1, len(P) - 1)], float).reshape(-1, 3, 3)
    def seg_hits(E0, E1, T):
        v0 = T[:, 0]; e1 = T[:, 1] - v0; e2 = T[:, 2] - v0; d = (E1 - E0)[:, None, :]; p = np.cross(d, e2[None]); det = (e1[None] * p).sum(-1); ok = np.abs(det) > 1e-10; inv = 1.0 / np.where(ok, det, 1.0); tv = E0[:, None, :] - v0[None]
        u = (tv * p).sum(-1) * inv; q = np.cross(tv, e1[None]); v = (d * q).sum(-1) * inv; t = (e2[None] * q).sum(-1) * inv; eps = 1e-6
        return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
    def crossing(A, B): return int(seg_hits(A[:, [0, 1, 2]].reshape(-1, 3), A[:, [1, 2, 0]].reshape(-1, 3), B).sum() + seg_hits(B[:, [0, 1, 2]].reshape(-1, 3), B[:, [1, 2, 0]].reshape(-1, 3), A).sum())
    def samples(T, step=0.5):
        out = []
        for t in T:
            e = max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0])); q = max(1, int(math.ceil(e / step))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = (i + j) <= q; out.append(np.stack([1 - (i[m] + j[m]) / q, i[m] / q, j[m] / q], 1) @ t)
        return np.concatenate(out)
    at = lambda T, M: T @ M[:3, :3].T + M[:3, 3]; NEWT = {p: tris([a[3] for a in ADD if a[0] == p]) for p in (LID, KNOB, CTG)}
    # world scene at the parked frame: every installed piece (module without its old box, with the new open box), near the pump
    WORLD = {}
    for f in idx:
        if part[f].startswith('PV_'): continue
        P = faces[f]; Mx = MP.get(part[f]); P = P if Mx is None else P @ Mx[:3, :3].T + Mx[:3, 3]
        if (P.max(0) >= [-402, -335, 30]).all() and (P.min(0) <= [-330, -205, 150]).all(): WORLD.setdefault(part[f].replace('SM_TL26_', '') + '/' + piece[f], []).append(P)
    for a in ADD:
        if a[0] == MOD: WORLD.setdefault('ServiceModule/' + a[1], []).append(a[3] @ Mm[:3, :3].T + Mm[:3, 3])
    WORLD = {k: tris(v) for k, v in WORLD.items()}
    def near_pts(k, lo_, hi_, pad):                                                             # samples of piece k near a box: triangles are filtered first, big room faces are never sampled whole
        B = WORLD[k]; B = B[(B.max(1) >= lo_ - pad).all(1) & (B.min(1) <= hi_ + pad).all(1)]; B = B[np.linalg.norm(np.cross(B[:, 1] - B[:, 0], B[:, 2] - B[:, 0]), axis=1) < 5000.0]                    # faces above 2500 cm2 (room panels) are left to the crossing test
        if not len(B): return np.zeros((0, 3))
        q = samples(B, 0.6); return q[((q >= lo_ - pad) & (q <= hi_ + pad)).all(1)]
    def pose(lid, turn, up): L = lid_m(lid); return {LID: Mm @ L, KNOB: Mm @ L @ knob_m(turn), CTG: Mm @ ctg_m(up)}
    SWEEP = [('lid opening, knob released', [(a, 90.0, 0.0) for a in np.linspace(0, LID_OPEN, 21)]), ('knob turning, lid closed', [(0.0, t, 0.0) for t in np.linspace(0, 90, 10)]), ('cartridge pulled, lid open', [(LID_OPEN, 90.0, u) for u in np.linspace(0, PULL, 10)])]
    ALLOW = {(LID, 'ServiceModule/mq_m_tbox_hinge'): 'hinge leaves sit on the hinge barrels', (CTG, 'ServiceModule/mq_m_tbox_socket'): 'cartridge stands on its socket'}; CHK = []
    for name, steps in SWEEP:
        hit = {}; gap = {}
        for st in steps:
            Mw = pose(*st); T = {p: at(NEWT[p], Mw[p]) for p in NEWT}
            for p, A in T.items():
                amin, amax = A.min((0, 1)), A.max((0, 1)); As = samples(A, 0.5)
                for k, B in WORLD.items():
                    if k.startswith('PV_') or not ((B.max((0, 1)) >= amin - 8).all() and (B.min((0, 1)) <= amax + 8).all()): continue
                    if crossing(A, B): hit.setdefault((p, k), []).append([r3(v) for v in st]); continue
                    pad = min(8.0, gap.get((p, k), 8.0) + 0.3); q = near_pts(k, amin, amax, pad)                # only samples that could beat the best gap so far
                    if len(q): g = min(float(np.sqrt(((As[s:s + 200, None, :] - q[None]) ** 2).sum(-1).min())) for s in range(0, len(As), 200)); gap[(p, k)] = min(gap.get((p, k), 1e9), g)
            for a_, b_ in ((LID, CTG), (KNOB, CTG), (LID, KNOB)):
                if crossing(T[a_], T[b_]) and not (a_ == LID and b_ == KNOB): hit.setdefault((a_, b_), []).append([r3(v) for v in st])
        CHK.append({'stroke': name, 'steps': len(steps), 'crossings': [{'part': p, 'against': k, 'states(lid deg, knob deg, cartridge cm)': v[:3], 'count': len(v), 'allowed': ALLOW.get((p, k))} for (p, k), v in hit.items()],
                    'closest(not the box itself)': sorted([{'part': p, 'against': k, 'minGapCm': r3(g)} for (p, k), g in gap.items() if 'tbox' not in k], key=lambda r: r['minGapCm'])[:8]})
    bad = [c for s in CHK for c in s['crossings'] if not c['allowed']]
    # extents: does anything leave the box of the module as installed
    oldmod = np.concatenate([faces[f] for f in np.flatnonzero(part == MOD)]); env = (oldmod.min(0), oldmod.max(0)); ext = {}
    for nm, st in STATES.items():
        Mw = {LID: lid_m(st[0]), KNOB: lid_m(st[0]) @ knob_m(st[1]), CTG: ctg_m(st[2])}; P = np.concatenate([at(NEWT[p], Mw[p]).reshape(-1, 3) for p in NEWT]); ext[nm] = {'min': [r3(v) for v in P.min(0)], 'max': [r3(v) for v in P.max(0)], 'insideModuleBox': bool((P.min(0) >= env[0] - 1e-6).all() and (P.max(0) <= env[1] + 1e-6).all())}
    # placeholder: reach and clearances (block dummy)
    PHT = {}
    for k, q in PH: PHT.setdefault(k, []).append(q)
    phrep = {}
    for k, polys in PHT.items():
        A = tris(polys); As = samples(A, 1.5); near = []
        for kk, B in WORLD.items():
            if kk not in ('CartYoke/mr_a_pushbar', 'CartYoke/mr_a_upright', 'CartYoke/mr_a_cross', 'CartYoke/mr_a_fork_prong', 'ServiceModule/mq_m_front_bar', 'ServiceModule/mq_m_handle', 'ServiceModule/mq_m_rear_bar', 'ServiceModule/mq_m_discharge_elbow', 'ServiceCart/mh_b_beam_end', 'CartLatch/mh_b_pedal', 'CartFloorLock/mr_a_lock_plate'): continue
            q = near_pts(kk, As.min(0), As.max(0), 10.0)
            if len(q): aa = As[((As >= q.min(0) - 10) & (As <= q.max(0) + 10)).all(1)]; near.append({'against': kk, 'minGapCm': r3(min([float(np.sqrt(((aa[s:s + 400, None, :] - q[None]) ** 2).sum(-1).min())) for s in range(0, len(aa), 400)] or [99.0])), 'crossing': bool(crossing(A, B))})
        phrep[k] = sorted(near, key=lambda r: r['minGapCm'])
    # ---- transforms, replacement list, shots
    Wst = {nm: {p: np.round(M, 6).tolist() for p, M in pose(*st).items()} for nm, st in STATES.items()}
    jd({'schema': 'tl26-cart-service-finish/1', 'frame': 'ship frame, UE cm; rows as in cycle.json', 'rule': 'the three new parts ride on SM_TL26_ServiceModule: world = module matrix @ own motion; own motion is given in the authored frame of the module (pump in the bay)',
        'ownMotion': {LID: {'hinge': {'point': HINGE.tolist(), 'axis': [1, 0, 0]}, 'closedDeg': 0.0, 'openDeg': LID_OPEN}, KNOB: {'rides': LID, 'turnAxis': {'point': [KNOBC[0], KNOBC[1], 0.0], 'axis': [0, 0, 1]}, 'lockedDeg': 0.0, 'releasedDeg': 90.0}, CTG: {'slide': [0, 0, 1], 'seatedCm': 0.0, 'pulledCm': PULL}},
        'states(lid deg, knob deg, cartridge cm)': STATES, 'moduleAtParkedFrame': {'clockFrame': PARK, 'matrix': np.round(Mm, 6).tolist()}, 'worldAtParkedFrame': Wst,
        'note': 'the 238-frame clock is not changed: in every frame of it the three parts take the module matrix of that frame (state closed)'}, 'data/transforms.json')
    cnt = lambda p: int(sum(len(a[3]) - 2 for a in ADD if a[0] == p))
    jd({'install': [{'asset': MOD, 'action': 're-import under the same name (private re-issue)', 'change': 'piece mq_m_terminal_box (6 faces, 12 triangles) removed; open box added: mq_m_tbox_body, _well, _rim, _socket, _hinge (%d triangles); every other face unchanged' % cnt(MOD)},
                    {'asset': FLK, 'action': 're-import under the same name (private re-issue)', 'change': 'UV only: the 6 faces of mr_a_lock_plate move from swatch rail to swatch ring; geometry identical'},
                    {'asset': LID, 'action': 'new', 'triangles': cnt(LID)}, {'asset': KNOB, 'action': 'new', 'triangles': cnt(KNOB)}, {'asset': CTG, 'action': 'new', 'triangles': cnt(CTG)}],
        'rollback': ['re-import SM_TL26_ServiceModule and SM_TL26_CartFloorLock from their current sources (candidate-machinery-handover-b / candidate-machinery-cart-return-a)', 'delete the three new assets'], 'material': 'no new texture or material: one slot MI_TL26_Surface, UVMap on the P0 swatch atlas, UV1 box projection',
        'collision': 'not changed and not proposed: lid, knob and cartridge are graphics inside the box of the module', 'notChanged': ['cart frame, yoke, castors, latch, pedal pivots', 'the 238-frame matrices', 'fixed boxes']}, 'data/replacement.json')
    hide_ph = lambda keepk: [k for k in PHT if k != keepk] + ['PV_RollMark_DockFar', 'PV_RollMark_DockLever', 'PV_RollMark_PedalFar', 'PV_RollMark_PedalLever']
    def shot(name, cam, st, ph, note): return {'name': name, 'kind': 'look', 'eye': CAMS[cam]['eye'], 'target': CAMS[cam]['target'], 'hfov': CAMS[cam]['hfov'], 'tags': [TAG], 'state': {'door_machinery': 't1'}, 'xf': dict({p: M.tolist() for p, M in MP.items()}, **Wst[st]), 'hide': hide_ph(ph), 'tint': [ph] if ph else [], 'exposure': 0.0, 'note': note + '; ' + CAMS[cam]['note']}
    SH = [shot('after_door', 'door', 'closed', None, 'after, parked'), shot('after_stand', 'stand', 'closed', None, 'after, parked'), shot('after_kneel', 'kneel', 'closed', None, 'after, parked'),
          shot('svc_1_near', 'service', 'closed', 'PV_Placeholder1', 'service key 1: at the cart, box closed and locked'), shot('svc_2_release', 'reach', 'released', 'PV_Placeholder2', 'service key 2: leaning over the bar, knob turned a quarter'),
          shot('svc_3_pull', 'reach', 'pulled', 'PV_Placeholder3', 'service key 3: lid open, relay cartridge lifted 9 cm'), shot('svc_4_reset', 'reach', 'closed', 'PV_Placeholder4', 'service key 4: cartridge seated, lid down, knob locked'),
          shot('svc_3_door', 'door', 'pulled', 'PV_Placeholder3', 'service key 3 from the door station'), shot('svc_open_stand', 'stand', 'pulled', None, 'lid open and cartridge lifted, nobody in the picture')]
    jd({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, 'data/shots.json', indent=None)
    jd({'workOrder': 'ZG-TL26-CART-SERVICE-FINISH', 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'parkedFrame': PARK, 'faceOrderSign': SGN, 'strokes': CHK, 'unallowedCrossings': len(bad), 'extents(module frame)': {'moduleBoxAsInstalled': {'min': [r3(v) for v in env[0]], 'max': [r3(v) for v in env[1]]}, 'newParts': ext},
        'floorLockPlate': {'faces': int(lp.sum()), 'geometryChanged': False, 'zone': 'rail -> ring'}, 'moduleFacesKept': int(((part == MOD) & keep).sum()), 'moduleFacesRemoved': 6, 'placeholder': {'what': 'block dummy for scale and clearance only, not a crew member', 'dims': PHD, 'closest': phrep, 'reach': PHR},
        'method': 'crossings: triangle edges against triangles, exact; gaps: samples <= 0.6 cm, +-0.5 cm', 'inputs': {'pieces_roll.npz': sha(SRC), 'cycle_retimed.json': sha(os.path.join(RET, 'data', 'cycle_retimed.json')), 'r4_build_bl.py': sha(R4)}}, 'data/check.json')
    print('SF', json.dumps({'sign': SGN, 'added': {p: cnt(p) for p in (MOD, LID, KNOB, CTG)}, 'bad': bad, 'chk': CHK, 'ext': ext, 'ph': phrep, 'reach': PHR}, default=str), flush=True)

PHD = {'statureCm': 174, 'hipCm': 90, 'shoulderCm': 142, 'upperArmCm': 29, 'forearmCm': 26, 'handCm': 17, 'from': 'lengths of the engineer figure (ART-GP-006 r3); blocks only'}; PHR = {}
def placeholder(Mm):
    out = []; wp = lambda p: Mm[:3, :3] @ np.array(p, float) + Mm[:3, 3]
    def seg(k, a, b, w, d):                                                                     # block from a to b, w wide (ship y where it can), d deep
        a, b = np.array(a, float), np.array(b, float); ax = nz(b - a); side = np.array([0, 1.0, 0]); side = nz(side - (side @ ax) * ax) if abs(ax @ side) < 0.95 else np.array([1.0, 0, 0]); fw = np.cross(ax, side); c = []
        for e in (a, b): c.append([e + side * sx * w / 2 + fw * sf * d / 2 for sx, sf in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for i in range(4): out.append((k, np.array([c[0][i], c[0][(i + 1) % 4], c[1][(i + 1) % 4], c[1][i]])))
        out.append((k, np.array(c[0][::-1]))); out.append((k, np.array(c[1])))
    def arm(k, sh, hand_tip, down=True, out=False):                                             # out: elbow carried sideways (-y) instead of down, used when leaning over the bar (an elbow hanging down crossed the end of the push bar)
        tip = np.array(hand_tip, float); sh = np.array(sh, float); hd = nz(tip - sh); hd = nz(hd + np.array([0, 0, -0.6])) if down else hd; wr = tip - hd * 17.0; v = wr - sh; d = np.linalg.norm(v); L1, L2 = 29.0, 26.0; reach = d / (L1 + L2); d = min(d, 0.999 * (L1 + L2)); u = v / np.linalg.norm(v)
        a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - a * a, 0)); pole = np.array([0.0, -1.0, 0.25]) if out else np.array([0.5, 0, -1.0]); pole = nz(pole - (pole @ u) * u); el = sh + u * a + pole * h; seg(k, sh, el, 8, 8); seg(k, el, wr, 7, 7); seg(k, wr, tip, 9, 4); return r3(reach)
    def figure(k, px, py, lean, rt, lt):
        lean_ = math.radians(lean); pel = np.array([px, py, 92.0]); up = np.array([-math.sin(lean_), 0, math.cos(lean_)]); chest = pel + up * 50.0; seg(k, pel + up * -6, chest, 34, 19); seg(k, chest + up * 4, chest + up * 26, 16, 19)
        for sy in (-9.5, 9.5): seg(k, pel + np.array([0, sy, -4]), np.array([px + 6.0, py + sy, 9.0]), 13, 14); seg(k, np.array([px + 6.0, py + sy, 9.0]), np.array([px + 6.0, py + sy, 0.3]), 11, 11); seg(k, np.array([px + 12.0, py + sy, 2.5]), np.array([px - 14.0, py + sy, 2.5]), 10, 5)
        shr, shl = chest + np.array([0, -19.0, 0]), chest + np.array([0, 19.0, 0]); PHR[k] = {'pelvis': [px, py, 92.0], 'leanDeg': lean, 'rightArmReach(1 = straight)': arm(k, shr, rt, rt[2] < shr[2] - 20, lean > 30), 'leftArmReach(1 = straight)': arm(k, shl, lt, lt[2] < shl[2] - 20)}
    knob = wp([KNOBC[0], KNOBC[1], 88.6]); tab = wp([-288.0, -355.5, 85.4 + PULL]); bar = np.array([-354.0, -252.0, 105.4]); thigh = np.array([-333.5, -262.0, 70.0])                 # keys 2 and 3: left hand braced on the own thigh (an arm folded down to the push bar crossed the bar)
    figure('PV_Placeholder1', -305.0, -272.0, 6.0, [-312.0, -293.0, 78.0], bar + np.array([0, 0, 0.2])); figure('PV_Placeholder2', -327.0, -272.0, 36.0, knob, thigh)
    figure('PV_Placeholder3', -327.0, -272.0, 36.0, tab, thigh); figure('PV_Placeholder4', -320.0, -272.0, 22.0, knob + np.array([6.0, 0, 9.0]), bar); return out

def blender(mode):
    argv0 = sys.argv
    if mode == 'export': sys.argv = [argv0[0], '--', P0, NPZ, OUT, TAG, 'export:%s:TL26_cart_service_finish' % ','.join((MOD, FLK, LID, KNOB, CTG))]
    else:
        names = AV[4] if len(AV) > 4 else ','.join(s['name'] for s in jl(os.path.join(OUT, 'data', 'shots.json'))['shots']); sys.argv = [argv0[0], '--', P0, NPZ, OUT, TAG, 'render:%s:%s' % (AV[3] if len(AV) > 3 else '48', names), os.path.join(OUT, 'data', 'shots.json')]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    if mode == 'render':
        for nm in names.split(','): shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_look_%s.png' % (nm, TAG)), os.path.join(OUT, 'service' if nm.startswith('svc') else 'after', nm + '.png')); print('SF_FRAME', nm, flush=True)
if MODE == 'geometry': geometry()
else: blender(MODE)
print('SF_DONE', MODE, flush=True)
