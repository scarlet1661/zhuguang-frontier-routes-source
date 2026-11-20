# ART-WORLD-13 reshape-c00-cluster-p1 (Claude): protection checks and native-size read numbers for the reshaped displays.
#  sweeps: the MAIN713 ship box (half 11.554 x 6.420 x 2.874 m, x along motion, roll 0 with site up) swept along the four verified lines
#   (contact-constraints.json). throughSky: whole line must stay free of every rock display; leftWall / rightWall / backWall: the travel
#   before the published first contact (minus 5 cm) must stay free of any changed display. Exact triangle / box separating-axis test.
#  notch: C00's 82 MAIN669 break triangles and the three first-contact triangles kept vertex for vertex; surface around the deepest point.
#  added material: block-face samples outside the installed display volume; their nearest approach to the notch's deepest point, to each swept
#   box, to D10 and to the approach route, with site position and 720p pixel.
#  frame: per-instance pixels, the two gaps in columns 290-315 of the selected layout, rock-mask IoU with the selected layout.
# Usage: python k9_check.py <survey.json> <build dir> <before buf> <after buf> <placement png> <contact-constraints.json> <out json>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from collections import Counter
SVJ, BLD, BB, BA, PLC, CCJ, OUTJ = sys.argv[1:8]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
S = json.load(open(SVJ, encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100; FW, RT, UP = [np.array(v) for v in cam['basis']]; FOC = 640 / np.tan(np.radians(cam['fov'] / 2))
CC = json.load(open(CCJ, encoding='utf-8-sig')); HALF = np.array(CC['hullHalfCm']) / 100
LAB = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'; GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-13-belt-mine-rocks-v1'
layout = json.load(open(LAB + r'\Content\World428\Data\environment571.json', encoding='utf-8-sig'))['instances']
def disp_path(r): return GA + (r'\candidate-c00-rim-notch-p0\fbx\SM_W04_Mine_RockMain_C00Notch.fbx' if r.get('visualAsset', '').endswith('C00Notch') else r'\candidate-rocks-p0\fbx\SM_W04_Mine_%s.fbx' % r['asset'].split('_')[-1])
def site_tris(r):
    m = KA.unpack(disp_path(r)); AX = np.array([r[k + 'AxisUe'] for k in 'xyz']); return ((np.array(r['locationUeCm']) + m['vertices'][:, [1, 0, 2]] * r['scale'] @ AX) / 100)[m['indices']]
changed = sorted(f[:-4] for f in os.listdir(BLD) if f.endswith('.npz'))
NEW = {i: (lambda z: z['V'][z['F']])(np.load(os.path.join(BLD, i + '.npz'))) for i in changed}
LABS = {i: np.load(os.path.join(BLD, i + '.npz'))['LAB'] for i in changed}
OLD = {r['id']: site_tris(r) for r in layout}
def box_frame(a, b):
    X = (b - a) / np.linalg.norm(b - a); Y = np.cross([0, 0, 1.0], X); Y /= np.linalg.norm(Y); Z = np.cross(X, Y); return np.stack([X, Y, Z])
def tri_box(T, c, R, h):
    """triangles T (n,3,3) vs oriented box (centre c, rows R = axes, half h): boolean per triangle (separating axis theorem)"""
    P = (T - c) @ R.T; e = [P[:, 1] - P[:, 0], P[:, 2] - P[:, 1], P[:, 0] - P[:, 2]]; sep = np.zeros(len(T), bool)
    for k in range(3): sep |= (P[:, :, k].min(1) > h[k]) | (P[:, :, k].max(1) < -h[k])
    n = np.cross(e[0], e[1]); d = (n * P[:, 0]).sum(1); r = (np.abs(n) * h).sum(1); sep |= np.abs(d) > r
    for ed in e:
        for k in range(3):
            ax = np.cross(np.eye(3)[k], ed); p = (P * ax[:, None, :]).sum(2); r = (np.abs(ax) * h).sum(1); sep |= (p.min(1) > r) | (p.max(1) < -r)
    return ~sep
def sweep_hits(T, a, b, s0, s1):
    R = box_frame(a, b); X = R[0]; c = a + X * (s0 + s1) / 2; h = HALF + np.array([(s1 - s0) / 2, 0, 0]); return tri_box(T, c, R, h)
def first_contact(T, a, b, smax):
    if not sweep_hits(T, a, b, 0, smax).any(): return None
    lo, hi = 0.0, smax
    for _ in range(40):
        mid = (lo + hi) / 2
        if sweep_hits(T, a, b, 0, mid).any(): hi = mid
        else: lo = mid
    return round(hi, 3)
res = {'sweeps': {}, 'notch': {}, 'added': {}, 'route': {}, 'frame': {}, 'instances': {}}
for case, v in CC['cases'].items():
    a, b = np.array(v['startSiteCm']) / 100, np.array(v['endSiteCm']) / 100; L = float(np.linalg.norm(b - a)); pub = v['firstContactM']
    if pub is None:
        allnew = {r['id']: (NEW.get(r['id'], OLD[r['id']])) for r in layout}
        hits = {i: first_contact(T, a, b, L) for i, T in allnew.items()}; hits = {i: d for i, d in hits.items() if d is not None}
        res['sweeps'][case] = dict(lengthM=round(L, 2), expected='clear', hitsWithReshapedDisplays=hits, passed=not hits)
    else:
        newc = {i: first_contact(T, a, b, L) for i, T in NEW.items()}; before = {i: (sweep_hits(T, a, b, 0, pub - 0.05).any()) for i, T in NEW.items()}
        oldc = first_contact(OLD['C00'], a, b, L)
        res['sweeps'][case] = dict(publishedFirstContactM=pub, installedC00DisplayContactM=oldc, reshapedFirstContactM={i: d for i, d in newc.items() if d is not None},
                                   anyChangedDisplayBeforePublishedContact=[i for i, x in before.items() if x], passed=not any(before.values()))
# notch
key = lambda P: tuple(np.round(P, 4).ravel())
def keys(T):
    out = set()
    for P in T:
        for Q in (P, P[[0, 2, 1]]): out.update({key(Q), key(Q[[1, 2, 0]]), key(Q[[2, 0, 1]])})
    return out
srcRM = site_tris(dict(next(r for r in layout if r['id'] == 'C00'), visualAsset=''))
srcset, have = keys(srcRM), keys(NEW['C00'])
brk = [t for t in OLD['C00'] if key(t) not in srcset]
fc = {c: all(key(np.array(t) / 100) in have for t in v['triangleVerticesSiteCm']) for c, v in CC['cases'].items() if v['triangleVerticesSiteCm']}
deep = np.array([-1186.05, 691.13, 435.11])
res['notch'] = dict(breakTriangles=len(brk), breakTrianglesKeptVerbatim=sum(1 for t in brk if key(t) in have), firstContactTrianglesKeptVerbatim=fc)
# added material (outside the installed display volume) and nearest approach to the protected zones
G = np.array([(i / 6, j / 6) for i in range(7) for j in range(7 - i)])
def inside(P, T):
    d = np.array([1.0, 0.31, 0.17]); d /= np.linalg.norm(d); A_, B_, C_ = T[:, 0], T[:, 1], T[:, 2]; e1, e2 = B_ - A_, C_ - A_; hh = np.cross(d, e2); a = (e1 * hh).sum(1); ok = np.abs(a) > 1e-12; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    out = []
    for p in P:
        s = p - A_; u = f * (s * hh).sum(1); q = np.cross(s, e1); v = f * (q @ d); t = f * (e2 * q).sum(1); out.append(int((ok & (u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1) & (t > 1e-6)).sum()) % 2 == 1)
    return np.array(out)
def segd(P, a, b):
    e = b - a; t = np.clip(((P - a) @ e) / (e @ e), 0, 1); return np.linalg.norm(P - (a + t[:, None] * e), axis=1)
def boxd(P, a, b, s1):
    R = box_frame(a, b); c = a + R[0] * s1 / 2; h = HALF + np.array([s1 / 2, 0, 0]); q = (P - c) @ R.T; return np.linalg.norm(np.maximum(np.abs(q) - h, 0), axis=1)
def px(P):
    v = P - E; z = v @ FW; return np.stack([640 + FOC * (v @ RT) / z, 360 - FOC * (v @ UP) / z], 1)
route = [np.array(v) / 100 for k, v in sorted(S['route'].items(), key=lambda kv: -kv[1][0])]
D10 = OLD['D10'].reshape(-1, 3)
BLK = json.load(open(os.path.join(os.path.dirname(BLD), 'blocks3d.json'), encoding='utf-8'))
for i in changed:
    T = NEW[i]; Lb = LABS[i]
    addl = [100 + k for k, b in enumerate(BLK[i]['blocks']) if b.get('mode', 'add') != 'subtract']   # faces of added blocks only
    m_ = np.isin(Lb, addl); sel = T[m_] if m_.any() else np.zeros((0, 3, 3))
    pts = np.concatenate([t[0] + G[:, :1] * (t[1] - t[0]) + G[:, 1:] * (t[2] - t[0]) for t in sel]) if len(sel) else np.zeros((0, 3))
    if len(pts):
        out = pts[~inside(pts, OLD[i])]
    else: out = pts
    vol = lambda TT: float(abs(np.einsum('ij,ij->i', TT[:, 0], np.cross(TT[:, 1], TT[:, 2])).sum() / 6))
    rec = dict(volumeInstalledM3=round(vol(OLD[i])), volumeReshapedM3=round(vol(T)), addedSurfaceSamples=int(len(out)))
    if len(out):
        def near(dist):
            j = int(np.argmin(dist)); return dict(m=round(float(dist[j]), 1), siteM=np.round(out[j], 1).tolist(), px720=np.round(px(out[j:j + 1])[0], 1).tolist())
        rec['nearestToNotchDeepestPoint'] = near(np.linalg.norm(out - deep, axis=1))
        for case, v in CC['cases'].items():
            a, b = np.array(v['startSiteCm']) / 100, np.array(v['endSiteCm']) / 100; s1 = v['firstContactM'] or float(np.linalg.norm(b - a))
            rec['nearestToSweptBox_' + case] = near(boxd(out, a, b, s1))
        dd = np.full(len(out), np.inf)
        for s in range(0, len(D10), 400): dd = np.minimum(dd, np.linalg.norm(out[:, None, :] - D10[None, s:s + 400], axis=2).min(1))
        rec['nearestToD10VerticesM'] = near(dd)
        rec['nearestToRouteM'] = near(np.min([segd(out, a, b) for a, b in zip(route[:-1], route[1:])], axis=0))
    oldr = min(float(segd(OLD[i].reshape(-1, 3), a, b).min()) for a, b in zip(route[:-1], route[1:])); newr = min(float(segd(T.reshape(-1, 3), a, b).min()) for a, b in zip(route[:-1], route[1:]))
    rec['routeMinDistanceM'] = dict(installed=round(oldr, 1), reshaped=round(newr, 1))
    res['added'][i] = rec
# frame
bB, bA = np.load(BB), np.load(BA); names = json.loads(str(bB['names'])); oB, oA = bB['oid'][::2, ::2], bA['oid'][::2, ::2]
pl = (np.asarray(Image.open(PLC).convert('RGB'), float) @ [0.2126, 0.7152, 0.0722]) > 14
win = np.zeros(pl.shape, bool); win[0:200, 240:480] = True
gaps = {'upper': np.zeros(pl.shape, bool), 'lower': np.zeros(pl.shape, bool)}
for x in range(290, 316):
    col = pl[40:170, x]; runs = []; y = 0
    while y < len(col):
        if not col[y]:
            s0 = y
            while y < len(col) and not col[y]: y += 1
            if s0 > 0 and y < len(col): runs.append((s0 + 40, y + 40))
        else: y += 1
    for nm, r in zip(('upper', 'lower'), runs[:2]): gaps[nm][r[0]:r[1], x] = True
own = lambda o, m: dict(Counter(names[i] if i >= 0 else 'sky' for i in o[m]).most_common())
rb, ra = oB >= 0, oA >= 0
res['frame'] = dict(gaps={g: dict(placementPx=int(m.sum()), installed=own(oB, m), reshaped=own(oA, m)) for g, m in gaps.items()},
                    rockIoUWithPlacementInWindow=dict(installed=round(float((rb & pl & win).sum() / ((rb | pl) & win).sum()), 3), reshaped=round(float((ra & pl & win).sum() / ((ra | pl) & win).sum()), 3)),
                    changedPxOutsideWindow=int(((oB != oA) & ~win).sum()),
                    visiblePx={i: dict(installed=int((oB == names.index(i)).sum()), reshaped=int((oA == names.index(i)).sum())) for i in changed + ['D10']})
json.dump(res, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(res['sweeps'], ensure_ascii=False)); print(json.dumps(res['notch'])); print(json.dumps(res['frame'], ensure_ascii=False))
for i, r in res['added'].items(): print(i, {k: (v['m'] if isinstance(v, dict) and 'm' in v else v) for k, v in r.items()})
