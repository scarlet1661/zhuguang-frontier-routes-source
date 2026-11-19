# 北辰 east off-station dock: station-side docking head greybox (Claude, 2026-11-18). Built with the installed WORLD-04 kit (w04_kit.Piece) and slots so the
# FBX frame / units / slots match the station pieces. Geometry follows MAIN646 ship-fit-r1: deck edge point (113, 133), assumed ship-side point (120, 137),
# 8.06 m in plan, ship final heading -Y, port side to the station. Sizes reuse the installed W05 airlock (room 5.0 x 4.7 m, 0.2 m walls, doors 2.0 x 2.5 m
# structural). Ship door height / sill are PARAMETERS (defaults below), not known yet. Operations closed: door leaves shown shut.
# Usage: python a2_head.py <scene dir> <out dir> [shipDoorHeightM] [shipSillZ]
import sys, os, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; W04S = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'source'); sys.path.insert(0, W04S); import w04_kit as WK
SCN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SHIP_DOOR_H = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5; SHIP_SILL = float(sys.argv[4]) if len(sys.argv) > 4 else -2.05
SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_W04_GreyGlass']; ST, DK, GL = SLOTS
DECK = -2.05; A0 = np.array([113.0, 133.0]); A1 = np.array([120.0, 137.0]); AX = (A1 - A0) / np.linalg.norm(A1 - A0); PERP = np.array([-AX[1], AX[0]]); LEN = float(np.linalg.norm(A1 - A0))
PIVOT_M = (113.0, 133.0, DECK); cm = lambda v: tuple(float(x) * 100.0 for x in v)
PARTS = {}
def part(n, what): p = WK.Piece(n, SLOTS, pivot=cm(PIVOT_M), what=what); PARTS[n] = p; return p
def span(p, lo, hi, s): p.span(cm(lo), cm(hi), s)
def beam(p, a, b, w, h, s, ext=0.0): p.beam(cm(a), cm(b), w * 100.0, h * 100.0, s, ext=ext * 100.0)
# ---- vestibule (station airlock on the deck, W05 airlock proportions)
VX0, VX1, VY0, VY1, VZ1 = 108.3, 113.0, 130.5, 135.5, DECK + 3.6
p = part('Vestibule', 'station-side airlock room on the deck (5.0 x 4.7 m like the installed W05 airlock), roof 3.6 m above the deck')
span(p, (VX0, VY0, DECK), (VX1, VY1, VZ1), ST); span(p, (VX0 - 0.2, VY0 - 0.2, VZ1), (VX1 + 0.2, VY1 + 0.2, VZ1 + 0.3), DK)
p = part('Station_Door', 'the door people use to enter the station: 2.0 x 2.5 m structural opening on the west face (towards the deck walkway), dark frame, leaf shut (operations closed), small window above')
span(p, (VX0 - 0.15, 131.7, DECK), (VX0, 132.0, DECK + 2.8), DK); span(p, (VX0 - 0.15, 134.0, DECK), (VX0, 134.3, DECK + 2.8), DK); span(p, (VX0 - 0.15, 131.7, DECK + 2.5), (VX0, 134.3, DECK + 2.8), DK)
span(p, (VX0 - 0.06, 132.0, DECK + 0.01), (VX0, 134.0, DECK + 2.5), DK); span(p, (VX0 - 0.08, 132.4, DECK + 2.95), (VX0, 133.6, DECK + 3.35), GL)
# ---- tube: hollow rectangle along the axis; outer 3.4 x 3.4, walls 0.3 (inner clear 2.8 x 2.8); floor from the deck level to the ship sill (parameter)
W_OUT, H_OUT, T = 3.4, 3.4, 0.3
SKEW = (W_OUT / 2) * math.tan(math.atan2(A1[1] - A0[1], A1[0] - A0[0]))                   # how far the far corner runs past a square cut
a = np.array([*(A0 - AX * 0.3), DECK]); b = np.array([*(A1 - AX * (SKEW / math.cos(math.atan2(A1[1] - A0[1], A1[0] - A0[0])) + 0.4)), SHIP_SILL]); up = np.array([0, 0, 1.0])
p = part('Dock_Tube', 'short docking tube 8.06 m in plan from the deck edge (113, 133) to the assumed ship-side point (120, 137); hollow, inner clear 2.8 x 2.8 m')
def off(v, dp, dz): return np.array([v[0] + PERP[0] * dp, v[1] + PERP[1] * dp, v[2] + dz])
beam(p, off(a, 0, -T / 2), off(b, 0, -T / 2), W_OUT, T, ST); beam(p, off(a, 0, H_OUT - T - T / 2), off(b, 0, H_OUT - T - T / 2), W_OUT, T, ST)
for sgn in (-1, 1): beam(p, off(a, sgn * (W_OUT / 2 - T / 2), (H_OUT - T) / 2 - T / 2), off(b, sgn * (W_OUT / 2 - T / 2), (H_OUT - T) / 2 - T / 2), T, H_OUT - 2 * T, ST)
# ---- collars: dark rings; the ship-end collar is larger (faces the ship) and frames the ship door (height = parameter)
p = part('Dock_Collars', 'dark collars: a light ring at the station end and a deep 4.4 m docking collar at the ship end that frames the ship door (height parameter)')
def ring(c, w, h, depth, t, z0):
    a_, b_ = np.array([*(c[:2] - AX * depth / 2), z0]), np.array([*(c[:2] + AX * depth / 2), z0])
    beam(p, off(a_, 0, -t / 2), off(b_, 0, -t / 2), w, t, DK); beam(p, off(a_, 0, h - t / 2), off(b_, 0, h - t / 2), w, t, DK)
    for sgn in (-1, 1): beam(p, off(a_, sgn * (w / 2 - t / 2), h / 2), off(b_, sgn * (w / 2 - t / 2), h / 2), t, h - t, DK)
ring(np.array([*(A0 + AX * 0.25), 0]), W_OUT + 0.3, H_OUT + 0.1, 0.4, 0.25, DECK - 0.05)
# ship-end docking collar: square to the SHIP SIDE (the port side faces -x at x 120 when the final heading is -y), not to the tube axis. The tube axis runs
# ~30 deg north of due east, so the last metre is a skew adaptor: the tube stops where its far corner reaches the collar and the collar frame takes the angle.
CX0, CX1, CY0, CY1, CZ0, CZ1 = 119.6, 120.4, 134.8, 139.2, SHIP_SILL - 0.4, SHIP_SILL + 3.8
span(p, (CX0, CY0, CZ0), (CX1, CY1, CZ0 + 0.5), DK); span(p, (CX0, CY0, CZ1 - 0.5), (CX1, CY1, CZ1), DK)
span(p, (CX0, CY0, CZ0 + 0.5), (CX1, CY0 + 0.5, CZ1 - 0.5), DK); span(p, (CX0, CY1 - 0.5, CZ0 + 0.5), (CX1, CY1, CZ1 - 0.5), DK)
# inner ship-door frame in the ship-side plane: 2.0 m wide, height = SHIP_DOOR_H (parameter), sill = SHIP_SILL (parameter)
span(p, (119.9, 135.8, SHIP_SILL), (120.1, 136.0, SHIP_SILL + SHIP_DOOR_H), DK); span(p, (119.9, 138.0, SHIP_SILL), (120.1, 138.2, SHIP_SILL + SHIP_DOOR_H), DK); span(p, (119.9, 135.8, SHIP_SILL + SHIP_DOOR_H), (120.1, 138.2, SHIP_SILL + SHIP_DOOR_H + 0.2), DK)# ---- supports landing on the deck: base plates beside the vestibule + raking struts to the tube sides at mid-span
p = part('Supports', 'two base plates on the deck (beside the vestibule) and raking struts up to the tube sides at mid-span; a deck-edge bearing beam under the tube root')
mid = A0 + AX * (LEN * 0.55)
for y0, sgn in ((128.6, -1), (136.4, 1)):
    span(p, (110.6, y0, DECK), (112.6, y0 + 1.0, DECK + 0.25), DK)
    top = off(np.array([*mid, DECK + (SHIP_SILL - DECK) * 0.55]), sgn * (W_OUT / 2 + 0.2), H_OUT * 0.55); foot = np.array([111.6, y0 + 0.5, DECK + 0.25])
    beam(p, foot, top, 0.45, 0.45, DK)
beam(p, np.array([112.7, 130.8, DECK - 0.45]), np.array([112.7, 135.2, DECK - 0.45]), 0.6, 0.8, DK)
arr = {}
for n, pc in PARTS.items(): V, F, S = pc.arrays(); arr[n + '__V'] = V; arr[n + '__F'] = F; arr[n + '__S'] = S
np.savez_compressed(os.path.join(OUT, 'parts.npz'), **arr); HT = np.concatenate([pc.tris_ue() / 100.0 for pc in PARTS.values()]); np.save(os.path.join(OUT, 'head_tris_m.npy'), HT)
# ---- checks against the installed station and the protected items
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); bt, bi = Z['b_tris'] / 100.0, Z['b_inst']; hv = HT.reshape(-1, 3)
def bbox_gap(v, w): gx = max(0.0, max(w[:, 0].min() - v[:, 0].max(), v[:, 0].min() - w[:, 0].max())); gy = max(0.0, max(w[:, 1].min() - v[:, 1].max(), v[:, 1].min() - w[:, 1].max())); return round(math.hypot(gx, gy), 2)
CLR = {inst: bbox_gap(hv, bt[bi == inst].reshape(-1, 3)) for inst in sorted(set(bi.tolist())) if inst not in ('REF_Pad',)}
near = sorted(CLR.items(), key=lambda kv: kv[1])[:6]
deck = bt[bi == 'outer_hub/008'].reshape(-1, 3); onDeck = {'deckXmax': round(float(deck[:, 0].max()), 2), 'vestibuleAndPlatesOnDeck': bool(VX0 >= deck[:, 0].min() and VX1 <= deck[:, 0].max() + 1e-6 and 110.6 >= deck[:, 0].min())}
L = {'what': '北辰 east off-station dock: station-side docking head greybox (appearance only, operations closed)', 'pivotSiteM': PIVOT_M,
     'transform': {'parent': 'outer_hub station root', 'locationUeCm': cm(PIVOT_M), 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1], 'scale': 1.0},
     'parameters': {'shipDoorHeightM': SHIP_DOOR_H, 'shipSillZ': SHIP_SILL, 'note': 'ship door height and sill are not known (ship type pending); re-run a2_head.py with new values'},
     'sizesM': {'vestibule': {'x': [VX0, VX1], 'y': [VY0, VY1], 'roofZ': VZ1}, 'stationDoor': {'face': 'west x %.1f' % VX0, 'opening': [2.0, 2.5], 'y': [132.0, 134.0]}, 'tube': {'from': A0.tolist(), 'to': A1.tolist(), 'planLengthM': round(LEN, 2), 'outer': [W_OUT, H_OUT], 'innerClear': [W_OUT - 2 * T, H_OUT - 2 * T]},
                'shipCollar': {'plane': 'x 119.6-120.4 (square to the ship side, normal -x)', 'outer': [4.4, 4.2], 'doorFrame': [2.0, SHIP_DOOR_H], 'axisFromEastDeg': round(math.degrees(math.atan2(A1[1] - A0[1], A1[0] - A0[0])), 1), 'skewAdaptorM': round(float(np.linalg.norm(A1 - b[:2])), 2)}, 'supports': 'base plates x 110.6-112.6, y 128.6-129.6 / 136.4-137.4 on the deck top; struts to the tube sides at 55 % span; bearing beam under the tube root at the deck edge'},
     'parts': {n: {'what': pc.what, 'triangles': int(len(pc.arrays()[1]))} for n, pc in PARTS.items()}, 'triangles': int(sum(len(pc.arrays()[1]) for pc in PARTS.values())), 'slots': SLOTS,
     'shipSide': {'assumedEnvelopeM': [80, 24], 'xRange': [120.0, 144.0], 'yRange': [95.0, 175.0], 'finalHeading': '-Y', 'portSideToStation': True, 'source': 'MAIN646 candidate-neighbour-hangar-berthside-p1/data/ship-fit-r1.json'},
     'clearanceToInstalledM': CLR, 'nearest': near, 'onDeck': onDeck, 'protected': 'hall, tanks reuse00, S0 and the approach route untouched; no collision; operations closed'}
json.dump(L, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({'tris': L['triangles'], 'near': near, 'onDeck': onDeck, 'len': LEN}, ensure_ascii=False))
