# TL26 hung suit, cloth revision (Claude): shots of the package. The engineering camera with the poses of the capture (material and grey), the whole locker oblique,
# the suit taken out (front, door side, back) and two close views of what this revision is about: the folds round the strap and the shoulders over the rest.
# Usage: python s9_shots.py <inspection-plan.json> <out json>
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); L = {s['name']: s for s in plan['shots']}['r2-entry-locker']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}; IC = 'SM_TL26_Interior_Crew'
DET = {'locker': ['suit_', 'deck'], 'suit': ['suit_soft', 'suit_locker_yoke', 'suit_locker_strap', 'suit_locker_staple', 'suit_locker_buckle'], 'suit_only': ['suit_soft', 'suit_locker_yoke']}; S = []
N = 'engineering camera r2-entry-locker, poses of the capture: ramp down, helm door open'
for kind, ex in (('mat', 0.0), ('grey', -1.3)): S.append({'name': 'locker_cam', 'kind': kind, 'tags': ['cand'], 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'hide': [], 'exposure': ex, 'note': N})
def g(name, eye, target, hfov, show, note, kind='grey'): S.append({'name': name, 'kind': kind, 'tags': ['cand'], 'eye': eye, 'target': target, 'hfov': hfov, 'show': show, 'noGround': True, 'exposure': -1.0 if kind == 'grey' else 0.0, 'note': note})
g('01_locker_oblique', [905, -195, 152], [718, -412, 92], 62, ['locker'], 'the whole locker from the room towards the door-side corner')
g('01_locker_oblique_mat', [905, -195, 152], [718, -412, 92], 62, ['locker'], 'the same view, material preview', kind='mat')
g('04_bay', [738, -298, 122], [716, -402, 97], 42, ['locker'], 'into the suit bay from the room: shoulders over the rest, strap across the chest, folds above it')
g('13_suit_front', [718, -160, 68], [718, -402, 65], 50, ['suit'], 'the suit with its hanger and the strap, everything else left out, from the room')
g('13_suit_side', [960, -402, 68], [718, -402, 65], 50, ['suit'], 'the same from the door side')
g('13_suit_back', [718, -644, 68], [718, -402, 65], 50, ['suit'], 'the same from behind')
g('15_folds', [760, -318, 104], [718, -398, 92], 34, ['suit'], 'close on the chest: the cloth drawn flat under the strap, three slanted folds above it, pleats opening below')
g('16_shoulders', [762, -322, 132], [718, -400, 108], 34, ['suit_only'], 'close on the shoulders: the cloth lies over the whole rest pad; collar ring, neck dam and the hanger stem coming up through it')
g('17_legs', [800, -330, 60], [718, -402, 38], 44, ['locker'], 'low from the room: the two trouser strands running down and gathering on the dust tray')
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {k: {'select': [{'part': IC, 'pieces': v}]} for k, v in DET.items()}, 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
