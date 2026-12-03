# TL26 helm jump seat study (Claude): shots for now / A / B down / B up (tags now, A, Bd, Bu; same camera and lights for every tag, 1280 x 720).
#   full   material preview, R2 waypoint at the helm door sill (880, -270), standing eye 162 cm (staging-p0 eyeStanding), helm door open, looking forward-port at the jump seat;
#          from js_cams.py this is the R2 eye that sees the seat best: every face turned to it 100 % visible, nothing in front (the bulkhead hides it aft of x ~850,
#          from x ~890 on the aft side turns away and the seat no longer fits a 70 deg frame)
#   side   grey, whole ship, low from fore-inboard inside the helm room (1055, -318, 88): how the pan is carried and how it is fixed to the wall (the fore side faces this eye;
#          it is built like the aft side; an aft eye is only ~40 cm from the seat because the bulkhead stands at x 884)
#   prof   grey, only the jump seat pieces and the side locker (hull, liner and the rest hidden), seen along +x from aft: the section of the seat against the locker and the mount
# Usage: python -B js_shots.py <cams_now.json> <out json>
import sys, json
sys.dont_write_bytecode = True
C = json.load(open(sys.argv[1], encoding='utf-8')); E = {tuple(a['eye'][:2]): a for a in C['eyes']}; a = E[(880.0, -270.0)]
assert a['shareAll'] >= 0.8 and not a['occluders'], a
TAGS = ['now', 'A', 'Bd', 'Bu']; ST = {'door_helm': 't1'}
DET = {'kit': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['helm_jump', 'helm_side_locker']}]}}
SH = [{'name': 'full', 'kind': 'look', 'eye': [880.0, -270.0, 162.0], 'target': [962.0, -385.0, 62.0], 'hfov': 70, 'tags': TAGS, 'state': ST, 'hide': ['SM_TL26_Glass'],
       'note': 'R2 waypoint at the helm door sill, standing eye 162, looking forward-port at the jump seat (author camera on the route, not a client camera); glass hidden as in the client'},
      {'name': 'side', 'kind': 'grey', 'eye': [1055.0, -318.0, 88.0], 'target': [953.0, -392.0, 55.0], 'hfov': 58, 'tags': TAGS, 'state': ST, 'hide': ['SM_TL26_Glass'], 'exposure': -1.3,
       'note': 'grey, whole ship, low from fore-inboard in the helm room (the fore side of the seat is built like the aft side), same scale for every tag'},
      {'name': 'prof', 'kind': 'grey', 'eye': [700.0, -385.0, 75.0], 'target': [952.0, -385.0, 75.0], 'hfov': 50, 'tags': TAGS, 'show': ['kit'], 'exposure': -1.0,
       'note': 'grey, jump seat pieces and the side locker only, seen along +x from aft (a near side elevation)'}]
json.dump({'placements': {}, 'details': DET, 'shots': SH, 'chosen': {'fromCams': a}}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('JS_SHOTS ok')
