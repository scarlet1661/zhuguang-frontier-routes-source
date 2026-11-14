# ART-SHIP-C03 candidate-p21-deck-zoning (Claude, MAIN514 backup): deck walking / work zoning on the main-deck top texels only.
# Start = the installed P8 Interior BC / ORM (cloned). The P8 Deck FBX (a3d15b87, geometry + UV0 as installed) is rasterised; a texel may change only
# when it belongs to a main_deck_* face whose normal points up (the walking surface). Flight deck, stair, deck edges / underside and every other
# mesh's island stay byte-identical. Gutter texels change only where their nearest island texel (the P8 jump-flood rule) changed.
# Marks: thin boundary bands around the real service / loading standing areas taken from the layout (bay service faces, cooling cabinet service
# panels, drive service units, the stowed cargo lift, the fore cargo door, the parts store); the aisle is the unmarked remainder.
# BC keeps the existing coating modulation (wear sheen, plate grooves) by a luminance ratio; ORM R (AO) unchanged; normal map not touched.
# Usage: python p21_tex.py <work dir> <attempt 1|2>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K
WORK, ATTEMPT = sys.argv[1], int(sys.argv[2]); SHIP = os.path.dirname(SRCDIR); RES = 2048
P8 = os.path.join(SHIP, 'candidate-p8-interior-material'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
REF = {'fbx/SM_C03_Deck.fbx': 'a3d15b87e2b9ece8d2333b5d1ae3eaa841ff6f10590e6041d69ffb9874a29d65', 'textures/T_C03_Interior_BC.png': '549f29161df040facbdd394ca1c2e73a20731cf79a7cd902da8cd20e6bbd9460',
       'textures/T_C03_Interior_ORM.png': '8526d552e46fa5b15c833ab3c81ed8a11ab51075f9ae4085391d4e0218e28d14', 'textures/T_C03_Interior_N.png': 'ffd83f0368b931368670f5606e889b7484d3bdb7dfabe7169de52a57d0a67a80'}
for f, s in REF.items(): assert sha(os.path.join(P8, *f.split('/'))) == s, ('P8 reference changed', f)
L0 = json.load(open(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json'), encoding='utf-8')); LAY = L0['layout']
def load(path, name):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    return {'name': name, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'uv': uv}
# all four P8 meshes for atlas coverage (gutter rule); the Deck for the walking-surface classification
MS = [load(os.path.join(P8, 'fbx', n + '.fbx'), n) for n in ('SM_C03_Deck', 'SM_C03_Interior', 'SM_C03_Cooling_A', 'SM_C03_Cooling_B')]; D = MS[0]
pieces = [p for p in L0['pieces'] if p['file'] == 'SM_C03_Deck']; pf = []
for p in pieces: pf += [p['name']] * len(p['F'])
assert len(pf) == len(D['ends']), 'deck face -> piece mapping'
cen = np.array([D['V'][D['corner'][s:e + 1]].mean(0) for s, e in zip(D['starts'], D['ends'])]) * [1, -1, 1]
for f, p in enumerate(pf):
    a = np.array([q for q in pieces if q['name'] == p][0]['V'], float); assert (cen[f] >= a.min(0) - 0.05).all() and (cen[f] <= a.max(0) + 0.05).all(), (f, p)
fn = []
for s, e in zip(D['starts'], D['ends']):
    Q = D['V'][D['corner'][s:e + 1]] * [1, -1, 1]; nn = np.cross(Q - Q.mean(0), np.roll(Q, -1, 0) - Q.mean(0)).sum(0); fn.append(nn / max(np.linalg.norm(nn), 1e-12))
fn = np.array(fn); TOPF = np.array([p.startswith('main_deck_') for p in pf]) & (np.abs(fn[:, 2]) > 0.99) & (np.abs(cen[:, 2] + 30) < 0.01)
# ------------------------------------------------------------------ rasterise (owner per texel; any second owner is an overlap)
OWN = np.full((RES, RES), -1, np.int32); TRI = np.zeros((RES, RES, 3), np.int64); BAR = np.zeros((RES, RES, 3)); MINB = np.zeros((RES, RES)); OVER = []
COV = np.zeros((RES, RES), bool); gid = 0; OFF = []
for mi, m in enumerate(MS):
    OFF.append(gid)
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        cs = np.arange(s, e + 1)
        for k in range(1, len(cs) - 1):
            a, b, c = cs[0], cs[k], cs[k + 1]; uv = m['uv'][[a, b, c]]; px = uv[:, 0] * RES; py = (1 - uv[:, 1]) * RES
            x0, x1 = int(max(0, math.floor(px.min() - .5))), int(min(RES - 1, math.ceil(px.max() + .5))); y0, y1 = int(max(0, math.floor(py.min() - .5))), int(min(RES - 1, math.ceil(py.max() + .5)))
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
            if abs(d) < 1e-12: continue
            l0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / d; l1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / d; l2 = 1 - l0 - l1
            mb = np.minimum(np.minimum(l0, l1), l2); ins = mb >= -1e-9
            if not ins.any(): continue
            sub = (slice(y0, y1 + 1), slice(x0, x1 + 1)); COV[sub] |= ins
            if mi == 0:
                O = OWN[sub]; taken = O >= 0; clash = (O != f) & taken & (MINB[sub] > 1e-3) & (mb > 1e-3)
                if clash.any(): OVER.append((f, sorted(set(O[clash].tolist()))))
                w = ins & (~taken | (mb > MINB[sub])); O[w] = f; MINB[sub][w] = mb[w]; T = TRI[sub]; T[w] = (a, b, c); B = BAR[sub]; B[w, 0] = l0[w]; B[w, 1] = l1[w]; B[w, 2] = l2[w]
# deck-top texels shared with any non-top deck face, or with another mesh, would be unsafe
other = np.zeros((RES, RES), bool)
for mi, m in enumerate(MS[1:], 1):
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        uv = m['uv'][s:e + 1]; px = uv[:, 0] * RES; py = (1 - uv[:, 1]) * RES
        x0, x1 = int(max(0, math.floor(px.min()))), int(min(RES - 1, math.ceil(px.max()))); y0, y1 = int(max(0, math.floor(py.min()))), int(min(RES - 1, math.ceil(py.max())))
        if x1 >= x0 and y1 >= y0: other[y0:y1 + 1, x0:x1 + 1] = True                  # conservative: the face's UV box
deckTop = (OWN >= 0) & TOPF[np.maximum(OWN, 0)]
OV = {'deckSelfOverlapFaces': len(OVER), 'deckTopTexelsInsideOtherMeshUVBoxes': int((deckTop & other).sum())}
ys, xs = np.nonzero(deckTop); n = len(ys)
tri = TRI[ys, xs]; bar = BAR[ys, xs]; P = (D['V'][D['corner'][tri]] * bar[..., None]).sum(1) * [1, -1, 1]; X, Y = P[:, 0], P[:, 1]
U = D['uv'][tri]; Pt = D['V'][D['corner'][tri]]; e1 = Pt[:, 1] - Pt[:, 0]; e2 = Pt[:, 2] - Pt[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
TUl = np.linalg.norm((e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None], axis=1); TVl = np.linalg.norm((e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None], axis=1); CMPT = np.sqrt(TUl * TVl) / RES
# ------------------------------------------------------------------ zones (UE cm, deck top Z -30), all from the frozen layout
# attempt 1 (preview only): closed 4 cm boxes in saturated ochre alternated left / right along the service aisle and read busy, like a board.
# attempt 2: 5 cm muted grey-ochre; each standing zone is open on the side of the equipment it serves (the service face closes it), so one line
# faces the aisle with two short returns; only the stowed-lift footprint (a keep-clear area away from equipment) stays closed.
BAND = {1: 4.0, 2: 5.0}[ATTEMPT]; MARK = {1: (0.520, 0.460, 0.260), 2: (0.440, 0.410, 0.300)}[ATTEMPT]; MARK_RO = 0.62; INSET = 4.0; OPEN = ATTEMPT == 2
ZONES = []                                                                       # (name, (x0, x1, y0, y1), open side or None)
for b in LAY['bays']:                                                            # in front of each bay service face (starboard, Y 123)
    x0, x1 = b['serviceFace']['x']; ZONES.append(('bayService_' + b['id'], (x0, x1, 123.0 + INSET, 123.0 + 55.0), 'y0'))
for c in LAY['cooling']:                                                         # in front of each cooling cabinet service panel (Y 277 .. 280)
    sp = [p for p in L0['pieces'] if p['name'] == c['id'] + '_service_panel'][0]; a = np.array(sp['V'], float); x0, x1 = a[:, 0].min(), a[:, 0].max()
    ZONES.append(('coolingService_' + c['id'], (x0, x1, 277.0 - 55.0, 277.0 - INSET), 'y1'))
for sgn, nm in ((-1, 'left'), (1, 'right')):                                     # drive service units in the aft room (front faces at |Y| 275)
    ZONES.append(('driveService_' + nm, (-1430.0, -1250.0, *sorted((sgn * (275.0 - INSET), sgn * (275.0 - 60.0)))), 'y0' if sgn < 0 else 'y1'))
lf = LAY['lift']; ZONES.append(('liftStowed', (lf['stowedMin'][0] - 6, lf['stowedMax'][0] + 6, lf['stowedMin'][1] + 6, lf['stowedMax'][1] + 6), None))   # the stowed lift footprint (keep clear)
h = [x for x in LAY['hatches'] if x['id'] == 'cargo_door_fore'][0]; ZONES.append(('foreDoorLoading', (h['x'][0] + 10, h['x'][1] - 10, -430.0, -330.0), 'y0'))
ZONES.append(('partsStore', (-10.0, 130.0, -335.0, -280.0), 'y0'))               # in front of the parts store shelf (Y -340)
def rect_band(x0, x1, y0, y1, open_side):
    e = {'x0': X - x0, 'x1': x1 - X, 'y0': Y - y0, 'y1': y1 - Y}                  # distance to each edge, positive inside
    inside = np.minimum.reduce(list(e.values()))
    if open_side is None or not OPEN:
        dk = inside
    else:
        dk = np.minimum.reduce([v for k_, v in e.items() if k_ != open_side])
    return np.clip(0.5 + inside / 1.2, 0, 1) * np.clip(0.5 + (BAND - dk) / 1.2, 0, 1)
cov = np.zeros(n); ZREP = {}
for nm, (x0, x1, y0, y1), op in ZONES:
    c = rect_band(x0, x1, y0, y1, op); cov = np.maximum(cov, c); ZREP[nm] = {'rectCm': [round(v, 1) for v in (x0, x1, y0, y1)], 'openSide': op if OPEN else None, 'texels': int((c > 0).sum())}
# keep away from the robot home pad (other mesh) and its surroundings, and from the stair foot
pad = [p for p in json.load(open(os.path.join(SHIP, 'candidate-p5-window-liner', 'data', 'p5.json'), encoding='utf-8'))['interiorPieces'] if p['name'] == 'robot_home_pad'][0]; pa = np.array(pad['V'], float)
near_pad = (X > pa[:, 0].min() - 60) & (X < pa[:, 0].max() + 60) & (Y > pa[:, 1].min() - 60) & (Y < pa[:, 1].max() + 60); cov[near_pad] = 0
cov[(X > 440) & (np.abs(Y) < 80)] = 0
# ------------------------------------------------------------------ apply
BC8 = np.asarray(Image.open(os.path.join(P8, 'textures', 'T_C03_Interior_BC.png')).convert('RGB')); ORM8 = np.asarray(Image.open(os.path.join(P8, 'textures', 'T_C03_Interior_ORM.png')).convert('RGB'))
lin = lambda c: np.where(np.asarray(c) <= 0.04045, np.asarray(c) / 12.92, ((np.asarray(c) + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
DECK = (0.165, 0.172, 0.180)                                                     # the P8 attempt-2 deck coating
k = cov > 0; old = lin(BC8[ys[k], xs[k]] / 255.0); m = old.mean(1) / lin(np.array(DECK)).mean(); tgt = lin(np.array(MARK))[None, :] * np.clip(m, 0.6, 1.6)[:, None]
new = old * (1 - cov[k, None]) + tgt * cov[k, None]; bcv = np.clip(np.round(srgb(np.clip(new, 0, 1)) * 255), 0, 255).astype(np.uint8)
ro_old = ORM8[ys[k], xs[k], 1] / 255.0; ro_new = ro_old * (1 - cov[k]) + MARK_RO * cov[k]; me_new = ORM8[ys[k], xs[k], 2] / 255.0 * (1 - cov[k])
BC = BC8.copy(); ORM = ORM8.copy(); BC[ys[k], xs[k]] = bcv; ORM[ys[k], xs[k], 1] = np.round(ro_new * 255).astype(np.uint8); ORM[ys[k], xs[k], 2] = np.round(me_new * 255).astype(np.uint8)
# gutter dilation: P8 gutters copy their nearest covered texel (jump flood over the whole atlas coverage); follow it only where that texel changed
def jfa(mask):
    near_ = np.where(mask[..., None], np.stack(np.nonzero(np.ones_like(mask)), -1).reshape(RES, RES, 2), -1).astype(np.int32); kk = RES // 2; yy, xx = np.mgrid[0:RES, 0:RES]
    while kk >= 1:
        best = near_.copy(); bd = np.where(best[..., 0] >= 0, (best[..., 0] - yy) ** 2 + (best[..., 1] - xx) ** 2, 1 << 40)
        for dy in (-kk, 0, kk):
            for dx in (-kk, 0, kk):
                if dy == 0 and dx == 0: continue
                cand = np.full_like(near_, -1); ys0, ye0 = max(0, -dy), RES - max(0, dy); xs0, xe0 = max(0, -dx), RES - max(0, dx); cand[ys0:ye0, xs0:xe0] = near_[ys0 + dy:ye0 + dy, xs0 + dx:xe0 + dx]
                cd = np.where(cand[..., 0] >= 0, (cand[..., 0] - yy) ** 2 + (cand[..., 1] - xx) ** 2, 1 << 40); b = cd < bd; best[b] = cand[b]; bd[b] = cd[b]
        near_ = best; kk //= 2
    return near_
NEAR = jfa(COV); chgI = np.zeros((RES, RES), bool); chgI[ys[k], xs[k]] = True
gut = ~COV & chgI[NEAR[..., 0], NEAR[..., 1]]; gy, gx = np.nonzero(gut); BC[gy, gx] = BC[NEAR[gy, gx, 0], NEAR[gy, gx, 1]]; ORM[gy, gx] = ORM[NEAR[gy, gx, 0], NEAR[gy, gx, 1]]
# P8's own gutters: were they built by the same nearest-texel rule? (documented, not asserted)
g8 = ~COV; same = (BC8[g8] == BC8[NEAR[..., 0], NEAR[..., 1]][g8]).all(1).mean()
chg = (BC != BC8).any(2) | (ORM != ORM8).any(2); allowed = chgI | gut
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
Image.fromarray(BC, 'RGB').save(os.path.join(WORK, 'textures', 'T_C03_Interior_BC.png'), optimize=True); Image.fromarray(ORM, 'RGB').save(os.path.join(WORK, 'textures', 'T_C03_Interior_ORM.png'), optimize=True)
Image.fromarray((chg * 255).astype(np.uint8), 'L').save(os.path.join(WORK, 'data', 'changed-texels.png'), optimize=True)
faces = sorted(set(OWN[ys[k], xs[k]].tolist()))
CHK = {'changedTexels': int(chg.sum()), 'changedDeckTopTexels': int(k.sum()), 'changedGutterTexels': int((chg & ~COV).sum()), 'outsideAllowed': int((chg & ~allowed).sum()),
       'onlyDeckTopIslandTexels': bool(((chg & COV) & ~deckTop).sum() == 0), 'aoChannelUnchanged': bool((ORM[..., 0] == ORM8[..., 0]).all()), 'mapSize': list(BC.shape), 'rgbNoAlpha': True,
       'p8GutterNearestRuleShare': round(float(same), 4), 'overlap': OV, 'deckTopTexels': int(deckTop.sum()), 'cmPerTexelDeckTop': np.percentile(CMPT, [5, 50, 95]).round(2).tolist(),
       'sourceFaces': {'count': len(faces), 'pieces': sorted(set(pf[f] for f in faces))}}
json.dump({'attempt': ATTEMPT, 'band': {'widthCm': BAND, 'srgb': MARK, 'roughness': MARK_RO, 'metallic': 0.0}, 'zones': ZREP, 'checks': CHK,
           'excluded': ['flight_deck_*', 'stair_*', 'deck edges and underside', 'within 60 cm of the robot home pad (Interior mesh)', 'the stair foot (X > 440, |Y| < 80)'],
           'reference': REF}, open(os.path.join(WORK, 'data', 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P21_TEX', ATTEMPT, json.dumps({'zones': {z: v['texels'] for z, v in ZREP.items()}, 'checks': CHK}))
