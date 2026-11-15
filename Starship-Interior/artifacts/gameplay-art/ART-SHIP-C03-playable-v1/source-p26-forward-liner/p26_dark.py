# ART-SHIP-C03 candidate-p26-forward-liner, backup (Claude, MAIN526): read-only table of the surfaces that stay dark in the Cabin525 ordinary
# approach / stairs photos - pilot seat back sides, the three instrument supports, the console underside / toe kick. No asset edit, no render.
# Per visible face group (piece, slot, winding normal, height band): installed P22 SM_C03_Interior face ids, slot, the UV0 texels INSIDE the faces
# (barycentric samples, not a box) and their mean base colour / AO / roughness / metallic (P22 private BC + ORM for mat_0028, P8 for the others), the
# stored normal against the winding normal (an inverted stored normal would shade dark), and for the three P25 / Cabin525 cockpit lights: facing
# (cos), inside the spot cone, and an exact shadow ray (Moller-Trumbore against the installed Interior, P24 closure, hull, deck; glass passes).
# Real photo brightness = median luma of the Cabin525 1080 photos at the same rays (640 x 360 grid -> pixel x3 + 1). Geometry and material facts
# only; how bright a lit face ends up (GI, exposure, reflections) is not decided here and stays with engineering.
# Usage: python p26_dark.py <rays json (no liner)> <Cabin525 1080 dir> <out json>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
RAYS, PH, OUT = sys.argv[1:4]; SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FBX = os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx')
FR = json.load(open(os.path.join(SHIP, 'candidate-p17-cockpit-detail', 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
def geo(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s = np.r_[0, e[:-1] + 1]
    return g, V, c, s, e
def tris(path):
    _, V, c, s, e = geo(path); return np.array([V[[c[a], c[a + k], c[a + k + 1]]] for a, b in zip(s, e) for k in range(1, b - a)])
g, V, corner, starts, ends = geo(FBX)
ln = g.one('LayerElementNormal'); NR = K.value(ln.one('Normals').props[0]).reshape(-1, 3) * [1, -1, 1]; assert K.value(ln.one('MappingInformationType').props[0]) == b'ByPolygonVertex'
NI = K.value(ln.one('NormalsIndex').props[0]) if K.value(ln.one('ReferenceInformationType').props[0]) == b'IndexToDirect' else np.arange(len(NR))
UVL = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; UV = K.value(UVL.one('UV').props[0]).reshape(-1, 2); UI = K.value(UVL.one('UVIndex').props[0])
OCC = np.concatenate([tris(FBX), tris(os.path.join(SHIP, 'candidate-p24-cockpit-joints', 'fbx', 'SM_C03_CockpitClosure.fbx')), tris(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx')), tris(os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'))])
O0, OE1, OE2 = OCC[:, 0], OCC[:, 1] - OCC[:, 0], OCC[:, 2] - OCC[:, 0]
def blocked(o, t):
    d = t - o; L = np.linalg.norm(d); d = d / L; p = np.cross(d, OE2); det = (OE1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - O0; u = (s * p).sum(1) * inv; q = np.cross(s, OE1); v = (q @ d) * inv; tt = (OE2 * q).sum(1) * inv
    return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.05) & (tt < L - 0.5)).any())
R = json.load(open(RAYS, encoding='utf-8'))
TGT = lambda p: p in ('pilot_seat_back', 'pilot_seat_base', 'instrument_console') or p.endswith('_support')
P8T = os.path.join(SHIP, 'candidate-p8-interior-material', 'textures'); P22T = os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'textures')
IMG = {k: np.asarray(Image.open(os.path.join(d, n)).convert('RGB')).astype(float) for k, d, n in (('bc8', P8T, 'T_C03_Interior_BC.png'), ('orm8', P8T, 'T_C03_Interior_ORM.png'), ('bc22', P22T, 'T_C03_Interior_BC.png'), ('orm22', P22T, 'T_C03_Interior_ORM.png'))}
LIGHTS = {'cockpit_ambient': {'pos': [814.254, 1.597, 325.444], 'dir': [-0.17556, -0.0948, -0.97989], 'outer': 88.0}, 'cockpit_task': {'pos': [729.391, -241.54, 273.358], 'dir': [0.10478, 0.96378, 0.24525], 'outer': 38.0},
          'helm_stair': {'pos': [600.0, 0.0, 348.64], 'dir': [0.0, 0.0, -1.0], 'outer': 78.0}}
PHOTOS = {v: {s: np.asarray(Image.open(os.path.join(PH, '%s-%s.png' % (v, s))).convert('L')).astype(float) for s in ('baseline', 'calibrated')} for v in ('approach', 'stairs')}
PH6 = sys.argv[4] if len(sys.argv) > 4 else None                                           # optional: Cabin526 installed 28 / 18 / 6 cd (MAIN526 says it may be used)
if PH6:
    for v in ('approach', 'stairs'): PHOTOS[v]['installed526'] = np.asarray(Image.open(os.path.join(PH6, '%s.png' % v)).convert('L')).astype(float)
lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
face_slot, hits = {}, {}
for vn in ('approach', 'stairs'):
    for r in R[vn]['rows']:
        if r[5] != 'Interior' or not TGT(r[7]): continue
        face_slot[r[6]] = r[8]; hits.setdefault(r[6], {}).setdefault(vn, []).append((r[0], r[1]))
BAR = [(a / 8, b / 8) for a in range(1, 7) for b in range(1, 7) if a + b <= 7]               # interior points only: corners / edges can read gutter or neighbour texels
groups = {}
for f in sorted(hits):
    c = corner[starts[f]:ends[f] + 1]; P = V[c]; n_w = -np.cross(P[1] - P[0], P[2] - P[0]); n_w /= np.linalg.norm(n_w)          # mirror: outward = -cross
    n_s = NR[NI[starts[f]:ends[f] + 1]].mean(0); n_s /= np.linalg.norm(n_s); uvf = UV[UI[starts[f]:ends[f] + 1]]; piece = IP[f]; zc = P[:, 2].mean()
    band = ('toe kick / underside, Z < 114' if zc < 114 else 'above Z 114') if piece == 'instrument_console' else ''
    bc_, orm_ = ('bc22', 'orm22') if face_slot[f] == 'mat_0028' else ('bc8', 'orm8'); Hh, Ww = IMG[bc_].shape[:2]; fu = []
    for k in range(1, len(P) - 1):
        for a, b in BAR: fu.append(uvf[0] + a * (uvf[k] - uvf[0]) + b * (uvf[k + 1] - uvf[0]))
    fu = np.array(fu); sw = np.median(IMG[orm_][np.clip(((1 - fu[:, 1]) * Hh).astype(int), 0, Hh - 1), np.clip((fu[:, 0] * Ww).astype(int), 0, Ww - 1)], 0)
    swatch = 'metal %.1f rough %.1f' % (sw[2] / 255, sw[1] / 255)                            # per-face swatch: the console mixes paint (6 faces) and graphite trim (34)
    key = (piece, face_slot[f], tuple(np.round(n_w, 1)), band, swatch)
    gr = groups.setdefault(key, {'faces': [], 'area': 0.0, 'nDot': [], 'pts': [], 'uvs': [], 'hits': {}, 'n': n_w})
    gr['faces'].append(int(f)); gr['nDot'].append(float(n_s @ n_w))
    for k in range(1, len(P) - 1):
        gr['area'] += 0.5 * np.linalg.norm(np.cross(P[k] - P[0], P[k + 1] - P[0]))
        for a, b in BAR: gr['pts'].append(P[0] + a * (P[k] - P[0]) + b * (P[k + 1] - P[0])); gr['uvs'].append(uvf[0] + a * (uvf[k] - uvf[0]) + b * (uvf[k + 1] - uvf[0]))
    for vn, ij in hits[f].items(): gr['hits'].setdefault(vn, []).extend(ij)
rows = []
for (piece, slot, _, band, _sw), gr in groups.items():
    if sum(len(v) for v in gr['hits'].values()) < 20: continue
    bc, orm = ('bc22', 'orm22') if slot == 'mat_0028' else ('bc8', 'orm8'); H, Wd = IMG[bc].shape[:2]; uv = np.array(gr['uvs'])
    px = np.clip((uv[:, 0] * Wd).astype(int), 0, Wd - 1); py = np.clip(((1 - uv[:, 1]) * H).astype(int), 0, H - 1); bcv = np.median(IMG[bc][py, px], 0); ormv = np.median(IMG[orm][py, px], 0)
    pts = np.array(gr['pts']); n = gr['n']; sel = pts[np.linspace(0, len(pts) - 1, min(24, len(pts))).astype(int)]; lights = {}
    for k, L in LIGHTS.items():
        lp = np.array(L['pos']); fac, cone, vis = [], [], []
        for q in sel:
            d = lp - q; dn = d / np.linalg.norm(d); c_ = float(n @ dn); a_ = math.degrees(math.acos(np.clip(-dn @ np.array(L['dir']), -1, 1)))
            fac.append(c_); cone.append(a_ <= L['outer']); vis.append(c_ > 0 and a_ <= L['outer'] and not blocked(q + n * 0.1, lp))
        lights[k] = {'facingCos': round(float(np.mean(fac)), 3), 'insideConeShare': round(float(np.mean(cone)), 2), 'directlyLitShare': round(float(np.mean(vis)), 2)}
    photo = {}
    for vn, ij in gr['hits'].items():
        ij = np.array(ij); photo[vn] = {s: round(float(np.median(im[ij[:, 1] * 3 + 1, ij[:, 0] * 3 + 1])), 1) for s, im in PHOTOS[vn].items()}; photo[vn]['rays'] = int(len(ij))
    bcl = lum(bcv); metal = ormv[2] / 255 > 0.5; lit = max(v['directlyLitShare'] for v in lights.values()); inv = min(gr['nDot']) < 0
    if inv: verdict, cause = 'inverted stored normal', 'asset defect'
    elif bcl < 55 and not metal: verdict, cause = 'base colour itself dark (texture)', 'texture'
    elif metal: verdict, cause = 'full metal (metallic %.2f, roughness %.2f): no diffuse response, its brightness is what it reflects; directly lit share %.2f' % (ormv[2] / 255, ormv[1] / 255, lit), 'material type (accepted P22) + reflections / lighting -> engineering'
    elif lit < 0.2: verdict, cause = 'no cockpit light reaches it directly (faces away, outside the cone or shadowed); only bounce light', 'orientation / occlusion vs the light layout -> lighting, engineering'
    else: verdict, cause = 'base colour normal and directly lit by a cockpit light (share %.2f); final brightness depends on GI / exposure' % lit, 'lighting, not provable on CPU -> engineering'
    rows.append({'piece': piece, 'band': band, 'slot': slot, 'windingNormalUE': np.round(n, 3).tolist(), 'faces': gr['faces'], 'areaCm2': round(gr['area'], 1), 'centroidUE': np.round(pts.mean(0), 1).tolist(),
                 'uv0Texels': {'samples': int(len(uv)), 'pxBox': [int(px.min()), int(py.min()), int(px.max()), int(py.max())]}, 'baseColourSRGB': np.round(bcv, 1).tolist(), 'baseColourLuma': round(bcl, 1),
                 'aoRoughMetal': np.round(ormv / 255, 3).tolist(), 'storedNormalDotWinding': [round(min(gr['nDot']), 3), round(max(gr['nDot']), 3)], 'lights': lights, 'photoMedianLuma': photo, 'verdict': verdict, 'cause': cause})
rows.sort(key=lambda r: (r['piece'], r['band'], r['windingNormalUE']))
doc_ = {'schema': 'c03-main526-dark-surfaces/1', 'task': 'MAIN526 backup: read-only location of the dark seat-back sides, instrument supports and console underside', 'author': 'Claude',
        'sources': {'interiorFbx': {'path': 'candidate-p22-cockpit-surfaces/fbx/SM_C03_Interior.fbx', 'sha256': sha(FBX)}, 'photos': dict({('Cabin525/terminal/shipping/1080/%s-%s.png' % (v, s)): sha(os.path.join(PH, '%s-%s.png' % (v, s))) for v in ('approach', 'stairs') for s in ('baseline', 'calibrated')},
                                **({('Cabin526/terminal/shipping/1080/%s.png' % v): sha(os.path.join(PH6, '%s.png' % v)) for v in ('approach', 'stairs')} if PH6 else {}))},
        'photoColumns': {'baseline': 'Cabin525 before calibration (installed MAIN524 lights)', 'calibrated': 'Cabin525 first calibration 70 / 45 / 6 cd (not installed)', 'installed526': 'Cabin526 installed MAIN526 28 / 18 / 6 cd'},
        'method': 'first-hit rays of the P22 approach and P25 stairs cameras (FOV 76, 640 x 360) give the installed face under each photo pixel (x3 + 1); groups with >= 20 rays. Texels sampled at interior barycentric points of every triangle (median; corners and edges excluded), checked against the P22 README swatch table. Lights: P25 measured positions / axes / outer cones (the Cabin525 calibration kept them); shadow rays exact against Interior + P24 closure + hull + deck.',
        'lights': LIGHTS, 'rows': rows, 'assetDefectsFound': [r['piece'] for r in rows if r['cause'] == 'asset defect'], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(doc_, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for r in rows: print('%-27s %-14s n%-24s bc %5.1f arm %s lit %s photo %s -> %s' % (r['piece'], r['band'][:14], r['windingNormalUE'], r['baseColourLuma'], r['aoRoughMetal'], {k.split('_')[-1]: (v['facingCos'], v['insideConeShare'], v['directlyLitShare']) for k, v in r['lights'].items()}, {k: (v['baseline'], v['calibrated'], v.get('installed526'), v['rays']) for k, v in r['photoMedianLuma'].items()}, r['cause']))
