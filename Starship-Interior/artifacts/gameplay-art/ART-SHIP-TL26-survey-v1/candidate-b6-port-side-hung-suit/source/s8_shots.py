# TL26 vestibule, port side version A (Claude): shots of the package. The engineering camera with the poses of the capture (material and grey), the head of the ramp,
# assembled views of the locker with the open corner and the junction, the same angles with the suit taken away, the suit alone from three sides, close views of handhold and wrist.
# Usage: python s8_shots.py <inspection-plan.json> <out json>
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); L = {s['name']: s for s in plan['shots']}['r2-entry-locker']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}; IC = 'SM_TL26_Interior_Crew'
DET = {'locker': ['suit_', 'deck'], 'locker_bare': ['suit_locker', 'suit_helmet', 'suit_junction', 'deck'], 'suit': ['suit_soft', 'suit_locker_yoke', 'suit_locker_strap', 'suit_locker_staple', 'suit_locker_buckle']}; S = []
N = 'engineering camera r2-entry-locker, poses of the capture: ramp down, helm door open'
for kind, ex in (('mat', 0.0), ('grey', -1.3)): S.append({'name': 'locker_cam', 'kind': kind, 'tags': ['cand'], 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'hide': [], 'exposure': ex, 'note': N})
S.append({'name': 'ramp_top', 'kind': 'mat', 'tags': ['cand'], 'eye': [805, -472, 148], 'target': [722, -396, 104], 'hfov': 76, 'xf': xf, 'hide': [], 'exposure': 0.0, 'note': 'at the head of the ramp, one step before the sill, looking in and to the left; whole ship, preview lights'})
S.append({'name': '12_handhold_room', 'kind': 'mat', 'tags': ['cand'], 'eye': [748, -322, 122], 'target': [699, -388, 109], 'hfov': 34, 'xf': xf, 'hide': [], 'exposure': 0.0, 'note': 'the junction post between bulkhead and locker with the recessed handhold, from the room; whole ship, preview lights'})
def g(name, eye, target, hfov, show, note, kind='grey'): S.append({'name': name, 'kind': kind, 'tags': ['cand'], 'eye': eye, 'target': target, 'hfov': hfov, 'show': show, 'noGround': True, 'exposure': -1.0 if kind == 'grey' else 0.0, 'note': note})
g('01_locker_front', [718, -120, 100], [718, -400, 93], 62, ['locker'], 'the locker and the junction post from the room, square on: helmet niche, suit bay with the hung suit, handhold on the bulkhead side')
g('01_locker_oblique', [905, -195, 152], [718, -412, 92], 62, ['locker'], 'from the room towards the door-side corner: both open corners one above the other, the slim post with the staple of the strap')
g('01_locker_oblique_mat', [905, -195, 152], [718, -412, 92], 62, ['locker'], 'the same view, material preview', kind='mat')
g('11_corner_door', [838, -448, 128], [728, -402, 84], 42, ['locker'], 'from the door side, as someone coming up the ramp meets it: the suit seen through the open corner, sleeve, wrist ring, strap')
g('11_corner_door_bare', [838, -448, 128], [728, -402, 84], 42, ['locker_bare'], 'the same angle with the suit taken away: hanger channel under the tub ceiling, strap between the bulkhead-side staple and the corner post, dust tray')
g('04_bay', [738, -298, 122], [716, -402, 97], 42, ['locker'], 'into the suit bay from the room: shoulders over the rest, stem through the neck, strap across the chest')
g('04_bay_bare', [738, -298, 122], [716, -402, 97], 42, ['locker_bare'], 'the same angle with the suit taken away')
g('12_handhold', [746, -326, 120], [699, -388, 110], 30, ['locker'], 'close on the handhold: pocket through post and locker stile, grab bar with room for a gloved hand behind it')
g('14_wrist', [746, -338, 84], [708, -394, 68], 34, ['locker'], 'close on the left wrist: metal ring, release tab, elbow grooves above; the strap and its bulkhead-side staple')
g('13_suit_front', [718, -160, 68], [718, -402, 65], 50, ['suit'], 'the suit with its hanger and the strap, everything else left out, from the room')
g('13_suit_side', [960, -402, 68], [718, -402, 65], 50, ['suit'], 'the same from the door side')
g('13_suit_back', [718, -644, 68], [718, -402, 65], 50, ['suit'], 'the same from behind: the back hangs free, the hanger stem comes up through the neck')
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {k: {'select': [{'part': IC, 'pieces': v}]} for k, v in DET.items()}, 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
