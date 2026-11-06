# ART-NEED-06 (Claude, MAIN374 contract): normal-distance recognition study of the EXISTING GP-002 cargo labels. Read-only.
# 1. Verifies every source identity named in ART-NEED-06-cargo-recognition-main374.json plus the GP-002 and proposal SHA256SUMS.
# 2. Viewing conditions = every P2 / P3 label the 10-25 proposal's readability.json found fully in frame and unoccluded at its six cameras
#    (hfov 76 deg = WayfarerCharacter CrewCamera, 1920 x 1080; hold_F12 = Codex's F12 camera; label centres = CargoLabels163 rev 1).
#    The proposal's iconHeight is the projected BOUNDING BOX, which on obliquely seen aisle faces also contains the perspective slant
#    (up to ~1.9x). Here every label quad is rebuilt exactly as the proposal placed it (asserted: bounding heights reproduce
#    readability.json within 0.5 px) and the local screen Jacobian at the label centre (px per cm along the label's right / down axes)
#    is used instead. 720p = x 2/3.
# 3. Each condition: every atlas cell (5 goods + neutral) is mapped onto the screen with that affine footprint, area-sampled in linear
#    light (supersampled to <= 1 source texel, i.e. ideal anisotropic filtering) at 8 sub-pixel phases, then a 0.5 px Gaussian as a
#    stand-in for TAA / display softness. No lighting.
# 4. Shape test on the icon only (colour band painted plate): sep(a, b) = min over phases of RMS(a - b) / larger half-pixel self-jitter.
#    The colour band is reported separately (its width in px; OKLab distances normal / protan / deutan / tritan, and to the crate parts).
# Writes <work>/data/sim.json and <work>/sim/<condition>.png tiles (screen pixels, for the board).
# Usage: python n06_sim.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
GP = os.path.join(GA, 'ART-GP-002-cargo-labels', 'staging'); PROP = os.path.join(GA, 'cargo-label-proposal')
NC = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-NEED-06-cargo-recognition-main374.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def sums(d):
    n = 0
    for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
        if not l.strip(): continue
        h, f = l.split(None, 1); f = f.lstrip('*'); assert sha(os.path.join(d, f)) == h, (d, f); n += 1
    return n
C = json.load(open(NC, encoding='utf-8'))
IDS = []
for s in C['sourceIdentities']:
    assert sha(s['path']) == s['sha256'], s['path']; IDS.append({'path': os.path.relpath(s['path'], ROOT).replace('\\', '/'), 'sha256': s['sha256']})
NGP, NPROP = sums(GP), sums(PROP)
U = json.load(open(os.path.join(GP, 'data', 'uv-table.json'), encoding='utf-8')); ATLP = os.path.join(GP, 'textures', 'T_CargoLabel_Atlas_BC.png')
assert sha(ATLP) == U['atlasSha256']
R = json.load(open(os.path.join(PROP, 'data', 'readability.json'), encoding='utf-8'))
FACES = json.load(open(os.path.join(PROP, 'data', 'crate-faces.json'), encoding='utf-8'))
GOODS = ['water', 'food', 'medicine', 'ore', 'parts', 'neutral']
GEO = {'P2': {'cm': (26.0, 9.0), 'icon': 8.3, 'band': 0.6, 'frac': 8.3 / 9.0}, 'P3': {'cm': (30.0, 20.0), 'icon': 11.0, 'band': 1.0, 'frac': 11.0 / 20.0}}
assert tuple(C['geometry']['P2cm']) == GEO['P2']['cm'] and tuple(C['geometry']['P3cm']) == GEO['P3']['cm']
assert R['iconFraction']['P2'] == round(GEO['P2']['frac'], 2) or abs(R['iconFraction']['P2'] - GEO['P2']['frac']) < 1e-6
# ---- 1. rebuild the proposal's label quads and cameras (Blender frame of the K-01 scene, metres) ----
V3 = lambda *a: np.array(a, np.float64)
LAB = {}
def bay(home_unity, items, upper, tag):
    root = V3(home_unity[0], -home_unity[2], home_unity[1]); J = 0
    for good, units in items:
        large = units == 4; col, level = J % 2, (0 if upper else (J // 2) % 2); row = J // 2 if upper else J // 4
        pos = (0 if large else (col - .5) * .575, .18 + level * .535, -(row - .5) * .525); loc = root + V3(pos[0], pos[2], pos[1])
        f = FACES['faces']['equipment_L4_secured' if large else 'supplies_S1_secured']; c = f['candidates']
        hw, hd = f['bodyMax'][1] / 100, f['bodyMax'][0] / 100; t = '%s_J%d' % (tag, J)
        for s in (1, -1):
            r = c['P2_panel']; LAB['%s_P2_x%+d' % (t, s)] = ('P2', good, loc + V3(s * (hw + .0005), (r['u'][0] + r['u'][1]) / 200, (r['v'][0] + r['v'][1]) / 200), V3(s, 0, 0))
            r = c['P3_end']; LAB['%s_P3_y%+d' % (t, s)] = ('P3', good, loc + V3(0, s * (hd + .0005), (r['v'][0] + r['v'][1]) / 200), V3(0, s, 0))
        J += 4 if large else 1
H = [h_['unity'] for h_ in FACES['layout']['homes']]
bay(H[0], [('food', 1), ('water', 1), ('food', 1), ('water', 1), ('medicine', 1), ('parts', 1), ('medicine', 1), ('parts', 1)], False, 'B0')
bay(H[1], [('parts', 4), ('parts', 4)], False, 'B1'); bay(H[2], [('water', 1), ('food', 1), ('water', 1), ('food', 1)], True, 'B2')
bay(H[3], [('ore', 1)] * 8, False, 'B3'); bay((6.44, -1.635, 0.0), [('ore', 1)] * 8, False, 'LIFT')
E, GZ = .017 + 1.62, -1.655
def cam_dir(pitch, yaw): p, y = math.radians(pitch), math.radians(yaw); return V3(math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))
CAMS = {'hold_near': (V3(-.40, -3.77, E), V3(-1.70, -3.77, .85) - V3(-.40, -3.77, E)), 'hold_F12': (V3(.30, -2.00, 1.66), cam_dir(-2.7261769, -176.0995062)),
        'hold_far': (V3(.10, -2.40, E), V3(-1.70, -5.77, .85) - V3(.10, -2.40, E)),
        'port_near': (V3(8.6, 3.6, GZ + 1.62), V3(6.44, 0, GZ + .6) - V3(8.6, 3.6, GZ + 1.62)),
        'port_far': (V3(12.0, 3.5, GZ + 1.62), V3(6.44, 0, GZ + .6) - V3(12.0, 3.5, GZ + 1.62)),
        'port_lane': (V3(16.0, -1.0, GZ + 1.62), V3(6.44, 0, GZ + .6) - V3(16.0, -1.0, GZ + 1.62))}
FPX = 960 / math.tan(math.radians(38))
def projector(eye, d):
    f = d / np.linalg.norm(d); r = np.cross(f, V3(0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f)
    def P(p):
        v = p - eye; z = v @ f; return V3(960 + (v @ r) / z * FPX, 540 - (v @ u) / z * FPX)
    return P
GEOM = {}
for cam, (eye, d) in CAMS.items():
    assert np.allclose(eye, R['cameras'][cam]['camera']['location'], atol=1e-3), cam
    P = projector(eye, d)
    for r_ in R['cameras'][cam]['labels']:
        if not (r_['visible'] and r_['candidate'] in GEO): continue
        kind, good, c, n = LAB[r_['label']]; assert kind == r_['candidate'] and good == r_['good']
        w, h = GEO[kind]['cm'][0] / 100, GEO[kind]['cm'][1] / 100; up = V3(0, 0, 1); rr = np.cross(-n, up); rr /= np.linalg.norm(rr)
        corners = [c - rr * w / 2 - up * h / 2, c + rr * w / 2 - up * h / 2, c + rr * w / 2 + up * h / 2, c - rr * w / 2 + up * h / 2]
        S = [P(q) for q in corners]; bbh = (max(s_[1] for s_ in S) - min(s_[1] for s_ in S)) * GEO[kind]['frac']
        assert abs(bbh - r_['iconHeight_px1080']) <= .5, (cam, r_['label'], bbh, r_['iconHeight_px1080'])
        dl = .005; Ju = (P(c + rr * dl) - P(c - rr * dl)) / (2 * dl * 100); Jd = (P(c - up * dl) - P(c + up * dl)) / (2 * dl * 100)
        TL = P(c - rr * w / 2 + up * h / 2)
        GEOM[(cam, r_['label'])] = {'Ju': Ju, 'Jd': Jd, 'corners': S, 'TL': TL, 'bboxIconPx': r_['iconHeight_px1080']}
# ---- 2. sampling ----
def lin(a): a = np.asarray(a, np.float64) / 255.0; return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def enc(l): l = np.clip(l, 0, 1); return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055)
ATL = lin(np.asarray(Image.open(ATLP).convert('RGB')))
PLATE = lin(U['colours_sRGB']['plate']); BODY = lin(np.array(FACES['materials']['cmat_0002']['rgb']) * 255)
def cell(kind, good, shape):
    c = U['cells']['%s.%s' % (kind, good)]; x0, y0, x1, y1 = c['rect_px']; a = ATL[y0:y1, x0:x1].copy()
    if shape:
        b = c['zones_px']['colourBand']; a[:, b[0] - x0:b[2] - x0] = PLATE
    return a
SRC = {(k, g, s): cell(k, g, s) for k in GEO for g in GOODS for s in (True, False)}
PXCM = U['pxPerCm']
def sample(src, M, TL, ox, oy, gw, gh):
    """src (h, w, 3) linear at PXCM px/cm; M = [Ju Jd] (screen px per label cm); TL = screen position of the label's top-left in the grid."""
    Mi = np.linalg.inv(M); L = np.abs(Mi * PXCM).sum(0).max(); ss = int(min(16, max(2, math.ceil(L))))
    xs = (np.arange(gw * ss) + .5) / ss - ox; ys = (np.arange(gh * ss) + .5) / ss - oy; X, Yg = np.meshgrid(xs, ys)
    a = Mi[0, 0] * (X - TL[0]) + Mi[0, 1] * (Yg - TL[1]); b = Mi[1, 0] * (X - TL[0]) + Mi[1, 1] * (Yg - TL[1])
    sh, sw = src.shape[:2]; inside = (a >= 0) & (b >= 0) & (a <= sw / PXCM) & (b <= sh / PXCM)
    u = np.clip(a * PXCM - .5, 0, sw - 1); v = np.clip(b * PXCM - .5, 0, sh - 1); u0 = np.floor(u).astype(int); v0 = np.floor(v).astype(int)
    u1 = np.minimum(u0 + 1, sw - 1); v1 = np.minimum(v0 + 1, sh - 1); fu = (u - u0)[..., None]; fv = (v - v0)[..., None]
    s = (src[v0, u0] * (1 - fu) + src[v0, u1] * fu) * (1 - fv) + (src[v1, u0] * (1 - fu) + src[v1, u1] * fu) * fv
    s = np.where(inside[..., None], s, BODY)
    return s.reshape(gh, ss, gw, ss, 3).mean((1, 3))
_K = np.exp(-np.arange(-2, 3) ** 2 / (2 * .5 ** 2)); _K /= _K.sum()                 # 0.5 px Gaussian: stand-in for TAA / display softness
def soft(y):
    h, w = y.shape; p = np.pad(y, 2, mode='edge'); p = sum(_K[i] * p[:, i:i + w] for i in range(5))   # (h + 4, w)
    return sum(_K[i] * p[i:i + h] for i in range(5))                                                  # (h, w)
Y = lambda a: soft(enc(a @ np.array([.2126, .7152, .0722])))
PH = [(0, 0), (.5, .5), (.5, 0), (0, .5), (.25, .25), (.75, .75), (.25, .75), (.75, .25)]
rms = lambda a, b: float(np.sqrt(np.mean((a - b) ** 2)))
def frame(g, f):
    Ju, Jd = g['Ju'] * f, g['Jd'] * f; S = [q * f for q in g['corners']]; mn = np.min(S, 0); mx = np.max(S, 0)
    TL = g['TL'] * f - mn; gw, gh = int(math.ceil(mx[0] - mn[0])) + 2, int(math.ceil(mx[1] - mn[1])) + 2
    return np.stack([Ju, Jd], 1), TL, gw, gh
def condition(kind, g, f):
    M, TL, gw, gh = frame(g, f)
    img = {gd: [Y(sample(SRC[(kind, gd, True)], M, TL, ox, oy, gw, gh)) for ox, oy in PH] for gd in GOODS}
    jit = {gd: rms(img[gd][0], img[gd][1]) for gd in GOODS}; sep = {}
    for i, a in enumerate(GOODS):
        for b in GOODS[i + 1:]:
            d = min(rms(p, q) for p in img[a] for q in img[b]); sep['%s|%s' % (a, b)] = round(d / max(jit[a], jit[b], 1e-4), 2)
    ju, jd = float(np.linalg.norm(M[:, 0])), float(np.linalg.norm(M[:, 1]))
    return {'iconPx': [round(ju * GEO[kind]['icon'], 1), round(jd * GEO[kind]['icon'], 1)], 'bboxIconPx': round(g['bboxIconPx'] * f, 1),
            'pxPerCm': [round(ju, 3), round(jd, 3)], 'bandPx': round(ju * GEO[kind]['band'], 2), 'gridPx': [gw, gh], 'sep': sep}
def tile(kind, good, g, f):
    M, TL, gw, gh = frame(g, f); return enc(sample(SRC[(kind, good, False)], M, TL, 0, 0, gw, gh))
# ---- colour band: OKLab distances (x100), normal and simulated CVD (Machado 2009, severity 1, linear RGB) ----
CVD = {'normal': np.eye(3),
       'protan': np.array([[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]]),
       'deutan': np.array([[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]]),
       'tritan': np.array([[1.255528, -.076749, -.178779], [-.078411, .930809, .147602], [.004733, .691367, .303900]])}
def oklab(l):
    l = np.clip(l, 0, 1); M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
    M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])
    return M2 @ np.cbrt(M1 @ l)
BAND = {g: lin(U['colours_sRGB']['bands'][g]) for g in GOODS}
NEAR = {'plate': PLATE, 'caseBody': BODY, 'amberTag': lin(np.array(FACES['materials']['cmat_0003']['rgb']) * 255),
        'strap': lin(np.array(FACES['materials']['cmat_0004']['rgb']) * 255), 'medicalBody': lin(np.array(FACES['materials']['cmat_0006']['rgb']) * 255)}
band = {}
for k, M in CVD.items():
    lab = {g: oklab(M @ BAND[g]) for g in GOODS}; labn = {n: oklab(M @ v) for n, v in NEAR.items()}
    band[k] = {'pairs': {'%s|%s' % (a, b): round(float(np.linalg.norm(lab[a] - lab[b])) * 100, 1) for i, a in enumerate(GOODS) for b in GOODS[i + 1:]},
               'toCrate': {g: {n: round(float(np.linalg.norm(lab[g] - labn[n])) * 100, 1) for n in NEAR} for g in GOODS}}
# ---- 3. conditions ----
os.makedirs(os.path.join(W, 'data'), exist_ok=True); os.makedirs(os.path.join(W, 'sim'), exist_ok=True)
CONDS = []
for (cam, lab_), g in GEOM.items():
    r_ = next(x for x in R['cameras'][cam]['labels'] if x['label'] == lab_)
    for res, f in (('1080', 1.0), ('720', 720 / 1080)):
        m = condition(r_['candidate'], g, f)
        m.update({'camera': cam, 'label': lab_, 'kind': r_['candidate'], 'res': res, 'distance_m': r_['distance_m'], 'angle_deg': r_['angleToNormal_deg']}); CONDS.append(m)
REP = [('hold_near', 'P2', 'B0_J3_P2_x+1'), ('hold_F12', 'P2', 'B3_J5_P2_x+1'), ('hold_F12', 'P3', 'B3_J1_P3_y+1'), ('port_near', 'P2', 'LIFT_J1_P2_x+1'),
       ('port_far', 'P2', 'LIFT_J5_P2_x+1'), ('port_far', 'P3', 'LIFT_J0_P3_y+1'), ('port_lane', 'P2', 'LIFT_J5_P2_x+1'), ('port_lane', 'P3', 'LIFT_J7_P3_y-1')]
TILES = []
for cam, kind, lab_ in REP:
    g = GEOM[(cam, lab_)]; r_ = next(x for x in R['cameras'][cam]['labels'] if x['label'] == lab_)
    for res, f in (('1080', 1.0), ('720', 720 / 1080)):
        m = next(c for c in CONDS if c['camera'] == cam and c['label'] == lab_ and c['res'] == res); name = '%s-%s-%s' % (cam, kind, res)
        row = np.concatenate([np.pad(tile(kind, gd, g, f), ((0, 0), (0, 1), (0, 0)), mode='edge') for gd in GOODS], 1)
        Image.fromarray((row * 255 + .5).astype(np.uint8)).save(os.path.join(W, 'sim', name + '.png'))
        TILES.append({'name': name, 'camera': cam, 'kind': kind, 'label': lab_, 'res': res, 'distance_m': r_['distance_m'], 'angle_deg': r_['angleToNormal_deg'], **m})
json.dump({'note': 'CPU atlas simulation, not Unreal: local affine footprint from the rebuilt label geometry, area sampling in linear light at 8 sub-pixel '
                   'phases, 0.5 px Gaussian, no lighting. sep = best-aligned RMS difference of two icons (band painted plate) / larger half-pixel self-jitter. '
                   'iconPx = [along label right, along label down] in px; bboxIconPx = the proposal readability value (projected bounding box, includes slant).',
           'sources': {'need06Contract': {'path': os.path.relpath(NC, ROOT).replace('\\', '/'), 'sha256': sha(NC)}, 'identities': IDS,
                       'gp002Sums': {'files': NGP, 'sha256': sha(os.path.join(GP, 'SHA256SUMS.txt'))},
                       'proposalSums': {'files': NPROP, 'sha256': sha(os.path.join(PROP, 'SHA256SUMS.txt'))},
                       'readability': {'path': 'Starship-Interior/artifacts/gameplay-art/cargo-label-proposal/data/readability.json', 'sha256': sha(os.path.join(PROP, 'data', 'readability.json'))},
                       'crateFaces': {'path': 'Starship-Interior/artifacts/gameplay-art/cargo-label-proposal/data/crate-faces.json', 'sha256': sha(os.path.join(PROP, 'data', 'crate-faces.json'))}},
           'camera': {'hfov_deg': 76, 'eye_cm_above_deck': 162, 'source': 'WayfarerCharacter.cpp CrewCamera FieldOfView 76; proposal cameras (hold_F12 = Codex F12 phase 8)'},
           'geometryCheck': 'all %d visible P2/P3 labels rebuilt; bounding heights reproduce readability.json within 0.5 px' % len(GEOM),
           'geometry': GEO, 'phases': PH, 'band': band, 'conditions': CONDS, 'tiles': TILES},
          open(os.path.join(W, 'data', 'sim.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for t in TILES:
    worst = min(t['sep'].items(), key=lambda kv: kv[1])
    print('%-22s icon %5.1f x %5.1f px (bbox %5.1f)  band %4.2f px  worst %s %.2f' % (t['name'], t['iconPx'][0], t['iconPx'][1], t['bboxIconPx'], t['bandPx'], worst[0], worst[1]))
print('N06_SIM labels', len(GEOM), 'conditions', len(CONDS), 'tiles', len(TILES), 'gp002 files', NGP, 'proposal files', NPROP)
