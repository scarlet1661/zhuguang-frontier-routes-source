# TL26 prep glovebox glove ports, formal A (Claude): shots for m1_build_bl.py, tags now (rack faces B ship) and A (this candidate).
#   prep_gloves = batch 03 camera 07_prep_gloves; prep_work = batch 02 camera B2_04_prep_work (the operator at the forward bench); batch 03 preview light, exposure 0, 1280 x 720
#   grey_left / grey_both = the grey obliques of the study (studio light, one mid grey)
# Usage: python g2_shots.py <g1_shots.json> <out json>
import json, sys
j = json.load(open(sys.argv[1], encoding='utf-8'))
j['shots'].insert(1, {'name': 'prep_work', 'kind': 'mat', 'eye': [545, 322, 162], 'target': [632, 338, 106], 'hfov': 76, 'state': {}, 'note': 'batch 02 camera B2_04_prep_work: the operator at the forward bench'})
json.dump(j, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print([s['name'] for s in j['shots']])