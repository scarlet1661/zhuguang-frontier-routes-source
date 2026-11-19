# MAIN659 R2 greybox check: minimum clearance of every built part to every installed triangle and to the conservative solids (lattice derrick, gantry legs /
# beam / masts, crew module, link), from points sampled every ~0.4 m on the built triangles (exact point-triangle distance). Intended contacts are listed
# separately: support / tower / pickup feet on the rock floor or deck 009, head posts on the crusher roof. Also: route protection (approach corridor
# |y| < 45 m, z -5..35 m) and the inspection bridge 637.   Usage: python a7_check.py <scene dir> <build dir> <routes dir>
import os, sys, json
import numpy as np
SC, BD, RT = sys.argv[1:4]
Z = np.load(os.path.join(SC, 'scene.npz'), allow_pickle=True); T = Z['tris']; NM = Z['names']; keep = NM != 'berth'; T, NM = T[keep], NM[keep]
R = json.load(open(os.path.join(RT, 'routes.json'), encoding='utf-8'))
def box_tris(lo, hi):
    x0, y0, z0 = lo; x1, y1, z1 = hi; V = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]; return V[np.array(F)]
for k, (a, b) in R['conservativeSolids'].items(): T = np.concatenate([T, box_tris(a, b)]); NM = np.concatenate([NM, np.array([k] * 12)])
BT = np.load(os.path.join(BD, 'tris_m.npy')); BP = np.load(os.path.join(BD, 'tri_part.npy'))
def samples(tris, step=0.4):
    out = []
    for t in tris:
        L = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])); n = max(1, int(L / step))
        for i in range(n + 1):
            for j in range(n + 1 - i): out.append(t[0] + (t[1] - t[0]) * i / n + (t[2] - t[0]) * j / n)
    return np.array(out)
def pt_tri(p, A, B, C):                                     # vectorised closest distance from one point to many triangles (Ericson)
    ab, ac, ap = B - A, C - A, p - A; d1 = np.einsum('ij,ij->i', ab, ap); d2 = np.einsum('ij,ij->i', ac, ap)
    bp = p - B; d3 = np.einsum('ij,ij->i', ab, bp); d4 = np.einsum('ij,ij->i', ac, bp); cp = p - C; d5 = np.einsum('ij,ij->i', ab, cp); d6 = np.einsum('ij,ij->i', ac, cp)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2; den = va + vb + vc; den = np.where(np.abs(den) < 1e-18, 1e-18, den); v = vb / den; w = vc / den
    Q = A + ab * v[:, None] + ac * w[:, None]
    m = (d1 <= 0) & (d2 <= 0); Q[m] = A[m]
    m = (d3 >= 0) & (d4 <= d3); Q[m] = B[m]
    m = (d6 >= 0) & (d5 <= d6); Q[m] = C[m]
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0); t_ = d1 / np.where(d1 - d3 == 0, 1, d1 - d3); Q[m] = (A + ab * t_[:, None])[m]
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0); t_ = d2 / np.where(d2 - d6 == 0, 1, d2 - d6); Q[m] = (A + ac * t_[:, None])[m]
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0); t_ = (d4 - d3) / np.where((d4 - d3) + (d5 - d6) == 0, 1, (d4 - d3) + (d5 - d6)); Q[m] = (B + (C - B) * t_[:, None])[m]
    return np.linalg.norm(p - Q, axis=1)
FEET = {'rock (Rim619)', '009', '008'}; RES = {}; CONTACT = {}
for part in sorted(set(BP.tolist())):
    tri = BT[BP == part]; P = samples(tri); lo, hi = P.min(0) - 8, P.max(0) + 8
    near = np.where((T.max(1) >= lo).all(1) & (T.min(1) <= hi).all(1))[0]
    best = {}
    for k0 in range(0, len(near), 4000):
        idx = near[k0:k0 + 4000]; A_, B_, C_ = T[idx, 0], T[idx, 1], T[idx, 2]; nm = NM[idx]
        for p in P:
            d = pt_tri(p, A_, B_, C_)
            for name in np.unique(nm):
                m = nm == name; v = float(d[m].min())
                if v < best.get(name, (1e9,))[0]: best[name] = (v, p.round(2).tolist())
    contact_ok = (FEET | ({'002'} if part == 'Gallery4_Supports' else set())) if (part.endswith('_Supports') or part.startswith('Tower') or part == 'Pickup') else ({'002'} if part == 'Discharge' else set())
    RES[part] = {n: {'minM': round(v[0], 2), 'at': v[1]} for n, v in sorted(best.items(), key=lambda kv: kv[1][0]) if v[0] < 8}
    CONTACT[part] = sorted(n for n, v in best.items() if v[0] < 0.05 and n in contact_ok)
clear = []
for part, d in RES.items():
    for n, v in d.items():
        if n in CONTACT[part] or (part == 'Pickup' and n == 'north wall (MAIN622)' and False): continue
        clear.append((v['minM'], part, n, v['at']))
clear.sort(); worst = clear[0] if clear else None
allp = BT.reshape(-1, 3); corridor = {'minY': round(float(allp[:, 1].min()), 2), 'corridorEdgeY': 45.0, 'gapM': round(float(allp[:, 1].min()) - 45.0, 2)}
br = T[NM == 'bridge637'].reshape(-1, 3); bridge = round(float(np.min(np.linalg.norm(allp[:, None, :2] - br[None, ::50, :2], axis=2))), 1)
OUTJ = {'perPart': RES, 'intendedContacts': CONTACT, 'narrowest': [{'minM': c[0], 'part': c[1], 'object': c[2], 'at': c[3]} for c in clear[:12]], 'approachCorridor': corridor, 'bridge637PlanDistanceM': bridge}
json.dump(OUTJ, open(os.path.join(BD, 'check.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({'narrowest': OUTJ['narrowest'][:10], 'contacts': CONTACT, 'corridor': corridor, 'bridge637': bridge}, ensure_ascii=False))
