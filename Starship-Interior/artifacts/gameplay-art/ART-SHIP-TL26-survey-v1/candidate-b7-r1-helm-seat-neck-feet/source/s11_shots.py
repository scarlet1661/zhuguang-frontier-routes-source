# TL26 helm seat, revision 1 (Claude): shots. The assembled seat from the near (port) side, square on, and the two joints of the neck plate from the same direction, B7 and this revision;
# a rear-oblique view of the neck plate. Seat alone with its pedestal, grey; one material frame of the side view.
# Usage: python s11_shots.py <out json>
import sys, json
IC = 'SM_TL26_Interior_Crew'; DET = {'seat': [{'part': 'SM_TL26_HelmSeat', 'pieces': ['']}, {'part': IC, 'pieces': ['helm_seat_pedestal']}]}; S = []
def g(name, eye, target, hfov, note, kind='grey'): S.append({'name': name, 'kind': kind, 'tags': ['base', 'cand'], 'eye': eye, 'target': target, 'hfov': hfov, 'show': ['seat'], 'noGround': True, 'exposure': -1.0 if kind == 'grey' else 0.0, 'note': note})
g('30_side', [992, -520, 82], [992, -230, 82], 32, 'the assembled seat from port, square on (looking along +Y): the neck plate behind the back shell and the headrest, both joints')
g('30_side', [992, -520, 82], [992, -230, 82], 32, 'the same, material preview', kind='mat')
g('31_joint_head', [976, -360, 117.0], [976, -230, 117.0], 14, 'headrest end, from port, square on: the bend and the foot let into the headrest shell')
g('31_joint_back', [977, -360, 98.0], [977, -230, 98.0], 14, 'back shell end, from port, square on: the bend and the foot let into the back shell')
g('32_rear_oblique', [930, -300, 128], [977, -232, 108], 30, 'from behind, port and above: the plate with its two feet on the shells')
json.dump({'placements': 'seat alone at t0', 'details': {k: {'select': v} for k, v in DET.items()}, 'shots': S}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
