# TL26-BATCH-05 standby (Claude): shots for the landing foot crew_fore_port. The original camera r2-ramp-foot with the poses of the engineering capture;
# three close views of the sample foot and, with the same offsets, one of the untouched starboard foot as the control.
# Usage: python f1_shots.py <inspection-plan.json> <out json>
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); L = {s['name']: s for s in plan['shots']}['r2-ramp-foot']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}
C = (600.0, -375.0, -188.0); D = 210.0                                             # ankle of the sample foot; the control foot (crew_fore_starboard) stands 210 cm to starboard
def v(name, de, dt, hfov, note, ctl=False, tags=('cand',)):
    o = D if ctl else 0.0; return {'name': name, 'kind': 'grey', 'tags': list(tags), 'eye': [C[0] + de[0], C[1] + de[1] + o, C[2] + de[2]], 'target': [C[0] + dt[0], C[1] + dt[1] + o, C[2] + dt[2]], 'hfov': hfov, 'xf': xf, 'exposure': 1.2, 'note': note + ' (under the hull, in its shadow: exposure +1.2)'}
S = [{'name': 'ramp_foot', 'kind': 'grey', 'tags': ['base', 'cand'], 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'note': 'engineering camera r2-ramp-foot (TL26Batch04Scope/before/inspection-plan.json), ramp down as in the capture'},
     {'name': 'ramp_foot', 'kind': 'mat', 'tags': ['base', 'cand'], 'eye': L['eye'], 'target': L['target'], 'hfov': L['hfov'], 'xf': xf, 'note': 'the same camera, material preview'},
     v('ankle_port', (70, -150, 45), (0, 0, 0), 30, 'sample foot from the port side, a little forward and above: fork cheek with the pin head, lug between the cheeks, hub, ribs and bearing rim'),
     v('ankle_fore', (165, -35, 30), (0, 0, 0), 28, 'sample foot from forward: the two fork cheeks edge-on with the lug between them, pin through all three'),
     v('pad_top', (95, -95, 120), (0, 0, -8), 34, 'sample foot from above: hub, seven ribs, dished web, bearing rim with its chamfer; the strut cut off above the ankle'),
     v('control_port', (70, -150, 45), (0, 0, 0), 30, 'control: the untouched starboard fore foot of staging-p0 from the same offset as ankle_port', ctl=True)]
json.dump({'placements': 'poses of the engineering capture, given per shot', 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S))
