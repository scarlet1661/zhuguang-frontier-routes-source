# TL26 helm seat study (Claude): shots. The engineering camera r2-helm-walk-in with the poses of the capture (ramp down, helm door open, seat at t0) under the light fitted to the capture,
# and one rear-oblique close view of the seat (the same angle for both versions), under that light and under the preview lights.
# Usage: python h3_shots.py <inspection-plan.json> <rig json> <out json> <mode>      mode = fit (walk-in for R, A, B + close under the fitted light) | preview (close under the preview lights, material and grey)
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); C = {s['name']: s for s in plan['shots']}['r2-helm-walk-in']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in C['transforms'].items()}
RIG = json.load(open(sys.argv[2], encoding='utf-8')); rig = {k: v for k, v in RIG.items() if k != 'exposure'}; MODE = sys.argv[4]; CLOSE = ([898.0, -336.0, 84.0], [1000.0, -228.0, 62.0], 46.0); S = []
if MODE == 'fit':
    S.append({'name': 'walkin', 'kind': 'mat', 'tags': ['R', 'A', 'B'], 'eye': C['eye'], 'target': C['target'], 'hfov': C['hfov'], 'xf': xf, 'hide': ['SM_TL26_Glass'],          # the canopy glass does not show in the capture 'exposure': 0.0, 'rig': rig, 'note': 'engineering camera r2-helm-walk-in, poses of the capture, light fitted to the capture'})
    S.append({'name': 'close', 'kind': 'mat', 'tags': ['A', 'B'], 'eye': CLOSE[0], 'target': CLOSE[1], 'hfov': CLOSE[2], 'xf': xf, 'hide': [], 'exposure': 0.0, 'rig': rig, 'note': 'behind and to port of the seat, low: how the back reaches the swivel frame; light fitted to the capture'})
else:
    for kind, ex in (('mat', 0.0), ('grey', -1.0)): S.append({'name': 'close', 'kind': kind, 'tags': ['A', 'B'], 'eye': CLOSE[0], 'target': CLOSE[1], 'hfov': CLOSE[2], 'xf': xf, 'hide': [], 'exposure': ex, 'note': 'behind and to port of the seat, low, preview lights'})
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {}, 'shots': S}, open(sys.argv[3], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
