# MAIN654 west neighbour hangar: the ONE personnel / cargo opening in the back wall (Claude). Starts from the P0 / P1 parts rebuilt bit-identically by their
# own frozen scripts (layout.json / gallery.json SHA-identical), replaces only P0 'Wall_Back' (wall + light inner panel, now built around a 4 x 4 m clear
# opening at y 63-67 from the deck, with dark frames on both faces flush with the old panel / door-panel planes) and drops P1 'Door_Panel' (the dark 4 x 4 m
# appearance panel that now becomes the opening). Every other part is copied untouched. Same W04 kit, slots, pivot, transform.
# Checks: unchanged parts byte-identical; clear opening prism empty of every triangle (installed station + P0r1 + P1r1); threshold from vertical rays;
# narrowest clear width / height from rays through the passage; same-facing coplanar overlaps of the new part; outside corner + parapet ends (backup).
# Usage: python a2_door.py <scene dir> <P0 rebuilt dir> <P1 rebuilt dir> <out dir>
import sys, os, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; W04S = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'source'); sys.path.insert(0, W04S); import w04_kit as WK
SCN, HG, GL, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); hsh = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]
L0 = json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8')); SLOTS = L0['slots']; ST, DK, PN = SLOTS; PIVOT_M = tuple(L0['pivotSiteM']); cm = lambda v: tuple(float(x) * 100.0 for x in v)
X0, X1, Y0, Y1 = L0['dimensions']['outer']; T = 1.0; DECK = L0['dimensions']['deckTopM']; ROOF0 = L0['dimensions']['roofUndersideM']
DY0, DY1, DH = 63.0, 67.0, 4.0; HEAD = DECK + DH; FW = 0.40; PANEL = 0.05; OUTF = 0.12      # opening, frame width, inner panel proud, outer frame proud
P = np.array([[0.0, 1, 0], [1, 0, 0], [0, 0, 1]])
def load(npz): Z = np.load(npz); return {n: (Z[n + '__V'], Z[n + '__F'], Z[n + '__S']) for n in sorted({k.split('__')[0] for k in Z.files})}
H0, G0 = load(os.path.join(HG, 'parts.npz')), load(os.path.join(GL, 'parts.npz'))
# ---------------------------------------------------------------- the replacement part
p = WK.Piece('Wall_Back', SLOTS, pivot=cm(PIVOT_M), what='back wall facing the station with the 4 x 4 m personnel / cargo opening from the short bridge (MAIN654)')
S_ = lambda lo, hi, s: p.span(cm(lo), cm(hi), s)
WX0, WX1 = X1 - T, X1                                                                   # wall x -112 .. -111
S_((WX0, Y0 + T, DECK), (WX1, DY0, ROOF0), ST); S_((WX0, DY1, DECK), (WX1, Y1 - T, ROOF0), ST); S_((WX0, DY0, HEAD), (WX1, DY1, ROOF0), ST)          # wall around the hole
PX = WX0 - PANEL; PZ0, PZ1, PY0, PY1 = DECK + 1.0, DECK + 9.0, Y0 + 2.0, Y1 - 2.0                                                                  # the P0 light inner panel, cut round the frame
S_((PX, PY0, PZ0), (WX0, DY0 - FW, PZ1), PN); S_((PX, DY1 + FW, PZ0), (WX0, PY1, PZ1), PN); S_((PX, DY0 - FW, HEAD + FW), (WX0, DY1 + FW, PZ1), PN)
for fx0, fx1 in ((PX, WX0), (WX1, WX1 + OUTF)):                                          # dark frames: inside flush with the panel plane, outside on the bridge face
    S_((fx0, DY0 - FW, DECK), (fx1, DY0, HEAD + FW), DK); S_((fx0, DY1, DECK), (fx1, DY1 + FW, HEAD + FW), DK); S_((fx0, DY0, HEAD), (fx1, DY1, HEAD + FW), DK)
NEW = p.arrays()
H1 = dict(H0); H1['Wall_Back'] = NEW; G1 = {k: v for k, v in G0.items() if k != 'Door_Panel'}
def save(parts, path): np.savez_compressed(path, **{n + '__' + s: a for n, (V, F, S) in parts.items() for s, a in zip('VFS', (V, F, S))})
os.makedirs(os.path.join(OUT, 'hg'), exist_ok=True); os.makedirs(os.path.join(OUT, 'gl'), exist_ok=True); save(H1, os.path.join(OUT, 'hg', 'parts.npz')); save(G1, os.path.join(OUT, 'gl', 'parts.npz'))
pv = np.array(PIVOT_M)
def tris(parts, skip=()): return np.concatenate([(V[F] @ P.T) / 100.0 + pv for n, (V, F, S) in parts.items() if n not in skip]) if parts else np.zeros((0, 3, 3))
def tagged(parts, tag): out = []; [out.extend([(tag + n, t) for t in (V[F] @ P.T) / 100.0 + pv]) for n, (V, F, S) in parts.items()]; return out
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); BT, BI = Z['b_tris'] / 100.0, Z['b_inst']
ALL = tagged(H1, 'P0r1:') + tagged(G1, 'P1r1:') + [('installed:' + str(i), t) for i, t in zip(BI, BT)]
AT = np.array([t for _, t in ALL]); AN = [n for n, _ in ALL]
np.save(os.path.join(OUT, 'hangar_r1_tris_m.npy'), tris(H1)); np.save(os.path.join(OUT, 'gallery_r1_tris_m.npy'), tris(G1)); np.save(os.path.join(OUT, 'door_tris_m.npy'), tris({'Wall_Back': NEW}))
# ---------------------------------------------------------------- 1. identity of untouched parts
ident = {}
for tag, A, B in (('P0', H0, H1), ('P1', G0, G1)):
    for n in A:
        if n in B and not (tag == 'P0' and n == 'Wall_Back'): ident['%s/%s' % (tag, n)] = all(np.array_equal(x, y) for x, y in zip(A[n], B[n]))
assert all(ident.values()), ident
# ---------------------------------------------------------------- 2. clear opening prism: no triangle may enter it (SAT triangle / AABB)
def tri_box(t, lo, hi, eps=1e-4):
    c = (lo + hi) / 2; h = (hi - lo) / 2 - eps; v = t - c
    if (v.min(0) > h).any() or (v.max(0) < -h).any(): return False
    e = [v[1] - v[0], v[2] - v[1], v[0] - v[2]]; n = np.cross(e[0], e[1])
    if abs(np.dot(n, v[0])) > np.dot(np.abs(n), h): return False
    for ei in e:
        for ax in np.eye(3):
            a = np.cross(ax, ei)
            if np.linalg.norm(a) < 1e-12: continue
            pr = v @ a; r = np.dot(np.abs(a), h)
            if pr.min() > r or pr.max() < -r: return False
    return True
CLR_LO, CLR_HI = np.array([PX - 0.3, DY0, DECK]), np.array([WX1 + OUTF + 0.3, DY1, HEAD])
near = np.where((AT.max(1) >= CLR_LO - 0.01).all(1) & (AT.min(1) <= CLR_HI + 0.01).all(1))[0]
hits = [AN[i] for i in near if tri_box(AT[i], CLR_LO, CLR_HI)]; first_hit = hits[0] if hits else None
# ---------------------------------------------------------------- rays
def ray(o, d, tri=AT, names=AN):
    o, d = np.asarray(o, float), np.asarray(d, float); v0, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    pv_ = np.cross(d, e2); det = np.einsum('ij,ij->i', e1, pv_); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - v0
    u = np.einsum('ij,ij->i', tv, pv_) * inv; q = np.cross(tv, e1); w = (q @ d) * inv; t = np.einsum('ij,ij->i', e2, q) * inv
    m = ok & (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9) & (t > 1e-6)
    if not m.any(): return 1e9, 'open (no surface)'
    k = np.where(m)[0][np.argmin(t[m])]; return float(t[k]), names[k]
# 3. threshold: top of the walking surface just outside / in / just inside the opening
TH = {}
for lab, x in (('bridge deck x -110.5', WX1 + 0.5), ('in the opening x -111.5', (WX0 + WX1) / 2), ('hangar floor x -112.5', WX0 - 0.5)):
    t, n = ray((x, 65.0, DECK + 1.0), (0, 0, -1)); TH[lab] = {'zTopM': round(DECK + 1.0 - t, 4), 'surface': n}
step = round(max(v['zTopM'] for v in TH.values()) - min(v['zTopM'] for v in TH.values()), 4)
# 4. narrowest clear width / height through the passage (x from the outer frame face to the inner frame face)
WID, HGT = [], []
for x in np.linspace(PX - 0.02, WX1 + OUTF + 0.02, 25):
    for z in np.linspace(DECK + 0.05, HEAD - 0.05, 12):
        a, na = ray((x, 65.0, z), (0, 1, 0)); b, nb = ray((x, 65.0, z), (0, -1, 0)); WID.append((a + b, x, z, na, nb))
    for y in np.linspace(DY0 + 0.05, DY1 - 0.05, 9):
        t, n = ray((x, y, DECK + 0.01), (0, 0, 1)); HGT.append((t + 0.01, x, y, n))
wmin, hmin = min(WID), min(HGT)
# 5. same-facing coplanar overlaps of the new part against every hangar / gallery triangle (> 1 mm2 blocks)
def clip(poly, a, b):
    out = []
    for i in range(len(poly)):
        p_, q_ = poly[i], poly[(i + 1) % len(poly)]; side = lambda r: (b[0] - a[0]) * (r[1] - a[1]) - (b[1] - a[1]) * (r[0] - a[0]); sp, sq = side(p_), side(q_)
        if sp >= 0: out.append(p_)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p_ + (q_ - p_) * t)
    return out
def area(poly): return 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
def ccw(t): return t if np.cross(t[1] - t[0], t[2] - t[0]) > 0 else t[::-1]
NT = tris({'Wall_Back': NEW}); OT = np.concatenate([tris(H1, skip=('Wall_Back',)), tris(G1)]); cop = []
def nrm(t): n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); return n / np.linalg.norm(n, axis=1, keepdims=True)
for set_name, other, self_ in (('vs other parts', OT, False), ('within the new part', NT, True)):
    nn, no = nrm(NT), nrm(other)
    for i, t in enumerate(NT):
        ax = int(np.abs(nn[i]).argmax()); d = t[0, ax]
        js = np.where((no @ nn[i] > 0.999999) & (np.abs(other[:, 0, ax] - d) < 1e-4))[0]
        for j in js:
            if self_ and j <= i: continue
            k = [c for c in range(3) if c != ax]; a2 = ccw(t[:, k]); b2 = ccw(other[j][:, k]); poly = [r for r in a2]
            for e in range(3):
                poly = clip(poly, b2[e], b2[(e + 1) % 3])
                if not poly: break
            ar = area(poly) * 1e6
            if ar > 1.0: cop.append({'set': set_name, 'mm2': round(ar, 2)})
# 6. backup: outside corner + parapet ends - horizontal clear width across the bridge just outside the door and along it
OUTW = []
for x in (WX1 + OUTF + 0.02, WX1 + 0.3, WX1 + 0.6, -110.0, -108.0, -106.0, -104.5):
    for z in (DECK + 0.1, DECK + 0.6, DECK + 1.0):
        a, na = ray((x, 65.0, z), (0, 1, 0)); b, nb = ray((x, 65.0, z), (0, -1, 0)); OUTW.append({'xM': round(x, 2), 'zM': round(z, 2), 'widthM': round(a + b, 3), 'north': na, 'south': nb})
tw = [t for n, t in ALL if n == 'P1r1:Tower']; tower_box = np.array(tw).reshape(-1, 3); tower_y0 = float(tower_box[:, 1].min()); tower_x = [float(tower_box[:, 0].min()), float(tower_box[:, 0].max())]
R = {'what': 'MAIN654 back-wall opening of the 北辰 west neighbour hangar (appearance greybox candidate, no collision, operations closed)',
     'replace': {'SM_W10_NeighbourHangar_Grey': {'from': 'candidate-neighbour-hangar-p0 (6dfaa5f6)', 'replacedParts': ['Wall_Back'], 'unchangedParts': sorted(n for n in H0 if n != 'Wall_Back'), 'trianglesBefore': int(sum(len(F) for V, F, S in H0.values())), 'trianglesAfter': int(sum(len(F) for V, F, S in H1.values())),
                             'wallBackTriangles': [int(len(H0['Wall_Back'][1])), int(len(NEW[1]))]},
                 'SM_W10_NeighbourHangar_Gallery_Grey': {'from': 'candidate-neighbour-hangar-berthside-p1 (00566c00)', 'removedParts': ['Door_Panel'], 'unchangedParts': sorted(G1), 'trianglesBefore': int(sum(len(F) for V, F, S in G0.values())), 'trianglesAfter': int(sum(len(F) for V, F, S in G1.values()))}},
     'identityOfUnchangedParts': ident, 'partArrayHashes': {('P0r1/' + n): hsh(np.concatenate([a.ravel().astype(float) for a in v])) for n, v in H1.items()},
     'opening': {'yM': [DY0, DY1], 'zM': [DECK, HEAD], 'wallXM': [WX0, WX1], 'revealDepthM': round(WX1 + OUTF - PX, 3), 'frameWidthM': FW, 'innerFrameFaceX': PX, 'outerFrameFaceX': WX1 + OUTF},
     'clearPrismHits': len(hits), 'firstCollision': first_hit, 'threshold': TH, 'thresholdStepM': step,
     'narrowestClearWidthM': {'value': round(wmin[0], 3), 'atXZ': [round(wmin[1], 2), round(wmin[2], 2)], 'limitedBy': [wmin[3], wmin[4]]},
     'narrowestClearHeightM': {'value': round(hmin[0], 3), 'atXY': [round(hmin[1], 2), round(hmin[2], 2)], 'limitedBy': hmin[3]},
     'coplanarSameFacingOver1mm2': cop,
     'backupOutside': {'samples': OUTW, 'minWidthM': min(o['widthM'] for o in OUTW), 'parapetInnerFacesY': [62.3, 67.7], 'parapetEndsX': -111.0, 'openingEdgesY': [DY0, DY1],
                       'parapetEndSetBackFromOpeningM': [round(DY0 - 62.3, 2), round(67.7 - DY1, 2)], 'outerFrameToParapetGapM': [round(DY0 - FW - 62.3, 2), round(67.7 - (DY1 + FW), 2)],
                       'towerSouthFaceY': round(tower_y0, 2), 'towerX': [round(v, 2) for v in tower_x], 'towerBeyondParapetM': round(tower_y0 - 68.0, 2)},
     'hangarClearDepthM': {'P0': round(-112.05 - X0, 2), 'r1': round(PX - X0, 2), 'note': 'inner frame flush with the existing 5 cm panel plane: clear depth unchanged'},
     'protected': {'westShipDoor': 'Portal / Wall_South / Wall_North / Roof / Floor_Apron untouched (identity)', 'bridgeDeck': 'Bridge part untouched', 'stairTower': 'Tower untouched', 'S0 / east dock head': 'not in this candidate'}}
json.dump(R, open(os.path.join(OUT, 'door-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({k: R[k] for k in ('clearPrismHits', 'firstCollision', 'threshold', 'thresholdStepM', 'narrowestClearWidthM', 'narrowestClearHeightM', 'coplanarSameFacingOver1mm2', 'hangarClearDepthM')}, ensure_ascii=False, indent=0))
print(json.dumps({k: v for k, v in R['backupOutside'].items() if k != 'samples'}, ensure_ascii=False), R['replace']['SM_W10_NeighbourHangar_Grey']['trianglesAfter'], R['replace']['SM_W10_NeighbourHangar_Gallery_Grey']['trianglesAfter'])
print([(o['xM'], o['zM'], o['widthM'], o['north'], o['south']) for o in OUTW])
