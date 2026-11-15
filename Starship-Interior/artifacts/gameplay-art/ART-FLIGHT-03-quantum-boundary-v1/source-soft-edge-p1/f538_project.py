# ART-FLIGHT-03 candidate-soft-edge-p1 (Claude, MAIN538): CPU projection of the quantum sheath into the MAIN537 ordinary 720p frames
# quantum-exterior / quantum-cockpit (camera X/Y/Z, P/Y, FOV from that run's phase-108 receipt). Per pixel, every sheath layer is accumulated
# (the material is additive and two-sided, so a ray through the shell adds a front and a back layer), with perspective-correct interpolation of
# position, smooth normal, UV and VC.b. Per layer: c = N.V (normal flipped toward the viewer, as UE does for two-sided back faces),
# Fresnel = (1 - c)^2 (FlightVisuals237-materials.py: MaterialExpressionFresnel exponent 2, base reflect 0), a = T_FX_SheathFlow at
# q = frac(UV * (3, 2) + (0, Clock * .35)) (Clock 0 for every variant - the same pattern in old and new).
#   old weight = VC.b * Fresnel                            (Quantum537 Sheath "after" code)
#   new weight = VC.b * Fresnel * smoothstep(0, C1, c)     with c recovered from Fresnel inside the shader: c = 1 - sqrt(saturate(Fresnel))
# Opaque protection: step(9900000, Depth) kills the effect on any pixel with an opaque surface, so a coverage mask of the C-03 meshes (vessel
# root at world (0, 0, 98.5), FLIGHT-03) removes those pixels; glass is not opaque. FX actor at the world origin (MAIN528 fit, -3.7 px).
# Usage: python f538_project.py <out npz dir> <C1 list, comma separated>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; C1S = [float(x) for x in sys.argv[2].split(',')]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
EV = os.path.join(LAB, 'Automation', 'Evidence', 'Quantum537', 'terminal', 'shipping', '720')
RAW = open(os.path.join(EV, 'phase-108.json'), 'rb').read(); REC = json.loads(RAW.decode('utf-16') if RAW[:2] in (b'\xff\xfe', b'\xfe\xff') else RAW.decode('utf-8-sig'))
SAMP = {s['file']: s for s in REC['presentationMetrics']['samples']}
W, H = 1280, 720
def pv(s): return {kv.split('=')[0]: float(kv.split('=')[1]) for kv in s.split()}
def cam(name):
    s = SAMP[name]; c = pv(s['camera']); r = pv(s['rotation']); P, Y = math.radians(r['P']), math.radians(r['Y'])
    eye = np.array([c['X'], c['Y'], c['Z']]); f = np.array([math.cos(P) * math.cos(Y), math.cos(P) * math.sin(Y), math.sin(P)])
    rt = np.array([-math.sin(Y), math.cos(Y), 0.0]); up = np.array([-math.sin(P) * math.cos(Y), -math.sin(P) * math.sin(Y), math.cos(P)])
    return eye, f, rt, up, (W / 2) / math.tan(math.radians(s['fov']) / 2), s
def geom(path, want_attr=False):
    doc = K.read(path); out = []
    for g in [n for n in doc['top'] if n.name == 'Objects'][0].kids:
        if g.name != 'Geometry': continue
        V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s0 = np.r_[0, e[:-1] + 1]
        T = np.array([[s, s + k, s + k + 1] for s, en in zip(s0, e) for k in range(1, en - s)])            # polygon-vertex (corner) indices
        if not want_attr: out.append(V[cor[T]]); continue
        n = [k for k in g.kids if k.name == 'LayerElementNormal'][0]; N = K.value(n.one('Normals').props[0]).reshape(-1, 3) * [1, -1, 1]
        mp = K.value(n.one('MappingInformationType').props[0]); Nc = N[cor] if mp.startswith(b'ByVert') and len(N) == len(V) else N
        u = [k for k in g.kids if k.name == 'LayerElementUV'][0]; UV = K.value(u.one('UV').props[0]).reshape(-1, 2)[K.value(u.one('UVIndex').props[0])]
        c = [k for k in g.kids if k.name == 'LayerElementColor'][0]; C = K.value(c.one('Colors').props[0]).reshape(-1, 4)[K.value(c.one('ColorIndex').props[0])]
        out.append((V[cor], Nc, UV, C[:, 2], T))
    return out
FX = os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1'); SV, SN, SUV, SB, ST = geom(os.path.join(FX, 'fbx', 'SM_FX_QuantumSheath.fbx'), True)[0]
TEX = np.asarray(Image.open(os.path.join(FX, 'textures', 'T_FX_SheathFlow.png')).convert('L'), float) / 255.0
def tex(q):
    q = q - np.floor(q); x = q[..., 0] * TEX.shape[1] - .5; y = q[..., 1] * TEX.shape[0] - .5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    g = lambda yy, xx: TEX[yy % TEX.shape[0], xx % TEX.shape[1]]
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy
C03 = os.path.join(GA, 'ART-SHIP-C03-playable-v1')
OPAQUE = {'exterior': ['candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx', 'candidate-p7-exterior-material/fbx/SM_C03_CargoDoor_Aft.fbx', 'candidate-p7-exterior-material/fbx/SM_C03_CargoDoor_Fore.fbx'],
          'cockpit': ['candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx', 'candidate-p22-cockpit-surfaces/fbx/SM_C03_Interior.fbx', 'candidate-p24-cockpit-joints/fbx/SM_C03_CockpitClosure.fbx',
                      'candidate-p26-forward-liner/fbx/SM_C03_ForwardLiner.fbx', 'candidate-p27-side-liner/fbx/SM_C03_StarboardLiner.fbx', 'candidate-p8-interior-material/fbx/SM_C03_Deck.fbx']}
ROOT = np.array([0, 0, 98.5])
def clip_tri(Cs, attrs, near=2.0):
    poly, pa = [], []
    for k in range(3):
        a, b = Cs[k], Cs[(k + 1) % 3]; A, B = attrs[k], attrs[(k + 1) % 3]
        if a[2] >= near: poly.append(a); pa.append(A)
        if (a[2] >= near) != (b[2] >= near): t = (near - a[2]) / (b[2] - a[2]); poly.append(a + t * (b - a)); pa.append(A + t * (B - A))
    return poly, pa
def raster(eye, f, rt, up, foc, tris, attrs, cb):
    for ti in range(len(tris)):
        Cs = [np.array([(p - eye) @ rt, (p - eye) @ up, (p - eye) @ f]) for p in tris[ti]]; poly, pa = clip_tri(Cs, attrs[ti])
        if len(poly) < 3: continue
        P = np.array(poly); A = np.array(pa); px = W / 2 + foc * P[:, 0] / P[:, 2]; py = H / 2 - foc * P[:, 1] / P[:, 2]
        if px.max() < 0 or px.min() >= W or py.max() < 0 or py.min() >= H: continue
        for k in range(1, len(P) - 1):
            ix = [0, k, k + 1]; X, Y, Z = px[ix], py[ix], P[ix, 2]
            x0, x1 = int(max(0, math.floor(X.min()))), int(min(W - 1, math.ceil(X.max()))); y0, y1 = int(max(0, math.floor(Y.min()))), int(min(H - 1, math.ceil(Y.max())))
            if x0 > x1 or y0 > y1: continue
            den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if abs(den) < 1e-12: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            l1 = ((Y[1] - Y[2]) * (xs - X[2]) + (X[2] - X[1]) * (ys - Y[2])) / den; l2 = ((Y[2] - Y[0]) * (xs - X[2]) + (X[0] - X[2]) * (ys - Y[2])) / den; l3 = 1 - l1 - l2
            m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if not m.any(): continue
            w = np.stack([l1[m] / Z[0], l2[m] / Z[1], l3[m] / Z[2]], 1); w /= w.sum(1, keepdims=True)            # perspective-correct
            cb(ys[m].astype(int), xs[m].astype(int), w @ A[ix])
def view(name, kind):
    eye, f, rt, up, foc, s = cam(name)
    cover = np.zeros((H, W), bool)
    def cov(yy, xx, a): cover[yy, xx] = True
    for rel in OPAQUE[kind]:
        for T in geom(os.path.join(C03, *rel.split('/'))): raster(eye, f, rt, up, foc, T + ROOT, np.zeros((len(T), 3, 1)), cov)
    # sheath: attributes = world pos (3), normal (3), uv (2), vc.b (1)
    att = np.concatenate([SV, SN, SUV, SB[:, None]], 1); tris = SV[ST]; attrs = att[ST]
    layers = {'n': np.zeros((H, W), int)}; acc = {k: np.zeros((H, W)) for k in ['old', 'oldF'] + ['new%.2f' % c for c in C1S] + ['newF%.2f' % c for c in C1S]}
    cmin = np.full((H, W), 9.0)
    def sh(yy, xx, a):
        Pw = a[:, :3]; N = a[:, 3:6]; N /= np.linalg.norm(N, axis=1, keepdims=True); V = eye - Pw; V /= np.linalg.norm(V, axis=1, keepdims=True)
        c = np.einsum('ij,ij->i', N, V); c = np.abs(c)                                                     # two-sided: back faces flip the normal toward the viewer
        F = (1 - np.clip(c, 0, 1)) ** 2; vb = a[:, 8]; q = a[:, 6:8] * np.array([3, 2.0]); t = tex(q)
        cr = 1 - np.sqrt(np.clip(F, 0, 1))                                                                 # what the shader can recover from its Fresnel input
        np.add.at(acc['old'], (yy, xx), vb * F * t); np.add.at(acc['oldF'], (yy, xx), vb * F); np.add.at(layers['n'], (yy, xx), 1); np.minimum.at(cmin, (yy, xx), cr)
        for c1 in C1S:
            x = np.clip(cr / c1, 0, 1); s = x * x * (3 - 2 * x); np.add.at(acc['new%.2f' % c1], (yy, xx), vb * F * s * t); np.add.at(acc['newF%.2f' % c1], (yy, xx), vb * F * s)
    raster(eye, f, rt, up, foc, tris, attrs, sh)
    np.savez_compressed(os.path.join(OUT, kind + '.npz'), cover=cover, layers=layers['n'], cmin=cmin, **acc)
    return cover, layers['n'], acc, cmin
SUM = {'note': 'CPU projection only; HUD masks not applied here (see board-metrics.json)', 'views': {}}
for name, kind in (('quantum-exterior.png', 'exterior'), ('quantum-cockpit.png', 'cockpit')):
    cover, nl, acc, cmin = view(name, kind); fx = (nl > 0) & ~cover
    o = acc['old'][fx].sum(); print('==', kind, 'opaque px', int(cover.sum()), 'fx px', int(fx.sum()), 'layers max', int(nl.max()), 'old energy', round(float(o), 1))
    v = SUM['views'][kind] = {'opaquePx': int(cover.sum()), 'fxPx': int(fx.sum()), 'maxLayers': int(nl.max()), 'C1': {}}
    for c1 in C1S:
        n = acc['new%.2f' % c1][fx].sum(); print('   C1 %.2f energy kept %.3f' % (c1, n / o), 'peak old %.3f new %.3f' % (acc['old'][fx].max(), acc['new%.2f' % c1][fx].max()))
        v['C1']['%.2f' % c1] = {'energyKept': round(float(n / o), 4), 'peakOld': round(float(acc['old'][fx].max()), 4), 'peakNew': round(float(acc['new%.2f' % c1][fx].max()), 4)}
        if kind == 'exterior':                                                                             # mean F-part weight vs distance below the projected top outline
            sh = nl > 0; pr_o, pr_n, m = np.zeros(61), np.zeros(61), 0
            for x in range(60, 1000, 4):
                col = np.nonzero(sh[:, x])[0]
                if not len(col) or cover[col.min():col.min() + 61, x].any(): continue
                pr_o += acc['oldF'][col.min():col.min() + 61, x]; pr_n += acc['newF%.2f' % c1][col.min():col.min() + 61, x]; m += 1
            pr_o /= m; pr_n /= m; v['C1']['%.2f' % c1]['profile'] = {'distancePx': [0, 1, 2, 3, 5, 8, 12, 20, 30, 45, 60], 'old': [round(float(pr_o[d]), 3) for d in (0, 1, 2, 3, 5, 8, 12, 20, 30, 45, 60)],
                                                                 'new': [round(float(pr_n[d]), 3) for d in (0, 1, 2, 3, 5, 8, 12, 20, 30, 45, 60)], 'newPeakAtPx': int(pr_n.argmax()), 'columns': m}
SUM['chosen'] = '0.35: rim ramp ~17 px at 720p (default 3100 cm orbit), > 20 px unchanged; 0.25 ramps in ~10 px (still a thin line), 0.50 dims the readable band 20-30 px inside the outline by about a third'
json.dump(SUM, open(os.path.join(OUT, 'curve-candidates.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
