# ART-SHIP-C03 candidate-p18-hull-nozzles (Claude, MAIN511): the single geometry definition of the rebuilt hull pieces. UE cm, numpy.
# Everything stays inside the old piece envelopes and the old silhouette; outline vertices of the tail and nose caps and the exit-plane outer vertices
# of the nozzles are the source positions. Loft pieces (coat / dark / insulation) are NOT changed in this batch (see README).
# - nozzle_left / right: exit plane outer radius 56 kept (same 16 vertex angles); 10 cm exit lip (inner radius 46), inner bell to a 29 cm throat ring,
#   24 cm throat, recessed core disc at X -1646 (distinct polygon group, slot mat_0003, no emission); two 1.2 cm grooves on the drum.
# - nozzle_lip_*: mounting collar inside the old ring (r <= 68, X -1612..-1590): front face, 4 cm chamfer, gimbal groove.
# - aux_exhaust: same outer drum, 5 cm exit lip, inner throat recessed to X -1630, core disc.
# - tail_cap: the same 18-corner outline at X -1600 with four 4 cm deep service recesses kept clear of the collars and the aux exhaust (no protrusion).
# - nose_cap: same outline, 5 cm bevel band to an inner plate 3 cm back (X 1197).
import math
import numpy as np
import p18_common as C
E = 1e-9
S = C.load()
def piece_faces(name): return [f for f in range(len(S['ends'])) if S['piece'][f] == name]
def poly(f): return C.UE(S['V'][S['corner'][S['starts'][f]:S['ends'][f] + 1]])
def orient(Q, want):
    a = np.zeros(3)
    for i in range(len(Q)): a += np.cross(Q[i], Q[(i + 1) % len(Q)])
    return Q if np.dot(a, want) > 0 else Q[::-1]
def F(piece, part, uvsrc, Q, want, N=None):
    Q = [list(map(float, q)) for q in Q]; Qo = orient(Q, want)
    if N is None:
        a = np.zeros(3)
        for i in range(len(Qo)): a += np.cross(Qo[i], Qo[(i + 1) % len(Qo)])
        N = [list(map(float, a / np.linalg.norm(a)))] * len(Qo)
    elif Qo is not Q: N = N[::-1]
    return {'piece': piece, 'part': part, 'uvsrc': uvsrc, 'P': Qo, 'N': [list(map(float, n)) for n in N]}
# ------------------------------------------------------------------ surfaces of revolution about an X-parallel axis
def axis_of(name):
    """centre (y, z) and the sorted vertex angles of a source drum, from its front cap (the face facing -X at the smallest X)"""
    caps = [f for f in piece_faces(name) if len(poly(f)) > 4]; cap = min(caps, key=lambda f: poly(f)[:, 0].mean()); P = poly(cap)
    cy, cz = P[:, 1].mean(), P[:, 2].mean(); ang = sorted(math.atan2(p[2] - cz, p[1] - cy) for p in P); r = float(np.mean(np.hypot(P[:, 1] - cy, P[:, 2] - cz)))
    return cy, cz, ang, r, cap
def revolve(piece, cy, cz, ang, section, edges):
    """section: closed (X, r) polygon of the solid; edges: {i: (part, uvsrc)} for the edges to emit (others are hidden / on the axis)."""
    n = len(section); area = sum(section[i][0] * section[(i + 1) % n][1] - section[(i + 1) % n][0] * section[i][1] for i in range(n)) / 2; ccw = area > 0
    pt = lambda X, r, a: [X, cy + r * math.cos(a), cz + r * math.sin(a)]; out = []; m = len(ang)
    for i, (part, uvsrc) in edges.items():
        (x1, r1), (x2, r2) = section[i], section[(i + 1) % n]; dx, dr = x2 - x1, r2 - r1; L = math.hypot(dx, dr)
        nX, nr = (dr / L, -dx / L) if ccw else (-dr / L, dx / L)                       # outward normal of the section edge
        if (r1 < E or r2 < E) and abs(dx) < E:                                           # disc on the axis: one polygon
            rr = max(r1, r2); out.append(F(piece, part, uvsrc, [pt(x1, rr, a) for a in ang], [nX, 0, 0])); continue
        flat_ = abs(dx) < E
        for k in range(m):
            a, b = ang[k], ang[(k + 1) % m]; b = b + 2 * math.pi if b < a else b; mid = (a + b) / 2
            Q = [pt(x1, r1, a), pt(x2, r2, a), pt(x2, r2, b), pt(x1, r1, b)]
            Nc = [[nX, 0, 0]] * 4 if flat_ else [[nX, nr * math.cos(t), nr * math.sin(t)] for t in (a, a, b, b)]
            out.append(F(piece, part, uvsrc, Q, [nX, nr * math.cos(mid), nr * math.sin(mid)], Nc))
    return out
def snap(faces, src, tol=1e-3):
    for f in faces:
        for q in f['P']:
            d = np.linalg.norm(src - np.array(q), axis=1); k = int(d.argmin())
            if d[k] < tol: q[:] = list(map(float, src[k]))
    return faces
def nozzle(name, lipname):
    cy, cz, ang, r, cap = axis_of(name); assert abs(r - 56) < 0.05, r
    sec = [(-1685, 56), (-1663, 56), (-1663, 54.8), (-1660, 54.8), (-1660, 56), (-1640, 56), (-1640, 54.8), (-1637, 54.8), (-1637, 56), (-1611, 56), (-1611, 0), (-1646, 0), (-1646, 24), (-1652, 24), (-1652, 29), (-1685, 46)]
    ed = {0: ('drum', 'side'), 1: ('groove', 'side'), 2: ('groove', 'side'), 3: ('groove', 'side'), 4: ('drum', 'side'), 5: ('groove', 'side'), 6: ('groove', 'side'), 7: ('groove', 'side'), 8: ('drum', 'side'),
          11: ('core', 'front'), 12: ('throat', 'front'), 13: ('throat_ring', 'front'), 14: ('bell', 'front'), 15: ('exit_lip', 'front')}
    out = snap(revolve(name, cy, cz, ang, sec, ed), poly(cap))                        # exit-plane outer ring = the source vertices, bit for bit
    lsec = [(-1612, 56), (-1612, 64), (-1608, 68), (-1605, 68), (-1605, 66.5), (-1603, 66.5), (-1603, 68), (-1599, 68), (-1599, 56)]
    out += revolve(lipname, cy, cz, ang, lsec, {0: ('collar_face', 'front'), 1: ('collar_chamfer', 'front'), 2: ('collar', 'side'), 3: ('gimbal_groove', 'side'), 4: ('gimbal_groove', 'side'), 5: ('gimbal_groove', 'side'), 6: ('collar', 'side')})
    return out, {'centreYZ': [round(cy, 4), round(cz, 4)], 'exitX': -1685, 'outerRadius': 56, 'exitLipInnerRadius': 46, 'bell': {'from': [-1685, 46], 'to': [-1652, 29]}, 'throatRing': [29, 24], 'throatRadius': 24,
                 'coreDiscX': -1646, 'coreDepthBehindExitCm': 39, 'grooves': [[-1663, -1660], [-1640, -1637]], 'grooveRadius': 54.8, 'collar': {'X': [-1612, -1599], 'outerRadius': 68, 'chamfer': [[-1612, 64], [-1608, 68]], 'gimbalGroove': [[-1605, -1603], 66.5]}}
def aux():
    cy, cz, ang, r, cap = axis_of('aux_exhaust'); R = r
    sec = [(-1645, R - 5), (-1645, R), (-1596, R), (-1596, 0), (-1630, 0), (-1630, R - 5)]
    return snap(revolve('aux_exhaust', cy, cz, ang, sec, {0: ('exit_lip', 'front'), 1: ('drum', 'side'), 4: ('core', 'front'), 5: ('throat', 'front')}), poly(cap)), {'centreYZ': [round(cy, 4), round(cz, 4)], 'radius': round(R, 4), 'lipInnerRadius': round(R - 5, 4), 'coreDiscX': -1630}
# ------------------------------------------------------------------ polygon with holes -> triangles (ear clipping with hole bridges)
def tri_with_holes(outer, holes):
    area = lambda P: sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2
    O = [tuple(p) for p in outer]; O = O if area(O) > 0 else O[::-1]
    for H in sorted(holes, key=lambda H: -max(p[0] for p in H)):
        H = [tuple(p) for p in H]; H = H if area(H) < 0 else H[::-1]; mi = max(range(len(H)), key=lambda i: (H[i][0], -H[i][1])); M = H[mi]
        best = None                                                                    # nearest outer edge hit by the +x ray from M; bridge to a visible vertex
        for i in range(len(O)):
            a, b = O[i], O[(i + 1) % len(O)]
            if (a[1] - M[1]) * (b[1] - M[1]) > 0 or a[1] == b[1]: continue
            x = a[0] + (M[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x >= M[0] and (best is None or x < best[0]): best = (x, i)
        x, i = best; cand = i if O[i][0] > O[(i + 1) % len(O)][0] else (i + 1) % len(O); I = (x, M[1]); P = O[cand]
        def inside(p, a, b, c):
            d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0]); return d(a, b, p) >= 0 and d(b, c, p) >= 0 and d(c, a, p) >= 0
        for j, q in enumerate(O):                                                       # a reflex vertex inside (M, I, P) with the smallest angle wins
            if q in (P, I) or q == M: continue
            if inside(q, M, I, P) or inside(q, M, P, I):
                if abs(math.atan2(q[1] - M[1], q[0] - M[0])) < abs(math.atan2(P[1] - M[1], P[0] - M[0])): P, cand = q, j
        O = O[:cand + 1] + H[mi:] + H[:mi + 1] + [O[cand]] + O[cand + 1:]
    idx = list(range(len(O))); T = []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3 and guard < 100000:
        guard += 1; done = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = O[i0], O[i1], O[i2]
            if cross(a, b, c) <= 1e-9: continue
            if any(O[j] not in (a, b, c) and cross(a, b, O[j]) >= -1e-9 and cross(b, c, O[j]) >= -1e-9 and cross(c, a, O[j]) >= -1e-9 for j in idx if j not in (i0, i1, i2)): continue
            T.append((a, b, c)); idx.pop(k); done = True; break
        assert done, 'ear clipping stuck'
    T.append(tuple(O[j] for j in idx)); return T
PANELS = [(-240, 240, 185, 262), (-240, 240, -26, 6), (70, 290, 20, 150), (-290, -70, 20, 150)]; RECESS = 4.0
def tail():
    f = piece_faces('tail_cap'); assert len(f) == 1; P = poly(f[0]); X0 = float(P[0, 0]); assert np.allclose(P[:, 0], X0)
    out2 = [(p[1], p[2]) for p in P]; holes = [[(y0, z0), (y1, z0), (y1, z1), (y0, z1)] for y0, y1, z0, z1 in PANELS]; out = []
    for t in tri_with_holes(out2, holes): out.append(F('tail_cap', 'plate', 'plane', [[X0, y, z] for y, z in t], [-1, 0, 0]))
    for k, (y0, y1, z0, z1) in enumerate(PANELS):
        Xr = X0 + RECESS; out.append(F('tail_cap', 'recess_%d' % k, 'plane', [[Xr, y0, z0], [Xr, y1, z0], [Xr, y1, z1], [Xr, y0, z1]], [-1, 0, 0]))
        for (ya, za), (yb, zb), want in (((y0, z0), (y1, z0), [0, 0, 1]), ((y1, z0), (y1, z1), [0, -1, 0]), ((y1, z1), (y0, z1), [0, 0, -1]), ((y0, z1), (y0, z0), [0, 1, 0])):
            out.append(F('tail_cap', 'recess_%d' % k, 'plane', [[X0, ya, za], [X0, yb, zb], [Xr, yb, zb], [Xr, ya, za]], want))
    return out, {'X': X0, 'panelsYZ': PANELS, 'recessCm': RECESS, 'outlineCorners': len(P)}
NOSE_INSET, NOSE_BACK = 5.0, 3.0
def nose():
    f = piece_faces('nose_cap'); assert len(f) == 1; P = poly(f[0]); X0 = float(P[0, 0]); Q = [(p[1], p[2]) for p in P]; n = len(Q)
    ar = sum(Q[i][0] * Q[(i + 1) % n][1] - Q[(i + 1) % n][0] * Q[i][1] for i in range(n)) / 2; sgn = 1 if ar > 0 else -1
    lines = []
    for i in range(n):
        a, b = np.array(Q[i]), np.array(Q[(i + 1) % n]); t = (b - a) / np.linalg.norm(b - a); nin = sgn * np.array([-t[1], t[0]]); lines.append((a + NOSE_INSET * nin, t))
    I = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]; den = t1[0] * t2[1] - t1[1] * t2[0]
        if abs(den) < 1e-9: I.append(tuple(p2 + t2 * np.dot(np.array(Q[i]) - p2, t2)))
        else: s = ((p2 - p1)[0] * t2[1] - (p2 - p1)[1] * t2[0]) / den; I.append(tuple(p1 + s * t1))
    Xi = X0 - NOSE_BACK; out = []
    for i in range(n):
        a, b, c, d = Q[i], Q[(i + 1) % n], I[(i + 1) % n], I[i]; out.append(F('nose_cap', 'bevel', 'plane', [[X0, *a], [X0, *b], [Xi, *c], [Xi, *d]], [1, 0, 0] if True else None))
    col = [i for i in range(n) if abs((Q[i - 1][0] - Q[i][0]) * (Q[(i + 1) % n][1] - Q[i][1]) - (Q[i - 1][1] - Q[i][1]) * (Q[(i + 1) % n][0] - Q[i][0])) < 1e-6]
    c0 = col[0] if col else 0                                                          # fan from the collinear bottom vertex: no zero-area triangle
    for k in range(1, n - 1):
        i, j = (c0 + k) % n, (c0 + k + 1) % n; out.append(F('nose_cap', 'plate', 'plane', [[Xi, *I[c0]], [Xi, *I[i]], [Xi, *I[j]]], [1, 0, 0]))
    return out, {'X': X0, 'bevelInsetCm': NOSE_INSET, 'plateX': Xi, 'outlineCorners': n}
def build():
    faces, data = [], {}
    for side, (nm, lp) in (('left', ('nozzle_left', 'nozzle_lip_left')), ('right', ('nozzle_right', 'nozzle_lip_right'))):
        fs, d = nozzle(nm, lp); faces += fs; data['nozzle_' + side] = d
    for key, fn in (('aux_exhaust', aux), ('tail_cap', tail), ('nose_cap', nose)):
        fs, d = fn(); faces += fs; data[key] = d
    return faces, data
if __name__ == '__main__':
    import collections
    fs, d = build(); print(len(fs), 'faces', sum(len(f['P']) - 2 for f in fs), 'tris', dict(collections.Counter(f['piece'] for f in fs))); print(d)
