# ART-SHIP-C03 candidate-p28-cooling-a-service (Claude): the single geometry definition of SM_C03_Cooling_A (UE cm, A's own position).
# Baseline = P16 SM_C03_Cooling_A (2a6233a4..., installed Inspection509). The P16 union-solid method is kept (p16_geo.voxel: one solid on a cell
# grid, features carved INTO the original boxes); the service panel is refined, and the line channel gets real fittings. Rules:
#   * nothing at Y < 277 (starboard aisle side; the service reference plane Y 277 stays the front-most plane);
#   * the upper plate (diagnostic screen terminal_engineering at (-271.2, 276.9, 120), robot contact (-351.2, 277, 93.45) r 10) stays flat at Y 277;
#   * every face stays inside the original cabinet box (-450..-210, 280..410, -30..160) or panel box (-420..-240, 277..280, 0..140);
#   * the P16 louvres, grille, manifold, deck glands, plinth and rebates are kept.
# Service panel, lower half (z 0..80) = a door frame + two overlay doors:
#   frame face Y 279 (2 cm behind the reference); doors are 1 cm folded plates, face Y 277.6, edges 277.6..278.6, overlapping the frame by 2 cm
#   with a 0.4 cm shadow slit behind the overlap; 2 cm seam between the doors shows the mullion; hinges (knuckle + leaf) on the outer edges.
#   Pull = stainless flange (Y 277.0..277.6) around the existing finger cup, its top runs up into a latch hook that lies over a keeper block
#   fixed on the frame rail between doors and upper plate -> the hook visibly catches the frame. Two screws per flange. Nameplate on the left door.
# Line channel: supply / return lines rebuilt as copper stubs + insulation (rubber, end tapes, label bands) + brass unions into the manifold,
#   two clamp sets (strap rings + a tab bolted to the channel back wall between the lines).
# Face dict: {piece, part, role, P (corners, UE, wound outward), N (corner normals)}; role picks the texture area (see p28_tex).
import math
import numpy as np
import p16_geo as G16

E = 1e-6
DX = 0.0
# ------------------------------------------------------------------ constants (A local = UE)
DOORS = ((-417.0, -331.0), (-329.0, -243.0)); DZ = (3.0, 76.0)          # overlay doors
YF, YD0, YD1, YS = 279.0, 277.6, 278.6, 277.0                            # frame face / door face / door back / proud plane
OVL = 2.0                                                                 # door overlap onto the frame
LOUV = ((-410, -345), (-315, -250)); LZ = (10, 62)                        # P16 louvre openings (kept)
CUPS = ((-339.0, -335.0), (-325.0, -321.0)); CZ = (65.0, 73.0); CUPY = 280.5            # finger cups (P16 pulls, widened 0 / moved inside the flange)
FLANGE = ((-341.0, -333.0), (-327.0, -319.0)); FZ = (63.0, 75.0)                         # pull flanges (stainless)
HOOK = ((-339.0, -335.0), (-325.0, -321.0)); HZ = (75.0, 79.2)                           # latch hook = flange top running up over the rail
KEEP = ((-339.5, -334.5), (-325.5, -320.5)); KZ = (77.4, 79.8); KY = 277.7                # keeper blocks on the frame rail (Y 277.7..279)
RAIL = (76.0, 80.0)                                                                       # frame rail between the doors and the upper plate
PLATE = (-404.0, -388.0, 65.0, 73.0); PY = 277.2                                          # nameplate on the left door
UPPER_Z = 80.0
CH = (-237, -215); MAN = (-235, -217, 280.5, 287, 116, 124); PIPES = ((-230.5, 283.6), (-221.5, 283.6)); GR = 3.4
VENT = (300, 390, 30, 130)

def in_rect(x, z, r, zr): return r[0] < x < r[1] and zr[0] < z < zr[1]
def door_of(x, z):
    for i, d in enumerate(DOORS):
        if in_rect(x, z, d, DZ): return i
    return -1

def cab_label(x, y, z):
    ib = -450 < x < -210 and 280 < y < 410 and -30 < z < 160; ip = -420 < x < -240 and 277 < y < 280 and 0 < z < 140
    if not (ib or ip): return 0
    if z < -16 and (y < 286 or x < -444 or x > -216): return 0                       # P16 toe recess
    if y < 282 and (x < -448 or x > -212): return 0                                   # P16 front corner rebates
    if z > 158 and y < 282: return 0                                                  # P16 top front rebate
    if x > -214 and VENT[0] < y < VENT[1] and VENT[2] < z < VENT[3]: return 0       # P16 fore-end grille
    if CH[0] < x < CH[1] and y < 287 and z < 124 and not (MAN[0] < x < MAN[1] and MAN[2] < y < MAN[3] and MAN[4] < z < MAN[5]): return 0   # line channel
    if y < 283 and LZ[0] < z < LZ[1] and any(a < x < b for a, b in LOUV): return 0  # P16 louvre recesses in the doors
    # ---- proud parts on the panel (Y 277.0 .. 277.6): flanges + hooks, nameplate; keeper blocks (277.7 .. 279)
    for i in range(2):
        if in_rect(x, z, FLANGE[i], FZ) or in_rect(x, z, HOOK[i], HZ):
            if in_rect(x, z, CUPS[i], CZ) and y < CUPY and not (z > CZ[1] - 1.0 and y < 278.0): return 0   # finger cup (with the hook lip over its top)
            if y < YD0: return 2                                                      # flange / hook plate, Y 277.0 .. 277.6
            if z > DZ[1] and y < YF and not (in_rect(x, z, KEEP[i], KZ) and y > KY): return 0   # hook over the rail: a thin plate, open behind it
        if in_rect(x, z, KEEP[i], KZ) and y > KY: return 2
    if in_rect(x, z, (PLATE[0], PLATE[1]), (PLATE[2], PLATE[3])) and PY < y: return 2
    if not ip: return 1
    # ---- service panel
    if z > UPPER_Z:
        if y < 278 and (x < -419 or x > -241 or z > 139): return 0                    # P16 panel edge step (upper plate keeps Y 277)
        return 2
    d = door_of(x, z)
    if d >= 0:
        if y < YD0: return 0
        if y < YD1: return 2                                                          # door plate
        if y < YF:                                                                    # shadow slit behind the overlap band
            a, b = DOORS[d]
            return 0 if (x < a + OVL or x > b - OVL or z < DZ[0] + OVL or z > DZ[1] - OVL) else 2
        return 2
    return 0 if y < YF else 2                                                         # frame band / mullion / rail at Y 279

def cab_role(lab, ax, sign, c):
    x, y, z = c
    if z < -16 + E and not (CH[0] - E < x < CH[1] + E and y < 287 + E): return 'pad'
    if MAN[0] - E < x < MAN[1] + E and MAN[2] - E < y < MAN[3] + E and MAN[4] - E < z < MAN[5] + E: return 'metal'
    if CH[0] - E < x < CH[1] + E and y < 287 + E and z < 124 + E: return 'channel'
    if x > -214 - E and VENT[0] - E < y < VENT[1] + E and VENT[2] - E < z < VENT[3] + E: return 'pad' if ax == 0 else 'paint'
    if (y < 282 + E and (x < -448 + E or x > -212 - E)) or (z > 158 - E and y < 282 + E): return 'metal'
    if lab == 2 or (y < 280 + E and -420 - E < x < -240 + E and -E < z < 140 + E):
        for i in range(2):
            if in_rect(x, z, (KEEP[i][0] - E, KEEP[i][1] + E), (KZ[0] - E, KZ[1] + E)) and y < YF + E: return 'keeper'
            if (in_rect(x, z, (FLANGE[i][0] - E, FLANGE[i][1] + E), (FZ[0] - E, FZ[1] + E)) or in_rect(x, z, (HOOK[i][0] - E, HOOK[i][1] + E), (HZ[0] - E, HZ[1] + E))) and y < YD1 + E:
                if in_rect(x, z, (CUPS[i][0] - E, CUPS[i][1] + E), (CZ[0] - E, CZ[1] + E)) and y > YD0 - E: return 'cup'
                return 'flange'
        if in_rect(x, z, (PLATE[0] - E, PLATE[1] + E), (PLATE[2] - E, PLATE[3] + E)) and y < YD0 + E:
            return 'nameplate' if (ax == 1 and sign < 0) else 'flange'
        if y < 283 + E and LZ[0] - E < z < LZ[1] + E and any(a - E < x < b + E for a, b in LOUV): return 'pad' if (ax == 1 and y > 282.9) else 'louvre'
        if z > UPPER_Z - E:
            if y < 278 + E and (x < -419 + E or x > -241 - E or z > 139 - E) and not (ax == 1 and sign < 0 and y < 277 + E): return 'metal'
            if ax == 2 and sign < 0: return 'edge'                                    # underside of the upper plate (its 2 cm thickness over the rail)
            return 'panel'
        d = door_of(x, z)
        if d >= 0 or any(in_rect(x, z, (a - E, b + E), (DZ[0] - E, DZ[1] + E)) for a, b in DOORS):
            if ax == 1 and sign < 0 and abs(y - YD0) < E: return 'door'
            if YD0 - E < y < YD1 + E and ax != 1: return 'edge'                        # folded door edges (plate thickness)
            if y > YD1 - E and ax == 1: return 'slit'
            return 'door'
        if ax == 1 and sign < 0 and abs(y - YF) < 1e-3: return 'frame'
        return 'frame'
    if ax == 1 and sign < 0 and abs(y - 280) < E: return 'paint'
    return 'paint'

def grid():
    xs = [-450, -448, -444, -420, -419, -417, -415, -410, -345, -341, -339.5, -339, -335, -334.5, -333, -331, -329, -327, -325.5, -325, -321, -320.5, -319,
          -315, -250, -245, -243, -241, -240, -237, -235, -217, -216, -215, -214, -212, -210, PLATE[0], PLATE[1]]
    ys = [YS, PY, YD0, KY, 278, YD1, YF, 280, 280.5, 282, 283, 286, 287, 300, 390, 410]
    zs = [-30, -16, 0, 1, 3, 5, 10, 30, 62, 63, 65, 72, 73, 74, 75, 76, 77.4, 78, 79.2, 79.8, 80, 116, 124, 130, 139, 140, 158, 160, PLATE[2], PLATE[3]]
    return xs, ys, zs

# ------------------------------------------------------------------ small round / box parts (open prisms with caps facing the viewer)
def cyl(axis, c0, c1, r, a0, a1, role, sides=12, cap0=False, cap1=False, smooth=True, rot=0.0):
    """cylinder along axis (0 x, 1 y, 2 z) centred at (c0, c1) in the other two axes (ordered), from a0 to a1; caps optional (flat)"""
    ang = [rot + 2 * math.pi * (k + 0.5) / sides for k in range(sides)]
    def P(t, rr, a):
        u, v = c0 + rr * math.cos(t), c1 + rr * math.sin(t)
        return {0: [a, u, v], 1: [u, a, v], 2: [u, v, a]}[axis]
    def Nv(t):
        u, v = math.cos(t), math.sin(t); return {0: [0.0, u, v], 1: [u, 0.0, v], 2: [u, v, 0.0]}[axis]
    faces = []
    for k in range(sides):
        a, b = ang[k], ang[(k + 1) % sides]; Q = [P(a, r, a0), P(b, r, a0), P(b, r, a1), P(a, r, a1)]
        m = a + ((b - a) % (2 * math.pi)) / 2; out = Nv(m); nn = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0]))   # midpoint across the 360 wrap
        N = [Nv(a), Nv(b), Nv(b), Nv(a)] if smooth else [out] * 4
        if np.dot(nn, out) < 0: Q = Q[::-1]; N = N[::-1]
        faces.append({'role': role, 'P': Q, 'N': N})
    for cap, at, sgn in ((cap0, a0, -1), (cap1, a1, 1)):
        if not cap: continue
        Q = [P(t, r, at) for t in ang]; nrm = [0.0, 0.0, 0.0]; nrm[axis] = float(sgn); nn = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0]))
        if nn[axis] * sgn < 0: Q = Q[::-1]
        faces.append({'role': role, 'P': Q, 'N': [nrm] * sides})
    return faces

def annulus_z(cx, cy, r0, r1, z, up, role, sides=12):
    ang = [2 * math.pi * (k + 0.5) / sides for k in range(sides)]; faces = []
    for k in range(sides):
        a, b = ang[k], ang[(k + 1) % sides]; Q = [[cx + r0 * math.cos(a), cy + r0 * math.sin(a), z], [cx + r1 * math.cos(a), cy + r1 * math.sin(a), z], [cx + r1 * math.cos(b), cy + r1 * math.sin(b), z], [cx + r0 * math.cos(b), cy + r0 * math.sin(b), z]]
        nn = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0]))
        if (nn[2] > 0) != up: Q = Q[::-1]
        faces.append({'role': role, 'P': Q, 'N': [[0.0, 0.0, 1.0 if up else -1.0]] * 4})
    return faces

def box(x0, x1, y0, y1, z0, z1, role, skip=()):
    """closed box minus the faces named in skip ('-x', '+x', '-y', '+y', '-z', '+z')"""
    V = {}
    for i, x in enumerate((x0, x1)):
        for j, y in enumerate((y0, y1)):
            for k, z in enumerate((z0, z1)): V[i, j, k] = [x, y, z]
    F = {'-x': [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], '+x': [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], '-y': [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
         '+y': [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], '-z': [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], '+z': [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]}
    faces = []
    for nm, idx in F.items():
        if nm in skip: continue
        Q = [V[t] for t in idx]; faces.append({'role': role, 'P': Q, 'N': G16.flat(Q)})
    return faces

def screw_y(cx, cz, r, y0, y1, role, sides=8):
    """screw / rivet head proud of a face at y1 towards -y: side + cap at y0 (facing -y); base buried at y1"""
    return cyl(1, cx, cz, r, y0, y1, role, sides=sides, cap0=True, smooth=True, rot=math.pi / sides)

# ------------------------------------------------------------------ cabinet A
def cabinet_a():
    faces = []
    for lab, role, Q in G16.voxel(grid(), cab_label, cab_role):
        part = 'cooling_a' + ('_cabinet' if lab == 1 else '_service_panel'); faces.append({'piece': part, 'part': 'shell', 'role': role, 'P': Q, 'N': G16.flat(Q)})
    def add(fs, piece, part):
        for f in fs: faces.append(dict(f, piece=piece, part=part))
    for k in range(16):                                                               # P16 fore-end grille blades (unchanged)
        z = 34 + k * 6.0; sec = [(-213.5, z + 1.25), (-210.3, z - 1.6), (-210.3, z - 1.25), (-213.5, z + 1.6)]
        add(G16.prism(sec, 1, VENT[0] - .5, VENT[1] + .5, 'metal'), 'cooling_a_cabinet', 'grille_blade_%d' % k)
    for d_, (a, b) in enumerate(LOUV):                                                # P16 louvre blades (unchanged)
        for k in range(7):
            z = 15 + k * 7.0; sec = [(282.6, z + 1.3), (277.4, z - 1.3), (277.4, z - 0.95), (282.6, z + 1.65)]
            sec = [(max(p, YD0 + 0.05), q) for p, q in sec]                          # blades stay behind the recessed door face
            add(G16.prism(sec, 0, a - .5, b + .5, 'louvre'), 'cooling_a_service_panel', 'door_%d_blade_%d' % (d_, k))
    # hinges: knuckles on the outer door edges, leaves on the door faces
    for d_, (xk, x0, x1) in enumerate(((-418.0, -418.0, -413.5), (-242.0, -246.5, -242.0))):
        for z0, z1 in ((10.0, 18.0), (59.0, 67.0)):
            add(cyl(2, xk, 278.0, 1.0, z0, z1, 'hinge', sides=10, cap0=True, cap1=True), 'cooling_a_service_panel', 'hinge_%d_%d' % (d_, int(z0)))
            add(box(x0, x1, 277.3, YD0, z0 + 0.5, z1 - 0.5, 'hinge', skip=('+y',)), 'cooling_a_service_panel', 'hinge_leaf_%d_%d' % (d_, int(z0)))   # leaf inset 0.5: no coplanar contact with the knuckle caps
    # flange screws and nameplate rivets are texture (the flange / plate faces already sit on the Y 277 limit, a proud head would cross it)
    # line channel: copper stubs, insulation with tapes and label bands, brass unions, clamps
    for i, (px, py) in enumerate(PIPES):
        cab = 'cooling_a_cabinet'
        add(G16.tube_z(px, py, GR, -30, -26.5, 'metal', cap_top_inner=1.5), cab, 'deck_gland_%d' % i)
        add(cyl(2, px, py, 1.5, -26.5, -21.0, 'copper', sides=10), cab, 'stub_low_%d' % i)
        add(cyl(2, px, py, 3.3, -21.0, -19.5, 'tape', sides=12, cap0=False, cap1=False), cab, 'tape_low_%d' % i)
        add(annulus_z(px, py, 1.5, 3.3, -21.0, False, 'tape'), cab, 'tape_low_%d' % i); add(annulus_z(px, py, 3.1, 3.3, -19.5, True, 'tape'), cab, 'tape_low_%d' % i)
        add(cyl(2, px, py, 3.1, -19.5, 84.0, 'rubber', sides=12), cab, 'insulation_%d' % i)
        add(cyl(2, px, py, 3.1, 84.0, 92.0, 'label_%d' % i, sides=12), cab, 'label_band_%d' % i)
        add(cyl(2, px, py, 3.1, 92.0, 95.5, 'rubber', sides=12), cab, 'insulation_%d' % i)
        add(annulus_z(px, py, 3.1, 3.3, 95.5, False, 'tape'), cab, 'tape_high_%d' % i)
        add(cyl(2, px, py, 3.3, 95.5, 97.0, 'tape', sides=12), cab, 'tape_high_%d' % i); add(annulus_z(px, py, 1.5, 3.3, 97.0, True, 'tape'), cab, 'tape_high_%d' % i)
        add(cyl(2, px, py, 1.5, 97.0, 103.0, 'copper', sides=10), cab, 'stub_high_%d' % i)
        for z0, z1, r, role, sides in ((103.0, 106.5, 2.4, 'brass', 6), (106.5, 109.0, 2.0, 'brass', 12), (109.0, 112.0, 2.4, 'brass', 6)):
            add(cyl(2, px, py, r, z0, z1, role, sides=sides, smooth=(sides > 6), rot=0.0 if sides == 6 else 0.0), cab, 'union_%d' % i)
        add(G16_hexcaps(px, py), cab, 'union_%d' % i)
        add(cyl(2, px, py, 1.5, 112.0, MAN[4] + 0.5, 'brass', sides=10), cab, 'union_tail_%d' % i)
        for zc in (25.0, 65.0):                                                       # strap rings over the insulation
            add(cyl(2, px, py, 3.5, zc, zc + 2.0, 'clamp', sides=12), cab, 'clamp_ring_%d_%d' % (i, int(zc)))
            add(annulus_z(px, py, 3.1, 3.5, zc + 2.0, True, 'clamp'), cab, 'clamp_ring_%d_%d' % (i, int(zc))); add(annulus_z(px, py, 3.1, 3.5, zc, False, 'clamp'), cab, 'clamp_ring_%d_%d' % (i, int(zc)))
    for zc in (25.0, 65.0):                                                           # clamp tab between the lines, bolted to the channel back wall
        add(box(-227.2, -224.8, 282.4, 287.0, zc - 0.5, zc + 2.5, 'clamp', skip=('+y',)), 'cooling_a_cabinet', 'clamp_tab_%d' % int(zc))
        add(cyl(1, -226.0, zc + 1.0, 0.7, 281.8, 282.4, 'screw', sides=6, cap0=True, smooth=False), 'cooling_a_cabinet', 'clamp_bolt_%d' % int(zc))
    for f in faces: f['P'] = [[p[0] + DX, p[1], p[2]] for p in f['P']]
    return faces

def G16_hexcaps(px, py):
    """flat hex shoulders between the brass union hexes and the copper / body (visible steps)"""
    out = []
    for z, up, r0 in ((103.0, False, 1.5), (106.5, True, 2.0), (109.0, False, 2.0), (112.0, True, 1.5)):
        ang = [2 * math.pi * k / 6 for k in range(6)]
        for k in range(6):
            a, b = ang[k], ang[(k + 1) % 6]
            Q = [[px + r0 * math.cos(a), py + r0 * math.sin(a), z], [px + 2.4 * math.cos(a), py + 2.4 * math.sin(a), z], [px + 2.4 * math.cos(b), py + 2.4 * math.sin(b), z], [px + r0 * math.cos(b), py + r0 * math.sin(b), z]]
            nn = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0]))
            if (nn[2] > 0) != up: Q = Q[::-1]
            out.append({'role': 'brass', 'P': Q, 'N': [[0.0, 0.0, 1.0 if up else -1.0]] * 4})
    return out

def build(): return {'SM_C03_Cooling_A': cabinet_a()}

if __name__ == '__main__':
    import collections
    fs = build()['SM_C03_Cooling_A']; tri = sum(len(f['P']) - 2 for f in fs)
    print(len(fs), 'faces', tri, 'tris', dict(collections.Counter(f['role'] for f in fs)))
    P = np.concatenate([np.array(f['P']) for f in fs]); print('bbox', P.min(0), P.max(0))
