# ART-SHIP-C03 candidate-p22-cockpit-surfaces (Claude, MAIN516): cockpit material sample - seat upholstery, painted console, metal supports.
# The six allowed P17 pieces sample five flat swatches of the P8 atlas that other pieces own, so a separate look needs their own texels.
# Faces whose look changes (seat / riser / metal roles) get new UV0 islands in an atlas area no installed face samples; pad / deck faces keep
# their UV0 (look unchanged). The FBX is NOT re-exported: only the UVMap UV / UVIndex arrays are rewritten (new UV entries appended, indices of
# the moved corners redirected); every other record stays byte-identical. Private copies of P8 BC / ORM / N: only the new island texels change
# (N there = P8's own flat value, because the free area of the P8 normal map holds dilated neighbour normals).
# Usage: python p22_build.py <work dir> <attempt 1|2>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, ATTEMPT = sys.argv[1], int(sys.argv[2]); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-surface-main516.json'); CON_SHA = '443b8ece8607b933fad7438e5c2fee712b6023d69e0684d51a55cfae8b47a2f7'
assert sha(CON) == CON_SHA, 'MAIN516 contract changed: read it again'
CT = jl(CON); B = CT['baseline']
for k in ('mesh', 'pieceRanges', 'swatchSource'): assert sha(B[k]['path']) == B[k]['sha256'], k
for t in B['textures']: assert sha(t['path']) == t['sha256'], t['path']
RES = 2048; P8T = os.path.dirname(B['textures'][0]['path'])
SWATCH = {'riser': (780, 1991), 'metal': (1223, 1604), 'pad': (949, 1917), 'seat': (1684, 1867), 'deck': (1439, 1279)}   # p17_common.SWATCH centres (row, col)
# ------------------------------------------------------------------ the look per P22 role (sRGB base colour, roughness, metallic)
LOOK = {1: {'upholstery': ((0.135, 0.130, 0.125), 0.93, 0.0), 'consolePaint': ((0.300, 0.330, 0.355), 0.66, 0.0), 'trim': ((0.200, 0.205, 0.210), 0.48, 0.8), 'support': ((0.400, 0.410, 0.430), 0.42, 1.0)},
        2: {'upholstery': ((0.150, 0.142, 0.135), 0.93, 0.0), 'consolePaint': ((0.330, 0.360, 0.385), 0.68, 0.0), 'trim': ((0.190, 0.195, 0.200), 0.50, 0.8), 'support': ((0.380, 0.390, 0.410), 0.44, 1.0)}}[ATTEMPT]
UPH_AO_CM, UPH_AO_MIN = (7.0, 0.78) if ATTEMPT == 1 else (9.0, 0.70)                     # soft panel falloff on upholstery faces (pillowed read)
D = 0.6                                                                                     # texel / cm in the new islands
REGION = (420, 860, 755, 1225)                                                              # rows / cols of a free atlas area (checked below: no installed UV box inside, 8 px margin)
PAD = 3                                                                                     # texels of dilation around each island; islands 2 * PAD + 2 apart
# ------------------------------------------------------------------ meshes
def load(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; UV = K.value(L.one('UV').props[0]).reshape(-1, 2); UI = K.value(L.one('UVIndex').props[0])
    return {'doc': doc, 'g': g, 'L': L, 'V': V, 'corner': corner, 'starts': starts, 'ends': ends, 'UV': UV, 'UI': UI, 'uv': UV[UI]}
I = load(B['mesh']['path']); assert K.write_bytes(I['doc']) == I['doc']['bytes'], 'raw round trip'
CP = jl(B['pieceRanges']['path'])['changedPieces']; assert sorted(CP) == sorted(CT['allowedPieces'])
PIECE = {}
for p, v in CP.items():
    for f in range(v['new']['faceStart'], v['new']['faceStart'] + v['new']['faceCount']): PIECE[f] = p
def swatch_role(f):
    c = I['uv'][I['starts'][f]:I['ends'][f] + 1].mean(0); col, row = c[0] * RES - 0.5, (1 - c[1]) * RES - 0.5
    d = {k: math.hypot(row - r, col - cc) for k, (r, cc) in SWATCH.items()}; k = min(d, key=d.get); assert d[k] < 40, (f, d); return k
ROLE = {}
for f, p in PIECE.items():
    s = swatch_role(f)
    if s in ('pad', 'deck'): continue                                                       # look unchanged: keep UV0
    ROLE[f] = {'seat': 'upholstery', 'riser': 'consolePaint'}.get(s) or ('support' if p.startswith('instrument_') and p.endswith('_support') else 'trim')
# ------------------------------------------------------------------ islands: planar per face, shelf packed into REGION
def frame(f):
    Q = I['V'][I['corner'][I['starts'][f]:I['ends'][f] + 1]] * [1, -1, 1]                 # UE cm
    n = np.cross(Q - Q.mean(0), np.roll(Q, -1, 0) - Q.mean(0)).sum(0); n /= np.linalg.norm(n)
    e = [Q[(k + 1) % len(Q)] - Q[k] for k in range(len(Q))]; t1 = max(e, key=np.linalg.norm); t1 = t1 - n * (t1 @ n); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
    a = (Q - Q[0]) @ t1; b = (Q - Q[0]) @ t2; planar = float(np.abs((Q - Q.mean(0)) @ n).max())
    return Q, n, t1, t2, a - a.min(), b - b.min(), planar
ISL = []
for f in sorted(ROLE):
    Q, n, t1, t2, a, b, pl = frame(f); ISL.append({'face': f, 'Q': Q, 'n': n, 't1': t1, 't2': t2, 'a': a * D, 'b': b * D, 'w': a.max() * D, 'h': b.max() * D, 'planarCm': pl})
order = sorted(range(len(ISL)), key=lambda i: -ISL[i]['h']); r0, c0, r1, c1 = REGION; x, y, rowh = c0 + PAD + 1, r0 + PAD + 1, 0
for i in order:
    s = ISL[i]; w, h = math.ceil(s['w']) + 1, math.ceil(s['h']) + 1
    if x + w + PAD + 1 > c1: x, y, rowh = c0 + PAD + 1, y + rowh + 2 * PAD + 2, 0
    assert y + h + PAD + 1 <= r1, 'region full - lower D'
    s['X0'], s['Y0'] = x + 0.5, y + 0.5; x += w + 2 * PAD + 2; rowh = max(rowh, h)
# ------------------------------------------------------------------ new UV0 (append entries, redirect the moved corners)
UV, UI = I['UV'].copy(), I['UI'].copy(); add = []
for s in ISL:
    f = s['face']; ks = np.arange(I['starts'][f], I['ends'][f] + 1); xt = s['X0'] + s['a']; yt = s['Y0'] + s['b']
    for j, k in enumerate(ks): UI[k] = len(UV) + len(add); add.append((xt[j] / RES, 1 - yt[j] / RES))
UVn = np.concatenate([UV, np.array(add)]); new = {'version': I['doc']['version'], 'top': [K.clone(n) for n in I['doc']['top']], 'footId': I['doc']['footId']}
Ln = [k for k in [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry').kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
Ln.one('UV').props[0] = K.array('d', UVn.reshape(-1)); Ln.one('UVIndex').props[0] = K.array('i', UI)
fbx = K.write_bytes(new); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); open(os.path.join(WORK, 'fbx', 'SM_C03_Interior.fbx'), 'wb').write(fbx)
# FBX proof: re-read, every record except UVMap/UV and UVMap/UVIndex byte-identical; corner UVs of unmoved faces identical; UV1 identical
R = K.read(os.path.join(WORK, 'fbx', 'SM_C03_Interior.fbx')); A = dict(K.walk(I['doc']['top'])); Bn = dict(K.walk(R['top'])); assert A.keys() == Bn.keys()
uvpath = [p for p, n in A.items() if n is I['L']][0]; diff = [p for p in A if A[p].props != Bn[p].props]
assert sorted(diff) == sorted([uvpath + '/UV[0]', uvpath + '/UVIndex[0]']), diff
R2 = load(os.path.join(WORK, 'fbx', 'SM_C03_Interior.fbx')); moved = np.zeros(len(I['uv']), bool)
for s in ISL: moved[I['starts'][s['face']]:I['ends'][s['face']] + 1] = True
assert (R2['uv'][~moved] == I['uv'][~moved]).all(), 'unmoved corner UV changed'
# ------------------------------------------------------------------ textures (private copies)
rd = lambda f: np.asarray(Image.open(os.path.join(P8T, f)).convert('RGB')).copy()
BC8, ORM8, N8 = rd('T_C03_Interior_BC.png'), rd('T_C03_Interior_ORM.png'), rd('T_C03_Interior_N.png'); BC, ORM, NM = BC8.copy(), ORM8.copy(), N8.copy()
FLAT = N8[SWATCH['metal']].tolist(); assert FLAT == [128, 128, 255]
lin = lambda c: np.where(np.asarray(c) <= 0.04045, np.asarray(c) / 12.92, ((np.asarray(c) + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
def poly_sd(px, py, P):                                                                     # signed distance (texels) to a convex / simple polygon, < 0 inside
    d = np.full(px.shape, 1e9); inside = np.zeros(px.shape, bool)
    for k in range(len(P)):
        (ax, ay), (bx, by) = P[k], P[(k + 1) % len(P)]; ex, ey = bx - ax, by - ay; t = np.clip(((px - ax) * ex + (py - ay) * ey) / (ex * ex + ey * ey + 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(px - ax - t * ex, py - ay - t * ey))
        if ((ay > py) != (by > py)).any(): pass
        c = ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay + 1e-12) + ax); inside ^= c
    return np.where(inside, -d, d)
OWN = np.full((RES, RES), -1, np.int32); FACEREP = []
for s in ISL:
    f = s['face']; role = ROLE[f]; P = np.c_[s['X0'] + s['a'], s['Y0'] + s['b']]; xa, ya = int(math.floor(P[:, 0].min())) - PAD, int(math.floor(P[:, 1].min())) - PAD; xb, yb = int(math.ceil(P[:, 0].max())) + PAD, int(math.ceil(P[:, 1].max())) + PAD
    gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5); sd = poly_sd(gx, gy, P); m = sd <= PAD
    rr, cc = (gy[m] - 0.5).astype(int), (gx[m] - 0.5).astype(int); assert (OWN[rr, cc] == -1).all(), ('islands overlap', f); OWN[rr, cc] = f
    rgb, ro, me = LOOK[role]; ao = np.ones(m.sum())
    if role == 'upholstery': ao = UPH_AO_MIN + (1 - UPH_AO_MIN) * np.clip(np.maximum(-sd[m], 0) / D / UPH_AO_CM, 0, 1) ** 0.7
    col = np.clip(np.round(srgb(lin(np.array(rgb))[None, :] * np.ones((m.sum(), 1))) * 255), 0, 255).astype(np.uint8)
    BC[rr, cc] = col; ORM[rr, cc, 0] = np.round(ao * 255).astype(np.uint8); ORM[rr, cc, 1] = round(ro * 255); ORM[rr, cc, 2] = round(me * 255); NM[rr, cc] = FLAT
    FACEREP.append({'face': f, 'piece': PIECE[f], 'role': role, 'islandPx': [xa, ya, xb, yb], 'texels': int(m.sum()), 'planarCm': round(s['planarCm'], 4), 'sizeCm': [round(s['w'] / D, 1), round(s['h'] / D, 1)]})
# protection: every UV box of every installed P8-atlas face that is not a moved face (Interior P17 incl. the kept six-piece faces, P8 Deck, P16 Cooling A / B)
PROT = np.zeros((RES, RES), bool)
def boxes(m, skip=()):
    for f, (s_, e_) in enumerate(zip(m['starts'], m['ends'])):
        if f in skip: continue
        uv = m['uv'][s_:e_ + 1]; px = uv[:, 0] * RES; py = (1 - uv[:, 1]) * RES; x0, x1 = int(max(0, math.floor(px.min()) - 1)), int(min(RES - 1, math.ceil(px.max()) + 1)); y0, y1 = int(max(0, math.floor(py.min()) - 1)), int(min(RES - 1, math.ceil(py.max()) + 1))
        PROT[y0:y1 + 1, x0:x1 + 1] = True
boxes(I, set(ROLE))
for nm, pk in (('SM_C03_Deck', 'candidate-p8-interior-material'), ('SM_C03_Cooling_A', 'candidate-p16-coldchain-detail'), ('SM_C03_Cooling_B', 'candidate-p16-coldchain-detail')): boxes(load(os.path.join(SHIP, pk, 'fbx', nm + '.fbx')))
REGION_CLEAR = not PROT[REGION[0] - 8:REGION[2] + 9, REGION[1] - 8:REGION[3] + 9].any(); assert REGION_CLEAR, 'REGION overlaps an installed UV box'
chg = (BC != BC8).any(2) | (ORM != ORM8).any(2) | (NM != N8).any(2)
CHK = {'fbxOnlyUVMapArraysChanged': True, 'uv1Unchanged': True, 'unmovedCornerUVsIdentical': True, 'movedFaces': len(ISL), 'keptSwatchFacesInSixPieces': len(PIECE) - len(ISL),
       'islandsDisjoint': True, 'changedTexels': int(chg.sum()), 'changedOutsideIslands': int((chg & (OWN < 0)).sum()), 'islandTexels': int((OWN >= 0).sum()),
       'islandsTouchingProtectedUVBoxes': int(((OWN >= 0) & PROT).sum()), 'protectedTexelsChanged': int((chg & PROT).sum()), 'regionPx': REGION, 'texelPerCm': D, 'maxFaceNonPlanarityCm': round(max(s['planarCm'] for s in ISL), 4),
       'normalInIslands': FLAT, 'mapSizes': [list(BC.shape), list(ORM.shape), list(NM.shape)]}
if ((OWN >= 0) & PROT).any(): cy, cx = np.nonzero((OWN >= 0) & PROT); print('CONFLICT box rows', cy.min(), cy.max(), 'cols', cx.min(), cx.max(), 'faces', sorted(set(OWN[cy, cx].tolist()))[:10])
assert CHK['changedOutsideIslands'] == 0 and CHK['islandsTouchingProtectedUVBoxes'] == 0 and CHK['protectedTexelsChanged'] == 0, CHK
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
for fn, a in (('T_C03_Interior_BC.png', BC), ('T_C03_Interior_ORM.png', ORM), ('T_C03_Interior_N.png', NM)): Image.fromarray(a, 'RGB').save(os.path.join(WORK, 'textures', fn), optimize=True)
Image.fromarray((chg * 255).astype(np.uint8), 'L').save(os.path.join(WORK, 'data', 'changed-texels.png'), optimize=True)
roles = {}
for r in FACEREP: roles.setdefault(r['piece'], {}).setdefault(r['role'], 0); roles[r['piece']][r['role']] += 1
json.dump({'attempt': ATTEMPT, 'contract': CON_SHA, 'look': {k: {'srgb': v[0], 'roughness': v[1], 'metallic': v[2]} for k, v in LOOK.items()}, 'upholsteryEdgeAO': {'falloffCm': UPH_AO_CM, 'min': UPH_AO_MIN},
           'unchangedLook': 'pad (toe space, anchor pockets) and deck (pedestal) faces keep their P8 swatch UV0', 'checks': CHK, 'movedFacesByPiece': roles, 'faces': FACEREP,
           'fbx': {'sha256': hashlib.sha256(fbx).hexdigest(), 'source': B['mesh']['sha256'], 'uvEntries': [int(len(UV)), int(len(UVn))]}}, open(os.path.join(WORK, 'data', 'p22-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P22_BUILD', ATTEMPT, json.dumps({'checks': CHK, 'byPiece': roles}))
