# TL26-B9 archive cores, formal version A (Claude): game meshes of the master sample and the control core.
# The fracture height field, chips, chamfer and frames are the ones of k1_cores.py (definitions executed from that file), version A, sampled coarser:
#   fracture: rows at the rim points' heights, interior points on fixed v columns (+ columns on the step lines / ridge); side: one row from the chamfer top to the rim; end: chamfer ring + fan.
# UV0 (cm, one scale for all islands, laid out by hand in one atlas): side = cylinder strip (x = R * angle from the bottom seam, y = axial), the seam at the
# bottom where the core lies in the nest; fracture and drilled end = planar discs (fracture stretched across its mean slope). Atlas square ATL cm, margin GAP cm.
# Usage: python k2_low.py <ship pieces.npz> <k1_cores.py> <out dir>   -> <out>/low_A_<main|control>.npz (verts ship frame, faces, mat, uv per corner), <out>/low.json
import sys, os, json, math
import numpy as np
NPZ, K1, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
src = open(K1, encoding='utf-8').read(); head = src[:src.index('# ---------------------------------------------------------------- mesh: fracture')]
g = {'__name__': 'k1_defs'}; sys_argv = sys.argv; sys.argv = [K1, NPZ, OUT]; exec(compile(head, K1, 'exec'), g); sys.argv = sys_argv
R, CY, CZ, CORE, height = g['R'], g['CY'], g['CZ'], g['CORE'], g['height']; T25, T14, T38 = g['T25'], g['T14'], g['T38']
NT, CH, DV = 64, 0.12, 0.5; VER = 'A'                                      # rim points, chamfer width (= k1_cores.py CH), base column spacing of the fracture rows (cm)
EXTRA = {'main': [g['W1'] - 0.14, g['W1'] + 0.14, g['W2'] - 0.14, g['W2'] + 0.14], 'control': [g['VR'] - 0.25, g['VR'], g['VR'] + 0.25]}     # columns along the step lines / the ridge
STRETCH = {'main': 1.0 / math.cos(math.radians(25)), 'control': 1.0 / math.cos(math.radians(14))}      # fracture disc: v scaled by the mean slope along v
def build_lo(core):
    # fracture = rows at the heights of the rim points (w = R sin theta_k), each row from its left rim point to its right rim point with interior points on fixed v columns,
    # so the step lines and the ridge (lines of constant v) run along mesh columns instead of across polar rings; neighbouring rows are zipped by v
    C = CORE[core]; th = np.linspace(0, 2 * math.pi, NT, endpoint=False)
    nick = 1.0 + 1.6 * np.exp(-(np.angle(np.exp(1j * (th - 2.0))) / 0.18) ** 2) + 1.0 * np.exp(-(np.angle(np.exp(1j * (th - 4.9))) / 0.12) ** 2); chm = CH * nick
    verts = []; vid = {}
    def add(key, p): vid[key] = len(verts); verts.append(tuple(float(x) for x in p))
    rh = height(core, VER, R * np.cos(th), R * np.sin(th))
    for j in range(NT): add(('r', j), (rh[j], R * math.cos(th[j]), R * math.sin(th[j])))
    cols = np.unique(np.r_[np.arange(-R, R + 1e-9, DV), EXTRA[core]]); ROWS = []
    for k in range(-NT // 4, NT // 4 + 1):
        w = R * math.sin(2 * math.pi * k / NT); right = vid[('r', k % NT)]; left = vid[('r', (NT // 2 - k) % NT)]; vr_ = math.sqrt(max(R * R - w * w, 0.0))
        inner = [c for c in cols if -vr_ + 0.12 < c < vr_ - 0.12]; ids = [left]
        if inner:
            hh = height(core, VER, np.array(inner), np.full(len(inner), w))
            for c, h_ in zip(inner, hh): add(('i', k, float(c)), (h_, c, w)); ids.append(vid[('i', k, float(c))])
        if right != left: ids.append(right)
        ROWS.append(ids)
    for j in range(NT): add(('s', j), (chm[j], R * math.cos(th[j]), R * math.sin(th[j])))
    for j in range(NT): add(('e', j), (0.0, (R - chm[j]) * math.cos(th[j]), (R - chm[j]) * math.sin(th[j])))
    add(('ec',), (0.0, 0.0, 0.0))
    F, M = [], []; V_ = lambda i: verts[i][1]
    for a_r, b_r in zip(ROWS[:-1], ROWS[1:]):                              # zip row a (lower w) to row b by v: triangles (a_i, a_i+1, b_j) or (a_i, b_j+1, b_j), all facing +u
        i = j = 0
        while i < len(a_r) - 1 or j < len(b_r) - 1:
            if j >= len(b_r) - 1 or (i < len(a_r) - 1 and V_(a_r[i + 1]) <= V_(b_r[j + 1])): F.append([a_r[i], a_r[i + 1], b_r[j]]); i += 1
            else: F.append([a_r[i], b_r[j + 1], b_r[j]]); j += 1
            M.append(1)
    for j in range(NT):
        j2 = (j + 1) % NT
        F.append([vid[('s', j)], vid[('s', j2)], vid[('r', j2)], vid[('r', j)]]); M.append(0)
        F.append([vid[('e', j)], vid[('e', j2)], vid[('s', j2)], vid[('s', j)]]); M.append(2)
        F.append([vid[('ec',)], vid[('e', j2)], vid[('e', j)]]); M.append(2)
    L = np.array(verts); assert L[:, 0].max() <= C['umax'] + 1e-6 and L[:, 0].min() >= -1e-9
    S = np.c_[C['x0'] + C['sign'] * L[:, 0], CY + L[:, 1], CZ + L[:, 2]]
    if C['sign'] < 0: F = [f[::-1] for f in F]
    # UV per corner (cm, island-local)
    UV = []
    for f, m in zip(F, M):
        P = L[f]
        if m == 0:
            phi = np.mod(np.arctan2(P[:, 2], P[:, 1]) - (-math.pi / 2), 2 * math.pi)                       # 0 at the bottom (w = -R), seam in the nest
            if phi.max() - phi.min() > math.pi: phi = np.where(phi < math.pi, phi + 2 * math.pi, phi)
            UV.append(np.c_[R * phi * C['sign'], P[:, 0]])                                                 # mirrored core: flip x so the strip is not mirrored on the mesh
        elif m == 1: UV.append(np.c_[P[:, 1] * STRETCH[core] * C['sign'], P[:, 2]])
        else: UV.append(np.c_[-P[:, 1] * C['sign'], P[:, 2]])
    return S, F, np.array(M), L, UV
GAP = 0.6; OUTJ = {'version': VER, 'rimPoints': NT, 'columnSpacingCm': DV, 'islands': {}}
MESH = {c: build_lo(c) for c in ('main', 'control')}
# island boxes (cm): place side strips in rows, discs below
def box(UVs): A = np.concatenate(UVs); return A.min(0), A.max(0)
isl = []
for c in ('main', 'control'):
    S, F, M, L, UV = MESH[c]
    for m, nm in ((0, 'side'), (1, 'fracture'), (2, 'end')):
        idx = [k for k in range(len(F)) if M[k] == m]; lo, hi = box([UV[k] for k in idx]); isl.append((c, nm, idx, lo, hi))
x, y, rowh, ATLW = GAP, GAP, 0.0, None
ATLW = max(hi[0] - lo[0] for c, nm, idx, lo, hi in isl if nm == 'side') + 2 * GAP
place = {}
for c, nm, idx, lo, hi in sorted(isl, key=lambda t: (t[1] != 'side', t[0], t[1])):
    w, h = hi - lo
    if x + w + GAP > ATLW + 1e-9: x = GAP; y += rowh + GAP; rowh = 0.0
    place[(c, nm)] = (x - lo[0], y - lo[1]); x += w + GAP; rowh = max(rowh, h)
ATL = max(ATLW, y + rowh + GAP)
for c in ('main', 'control'):
    S, F, M, L, UV = MESH[c]; U2 = []
    for k, (f, m) in enumerate(zip(F, M)):
        nm = ('side', 'fracture', 'end')[m]; ox, oy = place[(c, nm)]; U2.append((UV[k] + [ox, oy]) / ATL)
    cnt = np.array([len(f) for f in F]); np.savez_compressed(os.path.join(OUT, 'low_A_%s.npz' % c), verts=S, faces=cnt, idx=np.concatenate(F), mat=M, uv=np.concatenate(U2))
    tri = int(sum(len(f) - 2 for f in F)); OUTJ['islands'][c] = {nm: [round(v, 3) for v in place[(c, nm)]] for nm in ('side', 'fracture', 'end')}; OUTJ[c] = {'polygons': len(F), 'triangles': tri, 'uRange': [float(L[:, 0].min()), float(L[:, 0].max())]}
OUTJ['atlasCm'] = round(ATL, 3); OUTJ['marginCm'] = GAP; OUTJ['pxPerCmAt2048'] = round(2048 / ATL, 2); OUTJ['fractureStretch'] = STRETCH
json.dump(OUTJ, open(os.path.join(OUT, 'low.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps({k: OUTJ[k] for k in ('main', 'control', 'atlasCm', 'pxPerCmAt2048')}))
