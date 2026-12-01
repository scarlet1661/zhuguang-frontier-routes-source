# TL26 archive rack cassette faces B rolled out (Claude): shots for m1_build_bl.py, tags now (current ship) and B (all static faces B).
#   archive_turn / archive_near = B2_06_archive_turn / B2_06_archive_near (eye, target, hfov), the movable cassette as authored, batch 03 preview light, exposure 0
#   rack_oblique = standing at the rack's left front corner, looking along the faces: the layers rack mouth / handle / face down the columns
# Usage: python m2_shots.py <out json>
import json, sys
shots = [{'name': 'archive_turn', 'kind': 'mat', 'eye': [296, 196, 162], 'target': [270, 500, 118], 'hfov': 60, 'state': {}, 'note': 'camera B2_06_archive_turn'},
         {'name': 'archive_near', 'kind': 'mat', 'eye': [265, 420, 162], 'target': [262, 500, 122], 'hfov': 70, 'state': {}, 'note': 'camera B2_06_archive_near'},
         {'name': 'rack_oblique', 'kind': 'mat', 'eye': [214.0, 448.0, 150.0], 'target': [272.0, 503.0, 118.0], 'hfov': 62, 'state': {}, 'note': 'standing at the left front corner of the rack, looking along the faces'}]
json.dump({'placements': {}, 'details': {}, 'shots': shots}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in shots])