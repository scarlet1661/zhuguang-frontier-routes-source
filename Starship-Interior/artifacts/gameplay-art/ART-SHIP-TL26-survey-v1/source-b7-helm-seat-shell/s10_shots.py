# TL26 helm swivel seat, version A (Claude): shots of the package. The engineering camera r2-helm-walk-in with the poses of the capture (old seat | new seat, material and grey),
# the same rear-oblique close view as the preview, the seat alone from six sides with its pedestal, close views of the spine joint and of the shell lip, and the seat turned to t1 (80 degrees) at the console.
# Usage: python s10_shots.py <inspection-plan.json> <out json>
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); C = {s['name']: s for s in plan['shots']}['r2-helm-walk-in']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in C['transforms'].items()}; IC = 'SM_TL26_Interior_Crew'
DET = {'seat': [{'part': 'SM_TL26_HelmSeat', 'pieces': ['']}, {'part': IC, 'pieces': ['helm_seat_pedestal']}]}; S = []
N = 'engineering camera r2-helm-walk-in, poses of the capture (ramp down, helm door open, seat at t0)'
for kind, ex in (('mat', 0.0), ('grey', -1.0)): S.append({'name': 'walkin', 'kind': kind, 'tags': ['base', 'cand'], 'eye': C['eye'], 'target': C['target'], 'hfov': C['hfov'], 'xf': xf, 'hide': ['SM_TL26_Glass'], 'exposure': ex, 'note': N})
S.append({'name': 'close_rear', 'kind': 'mat', 'tags': ['base', 'cand'], 'eye': [898.0, -336.0, 84.0], 'target': [1000.0, -228.0, 62.0], 'hfov': 46.0, 'xf': xf, 'hide': ['SM_TL26_Glass'], 'exposure': 0.0, 'note': 'behind and to port of the seat, low, the angle of the preview: how the back reaches the swivel frame'})
S.append({'name': 'close_rear', 'kind': 'grey', 'tags': ['base', 'cand'], 'eye': [898.0, -336.0, 84.0], 'target': [1000.0, -228.0, 62.0], 'hfov': 46.0, 'xf': xf, 'hide': ['SM_TL26_Glass'], 'exposure': -1.0, 'note': 'the same, grey'})
def g(name, eye, target, hfov, note, kind='grey', state=None, show=('seat',), tags=('cand',)):
    d = {'name': name, 'kind': kind, 'tags': list(tags), 'eye': eye, 'target': target, 'hfov': hfov, 'noGround': True, 'exposure': -1.0 if kind == 'grey' else 0.0, 'note': note}
    if show: d['show'] = list(show)
    if state: d['state'] = state; d.pop('noGround'); d['xf'] = xf; d['hide'] = ['SM_TL26_Glass']
    S.append(d)
P = [1010.0, -230.0, 70.0]
g('20_seat_front', [1225, -230, 96], [1010, -230, 82], 44, 'the seat alone with its pedestal, from the front (t0): cushion with the rolled front edge, pad inside the shell lip, headrest, armrests and grips')
g('20_seat_front_oblique', [1120, -120, 110], P, 40, 'from the front and starboard: the lip curling forward along the side and top of the shell')
g('20_seat_side', [1000, -470, 84], [1002, -230, 82], 44, 'from port: the 5.4 degree recline, the lumbar bulge, the spine dropping behind the cushion and running forward under the pan into the swivel disc')
g('20_seat_back', [785, -230, 96], [1000, -230, 84], 44, 'from behind: shell, spine with its two pairs of bolts, neck plate to the headrest')
g('20_seat_rear_oblique', [900, -330, 92], P, 42, 'from behind and port: the layers shell edge, pad, pan rim, disc')
g('20_seat_under', [1095, -370, 22], [1003, -232, 44], 48, 'from low at the side: pan with its return rim, the spine under the pan, the swivel disc on the pedestal')
g('21_spine_joint', [925, -305, 74], [985, -232, 56], 40, 'close on the spine: bolted to the back of the shell, clear of it below, behind the cushion into the carriage')
g('21_shell_lip', [1050, -186, 112], [985, -212, 98], 34, 'close on the shoulder: shell sheet 0.9 cm, the lip curling forward, the pad standing inside it')
g('20_seat_front_oblique', [1120, -120, 110], P, 40, 'the same view, material preview', kind='mat')
g('22_station_t1', [930, -390, 235], [1050, -220, 60], 60, 'the seat turned to t1 (80 degrees, observation window and sampling zone) beside the console, whole ship', kind='mat', state={'helm_seat': 't1'}, show=None, tags=('base', 'cand'))
g('22_station_t1', [930, -390, 235], [1050, -220, 60], 60, 'the same, grey', kind='grey', state={'helm_seat': 't1'}, show=None, tags=('base', 'cand'))
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {k: {'select': v} for k, v in DET.items()}, 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S), 'cand', sum('cand' in s['tags'] for s in S), 'base', sum('base' in s['tags'] for s in S))
