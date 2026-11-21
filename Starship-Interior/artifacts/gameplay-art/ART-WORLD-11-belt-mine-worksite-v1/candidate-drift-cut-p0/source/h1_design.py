# 砾环 drift composition (Claude): design geometry (site metres) for the two cut-face layers in the back tunnel behind gantry 000 / crane
# reuse02, plus the added work light. Faces are extruded plan polylines with a faceted cut profile (bench steps on the top edge).
#   near shoulder N: from the north tunnel wall (y ~ 95, north-wall624 / mother rock) protruding south; its +x face is the near rock edge.
#   back wall B: closes the tunnel end from the north wall, turns at T and recedes along the drift towards the south-west, leaving a dark gap.
#   lamp: ServiceLamp (WayfarerOuterArt.cpp :387 form) on the reuse00 roof.
# Usage: python h1_design.py <params.json>  -> design.npz, design.json
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PR = json.load(open(sys.argv[1]))
def prism(plan, z0, z1, top_steps=None, closed=False):
    """vertical faces along the plan polyline (front side = left of travel direction), stepped top; returns triangles + face tags"""
    T, tag = [], []
    for i in range(len(plan) - 1):
        a, b = np.array(plan[i], float), np.array(plan[i + 1], float)
        za1 = z1 if top_steps is None else top_steps[i]; zb1 = z1 if top_steps is None else top_steps[i + 1]
        A0, B0, A1, B1 = [a[0], a[1], z0], [b[0], b[1], z0], [a[0], a[1], za1], [b[0], b[1], zb1]
        T += [[A0, B0, B1], [A0, B1, A1]]; tag += ['face%d' % i] * 2
    return T, tag
def slab(plan, z0, ztop, depth, back_dir):
    """a thick cut slab: front faces along plan, a parallel back skin offset by depth along back_dir, top cap, end caps"""
    P = np.array(plan, float); Q = P + np.array(back_dir, float) * depth; T, tag = [], []
    n = len(P); zt = np.array(ztop, float)
    for i in range(n - 1):
        a, b, qa, qb = P[i], P[i + 1], Q[i], Q[i + 1]
        T += [[[a[0], a[1], z0], [b[0], b[1], z0], [b[0], b[1], zt[i + 1]]], [[a[0], a[1], z0], [b[0], b[1], zt[i + 1]], [a[0], a[1], zt[i]]]]; tag += ['front%d' % i] * 2
        T += [[[a[0], a[1], zt[i]], [b[0], b[1], zt[i + 1]], [qb[0], qb[1], zt[i + 1] + 2]], [[a[0], a[1], zt[i]], [qb[0], qb[1], zt[i + 1] + 2], [qa[0], qa[1], zt[i] + 2]]]; tag += ['top%d' % i] * 2
        T += [[[qa[0], qa[1], z0], [qb[0], qb[1], zt[i + 1] + 2], [qb[0], qb[1], z0]], [[qa[0], qa[1], z0], [qa[0], qa[1], zt[i] + 2], [qb[0], qb[1], zt[i + 1] + 2]]]; tag += ['back%d' % i] * 2
    for i, j in ((0, 0), (n - 1, n - 1)):
        a, q = P[i], Q[i]; T += [[[a[0], a[1], z0], [q[0], q[1], z0], [q[0], q[1], zt[i] + 2]], [[a[0], a[1], z0], [q[0], q[1], zt[i] + 2], [a[0], a[1], zt[i]]]]; tag += ['end%d' % i] * 2
    return T, tag
N = PR['shoulder']; Bw = PR['backwall']
TN, gN = slab(N['plan'], N['z0'], N['ztop'], N['depth'], N['backDir'])
TB, gB = slab(Bw['plan'], Bw['z0'], Bw['ztop'], Bw['depth'], Bw['backDir'])
TF, gF = [], []
if PR.get('floor'):
    fl = PR['floor']; F = np.array([[c[0], c[1], fl['z']] for c in fl['corners']], float); TF = [[F[0], F[1], F[2]], [F[0], F[2], F[3]]]; gF = ['floor'] * 2
T = np.array(TN + TB + TF, float); tags = ['N:' + t for t in gN] + ['B:' + t for t in gB] + ['F:' + t for t in gF]
np.savez(os.path.join(HERE, 'design.npz'), T=T, tags=np.array(tags))
json.dump(dict(params=PR, triangles=len(T)), open(os.path.join(HERE, 'design.json'), 'w'), indent=1); print('design tris', len(T))
