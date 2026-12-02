# TL26 rest cabin bunk study (Claude): which existing client cameras see the bunks. Every camera of the TL26 inspection plans with a Shipping capture; samples on a
# 4 cm grid over every face of the bunk pieces (bunk_lower_base, bunk_lower, bunk_upper), lifted 0.05 cm off the face along its normal; a sample counts when it is in
# the frame, faces the eye, and the first hit from the eye is a bunk piece. Also reports wardrobe / wash_cell visibility the same way.
# Usage: python -B r3_cams.py <pieces.npz> <out json>
import sys, os, json, glob
import numpy as np
sys.dont_write_bytecode = True
import b2_kit as B
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
P = B.Pieces(sys.argv[1]); T, own = P.tris(np.ones(len(P.n), bool))
def samples(names, step=8.0):
    out = []
    for f in np.flatnonzero(np.isin(P.piece, names)):
        Q = P.pts[P.off[f]:P.off[f + 1]]; nrm = np.cross(Q[1] - Q[0], Q[2] - Q[0])
        for k in range(1, len(Q) - 1):
            a, b, c = Q[0], Q[k], Q[k + 1]; m = max(2, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / step) + 1)
            for i in range(m + 1):
                for jj in range(m + 1 - i):
                    u, v = (i + 1 / 3) / (m + 1), (jj + 1 / 3) / (m + 1)
                    if u + v < 1: out.append((a + u * (b - a) + v * (c - a), nrm / (np.linalg.norm(nrm) + 1e-12), P.piece[f]))
    return out
GROUPS = {'bunks': ['bunk_lower_base', 'bunk_lower', 'bunk_upper'], 'wardrobe': ['wardrobe'], 'wash_cell': ['wash_cell']}
SMP = {g: samples(v) for g, v in GROUPS.items()}
cams = {}
for f in sorted(glob.glob(os.path.join(EV, 'TL26*', '**', 'inspection-plan.json'), recursive=True)):
    try: D = json.load(open(f, encoding='utf-8'))
    except Exception: continue
    L = D.get('views') or D.get('cameras') or D.get('shots') or []
    if isinstance(L, dict): L = [dict(v, name=k) for k, v in L.items()]
    root = os.path.dirname(os.path.dirname(f)) if os.path.basename(os.path.dirname(f)) in ('before', 'after') else os.path.dirname(f)
    for v in L:
        if not isinstance(v, dict) or 'eye' not in v or 'target' not in v: continue
        if 'hfov' not in v: v = dict(v, hfov=v.get('fov', v.get('fovDeg')))
        if v['hfov'] is None: continue
        nm = v['name']; caps = sorted(glob.glob(os.path.join(root, '**', 'shipping', '**', nm + '.png'), recursive=True))
        if not caps: continue
        key = (nm, tuple(v['eye']), tuple(v['target']), v['hfov'], json.dumps(v.get('transforms') or {}, sort_keys=True))
        cams.setdefault(key, set()).update(os.path.relpath(c, EV) for c in caps)
def see(e, f, r, u, th, tv, smp, names):
    vis = 0; inf = 0; occ = {}
    for p, nrm, pc in smp:
        q = p + 0.05 * nrm; V = q - e; zc = V @ f
        if zc <= 0 or (q - e) @ nrm >= 0: continue
        xc = (V @ r) / zc / th; yc = (V @ u) / zc / tv
        if abs(xc) > 1 or abs(yc) > 1: continue
        inf += 1; L0 = np.linalg.norm(V); t, h = B.ray_first(e, V / L0, T)
        if h is None or t >= L0 - 0.1 or P.piece[own[h]] in names: vis += 1
        else: k = P.part[own[h]] + ':' + P.piece[own[h]]; occ[k] = occ.get(k, 0) + 1
    return inf, vis, occ
res = []
for (nm, eye, tgt, hfov, tr), caps in cams.items():
    e = np.array(eye, float)
    f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); th = np.tan(np.radians(hfov) / 2); tv = th * 9 / 16
    C = np.array([s[0] for s in SMP['bunks']]); V = C - e; zc = V @ f                                   # cheap frustum cull on the bunk samples before any ray
    if not np.any((zc > 0) & (np.abs((V @ r) / np.maximum(zc, 1e-9)) <= th) & (np.abs((V @ u) / np.maximum(zc, 1e-9)) <= tv)): continue
    a = {'camera': nm, 'eye': eye, 'target': tgt, 'hfov': hfov, 'transforms': json.loads(tr), 'captures': sorted(caps)}
    for g, v in GROUPS.items():
        inf, vis, occ = see(e, f, r, u, th, tv, SMP[g], v); a[g] = {'samples': len(SMP[g]), 'inFrame': inf, 'visible': vis, 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:5])}
    res.append(a)
res.sort(key=lambda a: -a['bunks']['visible'])
json.dump({'samples': {g: len(v) for g, v in SMP.items()}, 'cameras': len(cams), 'inRestCabin': res}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('cameras', len(cams), 'in rest cabin', len(res), {g: len(v) for g, v in SMP.items()})
for a in res: print(a['camera'], a['eye'], a['target'], a['hfov'], {g: (a[g]['inFrame'], a[g]['visible']) for g in GROUPS}, a['bunks']['occluders'], a['captures'][:2])
