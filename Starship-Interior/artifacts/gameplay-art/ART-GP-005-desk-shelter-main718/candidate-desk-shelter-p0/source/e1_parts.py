# Qinghe service desk (Claude): added parts in the DESK frame (UE component cm; service face = -X; base z 0). Closed boxes, each face tagged with
# its material slot. Slots (installed order): 0 DeskBody, 1 DeskTrim, 2 DeskScreen, 3 Nameplate, 4 RailYellow, 5 LampTeal, 6 ServiceTeal.
#   canopy : thick rain cover over the desk, long overhang towards the service side; top / bottom / back in DeskBody, edges in DeskTrim
#   post   : one-side support at the canopy's service-side corner on the -Y side, RailYellow
#   counter: service ledge on the -X face below the screen, ServiceTeal top, DeskTrim edges
# Usage: python e1_parts.py <params.json> <out npz>
import sys, json
sys.dont_write_bytecode = True
import numpy as np
PR = json.load(open(sys.argv[1]))
def box(lo, hi, slots):
    """slots: dict face-> slot for faces +x -x +y -y +z -z; returns triangles (outward, CCW seen from outside in a right-handed sense) + slot + normals"""
    x0, y0, z0 = lo; x1, y1, z1 = hi
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    idx = lambda x, y, z: x * 4 + y * 2 + z
    quads = {'+x': [idx(1, 0, 0), idx(1, 1, 0), idx(1, 1, 1), idx(1, 0, 1)], '-x': [idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0)],
             '+y': [idx(0, 1, 0), idx(0, 1, 1), idx(1, 1, 1), idx(1, 1, 0)], '-y': [idx(0, 0, 0), idx(1, 0, 0), idx(1, 0, 1), idx(0, 0, 1)],
             '+z': [idx(0, 0, 1), idx(1, 0, 1), idx(1, 1, 1), idx(0, 1, 1)], '-z': [idx(0, 0, 0), idx(0, 1, 0), idx(1, 1, 0), idx(1, 0, 0)]}
    nrm = {'+x': [1, 0, 0], '-x': [-1, 0, 0], '+y': [0, 1, 0], '-y': [0, -1, 0], '+z': [0, 0, 1], '-z': [0, 0, -1]}
    T, S, N = [], [], []
    for k, q in quads.items():
        a, b, c, d = v[q]
        for tri in ((a, b, c), (a, c, d)):
            t = np.array(tri); n = np.cross(t[1] - t[0], t[2] - t[0])
            if n @ np.array(nrm[k]) < 0: t = t[[0, 2, 1]]
            T.append(t); S.append(slots.get(k, slots['default'])); N.append(nrm[k])
    return T, S, N
parts = []
c = PR['canopy']; parts.append(('canopy', box(c['lo'], c['hi'], {'default': 0, '+x': 1, '-x': 1, '+y': 1, '-y': 1})))
if 'riser' in PR: q = PR['riser']; parts.append(('riser', box(q['lo'], q['hi'], {'default': 0})))     # canopy carried by the desk's back
p = PR['post']; parts.append(('post', box(p['lo'], p['hi'], {'default': 4})))
k = PR['counter']; parts.append(('counter', box(k['lo'], k['hi'], {'default': 1, '+z': 6})))
T, S, N, G = [], [], [], []
for name, (t, s, n) in parts: T += t; S += s; N += n; G += [name] * len(t)
np.savez(sys.argv[2], T=np.array(T), S=np.array(S), N=np.array(N, float), G=np.array(G)); print('parts', {n: G.count(n) for n in set(G)}, 'tris', len(T))
