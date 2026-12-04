# TL26 sample module exterior A (longitudinal carrier), formal (Claude): the chosen study A of preview-sample-exterior rebuilt with the same sizes and surfaces but sampled only
# where the hull bends (the sample hull is planar between its facet edges and dome stations, so samples in between only add triangles):
#   spine    rows at the knee end (x 232), the dome stations (cylinder end x 672, x 706.2, x 736.3, rim) and every 3.5 cm over the 21 cm taper on the bow face (study: every 20 cm on the
#            cylinder and every 3 cm over the dome); height 15 / half width 17 eased to 9 / 14 on the face exactly as the study
#   flange   rows at its ends and the dome stations (study: 9 rows per cylinder stretch, every 3 cm over the dome)
#   knee     rows at phi 111, the facet edges 120 and 135, and 146.5 (study: every 1 deg); height linear in phi as the study
#   frame, bolts   as the study (same calls)
# Zones of the new faces (the study was grey), existing Xiyuan zones that SM_TL26_Hull_Sample already uses: xa_spine / xa_knee / xa_frame -> graphite ("structure, beams,
# struts": the probe mount beam's colour), xa_flange -> ring (the satin metal of the end-ring bands: the skin tucks under it like under the bands), xa_bolt -> alloy.
# Proves: the study kept every face of the current scene (candidate-helm-door-b data/pieces.npz) in order; the formal = that scene + one appended block in SM_TL26_Hull_Sample;
# writes the formal-vs-study surface deviation (both directions, exact point-to-triangle) into split.json.
# Writes <work>/data/pieces.npz (+ pieces_now.npz, pieces_A.npz and layout.json for the study rule check sx_check.py), split.json; <work>/sxa_shots.json.
# Usage: python -B sxa_layout.py <preview-sample-exterior dir> <current scene pieces.npz (candidate-helm-door-b)> <work dir>
import sys, os, json, copy, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sx_geo as G
import b2_kit as K
STUDY, SCENE, W = sys.argv[1:4]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew'); HS = 'SM_TL26_Hull_Sample'
def NL(p):
    Z = np.load(p); return {k: (Z[k] if k in Z.files else np.zeros(len(Z['n']), bool)) for k in KEYS}
cnt = lambda arr: {str(p): int(c) for p, c in zip(*np.unique(arr, return_counts=True))}
SA, P = NL(j(STUDY, 'data', 'pieces_A.npz')), NL(SCENE); NK = len(P['n'])
for k in ('n', 'part', 'piece', 'zone', 'isNew'): assert np.array_equal(SA[k][:NK], P[k]), k
assert np.array_equal(SA['pts'][:int(P['n'].sum())], P['pts']), 'kept points differ'
assert SA['isNew'][NK:].all() and (SA['part'][NK:].astype(str) == HS).all()
offP = np.r_[0, np.cumsum(P['n'])]; part0 = P['part'].astype(str); piece0 = P['piece'].astype(str)
SH = np.concatenate([P['pts'][offP[i]:offP[i + 1]] for i in np.flatnonzero((part0 == HS) & (piece0 == 'shell'))])
H = G.Hull(SH); MR = H.m_rim; FACE_X = H.st[-1][0]; PORT = (297.3, 125.0); X0 = H.st[0][0]
smooth = lambda t: 0.0 if t <= 0 else (1.0 if t >= 1 else t * t * (3 - 2 * t))
NEW = []
VA = H.V[:-1]


def facet_n(m, phi):
    """outward normal of the hull facet containing (m, phi) (the cylinder normal is the facet's mid direction; G.N blends into the dome within 10 cm of x 672)"""
    x, R, seg = H.prof(m)
    if seg == 'cyl':
        jj, mid, hh = H.col(phi); return np.array([0.0, math.cos(math.radians(mid)), math.sin(math.radians(mid))])
    return H.N(m, phi)


def offset_dir(m, phi, eps=1e-4):
    """offset direction with unit normal component on every facet meeting at (m, phi): the facet normal, or at a dome station / facet edge the miter of the facets
    there (minimum-norm v with v . n_i = 1), so an offset row on a fold lies on both offset planes"""
    mm = [m]
    for st in H.mk:
        if abs(m - st) < 1e-6: mm = [m - eps, m + eps]
    pp = [phi]
    if m < H.m_rim - 1e-6 and np.min(np.abs((phi - VA + 180.0) % 360.0 - 180.0)) < 1e-6: pp = [phi - eps, phi + eps]
    Ns = []
    for a in mm:
        for b in pp:
            nv = facet_n(a, b)
            if not any(np.allclose(nv, q, atol=1e-9) for q in Ns): Ns.append(nv)
    if len(Ns) == 1: return Ns[0]
    A_ = np.array(Ns); v = np.linalg.lstsq(A_, np.ones(len(Ns)), rcond=None)[0]; return v


def strip_m(cl, halfw, top, base=-0.3, nac=6):
    """G.strip with the offsets along offset_dir (miters on folds); same sampling across, same windings"""
    cl = np.asarray(cl, float); n_ = len(cl)
    halfw = np.broadcast_to(np.asarray(halfw, float), (n_,)); top = np.broadcast_to(np.asarray(top, float), (n_,)); base = np.broadcast_to(np.asarray(base, float), (n_,))
    rh = np.array([H.metric_rho(m, p) for m, p in cl]); T = np.zeros((n_, 2))
    for i in range(n_):
        a, b = max(i - 1, 0), min(i + 1, n_ - 1); dm = cl[b, 0] - cl[a, 0]; dv = rh[i] * math.radians(cl[b, 1] - cl[a, 1]); L = math.hypot(dm, dv); T[i] = (dm / L, dv / L)
    Nrm = np.stack([-T[:, 1], T[:, 0]], 1); acr = np.linspace(-1.0, 1.0, nac + 1)
    Bt = np.zeros((n_, nac + 1, 3)); Tp = np.zeros((n_, nac + 1, 3))
    for i in range(n_):
        for k, s in enumerate(acr):
            a = s * halfw[i]; m = cl[i, 0] + a * Nrm[i, 0]; ph_ = cl[i, 1] + math.degrees(a * Nrm[i, 1] / rh[i])
            Sx = H.S(m, ph_); D = offset_dir(m, ph_); Bt[i, k] = Sx + base[i] * D; Tp[i, k] = Sx + top[i] * D
    tris = []
    def quad(a, b, c, d): tris.append(np.array([a, b, c])); tris.append(np.array([a, c, d]))
    for i in range(n_ - 1):
        for k in range(nac):
            quad(Tp[i, k], Tp[i + 1, k], Tp[i + 1, k + 1], Tp[i, k + 1]); quad(Bt[i, k], Bt[i, k + 1], Bt[i + 1, k + 1], Bt[i + 1, k])
        quad(Bt[i, 0], Bt[i + 1, 0], Tp[i + 1, 0], Tp[i, 0]); quad(Bt[i, nac], Tp[i, nac], Tp[i + 1, nac], Bt[i + 1, nac])
    for k in range(nac):
        quad(Bt[0, k], Tp[0, k], Tp[0, k + 1], Bt[0, k + 1]); quad(Bt[-1, k], Bt[-1, k + 1], Tp[-1, k + 1], Tp[-1, k])
    return G.orient(tris)
def add(piece, tris): NEW.append((piece, tris))
# ------------------------------------------------ A (sizes as sx_layout.build_A)
PHI = 108.0; a_end = MR + 21.0
ms = [232.0 - X0] + list(H.mk) + [MR + 3.5 * k for k in range(1, 7)]
cl = np.array([(m, PHI) for m in ms])
tf = np.clip((cl[:, 0] - MR) / 21.0, 0, 1)
add('xa_spine', strip_m(cl, 17.0 - 3.0 * np.array([smooth(v) for v in tf]), 15.0 - 6.0 * np.array([smooth(v) for v in tf]), base=-0.4, nac=6))
for x0, x1 in ((236.0, 390.0), (410.0, 652.0)):
    add('xa_flange', strip_m(np.array([(x0 - X0, PHI), (x1 - X0, PHI)]), 24.0, 2.4, base=-0.3, nac=6))
add('xa_flange', strip_m(np.array([(2.0, PHI)] + [(m, PHI) for m in H.mk[1:3]] + [(MR - 2.0, PHI)]), 24.0, 2.4, base=-0.3, nac=6))
mk = 250.0 - X0; ph = np.array([PHI + 3.0, 120.0, 135.0, 146.5]); tk = (ph - 115.0) / 31.5
add('xa_knee', strip_m(np.array([(mk, p) for p in ph]), 16.0, 11.6 - 3.6 * tk, base=-0.35, nac=6))
C1, C2 = np.array(PORT), np.array([PORT[0], 160.0])
th_b = np.radians(np.linspace(180, 360, 25)); th_t = np.radians(np.linspace(0, 180, 25))
loop = lambda r: np.concatenate([C1 + r * np.stack([np.cos(th_b), np.sin(th_b)], 1), C2 + r * np.stack([np.cos(th_t), np.sin(th_t)], 1)])
FT = FACE_X + 5.4
add('xa_frame', G.flat_ring(loop(52.0), loop(38.0), FACE_X - 0.3, FT))
bolts = [C1 + 45 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) for a in (205, 300, 335)]
bolts += [C2 + 45 * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) for a in (30, 150)]
bolts += [np.array([PORT[0] - 45, 142.5]), np.array([PORT[0] + 45, 142.5])]
for b in bolts: add('xa_bolt', G.cyl((FT - 0.2, b[0], b[1]), (1, 0, 0), 1.6, 0.0, 1.4, nseg=8))
for a in (138.0, 142.0):
    for dm in (-9.0, 9.0):
        p = H.S(mk + dm, a); nn = H.N(mk + dm, a); hk = 11.6 - 3.6 * (a - 115.0) / 31.5
        add('xa_bolt', G.cyl(p + nn * (hk - 0.2), nn, 1.6, 0.0, 1.4, nseg=8))
ZMAP = {'xa_spine': 'graphite', 'xa_knee': 'graphite', 'xa_frame': 'graphite', 'xa_flange': 'ring', 'xa_bolt': 'alloy'}
ZOLD = set(P['zone'].astype(str)[part0 == HS]); assert set(ZMAP.values()) <= ZOLD
nn_, pts_, pa_, pc_, zn_ = [], [], [], [], []
for pc, tris in NEW:
    for t in tris: nn_.append(3); pts_.append(np.asarray(t, float)); pa_.append(HS); pc_.append(pc); zn_.append(ZMAP[pc])
Fm = {'n': np.r_[P['n'], nn_].astype(P['n'].dtype), 'pts': np.concatenate([P['pts']] + pts_), 'part': np.r_[part0, pa_], 'piece': np.r_[piece0, pc_], 'zone': np.r_[P['zone'].astype(str), zn_],
      'isNew': np.r_[np.zeros(NK, bool), np.ones(len(nn_), bool)]}
os.makedirs(j(W, 'data'), exist_ok=True)
np.savez_compressed(j(W, 'data', 'pieces.npz'), **Fm)
# inputs of the study rule check (sx_check.py <staging-p0> <work> A): now = scene, A = formal; the study layout for its targets
np.savez_compressed(j(W, 'data', 'pieces_now.npz'), **dict(P, isNew=np.zeros(NK, bool))); np.savez_compressed(j(W, 'data', 'pieces_A.npz'), **Fm)
LO = json.load(open(j(STUDY, 'data', 'layout.json'), encoding='utf-8')); json.dump(LO, open(j(W, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ------------------------------------------------ formal vs study surfaces
TF = np.array([t for _, tr in NEW for t in tr]); offS = np.r_[0, np.cumsum(SA['n'])]
TS = np.array([SA['pts'][offS[f]:offS[f + 1]] for f in range(NK, len(SA['n']))]); pcS = SA['piece'].astype(str)[NK:]; pcF = np.array(pc_)
dev = {}
for pc in ZMAP:
    a, b = TF[pcF == pc], TS[pcS == pc]
    va, vb = np.unique(a.reshape(-1, 3), axis=0), np.unique(b.reshape(-1, 3), axis=0)
    dev[pc] = {'formalTriangles': int(len(a)), 'studyTriangles': int(len(b)), 'maxFormalVertexToStudyCm': round(float(K.pt_tri(va, b).min(1).max()), 4), 'maxStudyVertexToFormalCm': round(float(K.pt_tri(vb, a).min(1).max()), 4)}
n = Fm['n']; hs = Fm['part'] == HS; isn = Fm['isNew']
SP = {'study': 'preview-sample-exterior data/pieces_A.npz (chosen A): same sizes and surfaces, re-sampled at the hull bends only; zones of the new faces set per piece', 'zoneMap': ZMAP,
      'sampling': {'spineRowsM': [round(float(m), 3) for m in ms], 'kneeRowsPhi': ph.tolist(), 'flange': 'ends of each stretch + dome stations', 'frameAndBolts': 'same calls as the study'},
      'deviationToStudy': dev, 'scene': 'candidate-helm-door-b data/pieces.npz (current ship; SM_TL26_Hull_Sample as candidate-b2-g3-exterior-works d291e272)', 'droppedPieces': 'none', 'droppedFaces': 0,
      'newFaces': int(isn.sum()), 'newTriangles': int((n[isn] - 2).sum()), 'studyNewTriangles': int(len(TS)), 'newPieces': cnt(Fm['piece'][isn]), 'newZones': cnt(Fm['zone'][isn]),
      'hullSampleFacesBase': int((part0 == HS).sum()), 'hullSampleTrianglesBase': int((P['n'][part0 == HS] - 2).sum()), 'hullSampleFaces': int(hs.sum()), 'hullSampleTriangles': int((n[hs] - 2).sum()), 'formalFaces': int(len(n)),
      'layoutA': {'phi': PHI, 'spineEndM': a_end, 'frame': {'centres': [C1.tolist(), C2.tolist()], 'rOuter': 52.0, 'rInner': 38.0, 'xTop': FT}, 'bolts': len(bolts) + 4}}
json.dump(SP, open(j(W, 'data', 'split.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SHT = []
SS = json.load(open(j(STUDY, 'data', 'sx_shots.json'), encoding='utf-8'))
for s in SS['shots']:
    s = copy.deepcopy(s); s['kind'] = 'look'; s['tags'] = ['now', 'cand']; s['note'] = s.get('note', '') + ' | formal A, material preview'; SHT.append(s)
for nm in ('eye1_whole', 'eye2_platform'):
    g = copy.deepcopy([s for s in SS['shots'] if s['name'] == nm][0]); g['name'] = nm + 'G'; g['tags'] = ['cand']; g['note'] = 'grey frame of the formal pieces, compared with the study frame M1_%s_grey_A' % nm; SHT.append(g)
json.dump({'placements': {}, 'details': {}, 'follow': SS.get('follow', {}), 'shots': SHT}, open(j(W, 'sxa_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('SXA_LAYOUT', json.dumps({k: v for k, v in SP.items() if k not in ('sampling',)}, ensure_ascii=False))
