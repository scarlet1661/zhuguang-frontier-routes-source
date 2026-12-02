# TL26 prep cold store study (Claude): shots for m1_build_bl.py, tags now (wash drain A ship = 0cf67e37), A, B. Batch 03 preview light, exposure 0, 1280 x 720, doors closed.
#   prep_starboard = batch 02 camera B2_05_prep_starboard_mat (the only normal-client material camera that sees the cold store door: about two thirds of the door face,
#                    latch side, grip, display and the hinge edge; top and bottom out of frame). Base frame Evidence/TL26Batch02/shipping/after/{720,1080}.
#   close_latch    = oblique from the aisle above the latch side: door edge, gap / band, latch or lips (same camera and scale for now / A / B)
# Usage: python c1_cold_shots.py <out json>
import json, sys
shots = [{'name': 'prep_starboard', 'kind': 'mat', 'eye': [500, 372, 162], 'target': [505, 520, 98], 'hfov': 83, 'state': {}, 'note': 'batch 02 camera B2_05_prep_starboard_mat'},
         {'name': 'close_latch', 'kind': 'mat', 'eye': [512.0, 412.0, 156.0], 'target': [448.0, 480.0, 112.0], 'hfov': 56, 'state': {}, 'note': 'oblique from the aisle above the latch side'}]
json.dump({'placements': {}, 'details': {}, 'shots': shots}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in shots])
