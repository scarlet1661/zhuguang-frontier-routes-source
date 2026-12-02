# TL26 rest cabin bunk study (Claude): shots for m1_build_bl.py, tags now (current cumulative ship), A, B. Preview room lights (the rest cabin has its own point light
# at (0, -270, 250)), 1280 x 720, cabin door as authored.
#   r3_stand   = a standing eye on route R3 at its first waypoint by the cabin door, (110, -270), eye height 162 as the batch 02 walking cameras, looking back at the bunks
#                (no client camera sees the bunks: wRC/cams.json; this view is walkable, it lies on the R3 polyline)
#   foot_close = oblique close-up of the foot end from the aisle: steps, grab, mattress edges, wall closure (same camera and scale for now / A / B)
# Usage: python r3_shots.py <out json>
import json, sys
shots = [{'name': 'r3_stand', 'kind': 'mat', 'eye': [110.0, -270.0, 162.0], 'target': [-30.0, -400.0, 92.0], 'hfov': 83, 'state': {}, 'note': 'R3 waypoint 2 (110, -270), standing eye 162, looking back at the bunks'},
         {'name': 'foot_close', 'kind': 'mat', 'eye': [118.0, -318.0, 150.0], 'target': [48.0, -388.0, 100.0], 'hfov': 60, 'state': {}, 'note': 'oblique close-up of the foot end from the aisle'}]
json.dump({'placements': {}, 'details': {}, 'shots': shots}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in shots])
