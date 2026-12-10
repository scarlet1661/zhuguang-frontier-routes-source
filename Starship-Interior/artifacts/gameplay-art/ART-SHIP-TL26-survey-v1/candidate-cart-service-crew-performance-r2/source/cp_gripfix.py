# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 握片正式件 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE-R2.1, item 2)
# The grip plate hung at the operator-side edge of the plug (approved change), two ears on the plug in place of mq_p_grip_lug.
#   geometry: <blender python> -B cp_gripfix.py <ART dir> geometry [keep]   -> data/pieces_fix.npz (left alone with 'keep' when it exists), data/grip_part.json (pieces, 201 local matrices, sweeps, gaps)
#   export:   blender --background --factory-startup --python cp_gripfix.py -- <ART dir> export   -> fbx/SM_TL26_PumpRelayPlugGrip.fbx, fbx/SM_TL26_PumpRelayPlug.fbx, blend/TL26_cart_plug_grip_r2.blend, data/build-report.json
# Read only: candidate-cart-relay-exchange (pieces_relay.npz, relay_exchange.json, check.json), candidate-cart-operator-retime, candidate-machinery-cart-return-a/source/r4_build_bl.py, staging-p0.
# The crossing test (edges of one mesh through triangles of the other), the sampled gap and the sweep states are those of candidate-cart-relay-exchange/source/rx_build.py, copied here because that script refuses any other output directory.
import sys, os, json, math, hashlib
sys.dont_write_bytecode = True
import numpy as np
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART = os.path.abspath(AV[0]); MODE = AV[1]; OUT = os.path.join(ART, 'candidate-cart-service-crew-performance-r2'); RX = os.path.join(ART, 'candidate-cart-relay-exchange'); RET = os.path.join(ART, 'candidate-cart-operator-retime')
R4 = os.path.join(ART, 'candidate-machinery-cart-return-a', 'source', 'r4_build_bl.py'); P0 = os.path.join(ART, 'staging-p0'); SRC = os.path.join(RX, 'data', 'pieces_relay.npz'); NPZ = os.path.join(OUT, 'data', 'pieces_fix.npz'); CYC = os.path.join(RET, 'data', 'cycle_retimed.json')
jl = lambda p: json.load(open(p, encoding='utf-8')); r3 = lambda v: round(float(v), 3) + 0.0; PARK = 100
def sha(p):
    h = hashlib.sha256(); h.update(open(p, 'rb').read()); return h.hexdigest()
MOD, LID, SEAT, LATCH, PLUG, GRIP = 'SM_TL26_ServiceModule', 'SM_TL26_PumpBoxLid', 'SM_TL26_PumpRelaySeat', 'SM_TL26_PumpBoxLatch', 'SM_TL26_PumpRelayPlug', 'SM_TL26_PumpRelayPlugGrip'
BY0 = -360.5; HINGE = np.array([0.0, BY0, 86.1]); KC = np.array([-288.0, -355.5]); LID_OPEN = 100.0; PC = np.array([-288.0, -355.5, 83.45])
HG_NEW = np.array([0.0, -351.5, 84.8])                                                                # hinge line of the plate (axis x): operator-side edge of the plug
PLATE = ((-290.2, -355.5, 84.6), (-285.8, -351.5, 85.0)); LIP = ((-289.2, -355.5, 85.0), (-286.8, -355.2, 85.5)); EARS = (((-290.7, -353.0, 83.8), (-290.25, -351.3, 85.0)), ((-285.75, -353.0, 83.8), (-285.3, -351.3, 85.0)))
def Rx(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Rz(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def M4(R, piv): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(piv, float) - R @ np.asarray(piv, float); return M
def ease(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def par(n):
    m = n if n <= 100 else 200 - n; f = lambda a, b: ease((m - a) / float(b - a))
    return {'knob': -90.0 * f(6, 18), 'lid': LID_OPEN * f(18, 42), 'grip': 90.0 * f(51, 60), 'lift': 9.0 * f(60, 78) + 7.0 * f(78, 93), 'shift': 8.0 * f(78, 93), 'tilt': 140.0 * f(78, 93)}
def mats(q):
    L = M4(Rx(q['lid']), HINGE); K = L @ M4(Rz(q['knob']), [KC[0], KC[1], 0.0]); T = np.eye(4); T[1, 3] = q.get('shift', 0.0); T[2, 3] = q.get('lift', 0.0); P = T @ M4(Rx(q.get('tilt', 0.0)), PC)
    if q.get('reversed'): P = P @ M4(Rz(180.0), PC)
    return {LID: L, LATCH: K, PLUG: P, GRIP: P @ M4(Rx(-q.get('grip', 0.0)), HG_NEW)}                 # the plate turns the other way now: away from the operator when folding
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
def mingap(A, B, pad=4.0, step=0.25):
    if not len(A) or not len(B): return 99.0
    lo, hi = A.min((0, 1)), A.max((0, 1)); B = B[(B.max(1) >= lo - pad).all(1) & (B.min(1) <= hi + pad).all(1)]; B = B[np.linalg.norm(np.cross(B[:, 1] - B[:, 0], B[:, 2] - B[:, 0]), axis=1) < 5000.0]
    if not len(B): return 99.0
    a = samples(A, step); b = samples(B, step); b = b[((b >= lo - pad) & (b <= hi + pad)).all(1)]
    if not len(b): return 99.0
    return min(float(np.sqrt(((a[s:s + 300, None, :] - b[None]) ** 2).sum(-1).min())) for s in range(0, len(a), 300))

def geometry():
    Z = np.load(SRC, allow_pickle=False); n = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = Z['pts'].astype(float); part = Z['part'].astype(str); piece = Z['piece'].astype(str); zone = Z['zone'].astype(str); isnew = Z['isNew'].astype(bool); faces = [pts[off[f]:off[f + 1]] for f in range(len(n))]
    C = jl(CYC); PARTS = C['mechanism']['parts']; FR = np.array(C['mechanism']['frames'], float)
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
    # the same build language as the parts it joins (rx_build.py: plate, lip and lugs are plain blocks): plate and lip in the handle yellow ('rail'), ears bare alloy
    box(GRIP, 'mq_g_plate', 'rail', *PLATE); box(GRIP, 'mq_g_lip', 'rail', *LIP, skip=('-z',))
    for lo, hi in EARS: box(PLUG, 'mq_p_grip_ear', 'alloy', lo, hi, skip=('-y',))                       # the -y face lies on the operator-side face of the plug body
    old_grip = part == GRIP; old_lug = (part == PLUG) & (piece == 'mq_p_grip_lug'); keep = ~(old_grip | old_lug); idx = np.flatnonzero(keep); allp = [faces[f] for f in idx] + [a[3] for a in ADD]
    os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
    if not ('keep' in AV and os.path.exists(NPZ)): np.savez_compressed(NPZ, n=np.array([len(p) for p in allp]), pts=np.concatenate(allp), part=np.r_[part[idx], [a[0] for a in ADD]], piece=np.r_[piece[idx], [a[1] for a in ADD]], zone=np.r_[zone[idx], [a[2] for a in ADD]], isNew=np.r_[isnew[idx], np.ones(len(ADD), bool)])
    plug_same = bool(np.array_equal(np.concatenate([faces[f] for f in np.flatnonzero((part == PLUG) & ~old_lug)]), np.concatenate([faces[f] for f in idx if part[f] == PLUG])))
    T = {p: tris([faces[f] for f in idx if part[f] == p] + [a[3] for a in ADD if a[0] == p]) for p in (LID, LATCH, PLUG, GRIP)}; PT = {}
    for p in (LID, LATCH, PLUG, GRIP):
        for pc in sorted(set(piece[idx][part[idx] == p].tolist()) | {a[1] for a in ADD if a[0] == p}): PT[(p, pc)] = tris([faces[f] for f in idx if part[f] == p and piece[f] == pc] + [a[3] for a in ADD if a[0] == p and a[1] == pc])
    MP = {p: FR[PARK][i] for i, p in enumerate(PARTS)}; Mm = MP[MOD]; lo, hi = np.array((-402, -350, -1), float), np.array((-296, -190, 178), float); D = {}
    for f in idx:
        if part[f].startswith('PV_') or part[f] in (LID, LATCH, PLUG, GRIP): continue
        D.setdefault((part[f], piece[f]), []).append(faces[f])
    W = {}
    for (p, pc), v in D.items():
        t = tris(v); Mx = Mm if p == SEAT else MP.get(p); t = t if Mx is None else at(t, Mx); m = (t.max(1) >= lo).all(1) & (t.min(1) <= hi).all(1)
        if m.any(): W[p.replace('SM_TL26_', '') + '/' + pc] = t[m]
    # ---- the motion: relay_exchange.json for lid, latch and plug (value for value), the plate about its new hinge
    RXJ = jl(os.path.join(RX, 'data', 'relay_exchange.json')); loc = lambda m, p: np.array(RXJ['frames'][m]['local'][RXJ['parts'].index(p)] if isinstance(RXJ['frames'][m]['local'], list) else RXJ['frames'][m]['local'][p], float)
    dev = max(float(np.abs(loc(m, p) - mats(par(m))[p]).max()) for m in range(201) for p in (LID, LATCH, PLUG)); assert dev < 2e-6, dev
    GL = [np.round(mats(par(m))[GRIP], 6).tolist() for m in range(201)]
    mf = os.path.join(OUT, 'data', 'mechanism_fix.json'); dev2 = None
    if os.path.exists(mf): dev2 = float(np.abs(np.array(jl(mf)['gripLocal(201 frames)']) - np.array(GL)).max())
    def posed(q): M = mats(q); return {p: at(T[p], Mm @ M[p]) for p in (LID, LATCH, PLUG, GRIP)}, M
    def piece_w(p, pc, q): return at(PT[(p, pc)], Mm @ mats(q)[p])
    CHK = {}; hinge_ok = {(LID, 'ServiceModule/mq_m_tbox_hinge'): 'lid on its hinge knuckles (an install overlap already in candidate-cart-service-finish)'}
    def sweep(name, states, movers, expect_block=None, was=None):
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
        CHK[name] = {'steps': len(states), 'wrongCrossings': bad, 'installOverlaps': [{'part': p.replace('SM_TL26_', ''), 'against': k, 'steps': v[0]} for (p, k), v in hits.items() if v[1]], 'firstBlockedAt': first, 'expected': expect_block or 'free: no crossing', 'asBuiltPlateGave': was,
                     'result': ('blocked as expected' if first else 'NOT blocked') if expect_block else ('free' if not bad else 'CROSSING')}
        print('GF sweep', name, 'bad', len(bad), 'first', first, flush=True); return bad, first
    lin = lambda a, b, k: [a + (b - a) * i / (k - 1.0) for i in range(k)]; OLD = jl(os.path.join(RX, 'data', 'check.json'))['sweeps']; oldf = lambda key: next((v['firstBlockedAt'] for k, v in OLD.items() if k.startswith(key)), None)
    sweep('3 grip: down to up, lid open', [Q(knob=-90.0, lid=LID_OPEN, grip=v) for v in lin(0, 90, 19)], [GRIP], was='free')
    sweep('4 plug: straight out 9 cm, grip up', [Q(knob=-90.0, lid=LID_OPEN, grip=90.0, lift=v) for v in lin(0, 9, 37)], [PLUG, GRIP], was='free')
    sweep('5 plug: presented to the eye (lift to 16 cm, 8 cm toward the operator, turned over 140 deg)', [par(n) for n in range(78, 101)], [PLUG, GRIP], was='free')
    sweep('6 whole sub-sequence, every frame 0..100 (101..200 mirror it)', [par(n) for n in range(0, 101)], [LID, LATCH, PLUG, GRIP], was='free')
    sweep('10 refuse: lid shut with the grip standing', [Q(knob=-90.0, grip=90.0, lid=v) for v in lin(LID_OPEN, 0, 401)], [LID, LATCH], expect_block='lid meets the standing grip', was=oldf('10 '))
    sweep('11 refuse: lid shut with the plug 1 cm short of its seat', [Q(knob=-90.0, lift=1.0, lid=v) for v in lin(LID_OPEN, 0, 401)], [LID, LATCH], expect_block='lid meets the grip lip of the unseated plug', was=oldf('11 '))
    sweep('12 refuse: plug put in turned end for end', [Q(knob=-90.0, lid=LID_OPEN, grip=90.0, lift=v, reversed=True) for v in lin(9, 0, 91)], [PLUG, GRIP], expect_block='key lug lands on the plain guide', was=oldf('12 '))
    # ---- R2 additions: where the lid stops on a plate that is not fully down, the plate folded on a plug that is not home, the plate pushed past upright
    def lid_stop(**k):
        for v in lin(LID_OPEN, 0, 401):
            P, _ = posed(Q(knob=-90.0, lid=v, **k)); h = [(a.replace('SM_TL26_', ''), b.replace('SM_TL26_', '')) for a in (LID, LATCH) for b in (GRIP, PLUG) if crossing(P[a], P[b])]
            if h: return {'lidStopsAtDeg': r3(v), 'meets': sorted(set('%s on %s' % x for x in h))}
        return {'lidStopsAtDeg': None, 'meets': 'nothing: the lid shuts'}
    partial = {('grip %g deg' % g): lid_stop(grip=g) for g in (90.0, 75.0, 60.0, 45.0, 30.0, 20.0, 15.0, 10.0, 7.5, 5.0, 2.5, 1.0)}
    def grip_fold(lift):
        for v in lin(90.0, 0.0, 181):
            q = Q(knob=-90.0, lid=LID_OPEN, grip=v, lift=lift); P, _ = posed(q); h = [k for k, B in W.items() if crossing(P[GRIP], B)] + [p2.replace('SM_TL26_', '') for p2 in (LID, LATCH, PLUG) if crossing(P[GRIP], P[p2])]
            if h: return {'gripStopsAtDeg': r3(v), 'meets': h}
        return {'gripStopsAtDeg': None, 'meets': 'nothing: the plate folds down onto the plug'}
    notHome = {}
    for h_ in (0.25, 0.5, 1.0, 2.0, 3.0): a = grip_fold(h_); b = lid_stop(lift=h_); notHome['plug %g cm high' % h_] = {'foldingThePlate': a, 'thenShuttingTheLid': b}
    def grip_past():
        for v in lin(90.0, 180.0, 181):
            P, _ = posed(Q(knob=-90.0, lid=LID_OPEN, grip=v)); h = [k for k, B in W.items() if crossing(P[GRIP], B)] + [p2.replace('SM_TL26_', '') for p2 in (LID, LATCH, PLUG) if crossing(P[GRIP], P[p2])]
            if h: return {'gripStopsAtDeg': r3(v), 'meets': h}
        return {'gripStopsAtDeg': None, 'meets': 'nothing'}
    past = grip_past()
    gp = lambda p, pc, q, k, pc2=None: r3(mingap(piece_w(p, pc, q), W[k] if pc2 is None else piece_w(k, pc2, q), pad=3.0, step=0.1)); UP = Q(knob=-90.0, lid=LID_OPEN, grip=90.0)
    wall = [k for k in W if 'tbox' in k]; near_up = sorted(((r3(mingap(posed(UP)[0][GRIP], W[k], pad=3.0, step=0.1)), k) for k in W), key=lambda x: x[0])[:5]; near_dn = sorted(((r3(mingap(posed(Q())[0][GRIP], W[k], pad=3.0, step=0.1)), k) for k in W), key=lambda x: x[0])[:5]
    ear_w = np.concatenate([piece_w(PLUG, 'mq_p_grip_ear', Q())]); near_ear = sorted(((r3(mingap(ear_w, W[k], pad=3.0, step=0.1)), k) for k in W), key=lambda x: x[0])[:5]
    GAPS = {'lip of the folded plate under the shut lid': gp(GRIP, 'mq_g_lip', Q(), LID, 'mq_t_lid'), 'folded plate under the shut lid': gp(GRIP, 'mq_g_plate', Q(), LID, 'mq_t_lid'), 'ears under the shut lid': gp(PLUG, 'mq_p_grip_ear', Q(), LID, 'mq_t_lid'),
            'standing plate to the open lid': r3(mingap(posed(UP)[0][GRIP], posed(UP)[0][LID], pad=30.0, step=0.2)), 'standing plate: nearest fixed pieces': [{'cm': g, 'piece': k} for g, k in near_up if g < 90], 'folded plate: nearest fixed pieces': [{'cm': g, 'piece': k} for g, k in near_dn if g < 90], 'ears: nearest fixed pieces': [{'cm': g, 'piece': k} for g, k in near_ear if g < 90],
            'plate to an ear (side play, each side)': r3(EARS[1][0][0] - PLATE[1][0]), 'presented plug and plate to the open lid (frames 84, 90, 100)': r3(min(mingap(posed(par(n_))[0][p], posed(par(n_))[0][LID], pad=6.0, step=0.3) for n_ in (84, 90, 100) for p in (PLUG, GRIP))),
            'presented plug and plate to the pump front bar (frames 84, 90, 100)': r3(min(mingap(posed(par(n_))[0][p], W['ServiceModule/mq_m_front_bar'], pad=8.0, step=0.3) for n_ in (84, 90, 100) for p in (PLUG, GRIP)))}
    tri_n = lambda p: int(len(T[p]))
    json.dump({'schema': 'tl26-cart-plug-grip-part/1', 'workOrder': 'ZG-TL26-CART-SERVICE-CREW-PERFORMANCE-R2', 'status': 'the change was approved by main development (order R2); author-side model and checks, not installed, not loaded in the engine',
               'frame': 'authored frame of the pump module, cm (x along the shaft, +y = operator side when parked, z up); the same frame as every part of candidate-cart-relay-exchange',
               'parts': {GRIP: {'file': 'fbx/SM_TL26_PumpRelayPlugGrip.fbx', 'replaces': 'candidate-cart-relay-exchange/fbx/SM_TL26_PumpRelayPlugGrip.fbx (same name, same material slot MI_TL26_Surface)', 'triangles': tri_n(GRIP),
                                'pieces(folded, lo..hi)': [{'piece': 'mq_g_plate', 'lo': list(PLATE[0]), 'hi': list(PLATE[1]), 'zone': 'rail', 'sizeCm(wide, tall when standing, thick)': [4.4, 4.0, 0.4]}, {'piece': 'mq_g_lip', 'lo': list(LIP[0]), 'hi': list(LIP[1]), 'zone': 'rail', 'what': 'rib along the free edge, 2.4 wide, 0.5 proud: what the fingertip catches'}],
                                'hingeLine': {'point': HG_NEW.tolist(), 'axis': [1, 0, 0]}, 'standsCm': {'aboveTheHinge': 4.0, 'aboveTheBoxRim(85.6)': r3(HG_NEW[2] + 4.0 - 85.6), 'asBuiltWas': 2.0}, 'folds': 'gripDeg 90 = standing at the operator-side edge of the plug, 0 = lying on the plug, free edge away from the operator'},
                         PLUG: {'file': 'fbx/SM_TL26_PumpRelayPlug.fbx', 'replaces': 'candidate-cart-relay-exchange/fbx/SM_TL26_PumpRelayPlug.fbx', 'triangles': tri_n(PLUG), 'bodyBladesAndKeyLug': 'face for face those of pieces_relay.npz (compared: %s)' % plug_same,
                                'removed': {'piece': 'mq_p_grip_lug', 'faces': int(old_lug.sum())}, 'added': [{'piece': 'mq_p_grip_ear', 'lo': list(lo_), 'hi': list(hi_), 'zone': 'alloy'} for lo_, hi_ in EARS], 'ears': 'two cheeks on the operator-side face of the plug body, 0.45 thick, the plate turns between them on the hinge line; no separate pin is modelled (0.05 cm side play each side)'}},
               'geometryFile': {'file': 'data/pieces_fix.npz', 'what': 'pieces_relay.npz with the old plate (%d faces) and the old lugs (%d faces) taken out and the pieces above put in; every other face unchanged and in the same order' % (int(old_grip.sum()), int(old_lug.sum())), 'basedOn': {'file': 'candidate-cart-relay-exchange/data/pieces_relay.npz', 'sha256': sha(SRC)}},
               'localMatrices': {'rule': 'local[grip](m) = local[plug](m) x rotation about the hinge line by -gripDeg(m); gripDeg(m), and the local matrices of lid, latch and plug, are those of relay_exchange.json (re-derived here, largest difference %.1e); world = module matrix x local' % dev,
                                 'sameAsMechanismFixJson': None if dev2 is None else 'largest difference to data/mechanism_fix.json gripLocal: %.1e' % dev2, 'plugLocal': 'unchanged: relay_exchange.json frames[m].local (the ears ride the plug)', 'gripLocal(201 frames, row-major 4x4)': GL},
               'method': 'exact test as in candidate-cart-relay-exchange: every edge of a moving part against every triangle of the others and back, in the world of parked frame %d; a state counts as blocked when any edge passes through a triangle. Gaps: surface samples every 0.1 cm.' % PARK,
               'sweeps(re-run on the new plate and ears)': CHK,
               'lidOntoThePlate(lid shut from 100 deg in steps of 0.25, plug home, knob released)': {'asBuiltWas': 'lid stops at 24 deg on the standing plate', 'byPlateAngle': partial, 'note': 'the angle given is the first step at which the lid or the latch passes into the plate or the plug: the real stop lies within 0.25 deg above it'},
               'plugNotHome(lid open; plate folded from 90 to 0 in steps of 0.5, then lid shut)': notHome, 'platePushedPastUpright(toward the operator, lid open, plug home)': past, 'gapsCm': GAPS,
               'limits': ['no detent or spring is modelled: nothing holds the plate at 0 or at 90, the engine keeps it on its frame (the as-built plate had none either)', 'no hinge pin is modelled; the ears and the plate are plain blocks like the lugs and the plate they replace',
                          'the plate does not sense whether the plug is home: folding it is not refused by the hardware on a plug that is high; the lid is what refuses (see plugNotHome)'],
               'notVerified': ['not imported into the engine', 'collision of the new parts in the engine', 'the 238-frame clock was not re-swept: with the lid shut the plate and the ears lie inside the box, under the lid (gaps above)']},
              open(os.path.join(OUT, 'data', 'grip_part.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('GF_GEOMETRY_DONE plug same', plug_same, 'dev', dev, dev2, 'partial', {k: v['lidStopsAtDeg'] for k, v in partial.items()}, 'notHome', {k: (v['foldingThePlate']['gripStopsAtDeg'], v['thenShuttingTheLid']['lidStopsAtDeg']) for k, v in notHome.items()}, 'past', past, 'gaps', {k: v for k, v in GAPS.items() if not isinstance(v, list)}, flush=True)

def blender():
    argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, NPZ, OUT, 'cp', 'export:%s:TL26_cart_plug_grip_r2' % ','.join((PLUG, GRIP))]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    print('GF_EXPORT_DONE', flush=True)
if MODE == 'geometry': geometry()
elif MODE == 'export': blender()
