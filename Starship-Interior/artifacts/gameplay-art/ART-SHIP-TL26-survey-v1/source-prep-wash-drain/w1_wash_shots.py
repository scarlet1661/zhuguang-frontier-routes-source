# TL26 prep wash station drain surface (Claude): shots for m1_build_bl.py, tags now (glove ports A ship), A, B. All with the batch 03 preview light, exposure 0, 1280 x 720.
#   prep_starboard = batch 02 camera B2_05_prep_starboard (standing in the prep room facing the starboard wall: wash bench left, cold store right)
#   close_top      = oblique from the front above the drain area: support of the core and the water path (same camera and scale for now / A / B)
#   close_rim      = oblique from above the basin towards the drain area: how the board / the folded sheet meets the basin rim (same camera and scale)
# Usage: python w1_wash_shots.py <out json>
import json, sys
shots = [{'name': 'prep_starboard', 'kind': 'mat', 'eye': [500, 372, 162], 'target': [505, 520, 98], 'hfov': 83, 'state': {}, 'note': 'batch 02 camera B2_05_prep_starboard'},
         {'name': 'close_top', 'kind': 'mat', 'eye': [506.0, 456.0, 142.0], 'target': [547.0, 510.0, 88.0], 'hfov': 54, 'state': {}, 'note': 'oblique from the front above: support and water path'},
         {'name': 'close_rim', 'kind': 'mat', 'eye': [592.0, 468.0, 126.0], 'target': [560.0, 512.0, 86.0], 'hfov': 46, 'state': {}, 'note': 'oblique from above the basin: the edge at the basin rim'}]
json.dump({'placements': {}, 'details': {}, 'shots': shots}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in shots])