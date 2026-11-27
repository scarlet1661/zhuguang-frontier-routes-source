# TL26-BATCH-05 (Claude): shots for the A / B choice of the locker mouth. Poses of the engineering capture (ramp down, helm door open) taken from the inspection plan.
# Usage: python g5_shots_ab.py <inspection-plan.json> <out json>
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); sh = {s['name']: s for s in plan['shots']}; L = sh['r2-entry-locker']
EXP = -1.3; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}
S = [{'name': 'ab_locker', 'kind': 'grey', 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'exposure': EXP, 'note': 'engineering camera r2-entry-locker (TL26Batch04Scope/before/inspection-plan.json), same poses: ramp down, helm door open'},
     {'name': 'ab_locker', 'kind': 'mat', 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'exposure': EXP, 'note': 'the same camera, material preview'},
     {'name': 'ab_door', 'kind': 'grey', 'eye': [800, -430, 158], 'target': [727, -402, 146], 'hfov': 60, 'xf': xf, 'exposure': EXP, 'note': 'new eye: one step inside the boarding door, head turned aft to the door side of the niche'}]
json.dump({'placements': 'poses of the engineering capture, given per shot', 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
