# ART-K01 cargo hold P03 (MissionFixtures/CargoBerths/Berth3) bay base candidate (Claude, 2026-11-21, user message, no contract).
# Two private display meshes in the PART-LOCAL frame of the parts they replace (UE cm about the part origin, as the source batch parts):
#   SM_K01_P03_SupportBed : formed hat channel for SupportBed / 2 / 3 (part_02840 / 02843 / 02846, one shared private mesh, 118 x 10 x 6.6 cm kept):
#       top web 1.2 thick (bearing face z +3.3 = world 29.6 unchanged), side walls 1.0, bottom returns turned in 2.0 x 0.8; at the aisle end (local +y)
#       the closure plate is set back 1.5 cm, so the head shows the plate thickness and both returns; the first 3 cm of the top web at the
#       aisle end is TrimSteel (the short edge the pallet skids slide over when they are set down / pulled out = the only wear).
#       (attempt 1 left the head open 4 cm deep: at the aisle camera it read as a dark hole and weakened the bearing edge)
#   SM_K01_P03_EndStop : end stop seat at the LatchBody2 position (part_02858, aisle-side fore corner), a saddle over the guide rail, run on to the
#       guide rail's aisle end (attempt 1 stayed at the old body, which the P03 plate hides from the aisle camera):
#       two cheeks + bridge (dark body mat_0253), bridge top 0.05 under the unchanged LatchLever; feet turned out along the rail with bolt heads and
#       two stepped gussets behind (mat_0252 bare metal); a replaceable contact pad (tan mat_0254) in a metal retainer frame on the pallet-side cheek:
#       pad face at local x -4.5 = the old body face (pallet clearance 1.5 cm unchanged), frame 0.5 behind the pad face, 0.3 cm shadow seam round the pad.
# Solids are unions of axis boxes on one cell grid (per mesh); a boundary quad is emitted for every grid rectangle where a solid cell meets an empty
# one (no merging -> no T-junctions); faces between two solid cells are dropped; down faces on the platform plane are dropped (hidden contact).
# UV0 / UV1 follow the source batch rule (raw metres r = (x, -y, z) / 100): UV0 = (-rx - ry, rx - rz + 1); UV1 = dominant axis (+-x: (-ry, rz),
# +-y: (rx, rz), +-z: (-ry, rx)).
# Usage: python p03_geom.py <out dir>
import sys, os, json
import numpy as np
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SLOTS = ['mat_0252', 'mat_0253', 'mat_0254', 'mat_0238']          # bare metal (bed / rail stock), dark fixture body, tan pad, TrimSteel (wear, bolts)
M252, M253, M254, M238 = range(4)
PLATFORM_LOCAL = {'bed': -3.3, 'stop': -6.2}                       # platform top (world z 23.0) in each part frame


def bed_boxes():
    B = []
    # hat section: top web 10 wide (bearing face z 3.3 = world 29.6, unchanged), walls 1.0, bottom flanges turned OUT to +-6 (the formed profile
    # reads in the silhouette of the head); the head is closed by a plate set back only 0.6 so the web, walls and flange ends stay flush and light
    B.append(((-5, 5), (-59, 56), (2.1, 3.3), M252))               # top web 1.2
    B.append(((-5, 5), (56, 59), (2.1, 3.3), M238))                # worn lead-in strip at the aisle end (short edge the skids slide over)
    B.append(((-5, -4), (-59, 59), (-2.5, 2.1), M252)); B.append(((4, 5), (-59, 59), (-2.5, 2.1), M252))   # walls 1.0
    B.append(((-6, -4), (-59, 59), (-3.3, -2.5), M252)); B.append(((4, 6), (-59, 59), (-3.3, -2.5), M252))  # bottom flanges turned out 2.0 x 0.8
    B.append(((-5, -4), (-59, 59), (-3.3, -2.5), M252)); B.append(((4, 5), (-59, 59), (-3.3, -2.5), M252))  # wall roots
    B.append(((-4, 4), (57.8, 58.4), (-3.3, 2.1), M252))           # head plate set back 0.6 (shadow seam round it)
    B.append(((-4, 4), (-59, -58.4), (-3.3, 2.1), M252))           # far end closed (hidden under the cases)
    return B


def stop_boxes():
    # local frame of LatchBody2 (origin world (-520, -174, 29.2)); the seat runs from the old body (y -7) to the aisle end of the guide rail
    # (y 13.7 = world Y -160.3, 0.3 short of the unchanged AlignmentMark), i.e. into the part the aisle camera sees past the P03 plate
    B = []; Y0, Y1 = -7.0, 13.7
    T = 6.15                                                         # bridge top, 0.05 under the LatchLever bottom (no coplanar contact)
    B.append(((-3.3, -2.45), (Y0, Y1), (-5.2, 7.4), M253))          # pallet-side cheek (guide rail face at x -2.3), raised as the pad holder
    B.append(((2.5, 4.5), (Y0, Y1), (-5.2, 5.0), M253))             # back cheek
    B.append(((-3.3, 4.5), (Y0, Y1), (5.0, T), M253))               # bridge over the guide rail (rail top z 4.4)
    B.append(((-4.5, -2.45), (-11.0, Y1), (-6.2, -5.2), M252))      # pallet-side foot, turned out along the rail
    B.append(((2.5, 9.0), (-11.0, Y1), (-6.2, -5.2), M252))         # back foot (CapacityPlate at x 10.2)
    for y0, y1 in ((-6.2, -5.0), (11.3, 12.5)):                      # stepped gussets behind the back cheek (the aisle one is seen past the plate)
        B.append(((4.5, 8.0), (y0, y1), (-5.2, -2.5), M253)); B.append(((4.5, 6.2), (y0, y1), (-2.5, 1.5), M253))
    for yb in (-9.0, 9.4): B.append(((6.0, 7.6), (yb - 0.8, yb + 0.8), (-5.2, -4.6), M238))       # bolt heads on the back foot
    for yb in (-9.0, 12.4): B.append(((-4.3, -2.7), (yb - 0.8, yb + 0.8), (-5.2, -4.6), M238))    # bolt heads on the pallet-side foot
    # retainer frame (bare metal, 0.7 proud of the cheek) round the pad window; pad in the window with a 0.3 cm seam, 0.5 proud of the frame
    fx0, fx1 = -4.0, -3.3
    # retainer: far-end and bottom strips only, so the pad's top, back edge (above the 7.4 holder) and aisle end stay visible from the aisle
    B.append(((fx0, fx1), (-5.2, -4.3), (-4.2, 7.4), M252)); B.append(((fx0, fx1), (-4.3, Y1), (-4.2, -3.3), M252))
    B.append(((-4.5, -3.3), (-4.0, Y1), (-3.0, 8.0), M254))         # contact pad (replaceable), face at x -4.5 = old body face (pallet gap 1.5),
    #                                                                 world z 26.2-37.2 = the skid end (skids z 30-43)
    return B


def build(boxes, floor_z):
    xs = sorted({v for b in boxes for v in b[0]}); ys = sorted({v for b in boxes for v in b[1]}); zs = sorted({v for b in boxes for v in b[2]})
    G = [np.array(xs), np.array(ys), np.array(zs)]; N = [len(g) - 1 for g in G]; mid = [(g[1:] + g[:-1]) / 2 for g in G]
    L = -np.ones(N, int)
    for (x0, x1), (y0, y1), (z0, z1), m in boxes:
        L[np.ix_((mid[0] > x0) & (mid[0] < x1), (mid[1] > y0) & (mid[1] < y1), (mid[2] > z0) & (mid[2] < z1))] = m
    quads = []
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        for s in range(N[ax] + 1):
            for sign in (1, -1):
                ins = s - 1 if sign > 0 else s; oth = s if sign > 0 else s - 1
                if ins < 0 or ins >= N[ax]: continue
                A = np.take(L, ins, axis=ax); B = np.take(L, oth, axis=ax) if 0 <= oth < N[ax] else -np.ones_like(A)
                for a0, b0 in np.argwhere((A >= 0) & (B < 0)):
                    if ax == 2 and sign < 0 and abs(G[2][s] - floor_z) < 1e-9: continue      # hidden contact face on the platform
                    Q = []
                    for ua, vb in ((a0, b0), (a0 + 1, b0), (a0 + 1, b0 + 1), (a0, b0 + 1)):
                        q = [0.0] * 3; q[ax] = G[ax][s]; q[u] = G[u][ua]; q[v] = G[v][vb]; Q.append(q)
                    Q = np.array(Q); n = np.cross(Q[1] - Q[0], Q[2] - Q[0])
                    if n[ax] * sign < 0: Q = Q[::-1]
                    quads.append((Q, int(A[a0, b0]), ax, sign))
    V, F, MAT, U0, U1, NRM = [], [], [], [], [], []
    key = {}
    for Q, m, ax, sign in quads:
        idx = []
        for p in Q:
            k = tuple(np.round(p, 6))
            if k not in key: key[k] = len(V); V.append(p)
            idx.append(key[k])
        n = np.zeros(3); n[ax] = sign
        r = np.array([[p[0], -p[1], p[2]] for p in Q]) / 100.0; rn = np.array([n[0], -n[1], n[2]])
        uv0 = np.c_[-r[:, 0] - r[:, 1], r[:, 0] - r[:, 2] + 1]
        dax = int(np.argmax(np.abs(rn))); uv1 = {0: np.c_[-r[:, 1], r[:, 2]], 1: np.c_[r[:, 0], r[:, 2]], 2: np.c_[-r[:, 1], r[:, 0]]}[dax]
        for tri in ((0, 1, 2), (0, 2, 3)):
            F.append([idx[t] for t in tri]); MAT.append(m); U0.append(uv0[list(tri)]); U1.append(uv1[list(tri)]); NRM.append(n)
    return {'V': np.array(V, float), 'F': np.array(F, int), 'MAT': np.array(MAT, int), 'UV0': np.array(U0, float), 'UV1': np.array(U1, float), 'N': np.array(NRM, float)}


MAN = json.load(open(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\import-manifest.json', encoding='utf-8')); P = {p['id']: p for p in MAN['parts']}
MESHES = {'SM_K01_P03_SupportBed': (build(bed_boxes(), PLATFORM_LOCAL['bed']), ['part_02840', 'part_02843', 'part_02846']),
          'SM_K01_P03_EndStop': (build(stop_boxes(), PLATFORM_LOCAL['stop']), ['part_02858'])}
REP = {}
allV, allF, allM = [], [], []
for name, (g, parts) in MESHES.items():
    np.savez(os.path.join(OUT, name + '.npz'), SLOTS=np.array(SLOTS), **g)
    REP[name] = {'triangles': int(len(g['F'])), 'vertices': int(len(g['V'])), 'boundsLocal': [g['V'].min(0).round(3).tolist(), g['V'].max(0).round(3).tolist()], 'replaces': parts,
                 'slotsUsed': sorted({SLOTS[m] for m in g['MAT']})}
    for pid in parts:
        o = np.array(P[pid]['origin']); off = sum(len(v) for v in allV); allV.append(g['V'] + o); allF.append(g['F'] + off); allM.append(g['MAT'])
        REP[name].setdefault('sourceParts', {})[pid] = {'origin': np.round(o, 4).tolist(), 'boundsMin': P[pid]['boundsMin'], 'boundsMax': P[pid]['boundsMax'], 'slots': P[pid]['slots'], 'triangles': P[pid]['triangles'], 'fbx': P[pid]['fbx']}
np.savez(os.path.join(OUT, 'scene-candidate.npz'), V=np.concatenate(allV), F=np.concatenate(allF), MAT=np.concatenate(allM), NAMES=np.array(SLOTS), HIDE=np.array(['part_02840', 'part_02843', 'part_02846', 'part_02858']))
json.dump(REP, open(os.path.join(OUT, 'geom-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P03_GEOM', {k: (v['triangles'], v['boundsLocal']) for k, v in REP.items()})
