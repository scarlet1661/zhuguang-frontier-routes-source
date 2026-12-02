# TL26 prep cold store study (Claude): which existing client cameras see the cold store door. Collects every camera of the TL26 inspection plans whose
# Shipping capture exists, then samples the door front (prep_cold_door, y 478) on a 1 cm grid in the current cumulative pieces (wash drain A = 0cf67e37 + the rest
# of the ship as authored): a sample counts when it is inside the frame and the first hit from the eye is a cold store piece.
# Usage: python -B c1_cold_cams.py <pieces.npz> <out json>
import sys, os, json, glob
import numpy as np
sys.dont_write_bytecode = True
import b2_kit as B
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
P = B.Pieces(sys.argv[1]); T, own = P.tris(np.ones(len(P.n), bool))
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
cold = np.array([s.startswith('prep_cold') for s in P.piece]); door = P.piece == 'prep_cold_door'
xs = np.arange(414.0, 468.01, 2.0); zs = np.arange(12.0, 197.01, 2.0); S = np.array([[x, 477.99, z] for z in zs for x in xs])
cand = T[:, :, 1].min(1) < 700                                                              # all of the ship forward of y 700 (cheap cull is not needed for accuracy)
res = []
for (nm, eye, tgt, hfov, tr), caps in cams.items():
    if tr != '{}': continue
    e = np.array(eye, float); f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    th = np.tan(np.radians(hfov) / 2); tv = th * 9 / 16
    V = S - e; zc = V @ f; xc = (V @ r) / np.maximum(zc, 1e-9) / th; yc = (V @ u) / np.maximum(zc, 1e-9) / tv
    inside = (zc > 0) & (np.abs(xc) <= 1) & (np.abs(yc) <= 1) & (V[:, 1] > 0)               # door faces -Y: the eye must be on its -Y side
    if not inside.any(): res.append({'camera': nm, 'eye': eye, 'target': tgt, 'hfov': hfov, 'inFrame': 0, 'visible': 0, 'captures': sorted(caps)}); continue
    Tc = T[cand]; oc = own[cand]; vis = 0; occ = {}
    for k in np.flatnonzero(inside):
        d = S[k] - e; L0 = np.linalg.norm(d); t, h = B.ray_first(e, d / L0, Tc)
        if h is not None and (cold[oc[h]] or t >= L0 - 0.05): vis += 1
        elif h is not None: nmh = P.part[oc[h]] + ':' + P.piece[oc[h]]; occ[nmh] = occ.get(nmh, 0) + 1
    px = (np.abs(xc[inside]).max() - np.abs(xc[inside]).min())
    res.append({'camera': nm, 'eye': eye, 'target': tgt, 'hfov': hfov, 'samples': len(S), 'inFrame': int(inside.sum()), 'visible': vis, 'visibleFraction': round(vis / len(S), 3),
                'occluders': dict(sorted(occ.items(), key=lambda a: -a[1])[:6]), 'frameX': [round(float(xc[inside].min()), 2), round(float(xc[inside].max()), 2)],
                'frameY': [round(float(yc[inside].min()), 2), round(float(yc[inside].max()), 2)], 'distanceCm': round(float(np.linalg.norm(np.array([441, 478, 104.5]) - e)), 1), 'captures': sorted(caps)})
res.sort(key=lambda a: -a['visible'])
json.dump(res, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('cameras', len(cams))
for a in res[:15]: print(a['camera'], a['eye'], a['hfov'], 'inFrame', a['inFrame'], 'vis', a['visible'], a.get('frameX'), a.get('frameY'), a.get('distanceCm'), a.get('occluders'), a['captures'][:2])
