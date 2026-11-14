# ART-SHIP-C03 candidate-p17-cockpit-detail (Claude, MAIN510): the single geometry definition of the six rebuilt cockpit pieces. UE cm, pure numpy.
# - instrument_console: one shell, profile in X-Z (toe space, vertical fascia, sloped upper fascia, flat deck) extruded across Y, set back 1.5 cm between
#   two 4 cm metal end caps that keep the full profile; no bottom face (it stands on the flight deck). Inside the old box X 906..930, Y +-130, Z 100..162.
# - instrument_*_plane_support: a foot / spine / yoke per screen, all behind the screen plane (the main screen's foot sits under it on the console deck);
#   spine section 6 x 3 cm, yoke 30 x 4 cm, ends embedded 0.5 cm in the console or in the screen box (never in front of the screen face).
# - pilot_seat_base / pilot_seat_back: floor plate with four anchor pockets, pedestal, cushion pan with edge steps, back, neck post, narrower headrest;
#   one union solid, inside the old seat boxes. Seat pan top stays Z 145.
import math
import numpy as np
E = 1e-6
def flat(P):
    n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])); n = n / np.linalg.norm(n); return [list(map(float, n))] * len(P)
def orient(Q, want):
    n = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0])); return Q if np.dot(n, want) > 0 else Q[::-1]
def face(piece, part, role, Q, want): Q = [list(map(float, q)) for q in orient(Q, want)]; return {'piece': piece, 'part': part, 'role': role, 'P': Q, 'N': flat(Q)}
# ------------------------------------------------------------------ console shell
FULL = [(912, 100), (930, 100), (930, 112), (930, 162), (916, 162), (912, 155.6), (906, 146), (906, 112), (912, 112)]   # X, Z; counter-clockwise
INSET = 1.5; CAP = 4.0; YE = 130.0
FIXED = {0, 1, 2}                                                                    # edges 0 (bottom), 1, 2 (rear) stay on the old box faces
def offset_profile(Pf, d):
    n = len(Pf); lines = []
    for i in range(n):
        a, b = np.array(Pf[i], float), np.array(Pf[(i + 1) % n], float); t = (b - a) / np.linalg.norm(b - a); nin = np.array([-t[1], t[0]])   # left normal = inward (CCW)
        lines.append((a + (0 if i in FIXED else d) * nin, t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        den = t1[0] * t2[1] - t1[1] * t2[0]
        if abs(den) < 1e-9: out.append(tuple(p2 + t2 * np.dot(np.array(Pf[i], float) - p2, t2)))   # collinear split vertex: its foot on the offset line
        else: s = ((p2 - p1)[0] * t2[1] - (p2 - p1)[1] * t2[0]) / den; out.append(tuple(p1 + s * t1))
    return out
INNER = offset_profile(FULL, INSET)
def zsurf(x):
    """height of the inset console top at X (fascia / slope / deck), used to embed the side spines"""
    pts = INNER[3:7]                                                                  # (930, top) .. (fascia top)
    xs = [p[0] for p in pts]; zs = [p[1] for p in pts]; order = np.argsort(xs); return float(np.interp(x, np.array(xs)[order], np.array(zs)[order]))
ROLE_EDGE = {0: None, 1: 'riser', 2: 'riser', 3: 'riser', 4: 'riser', 5: 'riser', 6: 'riser', 7: 'pad', 8: 'pad'}   # edge i = FULL[i] -> FULL[i+1]; 7 toe ceiling, 8 toe back
SPLIT = [[0, 1, 2, 8], [8, 2, 3, 4, 5], [7, 8, 5, 6]]                               # convex pieces of the end polygon sharing full edges (no T-junction)
def console():
    pc, F = 'instrument_console', []; n = len(FULL)
    X = lambda p, y: [p[0], y, p[1]]
    for i in range(n):                                                                # body side faces (inset profile), Y -126..126
        if ROLE_EDGE[i] is None: continue
        a, b = INNER[i], INNER[(i + 1) % n]; mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); t = np.subtract(b, a); nout = np.array([t[1], 0, -t[0]])
        F.append(face(pc, 'shell', ROLE_EDGE[i], [X(a, -YE + CAP), X(b, -YE + CAP), X(b, YE - CAP), X(a, YE - CAP)], nout))
    for sgn in (1, -1):                                                               # end caps (full profile), metal
        y0, y1 = sgn * (YE - CAP), sgn * YE; part = 'end_cap_%s' % ('starboard' if sgn > 0 else 'port')
        for i in range(n):
            if ROLE_EDGE[i] is None: continue
            a, b = FULL[i], FULL[(i + 1) % n]; t = np.subtract(b, a); nout = np.array([t[1], 0, -t[0]])
            F.append(face(pc, part, 'metal', [X(a, y0), X(b, y0), X(b, y1), X(a, y1)], nout))
        for idx in SPLIT: F.append(face(pc, part, 'metal', [X(FULL[k], y1) for k in idx], [0, sgn, 0]))
        for i in range(n):                                                            # ring between the cap and the set-back body
            a, b, c, d = FULL[i], FULL[(i + 1) % n], INNER[(i + 1) % n], INNER[i]
            Q = [X(a, y0), X(b, y0), X(c, y0), X(d, y0)]; ar = np.linalg.norm(np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0]))) + np.linalg.norm(np.cross(np.subtract(Q[2], Q[0]), np.subtract(Q[3], Q[0])))
            if ar < 1e-6 or ROLE_EDGE[i] is None: continue
            F.append(face(pc, part, 'metal', Q, [0, -sgn, 0]))
    return F
# ------------------------------------------------------------------ oriented boxes (supports)
def obox(piece, part, role, c, ax, half, skip=()):
    """box centred at c with orthonormal axes ax (3 x 3 rows) and half sizes; skip = list of (axis, sign) faces not emitted"""
    c = np.array(c, float); ax = np.array(ax, float); h = np.array(half, float); F = []
    for k in range(3):
        for s in (1, -1):
            if (k, s) in skip: continue
            u, v = [j for j in range(3) if j != k]; o = c + s * h[k] * ax[k]
            Q = [o + a * h[u] * ax[u] + b * h[v] * ax[v] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F.append(face(piece, part, role, Q, s * ax[k]))
    return F
def box_from(lo, hi): return [(np.add(lo, hi) / 2).tolist(), np.eye(3).tolist(), (np.subtract(hi, lo) / 2).tolist()]
SIDE = {1: ((904.9117, -84.9531, 200.0), (-0.882948, 0.469472, 0.0)), 2: ((904.9117, 84.9531, 200.0), (-0.882948, -0.469472, 0.0))}
def supports():
    F = []; p0 = 'instrument_0_plane_support'
    for part, lo, hi in (('foot', (926, -5, 160), (932, 5, 163)), ('spine', (929.5, -3, 162.5), (932.5, 3, 206)), ('yoke', (929.6, -15, 196), (932.6, 15, 200))):
        c, ax, h = box_from(lo, hi); F += obox(p0, part, 'metal', c, ax, h)
    for k, (c, n) in SIDE.items():
        pc = 'instrument_%d_plane_support' % k; c = np.array(c); n = np.array(n); u = np.cross([0, 0, 1.0], n); z = np.array([0, 0, 1.0]); ax = [u, n, z]
        # spine: 6 (u) x 3 (n) behind the screen at n -6..-9, from inside the console top to Z 206
        pts = [c + a * 3 * u + b * n for a in (-1, 1) for b in (-6, -9)]; zb = min(zsurf(p[0]) for p in pts) - 0.5; zt = 206.0
        F += obox(pc, 'spine', 'metal', (c + -7.5 * n)[:2].tolist() + [(zb + zt) / 2], ax, [3, 1.5, (zt - zb) / 2])
        # yoke: 30 (u) x 4 (z), from 0.5 cm inside the screen box back (n -2.6) to the spine (n -6.6)
        F += obox(pc, 'yoke', 'metal', (c + -4.6 * n)[:2].tolist() + [198.0], ax, [15, 2.0, 2.0])
    return F
# ------------------------------------------------------------------ seat: union solid on a cell grid
def voxel(grids, label, role):
    G = [np.array(sorted(set(float(v) for v in g))) for g in grids]; Nn = [len(g) - 1 for g in G]; mid = [(g[1:] + g[:-1]) / 2 for g in G]
    L = np.zeros(Nn, int)
    for i in range(Nn[0]):
        for j in range(Nn[1]):
            for k in range(Nn[2]): L[i, j, k] = label(mid[0][i], mid[1][j], mid[2][k])
    out = []
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        for s in range(Nn[ax] + 1):
            for sign in (1, -1):
                ins = s - 1 if sign > 0 else s; oth = s if sign > 0 else s - 1
                if ins < 0 or ins >= Nn[ax]: continue
                A = np.take(L, ins, axis=ax); B = np.take(L, oth, axis=ax) if 0 <= oth < Nn[ax] else np.zeros_like(A); K = np.full(A.shape, None, object)
                for a in range(Nn[u]):
                    for b in range(Nn[v]):
                        if A[a, b] and not B[a, b]:
                            c = [0.0] * 3; c[ax] = G[ax][s]; c[u] = mid[u][a]; c[v] = mid[v][b]; K[a, b] = (int(A[a, b]), role(int(A[a, b]), ax, sign, c))
                done = np.zeros(A.shape, bool)
                for a0 in range(Nn[u]):
                    for b0 in range(Nn[v]):
                        if K[a0, b0] is None or done[a0, b0]: continue
                        key = K[a0, b0]; a1 = a0
                        while a1 + 1 < Nn[u] and not done[a1 + 1, b0] and K[a1 + 1, b0] == key: a1 += 1
                        b1 = b0
                        while b1 + 1 < Nn[v] and all(not done[a, b1 + 1] and K[a, b1 + 1] == key for a in range(a0, a1 + 1)): b1 += 1
                        done[a0:a1 + 1, b0:b1 + 1] = True
                        if key[1] is None: continue
                        P = []
                        for ua, vb in ((a0, b0), (a1 + 1, b0), (a1 + 1, b1 + 1), (a0, b1 + 1)):
                            q = [0.0] * 3; q[ax] = G[ax][s]; q[u] = G[u][ua]; q[v] = G[v][vb]; P.append(q)
                        n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])); out.append((key[0], key[1], P if n[ax] * sign > 0 else P[::-1]))
    return out
POCK = [(sx, sy) for sx in ((814, 818), (852, 856)) for sy in ((-20, -16), (16, 20))]
def seat_label(x, y, z):
    if 812 < x < 858 and -22 < y < 22 and 100 < z < 102:                              # floor plate with four anchor pockets (1 cm deep)
        return 0 if (z > 101 and any(a < x < b and c < y < d for (a, b), (c, d) in POCK)) else 1
    if 818 < x < 852 and -16 < y < 16 and 102 < z < 124: return 1                    # pedestal
    if 800 < x < 860 and -30 < y < 30 and 124 < z < 145:                              # cushion pan: top Z 145, 2 cm edge step along both sides
        return 0 if (z > 141 and abs(y) > 28) else 1
    if 792 < x < 800 and -30 < y < 30 and 124 < z < 204: return 2                    # back
    if 794 < x < 798 and -6 < y < 6 and 204 < z < 206: return 2                      # neck post
    if 792 < x < 800 and -18 < y < 18 and 206 < z < 215: return 2                    # headrest
    return 0
def seat_role(lab, ax, sign, c):
    x, y, z = c
    if ax == 2 and sign < 0 and abs(z - 100) < E: return None                          # stands on the flight deck: no bottom face
    if z < 102 + E and 812 - E < x < 858 + E: return 'pad' if (z > 101 - E and any(a - E < x < b + E and cc - E < y < d + E for (a, b), (cc, d) in POCK)) else 'metal'
    if 818 - E < x < 852 + E and z < 124 + E and abs(y) < 16 + E and not (ax == 2 and abs(z - 124) < E): return 'deck'
    if 794 - E < x < 798 + E and 204 - E < z < 206 + E: return 'metal'
    if z > 141 - E and abs(y) > 28 - E and lab == 1: return 'metal'                  # cushion edge step: metal frame line
    return 'seat'
SEAT_GRID = ([792, 794, 798, 800, 812, 814, 818, 852, 856, 858, 860], [-30, -28, -22, -20, -18, -16, -6, 6, 16, 18, 20, 22, 28, 30], [100, 101, 102, 124, 141, 145, 204, 206, 215])
def seat():
    return [{'piece': 'pilot_seat_base' if lab == 1 else 'pilot_seat_back', 'part': 'shell', 'role': role, 'P': Q, 'N': flat(Q)} for lab, role, Q in voxel(SEAT_GRID, seat_label, seat_role)]
def build(): return {'SM_C03_Interior': console() + supports() + seat()}
if __name__ == '__main__':
    import collections
    fs = build()['SM_C03_Interior']; print(len(fs), 'faces', sum(len(f['P']) - 2 for f in fs), 'tris', dict(collections.Counter(f['piece'] for f in fs)))
    print('inner profile', [tuple(round(v, 3) for v in p) for p in INNER])
