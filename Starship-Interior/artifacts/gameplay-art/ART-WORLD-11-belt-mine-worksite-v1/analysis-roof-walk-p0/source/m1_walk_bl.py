# MAIN698 (Claude): walk surface between the MAIN691 ladder top (goosenecks on the belt_mine/011 roof) and the MAIN641 bridge ramp (bridge637).
# Samples a 2 cm grid over x 74..81, y -92..-85 (site metres): walking surface (011 roof or bridge 'walk' faces), the lowest thing above it
# (head clearance), and what it is. Writes grid npz for the path / section script.
# Usage: blender -b -P m1_walk_bl.py -- <site.npz> <bridge.obj> <ladder.obj> <out.npz>
import sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, BOBJ, LOBJ, OUT = A[:4]
def objtris(p):
    V = []; F = []; G = []; g = None
    for l in open(p, encoding='ascii'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': V.append([float(x) for x in t[1:4]])
        elif t[0] == 'g': g = t[1]
        elif t[0] == 'f': F.append([int(x) - 1 for x in t[1:4]]); G.append(g)
    return np.array(V)[np.array(F)], np.array(G)
S = np.load(NPZ); ROOF = S['011'].astype(float); BR, BG = objtris(BOBJ); LA, LG = objtris(LOBJ)
mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
OTHERS = np.concatenate([S[k].astype(float) for k in S.keys() if k not in ('011', 'foundation574/rock00') and S[k].reshape(-1, 3)[:, 2].max() > 20])
WALK = BR[BG == 'walk']; OBST = np.concatenate([BR[BG != 'walk'], LA, OTHERS]) if len(OTHERS) else np.concatenate([BR[BG != 'walk'], LA])
b_roof, b_walk, b_obst, b_bridge_all = mk(ROOF), mk(WALK), mk(OBST), mk(BR)
x = np.arange(74.0, 81.0001, 0.02); y = np.arange(-92.0, -84.9999, 0.02); NX, NY = len(x), len(y)
SURF = np.full((NY, NX), np.nan); KIND = np.zeros((NY, NX), np.int8)        # 1 roof, 2 bridge walk
HEAD = np.full((NY, NX), np.inf); HKIND = np.zeros((NY, NX), np.int8)       # lowest obstacle bottom above the surface: 1 bridge part, 2 ladder, 3 roof (overhang), 4 other
DN = Vector((0, 0, -1)); UP = Vector((0, 0, 1)); nl = len(BR[BG != 'walk']); nla = len(LA)
for j in range(NY):
    for i in range(NX):
        o = Vector((x[i], y[j], 40.0)); hr = b_roof.ray_cast(o, DN, 60.0); hw = b_walk.ray_cast(o, DN, 60.0)
        zr = hr[0][2] if hr[0] is not None else None; zw = hw[0][2] if hw[0] is not None else None
        if zw is not None and (zr is None or zw >= zr - 0.005): SURF[j, i] = zw; KIND[j, i] = 2
        elif zr is not None: SURF[j, i] = zr; KIND[j, i] = 1
        else: continue
        s = Vector((x[i], y[j], SURF[j, i] + 0.03)); h = b_obst.ray_cast(s, UP, 3.0)
        if h[0] is not None: HEAD[j, i] = h[0][2] - SURF[j, i]; HKIND[j, i] = 1 if h[2] < nl else (2 if h[2] < nl + nla else 4)
        h2 = b_roof.ray_cast(s, UP, 3.0)
        if h2[0] is not None and h2[0][2] - SURF[j, i] < HEAD[j, i]: HEAD[j, i] = h2[0][2] - SURF[j, i]; HKIND[j, i] = 3
        if KIND[j, i] == 1:                                                           # bridge walk overhead of the roof (deck / ramp underside)
            h3 = b_walk.ray_cast(s, UP, 3.0)
            if h3[0] is not None and h3[0][2] - SURF[j, i] < HEAD[j, i]: HEAD[j, i] = h3[0][2] - SURF[j, i]; HKIND[j, i] = 1
np.savez_compressed(OUT, x=x, y=y, surf=SURF, kind=KIND, head=HEAD, hkind=HKIND)
print('WALK_OK', NX, NY, int((KIND == 1).sum()), int((KIND == 2).sum()), int(np.isfinite(HEAD).sum()))
