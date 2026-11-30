# TL26 helm seat round 2 (Claude): grey shots. One mid-grey material and one soft side light for every frame.
#   40_front_oblique  R1 | new, same camera, same scale, same light, the whole seat with its pedestal
#   41_front, 42_side, 43_rear_oblique, 44_front_low   the new seat from four sides (front: shoulder / waist; side: headrest and cushion thickness; rear oblique: neck plate and
#                     shell back; front low: how the armrests come out of the pan)
#   walkin            the engineering camera r2-helm-walk-in with the poses of its capture, whole ship, grey; the cabin's preview lights plus the same soft key in the cabin
# Usage: python t1_shots.py <inspection-plan.json> <out json>
import sys, json
import numpy as np
plan = json.load(open(sys.argv[1], encoding='utf-8')); C = {s['name']: s for s in plan['shots']}['r2-helm-walk-in']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in C['transforms'].items()}
IC = 'SM_TL26_Interior_Crew'; DET = {'seat': [{'part': 'SM_TL26_HelmSeat', 'pieces': ['']}, {'part': IC, 'pieces': ['helm_seat_pedestal']}]}; S = []
KEY = {'pos': [1015.0, -455.0, 165.0], 'at': [1005.0, -230.0, 75.0], 'size': 170.0, 'w': 2.4e6}; FILL = {'pos': [1120.0, 60.0, 110.0], 'at': [1005.0, -230.0, 75.0], 'size': 240.0, 'w': 5.0e5}
def g(name, eye, target, hfov, note, tags=('cand',)):
    S.append({'name': name, 'kind': 'grey', 'grey': 'mid', 'light': 'studio', 'key': KEY, 'fill': FILL, 'world': 0.35, 'tags': list(tags), 'eye': eye, 'target': target, 'hfov': hfov, 'show': ['seat'], 'noGround': True, 'exposure': 0.0, 'note': note})
def around(target, az, el, dist):
    a, e = np.radians(az), np.radians(el); d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]); return [round(float(v), 2) for v in np.array(target) + dist * d]
T0 = [1004.0, -230.0, 63.0]
g('40_front_oblique', around(T0, -38.0, 17.0, 330.0), T0, 40.0, 'front oblique from port and a little above: R1 and the new seat, same camera, scale and light', tags=('base', 'cand'))
g('41_front', around([1006.0, -230.0, 66.0], 0.0, 6.0, 315.0), [1006.0, -230.0, 66.0], 42.0, 'square from the front: shoulder and waist proportion of the back, headrest width, cushion, armrests')
g('42_side', around([1000.0, -230.0, 66.0], -90.0, 2.0, 315.0), [1000.0, -230.0, 66.0], 42.0, 'square from port: headrest and cushion thickness, the S of the back pad, shell, pan and swivel disc as layers')
g('43_rear_oblique', around([990.0, -230.0, 82.0], -140.0, 24.0, 300.0), [990.0, -230.0, 82.0], 36.0, 'from behind, port and above: neck plate with its two feet, the back of the shell, spine')
g('44_front_low', around([1008.0, -236.0, 62.0], -50.0, -8.0, 330.0), [1008.0, -236.0, 62.0], 40.0, 'from the front, port and low: the armrest root under the pan, its two bolts, the bent upright and the gap under the pad')
g('45_root_detail', around([1003.0, -253.0, 40.5], -62.0, -24.0, 78.0), [1003.0, -253.0, 40.5], 40.0, 'close from below at port: the root plate under the pan with its two bolt heads, the upright standing on its outer end')
CKEY ={'pos': [1075.0, -330.0, 190.0], 'at': [1000.0, -230.0, 80.0], 'size': 90.0, 'w': 1.5e6}
S.append({'name': 'walkin', 'kind': 'grey', 'grey': 'mid', 'light': 'cabin', 'key': CKEY, 'tags': ['base', 'cand'], 'eye': C['eye'], 'target': C['target'], 'hfov': C['hfov'], 'xf': xf, 'hide': ['SM_TL26_Glass'], 'exposure': -1.0,
          'note': 'engineering camera r2-helm-walk-in, poses of the capture (ramp down, helm door open, seat at t0), whole ship in one mid grey; preview room lights plus a soft key in the cabin'})
json.dump({'placements': 'poses of the engineering capture for walkin; the seat alone at t0 for the rest', 'details': {k: {'select': v} for k, v in DET.items()}, 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('shots', len(S), [s['name'] for s in S])
