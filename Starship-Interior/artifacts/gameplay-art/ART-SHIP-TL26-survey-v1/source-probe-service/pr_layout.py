# TL26 probe service position study (Claude): two preview versions of how the stowed probe head is parked, unlocked and taken apart, over the current cumulative ship
# (candidate-canopy-inner-frame-a pieces: Interior_Crew f6a1257a, Hull_Sample 125265e3 with the sample exterior A, helm console, seat).
# Facts used (UE cm; +X bow, +Y starboard):
#   probe slew axis (900, 280), shoulder z 135; stowed = psi -90 / 0 / 180 / 0: upper link out along -Y (x 903..915, y 72..288), forearm back along +Y (x 887..897 then
#   x 893..897 past the head), wrist pin along -X at (y 270, z 135) with its yellow grip at x 876.3..877.5; head = carrier plate x 889.6..890.6, saddle block x 882.7..889.6
#   (y 243..262, z 126.6..143.4), two C straps round the -X half of the sampler rod (y 244..246 / 259..261) with a latch pin each at x 873.8..875.2; the sample cartridge
#   (rod r 6.5 about (x 882.7, z 135), y 237..263; canister r 9, y 225..236.6; yellow grip on top) is the part that comes off (B3 made it its own part).
#   The head hangs over the platform corner (deck x <= 880, y <= 262.5, z -6; rail box x 875.8..880.2 to z 101.4) above the probe mount beam (x 752.6..918, y 263..297,
#   z 62..84) and pedestal (r 17 about the slew axis, z 83.6..100). The turret yoke sweeps r <= 19.8 at z 100.4..109 and r <= 21.0 at z 109.4..146 (cheek a) over psi -90..180,
#   so nothing fixed may stand inside r 21 above z 100.4. Nothing supports the head today.
#   Station: R4 end (838, 224) on the deck, eye (838, 224, 156) -> (884, 249, 134), hfov 62 = B2_01_service_reach.
# Shared by A and B (preview): the two straps and their latch pins leave SM_TL26_Probe_Head for a preview part SM_TL26_ProbeStrap hinged at the saddle's bottom -X edge
#   (axis +Y through (882.7, *, 127.5)); hinge knuckles on the head; placements state taken_off = straps swung 120 deg down and out towards the player, cartridge lifted
#   16 and drawn 10 towards the player.
#   A  rest seat + fixed side: a post on the mount beam beside the pedestal (x 867..879, y 264..276, z 84..110), a bar at z 104..110 to a riser (x 884..891, y 248..256)
#      under a pad (x 883..892.4, y 244..258, z 123..126.3, rubber top) that carries the saddle block (0.3 under it) between a front lug (y 241.3..242.7) and a back stop
#      (x 891..892.4, z to 134, 0.4 off the carrier plate); hinge knuckles with pin caps.
#   B  operator side: a bracket off the pedestal (foot x 890..898, y 252..268) with a riser (x 891..897, y 240..252) and a pad under the forearm's narrow run
#      (x 892..898, y 240..252, z 128.2..129.7, rubber top, 0.3 under the link) with a side stop; a yellow paddle lever standing up from each latch pin on the
#      player's side (x 871..873.8, z 133..152); plain hinge knuckles.
# Writes <work>/data/pieces_now.npz (base, isNew cleared), pieces_A.npz, pieces_B.npz, placements.json, layout.json.
# Usage: python -B pr_layout.py <base pieces.npz> <work dir>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
D = np.load(BASE); KEYS = ('n', 'pts', 'part', 'piece', 'zone')
S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str)
HEAD, STRAP, MOUNT, CART = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount', 'SM_TL26_SampleCartridge'
LEVER_F, LEVER_R = 'SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR'                       # B preview parts: one lever per latch pin (front = -Y, rear = +Y)
HX, HZ = 882.7, 127.3                                                                   # strap hinge axis (+Y), at the saddle block's bottom -X edge
PINS = (245.0, 260.0)                                                                   # latch pin centres (y); pins run along X at z 135
KNUCKLES = ((242.2, 243.8), (246.2, 247.8), (257.2, 258.8), (261.2, 262.8))
OPEN_DEG = -90.0                                                                        # about +Y (right-hand): the strap's -X / upper part swings down and out to -X, never +X of the hinge
# ------------------------------------------------------------------ solid helpers (faces oriented outward by signed volume)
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
def prism(poly, z0, z1):
    """vertical prism on a plan polygon (any winding)"""
    P = np.asarray(poly, float); bot = np.c_[P, np.full(len(P), z0)]; top = np.c_[P, np.full(len(P), z1)]
    F = [bot, top[::-1]] + [np.array([bot[i], bot[(i + 1) % len(P)], top[(i + 1) % len(P)], top[i]]) for i in range(len(P))]
    return orient(F)
def cyl(c0, c1, r, nseg, phase=0.0):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    F = [np.array([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]]) for i in range(nseg)] + [np.array(R0[::-1]), np.array(R1)]
    return orient(F)
def bar(c0, c1, w, h):
    """horizontal bar of plan width w and height h between two plan points at the same z band"""
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); d = c1[:2] - c0[:2]; d /= np.linalg.norm(d); wv = np.array([-d[1], d[0]]) * w / 2
    poly = [c0[:2] - wv, c1[:2] - wv, c1[:2] + wv, c0[:2] + wv]; return prism(poly, c0[2] - h / 2, c0[2] + h / 2)
# ------------------------------------------------------------------ build
def build(tag):
    n, pts, part, piece, zone = n0.copy(), S0['pts'].copy(), part0.copy(), piece0.copy(), S0['zone'].astype(str).copy()
    mv = (part == HEAD) & np.isin(piece, ('carrier_strap', 'carrier_latch')); assert mv.sum() == 36 + 10, mv.sum(); part[mv] = STRAP
    NEW = []
    def emit(pc, pt, F, zn): NEW.extend((pc, pt, V, zn) for V in F)
    # hinge knuckles on the head (both): a pair flanking each strap's bottom run, r 1.1 about the hinge axis (0.1 under the rod bottom, 0.2 above the A pad)
    for ya, yb in KNUCKLES: emit('pr_%s_knuckle' % tag.lower(), HEAD, cyl((HX, ya, HZ), (HX, yb, HZ), 1.0, 16), 'graphite')         # top 128.3: the rod (bottom 128.5) slides out over them
    # (pieces that sit on one another overlap by 0.2-1 cm instead of sharing a face, so the coplanar check stays clean; the joins are reported)
    if tag == 'A':
        for ya, yb in ((241.3, 242.5), (247.5, 248.7), (256.3, 257.5), (262.5, 263.7)): emit('pr_a_knuckle_pin', HEAD, cyl((HX, ya, HZ), (HX, yb, HZ), 0.7, 12), 'alloy')
        emit('pr_a_post', MOUNT, box((865, 264, 83.7), (877, 276, 111)), 'graphite')                              # on the mount beam (top 84), 23.3 from the slew axis
        emit('pr_a_bar', MOUNT, bar((871, 270, 107), (887.5, 252, 107), 8.0, 6.0), 'graphite')                     # z 104..110, from the post to the riser
        emit('pr_a_riser', MOUNT, box((884.5, 248.5, 105), (890.5, 255.5, 124)), 'graphite')
        emit('pr_a_pad', MOUNT, box((884, 242.6, 123), (892.4, 258, 125.4)), 'graphite')                           # under the saddle block (y 243..262, bottom 126.6)
        emit('pr_a_pad_rubber', MOUNT, box((884.2, 242.8, 125.2), (892.2, 257.8, 126.0)), 'gasket')
        emit('pr_a_stop_back', MOUNT, box((891, 242.9, 124), (892.3, 257.7, 134)), 'graphite')                     # 0.4 behind the carrier plate (+X stop)
        emit('pr_a_lug_front', MOUNT, box((884.5, 241.3, 123.5), (889.5, 242.9, 128)), 'graphite')                 # 0.1 before the saddle block (-Y stop)
    else:
        emit('pr_b_foot', MOUNT, box((890, 252, 83.7), (898, 268, 99.7)), 'graphite')                              # let into the pedestal and the beam; 0.7 under the yoke base
        emit('pr_b_riser', MOUNT, box((891, 240.3, 92), (897, 253, 128.6)), 'graphite')
        emit('pr_b_pad', MOUNT, box((892, 240, 128.2), (898, 252, 129.1)), 'graphite')                             # under the forearm's narrow run (bottom 130)
        emit('pr_b_pad_rubber', MOUNT, box((892.2, 240.2, 128.9), (897.8, 251.8, 129.7)), 'gasket')
        emit('pr_b_stop', MOUNT, box((897.9, 240.3, 127), (899.4, 251.7, 135)), 'graphite')                        # 0.9 outboard of the forearm (+X stop)
        for yc, pt in zip(PINS, (LEVER_F, LEVER_R)):
            emit('pr_b_lever_boss', pt, cyl((872.4, yc, 135.0), (873.7, yc, 135.0), 2.2, 12), 'alloy')             # cam boss 0.1 off the latch pin's end
            emit('pr_b_lever', pt, box((872.5, yc - 1.2, 136.0), (873.6, yc + 1.2, 143.2)), 'rail')                # stem up from the boss
            emit('pr_b_lever', pt, box((871.4, yc - 2.2, 142.8), (873.5, yc + 2.2, 147.0)), 'rail')                # paddle
    NN = len(NEW)
    out = {'n': np.r_[n, [len(V) for _, _, V, _ in NEW]].astype(n.dtype), 'pts': np.concatenate([pts] + [V for _, _, V, _ in NEW]), 'part': np.r_[part, [pt for _, pt, _, _ in NEW]],
           'piece': np.r_[piece, [pc for pc, _, _, _ in NEW]], 'zone': np.r_[zone, [zn for _, _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n), bool), np.ones(NN, bool)]}
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), **out)
    cnt = {}
    for pc, pt, V, zn in NEW: cnt.setdefault(pt + '/' + pc, [0, 0, zn]); cnt[pt + '/' + pc][0] += 1; cnt[pt + '/' + pc][1] += len(V) - 2
    return {'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, _, V, _ in NEW)), 'pieces': cnt}
REP = {t: build(t) for t in ('A', 'B')}
# placements: the taken-off state (ship frame 4x4, applied to the part as authored at the stowed pose)
rnd = lambda M: [[round(float(v), 6) + 0.0 for v in r] for r in M]
CARR = 'SM_TL26_CoreCarrier'                                                           # B3: the core carrier inside the canister always takes the cartridge's transform
T = np.eye(4); T[:3, 3] = [-16.0, 0.0, 10.0]                                           # the rod leaves the half-round saddle cut towards -X (the player), then is lifted
RH = B.rot_about((HX, 0.0, HZ), (0, 1, 0), OPEN_DEG)
chk = B.xform(np.array([[879.0, 245.0, 142.0]]), RH)[0]; assert chk[0] < HX and chk[2] < HZ, chk                 # the strap top lands below the hinge on the player's side
# B levers: each thrown -90 deg about its own pin (X axis, right-hand) before the strap opens: the upright stem lies down towards +Y (front lever between the straps,
# rear lever towards the wrist, 2.5 cm short of the wrist pin grip); then they ride on the strap hinge
THROW = -90.0
RP = {pt: B.rot_about((0.0, yc, 135.0), (1, 0, 0), THROW) for yc, pt in zip(PINS, (LEVER_F, LEVER_R))}
chk2 = B.xform(np.array([[873.0, PINS[0], 145.0]]), RP[LEVER_F])[0]; assert chk2[1] > PINS[0] + 5 and abs(chk2[2] - 135.0) < 1e-6, chk2
ST = {'stowed_clamped': {}, 'taken_off': {STRAP: rnd(RH), CART: rnd(T), CARR: rnd(T)}, 'straps_open': {STRAP: rnd(RH)},
      'levers_thrown': {pt: rnd(M) for pt, M in RP.items()}, 'taken_off_B': {STRAP: rnd(RH), CART: rnd(T), CARR: rnd(T), **{pt: rnd(RH @ M) for pt, M in RP.items()}}}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (probe stowed); a part not named in a state stays as authored',
      'preview': 'SM_TL26_ProbeStrap (the two straps and latch pins taken out of SM_TL26_Probe_Head) and SM_TL26_ProbeLeverF / R (B only) are preview parts so the straps and levers can be posed; the formal step decides the split',
      'hinge': {'axis': '+Y through (x %.1f, z %.1f): the bottom -X edge of the saddle block' % (HX, HZ), 'openDeg': OPEN_DEG, 'sense': 'the strap swings down and out towards the player; it never passes +X of the hinge'},
      'leverThrow': {'axis': '+X through each latch pin (y %.0f / %.0f, z 135)' % PINS, 'deg': THROW, 'sense': 'the upright stem lies down towards +Y', 'note': 'B only'},
      'cartridgeTakeOff': {'translationCm': [-16.0, 0.0, 10.0], 'parts': [CART, CARR], 'note': 'the rod slides out of the half-round saddle cut towards -X (the player) over the open straps, then is lifted; the pose is held, not a clearance pose'}, 'states': ST}
json.dump(PL, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LAY = {'base': BASE, 'station': {'standing': [838.0, 224.0], 'deckZ': -6.0, 'eye': [838.0, 224.0, 156.0], 'target': [884.0, 249.0, 134.0], 'hfov': 62.0, 'camera': 'B2_01_service_reach'},
       'turretSweep': {'yokeBase': {'z': [100.4, 109.0], 'rMax': 19.8}, 'cheeks': {'z': [109.4, 146.0], 'rMax': 21.0}, 'rule': 'fixed pieces above z 100.4 stay outside r 21 of the slew axis (900, 280)'},
       'hinge': PL['hinge'], 'strapPart': STRAP, 'leverParts': [LEVER_F, LEVER_R], 'pins': list(PINS), 'knuckles': [list(k) for k in KNUCKLES],
       'A': {'post': [[865, 264, 83.7], [877, 276, 111]], 'bar': {'from': [871, 270, 107], 'to': [887.5, 252, 107], 'width': 8, 'height': 6}, 'riser': [[884.5, 248.5, 105], [890.5, 255.5, 124]],
             'pad': [[884, 242.6, 123], [892.4, 258, 126.0]], 'rubberTop': 0.8, 'gapUnderSaddleBlock': 0.6, 'stopBack': [[891, 242.9, 124], [892.3, 257.7, 134]], 'lugFront': [[884.5, 241.3, 123.5], [889.5, 242.9, 128]],
             'knuckle': {'r': 1.0, 'y': [list(k) for k in KNUCKLES]}, 'pinCap': {'r': 0.7, 'y': [[241.3, 242.5], [247.5, 248.7], [256.3, 257.5], [262.5, 263.7]]}},
       'B': {'foot': [[890, 252, 83.7], [898, 268, 99.7]], 'riser': [[891, 240.3, 92], [897, 253, 128.6]], 'pad': [[892, 240, 128.2], [898, 252, 129.7]], 'rubberTop': 0.8, 'gapUnderForearm': 0.3,
             'stop': [[897.9, 240.3, 127], [899.4, 251.7, 135]], 'lever': {'stem': [[872.5, 'y-1.2', 136], [873.6, 'y+1.2', 143.2]], 'paddle': [[871.4, 'y-2.2', 142.8], [873.5, 'y+2.2', 147]], 'y': list(PINS), 'boss': {'r': 2.2, 'x': [872.4, 873.7]}, 'throwDeg': THROW},
             'knuckle': {'r': 1.0, 'y': [list(k) for k in KNUCKLES]}},
       'counts': REP}
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('PR_LAYOUT', json.dumps(REP))
