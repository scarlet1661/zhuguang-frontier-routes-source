# 北辰 neighbour hangar greybox (Claude, 2026-11-18): parts built with the installed WORLD-04 kit (w04_kit.Piece box / span / beam, read only from
# ART-WORLD-04 staging-p0/source) so the FBX frame, units and grey slots match the installed station pieces. All numbers below are site UE metres
# (x = docked-ship forward, y = right, z up; deck top -2.05 m), converted to cm for the kit. Pivot = opening floor centre (-149, 60, -2.05) m.
# Writes parts.npz (per part: author-frame cm relative to the pivot) and layout.json (dimensions, transform, ship fit, clearances).
# Usage: python a2_hangar.py <scene dir> <out dir>
import sys, os, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; W04S = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'source')
sys.path.insert(0, W04S); import w04_kit as WK
SCN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_W04_GreyPanel']; ST, DK, PN = SLOTS
DECK = -2.05; PIVOT_M = (-149.0, 60.0, DECK); cm = lambda v: tuple(float(x) * 100.0 for x in v)
# ---------------------------------------------------------------- dimensions (m)
X0, X1 = -149.0, -111.0; Y0, Y1 = 49.0, 71.0; T = 1.0; H_IN = 12.0; ROOF0 = DECK + H_IN; OPEN_H = 11.0; APRON = 12.0
D = {'outer': [X0, X1, Y0, Y1], 'inner': [X0, X1 - T, Y0 + T, Y1 - T], 'innerClearM': {'depth': round(X1 - T - X0, 2), 'width': round(Y1 - Y0 - 2 * T, 2), 'height': H_IN}, 'openingClearM': {'width': round(Y1 - Y0 - 2 * T, 2), 'height': OPEN_H},
     'apronM': APRON, 'deckTopM': DECK, 'roofUndersideM': ROOF0}
PARTS = {}
def part(name, what):
    p = WK.Piece(name, SLOTS, pivot=cm(PIVOT_M), what=what); PARTS[name] = p; return p
def span(p, lo, hi, s): p.span(cm(lo), cm(hi), s)
p = part('Floor_Apron', 'deck slab: 12 m apron outside the opening + the hangar floor, top at the station deck level')
span(p, (X0 - APRON, Y0, DECK - 0.8), (X1, Y1, DECK), ST)
p = part('Wall_South', 'side wall (seen from the arrival view); dark plinth band and six proud ribs every 6 m give the depth')
span(p, (X0, Y0, DECK), (X1, Y0 + T, ROOF0), ST); span(p, (X0 + 0.9, Y0 - 0.2, DECK), (X1 - 0.1, Y0, DECK + 2.5), DK)
for x in np.arange(X0 + 6.0, X1 - 1.0, 6.0): span(p, (x - 0.4, Y0 - 0.5, DECK), (x + 0.4, Y0 - 0.2, ROOF0), DK)
p = part('Wall_North', 'side wall towards the tanks')
span(p, (X0, Y1 - T, DECK), (X1, Y1, ROOF0), ST); span(p, (X0 + 0.9, Y1, DECK), (X1 - 0.1, Y1 + 0.2, DECK + 2.5), DK)
for x in np.arange(X0 + 6.0, X1 - 1.0, 6.0): span(p, (x - 0.4, Y1 + 0.2, DECK), (x + 0.4, Y1 + 0.5, ROOF0), DK)
p = part('Wall_Back', 'back wall facing the station; light inner panel so the far end reads through the opening')
span(p, (X1 - T, Y0 + T, DECK), (X1, Y1 - T, ROOF0), ST); span(p, (X1 - T - 0.05, Y0 + 2.0, DECK + 1.0), (X1 - T, Y1 - 2.0, DECK + 9.0), PN)
p = part('Roof', 'roof slab, 0.5 m overhang')
span(p, (X0 - 0.5, Y0 - 0.5, ROOF0), (X1 + 0.5, Y1 + 0.5, ROOF0 + 1.0), ST)
p = part('Portal', 'dark opening frame: lintel and two jambs; clear opening 20 x 11 m')
span(p, (X0 - 0.8, Y0 - 0.2, DECK + OPEN_H), (X0, Y1 + 0.2, ROOF0 + 1.0), DK); span(p, (X0 - 0.8, Y0 - 0.2, DECK), (X0, Y0 + T, DECK + OPEN_H), DK); span(p, (X0 - 0.8, Y1 - T, DECK), (X0, Y1 + 0.2, DECK + OPEN_H), DK)
p = part('Floor_Marks', 'parking rectangle (light) inside and a lead-in stripe across the apron: where the ship stops')
span(p, (X0 + 4.0, 54.5, DECK - 0.01), (X1 - 4.0, 65.5, DECK + 0.05), PN); span(p, (X0 - APRON + 1.0, 59.7, DECK - 0.01), (X0 + 3.5, 60.3, DECK + 0.05), PN)
p = part('Bridge', 'link to the station: 6 m deck bridge with solid parapets from the back wall to the DeckNorth west edge (x -104)')
span(p, (X1, 62.0, DECK - 0.8), (-104.0, 68.0, DECK), ST); span(p, (X1, 62.0, DECK), (-104.0, 62.3, DECK + 1.1), DK); span(p, (X1, 67.7, DECK), (-104.0, 68.0, DECK + 1.1), DK)
p = part('Truss', 'under-floor truss: chord and diagonals from the hangar floor to the DeckNorth underside')
for y in (63.0, 67.0):
    p.beam(cm((-120.0, y, DECK - 0.8)), cm((-104.5, y, DECK - 2.0)), 50, 50, DK); p.beam(cm((-120.0, y, DECK - 4.0)), cm((-104.5, y, DECK - 2.0)), 50, 50, DK); p.beam(cm((-120.0, y, DECK - 0.8)), cm((-120.0, y, DECK - 4.0)), 50, 50, DK)
p.beam(cm((-120.0, 63.0, DECK - 4.0)), cm((-120.0, 67.0, DECK - 4.0)), 50, 50, DK)
arr = {}
for n, pc in PARTS.items():
    V, F, S = pc.arrays(); arr[n + '__V'] = V; arr[n + '__F'] = F; arr[n + '__S'] = S
np.savez_compressed(os.path.join(OUT, 'parts.npz'), **arr)
UE = {n: pc.tris_ue() / 100.0 for n, pc in PARTS.items()}; ALL = np.concatenate(list(UE.values()))      # site metres
# ---------------------------------------------------------------- ship fit (installed C-03 bindings outerSkin + W04 K-01 box)
BIND = os.path.join(GAME, 'Starship-Unreal-Lab', 'Content', 'Vessels', 'C03', 'bindings.json'); SK = np.array(json.load(open(BIND, encoding='utf-8'))['scene']['outerSkin']['vertices'], float) / 100.0
ORIG = (-126.0, 60.0); C3 = {'length': round(float(np.ptp(SK[:, 0])), 2), 'width': round(float(np.ptp(SK[:, 1])), 2), 'heightAboveGround': round(float(SK[:, 2].max()) + 2.60, 2)}
c3x = [ORIG[0] + SK[:, 0].min(), ORIG[0] + SK[:, 0].max()]; c3y = [ORIG[1] + SK[:, 1].min(), ORIG[1] + SK[:, 1].max()]
inner = D['inner']; FIT = {'C03': {'source': 'Content/Vessels/C03/bindings.json scene.outerSkin', 'sha256': sha(BIND), 'size': C3, 'parkedOriginSiteM': ORIG, 'yawDeg': 0, 'xRange': [round(v, 2) for v in c3x], 'yRange': [round(v, 2) for v in c3y],
       'clearM': {'toBackWall': round(inner[1] - c3x[1], 2), 'tailInsideOpening': round(c3x[0] - X0, 2), 'toSouthWall': round(c3y[0] - inner[2], 2), 'toNorthWall': round(inner[3] - c3y[1], 2), 'underRoof': round(H_IN - C3['heightAboveGround'], 2), 'underLintel': round(OPEN_H - C3['heightAboveGround'], 2)}},
       'K01box': {'source': 'W04 reference ship box REF_Ship (-9.00..9.05, -3.62..3.62, -1.65..2.84 m)', 'size': [18.05, 7.24, 4.49], 'fitsWithMarginM': {'length': round(D['innerClearM']['depth'] - 18.05, 2), 'width': round(D['innerClearM']['width'] - 7.24, 2)}}}
# ---------------------------------------------------------------- clearances to installed pieces (horizontal, from the hangar's own vertices to each instance's vertices)
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); bt, bi = Z['b_tris'] / 100.0, Z['b_inst']; hv = ALL.reshape(-1, 3)
from collections import defaultdict
CLR = {}
hull_xy = hv[:, :2]; hx0, hx1, hy0, hy1 = hull_xy[:, 0].min(), hull_xy[:, 0].max(), hull_xy[:, 1].min(), hull_xy[:, 1].max()
for inst in sorted(set(bi.tolist())):
    if inst in ('REF_Pad',): continue
    v = bt[bi == inst].reshape(-1, 3); dx = np.maximum(0, np.maximum(hx0 - v[:, 0], v[:, 0] - hx1)); dy = np.maximum(0, np.maximum(hy0 - v[:, 1], v[:, 1] - hy1)); d = np.hypot(dx, dy)
    CLR[inst] = round(float(d.min()), 2)
near = sorted(CLR.items(), key=lambda kv: kv[1])[:6]
# overlap: any installed vertex strictly inside the hangar's overall box (except DeckNorth, which the bridge / truss meet at its edge)
inside = {inst: int(((bt[bi == inst].reshape(-1, 3)[:, 0] > hx0 + 0.01) & (bt[bi == inst].reshape(-1, 3)[:, 0] < hx1 - 0.01) & (bt[bi == inst].reshape(-1, 3)[:, 1] > hy0 + 0.01) & (bt[bi == inst].reshape(-1, 3)[:, 1] < hy1 - 0.01)).sum()) for inst in set(bi.tolist()) if inst != 'REF_Pad'}
inside = {k: v for k, v in inside.items() if v}
KEEP = {'approachCorridor': {'source': 'ART-WORLD-04 contract keep-clear (memory of MAIN425): approach X +-500 m, Y +-45 m, Z -5..35 m', 'hangarSouthFaceY': Y0, 'ribsY': Y0 - 0.5, 'gapToCorridorM': round(Y0 - 0.5 - 45.0, 2)},
        'pad': {'keepClear': 'X +-70, Y +-60 m', 'gapM': round(-70.0 - X1, 2)}, 'buoys': 'approach buoys at x -101 / -251 / -401, y +-48 m (outer_hub/028-033)'}
L = {'what': '北辰 neighbour hangar greybox (appearance only, operations closed)', 'pivotSiteM': PIVOT_M, 'transform': {'parent': 'the outer_hub station root (same root as the outer_hub/*** rows)', 'locationUeCm': cm(PIVOT_M), 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1], 'scale': 1.0},
     'dimensions': D, 'parts': {n: {'what': pc.what, 'triangles': int(len(pc.arrays()[1]))} for n, pc in PARTS.items()}, 'triangles': int(sum(len(pc.arrays()[1]) for pc in PARTS.values())), 'slots': SLOTS,
     'shipFit': FIT, 'clearanceToInstalledM': CLR, 'nearest': near, 'installedVerticesInsideHangarBox': inside, 'keepClear': KEEP,
     'kit': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0/source/w04_kit.py', 'sha256': sha(os.path.join(W04S, 'w04_kit.py'))}}
json.dump(L, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.save(os.path.join(OUT, 'hangar_tris_m.npy'), ALL)
print(json.dumps({'tris': L['triangles'], 'fit': FIT['C03']['clearM'], 'K01': FIT['K01box']['fitsWithMarginM'], 'nearest': near, 'inside': inside, 'keep': KEEP['approachCorridor']['gapToCorridorM']}, ensure_ascii=False))
