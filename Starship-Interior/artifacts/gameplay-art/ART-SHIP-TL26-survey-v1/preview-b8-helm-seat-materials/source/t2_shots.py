# TL26 helm seat B8, material previews A / B (Claude): render-only material sets on the frozen B8 grey geometry (candidate-b8-helm-seat-grey, 2da02afb); no geometry, no FBX.
#   A  fine woven fabric on the pads (cushion, back, headrest), matte composite shell, rubber-wrapped armrest pads
#   B  wipe-clean fine-grain soft skin on the pads and the armrest pads, the same thin shell, a deeper rubber where the palm rests (front of the armrest pad)
#   both: the TL-26 cabin palette (staging-p0 swatches: liner, seat, console, alloy, gasket); yellow (rail) only on the grip band between the two grooves, as before
# Two shots per set, identical between the sets: the engineering camera r2-helm-walk-in (poses of its capture) and one front-oblique close view of the seat.
# Usage: python t2_shots.py <B8 work pieces.npz> <inspection-plan.json> <swatches.json> <out json>
import sys, json
import numpy as np
NPZ, PLAN, SWP, OUTP = sys.argv[1:5]
D = np.load(NPZ); n = D['n']; off = np.r_[0, np.cumsum(n)]; part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); PT = 'SM_TL26_HelmSeat'
SW = json.load(open(SWP, encoding='utf-8'))['zones']; C = lambda z: SW[z]['srgb']
seat = np.flatnonzero(part == PT); ca = np.array([D['pts'][off[i]:off[i + 1]].mean(0)[0] - 1010.0 for i in seat])
# the palm rests on the armrest pad from here forward (seat frame a, cm)
PALM_A = 7.0
def group(i, a, var):
    p, z = piece[i], zone[i]
    if p in ('shell_soft', 'headrest_shell_soft'): return 'shell'
    if p in ('cushion_soft', 'back_pad_soft', 'headrest_pad_soft'): return 'pad'
    if p == 'armrest_pad_soft':
        if z == 'rail': return 'grip_band'
        return 'arm_palm' if (var == 'B' and a >= PALM_A) else 'arm'
    if p in ('spine_bolt', 'swivel_bolt', 'swivel_seal_rnd', 'armrest_root_bolt'): return 'dark'
    return 'metal'
SPEC = {
 'A': {'shell': {'srgb': C('liner'), 'rough': 0.62, 'bump': {'type': 'noise', 'periodCm': 0.6, 'strength': 0.04}, 'note': 'matte composite, liner colour'},
       'pad': {'srgb': C('seat'), 'rough': 0.93, 'sheen': 0.45, 'bump': {'type': 'weave', 'periodCm': 0.3, 'strength': 0.12}, 'note': 'fine woven fabric, seat colour'},
       'arm': {'srgb': C('console'), 'rough': 0.62, 'bump': {'type': 'noise', 'periodCm': 0.25, 'strength': 0.08}, 'note': 'rubber wrap, console colour'},
       'grip_band': {'srgb': C('rail'), 'rough': 0.6, 'bump': {'type': 'noise', 'periodCm': 0.25, 'strength': 0.08}, 'note': 'the existing yellow grip cue, rubber'},
       'metal': {'srgb': C('alloy'), 'rough': 0.4, 'metal': 0.9, 'note': 'satin alloy'}, 'dark': {'srgb': C('gasket'), 'rough': 0.85, 'note': 'seals and bolt heads'}},
 'B': {'shell': {'srgb': C('liner'), 'rough': 0.62, 'bump': {'type': 'noise', 'periodCm': 0.6, 'strength': 0.04}, 'note': 'the same thin shell as A'},
       'pad': {'srgb': C('seat'), 'rough': 0.46, 'coat': 0.15, 'bump': {'type': 'grain', 'periodCm': 0.18, 'strength': 0.18}, 'note': 'wipe-clean fine-grain soft skin, seat colour'},
       'arm': {'srgb': C('seat'), 'rough': 0.46, 'coat': 0.15, 'bump': {'type': 'grain', 'periodCm': 0.18, 'strength': 0.18}, 'note': 'the same soft skin on the armrest pad'},
       'arm_palm': {'srgb': [0.065, 0.07, 0.075], 'rough': 0.72, 'bump': {'type': 'noise', 'periodCm': 0.2, 'strength': 0.14}, 'note': 'deeper rubber where the palm rests (armrest pad a >= 7 cm, the yellow band excluded)'},
       'grip_band': {'srgb': C('rail'), 'rough': 0.6, 'bump': {'type': 'noise', 'periodCm': 0.25, 'strength': 0.08}, 'note': 'the existing yellow grip cue, rubber'},
       'metal': {'srgb': C('alloy'), 'rough': 0.4, 'metal': 0.9, 'note': 'satin alloy'}, 'dark': {'srgb': C('gasket'), 'rough': 0.85, 'note': 'seals and bolt heads'}}}
SETS = {}
for var in ('A', 'B'):
    G = {}
    for i, a in zip(seat, ca): G.setdefault(group(i, a, var), []).append(int(i))
    assert set(G) <= set(SPEC[var]), (var, set(G) - set(SPEC[var])); SETS[var] = {'groups': G, 'materials': SPEC[var]}
plan = json.load(open(PLAN, encoding='utf-8')); CP = {s['name']: s for s in plan['shots']}['r2-helm-walk-in']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in CP['transforms'].items()}
def around(target, az, el, dist):
    a, e = np.radians(az), np.radians(el); d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]); return [round(float(v), 2) for v in np.array(target) + dist * d]
KEY = {'pos': [1015.0, -455.0, 165.0], 'at': [1005.0, -230.0, 75.0], 'size': 170.0, 'w': 2.4e6}; FILL = {'pos': [1120.0, 60.0, 110.0], 'at': [1005.0, -230.0, 75.0], 'size': 240.0, 'w': 5.0e5}
CKEY = {'pos': [1075.0, -330.0, 190.0], 'at': [1000.0, -230.0, 80.0], 'size': 90.0, 'w': 6.0e5}; S = []
IC = 'SM_TL26_Interior_Crew'; DET = {'pedestal': [{'part': IC, 'pieces': ['helm_seat_pedestal']}]}
for var in ('A', 'B'):
    S.append({'name': 'walkin', 'kind': 'mat', 'matset': var, 'light': 'cabin', 'key': CKEY, 'tags': ['cand' + var], 'eye': CP['eye'], 'target': CP['target'], 'hfov': CP['hfov'], 'xf': xf, 'hide': ['SM_TL26_Glass'], 'exposure': -0.5,
              'note': 'engineering camera r2-helm-walk-in, poses of its capture; the ship in its swatch material, the seat in material set %s; preview room lights plus a soft key in the cabin' % var})
    T = [1004.0, -236.0, 77.0]
    S.append({'name': 'close_front_oblique', 'kind': 'mat', 'matset': var, 'light': 'studio', 'key': KEY, 'fill': FILL, 'world': 0.35, 'tags': ['cand' + var], 'eye': around(T, -40.0, 2.0, 250.0), 'target': T, 'hfov': 40.0, 'show': ['pedestal'], 'noGround': True, 'exposure': 0.0,
              'note': 'front oblique close view from port: headrest edge, cushion front roll, armrest pad, grip and root; seat with its pedestal, soft side light'})
json.dump({'placements': 'walkin: poses of the engineering capture; close view: the seat alone at t0', 'details': {k: {'select': v} for k, v in DET.items()}, 'matsets': SETS, 'shots': S}, open(OUTP, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('shots', len(S), {v: {g: len(f) for g, f in SETS[v]['groups'].items()} for v in SETS})
