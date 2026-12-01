# TL26 archive rack cassette face study (Claude): shots for m1_build_bl.py.
#   archive_turn / archive_near = cameras B2_06_archive_turn / B2_06_archive_near of batches 02 / 03 (eye, target, hfov), the movable cassette as authored (16 cm out),
#   the batch 03 preview light, exposure 0; the glove proxy hidden. Run for tag now (current ship), A and B (their pieces.npz).
#   grey_oblique (front-left, above) and grey_side_glove (from the front left at grip height, with the glove proxy in orange): the new cassette alone, studio light, tags A and B.
# Usage: python m1_shots.py <out json>
import json, sys
G = ['SM_TL26_GloveProxy']; KEY = {'pos': [228.0, 452.0, 186.0], 'at': [265.0, 505.0, 128.0], 'size': 170.0, 'w': 300000.0}; FILL = {'pos': [318.0, 452.0, 132.0], 'at': [265.0, 505.0, 128.0], 'size': 240.0, 'w': 60000.0}
shots = [{'name': 'archive_turn', 'kind': 'mat', 'eye': [296, 196, 162], 'target': [270, 500, 118], 'hfov': 60, 'state': {}, 'hide': G, 'note': 'camera B2_06_archive_turn: the analyst at the R1 standing point, turned to the rack 3 m away'},
         {'name': 'archive_near', 'kind': 'mat', 'eye': [265, 420, 162], 'target': [262, 500, 122], 'hfov': 70, 'state': {}, 'hide': G, 'note': 'camera B2_06_archive_near: in front of the rack'},
         {'name': 'grey_oblique', 'kind': 'grey', 'tags': ['A', 'B'], 'eye': [222.0, 444.0, 160.0], 'target': [263.0, 506.0, 127.0], 'hfov': 40, 'show': ['face'], 'light': 'studio', 'key': KEY, 'fill': FILL, 'note': 'the new cassette alone, front-left from above: sheet thickness and joints'},
         {'name': 'grey_side_glove', 'kind': 'grey', 'tags': ['A', 'B'], 'eye': [231.0, 462.0, 134.0], 'target': [262.0, 503.0, 130.0], 'hfov': 38, 'show': ['face', 'SM_TL26_GloveProxy'], 'tint': G, 'light': 'studio', 'key': KEY, 'fill': FILL,
          'note': 'from the front left at grip height, the glove proxy (orange) where the gloved fingers go'}]
json.dump({'placements': {}, 'details': {'face': {'select': [{'part': 'SM_TL26_Interior_Sample', 'pieces': ['archive_face_']}]}}, 'shots': shots}, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in shots])