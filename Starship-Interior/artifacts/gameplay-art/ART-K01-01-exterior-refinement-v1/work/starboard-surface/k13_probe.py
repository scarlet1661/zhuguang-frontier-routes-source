# scratch probe (MAIN423): letters of normal-sources.json, tangent layers of the installed FBX, the faces behind the stepped patch and the source smooth surface they lie on
import sys, os, json, math, collections
import numpy as np
G = r"C:\Users\A\Documents\ChatGPT\游戏"; A = G + r"\Starship-Interior\artifacts\gameplay-art\ART-K01-01-exterior-refinement-v1"; W = A + r"\work\starboard-surface"; sys.path.insert(0, W); sys.path.insert(0, A + r"\source-shading-repair"); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
PID = 'part_02488'; MAN = {p['id']: p for p in json.load(open(G + r"\Starship-Unreal-Lab\SourceData\import-manifest.json", encoding='utf-8'))['parts']}
NS = json.load(open(A + r"\candidate-starboard-section-p0\data\normal-sources.json", encoding='utf-8')); print('rule:', NS['rule']); L = NS['parts'][PID]; print('letters', len(L), collections.Counter(L))
RO = json.load(open(A + r"\candidate-starboard-section-p0\data\roles.json", encoding='utf-8')); print('roles', {k: collections.Counter(v) for k, v in RO.items()})
bp = A + r"\candidate-starboard-section-p0\fbx\part_02488.fbx"; doc = fx.read(bp); geo = next(n for n in doc['top'] if n.name == 'Objects').one('Geometry')
for n in geo.kids:
    if n.name.startswith('LayerElement'): print(n.name, [(k.name, (lambda x: x if not hasattr(x, '__len__') or isinstance(x, bytes) else len(x))(fx.value(k.props[0])) if k.props else None) for k in n.kids])
def geom(mm):
    CI = mm['starts'][:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; return P, mm['N'].astype(np.float64)[CI], AR, cr / np.maximum(2 * AR, 1e-30)[:, None]
I = k1_fbx.batch_models(bp, wanted={PID})[PID]; S = k1_fbx.batch_models(G + r"\Starship-Unreal-Lab\SourceData\FBX" + "\\" + MAN[PID]['fbx'], wanted={PID})[PID]; P, CN, AR, FN = geom(I); sP, sCN, sAR, sFN = geom(S); print('installed tris', len(P), 'source tris', len(sP), 'letters per corner ok', len(L) == len(P) * 3)
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
# installed face -> source face (same plane, centroid inside)
cen = P.mean(1); MAP = np.full(len(P), -1)
for s in range(len(sP)):
    if sAR[s] < 1e-12: continue
    cand = np.nonzero(((FN @ sFN[s]) > math.cos(math.radians(1.0))) & (np.abs((cen - sP[s, 0]) @ sFN[s]) < 5e-4) & (MAP < 0))[0]
    if not len(cand): continue
    v0, v1, v2 = sP[s, 1] - sP[s, 0], sP[s, 2] - sP[s, 0], cen[cand] - sP[s, 0]; d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1; d20, d21 = v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    ins = (v >= -1e-4) & (w >= -1e-4) & (v + w <= 1 + 1e-4); MAP[cand[ins]] = s
print('installed faces mapped to a source face:', int((MAP >= 0).sum()), 'unmapped:', int((MAP < 0).sum()), 'unmapped area m2 %.4f of %.3f' % (AR[MAP < 0].sum(), AR.sum()))
# source smooth surfaces
key = lambda v: tuple(np.round(v / 1e-5).astype(np.int64)); E = {}
for f in range(len(sP)):
    if sAR[f] < 1e-12: continue
    for c in range(3): a, b = key(sP[f, c]), key(sP[f, (c + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append((f, c))
par = list(range(len(sP)))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for k, fs in E.items():
    if len(fs) != 2: continue
    (f1, c1), (f2, c2) = fs; same = key(sP[f1, c1]) == key(sP[f2, (c2 + 1) % 3]); n2a, n2b = (sCN[f2, (c2 + 1) % 3], sCN[f2, c2]) if same else (sCN[f2, c2], sCN[f2, (c2 + 1) % 3])
    if max(float(angd(sCN[f1, c1], n2a)), float(angd(sCN[f1, (c1 + 1) % 3], n2b))) <= 2.0: par[find(f1)] = find(f2)
SURF = np.array([find(i) for i in range(len(sP))]); sizes = collections.Counter(SURF.tolist()); print('source smooth surfaces:', len(sizes), 'largest (faces):', sizes.most_common(8))
# faces behind the stepped patch (engineering rear camera, full-frame box)
EYE, TGT, FOVH, Wd, Hd = np.array([-3000.0, 2100.0, 1000.0]), np.array([-87.6000028336739, 42.01416347560257, 123.39310599491]), 64.0, 1920, 1080
def Bf(ue): ue = np.asarray(ue, dtype=np.float64); return np.stack([ue[..., 0], -ue[..., 1], ue[..., 2]], -1) / 100.0
eye = Bf(EYE); f = Bf(TGT) - eye; f /= np.linalg.norm(f); right = np.cross(f, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, f); fpx = (Wd / 2) / math.tan(math.radians(FOVH / 2)); o = np.array(MAN[PID]['origin']); PB = P + np.array([o[0], -o[1], o[2]]) / 100.0
b = [int(x) for x in sys.argv[1].split(',')]; xs = np.arange(b[0], b[2]) + 0.5; ys = np.arange(b[1], b[3]) + 0.5; X, Y = np.meshgrid(xs, ys); D = unit(f[None, None, :] + ((X - Wd / 2) / fpx)[..., None] * right + (-(Y - Hd / 2) / fpx)[..., None] * up).reshape(-1, 3)
T0, E1, E2 = PB[:, 0], PB[:, 1] - PB[:, 0], PB[:, 2] - PB[:, 0]; hit = np.full(len(D), -1)
for s in range(0, len(D), 1200):
    d = D[s:s + 1200]; pv = np.cross(d[:, None, :], E2[None]); det = (pv * E1[None]).sum(-1); inv = 1.0 / np.where(np.abs(det) < 1e-12, np.nan, det); tv = eye[None, None, :] - T0[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, E1[None]); v = (d[:, None, :] * qv).sum(-1) * inv; t = (E2[None] * qv).sum(-1) * inv
    t = np.where((u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > 1e-4), t, np.inf); j = t.argmin(1); hit[s:s + 1200] = np.where(np.isfinite(t[np.arange(len(d)), j]), j, -1)
hf = collections.Counter(hit[hit >= 0].tolist()); bys = collections.Counter(); LET = np.array(list(L)).reshape(-1, 3)
for fi, n in hf.items(): bys[int(SURF[MAP[fi]]) if MAP[fi] >= 0 else -1] += n
print('pixels in box on the part:', int((hit >= 0).sum()), 'faces hit:', len(hf), 'pixels by source smooth surface:', bys.most_common(6))
for sid, n in bys.most_common(3):
    if sid < 0: continue
    sf = np.nonzero(SURF == sid)[0]; inf = np.nonzero(np.isin(MAP, sf))[0]; lc = collections.Counter(LET[inf].ravel().tolist()); folds = [float(angd(sFN[fs[0][0]], sFN[fs[1][0]])) for fs in E.values() if len(fs) == 2 and SURF[fs[0][0]] == sid and SURF[fs[1][0]] == sid]
    ue = (sP[sf].reshape(-1, 3) * np.array([100, -100, 100]) + o)
    print(' surface', sid, ': source faces', len(sf), 'area m2 %.2f' % sAR[sf].sum(), '| installed faces on it', len(inf), 'letters', dict(lc), '| inner source folds: n %d median %.1f max %.1f over8 %d' % (len(folds), np.median(folds), max(folds), sum(x >= 8 for x in folds)), '| UE cm box', ue.min(0).round().tolist(), ue.max(0).round().tolist(), '| roles', dict(collections.Counter(np.array(RO[PID])[inf].tolist())))
