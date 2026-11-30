# TL26 vestibule port side study (Claude): fit ONE light (directional or point) to the client frame r2-entry-locker taken with revision 2.
# Coarse pixel grid -> first hit on the revision 2 scene (poses of the capture) -> for each candidate Lambert * shadow; score = correlation with the client frame (linearised).
# Usage: python v1_lightfit.py <pieces.npz> <inspection-plan.json> <swatches.json> <client png> <step> <out json> [<candidates json>]
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from w1_view import Cam, first_hit
D = np.load(sys.argv[1]); plan = json.load(open(sys.argv[2], encoding='utf-8')); SW = json.load(open(sys.argv[3], encoding='utf-8'))['zones']; STEP = int(sys.argv[5]); OUT = sys.argv[6]
s = {q['name']: q for q in plan['shots']}[os.environ.get('TL26_SHOT', 'r2-entry-locker')]; n = D['n']; off = np.r_[0, np.cumsum(n)]; PART = D['part'].astype(str); ZONE = D['zone'].astype(str); pts = D['pts'].astype(float)
XF = {p: np.array(m, float).reshape(3, 4) for p, m in s['transforms'].items()}; SKIP = ('SM_TL26_Glass', 'SM_TL26_ServiceDoor'); T, TZ = [], []
for f in range(len(n)):
    if PART[f] in SKIP: continue
    P = pts[off[f]:off[f + 1]]
    if PART[f] in XF: M = XF[PART[f]]; P = P @ M[:, :3].T + M[:, 3]
    if P[:, 0].max() < 500.0: continue                                  # only the forward half of the crew hull matters here
    for i in range(1, len(P) - 1): T.append([P[0], P[i], P[i + 1]]); TZ.append(ZONE[f])
T = np.array(T); TZ = np.array(TZ); NRM = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); NRM /= np.maximum(np.linalg.norm(NRM, axis=1), 1e-12)[:, None]
ALB = {z: float(np.dot([0.2126, 0.7152, 0.0722], np.array(v['srgb']) ** 2.2)) for z, v in SW.items()}; print('triangles', len(T), flush=True)
cam = Cam(s['eye'], s['target'], s['hfov'], 1280, 720); A = np.asarray(Image.open(sys.argv[4]).convert('RGB'), float) / 255.0; lin = (A ** 2.2) @ [0.2126, 0.7152, 0.0722]; OBS = []
for py in range(STEP // 2, 720, STEP):
    for px in range(STEP // 2, 1280, STEP):
        d = cam.ray(px, py); t, k = first_hit(cam.eye, d, T)
        if t is None: continue
        nn = NRM[k] if NRM[k] @ d < 0 else -NRM[k]; OBS.append((cam.eye + d * t + nn * 0.05, nn, ALB[TZ[k]], float(lin[max(py - 2, 0):py + 3, max(px - 2, 0):px + 3].mean()), px, py))
PT = np.array([o[0] for o in OBS]); NN = np.array([o[1] for o in OBS]); AL = np.array([o[2] for o in OBS]); CLN = np.array([o[3] for o in OBS]); print('samples', len(OBS), flush=True)
if len(sys.argv) > 7: CAND = json.load(open(sys.argv[7], encoding='utf-8'))
else:
    CAND = [{'kind': 'dir', 'az': az, 'el': el} for az in (10, 20, 25, 30, 35, 40, 50) for el in (0, 5, 10, 15, 20, 30, 45)] + [{'kind': 'point', 'p': [x, y, z]} for x in (760, 800, 840, 870, 950, 1050) for y in (-330, -270, -200, -150) for z in (130, 170, 210, 250)]
RES = []
for c in CAND:
    if c['kind'] == 'dir': L = np.array([-math.cos(math.radians(c['el'])) * math.cos(math.radians(c['az'])), -math.cos(math.radians(c['el'])) * math.sin(math.radians(c['az'])), -math.sin(math.radians(c['el']))]); TO = np.tile(-L, (len(PT), 1)); FAR = np.full(len(PT), 1e9); att = np.ones(len(PT))
    else: V = np.array(c['p'], float) - PT; FAR = np.linalg.norm(V, axis=1); TO = V / FAR[:, None]; att = (200.0 / FAR) ** 2
    cs = np.maximum((NN * TO).sum(1), 0.0); vis = np.zeros(len(PT))
    for i in np.flatnonzero(cs > 0): t = first_hit(PT[i], TO[i], T)[0]; vis[i] = t is None or t > FAR[i] - 0.5
    sh = AL * cs * vis * att; a, b = np.sqrt(sh), np.sqrt(CLN); r = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 else -1.0; lit = sh > 0.02 * sh.max() if sh.max() > 0 else sh > 1; bright = CLN > 0.01
    agree = float((lit == bright).mean()); gain = float((sh * CLN).sum() / max((sh ** 2).sum(), 1e-12)); RES.append({'corr': round(r, 4), 'agree': round(agree, 4), 'gain': gain, **c}); print(RES[-1], flush=True)
RES.sort(key=lambda r: -(r['corr'] + r['agree'])); json.dump({'samples': len(OBS), 'best': RES[:12], 'all': RES}, open(OUT, 'w', encoding='utf-8'), indent=1); print('BEST'); [print(r) for r in RES[:8]]
