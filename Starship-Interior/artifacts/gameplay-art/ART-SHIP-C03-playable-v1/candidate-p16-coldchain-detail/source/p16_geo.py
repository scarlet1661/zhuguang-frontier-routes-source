# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509): the single geometry definition. Pure Python + numpy, UE cm.
# Each cooling cabinet (cabinet + service panel) and each cold bay (six cold_ pieces) is rebuilt as ONE union solid on a non-uniform cell grid:
# a cell is filled with the label of the original piece it belongs to, features are carved INTO the original piece boxes (never outside them),
# and only the boundary between filled and empty cells is emitted, merged into rectangles per (piece, role). So there are no hidden contact faces
# between the old pieces, no coplanar overlaps inside one solid, and every face belongs to exactly one original piece.
# Non-axis parts (louvre slats, insulated lines, deck glands) are separate open prisms whose ends are buried in the solid or sit on the deck.
# Usage: from p16_geo import build  ->  {mesh: [face, ...]}, face = {piece, part, role, P (corners, UE, wound outward), N (corner normals, UE)}
import math
import numpy as np

E = 1e-6
# ------------------------------------------------------------------ generic union solid on a cell grid
def voxel(grids, label, role):
    """grids: (xs, ys, zs) breakpoints; label(x, y, z) -> 0 empty / piece id at a cell centre; role(lab, ax, sign, c) -> role name of the
    boundary face of a cell with label lab whose outward normal is sign * axis ax, c = the face centre. Returns [(lab, role, quad)]."""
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
                A = np.take(L, ins, axis=ax); B = np.take(L, oth, axis=ax) if 0 <= oth < Nn[ax] else np.zeros_like(A)
                K = np.full(A.shape, None, object)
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
                        done[a0:a1 + 1, b0:b1 + 1] = True; P = []
                        for ua, vb in ((a0, b0), (a1 + 1, b0), (a1 + 1, b1 + 1), (a0, b1 + 1)):
                            q = [0.0] * 3; q[ax] = G[ax][s]; q[u] = G[u][ua]; q[v] = G[v][vb]; P.append(q)
                        n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))
                        out.append((key[0], key[1], P if n[ax] * sign > 0 else P[::-1]))
    return out

def flat(P):
    n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])); n = n / np.linalg.norm(n); return [list(map(float, n))] * len(P)

def prism(section, axis, a0, a1, role):
    """open prism: section = list of (p, q) points in the plane normal to axis (axis 0: (y, z); 1: (x, z); 2: (x, y)), counter-clockwise seen from +axis;
    a0..a1 = extent along the axis. Ends are not capped (they are buried). Flat faces, outward."""
    def P3(pq, a):
        p, q = pq; return {0: [a, p, q], 1: [p, a, q], 2: [p, q, a]}[axis]
    faces = []; n = len(section)
    for i in range(n):
        s0, s1 = section[i], section[(i + 1) % n]; Q = [P3(s0, a0), P3(s1, a0), P3(s1, a1), P3(s0, a1)]
        c = np.mean([P3(pq, (a0 + a1) / 2) for pq in section], axis=0); f = np.mean(Q, axis=0); nn = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0]))
        if np.dot(nn, f - c) < 0: Q = Q[::-1]
        faces.append({'role': role, 'P': Q, 'N': flat(Q)})
    return faces

def tube_z(cx, cy, r, z0, z1, role, sides=8, cap_top_inner=None):
    """vertical open cylinder, smooth corner normals; cap_top_inner = r_in -> also a flat annulus at z1 between r_in and r (a gland collar)."""
    ang = [2 * math.pi * k / sides for k in range(sides)]                            # face normals at 22.5 deg + k 45 deg: never a 45-degree tie for the UV1 axis rule
    pt = lambda a, rr, z: [cx + rr * math.cos(a), cy + rr * math.sin(a), z]; faces = []
    for k in range(sides):
        a, b = ang[k], ang[(k + 1) % sides]; Q = [pt(a, r, z0), pt(b, r, z0), pt(b, r, z1), pt(a, r, z1)]
        N = [[math.cos(t), math.sin(t), 0.0] for t in (a, b, b, a)]; faces.append({'role': role, 'P': Q, 'N': N})
        if cap_top_inner:
            Q = [pt(a, cap_top_inner, z1), pt(a, r, z1), pt(b, r, z1), pt(b, cap_top_inner, z1)]; faces.append({'role': role, 'P': Q, 'N': [[0.0, 0.0, 1.0]] * 4})
    return faces

def tube_y(cx, cz, r, y0, y1, role, sides=6):
    """hexagonal bolt head along +Y: open prism, ends buried / a flat cap at y1 (fan as quads + triangles avoided: one hexagon polygon)."""
    ang = [2 * math.pi * k / sides for k in range(sides)]; pt = lambda a, y: [cx + r * math.cos(a), y, cz + r * math.sin(a)]; faces = []
    for k in range(sides):
        a, b = ang[k], ang[(k + 1) % sides]; Q = [pt(a, y0), pt(a, y1), pt(b, y1), pt(b, y0)]
        nn = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0])); m = [math.cos((a + b) / 2), 0.0, math.sin((a + b) / 2)]
        if np.dot(nn, m) < 0: Q = Q[::-1]
        faces.append({'role': role, 'P': Q, 'N': flat(Q)})
    cap = [pt(a, y1) for a in ang]; nn = np.cross(np.subtract(cap[1], cap[0]), np.subtract(cap[2], cap[0]))
    if nn[1] < 0: cap = cap[::-1]
    faces.append({'role': role, 'P': cap, 'N': [[0.0, 1.0, 0.0]] * sides}); return faces

def slab(x0, x1, y0, y1, z0, z1, fac):
    return x0 + E < fac[0] < x1 - E and y0 + E < fac[1] < y1 - E and z0 + E < fac[2] < z1 - E

# ------------------------------------------------------------------ cooling cabinet A (B = A shifted by -520 in X)
CAB = {'body': (-450, -210, 280, 410, -30, 160), 'panel': (-420, -240, 277, 280, 0, 140)}
LOUV = ((-410, -345), (-315, -250)); LZ = (10, 62); CH = (-237, -215); MAN = (-235, -217, 280.5, 287, 116, 124); PIPES = ((-230.5, 283.6), (-221.5, 283.6)); PR, GR = 2.6, 3.4
VENT = (300, 390, 30, 130)
def cab_label(x, y, z):
    ib = -450 < x < -210 and 280 < y < 410 and -30 < z < 160; ip = -420 < x < -240 and 277 < y < 280 and 0 < z < 140
    if not (ib or ip): return 0
    if z < -16 and (y < 286 or x < -444 or x > -216): return 0                       # toe recess (dark plinth line), front and both ends
    if y < 282 and (x < -448 or x > -212): return 0                                   # front vertical corner rebates
    if z > 158 and y < 282: return 0                                                  # top front rebate
    if x > -214 and VENT[0] < y < VENT[1] and VENT[2] < z < VENT[3]: return 0       # heat-rejection grille on the fore end
    if CH[0] < x < CH[1] and y < 287 and z < 124 and not (MAN[0] < x < MAN[1] and MAN[2] < y < MAN[3] and MAN[4] < z < MAN[5]): return 0   # line channel
    if y < 283 and LZ[0] < z < LZ[1] and any(a < x < b for a, b in LOUV): return 0  # louvred lower access doors
    if ip:
        if y < 278 and (x < -419 or x > -241 or z < 1 or z > 139): return 0           # panel edge step
        if y < 278 and 77.5 < z < 78.5: return 0                                     # upper plate / lower doors seam
        if y < 278 and -330.5 < x < -329.5 and z < 77.5: return 0                    # seam between the two lower doors
        if y < 278.5 and 66 < z < 72 and (-338 < x < -334 or -326 < x < -322): return 0  # recessed finger pulls (no controls)
        return 2
    return 1
def cab_role(lab, ax, sign, c):
    x, y, z = c
    if z < -16 + E and not (CH[0] - E < x < CH[1] + E and y < 287 + E): return 'pad'
    if MAN[0] - E < x < MAN[1] + E and MAN[2] - E < y < MAN[3] + E and MAN[4] - E < z < MAN[5] + E: return 'metal'
    if CH[0] - E < x < CH[1] + E and y < 287 + E and z < 124 + E: return 'equip'
    if x > -214 - E and VENT[0] - E < y < VENT[1] + E and VENT[2] - E < z < VENT[3] + E: return 'pad' if ax == 0 else 'equip'
    if y < 283 + E and LZ[0] - E < z < LZ[1] + E and any(a - E < x < b + E for a, b in LOUV): return 'pad' if (ax == 1 and y > 282.9) else 'bay'
    if (y < 282 + E and (x < -448 + E or x > -212 - E)) or (z > 158 - E and y < 282 + E): return 'metal'
    if lab == 2:
        if y < 278.5 + E and 66 - E < z < 72 + E and (-338 - E < x < -334 + E or -326 - E < x < -322 + E): return 'pad'
        if y < 278 + E and (77.5 - E < z < 78.5 + E or (-330.5 - E < x < -329.5 + E and z < 77.5 + E)): return 'pad'
        if y < 278 + E and (x < -419 + E or x > -241 - E or z < 1 + E or z > 139 - E) and not (ax == 1 and sign < 0 and y < 277 + E): return 'metal'
        return 'bay'
    if ax == 1 and sign < 0 and abs(y - 280) < E: return 'equip'
    return 'equip'
CAB_GRID = ([-450, -448, -444, -420, -419, -410, -345, -338, -334, -330.5, -329.5, -326, -322, -315, -250, -241, -240, -237, -235, -217, -216, -215, -214, -212, -210],
            [277, 278, 278.5, 280, 280.5, 282, 283, 286, 287, 300, 390, 410],
            [-30, -16, 0, 1, 10, 30, 62, 66, 72, 77.5, 78.5, 116, 124, 130, 139, 140, 158, 160])
def cabinet(name, dx):
    faces = []
    for lab, role, Q in voxel(CAB_GRID, cab_label, cab_role):
        part = name + ('_cabinet' if lab == 1 else '_service_panel'); faces.append({'piece': part, 'part': 'shell', 'role': role, 'P': Q, 'N': flat(Q)})
    for k in range(16):                                                               # fore-end grille: 16 louvre blades, ends buried in the grille jambs
        z = 34 + k * 6.0
        sec = [(-213.5, z + 1.25), (-210.3, z - 1.6), (-210.3, z - 1.25), (-213.5, z + 1.6)]
        for f in prism(sec, 1, VENT[0] - .5, VENT[1] + .5, 'metal'): faces.append(dict(f, piece=name + '_cabinet', part='grille_blade_%d' % k))
    for d_, (a, b) in enumerate(LOUV):                                                # lower doors: 7 louvre blades each, inside the door recess
        for k in range(7):
            z = 15 + k * 7.0; sec = [(282.6, z + 1.3), (277.4, z - 1.3), (277.4, z - 0.95), (282.6, z + 1.65)]
            for f in prism(sec, 0, a - .5, b + .5, 'metal'): faces.append(dict(f, piece=name + '_service_panel', part='door_%d_blade_%d' % (d_, k)))
    for i, (px, py) in enumerate(PIPES):                                              # supply / return lines: manifold -> deck gland (under-deck run to the bays)
        for f in tube_z(px, py, PR, -30, MAN[4] + .5, 'deck'): faces.append(dict(f, piece=name + '_cabinet', part='line_%d' % i))
        for f in tube_z(px, py, GR, -30, -26.5, 'metal', cap_top_inner=PR): faces.append(dict(f, piece=name + '_cabinet', part='deck_gland_%d' % i))
    for f in faces:
        f['P'] = [[p[0] + dx, p[1], p[2]] for p in f['P']]
    return faces

# ------------------------------------------------------------------ cold bay (cold_1 local; cold_k = cold_1 shifted by -260 (k-1) in X)
B0, B1 = -320.0, -80.0
BAYP = {1: 'wall_aft', 2: 'wall_fore', 3: 'service_wall', 4: 'roof', 5: 'floor_pan', 6: 'service_panel'}
LCH = (B0 + 18, B0 + 38); LMAN = (B0 + 19, B0 + 37, 113, 119.5, 140, 150); LP = ((B0 + 24, 116.3), (B0 + 32, 116.3)); LPR, LGR = 2.4, 3.2
TRK = (B0 + 60, B1 - 60); BOSS = (B0 + 43, B1 - 43, 3, 147)
def bay_piece(x, y, z):
    if not (B0 < x < B1 and -140 < y < 123 and -30 < z < 200): return 0
    if y > 120: return 6 if (B0 + 45 < x < B1 - 45 and 5 < z < 145) else 0
    if x < B0 + 12: return 1
    if x > B1 - 12: return 2
    if y > 108: return 3
    if z > 188: return 4
    if z < -27: return 5
    return 0
def bay_label(x, y, z):
    p = bay_piece(x, y, z)
    if not p: return 0
    if p == 6:
        return 0 if (y > 122 and (x < B0 + 46 or x > B1 - 46 or z < 6 or z > 144)) else 6
    if y > 118 and (x < B0 + 2 or x > B1 - 2) and z > -20: return 0                  # service-side corner post rebates
    if z > 198 and y > 118: return 0                                                  # roof edge rebate, service side
    if z < -18 and y > 112 and B0 + 14 < x < B1 - 14: return 0                       # toe recess between the posts
    if y > 117 and B0 + 14 < x < B1 - 14 and -18 < z < 196 and not (BOSS[0] < x < BOSS[1] and BOSS[2] < z < BOSS[3]): return 0   # infill set back 3 cm between the posts; the panel keeps its mounting boss
    if y > 116 and -26 < z < -14 and (B0 + 3 < x < B0 + 11 or B1 - 11 < x < B1 - 3): return 0      # anchor pockets at the post feet
    if LCH[0] < x < LCH[1] and y > 113 and z < 150 and not (LMAN[0] < x < LMAN[1] and LMAN[2] < y < LMAN[3] and LMAN[4] < z < LMAN[5]): return 0   # line riser channel
    if y < -138.5 and ((B0 + 4 < x < B0 + 8) or (B1 - 8 < x < B1 - 4)) and -27 < z < 196: return 0   # loading mouth seal groove (jambs)
    if y < -138.5 and 192 < z < 196 and B0 + 4 < x < B1 - 4: return 0                 # seal groove (head)
    if y < -138 and ((B0 + 10 < x < B0 + 12) or (B1 - 12 < x < B1 - 10)) and -27 < z < 190: return 0   # mouth reveal step (jambs)
    if y < -138 and 188 < z < 190 and B0 + 10 < x < B1 - 10: return 0                 # mouth reveal step (head)
    if p == 5 and z > -28.5 and any(abs(x - t) < 1.5 for t in TRK) and -132 < y < 100: return 0     # recessed tie-down tracks
    if 95 < z < 105 and -130 < y < 100 and (B0 + 11 < x < B0 + 12 or B1 - 12 < x < B1 - 11): return 0  # recessed strap rails on the end walls
    return p
def bay_role(lab, ax, sign, c):
    x, y, z = c
    if lab == 6: return 'metal' if (y > 122 - E and (x < B0 + 46 + E or x > B1 - 46 - E or z < 6 + E or z > 144 - E) and not (ax == 1 and sign > 0 and y > 123 - E)) else 'baypanel'
    if LMAN[0] - E < x < LMAN[1] + E and LMAN[2] - E < y < LMAN[3] + E and LMAN[4] - E < z < LMAN[5] + E: return 'metal'
    if LCH[0] - E < x < LCH[1] + E and y > 113 - E and z < 150 + E: return 'bay'
    if y > 116 - E and -26 - E < z < -14 + E and (B0 + 3 - E < x < B0 + 11 + E or B1 - 11 - E < x < B1 - 3 + E): return 'pad'
    if z < -18 + E and y > 112 - E and B0 + 14 - E < x < B1 - 14 + E: return 'pad'
    if y > 117 - E and ax == 0 and (abs(x - (B0 + 14)) < E or abs(x - (B1 - 14)) < E) and -18 - E < z < 196 + E: return 'metal'   # post returns
    if y > 117 - E and ax == 2 and sign < 0 and abs(z - 196) < E: return 'metal'        # top rail return
    if y > 118 - E and ((x < B0 + 2 + E or x > B1 - 2 - E) and z > -20 - E or z > 198 - E): return 'metal'
    if y < -138.5 + E and (((B0 + 4 - E < x < B0 + 8 + E) or (B1 - 8 - E < x < B1 - 4 + E)) and z < 196 + E or (192 - E < z < 196 + E and B0 + 4 - E < x < B1 - 4 + E)): return 'pad'
    if y < -138 + E and ((((B0 + 10 - E < x < B0 + 12 + E) or (B1 - 12 - E < x < B1 - 10 + E)) and z < 190 + E) or (188 - E < z < 190 + E and B0 + 10 - E < x < B1 - 10 + E)): return 'metal'
    if lab == 5:
        if any(abs(x - t) < 1.5 + E for t in TRK) and z > -28.5 - E and -132 - E < y < 100 + E and not (ax == 2 and sign > 0 and z > -27 - E): return 'pad'
        if ax == 2 and sign > 0 and y < -134: return 'metal'                          # sill plate at the loading mouth
        return 'deck'
    if 95 - E < z < 105 + E and -130 - E < y < 100 + E and (B0 + 11 - E < x < B0 + 12 + E or B1 - 12 - E < x < B1 - 11 + E): return 'metal'
    return 'bay'
BAY_GRID = ([B0, B0 + 2, B0 + 3, B0 + 4, B0 + 8, B0 + 10, B0 + 11, B0 + 12, B0 + 14, B0 + 18, B0 + 19, B0 + 37, B0 + 38, B0 + 43, B0 + 45, B0 + 46, TRK[0] - 1.5, TRK[0] + 1.5,
             TRK[1] - 1.5, TRK[1] + 1.5, B1 - 46, B1 - 45, B1 - 43, B1 - 14, B1 - 12, B1 - 11, B1 - 10, B1 - 8, B1 - 4, B1 - 3, B1 - 2, B1],
            [-140, -138.5, -138, -134, -132, -130, 100, 108, 112, 113, 116, 117, 118, 119.5, 120, 122, 123],
            [-30, -28.5, -27, -26, -20, -18, -14, 3, 5, 6, 95, 105, 140, 144, 145, 147, 150, 188, 190, 192, 196, 198, 200])
def bay(k):
    dx = -260.0 * (k - 1); n = 'cold_%d_' % k; faces = []
    for lab, role, Q in voxel(BAY_GRID, bay_label, bay_role): faces.append({'piece': n + BAYP[lab], 'part': 'shell', 'role': role, 'P': Q, 'N': flat(Q)})
    for i, (px, py) in enumerate(LP):                                                 # bay-side supply / return lines: deck gland -> riser manifold
        for f in tube_z(px, py, LPR, -30, LMAN[4] + .5, 'deck'): faces.append(dict(f, piece=n + 'service_wall', part='line_%d' % i))
        for f in tube_z(px, py, LGR, -30, -26.5, 'metal', cap_top_inner=LPR): faces.append(dict(f, piece=n + 'service_wall', part='deck_gland_%d' % i))
    for j, ax_ in enumerate((B0 + 7, B1 - 7)):                                        # one anchor bolt head in each post-foot pocket
        for f in tube_y(ax_, -20, 2.2, 115.5, 118.2, 'metal'): faces.append(dict(f, piece=n + ('wall_aft' if j == 0 else 'wall_fore'), part='anchor_bolt'))
    for f in faces: f['P'] = [[p[0] + dx, p[1], p[2]] for p in f['P']]
    return faces

def build():
    return {'SM_C03_Cooling_A': cabinet('cooling_a', 0.0), 'SM_C03_Cooling_B': cabinet('cooling_b', -520.0), 'SM_C03_Interior': [f for k in range(1, 5) for f in bay(k)]}

if __name__ == '__main__':
    import collections
    M = build()
    for m, fs in M.items():
        tri = sum(len(f['P']) - 2 for f in fs); print(m, len(fs), 'faces', tri, 'tris', dict(collections.Counter(f['role'] for f in fs)))
