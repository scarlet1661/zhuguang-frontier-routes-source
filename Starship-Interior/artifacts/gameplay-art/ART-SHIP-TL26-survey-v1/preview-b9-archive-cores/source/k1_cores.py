# TL26 archive cassette cores (Claude): preview geometry and layer stacks for the master sample and the control core, versions A and B.
# Kept from candidate-b3-g1-core-and-cradle: radius 6.44 cm, axis, drilled end, the length envelope of each core and the fracture logic
#   master  = broken ALONG the bedding (bedding 25 deg to the cross-section), three terraces (down 0.6 to the interlayer top, 0.9 more under it)
#   control = broken ACROSS the bedding (bedding normal to the axis), two faces of 38 and 14 deg meeting in an off-centre ridge
# New: the drilled cylinder is kept round; the fracture is a rough height field (multi-octave noise), its rim has conchoidal chips, the drilled end a small
# worn chamfer with two nicks. Both cores of a version are cut from ONE layer stack (the same stratum), so the side laminae continue on the fresh fracture.
#   A = light laminated rock (cream / buff laminae, two whitish beds); B = dark fine-grained rock with a light vein that crosses both broken ends.
# Geometry is authored in the ship frame at the cassette's authored pose (16 cm out), like SM_TL26_SampleMain / SM_TL26_SampleControl.
# Usage: python k1_cores.py <ship pieces.npz> <out dir>   -> <out>/cores_<v>_<main|control>.npz, <out>/stack_<v>.png, <out>/cores.json
import sys, os, json, math
import numpy as np
from PIL import Image
NPZ, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
D = np.load(NPZ); part = D['part'].astype(str); n_ = D['n']; off = np.r_[0, np.cumsum(n_)]; pts = D['pts']
def bbox(p): P = np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero(part == p)]); return P.min(0), P.max(0)
lo_m, hi_m = bbox('SM_TL26_SampleMain'); lo_c, hi_c = bbox('SM_TL26_SampleControl')
R = float((hi_m[1] - lo_m[1]) / 2); CY = float((hi_m[1] + lo_m[1]) / 2); CZ = float((hi_m[2] + lo_m[2]) / 2)
CORE = {'main': {'x0': float(lo_m[0]), 'sign': 1.0, 'umax': float(hi_m[0] - lo_m[0])}, 'control': {'x0': float(hi_c[0]), 'sign': -1.0, 'umax': float(hi_c[0] - lo_c[0])}}
# ---------------------------------------------------------------- value noise (3D, smooth), fBm
rng = np.random.default_rng(26); PERM = rng.permutation(256); GV = rng.random(256)
def vnoise(P):
    Pi = np.floor(P).astype(int); f = P - Pi; s = f * f * (3 - 2 * f); out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = PERM[(PERM[(PERM[(Pi[..., 0] + dx) & 255] + Pi[..., 1] + dy) & 255] + Pi[..., 2] + dz) & 255]; w = (s[..., 0] if dx else 1 - s[..., 0]) * (s[..., 1] if dy else 1 - s[..., 1]) * (s[..., 2] if dz else 1 - s[..., 2]); out = out + w * GV[h]
    return out * 2 - 1
def fbm(P, scale, octaves=4, gain=0.5):
    a, s, t = 1.0, 1.0 / scale, 0.0; norm = 0.0
    for o in range(octaves): t = t + a * vnoise(P * s + o * 17.3); norm += a; a *= gain; s *= 2.03
    return t / norm
sstep = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((x - e0) / (e1 - e0), 0, 1))
# ---------------------------------------------------------------- fracture height fields (u along the axis from the drilled end; v = ship Y offset, w = ship Z offset)
T25 = math.tan(math.radians(25)); T38 = math.tan(math.radians(38)); T14 = math.tan(math.radians(14))
U0M, W1, W2 = 1.75, 2.3, 4.2                                               # master: base, the two step lines (v): as B3, the end rises from the front (-Y, analyst) to the back
VR, URC = -4.5, 6.65                                                       # control: ridge line (v, near the front), ridge height (u): as B3
def frac_main(v, w, P, ver):
    jag = 0.22 * fbm(P + 3.1, 1.6, 3)                                      # step lines wander
    st = 0.6 * sstep(W1 - 0.12, W1 + 0.12, v + jag) + 0.9 * sstep(W2 - 0.12, W2 + 0.12, v + jag * 0.8)
    return U0M + T25 * (v + R) - st
def frac_ctrl(v, w, P, ver):
    d = v - VR + 0.18 * fbm(P + 7.7, 1.8, 3); k = 0.35                       # vertical ridge near the front: 38 deg face towards the analyst, 14 deg face towards the back (as B3)
    return URC - np.where(d > 0, T14 * d, -T38 * d) - 0.06 * np.exp(-(d / k) ** 2)
ROUGH = {'A': (0.14, 0.9, 0.05, 0.12), 'B': (0.10, 1.1, 0.025, 0.09)}        # (undulation amp, its scale, grain amp, grain scale)
CHIPS = {'main': [(0.35, 0.75, 0.26, 1.5), (0.95, 0.45, 0.16, 0.9), (1.55, 0.95, 0.30, 1.8), (2.15, 0.40, 0.14, 0.8), (2.55, 0.8, 0.22, 1.3), (2.85, 0.55, 0.14, 1.0)],      # (theta, depth along axis, half width rad, reach cm)
         'control': [(0.35, 0.55, 0.18, 1.1), (0.9, 0.85, 0.30, 1.6), (1.45, 0.40, 0.14, 0.8), (1.95, 0.6, 0.24, 1.2), (2.45, 0.45, 0.16, 0.9), (2.85, 0.95, 0.20, 1.7)]}      # chips only on the exposed upper half (see CHIP_W)
CHIP_W = (1.2, 2.2)                                                        # no chip below w 1.2 cm (the insert guides reach w 1.2): the drilled cylinder that lies in the nest stays whole
VEIN = {'n': np.array([0.30, 0.82, 0.49]) / np.linalg.norm([0.30, 0.82, 0.49]), 'half': 0.24}     # B: vein plane in the core frame (u, v, w)
VEIN_C = {'main': 4.05, 'control': 5.10}                                   # plane offset: n . (u, v, w) = c crosses each broken end near its middle
def height(core, ver, v, w):
    P = np.stack([np.full_like(v, 0.0), v, w], -1) + (0 if core == 'main' else 40.0)
    H = (frac_main if core == 'main' else frac_ctrl)(v, w, P, ver)
    a1, s1, a2, s2 = ROUGH[ver]; H = H + a1 * fbm(P, s1, 4) + a2 * fbm(P + 11.0, s2, 3)
    rho = np.hypot(v, w); th = np.mod(np.arctan2(w, v), 2 * math.pi)
    for th0, dep, hw, reach in CHIPS[core]:
        dth = np.angle(np.exp(1j * (th - th0))); g = np.exp(-(dth / hw) ** 2 * (1 + 0.35 * fbm(P * 0.0 + np.stack([th * 3, rho, v * 0 + th0], -1), 0.7, 2)))
        t = np.clip((rho - (R - reach)) / reach, 0, 1); H = H - dep * g * sstep(CHIP_W[0], CHIP_W[1], w) * sstep(0.0, 0.14, t) * (0.55 + 0.45 * t)          # scoop with a crisp inner scar edge, deepest at the rim
    if ver == 'B':                                                         # the vein stands a little proud on the fracture (harder than the rock)
        dv = np.abs(VEIN['n'][0] * H + VEIN['n'][1] * v + VEIN['n'][2] * w - VEIN_C[core]); H = H + 0.07 * (1 - sstep(VEIN['half'] - 0.04, VEIN['half'] + 0.06, dv))
    return H
# ---------------------------------------------------------------- mesh: fracture (polar grid), side wall, drilled end with a worn chamfer
NT, NR, NK = 192, 48, 44; CH = 0.12
def build(core, ver):
    th = np.linspace(0, 2 * math.pi, NT, endpoint=False); C = CORE[core]
    rr = np.linspace(0, R, NR + 1)[1:]; CNT = [NT // 8 if r_ < R / 8 else NT // 4 if r_ < R / 4 else NT // 2 if r_ < R / 2 else NT for r_ in rr]     # ring counts grade towards the centre (no pole fan of thin slivers)
    Hc = float(height(core, ver, np.zeros(1), np.zeros(1))[0])
    nick = 1.0 + 1.6 * np.exp(-(np.angle(np.exp(1j * (th - 2.0))) / 0.18) ** 2) + 1.0 * np.exp(-(np.angle(np.exp(1j * (th - 4.9))) / 0.12) ** 2)
    chm = CH * nick                                                        # worn chamfer of the drilled end, two nicks
    verts = [(Hc, 0.0, 0.0)]; vid = {}
    def add(key, p): vid[key] = len(verts); verts.append(p)
    for i in range(NR):
        ta = np.arange(CNT[i]) * 2 * math.pi / CNT[i]; vv = rr[i] * np.cos(ta); ww = rr[i] * np.sin(ta); hh = height(core, ver, vv, ww)
        for j in range(CNT[i]): add(('f', i, j), (hh[j], vv[j], ww[j]))
    Hf = np.array([[verts[vid[('f', NR - 1, j)]][0] for j in range(NT)]])
    rim = Hf[-1]
    for k in range(1, NK + 1):                                             # side wall rows from the chamfer top (u = chm) up to just under the rim
        for j in range(NT):
            if k == NK: vid[('s', k, j)] = vid[('f', NR - 1, j)]; continue
            u = chm[j] + (rim[j] - chm[j]) * (k / NK) ** 1.0; add(('s', k, j), (u, R * math.cos(th[j]), R * math.sin(th[j])))
    for j in range(NT): add(('s', 0, j), (chm[j], R * math.cos(th[j]), R * math.sin(th[j])))
    for j in range(NT): add(('e', j), (0.0, (R - chm[j]) * math.cos(th[j]), (R - chm[j]) * math.sin(th[j])))
    add(('ec',), (0.0, 0.0, 0.0))
    F, M = [], []                                                          # M: 0 drilled side, 1 fresh fracture, 2 drilled / sawn end + chamfer
    c0 = CNT[0]
    for j in range(c0): F.append([0, vid[('f', 0, j)], vid[('f', 0, (j + 1) % c0)]]); M.append(1)
    for i in range(NR - 1):
        ci, co = CNT[i], CNT[i + 1]
        for j in range(ci):
            a_, b_ = vid[('f', i, j)], vid[('f', i, (j + 1) % ci)]
            if co == ci: F.append([a_, vid[('f', i + 1, j)], vid[('f', i + 1, (j + 1) % co)], b_]); M.append(1)
            else:                                                          # outer ring has twice the points: three triangles per inner edge
                o0, o1, o2 = vid[('f', i + 1, 2 * j)], vid[('f', i + 1, 2 * j + 1)], vid[('f', i + 1, (2 * j + 2) % co)]
                F += [[a_, o0, o1], [a_, o1, b_], [o1, o2, b_]]; M += [1, 1, 1]
    for j in range(NT):
        j2 = (j + 1) % NT
        for k in range(NK): F.append([vid[('s', k, j)], vid[('s', k, j2)], vid[('s', k + 1, j2)], vid[('s', k + 1, j)]]); M.append(0)
        F.append([vid[('e', j)], vid[('e', j2)], vid[('s', 0, j2)], vid[('s', 0, j)]]); M.append(2)
        F.append([vid[('ec',)], vid[('e', j2)], vid[('e', j)]]); M.append(2)
    L = np.array(verts)                                                    # local (u, v, w)
    assert L[:, 0].max() <= C['umax'] + 1e-6 and L[:, 0].min() >= -1e-9, (core, ver, L[:, 0].min(), L[:, 0].max(), C['umax'])
    S = np.c_[C['x0'] + C['sign'] * L[:, 0], CY + L[:, 1], CZ + L[:, 2]]
    if C['sign'] < 0: F = [f[::-1] for f in F]                             # mirrored frame: keep faces pointing out
    # outward check on a side face
    f = F[M.index(0)]; a, b, c = S[f[0]], S[f[1]], S[f[2]]; nrm = np.cross(b - a, c - a); cen = S[f].mean(0); assert nrm @ (cen - np.array([cen[0], CY, CZ])) > 0, (core, 'winding')
    return S, F, np.array(M), L
# ---------------------------------------------------------------- layer stacks (one per version, both cores read the same stack)
SPAN = 40.0; RES = 4096
def stack(ver):
    rg = np.random.default_rng(7 if ver == 'A' else 9); s = np.linspace(0, SPAN, RES, endpoint=False); col = np.zeros((RES, 3))
    if ver == 'A':
        base = np.array([0.64, 0.57, 0.46]); col[:] = base; t = 0.0
        while t < SPAN:                                                    # laminae 0.06..0.45 cm, tone alternates cream / buff / silty grey
            th_ = rg.uniform(0.06, 0.45); kind = rg.choice(3, p=[0.5, 0.33, 0.17]); c = {0: [0.70, 0.63, 0.51], 1: [0.59, 0.51, 0.39], 2: [0.49, 0.46, 0.40]}[kind]
            m = (s >= t) & (s < t + th_); col[m] = np.array(c) * rg.uniform(0.96, 1.04); t += th_
        for b0, b1 in ((12.08, 12.95), (21.4, 22.1)):                       # two whitish beds (the master's interlayer is the first)
            col[(s >= b0) & (s < b1)] = [0.81, 0.78, 0.70]
    else:
        col[:] = [0.135, 0.14, 0.15]; t = 0.0
        while t < SPAN:
            th_ = rg.uniform(0.15, 0.9); col[(s >= t) & (s < t + th_)] *= rg.uniform(0.93, 1.08); t += th_
    sm = np.ones(5) / 5; col = np.stack([np.convolve(np.pad(col[:, k], 2, mode='edge'), sm, 'valid') for k in range(3)], 1)
    Image.fromarray(np.clip(np.round(col[None].repeat(4, 0) * 255), 0, 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'stack_%s.png' % ver)); return col
# stack coordinate per core: s = n_b . (local u, v, w) + s0; master bedding tilted 25 deg about the v axis, control bedding normal = axis
NB = {'main': np.array([math.cos(math.radians(25)), -math.sin(math.radians(25)), 0.0]), 'control': np.array([1.0, 0.0, 0.0])}
S0 = {'main': None, 'control': 2.0}                                        # master: set so that the step-2..3 slab is the first whitish bed
# the master's terraces lie on bedding planes: plane k is u - T25 v = const; its stack coordinate = cos25 (u - T25 v) + s0. Terrace 2 (after the 0.6 step) top -> bed top, terrace 3 -> bed bottom
c2 = U0M + T25 * R - 0.6; c3 = U0M + T25 * R - 1.5
S0['main'] = 12.82 - math.cos(math.radians(25)) * c2
def to_build(vec): return np.array([vec[0], -vec[1], vec[2]])
SPEC = {'radius': R, 'centreYZ': [CY, CZ], 'span': SPAN, 'cores': {}, 'vein': None}
for ver in ('A', 'B'):
    stack(ver)
    for core in ('main', 'control'):
        S, F, M, L = build(core, ver); np.savez_compressed(os.path.join(OUT, 'cores_%s_%s.npz' % (ver, core)), verts=S, faces=np.array([len(f) for f in F]), idx=np.concatenate(F), mat=M)
        C = CORE[core]; ax = np.array([C['sign'], 0, 0]); nb_ship = NB[core][0] * ax + np.array([0, NB[core][1], NB[core][2]])        # ship frame: u along ax, v = +Y, w = +Z
        o = np.array([C['x0'], CY, CZ]); s0 = S0[core] - nb_ship @ o         # s = nb_ship . (P_ship - o) + S0
        nv_ship = VEIN['n'][0] * ax + np.array([0, VEIN['n'][1], VEIN['n'][2]]); cv = -(VEIN_C[core] + nv_ship @ o)
        SPEC['cores']['%s_%s' % (ver, core)] = {'npz': 'cores_%s_%s.npz' % (ver, core), 'stackBuild': to_build(nb_ship).tolist(), 'stackOffset': float(s0), 'veinBuild': to_build(nv_ship).tolist(), 'veinOffset': float(cv),
                                               'verts': len(S), 'faces': len(F), 'uRange': [float(L[:, 0].min()), float(L[:, 0].max())], 'uEnvelope': C['umax']}
SPEC['veinHalfWidth'] = VEIN['half']; json.dump(SPEC, open(os.path.join(OUT, 'cores.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps({k: (v['faces'], [round(x, 2) for x in v['uRange']], round(v['uEnvelope'], 2)) for k, v in SPEC['cores'].items()}))
