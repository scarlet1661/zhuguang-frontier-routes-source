# TL26 vestibule, port side study (Claude): shots under the light fitted to the client frame. Linear output (view Standard, 16 bit) for the composite on the capture.
# Usage: python v3_shots.py <inspection-plan.json> <rig json> <out json> [<name,name>]
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); L = {s['name']: s for s in plan['shots']}['r2-entry-locker']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}; RIG = json.load(open(sys.argv[2], encoding='utf-8'))
ONLY = sys.argv[4].split(',') if len(sys.argv) > 4 else None; rig = {k: v for k, v in RIG.items() if k != 'exposure'}; ex = RIG.get('exposure', 0.0); T = ['R', 'A', 'B', 'A2', 'B2', 'A3', 'B3', 'P', 'S']
S = [{'name': 'locker_cam', 'kind': 'mat', 'tags': T, 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'hide': [], 'exposure': ex, 'rig': rig, 'note': 'engineering camera r2-entry-locker, poses of the capture, light fitted to the client frame'},
     {'name': 'walk_in', 'kind': 'mat', 'tags': T, 'eye': [790, -352, 160], 'target': [707, -384, 98], 'hfov': 76, 'xf': xf, 'hide': [], 'exposure': ex, 'rig': rig, 'note': 'two steps in from the boarding sill on route R2, head turned to the port side; same light'},
     {'name': 'ramp_top', 'kind': 'mat', 'tags': T, 'eye': [805, -472, 148], 'target': [722, -396, 104], 'hfov': 76, 'xf': xf, 'hide': [], 'exposure': ex, 'rig': rig, 'note': 'at the head of the ramp, one step before the sill, looking in and to the left; same light'}]
if ONLY: S = [s for s in S if s['name'] in ONLY]
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {}, 'shots': S}, open(sys.argv[3], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
