# TL26 probe strap latch study (Claude): what the yellow handle releases, over candidate-probe-service-b (read only). Two preview versions, same scale, both at the strap's
# free (top) end on the saddle block face, where the strap pulls -X when it holds the rod:
#   A  pin through a strap end ear: an ear on the hoop's top end (Y-hole r 0.5) sits beside ONE lug on the saddle block (outboard side: -Y for the front strap, +Y for the rear);
#      a pin r 0.4 along Y with a yellow T-handle passes lug + ear (single shear). Withdraw the pin 2.1 cm outboard, then the strap swings. (A through-clevis with two lugs
#      does not fit on the front strap: the pull of 3.8 + head 1.7 would put the handle inside the canister end at y 236.6 - 0.5 cm short; recorded in layout.json.)
#   B  yellow lever on a pressure hook: a U-bracket on the saddle block top (two plates with Y-holes r 0.6, a cross tab as the handle stop) carries the hook's axle r 0.5
#      (pin-hole fit) at (x 884.5, z 144.4), 0.2 BELOW the centre of the nose bearing face, so the strap pull turns the hook towards the stop, not towards release. The hook
#      bridges over the strap's end ear and its nose hangs on the ear's -X face (0.1 off); the yellow handle stands up in the bracket slot. Laying the handle 60 deg towards
#      the bow (+X, over the block) lifts the nose straight up off the ear (the nose sits level with the pivot, so its first motion is vertical); then the strap swings.
#      A handle laid towards the player instead would end inside the cartridge lift path (x <= 873.2, z <= 151.5): recorded in layout.json as the space finding for B.
# Both drop the old mid-height latch pins (carrier_latch) and the old lever parts SM_TL26_ProbeLeverF / R (the chosen B's levers were not attached to anything that holds the strap).
# Writes <work>/data/pieces_now.npz (base, isNew cleared, straps closed), pieces_A.npz, pieces_B.npz, placements.json, layout.json.
# Usage: python -B lt_layout.py <candidate-probe-service-b data/pieces.npz> <work dir>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
D = np.load(BASE); KEYS = ('n', 'pts', 'part', 'piece', 'zone')
S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool); np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str); zone0 = S0['zone'].astype(str)
HEAD, STRAP, CART, CARR = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier'
OLD_LEVERS = ('SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR')
PIN_F, PIN_R, HOOK_F, HOOK_R = 'SM_TL26_PV_LatchPinF', 'SM_TL26_PV_LatchPinR', 'SM_TL26_PV_HookF', 'SM_TL26_PV_HookR'
HX, HZ = 882.7, 127.3; RC = (882.7, 135.0)                                          # strap hinge axis (+Y) and the rod centre
STRAPS = ((244.0, 246.0, -1), (259.0, 261.0, +1))                                   # strap y range and its outboard side (-Y front, +Y rear)
BLOCK_X, BLOCK_TOP = 882.7, 143.4                                                   # saddle block -X face and top
A_AX, A_R, A_PIN_R, A_PULL = (881.8, 144.8), 0.5, 0.4, 2.1                            # A pin axis (x, z), hole radius, pin radius, withdrawal
B_PIV, B_HOLE_R, B_AXLE_R, B_THROW = (884.5, 144.4), 0.6, 0.5, 60.0                    # B hook pivot (x, z) on the block top, lug hole, axle, throw about +Y (towards the bow)
# ------------------------------------------------------------------ solid helpers
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
def orient(F):
    vol = 0.0
    for V in F:
        for i in range(1, len(V) - 1): vol += np.dot(V[0], np.cross(V[i], V[i + 1])) / 6.0
    return [V[::-1].copy() for V in F] if vol < 0 else F
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); F = []
    for ax in range(3):
        o = [k for k in range(3) if k != ax]
        for sgn, v in ((-1, lo[ax]), (1, hi[ax])):
            V = []
            for a, b in ((lo[o[0]], lo[o[1]]), (hi[o[0]], lo[o[1]]), (hi[o[0]], hi[o[1]]), (lo[o[0]], hi[o[1]])):
                p = np.zeros(3); p[ax] = v; p[o[0]] = a; p[o[1]] = b; V.append(p)
            V = np.array(V); h = np.zeros(3); h[ax] = sgn
            if newell(V) @ h < 0: V = V[::-1]
            F.append(V)
    return F
def cyl(c0, c1, r, nseg, phase=0.0):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    F = [np.array([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]]) for i in range(nseg)] + [np.array(R0[::-1]), np.array(R1)]
    return orient(F)
def facing(V, towards):
    V = np.asarray(V, float); return V[::-1].copy() if newell(V) @ (np.asarray(towards, float) - V.mean(0)) < 0 else V
def box_hole_y(lo, hi, axis_xz, r, nseg=12):
    """box lo..hi with a through hole along Y about (x, z) = axis_xz: four plain side faces, two end rings (hole polygon to the rectangle, corners kept), inward hole wall"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); cx, cz = axis_xz; F = []
    for sgn, v in ((-1, lo[0]), (1, hi[0])): F.append(facing([(v, lo[1], lo[2]), (v, hi[1], lo[2]), (v, hi[1], hi[2]), (v, lo[1], hi[2])], (v + sgn, cz, cz)))
    for sgn, v in ((-1, lo[2]), (1, hi[2])): F.append(facing([(lo[0], lo[1], v), (hi[0], lo[1], v), (hi[0], hi[1], v), (lo[0], hi[1], v)], (cx, (lo[1] + hi[1]) / 2, v + sgn)))
    ang = np.linspace(0, 2 * math.pi, nseg + 1)[:-1]; H = [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in ang]
    def rect_hit(t):
        d = (math.cos(t), math.sin(t)); best = (1e9, None, None)
        for k, (edge_ax, v) in enumerate(((0, lo[0]), (0, hi[0]), (1, lo[2]), (1, hi[2]))):
            if abs(d[edge_ax]) < 1e-12: continue
            s = (v - (cx, cz)[edge_ax]) / d[edge_ax]
            if s > 0 and s < best[0]:
                p = (cx + s * d[0], cz + s * d[1]); o = 1 - edge_ax
                if (lo[0], lo[2])[o] - 1e-9 <= p[o] <= (hi[0], hi[2])[o] + 1e-9: best = (s, p, k)
        return best[1], best[2]
    RP = [rect_hit(t) for t in ang]; CORN = {(0, 2): (lo[0], lo[2]), (0, 3): (lo[0], hi[2]), (1, 2): (hi[0], lo[2]), (1, 3): (hi[0], hi[2])}
    for sgn, y in ((-1, lo[1]), (1, hi[1])):
        for i in range(nseg):
            (p0, e0), (p1, e1) = RP[i], RP[(i + 1) % nseg]; poly = [H[i], H[(i + 1) % nseg], p1]
            if e0 != e1: poly.append(CORN[tuple(sorted((e0, e1)))] if tuple(sorted((e0, e1))) in CORN else CORN[(min(e0, e1), max(e0, e1))])
            poly.append(p0); V = [(q[0], y, q[1]) for q in poly]; F.append(facing(V, (cx, y + sgn, cz)))
    for i in range(nseg):
        a, b = H[i], H[(i + 1) % nseg]; V = [(a[0], lo[1], a[1]), (b[0], lo[1], b[1]), (b[0], hi[1], b[1]), (a[0], hi[1], a[1])]; F.append(facing(V, (cx, (lo[1] + hi[1]) / 2, cz)))
    return [np.asarray(V, float) for V in F]
# ------------------------------------------------------------------ build
def build(tag):
    keep = ~((part0 == STRAP) & (piece0 == 'carrier_latch')) & ~np.isin(part0, OLD_LEVERS)
    idx = np.flatnonzero(keep); n = n0[idx]; pts = np.concatenate([S0['pts'][off0[i]:off0[i + 1]] for i in idx]); part, piece, zone = part0[idx].copy(), piece0[idx].copy(), zone0[idx].copy()
    NEW = []
    def emit(pc, pt, F, zn): NEW.extend((pc, pt, np.asarray(V, float), zn) for V in F)
    for y0, y1, side in STRAPS:
        yc = (y0 + y1) / 2; out = (y0 - 1.8, y0 - 0.2) if side < 0 else (y1 + 0.2, y1 + 1.8); inn = (y1 + 0.2, y1 + 1.6) if side < 0 else (y0 - 1.6, y0 - 0.2)   # inner plate 1.4: 0.4 off the grip posts
        if tag == 'A':
            emit('lt_a_ear', STRAP, box_hole_y((881.0, y0 + 0.1, 142.3), (882.5, y1 - 0.1, 146.2), A_AX, A_R), 'alloy')                       # on the hoop's top end (0.1 inside its side faces), 0.2 off the block face (the hoop cap sits at 882.6)
            emit('lt_a_lug', HEAD, box_hole_y((880.9, out[0], 142.3), (884.2, out[1], 147.0), A_AX, A_R), 'graphite')                     # one lug, outboard, let 1.5 into the block corner; bottom 1.0 over the rod top
            pt = PIN_F if side < 0 else PIN_R; yh = out[0] - 0.6 if side < 0 else out[1] + 0.6                                            # pin: lug + ear, head outboard
            ya, yb = (yh - 0.3, y1) if side < 0 else (y0, yh + 0.3)                                                                       # shank runs 0.3 into the collar
            emit('lt_a_pin', pt, cyl((A_AX[0], ya, A_AX[1]), (A_AX[0], yb, A_AX[1]), A_PIN_R, 12), 'alloy')
            yc0, yc1 = (yh - 0.8, yh) if side < 0 else (yh, yh + 0.8)
            emit('lt_a_pin_collar', pt, cyl((A_AX[0], yc0, A_AX[1]), (A_AX[0], yc1, A_AX[1]), 0.75, 12), 'alloy')
            yt0, yt1 = (yc0 - 0.9, yc0 + 0.1) if side < 0 else (yc1 - 0.1, yc1 + 0.9)
            emit('lt_a_pin_handle', pt, box((881.3, yt0, 144.4), (882.3, yt1, 148.0)), 'rail')                                           # yellow T-bar
        else:
            emit('lt_b_ear', STRAP, box((881.0, y0 + 0.1, 142.3), (882.5, y1 - 0.1, 145.4)), 'alloy')                                       # plain ear (0.1 inside the hoop side faces), the nose hangs on its -X face, the bridge passes 0.1 over it
            for yl in (out, inn): emit('lt_b_lug', HEAD, box_hole_y((883.0, yl[0], 142.9), (886.0, yl[1], 152.5), B_PIV, B_HOLE_R), 'graphite')   # bracket plates on the block top (0.5 let in)
            ys0, ys1 = (out[1] - 0.2, inn[0] + 0.2) if side < 0 else (inn[1] - 0.2, out[0] + 0.2)
            emit('lt_b_stop', HEAD, box((883.2, ys0, 150.0), (883.9, ys1, 152.0)), 'graphite')                                              # cross tab: the handle rests on it (0.1) in the locked position; 0.6 above the laid bridge end
            pt = HOOK_F if side < 0 else HOOK_R; yl0, yl1 = min(out[0], inn[0]) - 0.2, max(out[1], inn[1]) + 0.2
            emit('lt_b_axle', pt, cyl((B_PIV[0], yl0, B_PIV[1]), (B_PIV[0], yl1, B_PIV[1]), B_AXLE_R, 12), 'alloy')                           # through both plate holes
            emit('lt_b_hub', pt, cyl((B_PIV[0], y0, B_PIV[1]), (B_PIV[0], y1, B_PIV[1]), 0.9, 16), 'alloy')
            emit('lt_b_riser', pt, box((883.7, y0 + 0.1, 144.4), (885.2, y1 - 0.1, 145.6)), 'alloy')
            emit('lt_b_bridge', pt, box((880.1, y0, 145.5), (885.4, y1, 146.7)), 'alloy')                                                    # over the ear
            emit('lt_b_nose', pt, box((880.2, y0 + 0.1, 143.6), (880.9, y1 - 0.1, 145.6)), 'alloy')                                          # +X face = bearing face, 0.1 off the ear; bears on the ear over z 143.6-145.4 (centre 144.5, 0.1 above the pivot)
            emit('lt_b_handle', pt, box((884.0, y0 + 0.2, 145.0), (885.0, y1 - 0.2, 152.9)), 'rail')
            emit('lt_b_paddle', pt, box((883.5, y0 - 0.4, 152.6), (885.5, y1 + 0.4, 155.4)), 'rail')                                         # 0.1 above the plate tops
    NN = len(NEW)
    out = {'n': np.r_[n, [len(V) for _, _, V, _ in NEW]].astype(n0.dtype), 'pts': np.concatenate([pts] + [V for _, _, V, _ in NEW]), 'part': np.r_[part, [pt for _, pt, _, _ in NEW]],
           'piece': np.r_[piece, [pc for pc, _, _, _ in NEW]], 'zone': np.r_[zone, [zn for _, _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n), bool), np.ones(NN, bool)]}
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), **out)
    cnt = {}
    for pc, pt, V, zn in NEW: cnt.setdefault(pt + '/' + pc, [0, 0, zn]); cnt[pt + '/' + pc][0] += 1; cnt[pt + '/' + pc][1] += len(V) - 2
    return {'droppedFaces': int((~keep).sum()), 'dropped': {'SM_TL26_ProbeStrap/carrier_latch': 10, 'SM_TL26_ProbeLeverF': 26, 'SM_TL26_ProbeLeverR': 26}, 'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, _, V, _ in NEW)), 'pieces': cnt}
REP = {t: build(t) for t in ('A', 'B')}
# ------------------------------------------------------------------ placements (ship frame 4x4 on the part as authored, probe stowed)
rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]
RH = B.rot_about((HX, 0.0, HZ), (0, 1, 0), -90.0)
TA = {}
for pt, side in ((PIN_F, -1), (PIN_R, +1)): M = np.eye(4); M[1, 3] = side * A_PULL; TA[pt] = M
RB = {pt: B.rot_about((B_PIV[0], 0.0, B_PIV[1]), (0, 1, 0), B_THROW) for pt in (HOOK_F, HOOK_R)}
chk = B.xform(np.array([[880.5, 245.0, 143.6]]), RB[HOOK_F])[0]; assert chk[2] > 146.0 and chk[0] > 880.5, chk          # the nose bottom lifts above the ear top (145.4) and drifts +X, not into the ear path
ST = {'lock': {}, 'rel_A': {pt: rnd(M) for pt, M in TA.items()}, 'open_A': {STRAP: rnd(RH), **{pt: rnd(M) for pt, M in TA.items()}},
      'rel_B': {pt: rnd(M) for pt, M in RB.items()}, 'open_B': {STRAP: rnd(RH), **{pt: rnd(M) for pt, M in RB.items()}}}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (probe stowed); a part not named in a state stays as authored',
      'preview': 'SM_TL26_PV_LatchPinF / R (A) and SM_TL26_PV_HookF / R (B) are preview parts so the latch can be posed; the ear is on SM_TL26_ProbeStrap, the lugs on SM_TL26_Probe_Head',
      'A': {'release': 'pin withdrawn %.1f cm outboard along Y (front -Y, rear +Y): the shank leaves the ear and stays in the lug' % A_PULL, 'then': 'strap -90 deg about the hinge (+Y through x %.1f, z %.1f)' % (HX, HZ)},
      'B': {'release': 'hook laid %.0f deg about +Y through (x %.1f, z %.1f): the nose lifts off the ear (level with the pivot, so straight up at first) and clears the ear top, the handle lies towards the bow over the block' % (B_THROW, *B_PIV), 'then': 'strap -90 deg about the hinge'},
      'states': ST}
json.dump(PL, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LAY = {'base': BASE, 'station': {'standing': [838.0, 224.0], 'deckZ': -6.0, 'eye': [838.0, 224.0, 156.0], 'camera': 'B2_01_service_reach (838, 224, 156) -> (884, 249, 134), hfov 62'},
       'hinge': {'axis': [HX, HZ], 'openDeg': -90.0}, 'straps': [list(s[:2]) for s in STRAPS], 'blockFaceX': BLOCK_X, 'blockTopZ': BLOCK_TOP,
       'A': {'ear': [[881.0, 'y0+0.1', 142.3], [882.5, 'y1-0.1', 146.2]], 'earHole': {'axisXZ': list(A_AX), 'r': A_R}, 'lug': [[880.9, 'outboard', 142.3], [884.2, 'outboard+1.6', 147.0]], 'lugCount': 1, 'pin': {'r': A_PIN_R, 'spans': 'lug + ear, head outboard', 'collarR': 0.75, 'handle': 'T-bar 1.0 x 1.0 x 3.6 (rail), z 144.4-148.0'},
             'withdrawCm': A_PULL, 'shear': 'single', 'handleAction': 'pulled outboard along Y, not laid down',
             'spaceFinding': 'a two-lug clevis does not fit on the front strap: pull 3.8 + head 1.7 = 5.5 > 5.6 - 0.6 (lug to canister end at y 236.6 minus the collar); the handle would end inside the canister. One outboard lug fits with 1.1 cm to spare',
             'loadPath': 'strap pull (-X) -> ear hole wall -> pin in single shear -> lug -> block'},
       'B': {'ear': [[881.0, 'y0+0.1', 142.3], [882.5, 'y1-0.1', 145.4]], 'bracketPlates': [[883.0, 'outboard 1.6 / inboard 1.4', 142.9], [886.0, '', 152.5]], 'plateHole': {'axisXZ': list(B_PIV), 'r': B_HOLE_R}, 'stopTab': [[883.2, 'between the plates', 150.0], [883.9, '', 152.0]],
             'axleR': B_AXLE_R, 'hubR': 0.9, 'riser': [[883.7, 'y0+0.1', 144.4], [885.2, 'y1-0.1', 145.6]], 'bridge': [[880.1, 'y0', 145.5], [885.4, 'y1', 146.7]], 'nose': [[880.2, 'y0+0.1', 143.6], [880.9, 'y1-0.1', 145.6]],
             'bearing': 'nose +X face (x 880.9) against the ear -X face (x 881.0) over z 143.6-145.4; its centre (z 144.5) is 0.1 above the pivot (z 144.4), so the strap pull turns the handle onto the stop tab, not towards release',
             'handle': [[884.0, 'y0+0.2', 145.0], [885.0, 'y1-0.2', 152.9]], 'paddle': [[883.5, 'y0-0.4', 152.6], [885.5, 'y1+0.4', 155.4]], 'throwDeg': B_THROW, 'throwDirection': '+Y rotation: handle towards the bow (+X) over the block top',
             'spaceFinding': 'a handle laid towards the player (-X) from any pivot at the strap end height (z 144-148) ends at x <= 873.2 below z 151.5, inside the path of the sampler rod when the cartridge is lifted (rod x 860.2-873.2, y 237-263, z up to 151.5): a hook thrown towards the player does not fit; the handle is laid towards the bow instead',
             'loadPath': 'strap pull (-X) -> ear -X face -> hook nose -> bridge -> hub / axle -> bracket plates -> block'},
       'dropped': REP['A']['dropped'], 'counts': REP}
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('LT_LAYOUT', json.dumps(REP))
