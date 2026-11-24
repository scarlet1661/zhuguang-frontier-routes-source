# ART-SHIP-C03 candidate-p30-shoulder-radiators (Claude, MAIN751): shoulder radiator louvre assemblies on SM_C03_Hull.
# Source = the installed P18-r1 hull FBX (9084b995). ONLY the faces of the pieces radiator_<k>_* and louvre_<k>_* are replaced (k 1 = port, UE -Y;
# k 0 = starboard); every other face keeps position, normal, UV0, UV1 and slot value-equal, in the same order.
# Frame of one side: the seven original radiator slabs give eight stations X = -1020 + 120 i; at each station the outboard / inboard skin points
# O0 / O1 (h 0), the across direction E and the outward normal N of the shoulder facet. A point (X, d from the outboard or the inboard edge, h above the
# skin) is the linear blend of the two neighbouring stations - the same ruled surface the original slabs follow. Envelope = the original footprint
# X -1020..-180, the full band width (about 78.9 cm), h -2..9 (9 = the original louvre top).
# Assembly per side (cm):
#   long rails      7 wide on both long edges, top h 8.6, 1.8 chamfer on the outer top edge; seven segments sharing their station rings
#   end rails       7 long at both ends between the long rails, top 8.5, chamfered outwards
#   tray            the slot floor: closed sheet h -1.6..1.0 between the rails
#   cross-members   six, 8 long on the interior stations, top 8.5 (level with the frame): seven bays, the frame reads as one grid from the bow
#   blades          three per bay (21): 30 cm chord, 1.2 thick bent sheet, AFT edge raised: gentle aft facet (top 8.4 -> 6.6 over 20 cm, 5 deg),
#                   crease, steeper fore facet (6.6 -> 2.6 over 10 cm, 22 deg) so each blade shows two tones from either end; a 1 x 3 cm
#                   down-turned hem on the raised edge; plan gap to the next blade about 7-8 cm where the tray shows; ends 1.2 cm short of the rails
#   seats           two per blade: block under the aft facet at each blade end, on the tray and into the rail, sloped top 0.4 cm inside the blade
#                   underside (faces hidden inside the tray / rail are left out)
# Slots as the originals: rails / tray / cross-members / seats -> mat_0000 on the dark radiator paint swatch; blades -> mat_0003 on the louvre metal
# swatch (flat areas of the installed P20 texture set found and verified here). UV1 by the hull rule (dominant raw axis dropped, metres).
# Usage: python p30_build.py <work dir> <sides: port | both>
import sys, os, json, hashlib, collections
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K
WORK, SIDES = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
SHIP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-C03-playable-v1'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
P18 = os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1'); SRC = os.path.join(P18, 'fbx', 'SM_C03_Hull.fbx'); SRC_SHA = '9084b99523369594e6f1ed1726143849741d4bbeb64ff31cd82e0e4c04ef2354'; assert sha(SRC) == SRC_SHA
P20 = os.path.join(SHIP, 'candidate-p20-exterior-finish'); P7 = os.path.join(SHIP, 'candidate-p7-exterior-material')
UE = lambda a: np.asarray(a, float) * [1, -1, 1]
doc = K.read(SRC); assert K.write_bytes(doc) == doc['bytes']; g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
def uvl(g, nm): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm][0]
def faces_of(g):
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]; MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0])
    U0, U1 = uvl(g, b'UVMap'), uvl(g, b'UV1'); uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]; uv1 = K.value(U1.one('UV').props[0]).reshape(-1, 2)[K.value(U1.one('UVIndex').props[0])]
    return [(V[cor[a:b + 1]], NC[a:b + 1], uv0[a:b + 1], uv1[a:b + 1], int(MI[f])) for f, (a, b) in enumerate(zip(st, ends))]
old = faces_of(g); FR = jl(os.path.join(P18, 'reports', 'fbx-report.json'))['pieces']; pf = [None] * len(old)
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): pf[f] = p
assert all(pf)
def slot_names(doc):
    top = {n_.name: n_ for n_ in doc['top']}; objs = top['Objects']
    mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    return [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
SLOTS = slot_names(doc); assert SLOTS == ['mat_0028', 'mat_0000', 'mat_0004', 'mat_0003'], SLOTS
KS = {'port': [1], 'both': [1, 0]}[SIDES]; TARGET = lambda p: any(p.startswith(('radiator_%d_' % k, 'louvre_%d_' % k)) for k in KS)
for k in KS: assert sum(1 for p in FR if p.startswith('radiator_%d_' % k)) == 7 and sum(1 for p in FR if p.startswith('louvre_%d_' % k)) == 10
# ---------------------------------------------------------------- swatches of the installed P20 set (flat, AO >= 250, flat normal)
BC = np.asarray(Image.open(os.path.join(P20, 'textures', 'T_C03_Exterior_BC.png')).convert('RGB')).astype(int); ORM = np.asarray(Image.open(os.path.join(P20, 'textures', 'T_C03_Exterior_ORM.png')).convert('RGB')).astype(int)
NRM = np.asarray(Image.open(os.path.join(P7, 'textures', 'T_C03_Exterior_N.png')).convert('RGB')).astype(int); HALF = 3; DENS = 0.03      # texel / cm
def find_swatch(piece, slot):
    best = None
    for f in range(FR[piece]['new']['faceStart'], FR[piece]['new']['faceStart'] + FR[piece]['new']['faceCount']):
        uv = old[f][2]; lo, hi = uv.min(0), uv.max(0); c0, c1 = int(np.ceil(lo[0] * 2048)) + HALF + 1, int(hi[0] * 2048) - HALF - 1; r0, r1 = int(np.ceil((1 - hi[1]) * 2048)) + HALF + 1, int((1 - lo[1]) * 2048) - HALF - 1
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                w = (slice(r - HALF, r + HALF + 1), slice(c - HALF, c + HALF + 1)); spread = max(np.ptp(BC[w].reshape(-1, 3), 0).max(), np.ptp(ORM[w].reshape(-1, 3), 0).max(), np.ptp(NRM[w].reshape(-1, 3), 0).max())
                ao = ORM[w][..., 0].min(); key = (spread, -ao, abs(r - (r0 + r1) / 2) + abs(c - (c0 + c1) / 2))
                if ao >= 250 and (best is None or key < best[0]): best = (key, r, c, f)
    assert best is not None and best[0][0] <= 3, (piece, best)                 # at most 3 / 255 levels inside the window (BC, ORM and normal)
    _, r, c, f = best; assert old[f][4] == slot
    return {'texel': [r, c], 'fromPiece': piece, 'fromFace': f - FR[piece]['new']['faceStart'], 'bcSrgb': BC[r, c].tolist(), 'orm': ORM[r, c].tolist(), 'normal': NRM[r, c].tolist(), 'uniformHalfWindow': HALF, 'windowSpreadLevels': int(best[0][0]), 'slot': SLOTS[slot], 'slotIndex': slot}
SW = {'dark': find_swatch('radiator_1_0', 1), 'metal': find_swatch('louvre_1_0', 3)}
# ---------------------------------------------------------------- stations from the original radiator slabs
DEV = []                                                              # station frame deviations (float32 source vertices)
def stations(k):
    sgn = -1.0 if k == 1 else 1.0; nref = np.array([0, sgn * 0.40, 0.92]); eref = np.array([0, -sgn * 0.92, 0.40]); S = {}
    for i in range(7):
        r = FR['radiator_%d_%d' % (k, i)]['new']; pts = np.unique(np.round(np.concatenate([UE(old[f][0]) for f in range(r['faceStart'], r['faceStart'] + r['faceCount'])]), 6), axis=0); assert len(pts) == 8
        for x in sorted(set(np.round(pts[:, 0], 4))):
            q = pts[np.abs(pts[:, 0] - x) < 1e-3]; assert len(q) == 4; q = q[np.argsort(q @ eref)]; lo, hi = q[:2], q[2:]; lo = lo[np.argsort(lo @ nref)]; hi = hi[np.argsort(hi @ nref)]
            N = (lo[1] - lo[0]) / 7.0; DEV.append(max(abs(np.linalg.norm(N) - 1), np.abs((hi[1] - hi[0]) / 7.0 - N).max())); assert DEV[-1] < 5e-3, DEV[-1]; N = N / np.linalg.norm(N); O0 = lo[0] + 2 * N; O1 = hi[0] + 2 * N; Wd = np.linalg.norm(O1 - O0); st_ = {'O0': O0, 'O1': O1, 'E': (O1 - O0) / Wd, 'N': N / np.linalg.norm(N), 'Wd': Wd}
            if x in S: assert np.allclose(S[x]['O0'], O0, atol=5e-3) and np.allclose(S[x]['O1'], O1, atol=5e-3)
            S[x] = st_
    xs = sorted(S); assert len(xs) == 8 and np.allclose(np.diff(xs), 120) and abs(xs[0] + 1020) < 1e-6; return xs, [S[x] for x in xs]
def mapper(k):
    xs, ST = stations(k)
    def at(i, side, d, h): s = ST[i]; return (s['O0'] + d * s['E'] if side == 'o' else s['O1'] - d * s['E']) + h * s['N']
    def P(x, side, d, h):
        i = min(6, max(0, int(np.floor((x - xs[0]) / 120.0 + 1e-9)))); t = (x - xs[i]) / 120.0; return (1 - t) * at(i, side, d, h) + t * at(i + 1, side, d, h)
    return xs, ST, P
# ---------------------------------------------------------------- parameters
PRM = {'rail': {'width': 7.0, 'top': 8.6, 'chamfer': 1.8, 'bottom': -2.0}, 'endRail': {'length': 7.0, 'top': 8.5, 'inset': 0.4, 'chamfer': 1.7}, 'tray': {'top': 1.0, 'bottom': -1.6, 'edge': 0.8},
       'cross': {'length': 8.0, 'top': 8.5, 'bottom': 0.6, 'embed': 0.4},
       'blade': {'perBay': 3, 'chord': 30.0, 'thick': 1.2, 'aftTop': 8.4, 'creaseAt': 20.0, 'creaseTop': 6.6, 'foreTop': 2.6, 'hem': 1.0, 'hemBottom': 5.4, 'startMargin': 1.5, 'endGap': 1.2},
       'seat': {'base': 0.7, 'into': 0.4, 'd0': 6.6, 'd1': 10.4, 'aftOffset': 1.4, 'foreOffset': 0.6}, 'envelope': {'x': [-1020.0, -180.0], 'h': [-2.0, 9.0]}}
def build_side(k):
    xs, ST, P = mapper(k); out = []                                    # out: (piece, kind, quad/tri UE points CCW about the outward normal)
    def face(piece, sw, pts, inside):
        pts = np.array(pts, float); a = np.zeros(3)
        for i in range(len(pts)): a += np.cross(pts[i], pts[(i + 1) % len(pts)])
        if a @ (pts.mean(0) - inside) < 0: pts = pts[::-1]
        out.append((piece, sw, pts))
    def prism(piece, sw, prof, sideA, dA, sideB, dB, caps=True):       # (x, h) profile extruded across the band from (sideA, dA) to (sideB, dB); profile convex
        A = [P(x, sideA, dA, h) for x, h in prof]; B = [P(x, sideB, dB, h) for x, h in prof]; c = (np.mean(A, 0) + np.mean(B, 0)) / 2; n = len(prof)
        for i in range(n): face(piece, sw, [A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]], c)
        if caps:
            for R in (A, B):
                if n <= 4: face(piece, sw, R, c)
                else: face(piece, sw, R[:4], c); face(piece, sw, [R[0], R[3]] + R[4:], c)
    # long rails: (d, h) profile along the stations, shared rings
    r_ = PRM['rail']; prof = [(0, r_['bottom']), (r_['width'], r_['bottom']), (r_['width'], r_['top']), (r_['chamfer'], r_['top']), (0, r_['top'] - r_['chamfer'])]
    for side, nm in (('o', 'rail_out'), ('i', 'rail_in')):
        rings = [[(lambda s: (s['O0'] + d * s['E'] if side == 'o' else s['O1'] - d * s['E']) + h * s['N'])(ST[j]) for d, h in prof] for j in range(8)]; piece = 'radiator_%d_%s' % (k, nm)
        for j in range(7):
            c = (np.mean(rings[j], 0) + np.mean(rings[j + 1], 0)) / 2
            for i in range(5): face(piece, 'dark', [rings[j][i], rings[j][(i + 1) % 5], rings[j + 1][(i + 1) % 5], rings[j + 1][i]], c)
        for R, cc in ((rings[0], np.mean(rings[1], 0)), (rings[7], np.mean(rings[6], 0))): face(piece, 'dark', R[:4], cc); face(piece, 'dark', [R[0], R[3], R[4]], cc)
    # end rails (aft at X -1020, fore at X -180), chamfer on the outer top edge
    e_ = PRM['endRail']; dj = r_['width'] - e_['inset']
    for nm, x0, sg in (('end_aft', xs[0] + e_['inset'], 1), ('end_fore', xs[7] - e_['inset'], -1)):
        prof = [(x0, r_['bottom'] + 0.4), (x0 + sg * e_['length'], r_['bottom'] + 0.4), (x0 + sg * e_['length'], e_['top']), (x0 + sg * e_['chamfer'], e_['top']), (x0, e_['top'] - e_['chamfer'])]
        prism('radiator_%d_%s' % (k, nm), 'dark', prof, 'o', dj, 'i', dj)
    # tray (slot floor): closed sheet, per bay, shared rings
    t_ = PRM['tray']; x_in0, x_in1 = xs[0] + 0.8, xs[7] - 0.8; cuts = [x_in0] + xs[1:7] + [x_in1]; prof4 = [('o', t_['edge'], t_['bottom']), ('i', t_['edge'], t_['bottom']), ('i', t_['edge'], t_['top']), ('o', t_['edge'], t_['top'])]
    rings = [[P(x, s, d, h) for s, d, h in prof4] for x in cuts]; piece = 'radiator_%d_tray' % k
    for j in range(7):
        c = (np.mean(rings[j], 0) + np.mean(rings[j + 1], 0)) / 2
        for i in range(4): face(piece, 'dark', [rings[j][i], rings[j][(i + 1) % 4], rings[j + 1][(i + 1) % 4], rings[j + 1][i]], c)
    face(piece, 'dark', rings[0], np.mean(rings[1], 0)); face(piece, 'dark', rings[7], np.mean(rings[6], 0))
    # cross-members on the six interior stations
    c_ = PRM['cross']; dc = r_['width'] - c_['embed']
    for j in range(1, 7):
        x0, x1 = xs[j] - c_['length'] / 2, xs[j] + c_['length'] / 2; prism('radiator_%d_cross_%d' % (k, j), 'dark', [(x0, c_['bottom']), (x1, c_['bottom']), (x1, c_['top']), (x0, c_['top'])], 'o', dc, 'i', dc)
    # blades + seats
    b_ = PRM['blade']; s_ = PRM['seat']; blades = []; dend = r_['width'] + b_['endGap']; n = 0
    def top(xa, x):                                                    # creased blade: gentle aft facet down to the crease, steeper fore facet
        xc = xa + b_['creaseAt']; return b_['aftTop'] + (b_['creaseTop'] - b_['aftTop']) * (x - xa) / b_['creaseAt'] if x <= xc else b_['creaseTop'] + (b_['foreTop'] - b_['creaseTop']) * (x - xc) / (b_['chord'] - b_['creaseAt'])
    for j in range(7):
        c0 = (xs[0] + e_['inset'] + e_['length']) if j == 0 else xs[j] + c_['length'] / 2; c1 = (xs[7] - e_['inset'] - e_['length']) if j == 6 else xs[j + 1] - c_['length'] / 2; pitch = (c1 - c0) / b_['perBay']
        for m in range(b_['perBay']):
            xa = c0 + m * pitch + b_['startMargin']; xf = xa + b_['chord']; xh = xa + b_['hem']; xc = xa + b_['creaseAt']; piece = 'louvre_%d_%d' % (k, n); hsplit = (b_['aftTop'] + b_['hemBottom']) / 2
            und = lambda x, xa=xa: top(xa, x) - b_['thick']
            keys = {'at': (xa, b_['aftTop']), 'am': (xa, hsplit), 'ab': (xa, b_['hemBottom']), 'ht': (xh, top(xa, xh)), 'hu': (xh, und(xh)), 'hb': (xh, b_['hemBottom']), 'ct': (xc, b_['creaseTop']), 'cu': (xc, und(xc)),
                    'ft': (xf, b_['foreTop']), 'fb': (xf, b_['foreTop'] - b_['thick'])}
            A = {key: P(x, 'o', dend, h) for key, (x, h) in keys.items()}; B = {key: P(x, 'i', dend, h) for key, (x, h) in keys.items()}
            ca = sum(R[q] for R in (A, B) for q in ('ht', 'hu', 'ct', 'cu')) / 8; cf = sum(R[q] for R in (A, B) for q in ('ct', 'cu', 'ft', 'fb')) / 8; ch = sum(R[q] for R in (A, B) for q in ('at', 'ab', 'ht', 'hb')) / 8
            Q = lambda a, b, c, d, inside: face(piece, 'metal', [a, b, c, d], inside)
            Q(A['at'], A['ht'], B['ht'], B['at'], ch); Q(A['ht'], A['ct'], B['ct'], B['ht'], ca); Q(A['ct'], A['ft'], B['ft'], B['ct'], cf)      # top: hem strip, aft facet, fore facet
            Q(A['ft'], A['fb'], B['fb'], B['ft'], cf); Q(A['fb'], A['cu'], B['cu'], B['fb'], cf); Q(A['cu'], A['hu'], B['hu'], B['cu'], ca)      # fore edge, underside fore + aft
            Q(A['hu'], A['hb'], B['hb'], B['hu'], ch); Q(A['hb'], A['ab'], B['ab'], B['hb'], ch)            # hem inner face, hem bottom
            Q(A['ab'], A['am'], B['am'], B['ab'], ch); Q(A['am'], A['at'], B['at'], B['am'], ch)            # raised aft face, split at mid height (cap vertices)
            for R in (A, B):
                Q(R['ht'], R['ct'], R['cu'], R['hu'], ca); Q(R['ct'], R['ft'], R['fb'], R['cu'], cf)        # end: aft plate, fore plate
                Q(R['at'], R['ht'], R['hu'], R['am'], ch); Q(R['am'], R['hu'], R['hb'], R['ab'], ch)        # end: hem, upper + lower
            blades.append({'piece': piece, 'bay': j, 'aftX': round(xa, 3), 'creaseX': round(xc, 3), 'foreX': round(xf, 3), 'pitch': round(pitch, 3)}); n += 1
            # seats: block under the aft facet at both blade ends, top 0.4 inside the blade underside; the bottom (inside the tray) and the rail-side cheek (inside the rail) are left out
            xs0 = xa + s_['aftOffset']; xs1 = xc - s_['foreOffset']
            for side in ('o', 'i'):
                sp = 'radiator_%d_seat_%d_%s' % (k, n - 1, side); prof = [(xs0, s_['base']), (xs1, s_['base']), (xs1, und(xs1) + s_['into']), (xs0, und(xs0) + s_['into'])]
                Aq = [P(x, side, s_['d0'], h) for x, h in prof]; Bq = [P(x, side, s_['d1'], h) for x, h in prof]; cc = (np.mean(Aq, 0) + np.mean(Bq, 0)) / 2
                for i in (1, 2, 3): face(sp, 'dark', [Aq[i], Aq[(i + 1) % 4], Bq[(i + 1) % 4], Bq[i]], cc)          # fore face, sloped top, aft face
                face(sp, 'dark', Bq, cc)                                                                        # inner cheek
    return out, blades, xs, ST, P
def uv1_rule(Praw, nraw): ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.asarray(Praw, float)[:, keep] / 100.0
def raw_loop(Pr):
    a = np.zeros(3)
    for i in range(len(Pr)): a += np.cross(Pr[i], Pr[(i + 1) % len(Pr)])
    return a
def to_raw(piece, sw, Q):                                              # UE CCW-outward polygon -> raw face tuple (mirrored, reversed), flat normal, swatch UV0, rule UV1
    aa = np.zeros(3)
    for i in range(len(Q)): aa += np.cross(Q[i], Q[(i + 1) % len(Q)])
    nrm = aa / np.linalg.norm(aa); t1 = (Q[1] - Q[0]) / np.linalg.norm(Q[1] - Q[0]); t2 = np.cross(nrm, t1); c = Q.mean(0); r, cc = SW[sw]['texel']
    uvw = np.c_[cc + 0.5 + (Q - c) @ t1 * DENS, r + 0.5 + (Q - c) @ t2 * DENS] / 2048.0; uvw[:, 1] = 1 - uvw[:, 1]; assert np.abs((Q - c) @ np.c_[t1, t2] * DENS).max() <= HALF - 0.4, (piece, np.abs((Q - c) @ np.c_[t1, t2] * DENS).max())
    Qr = (Q * [1, -1, 1])[::-1]; Nr = np.tile(nrm * [1, -1, 1], (len(Q), 1)); return (Qr, Nr, uvw[::-1], uv1_rule(Qr, raw_loop(Qr)), SW[sw]['slotIndex'])
NEW = {}; INFO = {}
for k in KS:
    out, blades, xs, ST, P = build_side(k); by = collections.OrderedDict()
    for piece, sw, Q in out: by.setdefault(piece, []).append((sw, Q))
    NEW[k] = by; INFO[k] = {'blades': blades, 'stations': [{'x': x, 'outboard': s['O0'].round(4).tolist(), 'inboard': s['O1'].round(4).tolist(), 'normal': s['N'].round(5).tolist(), 'width': round(float(s['Wd']), 3)} for x, s in zip(xs, ST)]}
# ---------------------------------------------------------------- splice: kept faces in order; each side's new pieces where its first old piece was
out_faces, ranges, kept_map = [], collections.OrderedDict(), []
done = set()
for f, F in enumerate(old):
    p = pf[f]
    if not TARGET(p):
        if p not in ranges: ranges[p] = {'old': dict(FR[p]['new']), 'new': {'faceStart': len(out_faces), 'faceCount': 0}}
        ranges[p]['new']['faceCount'] += 1; kept_map.append((f, len(out_faces))); out_faces.append(F); continue
    k = int(p.split('_')[1]); grp = (p.split('_')[0], k)
    if grp in done: continue
    done.add(grp)
    for piece, lst in NEW[k].items():
        if piece.split('_')[0] != grp[0]: continue
        f0 = len(out_faces)
        for sw, Q in lst: out_faces.append(to_raw(piece, sw, Q))
        ranges[piece] = {'old': None, 'new': {'faceStart': f0, 'faceCount': len(out_faces) - f0}}
removed = [p for p in FR if TARGET(p)]
def encode(fs):
    def uniq(rows):
        tab, idx = {}, []
        for r in rows: kk = tuple(float(x) for x in r); idx.append(tab.setdefault(kk, len(tab)))
        return np.array(list(tab.keys()), float), np.array(idx, np.int32)
    Vt, vi = uniq(np.concatenate([f[0] for f in fs])); pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in fs]) - 1; pvi[ends] = -pvi[ends] - 1
    seen = set(); edges = []; s = 0
    for f in fs:
        n = len(f[0])
        for i in range(n):
            a, b = int(vi[s + i]), int(vi[s + (i + 1) % n]); kk = (min(a, b), max(a, b))
            if kk not in seen: seen.add(kk); edges.append(s + i)
        s += n
    Nt, ni = uniq(np.concatenate([f[1] for f in fs])); U0t, u0i = uniq(np.concatenate([f[2] for f in fs])); U1t, u1i = uniq(np.concatenate([f[3] for f in fs]))
    return {'V': Vt, 'PVI': pvi, 'E': np.array(edges, np.int32), 'N': Nt, 'NI': ni, 'U0': U0t, 'U0I': u0i, 'U1': U1t, 'U1I': u1i, 'M': np.array([f[4] for f in fs], np.int32)}
ENC = encode(out_faces); new = {'version': doc['version'], 'top': [K.clone(n_) for n_ in doc['top']], 'footId': doc['footId']}; g2 = [n_ for n_ in new['top'] if n_.name == 'Objects'][0].one('Geometry')
def put(node, t, a): node.props[0] = K.array(t, np.asarray(a).reshape(-1))
put(g2.one('Vertices'), 'd', ENC['V']); put(g2.one('PolygonVertexIndex'), 'i', ENC['PVI']); put(g2.one('Edges'), 'i', ENC['E'])
ln = g2.one('LayerElementNormal'); put(ln.one('Normals'), 'd', ENC['N']); put(ln.one('NormalsIndex'), 'i', ENC['NI'])
for nm_, kk in ((b'UVMap', 'U0'), (b'UV1', 'U1')): L = uvl(g2, nm_); put(L.one('UV'), 'd', ENC[kk]); put(L.one('UVIndex'), 'i', ENC[kk + 'I'])
put(g2.one('LayerElementMaterial').one('Materials'), 'i', ENC['M'])
outb = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', 'SM_C03_Hull.fbx'); open(dst, 'wb').write(outb)
A = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(A['top'])); assert list(pa) == list(pb)
diff = sorted(p for p in pa if pa[p].props != pb[p].props); assert all(p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in diff), diff
back = faces_of([n_ for n_ in A['top'] if n_.name == 'Objects'][0].one('Geometry')); assert len(back) == len(out_faces)
for a_, b_ in zip(back, out_faces):
    for i in range(4): assert np.array_equal(a_[i], b_[i])
    assert a_[4] == b_[4]
for fo, fn in kept_map:                                               # every face outside the target pieces is value-equal to the source, same order
    for i in range(4): assert np.array_equal(back[fn][i], old[fo][i])
    assert back[fn][4] == old[fo][4]
assert [fo for fo, _ in kept_map] == sorted(fo for fo, _ in kept_map) and len(kept_map) == sum(1 for p in pf if not TARGET(p))
tri = lambda fs: int(sum(len(f[0]) - 2 for f in fs)); tris_old, tris_new = tri(old), tri(out_faces); tris_removed = tri([old[f] for f in range(len(old)) if TARGET(pf[f])])
newfaces = [(p, r['new']) for p, r in ranges.items() if r['old'] is None]
np.savez(os.path.join(WORK, 'data', 'new_faces.npz'), **{'%s|%d' % (p, i): UE(out_faces[r['faceStart'] + i][0])[::-1] for p, r in newfaces for i in range(r['faceCount'])})
PM = {'schema': 'c03-p30-part-map/1', 'sides': SIDES, 'source': {'path': 'artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx', 'sha256': SRC_SHA},
      'fbx': {'path': 'fbx/SM_C03_Hull.fbx', 'sha256': hashlib.sha256(outb).hexdigest()}, 'slots': SLOTS, 'triangles': {'source': tris_old, 'removed': tris_removed, 'added': tris_new - (tris_old - tris_removed), 'result': tris_new, 'net': tris_new - tris_old},
      'removedPieces': removed, 'keptFacesValueEqual': len(kept_map), 'changedNodes': diff, 'swatches': SW, 'uv0': {'texelPerCm': DENS, 'rule': 'flat patch around the swatch texel centre, at most %.1f texels from it' % (HALF - 0.4)},
      'parameters': PRM, 'sidesInfo': {('port' if k == 1 else 'starboard'): INFO[k] for k in KS}, 'pieces': ranges}
json.dump(PM, open(os.path.join(WORK, 'data', 'part-map.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('P30_BUILD_OK', PM['fbx']['sha256'][:8], json.dumps(PM['triangles']), 'new pieces', len(newfaces), 'swatches', json.dumps({k_: (v['texel'], v['bcSrgb'], v['orm']) for k_, v in SW.items()}))
