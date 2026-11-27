# TL26-BATCH-05 option study (Claude): shots for the option previews. Same engineering cameras and capture poses as the delivered package; whole ship in every frame.
# Usage: python o1_shots.py <inspection-plan.json> <out json> <mode>      mode = calib | all
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); SH = {s['name']: s for s in plan['shots']}; L, T = SH['r2-entry-locker'], SH['r2-entry-tools']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}
MODE = sys.argv[3]; HS = ['SM_TL26_ServiceDoor']; ALL = ['b%d' % i for i in range(7)]; P1 = ['b0', 'b1', 'b2', 'b3']; P2 = ['b0', 'b4', 'b5', 'b6']
RIGS = json.load(open(sys.argv[4], encoding='utf-8')) if len(sys.argv) > 4 else {}
S = []
def shot(name, eye, target, hfov, tags, hide=(), rig=None, ex=0.0, note=''):
    d = {'name': name, 'kind': 'mat', 'tags': tags, 'eye': eye, 'target': target, 'hfov': hfov, 'xf': xf, 'hide': list(hide), 'exposure': ex, 'note': note}
    if rig: d['rig'] = {k: v for k, v in rig.items() if k != 'exposure'}; d['exposure'] = rig.get('exposure', ex)
    S.append(d)
RACK = ([772, -292, 126], [719, -143, 86], 40); BAY = ([748, -292, 112], [717, -402, 82], 46); CRADLE = ([762, -328, 152], [719.5, -398, 143], 42)
if MODE == 'calib':
    for k, rg in RIGS.items(): shot('tools_cam_' + k, T['eye'], T['target'], T['hfov'], ['b0'], HS, rg); shot('locker_cam_' + k, L['eye'], L['target'], L['hfov'], ['b0'], (), rg)
else:
    D = RIGS.get('dark')
    shot('tools_cam', T['eye'], T['target'], T['hfov'], ALL, HS, note='engineering camera r2-entry-tools, preview lights'); shot('tools_cam_dark', T['eye'], T['target'], T['hfov'], P1, HS, D, note='the same camera, dark rig fitted to the client frame')
    shot('rack_close', *RACK, ALL, HS, note='walking up to the rack, preview lights'); shot('rack_close_dark', *RACK, P1, HS, D, note='walking up to the rack, dark rig')
    shot('locker_cam', L['eye'], L['target'], L['hfov'], ALL, note='engineering camera r2-entry-locker, preview lights'); shot('locker_cam_dark', L['eye'], L['target'], L['hfov'], P1, (), D, note='the same camera, dark rig')
    shot('bay_close', *BAY, P1, note='into the suit bay, preview lights'); shot('bay_close_dark', *BAY, P1, (), D, note='into the suit bay, dark rig'); shot('cradle_close', *CRADLE, P2, note='the helmet on its cradle, preview lights')
if MODE == 'p2close':                                                   # closer on the two working ends, for the shape options
    S = []; shot('hammer_close', [772, -232, 138], [717, -144, 122], 32, P2, HS, note='close on the hammer head, preview lights'); shot('scoop_close', [782, -236, 80], [725, -144, 58], 38, P2, HS, note='close on the scoop blade, preview lights')
if MODE == 'bright': S = [s for s in S if not s['name'].endswith('_dark')]
if MODE == 'dark': S = [s for s in S if s['name'].endswith('_dark')]
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {}, 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S), {t: sum(t in s['tags'] for s in S) for t in ALL})
