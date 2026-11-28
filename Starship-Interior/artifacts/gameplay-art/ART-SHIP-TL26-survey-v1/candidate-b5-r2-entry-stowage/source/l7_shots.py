# TL26-BATCH-05 revision 2 (Claude): shots of the keeper revision. The engineering camera r2-entry-locker (same shot as in the earlier packages), two close material views
# of the keeper on the ring, and the three grey views of the cradle of the earlier packages (assembled, helmet taken away, from behind).
# Usage: python l7_shots.py <inspection-plan.json> <out json>
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); L = {s['name']: s for s in plan['shots']}['r2-entry-locker']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}; IC = 'SM_TL26_Interior_Crew'
DET = {'cradle': ['suit_locker_cradle', 'suit_locker_niche'], 'cradle_helmet': ['suit_locker_cradle', 'suit_locker_niche', 'suit_helmet'], 'cradle_bare': ['suit_locker_cradle', 'suit_helmet']}
N = 'engineering camera r2-entry-locker (TL26Batch04Scope/before/inspection-plan.json), poses of the capture: ramp down, helm door open'
S = [{'name': 'locker_cam', 'kind': 'mat', 'tags': ['cand'], 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'hide': [], 'exposure': 0.0, 'note': N},
     {'name': 'locker_cam', 'kind': 'grey', 'tags': ['cand'], 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'hide': [], 'exposure': -1.3, 'note': N},
     {'name': '03_keeper_side', 'kind': 'mat', 'tags': ['cand'], 'eye': [737.4, -362.2, 138.6], 'target': [711.2, -390.6, 135.6], 'hfov': 26, 'xf': xf, 'hide': [], 'exposure': 0.0, 'note': 'from the room, along the neck ring at the keeper: the nose over the ring, the body in front of it, the paddle on top'},
     {'name': '03_keeper_above', 'kind': 'mat', 'tags': ['cand'], 'eye': [748.0, -352.0, 168.0], 'target': [713.0, -393.0, 136.0], 'hfov': 30, 'xf': xf, 'hide': [], 'exposure': 0.0, 'note': 'from the room, above the keeper: how far round the ring it stands and the front arc left free'}]
def g(name, eye, target, hfov, show, note): S.append({'name': name, 'kind': 'grey', 'tags': ['cand'], 'eye': eye, 'target': target, 'hfov': hfov, 'show': show, 'noGround': True, 'exposure': -1.0, 'note': note})
g('03_cradle_assembled', [762, -328, 152], [719.5, -398, 143], 42, ['cradle_helmet'], 'helmet on the cradle: neck ring in the soft seat, keeper at the side-front with its nose over the ring, rear stop behind')
g('03_cradle_alone', [762, -328, 152], [719.5, -398, 143], 42, ['cradle'], 'the same angle with the helmet taken away: seat ring with the soft seat, rear stop, keeper')
g('03_cradle_rear', [668, -470, 158], [719.5, -400, 143], 42, ['cradle_bare'], 'from behind with the locker left out: the rear stop round the back of the neck ring, the keeper opposite its door-side end')
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {k: {'select': [{'part': IC, 'pieces': v}]} for k, v in DET.items()}, 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
