# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 泵继电器更换过程 (Claude, ZG-TL26-CART-RELAY-EXCHANGE.1)
# Read only: candidate-cart-service-finish/data/pieces_finish.npz (frozen base), candidate-cart-operator-retime (238-frame clock), candidate-machinery-cart-return-a/source/r4_build_bl.py, staging-p0.
#   geometry: <blender python> -B rx_build.py <ART-SHIP-TL26-survey-v1 dir> <out dir> geometry   -> data/*.json, data/pieces_relay.npz, work/preview_*.png (numpy flat previews, not delivered)
#   export:   blender --background --factory-startup --python rx_build.py -- <art> <out> export   -> fbx/, blend/
#   render:   blender ... -- <art> <out> render <samples> <name,name,...>
# Frame of the box parts: the authored frame of the pump module (x along the shaft, +y = operator side when parked, z up). World (ship, UE cm) at the parked frame = module matrix x authored.
import sys, os, json, math, hashlib, shutil, zlib, struct
sys.dont_write_bytecode = True
import numpy as np
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART, OUT = os.path.abspath(AV[0]), os.path.abspath(AV[1]); MODE = AV[2]
if os.path.basename(OUT) != 'candidate-cart-relay-exchange' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-relay-exchange')
SF = os.path.join(ART, 'candidate-cart-service-finish'); RET = os.path.join(ART, 'candidate-cart-operator-retime'); CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py')
SRC = os.path.join(SF, 'data', 'pieces_finish.npz'); CYC = os.path.join(RET, 'data', 'cycle_retimed.json'); NPZ = os.path.join(OUT, 'data', 'pieces_relay.npz'); TAG = 'rx'
for d in ('data', 'work', 'logs'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
jl = lambda p: json.load(open(p, encoding='utf-8'))
def jd(o, rel, indent=1): json.dump(o, open(os.path.join(OUT, rel), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
r3 = lambda v: round(float(v), 3) + 0.0; nz = lambda v: np.asarray(v, float) / np.linalg.norm(v); PARK = 100
MOD, LID, KNOB0, CTG0 = 'SM_TL26_ServiceModule', 'SM_TL26_PumpBoxLid', 'SM_TL26_PumpBoxKnob', 'SM_TL26_PumpRelayCartridge'          # KNOB0 / CTG0: service-finish parts this package replaces
SEAT, LATCH, PLUG, GRIP = 'SM_TL26_PumpRelaySeat', 'SM_TL26_PumpBoxLatch', 'SM_TL26_PumpRelayPlug', 'SM_TL26_PumpRelayPlugGrip'
BX0, BX1, BY0, BY1, BZT = -294.0, -282.0, -360.5, -350.5, 85.6; FLOOR = 81.7; HINGE = np.array([0.0, BY0, 86.1]); KC = np.array([-288.0, -355.5]); LID_OPEN = 100.0
PC = np.array([-288.0, -355.5, 83.45]); HG = np.array([0.0, -355.5, 84.8]); TONGUE = 7.3                                              # plug centre, grip hinge (axis x), tongue length from the knob axis
DOOR = {'eye': [-150.0, -270.0, 162.0], 'target': [-330.0, -272.0, 72.0], 'hfov': 76}
def Rx(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Rz(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def M4(R, piv): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(piv, float) - R @ np.asarray(piv, float); return M
def lid_m(deg): return M4(Rx(deg), HINGE)
def knob_m(turn): return M4(Rz(turn), [KC[0], KC[1], 0.0])
def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
# ---- the reversible service sub-sequence (30 fps, starts only with the cart parked); frame n and frame 200 - n are the same state
NF = 201; PHASES = [('rest: locked', 0, 6), ('unlock: knob a quarter turn', 6, 18), ('open the lid by the knob', 18, 42), ('hand from knob to grip', 42, 51), ('raise the grip', 51, 60), ('pull the plug out', 60, 78), ('present: key and contacts to the eye', 78, 93), ('hold: exchange point', 93, 100)]
def par(n):
    m = n if n <= 100 else 200 - n; f = lambda a, b: ease((m - a) / float(b - a))
    return {'knob': -90.0 * f(6, 18), 'lid': LID_OPEN * f(18, 42), 'grip': 90.0 * f(51, 60), 'lift': 9.0 * f(60, 78) + 7.0 * f(78, 93), 'shift': 8.0 * f(78, 93), 'tilt': 140.0 * f(78, 93)}
def mats(q):
    L = lid_m(q['lid']); K = L @ knob_m(q['knob']); T = np.eye(4); T[1, 3] = q.get('shift', 0.0); T[2, 3] = q.get('lift', 0.0); P = T @ M4(Rx(q.get('tilt', 0.0)), PC)
    if q.get('reversed'): P = P @ M4(Rz(180.0), PC)
    return {LID: L, LATCH: K, PLUG: P, GRIP: P @ M4(Rx(q.get('grip', 0.0)), HG)}
Q0 = {'knob': 0.0, 'lid': 0.0, 'grip': 0.0, 'lift': 0.0, 'shift': 0.0, 'tilt': 0.0}
def Q(**k): q = dict(Q0); q.update(k); return q
at = lambda T, M: T @ M[:3, :3].T + M[:3, 3]
def tris(polys): return np.array([[P[0], P[q], P[q + 1]] for P in polys for q in range(1, len(P) - 1)], float).reshape(-1, 3, 3)
def seg_hits(E0, E1, T, eps=1e-6):
    out = np.zeros((len(E0), len(T)), bool)
    if not len(E0) or not len(T): return out
    v0 = T[:, 0]; e1 = T[:, 1] - v0; e2 = T[:, 2] - v0
    for s in range(0, len(E0), 1500):
        a, b = E0[s:s + 1500], E1[s:s + 1500]; d = (b - a)[:, None, :]; p = np.cross(d, e2[None]); det = (e1[None] * p).sum(-1); ok = np.abs(det) > 1e-10; inv = 1.0 / np.where(ok, det, 1.0); tv = a[:, None, :] - v0[None]
        u = (tv * p).sum(-1) * inv; q = np.cross(tv, e1[None]); v = (d * q).sum(-1) * inv; t = (e2[None] * q).sum(-1) * inv
        out[s:s + 1500] = ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
    return out
def crossing(A, B):
    if not len(A) or not len(B): return 0
    lo, hi = A.min((0, 1)), A.max((0, 1)); B = B[(B.max(1) >= lo).all(1) & (B.min(1) <= hi).all(1)]
    if not len(B): return 0
    return int(seg_hits(A[:, [0, 1, 2]].reshape(-1, 3), A[:, [1, 2, 0]].reshape(-1, 3), B).sum() + seg_hits(B[:, [0, 1, 2]].reshape(-1, 3), B[:, [1, 2, 0]].reshape(-1, 3), A).sum())
def samples(T, step=0.3):
    out = []
    for t in T:
        e = max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0])); q = max(1, int(math.ceil(e / step))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = (i + j) <= q; out.append(np.stack([1 - (i[m] + j[m]) / q, i[m] / q, j[m] / q], 1) @ t)
    return np.concatenate(out) if out else np.zeros((0, 3))
def mingap(A, B, pad=4.0, step=0.25):                                                           # sampled, +-step; 99 when farther than pad
    if not len(A) or not len(B): return 99.0
    lo, hi = A.min((0, 1)), A.max((0, 1)); B = B[(B.max(1) >= lo - pad).all(1) & (B.min(1) <= hi + pad).all(1)]; B = B[np.linalg.norm(np.cross(B[:, 1] - B[:, 0], B[:, 2] - B[:, 0]), axis=1) < 5000.0]
    if not len(B): return 99.0
    a = samples(A, step); b = samples(B, step); b = b[((b >= lo - pad) & (b <= hi + pad)).all(1)]
    if not len(b): return 99.0
    return min(float(np.sqrt(((a[s:s + 300, None, :] - b[None]) ** 2).sum(-1).min())) for s in range(0, len(a), 300))

# ---- block dummy (placeholder for scale, reach and what a body hides; not a crew member)
DIM = {'statureCm': 174, 'hipCm': 92, 'eyeAboveHipCm': 70, 'shoulderAboveHipCm': 50, 'shoulderHalfWidthCm': 19, 'upperArmCm': 29, 'forearmCm': 26, 'handCm': 17, 'from': 'segment lengths of the engineer figure (ART-GP-006 r3); blocks only'}
SEGS = {'PV_Trunk': (56.0, 34.0, 19.0), 'PV_Head': (22.0, 16.0, 19.0), 'PV_LegR': (79.2288, 13.0, 14.0), 'PV_LegL': (79.2288, 13.0, 14.0), 'PV_ShinR': (8.7, 11.0, 11.0), 'PV_ShinL': (8.7, 11.0, 11.0), 'PV_FootR': (26.0, 10.0, 5.0), 'PV_FootL': (26.0, 10.0, 5.0),
        'PV_UpArmR': (29.0, 8.0, 8.0), 'PV_ForeArmR': (26.0, 7.0, 7.0), 'PV_HandR': (17.0, 9.0, 4.0), 'PV_UpArmL': (29.0, 8.0, 8.0), 'PV_ForeArmL': (26.0, 7.0, 7.0), 'PV_HandL': (17.0, 9.0, 4.0)}
def segm(a, b, side=(0, 1.0, 0)):                                                               # canonical block (z from 0 to L, x = width, y = depth) -> world
    a, b = np.asarray(a, float), np.asarray(b, float); ax = nz(b - a); side = np.asarray(side, float)
    if abs(ax @ nz(side)) > 0.95: side = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 0, 1.0])
    side = nz(side - (side @ ax) * ax); fw = np.cross(ax, side); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = side, fw, ax, a; return M
def stance(px, py, lean, pz=92.0):
    t = math.radians(lean); up = np.array([-math.sin(t), 0, math.cos(t)]); fwd = np.array([-math.cos(t), 0, -math.sin(t)]); pel = np.array([px, py, pz]); chest = pel + up * 50.0
    return {'pelvis': pel, 'up': up, 'chest': chest, 'eye': pel + up * 70.0 + fwd * 8.0, 'shR': chest + np.array([0, -19.0, 0]), 'shL': chest + np.array([0, 19.0, 0]), 'lean': lean}
def body(st):
    pel, up, chest = st['pelvis'], st['up'], st['chest']; px, py = pel[0], pel[1]; B = {'PV_Trunk': segm(pel - up * 6.0, chest), 'PV_Head': segm(chest + up * 4.0, chest + up * 26.0)}
    for s, sy in (('R', -9.5), ('L', 9.5)):
        B['PV_Leg' + s] = segm(pel + np.array([0, sy, -4.0]), [px + 6.0, py + sy, 9.0]); B['PV_Shin' + s] = segm([px + 6.0, py + sy, 9.0], [px + 6.0, py + sy, 0.3]); B['PV_Foot' + s] = segm([px + 12.0, py + sy, 2.5], [px - 14.0, py + sy, 2.5])
    return B
def arm(s, sh, G, a, side, pole, back=12.0):                                                    # hand block: wrist = G - a * back, tip = wrist + a * 17
    a = nz(a); sh = np.asarray(sh, float); wr = np.asarray(G, float) - a * back; v = wr - sh; d0 = np.linalg.norm(v); L1, L2 = 29.0, 26.0; d = min(d0, 0.999 * (L1 + L2)); u = v / d0
    if d < d0: wr = sh + u * d
    x = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - x * x, 0.0)); pole = np.asarray(pole, float); pole = nz(pole - (pole @ u) * u); el = sh + u * x + pole * h
    return {'PV_UpArm' + s: segm(sh, el), 'PV_ForeArm' + s: segm(el, wr), 'PV_Hand' + s: segm(wr, wr + a * 17.0, side)}, d0 / (L1 + L2)
def canon(name): L, w, d = SEGS[name]; return (-w / 2, -d / 2, 0.0), (w / 2, d / 2, L)

def load():
    Z = np.load(SRC, allow_pickle=False); n = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = Z['pts'].astype(float); G = {'n': n, 'off': off, 'pts': pts, 'part': Z['part'].astype(str), 'piece': Z['piece'].astype(str), 'zone': Z['zone'].astype(str), 'isNew': Z['isNew'].astype(bool)}
    G['faces'] = [pts[off[f]:off[f + 1]] for f in range(len(n))]; C = jl(CYC); G['PARTS'] = C['mechanism']['parts']; G['FR'] = np.array(C['mechanism']['frames'], float); G['events'] = C.get('events'); return G

def build(G):
    faces, part, piece = G['faces'], G['part'], G['piece']
    def newell(P): return sum(np.cross(P[i], P[(i + 1) % len(P)]) for i in range(len(P)))
    lb = np.flatnonzero((part == LID) & (piece == 'mq_t_lid')); assert len(lb) == 6; cen = np.concatenate([faces[f] for f in lb]).mean(0); SGN = float(np.sign(sum(np.sign(newell(faces[f]) @ (faces[f].mean(0) - cen)) for f in lb)))
    ADD = []
    def quad(p, pc, zn, P, out): P = np.array(P, float); ADD.append((p, pc, zn, P if np.sign(newell(P) @ np.array(out, float)) == SGN else P[::-1]))
    def box(p, pc, zn, lo, hi, skip=()):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        F = {'-x': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)), '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)), '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
             '+y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)), '-z': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)), '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))}
        for k, (P, o) in F.items():
            if k not in skip: quad(p, pc, zn, P, o)
    def prism(p, pc, zn, cx, cy, r, z0, z1, k=8):
        a = [2 * math.pi * (i + 0.5) / k for i in range(k)]; ring = [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in a]
        for i in range(k): (ax, ay), (bx, by) = ring[i], ring[(i + 1) % k]; quad(p, pc, zn, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], ((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0))
    kx, ky = KC
    # ---- latch: stem through the existing hole of the lid, bare tongue (points -x = locked, into the keeper), handle-yellow wing along the tongue
    prism(LATCH, 'mq_r_stem_rnd', 'alloy', kx, ky, 0.75, 86.5, 86.8); box(LATCH, 'mq_r_tongue', 'alloy', (kx - TONGUE, ky - 0.6, 86.8), (kx + 1.0, ky + 0.6, 87.2)); box(LATCH, 'mq_r_wing', 'rail', (kx - 1.9, ky - 0.5, 87.2), (kx + 1.9, ky + 0.5, 88.6), skip=('-z',))
    # ---- seat (fixed to the box, rides with the module): keeper for the tongue, stop for the released tongue, slotted socket with contact pads, guides with the key slot
    box(SEAT, 'mq_s_keeper_foot', 'alloy', (-296.0, ky - 1.0, 83.0), (BX0, ky + 1.0, 85.5), skip=('+x',)); box(SEAT, 'mq_s_keeper_post', 'alloy', (-296.0, ky - 1.0, 85.5), (-295.5, ky + 1.0, 87.8), skip=('-z',))
    box(SEAT, 'mq_s_keeper_hood', 'alloy', (-295.5, ky - 1.0, 87.4), (-294.5, ky + 1.0, 87.8), skip=('-x',)); box(SEAT, 'mq_s_keeper_cheek', 'alloy', (-295.5, ky - 1.0, 86.6), (-294.5, ky - 0.8, 87.4), skip=('-x', '+z'))
    box(SEAT, 'mq_s_stop_foot', 'alloy', (-287.3, BY1, 83.0), (-286.6, -349.1, 84.4), skip=('-y',)); box(SEAT, 'mq_s_stop_post', 'alloy', (-287.3, -349.7, 84.4), (-286.6, -349.1, 87.4), skip=('-z',))
    SX = [(-291.0, -290.0), (-288.6, -287.4), (-286.0, -285.0)]; SLX = [(-290.0, -288.6), (-287.4, -286.0)]; SLY = [(-357.0, -356.5), (-354.5, -354.0)]
    for ya, yb in ((-358.6, -357.0), (-356.5, -354.5), (-354.0, -352.4)): box(SEAT, 'mq_s_socket', 'alloy', (-291.0, ya, FLOOR), (-285.0, yb, FLOOR + 0.6), skip=('-z',))
    for ya, yb in SLY:
        for xa, xb in SX: box(SEAT, 'mq_s_socket', 'alloy', (xa, ya, FLOOR), (xb, yb, FLOOR + 0.6), skip=('-z', '-y', '+y'))
        for xa, xb in SLX: quad(SEAT, 'mq_s_contact_pad', 'ring', [(xa, ya, FLOOR + 0.05), (xb, ya, FLOOR + 0.05), (xb, yb, FLOOR + 0.05), (xa, yb, FLOOR + 0.05)], (0, 0, 1))
    for ya, yb in ((-358.6, -357.7), (-356.3, -355.2)): box(SEAT, 'mq_s_guide_key', 'alloy', (BX0 + 0.6, ya, FLOOR), (-291.1, yb, 84.6), skip=('-z', '-x'))
    box(SEAT, 'mq_s_guide_plain', 'alloy', (-284.9, -357.9, FLOOR), (BX1 - 0.6, -353.1, 84.6), skip=('-z', '+x'))
    # ---- plug: the body of the service-finish cartridge, a key lug on one side, four contact blades below
    box(PLUG, 'mq_p_body', 'console', (-291.0, -358.0, 82.3), (-285.0, -353.0, 84.6)); box(PLUG, 'mq_p_key_lug', 'console', (-291.8, -357.6, 82.3), (-291.0, -356.4, 84.6), skip=('+x',))
    for xa, xb in ((-289.9, -288.7), (-287.3, -286.1)):
        for ya, yb in ((-356.9, -356.6), (-354.4, -354.1)): box(PLUG, 'mq_p_blade', 'ring', (xa, ya, 81.8), (xb, yb, 82.3), skip=('+z',))
    for xa, xb in ((-290.6, -290.2), (-285.8, -285.4)): box(PLUG, 'mq_p_grip_lug', 'alloy', (xa, -355.9, 84.6), (xb, -355.1, 85.0), skip=('-z',))
    # ---- grip: a plate that lies on the plug under the lid and stands up for a pinch
    box(GRIP, 'mq_g_plate', 'rail', (-290.2, -355.5, 84.6), (-285.8, -352.7, 85.0)); box(GRIP, 'mq_g_lip', 'rail', (-290.2, -353.0, 85.0), (-285.8, -352.7, 85.5), skip=('-z',))
    for nm in SEGS: lo, hi = canon(nm); box(nm, 'ph_block', 'seat', lo, hi)
    G['ADD'] = ADD; G['SGN'] = SGN
    drop = (part == KNOB0) | (part == CTG0) | ((part == MOD) & (piece == 'mq_m_tbox_socket')) | np.char.startswith(part, 'PV_Placeholder'); G['keep'] = ~drop
    G['removed'] = {'SM_TL26_PumpBoxKnob (all faces)': int((part == KNOB0).sum()), 'SM_TL26_PumpRelayCartridge (all faces)': int((part == CTG0).sum()), 'SM_TL26_ServiceModule/mq_m_tbox_socket': int(((part == MOD) & (piece == 'mq_m_tbox_socket')).sum()), 'PV_Placeholder1..4': int(np.char.startswith(part, 'PV_Placeholder').sum())}
    idx = np.flatnonzero(G['keep']); allp = [faces[f] for f in idx] + [a[3] for a in ADD]
    np.savez_compressed(NPZ, n=np.array([len(p) for p in allp]), pts=np.concatenate(allp), part=np.r_[part[idx], [a[0] for a in ADD]], piece=np.r_[piece[idx], [a[1] for a in ADD]], zone=np.r_[G['zone'][idx], [a[2] for a in ADD]], isNew=np.r_[G['isNew'][idx], np.ones(len(ADD), bool)])
    G['T'] = {p: tris([a[3] for a in ADD if a[0] == p]) for p in (LATCH, SEAT, PLUG, GRIP) + tuple(SEGS)}; G['T'][LID] = tris([faces[f] for f in idx if part[f] == LID])
    G['PT'] = {(a[0], a[1]): tris([b[3] for b in ADD if b[0] == a[0] and b[1] == a[1]]) for a in ADD}
    for pc in ('mq_t_lid', 'mq_t_lid_lip', 'mq_t_lid_leaf'): G['PT'][(LID, pc)] = tris([faces[f] for f in idx if part[f] == LID and piece[f] == pc])
    return G

def world(G, frame=PARK, box=((-402, -350, -1), (-296, -190, 178))):                           # every installed piece near the cart at one frame of the clock, without the four moving box parts; new seat included
    if 'PW' not in G:
        faces, part, piece = G['faces'], G['part'], G['piece']; D = {}
        for f in np.flatnonzero(G['keep']):
            if part[f].startswith('PV_') or part[f] == LID: continue
            D.setdefault((part[f], piece[f]), []).append(faces[f])
        for a in G['ADD']:
            if a[0] == SEAT: D.setdefault((MOD, '=' + a[1]), []).append(a[3])
        G['PW'] = [(('PumpRelaySeat/' + pc[1:]) if pc.startswith('=') else (p.replace('SM_TL26_', '') + '/' + pc), p, tris(v)) for (p, pc), v in D.items()]
    MP = {p: G['FR'][frame][i] for i, p in enumerate(G['PARTS'])}; W = {}; lo, hi = np.array(box[0], float), np.array(box[1], float)
    for k, p, t in G['PW']:
        Mx = MP.get(p); t = t if Mx is None else at(t, Mx); m = (t.max(1) >= lo).all(1) & (t.min(1) <= hi).all(1)
        if m.any(): W[k] = t[m]
    return W, MP
def visible(eye, pts, occ):                                                                    # share of points reached by a straight line from the eye
    if not len(pts): return 0.0
    eye = np.asarray(eye, float); d = pts - eye; E1 = eye + d * (1 - 0.04 / np.maximum(np.linalg.norm(d, axis=1), 1e-9))[:, None]; lo, hi = np.minimum(pts.min(0), eye), np.maximum(pts.max(0), eye); T = occ[(occ.max(1) >= lo).all(1) & (occ.min(1) <= hi).all(1)]
    return float((~seg_hits(np.repeat(eye[None], len(pts), 0), E1, T, eps=1e-7).any(1)).mean())

ZC = {'enamel': (0.42, 0.50, 0.45), 'enamel_dark': (0.20, 0.22, 0.22), 'ceramic': (0.80, 0.80, 0.76), 'alloy': (0.60, 0.62, 0.64), 'ring': (0.80, 0.80, 0.82), 'rail': (0.88, 0.68, 0.22), 'gasket': (0.10, 0.10, 0.10), 'console': (0.30, 0.32, 0.34), 'graphite': (0.15, 0.15, 0.16), 'seat': (0.85, 0.42, 0.16)}
def camera(eye, target, hfov, W=1280, H=720):
    eye, target = np.asarray(eye, float), np.asarray(target, float); f = nz(target - eye); r = nz([-f[1], f[0], 0.0]); u = nz(np.array([0, 0, 1.0]) - f[2] * f); k = (W / 2) / math.tan(math.radians(hfov) / 2)
    def proj(P): q = np.asarray(P, float) - eye; z = q @ f; return np.stack([W / 2 + k * (q @ r) / z, H / 2 - k * (q @ u) / z, z], -1)
    return proj
def preview(path, eye, target, hfov, items, W=640, H=360):                                     # items: (triangles, rgb); numpy z-buffer, flat colour: a working picture only
    proj = camera(eye, target, hfov, W, H); img = np.full((H, W, 3), 0.55); zb = np.full((H, W), 1e9); Lg = nz([0.3, -0.4, 0.85])
    for T, col in items:
        if not len(T): continue
        S = proj(T.reshape(-1, 3)).reshape(-1, 3, 3); nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nl = np.linalg.norm(nrm, axis=1); sh = 0.45 + 0.55 * np.abs((nrm / np.maximum(nl, 1e-12)[:, None]) @ Lg)
        for t in range(len(T)):
            s = S[t]
            if (s[:, 2] < 3.0).any(): continue
            x0, x1 = int(max(0, math.floor(s[:, 0].min()))), int(min(W - 1, math.ceil(s[:, 0].max()))); y0, y1 = int(max(0, math.floor(s[:, 1].min()))), int(min(H - 1, math.ceil(s[:, 1].max())))
            if x0 > x1 or y0 > y1: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); d = (s[1, 1] - s[2, 1]) * (s[0, 0] - s[2, 0]) + (s[2, 0] - s[1, 0]) * (s[0, 1] - s[2, 1])
            if abs(d) < 1e-9: continue
            a = ((s[1, 1] - s[2, 1]) * (xs - s[2, 0]) + (s[2, 0] - s[1, 0]) * (ys - s[2, 1])) / d; b = ((s[2, 1] - s[0, 1]) * (xs - s[2, 0]) + (s[0, 0] - s[2, 0]) * (ys - s[2, 1])) / d; c = 1 - a - b; m = (a >= 0) & (b >= 0) & (c >= 0)
            if not m.any(): continue
            z = 1.0 / (a / s[0, 2] + b / s[1, 2] + c / s[2, 2]); sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= z < sub; sub[m] = z[m]; img[y0:y1 + 1, x0:x1 + 1][m] = np.array(col) * sh[t]
    raw = b''.join(b'\x00' + (np.clip(img[y], 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).tobytes() for y in range(H))
    def ch(t, d): c = struct.pack('>I', len(d)) + t + d; return c + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))

def geometry():
    G = build(load()); W, MP = world(G); Mm = MP[MOD]; wp = lambda p: Mm[:3, :3] @ np.asarray(p, float) + Mm[:3, 3]; wv = lambda v: Mm[:3, :3] @ np.asarray(v, float); T = G['T']; PT = G['PT']
    STEPS = set(AV[3].split(',')) if len(AV) > 3 else {'survey', 'sweeps', 'gaps', 'clock'}
    def cached(name, fn):
        cp = os.path.join(OUT, 'work', 'cache_%s.json' % name)
        if name in STEPS or not os.path.exists(cp): jd(fn(), os.path.join('work', 'cache_%s.json' % name))
        return jl(cp)
    ALLW = np.concatenate(list(W.values())); zone_of = {}
    for f in np.flatnonzero(G['keep']): zone_of.setdefault(G['part'][f].replace('SM_TL26_', '') + '/' + G['piece'][f], G['zone'][f])
    for a in G['ADD']: zone_of.setdefault(a[0].replace('SM_TL26_', '') + '/' + a[1], a[2])
    def posed(q): M = mats(q); return {p: at(T[p], Mm @ M[p]) for p in (LID, LATCH, PLUG, GRIP)}, M
    def piece_w(p, pc, q): return at(PT[(p, pc)], Mm @ mats(q)[p])
    # ================= 1. survey: where a person can be, what the eye sees, what the hand reaches (nothing of the cart or the room is moved)
    lay = {k: [[r3(v) for v in W[k].min((0, 1))], [r3(v) for v in W[k].max((0, 1))]] for k in ('CartYoke/mr_a_pushbar', 'ServiceModule/mq_m_front_bar', 'ServiceModule/mq_m_handle', 'ServiceModule/mq_m_rear_bar', 'ServiceModule/mq_m_tbox_body', 'ServiceModule/mq_m_cheek', 'ServiceCart/mh_b_base', 'Interior_Crew/mq_face', 'Interior_Crew/ms_face', 'Interior_Crew/machinery_end_wall')}
    FEAT = {'knob wing': [(LATCH, 'mq_r_wing')], 'tongue': [(LATCH, 'mq_r_tongue')], 'keeper hood': [(SEAT, 'mq_s_keeper_hood')], 'release stop': [(SEAT, 'mq_s_stop_post')], 'grip plate': [(GRIP, 'mq_g_plate'), (GRIP, 'mq_g_lip')], 'key lug': [(PLUG, 'mq_p_key_lug')], 'key slot guides': [(SEAT, 'mq_s_guide_key')], 'contact blades': [(PLUG, 'mq_p_blade')], 'contact pads': [(SEAT, 'mq_s_contact_pad')]}
    def feat_pts(name, q, step=0.25):
        out = []
        for p, pc in FEAT[name]: out.append(samples(at(PT[(p, pc)], Mm) if p == SEAT else piece_w(p, pc, q), step))
        return np.concatenate(out)
    def scene(q, extra=()): P, _ = posed(q); return np.concatenate([ALLW] + list(P.values()) + list(extra))
    QS = {'locked': Q(), 'released': Q(knob=-90.0), 'lid open, grip up': Q(knob=-90.0, lid=LID_OPEN, grip=90.0), 'plug out': Q(knob=-90.0, lid=LID_OPEN, grip=90.0, lift=9.0), 'presented': par(100)}
    NEED = {'locked': ['knob wing', 'tongue', 'keeper hood'], 'released': ['knob wing', 'tongue', 'keeper hood', 'release stop'], 'lid open, grip up': ['grip plate', 'key lug', 'key slot guides'], 'plug out': ['grip plate', 'key lug', 'key slot guides'], 'presented': ['contact blades', 'key lug', 'contact pads']}
    SC = {k: scene(q) for k, q in QS.items()}
    def eye_report(eye): return {st: {ft: r3(visible(eye, feat_pts(ft, QS[st], 0.5), SC[st])) for ft in NEED[st]} for st in QS}
    A_ = {'lock': nz([-0.25, 0.9, -0.35]), 'unl': nz([-0.55, 0.65, -0.5]), 'lid': nz([-0.7, 0.45, -0.1]), 'grip': nz([-0.5, 0.55, -0.65]), 'insp': nz([-0.35, 0.7, 0.6])}
    def knob_pt(q): M = mats(q)[LATCH]; return wp(M[:3, :3] @ np.array([KC[0], KC[1], 88.6]) + M[:3, 3])
    def grip_pt(q): M = mats(q)[GRIP]; return wp(M[:3, :3] @ np.array([-288.0, -354.0, 85.0]) + M[:3, 3])
    REACH = {'knob, locked': (knob_pt(QS['locked']), A_['lock']), 'knob, lid open': (knob_pt(Q(knob=-90.0, lid=LID_OPEN)), A_['lid']), 'grip, seated': (grip_pt(QS['lid open, grip up']), A_['grip']), 'plug presented': (grip_pt(QS['presented']), A_['insp'])}
    CLR = ('CartYoke/mr_a_pushbar', 'CartYoke/mr_a_upright', 'CartYoke/mr_a_cross', 'ServiceCart/mr_a_sleeve', 'ServiceCart/mh_b_beam_end', 'CartLatch/mh_b_pedal', 'CartFloorLock/mr_a_lock_plate', 'ServiceModule/mq_m_front_bar', 'ServiceModule/mq_m_handle')
    def trial(px, py, lean, pz=92.0, legs=True):
        st = stance(px, py, lean, pz); B = body(st); bt = {k: at(T[k], M) for k, M in B.items() if legs or k in ('PV_Trunk', 'PV_Head')}; vis = eye_report(st['eye'])
        rc = {k: r3(np.linalg.norm((g - a * 12.0) - st['shR']) / 55.0) for k, (g, a) in REACH.items()}; cross = sorted({c for c in CLR for t in bt.values() if crossing(t, W[c])}); gapbar = r3(mingap(bt['PV_Trunk'], W['CartYoke/mr_a_pushbar'], pad=30.0, step=1.0))
        return {'pelvis': [px, py, pz], 'leanDeg': lean, 'eye': [r3(v) for v in st['eye']], 'eyeHeightCm': r3(st['eye'][2]), 'toeX': r3(px - 14.0) if legs else None, 'seen(share of surface points)': vis, 'minSeen': r3(min(v for d in vis.values() for v in d.values())),
                'rightArmReach(wrist distance / 55 cm)': rc, 'maxReach': max(rc.values()), 'bodyCrosses': cross, 'trunkToPushBarCm': gapbar}
    PY = -282.0                                                                                 # the person stands square in front of the box
    def do_survey():
        SCAN = [trial(px, PY, ln) for px in (-326.0, -330.0, -334.0) for ln in (20.0, 25.0, 30.0)]
        ok = [s for s in SCAN if not s['bodyCrosses'] and s['maxReach'] <= 0.93 and s['trunkToPushBarCm'] >= 2.0 and s['minSeen'] >= 0.12]
        if not ok: jd({'scan': SCAN}, 'data/survey.json'); raise SystemExit('no standing stance passes; see data/survey.json')
        best = sorted(ok, key=lambda s: (s['leanDeg'], s['pelvis'][0]))[0]; ST = stance(best['pelvis'][0], PY, best['leanDeg']); EYE = ST['eye']
        ALT = {'kneeling on one knee at the pedal end, trunk upright (hip 50 cm)': trial(-332.0, PY, 0.0, 50.0, legs=False), 'kneeling, leaning 25 deg': trial(-332.0, PY, 25.0, 50.0, legs=False), 'standing upright one step back (the old stand picture)': trial(-299.0, PY, 0.0)}
        side = {'aisleY': [lay['Interior_Crew/mq_face'][0][1], lay['Interior_Crew/ms_face'][0][1]], 'cartY': [lay['ServiceCart/mh_b_base'][0][1], lay['ServiceCart/mh_b_base'][1][1]]}
        side['gapLeverSideCm'] = r3(side['cartY'][0] - side['aisleY'][0]); side['gapFarSideCm'] = r3(side['aisleY'][1] - side['cartY'][1]); side['note'] = 'no room to stand or kneel beside the cart: the only place for a person is the pedal end, behind the push bar'
        jd({'workOrder': 'ZG-TL26-CART-RELAY-EXCHANGE', 'what': 'geometry survey at the parked frame %d of the 238-frame clock; nothing of the cart, the push bar or the room is moved' % PARK, 'dummy': DIM, 'layout(world cm, min/max)': lay, 'besideTheCart': side,
            'method': 'eye = hip + 70 cm along the trunk + 8 cm forward; seen = share of 0.25 cm surface samples of a feature reached by a straight line from the eye (all faces counted, so a small box seen from above scores about 0.2..0.5); reach = shoulder to wrist distance over 55 cm; body = blocks',
            'chosen': best, 'chosenWhy': 'smallest lean, then closest, among standing stances with no body crossing, trunk at least 2 cm from the push bar, right arm reach <= 0.93 and every needed feature seen', 'standingScan': SCAN, 'otherPositions': ALT}, 'data/survey.json')
        print('RX survey chosen', json.dumps(best, default=str), flush=True)
        return best
    best = cached('survey', do_survey); ST = stance(best['pelvis'][0], PY, best['leanDeg']); EYE = ST['eye']
    # ================= 2. hands along the sequence (block dummy; the right hand works, the left rests on the push bar)
    BODY = body(ST); BODYT = {k: at(T[k], M) for k, M in BODY.items()}; barz = lay['CartYoke/mr_a_pushbar'][1][2]; LEFT, lreach = arm('L', ST['shL'], [-354.0, PY + 22.0, barz + 2.3], nz([-1.0, 0.0, 0.0]), (0, 1.0, 0), (0.1, 1.0, -0.3), back=8.5)
    AH = nz([0.0, 1.0, -0.35]); AP = nz([0.0, 1.0, -0.1])
    def lw(Mp, pt): return wp(Mp[:3, :3] @ np.asarray(pt, float) + Mp[:3, 3])
    def hand(n):                                                                                # the hand block lies flat, finger tips over the right end of the part it works (on edge it came nearer the eye and hid more)
        m = n if n <= 100 else 200 - n; q = par(n); M = mats(q)
        g_knob = lw(M[LATCH], [KC[0], KC[1], 88.6]) + np.array([0, -1.2, 1.9]); g_tip = lw(M[LATCH], [KC[0] - TONGUE + 0.6, KC[1], 87.2]) + np.array([0, -1.0, 2.3]); g_grip = lw(M[GRIP], [-286.2, -353.2, 85.5]) + np.array([1.5, -1.0, 2.3]); g_plug = lw(M[PLUG], PC) + np.array([0, -4.2, 0.5])
        w1 = ease((m - 18) / 5.0); w2 = ease((m - 42) / 9.0); w3 = ease((m - 78) / 15.0); g = g_knob * (1 - w1) + g_tip * w1; g = g * (1 - w2) + g_grip * w2; g = g * (1 - w3) + g_plug * w3; a = nz(AH * (1 - w3) + AP * w3)
        R, reach = arm('R', ST['shR'], g, a, (1.0, 0, 0), (0.15, -1.0, -0.25), back=17.0); return R, reach, g, a, ('knob wing' if m < 18 else ('tongue tip (lift tab)' if m < 46 else ('grip plate' if m < 86 else 'plug body')))
    # ================= 3. checks
    CHK = {}; hinge_ok = {(LID, 'ServiceModule/mq_m_tbox_hinge'): 'lid on its hinge knuckles: the open stop at 100 deg and the leaves; an install overlap that was already in candidate-cart-service-finish'}
    def sweep(name, states, movers, allow=(), expect_block=None):
        hits = {}; first = None
        for q in states:
            P, _ = posed(q); found = False
            for p in movers:
                for k, B in W.items():
                    if crossing(P[p], B):
                        if (p, k) in hinge_ok: hits.setdefault((p, k), [0, hinge_ok[(p, k)]])[0] += 1
                        else: hits.setdefault((p, k), [0, None])[0] += 1; found = True
                for p2 in (LID, LATCH, PLUG, GRIP):
                    if p2 != p and (p2 not in movers or p2 > p) and crossing(P[p], P[p2]): hits.setdefault((p, p2), [0, None])[0] += 1; found = True
            if found and first is None: first = {k: r3(v) for k, v in q.items() if k in ('knob', 'lid', 'grip', 'lift', 'shift', 'tilt')}
        bad = [{'part': p.replace('SM_TL26_', ''), 'against': k.replace('SM_TL26_', ''), 'steps': v[0]} for (p, k), v in hits.items() if v[1] is None]
        CHK[name] = {'steps': len(states), 'wrongCrossings': bad, 'installOverlaps': [{'part': p.replace('SM_TL26_', ''), 'against': k, 'steps': v[0], 'why': v[1]} for (p, k), v in hits.items() if v[1]], 'firstBlockedAt': first, 'expected': expect_block or 'free: no crossing'}
        print('RX sweep', name, 'bad', len(bad), 'first', first, flush=True); return bad, first
    lin = lambda a, b, k: [a + (b - a) * i / (k - 1.0) for i in range(k)]
    def do_sweeps():
        sweep('1 knob: locked to released, lid shut', [Q(knob=v) for v in lin(0, -90, 31)], [LATCH])
        sweep('2 lid: shut to 100 deg, tongue released, plug seated, grip down', [Q(knob=-90.0, lid=v) for v in lin(0, LID_OPEN, 41)], [LID, LATCH])
        sweep('3 grip: down to up, lid open', [Q(knob=-90.0, lid=LID_OPEN, grip=v) for v in lin(0, 90, 19)], [GRIP])
        sweep('4 plug: straight out 9 cm, grip up', [Q(knob=-90.0, lid=LID_OPEN, grip=90.0, lift=v) for v in lin(0, 9, 37)], [PLUG, GRIP])
        sweep('5 plug: presented to the eye (lift to 16 cm, 8 cm toward the operator, turned over 140 deg)', [par(n) for n in range(78, 101)], [PLUG, GRIP])
        sweep('6 whole sub-sequence, every frame 0..100 (101..200 mirror it)', [par(n) for n in range(0, 101)], [LID, LATCH, PLUG, GRIP])
        # what the hardware refuses (each must block)
        sweep('7 refuse: lid lifted with the tongue in the keeper', [Q(lid=v) for v in lin(0, 12, 49)], [LID, LATCH], expect_block='tongue meets the keeper hood within the first degrees')
        sweep('8 refuse: knob turned the wrong way from locked', [Q(knob=v) for v in lin(0, 30, 61)], [LATCH], expect_block='tongue meets the keeper cheek')
        sweep('9 refuse: knob turned past released', [Q(knob=v) for v in lin(-90, -120, 61)], [LATCH], expect_block='tongue meets the release stop')
        sweep('10 refuse: lid shut with the grip standing', [Q(knob=-90.0, grip=90.0, lid=v) for v in lin(LID_OPEN, 0, 101)], [LID, LATCH], expect_block='lid meets the standing grip')
        sweep('11 refuse: lid shut with the plug 1 cm short of its seat', [Q(knob=-90.0, lift=1.0, lid=v) for v in lin(LID_OPEN, 0, 101)], [LID, LATCH], expect_block='lid meets the grip lip of the unseated plug')
        sweep('12 refuse: plug put in turned end for end', [Q(knob=-90.0, lid=LID_OPEN, grip=90.0, lift=v, reversed=True) for v in lin(9, 0, 91)], [PLUG, GRIP], expect_block='key lug lands on the plain guide')
        sweep('13 refuse: lid shut on a tongue left in the locked direction', [Q(knob=0.0, lid=v) for v in lin(LID_OPEN, 0, 101)], [LID, LATCH], expect_block='tongue lands on the keeper hood from above')
        return dict(CHK)
    CHK.update(cached('sweeps', do_sweeps))
    # clearances that carry the design
    def do_gaps():
        def gp(p, pc, q, k, pc2=None): return r3(mingap(piece_w(p, pc, q), W[k] if pc2 is None else piece_w(k, pc2, q), pad=3.0, step=0.1))
        GAPS = {'tongue under the keeper hood (locked)': gp(LATCH, 'mq_r_tongue', Q(), 'PumpRelaySeat/mq_s_keeper_hood'), 'tongue tip to the keeper post (locked)': gp(LATCH, 'mq_r_tongue', Q(), 'PumpRelaySeat/mq_s_keeper_post'), 'tongue to the keeper cheek (locked)': gp(LATCH, 'mq_r_tongue', Q(), 'PumpRelaySeat/mq_s_keeper_cheek'),
                'tongue to the release stop (released)': gp(LATCH, 'mq_r_tongue', Q(knob=-90.0), 'PumpRelaySeat/mq_s_stop_post'), 'lid edge to the keeper hood': gp(LID, 'mq_t_lid', Q(), 'PumpRelaySeat/mq_s_keeper_hood'), 'key lug in its slot': gp(PLUG, 'mq_p_key_lug', Q(), 'PumpRelaySeat/mq_s_guide_key'),
                'plug body to the plain guide': gp(PLUG, 'mq_p_body', Q(), 'PumpRelaySeat/mq_s_guide_plain'), 'blade in its socket slot': gp(PLUG, 'mq_p_blade', Q(), 'PumpRelaySeat/mq_s_socket'), 'grip lip under the shut lid': gp(GRIP, 'mq_g_lip', Q(), LID, 'mq_t_lid'),
                'released tongue to the pump front bar, least over the lid stroke': min(gp(LATCH, 'mq_r_tongue', Q(knob=-90.0, lid=v), 'ServiceModule/mq_m_front_bar') for v in lin(0, LID_OPEN, 21)), 'lid to the pump rear bar, open': gp(LID, 'mq_t_lid', Q(knob=-90.0, lid=LID_OPEN), 'ServiceModule/mq_m_rear_bar'),
                'latch on the open lid to the pump rear bar': min(gp(LATCH, pc, Q(knob=-90.0, lid=LID_OPEN), 'ServiceModule/mq_m_rear_bar') for pc in ('mq_r_tongue', 'mq_r_wing')), 'keeper to the motor': r3(mingap(at(PT[(SEAT, 'mq_s_keeper_foot')], Mm), W['ServiceModule/mq_m_motor'], pad=6.0, step=0.2)),
                'presented plug to the open lid': r3(min(mingap(posed(par(n))[0][p], posed(par(n))[0][LID], pad=6.0, step=0.3) for n in (84, 90, 100) for p in (PLUG, GRIP))), 'presented plug to the pump front bar': r3(min(mingap(posed(par(n))[0][p], W['ServiceModule/mq_m_front_bar'], pad=8.0, step=0.3) for n in (84, 90, 100) for p in (PLUG, GRIP)))}
        P0_, _ = posed(Q()); near = {}
        for k, B in W.items():
            if k.startswith('PumpRelaySeat') or 'tbox' in k: continue
            g = min(mingap(at(T[SEAT], Mm), B, pad=3.0, step=0.3), mingap(P0_[LATCH], B, pad=3.0, step=0.3))
            if g < 3.0: near[k] = r3(g)
        seatx = sorted(k for k, B in W.items() if not k.startswith('PumpRelaySeat') and crossing(at(T[SEAT], Mm), B))
        return {'GAPS': GAPS, 'near': near, 'seatx': seatx}
    _g = cached('gaps', do_gaps); GAPS, near, seatx = _g['GAPS'], _g['near'], _g['seatx']
    # the 238-frame clock: the shut and locked box rides the module; the new outside parts against every other part and the room, every second frame
    def do_clock():
        OUTER = np.concatenate([T[SEAT], T[LATCH], T[LID]]); cyc = {}; rel = []; yi, mi = G['PARTS'].index('SM_TL26_CartYoke'), G['PARTS'].index(MOD)
        for fr in range(0, 238, 2):
            Wf, MPf = world(G, fr); A = at(OUTER, MPf[MOD])
            for k, B in Wf.items():
                if k.startswith('PumpRelaySeat') or k.startswith('ServiceModule/'): continue
                if crossing(A, B): cyc.setdefault(k, []).append(fr)
        for fr in range(238): R = np.linalg.inv(G['FR'][fr][mi]) @ G['FR'][fr][yi]; rel.append(R)
        rel = np.array(rel); yoke_move = r3(np.abs(rel - rel[PARK]).max()); mod_travel = r3(np.linalg.norm(G['FR'][:, mi, :3, 3] - G['FR'][PARK, mi, :3, 3], axis=1).max())
        # what if the cart were moved with the lid open: lid at 100 deg, plug presented, against the room over the whole clock
        Po, _ = posed(Q(knob=-90.0, lid=LID_OPEN, grip=90.0, lift=9.0)); OPENL = np.concatenate([at(T[p], mats(Q(knob=-90.0, lid=LID_OPEN, grip=90.0, lift=9.0))[p]) for p in (LID, LATCH, PLUG, GRIP)]); opn = {}; opg = 99.0
        for fr in range(0, 238, 2):
            Wf, MPf = world(G, fr); A = at(OPENL, MPf[MOD])
            for k, B in Wf.items():
                if k.startswith('PumpRelaySeat') or k.startswith('ServiceModule/'): continue
                if crossing(A, B): opn.setdefault(k, []).append(fr)
                elif k.startswith('Interior_Crew') and fr % 12 == 0: opg = min(opg, mingap(A, B, pad=6.0, step=0.5))
        CHK['clock'] = {'shutBoxAgainstOtherPartsAndRoom(238 frames, every second)': cyc or 'no crossing', 'pushBarRelativeToPumpModule': 'rigid over the 238 frames (largest matrix difference %s)' % yoke_move if yoke_move < 1e-6 else 'moves relative to the module (largest matrix difference %s)' % yoke_move,
                        'moduleTravelFromParkedCm': mod_travel, 'whatIf: lid open and plug out while the cart moves': {'crossings': opn or 'no crossing', 'leastGapToRoomCm': r3(opg) if opg < 99 else 'more than 6'}}
        return CHK['clock']
    CHK['clock'] = cached('clock', do_clock)
    # ================= 4. dummy at the key frames: what it crosses, what it hides
    KEYS = [('k1_locked', 3, 'closed and locked: tongue in the keeper'), ('k2_released', 18, 'knob turned a quarter: tongue out of the keeper, on the release stop'), ('k3_lid_open', 42, 'lid lifted by the knob to its stop'), ('k4_grip_up', 60, 'grip raised, plug still seated'),
            ('k5_plug_out', 78, 'plug lifted 9 cm clear of the box'), ('k6_presented', 100, 'plug turned over: key lug and four blades to the eye; the socket pads lie open below'), ('k7_reseated', 140, 'plug back on its seat, grip still up (same state as frame 60)'), ('k8_relocked', 197, 'lid shut, tongue back in the keeper (same state as frame 3)')]
    GRIPPED = {'knob wing': (LATCH,), 'tongue tip (lift tab)': (LATCH,), 'grip plate': (GRIP, PLUG), 'plug body': (GRIP, PLUG)}; DUM = {}; VIS = {}
    stname = {3: 'locked', 18: 'released', 42: 'lid open, grip up', 60: 'lid open, grip up', 78: 'plug out', 100: 'presented', 140: 'lid open, grip up', 197: 'locked'}
    for nm, n, note in KEYS:
        q = par(n); R, reach, g, a, holds = hand(n); P, _ = posed(q); armT = {k: at(T[k], M) for k, M in list(R.items()) + list(LEFT.items())}; cr = []
        for k, t in armT.items():
            for kk, B in W.items():
                if crossing(t, B): cr.append('%s x %s' % (k, kk))
            for p in (LID, LATCH, PLUG, GRIP):
                if crossing(t, P[p]): cr.append('%s x %s%s' % (k, p.replace('SM_TL26_', ''), ' (the part in the hand: the flat block stands for a glove closed on it)' if p in GRIPPED[holds] and k == 'PV_HandR' else ''))
        wrong = [c for c in cr if 'the part in the hand' not in c]; dumT = np.concatenate(list(armT.values()) + [BODYT['PV_Trunk']]); sc_h = scene(q, [dumT]); sc_0 = scene(q)
        need = sorted(set(NEED[stname[n]] + (['knob wing', 'tongue', 'keeper hood'] if n in (42,) else []))); pr = camera(EYE, wp([-288.0, -353.5, 86.0]), 46.0)
        VIS[nm] = {'frame': n, 'state': {k: r3(v) for k, v in q.items()}, 'what': note, 'seenWithHands': {ft: r3(visible(EYE, feat_pts(ft, q), sc_h)) for ft in need}, 'seenWithoutHands': {ft: r3(visible(EYE, feat_pts(ft, q), sc_0)) for ft in need},
                   'sizeOnScreenPx(1280 wide)': {ft: [int(round(v)) for v in (lambda s: (s[:, 0].max() - s[:, 0].min(), s[:, 1].max() - s[:, 1].min()))(pr(feat_pts(ft, q)))] for ft in need}}
        DUM[nm] = {'frame': n, 'rightHandOn': holds, 'rightArmReach': r3(reach), 'handPoint': [r3(v) for v in g], 'handDirection': [r3(v) for v in a], 'wrongCrossings': wrong, 'handAroundGrippedPart': [c for c in cr if 'the part in the hand' in c]}
        items = [(B, ZC.get(zone_of.get(k, ''), (0.5, 0.5, 0.5))) for k, B in W.items()]
        for (p, pc), tt in PT.items():
            if p in (LID, LATCH, PLUG, GRIP): items.append((at(tt, Mm @ mats(q)[p]), ZC.get(zone_of.get(p.replace('SM_TL26_', '') + '/' + pc, 'ceramic'), (0.8, 0.8, 0.76))))
        preview(os.path.join(OUT, 'work', 'preview_%s_mech.png' % nm), EYE, wp([-288.0, -353.5, 86.0]), 46.0, items); preview(os.path.join(OUT, 'work', 'preview_%s_hand.png' % nm), EYE, wp([-288.0, -353.5, 86.0]), 46.0, items + [(dumT, ZC['seat'])])
        print('RX key', nm, json.dumps(VIS[nm]['seenWithHands']), 'wrong', wrong, flush=True)
    bodyx = sorted({'%s x %s' % (k, kk) for k, t in BODYT.items() for kk, B in W.items() if kk.split('/')[0] not in ('Interior_Crew', 'Hull_Crew') and crossing(t, B)}); leftx = sorted({'%s x %s' % (k, kk) for k, M in LEFT.items() for kk, B in W.items() if crossing(at(T[k], M), B)})
    jd({'workOrder': 'ZG-TL26-CART-RELAY-EXCHANGE', 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'method': 'crossings: triangle edges against triangles, exact, strict (touching faces do not count); gaps: 0.1..0.5 cm samples, +- the sample step; all at the parked frame %d unless a clock check' % PARK,
        'sweeps': CHK, 'gapsCm': GAPS, 'seatAndLatchNeighboursWithin3Cm': near, 'seatCrossesExistingParts': seatx or 'none', 'dummy': {'what': 'block dummy: scale, reach and what a body hides; not a crew member', 'stance': best, 'leftHand': {'on': 'push bar', 'reach': r3(lreach), 'crossings': leftx}, 'bodyCrossings': bodyx, 'keys': DUM},
        'inputs': {'candidate-cart-service-finish/data/pieces_finish.npz': sha(SRC), 'candidate-cart-operator-retime/data/cycle_retimed.json': sha(CYC), 'r4_build_bl.py': sha(R4)}}, 'data/check.json')
    jd({'workOrder': 'ZG-TL26-CART-RELAY-EXCHANGE', 'eye': [r3(v) for v in EYE], 'eyeHeightCm': r3(EYE[2]), 'camera': {'eye': [r3(v) for v in EYE], 'target': [r3(v) for v in wp([-288.0, -353.5, 86.0])], 'hfov': 46.0}, 'method': 'share of 0.25 cm surface samples of a feature reached by a straight line from the eye; every face of the feature is counted, hidden back and under faces included, so 1.0 is never reached; geometry only, no pixels',
        'keys': VIS}, 'data/visibility.json')
    # ================= 5. timeline for the engine
    FRM = []; names = (LID, LATCH, PLUG, GRIP)
    for n in range(NF):
        q = par(n); M = mats(q); R, reach, g, a, holds = hand(n); FRM.append({'n': n, 't': r3(n / 30.0), 'state': {k: r3(v) for k, v in q.items()}, 'local': {p: np.round(M[p], 6).tolist() for p in names}, 'rightHand': {'on': holds, 'point': [r3(v) for v in g], 'direction': [r3(v) for v in a], 'reach': r3(reach)}})
    def phase_rows():
        rows = [{'name': nm, 'frames': [a, b], 'seconds': [r3(a / 30.0), r3(b / 30.0)]} for nm, a, b in PHASES]; back = [('hold: exchange point', 100, 107), ('return: turn back over the seat', 107, 122), ('push the plug home', 122, 140), ('fold the grip', 140, 149), ('hand from grip to knob', 149, 158), ('shut the lid by the knob', 158, 182), ('lock: knob back a quarter turn', 182, 194), ('rest: locked', 194, 200)]
        return rows + [{'name': nm, 'frames': [a, b], 'seconds': [r3(a / 30.0), r3(b / 30.0)]} for nm, a, b in back]
    jd({'schema': 'tl26-cart-relay-exchange/1', 'workOrder': 'ZG-TL26-CART-RELAY-EXCHANGE', 'fps': 30, 'frameCount': NF, 'seconds': r3((NF - 1) / 30.0), 'reversible': 'frame n and frame 200 - n are the same state; the sub-sequence may be played backward or stopped and reversed at any frame',
        'startCondition': {'clock': 'candidate-cart-operator-retime/data/cycle_retimed.json', 'parkedWindow(frames of the 238 clock)': [76, 145], 'why': 'floor lock down from frame 76, lifted again from frame 145; both hands are off the push bar from frame 110', 'usedFrame': PARK},
        'parts': {LID: 'unchanged asset of candidate-cart-service-finish', LATCH: 'rides the lid', PLUG: 'free part', GRIP: 'rides the plug', SEAT: 'fixed: takes the module matrix'}, 'mount': 'world matrix of a part = module matrix of the 238 clock x local[part]; outside the sub-sequence every part uses frame 0 (shut and locked)',
        'moduleAtParkedFrame': np.round(Mm, 6).tolist(), 'axes(module frame)': {'lidHinge': {'point': HINGE.tolist(), 'axis': [1, 0, 0], 'deg': [0, LID_OPEN]}, 'latch': {'point': [KC[0], KC[1], 0], 'axis': [0, 0, 1], 'deg': [0, -90], 'lockedTongueDirection': [-1, 0, 0], 'releasedTongueDirection': [0, 1, 0]},
                                                                               'grip': {'point': HG.tolist(), 'axis': [1, 0, 0], 'deg': [0, 90]}, 'plug': {'slide': [0, 0, 1], 'outCm': 9.0, 'presented': {'liftCm': 16.0, 'towardOperatorCm': 8.0, 'turnDeg': 140.0, 'about': PC.tolist()}}},
        'exchangePoint': {'frames': [93, 107], 'note': 'the plug is out and turned over in the hand; the engine swaps the old unit for the new one here (same mesh)'}, 'phases': phase_rows(), 'rightHandNote': 'point and direction of the block hand of the dummy (ship cm); a placeholder for the animator, not an animation', 'frames': FRM}, 'data/relay_exchange.json', indent=None)
    # ================= 6. shots
    cam = {'eye': [r3(v) for v in EYE], 'target': [r3(v) for v in wp([-288.0, -353.5, 86.0])], 'hfov': 46.0}; marks = ['PV_RollMark_DockFar', 'PV_RollMark_DockLever', 'PV_RollMark_PedalFar', 'PV_RollMark_PedalLever']; base = {p: M.tolist() for p, M in MP.items()}; base[SEAT] = Mm.tolist()
    def shot(name, n, hands, camd=cam, note=''):
        q = par(n); M = mats(q); xf = dict(base); xf.update({p: (Mm @ M[p]).tolist() for p in names}); tint = []; hide = list(marks)
        if hands:
            R = hand(n)[0]; D = dict(BODY); D.update(R); D.update(LEFT)
            for k, Mx in D.items(): xf[k] = Mx.tolist()
            tint = [k for k in SEGS if k != 'PV_Head']; hide += ['PV_Head']
        else: hide += list(SEGS)
        return {'name': name, 'kind': 'look', 'eye': camd['eye'], 'target': camd['target'], 'hfov': camd['hfov'], 'tags': [TAG], 'state': {'door_machinery': 't1'}, 'xf': xf, 'hide': hide, 'tint': tint, 'exposure': 0.0, 'frame': n, 'note': note}
    SH = [shot(nm + '_hand', n, True, note=note) for nm, n, note in KEYS if n <= 100] + [shot(nm + '_mech', n, False, note=note + '; dummy hidden') for nm, n, note in KEYS if n <= 100] + [shot('door_closed', 0, False, DOOR, 'whole cart from the door station, box shut and locked')]
    SH += [shot('seq_%03d' % n, n, True, note='sub-sequence frame %d (also frame %d)' % (n, 200 - n)) for n in list(range(0, 100, 3)) + [100]]
    jd({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, 'data/shots.json', indent=None)
    jd({'camera': cam, 'keys': [{'name': nm, 'frame': n, 'what': note, 'pictureFrom': nm if n <= 100 else [k for k, m, _ in KEYS if m == 200 - n][0]} for nm, n, note in KEYS], 'sequenceFramesRendered': list(range(0, 100, 3)) + [100]}, 'data/keys.json')
    cnt = lambda p: int(sum(len(a[3]) - 2 for a in G['ADD'] if a[0] == p))
    jd({'workOrder': 'ZG-TL26-CART-RELAY-EXCHANGE', 'installed': False, 'base': 'candidate-cart-service-finish (frozen); this package replaces its knob and cartridge and re-issues its module once more',
        'assembly': [{'asset': MOD, 'action': 're-issue under the same name', 'change': 'the plain socket block mq_m_tbox_socket (5 faces) removed, nothing else; the slotted socket is in ' + SEAT},
                     {'asset': SEAT, 'action': 'new, fixed', 'mount': 'module matrix', 'triangles': cnt(SEAT), 'pieces': 'keeper (foot, post, hood, cheek) on the left wall of the box, release stop on the front wall, slotted socket with four contact pads, key-slot guides and plain guide inside the box'},
                     {'asset': LID, 'action': 'kept: the FBX of candidate-cart-service-finish, unchanged (same hinge axis, same knob hole)', 'mount': 'module matrix x lid'},
                     {'asset': LATCH, 'action': 'new, replaces SM_TL26_PumpBoxKnob', 'mount': 'module x lid x latch', 'triangles': cnt(LATCH), 'why': 'the old knob had no tongue and nothing to hold on to: it could not lock the lid'},
                     {'asset': PLUG, 'action': 'new, replaces SM_TL26_PumpRelayCartridge', 'mount': 'module x plug', 'triangles': cnt(PLUG), 'why': 'same body; the old one had no contacts, no key and a 3.2 x 1 x 0.6 cm pull bar a mitten cannot hold'},
                     {'asset': GRIP, 'action': 'new', 'mount': 'module x plug x grip', 'triangles': cnt(GRIP)}],
        'notMounted': ['SM_TL26_PumpBoxKnob', 'SM_TL26_PumpRelayCartridge'], 'rollback': ['delete %s, %s, %s, %s' % (SEAT, LATCH, PLUG, GRIP), 're-import SM_TL26_ServiceModule from candidate-cart-service-finish', 'mount SM_TL26_PumpBoxKnob and SM_TL26_PumpRelayCartridge of candidate-cart-service-finish again'],
        'removedFromBase(faces)': G['removed'], 'material': 'no new texture or material: one slot MI_TL26_Surface, UVMap on the P0 swatch atlas; swatches used: alloy (hardware), ring (contacts), rail (hand surfaces), console (plug body)', 'collision': 'not changed and not proposed', 'envelope': 'keeper stands 2.0 cm outside the left wall of the box and 1.3 cm above the lid; release stop 1.4 cm outside the front wall; both inside the bounding box of the pump module'}, 'data/assembly.json')
    print('RX_GEOMETRY_DONE', flush=True)

def blender(mode):
    argv0 = sys.argv
    if mode == 'export': sys.argv = [argv0[0], '--', P0, NPZ, OUT, TAG, 'export:%s:TL26_cart_relay_exchange' % ','.join((MOD, SEAT, LATCH, PLUG, GRIP))]
    else: names = AV[4]; sys.argv = [argv0[0], '--', P0, NPZ, OUT, TAG, 'render:%s:%s' % (AV[3], names), os.path.join(OUT, 'data', 'shots.json')]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    if mode == 'render':
        for nm in names.split(','):
            sub = 'seq' if nm.startswith('seq_') else ('door' if nm.startswith('door') else 'keys'); os.makedirs(os.path.join(OUT, sub), exist_ok=True); shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_look_%s.png' % (nm, TAG)), os.path.join(OUT, sub, nm + '.png')); print('RX_FRAME', nm, flush=True)
if MODE == 'geometry': geometry()
else: blender(MODE)
print('RX_DONE', MODE, flush=True)
